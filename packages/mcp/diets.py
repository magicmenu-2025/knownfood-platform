"""REST argument schemas for the official Knowing Food MCP server."""

from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ToolInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kitchen_mode: Literal["home", "commercial"] = "home"


class StackTool(ToolInput):
    protocol_slugs: list[str] = Field(min_length=1, max_length=120)
    authority_profile: str | None = None
    patient_context: dict[str, Any] = Field(default_factory=dict)


class ScoreTool(ToolInput):
    product_id_or_gtin: str
    phase_slug: str
    symptom_modifiers: list[str] = Field(default_factory=list)


class RecipeTool(StackTool):
    recipe_slug_or_dag: str | dict[str, Any]
    cooking_evidence: dict[str, Any] = Field(default_factory=dict)


def resolve_diet_stack(args: dict[str, Any]) -> dict[str, Any]:
    """Resolve with the clinical REST API. Preserve unknowns and RD escalation."""
    payload = StackTool.model_validate(args).model_dump()
    payload["authority_profile_code"] = payload.pop("authority_profile")
    return payload


def score_glp1_compatibility(args: dict[str, Any]) -> dict[str, Any]:
    """Score a SKU for the active phase. A missing score cannot establish suitability."""
    request = ScoreTool.model_validate(args)
    if not request.phase_slug.startswith("glp1-phase-") or any(
        not s.startswith("glp1-mod-") for s in request.symptom_modifiers
    ):
        raise ValueError("Expected GLP-1 phase and modifier slugs")
    key = request.product_id_or_gtin
    if not key.isdigit():
        UUID(key)
    return {
        "gtin" if key.isdigit() else "canonical_product_id": key,
        "protocol_slugs": [request.phase_slug, *request.symptom_modifiers],
        "kitchen_mode": request.kitchen_mode,
    }


def evaluate_recipe_for_clinical_stack(args: dict[str, Any]) -> dict[str, Any]:
    """Evaluate cooked nutrition through REST. Missing evidence blocks strict compliance."""
    p = RecipeTool.model_validate(args).model_dump()
    recipe = p.pop("recipe_slug_or_dag")
    p["recipe_id" if isinstance(recipe, str) else "recipe_dag"] = recipe
    p["authority_profile_code"] = p.pop("authority_profile")
    return p


def adapt_recipe_dag_for_diet(args: dict[str, Any]) -> dict[str, Any]:
    """Adapt and re-evaluate through REST. A proposed change cannot certify a kitchen batch."""
    return evaluate_recipe_for_clinical_stack(args)


TOOLS = {
    "resolve_diet_stack": (StackTool, resolve_diet_stack, "resolve-stack"),
    "score_glp1_compatibility": (ScoreTool, score_glp1_compatibility, "evaluate-product"),
    "evaluate_recipe_for_clinical_stack": (
        RecipeTool,
        evaluate_recipe_for_clinical_stack,
        "evaluate-recipe",
    ),
    "adapt_recipe_dag_for_diet": (RecipeTool, adapt_recipe_dag_for_diet, "adapt-recipe"),
}
