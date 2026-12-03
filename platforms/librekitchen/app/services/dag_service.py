from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from fastapi import HTTPException
from semver import Version
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.clients.knownfood import ConceptClient
from app.db.models import DagPullRequest, DagRating, DagRevision, Json, RecipeDag
from app.services.dag_linter import (
    MAX_SUBRECIPE_DEPTH,
    MAX_VISITED_NODES,
    DagLinter,
    RecipeReference,
)
from app.services.dag_models import (
    DagInput,
    DagInputError,
    Graph,
    PullRequestInput,
    RatingInput,
    SubRecipe,
    revision_hash,
)
from app.services.dag_scaler import scale_graph


def fail(status: int, code: str, **context: Any) -> HTTPException:
    return HTTPException(status, detail={"code": code, **context})


async def get_dag(db: AsyncSession, dag_id: UUID, *, lock: bool = False) -> RecipeDag:
    dag = await db.get(RecipeDag, dag_id, with_for_update=lock)
    if dag is None:
        raise fail(404, "DAG_NOT_FOUND")
    return dag


async def get_revision(
    db: AsyncSession, revision_id: UUID | None, *, lock: bool = False
) -> DagRevision:
    revision = await db.get(DagRevision, revision_id, with_for_update=lock) if revision_id else None
    if revision is None:
        raise fail(404, "REVISION_NOT_FOUND")
    return revision


def require_owner(dag: RecipeDag, principal_id: UUID) -> None:
    if dag.owner_id != principal_id:
        raise fail(403, "DAG_OWNER_REQUIRED")


async def find_reference(db: AsyncSession, node: SubRecipe) -> tuple[RecipeDag, DagRevision] | None:
    result = (
        await db.execute(
            select(RecipeDag, DagRevision)
            .join(DagRevision, DagRevision.dag_id == RecipeDag.id)
            .where(
                RecipeDag.canonical_uri == node.recipe_uri,
                DagRevision.semver == node.recipe_version,
                DagRevision.content_hash_sha256 == node.recipe_content_hash_sha256,
            )
        )
    ).one_or_none()
    if result is None:
        return None
    dag, revision = result
    if revision_hash(dag, revision) != revision.content_hash_sha256:
        return None
    return dag, revision


async def create_recipe(
    db: AsyncSession,
    client: ConceptClient,
    draft: DagInput,
    author_id: UUID,
    fork_base: DagRevision | None = None,
) -> tuple[RecipeDag, DagRevision]:
    dag = RecipeDag(
        slug=draft.slug,
        canonical_uri=f"lk:dag:{draft.slug}",
        title=draft.title,
        description=draft.description,
        license=draft.license.value,
        parent_dag_id=fork_base.dag_id if fork_base else None,
        fork_base_revision_id=fork_base.id if fork_base else None,
        owner_id=author_id,
    )
    db.add(dag)
    await db.flush()
    revision = await add_revision(
        db, client, dag, draft.graph, draft.base_servings, draft.semver, author_id
    )
    return dag, revision


async def add_revision(
    db: AsyncSession,
    client: ConceptClient,
    dag: RecipeDag,
    graph: Graph,
    base_servings: float,
    semver: str,
    author_id: UUID,
) -> DagRevision:
    latest = await get_revision(db, dag.current_revision_id) if dag.current_revision_id else None
    if latest and Version.parse(semver) <= Version.parse(latest.semver):
        raise fail(409, "VERSION_MUST_ADVANCE", current_semver=latest.semver)

    async def lookup(node: SubRecipe) -> RecipeReference | None:
        found = await find_reference(db, node)
        if found is None:
            return None
        _, child = found
        return RecipeReference(Graph.model_validate(child.graph_jsonb), child.base_servings)

    storage = graph.storage()
    result = await DagLinter(client, lookup).lint(
        Graph.model_validate(storage), base_servings, dag.canonical_uri
    )
    if result.report.errors:
        errors = [issue.model_dump(exclude_none=True) for issue in result.report.errors]
        raise fail(422, errors[0]["code"], errors=errors)
    revision = DagRevision(
        dag_id=dag.id,
        semver=semver,
        base_servings=base_servings,
        graph_jsonb=storage,
        trust_tier=int(result.report.all_concepts_resolved),
        lint_report_jsonb=result.report.model_dump(mode="json", exclude_none=True),
        rollup_nutrition_jsonb=result.nutrition,
        rollup_allergens_jsonb=result.allergens,
        created_by=author_id,
    )
    revision.content_hash_sha256 = revision_hash(dag, revision)
    db.add(revision)
    await db.flush()
    dag.current_revision_id = revision.id
    await db.flush()
    return revision


async def expand_graph(
    db: AsyncSession, dag: RecipeDag, revision: DagRevision, servings: float
) -> Json:
    remaining = MAX_VISITED_NODES

    async def expand(row: DagRevision, target: float, ancestry: tuple[str, ...]) -> Json:
        nonlocal remaining
        remaining -= len(row.graph_jsonb["nodes"])
        if remaining < 0:
            raise DagInputError("SUBRECIPE_GRAPH_LIMIT", "Expanded recipe exceeds the node limit")
        graph = scale_graph(row.graph_jsonb, row.base_servings, target)
        for node in graph["nodes"]:
            if node["type"] != "SUB_RECIPE":
                continue
            ref = SubRecipe.model_validate(node)
            if len(ancestry) > MAX_SUBRECIPE_DEPTH or ref.recipe_uri in ancestry:
                raise fail(409, "SUBRECIPE_REFERENCE_INVALID")
            child = await find_reference(db, ref)
            if child is None:
                raise fail(409, "SUBRECIPE_REFERENCE_INVALID", recipe_uri=ref.recipe_uri)
            child_dag, child_revision = child
            node["expanded_graph"] = await expand(
                child_revision, ref.servings, (*ancestry, child_dag.canonical_uri)
            )
        return graph

    return await expand(revision, servings, (dag.canonical_uri,))


def _node_key(node: Json) -> str:
    return str(node["node_id"])


def _edge_key(edge: Json) -> str:
    return f"{edge['from_node_id']}:{edge['to_node_id']}:{edge['type']}"


GRAPH_KEYS = {"nodes": _node_key, "edges": _edge_key}


def _index(revision: DagRevision, field: str, key: Callable[[Json], str]) -> dict[str, Json]:
    return {key(item): item for item in revision.graph_jsonb[field]}


def merge_content(
    base: DagRevision, target: DagRevision, source: DagRevision
) -> tuple[Graph, float, Json]:
    conflicts = []

    def choose(original: Any, current: Any, proposed: Any, field: str) -> Any:
        if current == original or current == proposed:
            return proposed
        if proposed == original:
            return current
        conflicts.append(field)
        return current

    graph = {}
    diff: Json = {}
    for field, key in GRAPH_KEYS.items():
        original = _index(base, field, key)
        current = _index(target, field, key)
        proposed = _index(source, field, key)
        merged: dict[str, Json] = {}
        for item_id in sorted(original.keys() | current.keys() | proposed.keys()):
            item = choose(
                original.get(item_id),
                current.get(item_id),
                proposed.get(item_id),
                f"{field}.{item_id}",
            )
            if item is not None:
                merged[item_id] = item
        graph[field] = list(merged.values())
        diff[field] = {
            "added": sorted(merged.keys() - current.keys()),
            "removed": sorted(current.keys() - merged.keys()),
            "changed": sorted(
                key for key in merged.keys() & current.keys() if merged[key] != current[key]
            ),
        }
    servings = choose(
        base.base_servings, target.base_servings, source.base_servings, "base_servings"
    )
    if conflicts:
        raise fail(409, "MERGE_CONFLICT", conflicts=conflicts)
    if servings != target.base_servings:
        diff["base_servings"] = {"from": target.base_servings, "to": servings}
    elif all(not any(change.values()) for change in diff.values()):
        raise fail(409, "NO_PULL_REQUEST_CHANGES")
    return Graph.model_validate(graph), float(servings), diff


async def open_pull_request(
    db: AsyncSession,
    dag: RecipeDag,
    payload: PullRequestInput,
    author_id: UUID,
) -> DagPullRequest:
    source = await get_revision(db, payload.source_revision_id)
    fork = await get_dag(db, source.dag_id)
    require_owner(fork, author_id)
    if fork.parent_dag_id != dag.id:
        raise fail(422, "SOURCE_MUST_BE_DIRECT_FORK")
    base = await get_revision(db, fork.fork_base_revision_id)
    target = await get_revision(db, dag.current_revision_id)
    _, _, diff = merge_content(base, target, source)
    pull = DagPullRequest(
        target_dag_id=dag.id,
        source_revision_id=source.id,
        target_base_revision_id=target.id,
        title=payload.title,
        rationale=payload.rationale,
        diff_summary_jsonb=diff,
        opened_by=author_id,
    )
    db.add(pull)
    await db.flush()
    return pull


async def lock_pull_request(
    db: AsyncSession, pull_id: UUID, reviewer_id: UUID
) -> tuple[DagPullRequest, RecipeDag]:
    pull = await db.get(DagPullRequest, pull_id)
    if pull is None:
        raise fail(404, "PULL_REQUEST_NOT_FOUND")
    dag = await get_dag(db, pull.target_dag_id, lock=True)
    require_owner(dag, reviewer_id)
    await db.refresh(pull, with_for_update=True)
    return pull, dag


async def reject_pull_request(db: AsyncSession, pull_id: UUID, reviewer_id: UUID) -> DagPullRequest:
    pull, _ = await lock_pull_request(db, pull_id, reviewer_id)
    if pull.status == "REJECTED":
        return pull
    if pull.status != "OPEN":
        raise fail(409, "PULL_REQUEST_CLOSED")
    pull.status = "REJECTED"
    pull.reviewer_id = reviewer_id
    pull.resolved_at = datetime.now(UTC)
    await db.flush()
    return pull


async def merge_pull_request(
    db: AsyncSession, client: ConceptClient, pull_id: UUID, reviewer_id: UUID
) -> tuple[DagPullRequest, DagRevision]:
    pull, dag = await lock_pull_request(db, pull_id, reviewer_id)
    if pull.status == "MERGED":
        return pull, await get_revision(db, pull.merged_revision_id)
    if pull.status != "OPEN":
        raise fail(409, "PULL_REQUEST_CLOSED")
    if dag.current_revision_id != pull.target_base_revision_id:
        raise fail(409, "STALE_PULL_REQUEST", current_revision_id=str(dag.current_revision_id))
    source = await get_revision(db, pull.source_revision_id)
    fork = await get_dag(db, source.dag_id)
    base = await get_revision(db, fork.fork_base_revision_id)
    target = await get_revision(db, dag.current_revision_id)
    graph, servings, diff = merge_content(base, target, source)
    revision = await add_revision(
        db,
        client,
        dag,
        graph,
        servings,
        str(Version.parse(target.semver).bump_patch()),
        reviewer_id,
    )
    pull.status = "MERGED"
    pull.diff_summary_jsonb = diff
    pull.merged_revision_id = revision.id
    pull.reviewer_id = reviewer_id
    pull.resolved_at = datetime.now(UTC)
    await db.flush()
    return pull, revision


async def rate_revision(
    db: AsyncSession, revision_id: UUID, user_id: UUID, payload: RatingInput
) -> DagRevision:
    revision = await get_revision(db, revision_id, lock=True)
    await db.execute(
        insert(DagRating)
        .values(
            revision_id=revision_id, user_id=user_id, rating=payload.rating, notes=payload.notes
        )
        .on_conflict_do_update(
            constraint="uq_dag_ratings_revision_user",
            set_={"rating": payload.rating, "notes": payload.notes},
        )
    )
    average, count = (
        await db.execute(
            select(func.avg(DagRating.rating), func.count()).where(
                DagRating.revision_id == revision_id
            )
        )
    ).one()
    revision.avg_rating = float(average)
    revision.rating_count = int(count)
    await db.flush()
    return revision
