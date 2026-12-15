"""Canonical, edition-pinned plating facts and owner-scoped audit requests."""

import hashlib
import json
from pathlib import Path
from typing import Any
from uuid import UUID as PyUUID
from uuid import UUID as UUIDType

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None
CORE = "canonical_core"


def define_tables(metadata: sa.MetaData) -> dict[str, sa.Table]:
    def key(name: str) -> sa.Column[str]:
        return sa.Column(name, sa.String, primary_key=True)

    def evidence() -> sa.Column[UUIDType]:
        return sa.Column(
            "evidence_id",
            UUID(as_uuid=True),
            sa.ForeignKey(f"{CORE}.evidence_artifacts.id"),
            nullable=False,
        )

    def strings(name: str) -> sa.Column[list[str]]:
        return sa.Column(name, ARRAY(sa.Text), nullable=False)

    def facts() -> sa.Column[object]:
        return sa.Column("payload", JSONB, nullable=False)

    tables = {}

    def add(name: str, *columns: sa.Column[Any] | sa.CheckConstraint) -> None:
        tables[name] = sa.Table(name, metadata, *columns, schema=CORE)

    add(
        "evidence_references",
        key("ref_id"),
        sa.Column("tier", sa.Integer, nullable=False),
        *(
            sa.Column(field, sa.Text, nullable=False)
            for field in (
                "title",
                "authors",
                "publication",
                "primary_url_or_doi",
                "fundamentals_covered",
                "priority_tier",
                "empirical_strength",
                "replication_caveats",
                "license_tier",
                "computational_utility",
            )
        ),
        sa.Column("year", sa.Integer, nullable=False),
        strings("topic_clusters"),
        facts(),
        evidence(),
        sa.CheckConstraint(
            "license_tier IN ('PUBLIC_DOMAIN_US_GOV','PUBLIC_FACTUAL_CLEAN','BRAND_CONTRIBUTED_COMMERCIAL')"
        ),
        sa.CheckConstraint("tier BETWEEN 1 AND 4"),
    )
    add(
        "debunked_myths",
        key("myth_id"),
        *(
            sa.Column(k, sa.Text, nullable=False)
            for k in (
                "domain",
                "myth_statement",
                "verdict_badge",
                "empirical_truth",
                "kitchen_and_api_rule",
            )
        ),
        *(strings(k) for k in ("linked_spec_ids", "linked_rule_ids", "linked_routes", "ref_ids")),
        facts(),
        evidence(),
    )
    for name, id_ in [
        ("plating_operations", "op_id"),
        ("pairing_rules", "rule_id"),
        ("vessel_profiles", "sku"),
        ("pigment_reference_profiles", "name"),
        ("plate_audit_fixtures", "case_id"),
    ]:
        extra: list[sa.Column[Any]] = []
        if name == "plating_operations":
            extra = [
                sa.Column("control_params", JSONB, nullable=False),
                sa.Column("completion_gates", JSONB, nullable=False),
                sa.Column("recovery_protocols", JSONB, nullable=False),
                strings("upstream_uo"),
                strings("myth_ids"),
            ]
        elif name == "pairing_rules":
            extra = [strings("myth_ids")]
        add(
            name,
            key(id_),
            *extra,
            strings("ref_ids"),
            facts(),
            evidence(),
            sa.CheckConstraint("cardinality(ref_ids)>0"),
        )
    add(
        "plating_requests",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "api_key_id", UUID(as_uuid=True), sa.ForeignKey(f"{CORE}.api_keys.id"), nullable=False
        ),
        facts(),
    )
    return tables


EDITION_SHA = "4425236b364993fb4be0368f5372ce0a5ffc686bfb4f04bf8ca1f9945c91ffea"
EVIDENCE_ID = PyUUID("24cb7518-a074-4ebb-84e1-1d07fdf16740")


def upgrade() -> None:
    conn = op.get_bind()
    metadata = sa.MetaData()
    for name in ("api_keys", "evidence_artifacts"):
        sa.Table(name, metadata, sa.Column("id", UUID, primary_key=True), schema=CORE)
    tables = define_tables(metadata)
    for table in tables.values():
        table.create(conn)
    artifact = Path(__file__).resolve().parents[2] / "gastrophysics/catalog-v1.json"
    body = artifact.read_bytes()
    if hashlib.sha256(body).hexdigest() != EDITION_SHA:
        raise ValueError("Plating edition checksum mismatch")
    d = json.loads(body)
    conn.execute(
        sa.text("""INSERT INTO canonical_core.evidence_artifacts
        (id,source_system,source_url,s3_raw_key,license_tier,retrieved_at,raw_excerpt_jsonb,checksum)
        VALUES (:id,'knowingfood_stack2','https://knowing.food/specs/stack2/khb-0004',:key,
        'PUBLIC_FACTUAL_CLEAN','2026-12-14T00:00:00Z','{"edition":"KHB-0004","rev":"NC"}',:sha)
        ON CONFLICT (id) DO NOTHING"""),
        dict(id=EVIDENCE_ID, key=f"gastrophysics/{EDITION_SHA}.json", sha=EDITION_SHA),
    )
    for name, collection, source_key in [
        ("evidence_references", "references", "ref_id"),
        ("debunked_myths", "myths", "myth_id"),
        ("plating_operations", "operations", "op_id"),
        ("pairing_rules", "rules", "id"),
        ("vessel_profiles", "vessel_profiles", "sku"),
        ("pigment_reference_profiles", "pigments", "name"),
        ("plate_audit_fixtures", "cases", "id"),
    ]:
        table = tables[name]
        primary = next(iter(table.primary_key)).name
        for record in d[collection]:
            fields = {k: v for k, v in record.items() if k in table.c}
            fields.update(
                {primary: record[source_key], "payload": record, "evidence_id": EVIDENCE_ID}
            )
            conn.execute(table.insert().values(**fields))


def downgrade() -> None:
    # Canonical evidence is append-only, including across a downgrade and re-upgrade.
    for name in (
        "plating_requests",
        "plate_audit_fixtures",
        "pigment_reference_profiles",
        "vessel_profiles",
        "pairing_rules",
        "plating_operations",
        "debunked_myths",
        "evidence_references",
    ):
        op.drop_table(name, schema=CORE)
