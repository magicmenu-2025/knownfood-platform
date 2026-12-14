"""Wire contracts for plate planning, pass release and provenance."""

from typing import Annotated, Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from packages.core.gastrophysics.state import PlatingState

Ref = Annotated[str, Field(pattern=r"^REF-P(?:0[1-9]|[12][0-9]|3[0-9])$")]


class Output(BaseModel):
    model_config = ConfigDict(extra="allow", allow_inf_nan=False)


class Provenance(Output):
    ref_ids: list[Ref] = Field(min_length=1)
    related_myth_ids: list[str] = Field(default_factory=list)


class Nonconformance(Output):
    type: Literal["KNC"]
    severity: Literal["critical"]
    spec_id: str
    findings: list[str] = Field(min_length=1)
    ref_ids: list[Ref]


class Release(Output):
    status: Literal[
        "SPECIFIED",
        "PASS_READY",
        "PASS_CLINICAL_READY",
        "SERVICEABLE",
        "DEFICIENT",
        "HOLD_AT_PASS",
        "CLINICAL_HARD_BLOCK",
    ]
    pass_release_authorized: bool
    score: int | None = Field(default=None, ge=0, le=100)
    knc_nonconformance: Nonconformance | None = None

    @model_validator(mode="after")
    def check_release(self) -> "Release":
        if self.status == "CLINICAL_HARD_BLOCK" and (
            self.score != 0 or self.knc_nonconformance is None
        ):
            raise ValueError("Hard block requires zero score and a KNC")
        if self.pass_release_authorized != (self.status in ("PASS_READY", "PASS_CLINICAL_READY")):
            raise ValueError("Inconsistent release disposition")
        return self


class PlateNode(Output):
    plating_state: PlatingState | None = None
    op_id: Annotated[str, Field(pattern=r"^PO-(?:0[1-9]|1[0-9]|2[0-5])$")]
    spec_id: str
    action: str
    gate: str
    depends_on: list[str]
    ref_ids: list[Ref] = Field(min_length=1)


class Planned(Release):
    spec_request_id: UUID
    provenance: Provenance
    plating_state: PlatingState | None = None
    template: str | None = None
    spatial_coordinate_map: list[tuple[float, float]] = Field(default_factory=list)
    thermal_survival_window_sec: float | None = None
    visual_audit_checklist: list[str] = Field(default_factory=list)
    selected_vessel: dict[str, Any] | None = None
    rejected_vessels: list[dict[str, Any]] = Field(default_factory=list)
    terminal_plating_dag: list[PlateNode] = Field(default_factory=list)


class Simulated(Output):
    provenance: Provenance


class Audited(Release):
    plating_state: PlatingState | None = None
    visual_sub_scores: dict[str, int] | None = None
    pairing_sub_scores: dict[str, int] | None = None
    visual_score: int | None = Field(default=None, ge=0, le=50)
    cv_extracted_telemetry: dict[str, Any] | None = None
    recovery_protocol: str | None = None
    audit_status: str
    provenance: Provenance


class Violation(Output):
    id: Annotated[str, Field(pattern=r"^AP-(?:0[1-9]|1[0-2])$")]
    component_ids: list[str] = Field(min_length=1)
    severity: Literal["major", "critical"]
    recovery: str
    mechanism: str
    ref_ids: list[Ref]


class PairingReport(Output):
    plate_pairing_score: int = Field(ge=0, le=50)
    pairing_sub_scores: dict[str, int]
    six_law_balance_vector: dict[str, bool]
    anti_pairing_violations: list[Violation]
    dietary_holds: list[str]
    provenance: Provenance


class Composed(PairingReport):
    recommended_plate_slots: list[dict[str, Any]]
    extensions: dict[str, Any]


class ReferenceRecord(Output):
    ref_id: Ref
    title: str
    primary_url_or_doi: str
    license_tier: Literal["PUBLIC_FACTUAL_CLEAN"]
    tier: int = Field(ge=1, le=4)
    replication_caveats: str
    applied_in: list[str]


class MythRecord(Output):
    myth_id: str
    myth_statement: str
    verdict_badge: str
    empirical_truth: str
    kitchen_and_api_rule: str
    ref_ids: list[Ref] = Field(min_length=1)
    linked_spec_ids: list[str]
    linked_routes: list[str]
