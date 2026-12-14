"""Canonical, edition-pinned plating facts and owner-scoped audit requests."""

from typing import Any
from uuid import UUID as UUIDType

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID

from .base import CORE, Base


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


PLATING_TABLES = define_tables(Base.metadata)
