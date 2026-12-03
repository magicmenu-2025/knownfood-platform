import hashlib
import json
import re
from decimal import Decimal
from typing import Annotated, Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, FiniteFloat, JsonValue, model_validator
from semver import Version

from app.db.models import DagRevision, RecipeDag
from openfood_schemas.dag import (
    ConsumptionNode,
    HardwareCapability,
    IngredientNode,
    License,
    PrecedesEdge,
    ProcessNode,
    SubRecipeNode,
    SubstituteEdge,
    WindowEdge,
)

SLUG_PATTERN = r"^[a-z0-9]+(?:-[a-z0-9]+)*$"
HASH_PATTERN = r"^[0-9a-f]{64}$"
VENDOR_SKU = re.compile(
    r"kf:sku:|(?<![a-z0-9])(?:sysco|us[\s_-]*foods|pfg|kroger|gtin|upc)(?![a-z])", re.I
)
BRAND = re.compile(r"rational|vulcan|thermoworks|hobart|convotherm", re.I)
POSITIVE = Annotated[FiniteFloat, Field(gt=0)]


class DagInputError(ValueError):
    def __init__(self, code: str, message: str, node_id: str | None = None) -> None:
        super().__init__(message)
        self.detail = {"code": code, "message": message}
        if node_id is not None:
            self.detail["node_id"] = node_id


class InputModel(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Ingredient(IngredientNode):
    model_config = ConfigDict(allow_inf_nan=False)

    scaling_exponent: FiniteFloat | None = None
    mass_g_per_each: POSITIVE | None = None
    required_certifications: list[Annotated[str, Field(pattern=SLUG_PATTERN)]] = Field(
        default_factory=list
    )


class Process(ProcessNode):
    model_config = ConfigDict(allow_inf_nan=False)

    yield_factor: FiniteFloat | None = None
    output_mass_g: POSITIVE | None = None
    scaling_exponent: FiniteFloat | None = None
    exit_criteria: dict[str, JsonValue] | None = None


class SubRecipe(SubRecipeNode):
    model_config = ConfigDict(allow_inf_nan=False)

    scaling_exponent: FiniteFloat | None = None


class Consumption(ConsumptionNode):
    reheat_equipment: (
        Literal[
            "microwave_only", "MICROWAVE", "OVEN", "STOVETOP", "STEAM", "HOT_WATER_BATH", "NONE"
        ]
        | None
    ) = None
    model_config = ConfigDict(allow_inf_nan=False)

    hardware_capability: HardwareCapability | None = None
    exit_criteria: dict[str, JsonValue] | None = None


class Precedes(PrecedesEdge):
    carries_mass: bool = True


class Window(WindowEdge):
    carries_mass: bool = True


class Substitute(SubstituteEdge):
    model_config = ConfigDict(allow_inf_nan=False)

    rd_verified: bool = False
    culinary_fidelity_score: Annotated[float, Field(ge=0, le=1)] = 0.0
    notes: Annotated[str, Field(max_length=1000)] | None = None


Node = Annotated[Ingredient | Process | SubRecipe | Consumption, Field(discriminator="type")]
Edge = Annotated[Precedes | Window | Substitute, Field(discriminator="type")]


class Graph(InputModel):
    nodes: list[Node] = Field(min_length=1, max_length=1000)
    edges: list[Edge] = Field(max_length=5000)

    @model_validator(mode="before")
    @classmethod
    def check_identifiers(cls, value: Any) -> Any:
        if not isinstance(value, dict) or not isinstance(value.get("nodes"), list):
            return value
        for node in value["nodes"]:
            if not isinstance(node, dict):
                continue
            concept = node.get("concept_uri")
            capability = node.get("hardware_capability")
            node_id = node.get("node_id")
            if node.get("type") == "INGREDIENT" and isinstance(concept, str):
                if VENDOR_SKU.search(concept) or re.fullmatch(r"[0-9]{8}|[0-9]{12,14}", concept):
                    raise DagInputError(
                        "FORBIDDEN_VENDOR_SKU", "Use an abstract ingredient concept URI", node_id
                    )
            if isinstance(capability, str) and BRAND.search(capability):
                raise DagInputError(
                    "FORBIDDEN_BRAND_HARDWARE", "Use an abstract hardware capability", node_id
                )
        return value

    def storage(self) -> dict[str, Any]:
        data = self.model_dump(mode="json", exclude_defaults=True)
        data["nodes"].sort(key=lambda node: node["node_id"])
        data["edges"].sort(
            key=lambda edge: (edge["from_node_id"], edge["to_node_id"], edge["type"])
        )
        for node in data["nodes"]:
            if "required_certifications" in node:
                node["required_certifications"] = sorted(set(node["required_certifications"]))
        return data


def validate_semver(value: str) -> str:
    return str(Version.parse(value))


class RevisionInput(InputModel):
    semver: Annotated[str, Field(min_length=5, max_length=100)] = "1.0.0"
    base_servings: POSITIVE
    graph: Graph

    @model_validator(mode="after")
    def validate_version(self) -> "RevisionInput":
        validate_semver(self.semver)
        return self


class DagInput(RevisionInput):
    slug: Annotated[str, Field(pattern=SLUG_PATTERN, max_length=120)]
    title: Annotated[str, Field(min_length=1, max_length=200)]
    description: Annotated[str, Field(max_length=10000)] = ""
    license: License = License.cc_by_sa_4_0


class ForkInput(InputModel):
    slug: Annotated[str, Field(pattern=SLUG_PATTERN, max_length=120)]
    title: Annotated[str, Field(min_length=1, max_length=200)] | None = None
    description: Annotated[str, Field(max_length=10000)] | None = None
    semver: Annotated[str, Field(min_length=5, max_length=100)] | None = None


class PullRequestInput(InputModel):
    source_revision_id: UUID
    title: Annotated[str, Field(min_length=1, max_length=200)]
    rationale: Annotated[str, Field(min_length=1, max_length=10000)]


class RatingInput(InputModel):
    rating: Annotated[int, Field(ge=1, le=5, strict=True)]
    notes: Annotated[str, Field(max_length=4000)] | None = None


class AttestationInput(InputModel):
    scope_jsonb: dict[str, JsonValue]
    signature_b64: Annotated[str, Field(min_length=86, max_length=88)]
    public_key_pem: Annotated[str, Field(max_length=1024)] | None = None
    signer_id: UUID | None = None
    signer_role: Annotated[str, Field(max_length=80)] | None = None


class LintIssue(InputModel):
    code: str
    message: str
    node_id: str | None = None


class LintReport(InputModel):
    errors: list[LintIssue] = Field(default_factory=list)
    warnings: list[LintIssue] = Field(default_factory=list)
    all_concepts_resolved: bool = True


class Verification(InputModel):
    revision_id: UUID
    valid: bool
    content_hash_valid: bool
    trust_tier: Literal[0, 1, 2, 3]
    effective_trust_tier: Literal[0, 1, 2, 3]
    valid_attestations: int
    active_attestations: int


def canonical_json(data: Any) -> str:
    def normalize(value: Any) -> Any:
        # PostgreSQL JSONB may round-trip integral floats as ints, including negative zero.
        if isinstance(value, float) and value.is_integer():
            return int(Decimal(str(value)))
        if isinstance(value, dict):
            return {key: normalize(item) for key, item in value.items()}
        if isinstance(value, list):
            return [normalize(item) for item in value]
        return value

    return json.dumps(
        normalize(data), sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    )


def revision_hash(dag: RecipeDag, revision: DagRevision) -> str:
    envelope = {
        "recipe_uri": dag.canonical_uri,
        "title": dag.title,
        "description": dag.description,
        "license": dag.license,
        "semver": revision.semver,
        "base_servings": revision.base_servings,
        "graph": revision.graph_jsonb,
    }
    return hashlib.sha256(canonical_json(envelope).encode()).hexdigest()
