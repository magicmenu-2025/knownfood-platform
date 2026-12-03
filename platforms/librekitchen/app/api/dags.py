from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.clients.knownfood import ConceptClient
from app.db.models import DagPullRequest, DagRevision, Json, RecipeDag
from app.db.session import get_db
from app.middleware.metering import Principal, require_principal, waive_contribution
from app.services.dag_linter import ALLERGENS
from app.services.dag_models import (
    AttestationInput,
    DagInput,
    ForkInput,
    PullRequestInput,
    RatingInput,
    RevisionInput,
    Verification,
    validate_semver,
)
from app.services.dag_scaler import scale_graph
from app.services.dag_service import (
    add_revision,
    create_recipe,
    expand_graph,
    fail,
    get_dag,
    get_revision,
    merge_pull_request,
    open_pull_request,
    rate_revision,
    reject_pull_request,
    require_owner,
)
from app.services.trust_service import TrustService

router = APIRouter(prefix="/v1", tags=["Recipe commons"])
DB = Annotated[AsyncSession, Depends(get_db)]
Actor = Annotated[Principal, Depends(require_principal)]


def get_knownfood(request: Request) -> ConceptClient:
    client: ConceptClient = request.app.state.knownfood
    return client


KnownFood = Annotated[ConceptClient, Depends(get_knownfood)]


def revision_view(revision: DagRevision, *, graph: Json | None = None) -> Json:
    return {
        "id": revision.id,
        "dag_id": revision.dag_id,
        "semver": revision.semver,
        "content_hash_sha256": revision.content_hash_sha256,
        "base_servings": revision.base_servings,
        "graph": revision.graph_jsonb if graph is None else graph,
        "trust_tier": revision.trust_tier,
        "lint_report": revision.lint_report_jsonb,
        "nutrition_per_serving": revision.rollup_nutrition_jsonb,
        "allergens": revision.rollup_allergens_jsonb,
        "avg_rating": revision.avg_rating,
        "rating_count": revision.rating_count,
        "created_by": revision.created_by,
        "created_at": revision.created_at,
    }


def dag_view(dag: RecipeDag, revision: DagRevision, *, graph: Json | None = None) -> Json:
    return {
        "id": dag.id,
        "slug": dag.slug,
        "canonical_uri": dag.canonical_uri,
        "title": dag.title,
        "description": dag.description,
        "parent_dag_id": dag.parent_dag_id,
        "fork_base_revision_id": dag.fork_base_revision_id,
        "current_revision_id": dag.current_revision_id,
        "license": dag.license,
        "owner_id": dag.owner_id,
        "created_at": dag.created_at,
        "revision": revision_view(revision, graph=graph),
    }


def pull_view(pull: DagPullRequest) -> Json:
    return {
        "id": pull.id,
        "target_dag_id": pull.target_dag_id,
        "source_revision_id": pull.source_revision_id,
        "target_base_revision_id": pull.target_base_revision_id,
        "merged_revision_id": pull.merged_revision_id,
        "title": pull.title,
        "rationale": pull.rationale,
        "status": pull.status,
        "diff_summary": pull.diff_summary_jsonb,
        "opened_by": pull.opened_by,
        "reviewer_id": pull.reviewer_id,
        "created_at": pull.created_at,
        "resolved_at": pull.resolved_at,
    }


@router.post("/dags", status_code=201)
async def create_dag(payload: DagInput, db: DB, actor: Actor, client: KnownFood) -> Json:
    async with db.begin():
        dag, revision = await create_recipe(db, client, payload, actor.id)
    return dag_view(dag, revision)


@router.get("/dags")
async def list_dags(
    db: DB,
    q: Annotated[str | None, Query(max_length=200)] = None,
    min_trust_tier: Annotated[int, Query(ge=0, le=3)] = 0,
    free_from_allergens: Annotated[list[str] | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Json:
    query = (
        select(RecipeDag, DagRevision)
        .join(DagRevision, RecipeDag.current_revision_id == DagRevision.id)
        .where(DagRevision.trust_tier >= min_trust_tier)
    )
    if q:
        query = query.where(
            or_(
                RecipeDag.title.icontains(q, autoescape=True),
                RecipeDag.slug.icontains(q, autoescape=True),
                RecipeDag.description.icontains(q, autoescape=True),
            )
        )
    allergens = {
        allergen.strip().lower().replace("-", "_")
        for value in free_from_allergens or []
        for allergen in value.split(",")
    }
    if invalid := allergens - set(ALLERGENS):
        raise fail(422, "UNKNOWN_ALLERGEN", allergens=sorted(invalid))
    if allergens:
        query = query.where(
            DagRevision.rollup_allergens_jsonb.contains(
                dict.fromkeys(sorted(allergens), "FREE_FROM")
            )
        )
    rows = await db.execute(query.order_by(RecipeDag.slug).limit(limit).offset(offset))
    return {
        "items": [dag_view(dag, revision) for dag, revision in rows],
        "limit": limit,
        "offset": offset,
    }


@router.get("/dags/{slug_or_id}")
async def read_dag(
    slug_or_id: str,
    db: DB,
    semver: Annotated[str | None, Query(max_length=100)] = None,
    servings: Annotated[float | None, Query(gt=0, allow_inf_nan=False)] = None,
    expand_subrecipes: bool = False,
) -> Json:
    dag = await db.scalar(select(RecipeDag).where(RecipeDag.slug == slug_or_id))
    if dag is None:
        try:
            dag_id = UUID(slug_or_id)
        except ValueError as error:
            raise fail(404, "DAG_NOT_FOUND") from error
        dag = await get_dag(db, dag_id)
    if semver is None:
        revision = await get_revision(db, dag.current_revision_id)
    else:
        revision_row = await db.scalar(
            select(DagRevision).where(DagRevision.dag_id == dag.id, DagRevision.semver == semver)
        )
        if revision_row is None:
            raise fail(404, "REVISION_NOT_FOUND")
        revision = revision_row
    target = revision.base_servings if servings is None else servings
    graph = None
    if expand_subrecipes:
        graph = await expand_graph(db, dag, revision, target)
    elif servings is not None:
        graph = scale_graph(revision.graph_jsonb, revision.base_servings, target)
    view = dag_view(dag, revision, graph=graph)
    if graph is not None:
        view["revision"]["servings"] = target
    return view


@router.post("/dags/{dag_id}/revisions", status_code=201)
async def create_revision(
    dag_id: UUID, payload: RevisionInput, db: DB, actor: Actor, client: KnownFood
) -> Json:
    async with db.begin():
        dag = await get_dag(db, dag_id, lock=True)
        require_owner(dag, actor.id)
        revision = await add_revision(
            db, client, dag, payload.graph, payload.base_servings, payload.semver, actor.id
        )
    return revision_view(revision)


@router.post("/dags/{dag_id}/forks", status_code=201)
async def create_fork(
    dag_id: UUID, payload: ForkInput, db: DB, actor: Actor, client: KnownFood
) -> Json:
    async with db.begin():
        parent = await get_dag(db, dag_id)
        if payload.semver is None:
            source = await get_revision(db, parent.current_revision_id)
        else:
            try:
                version = validate_semver(payload.semver)
            except ValueError as error:
                raise fail(422, "INVALID_SEMVER") from error
            source_version = await db.scalar(
                select(DagRevision).where(
                    DagRevision.dag_id == parent.id, DagRevision.semver == version
                )
            )
            if source_version is None:
                raise fail(404, "REVISION_NOT_FOUND")
            source = source_version
        draft = DagInput.model_validate(
            {
                "slug": payload.slug,
                "title": parent.title if payload.title is None else payload.title,
                "description": parent.description
                if payload.description is None
                else payload.description,
                "license": parent.license,
                "graph": source.graph_jsonb,
                "base_servings": source.base_servings,
                "semver": source.semver,
            }
        )
        dag, revision = await create_recipe(db, client, draft, actor.id, fork_base=source)
    return dag_view(dag, revision)


@router.post("/dags/{dag_id}/pull-requests", status_code=201)
async def create_pull_request(
    dag_id: UUID, payload: PullRequestInput, db: DB, actor: Actor
) -> Json:
    async with db.begin():
        dag = await get_dag(db, dag_id, lock=True)
        pull = await open_pull_request(db, dag, payload, actor.id)
    return pull_view(pull)


@router.get("/dags/{dag_id}/pull-requests")
async def list_pull_requests(
    dag_id: UUID,
    db: DB,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Json:
    await get_dag(db, dag_id)
    rows = await db.scalars(
        select(DagPullRequest)
        .where(DagPullRequest.target_dag_id == dag_id)
        .order_by(DagPullRequest.created_at.desc(), DagPullRequest.id)
        .limit(limit)
        .offset(offset)
    )
    return {"items": [pull_view(row) for row in rows], "limit": limit, "offset": offset}


@router.post("/pull-requests/{pr_id}/merge")
async def merge(pr_id: UUID, db: DB, actor: Actor, client: KnownFood, request: Request) -> Json:
    async with db.begin():
        pull, revision = await merge_pull_request(db, client, pr_id, actor.id)
    waive_contribution(request)
    return {**pull_view(pull), "revision": revision_view(revision)}


@router.post("/pull-requests/{pr_id}/reject")
async def reject(pr_id: UUID, db: DB, actor: Actor) -> Json:
    async with db.begin():
        pull = await reject_pull_request(db, pr_id, actor.id)
    return pull_view(pull)


@router.post("/revisions/{rev_id}/ratings")
async def rate(rev_id: UUID, payload: RatingInput, db: DB, actor: Actor) -> Json:
    async with db.begin():
        revision = await rate_revision(db, rev_id, actor.id, payload)
    return {
        "revision_id": revision.id,
        "avg_rating": revision.avg_rating,
        "rating_count": revision.rating_count,
    }


@router.post("/revisions/{rev_id}/attest", status_code=201)
async def attest(
    rev_id: UUID, payload: AttestationInput, db: DB, actor: Actor, request: Request
) -> Json:
    async with db.begin():
        revision, attestation = await TrustService(db).attest(rev_id, actor.id, payload)
    waive_contribution(request)
    return {
        "revision_id": revision.id,
        "trust_tier": revision.trust_tier,
        "attestation_id": attestation.id,
        "signed_at": attestation.signed_at,
    }


@router.get("/revisions/{rev_id}/verify")
async def verify(rev_id: UUID, db: DB) -> Verification:
    return await TrustService(db).verify(rev_id)
