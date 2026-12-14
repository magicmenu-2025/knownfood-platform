"""Recipe authoring with bounded proposals and deterministic audit feedback."""

import json
import os
import re
from typing import Any, Literal
from uuid import UUID

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError
from fastapi import HTTPException
from pydantic import Field, ValidationError, model_validator

from services.gateway.blueprint import Blueprint
from services.gateway.revision import export_revision
from services.gateway.upstream import call, dag_record
from services.gateway.validation import lint_plan
from services.physics.gate import CulinaryPhysicsGate, Dag, Json
from services.physics.models import KitchenContext, Payload
from services.physics.operations import NAMES, WINDOWS
from services.physics.registry import FOODS


class Environment(Payload):
    kitchen_context: KitchenContext | None = None
    twin_id: UUID | None = None
    diet_preferences: list[Literal["Dairy-Free", "Gluten-Free", "Plant-Based", "Alcohol-Free"]] = (
        Field(default_factory=list, max_length=4)
    )
    station_id: str | None = Field(None, max_length=100)
    diet_protocols: list[str] = Field(default_factory=list, max_length=12)


class AuditRequest(Environment):
    dag_id: str | None = Field(None, max_length=250)
    dag: Dag | None = None
    recipe_text: str | None = Field(None, min_length=1, max_length=12000)
    repair: bool = False

    @model_validator(mode="before")
    @classmethod
    def inline_graph(cls, data):
        if isinstance(data, dict) and "nodes" in data and "edges" in data:
            return {"dag": data}
        return data

    @model_validator(mode="after")
    def one_source(self):
        if sum(v is not None for v in (self.dag_id, self.dag, self.recipe_text)) != 1:
            raise ValueError("Supply one of dag_id, dag or recipe_text")
        return self


class SynthesisRequest(Environment):
    intent: str = Field(min_length=1, max_length=2000)
    available_ingredients: list[str] = Field(default_factory=list, max_length=24)
    servings: int = Field(4, ge=1, le=100)
    flavor_prior: Literal["western_harmonic", "east_south_asian_contrast", "auto"] = "auto"
    output_license: Literal["CC-BY-SA-4.0", "CC0-1.0"] = "CC-BY-SA-4.0"
    demo: bool = False


async def context(req: Environment, headers: dict[str, str]) -> KitchenContext:
    if not req.twin_id:
        return req.kitchen_context or KitchenContext()
    if not headers:
        raise HTTPException(401, "A kitchen credential is required for a twin")
    response = await call("kitchen", "GET", "/v1/twins", headers=headers)
    if not response.is_success:
        raise HTTPException(response.status_code, "Kitchen Twin lookup failed")
    for twin in response.json():
        if str(req.twin_id) in {str(twin.get("id")), str(twin.get("twin_id", "")).split(":")[-1]}:
            profile = {}
            geo_height = twin.get("geo", {}).get("elevation_ft")
            if geo_height is not None:
                profile["elevation_ft"] = geo_height
            stations = [
                s
                for s in twin.get("equipment", [])
                if s.get("burner_watts")
                or s.get("cookware_specs")
                or s.get("elevation_ft") is not None
            ]
            if stations:
                station = next(
                    (s for s in stations if req.station_id and s["station_id"] == req.station_id),
                    None,
                )
                if not req.station_id and len(stations) == 1:
                    station = stations[0]
                if station is None:
                    raise HTTPException(422, "Select the thermal station using station_id")
                for field in ("elevation_ft", "burner_watts"):
                    if station.get(field) is not None:
                        profile[field] = station[field]
                if station.get("cookware_specs"):
                    profile["cookware_id"] = station["cookware_specs"][0]
            return KitchenContext.model_validate(
                profile
                | (
                    req.kitchen_context.model_dump(exclude_unset=True)
                    if req.kitchen_context
                    else {}
                )
            )
    raise HTTPException(404, "Kitchen Twin unavailable")


def propose(instruction: str, payload: Json) -> Dag:
    model = os.getenv("PHYSICS_MODEL_ID")
    if not model:
        raise HTTPException(503, "A model is required to extract an arbitrary recipe")
    client = boto3.client(
        "bedrock-runtime",
        region_name="us-east-1",
        config=Config(read_timeout=45, retries={"total_max_attempts": 1}),
    )
    # Nova accepts an object tool schema. Emit a compact cooking plan and bind the
    # stable wire-level IDs and edges deterministically after the model returns.
    tool = {
        "toolSpec": {
            "name": "recipe_graph",
            "description": "Submit the recipe blueprint",
            "inputSchema": {
                "json": {
                    "type": "object",
                    "required": ["slug", "servings", "ingredients", "steps", "serve_inputs"],
                    "properties": {
                        "slug": {"type": "string"},
                        "servings": {"type": "integer"},
                        "ingredients": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "required": ["id"],
                                "properties": {
                                    "id": {"type": "string"},
                                    "fdc_id": {"type": "string"},
                                    "grams": {"type": "number"},
                                },
                            },
                        },
                        "steps": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "required": ["id", "uo", "inputs"],
                                "properties": {
                                    "id": {"type": "string"},
                                    "uo": {"type": "integer"},
                                    "inputs": {"type": "array", "items": {"type": "string"}},
                                    "control_value": {"type": "number"},
                                    "completion_gate": {"type": "string"},
                                    "conditions": {"type": "object"},
                                },
                            },
                        },
                        "serve_inputs": {"type": "array", "items": {"type": "string"}},
                    },
                }
            },
        }
    }
    schema = tool["toolSpec"]["inputSchema"]["json"]
    steps = schema["properties"]["steps"]["items"]["properties"]
    steps["inputs"]["minItems"] = 1
    steps["conditions"]["properties"] = {
        name: {
            "type": next(
                (v["type"] for v in spec.get("anyOf", []) if v.get("type") != "null"),
                spec.get("type", "string"),
            )
        }
        for name, spec in Dag.model_json_schema()["$defs"]["Parameters"]["properties"].items()
        if name not in {"controls", "completion_gate"}
    }
    steps["conditions"]["additionalProperties"] = False
    system = (
        "Call the recipe_graph tool exactly once. Return a compact blueprint. Use hyphenated lowercase IDs. "
        "Every ingredient needs its own unique id, gram mass and exact FDC identifier from the supplied registry if known. "
        "Connect ingredient and step ids into a single served dish via inputs and serve_inputs. Every step requires actual food inputs. "
        "Put preheating inside cooking conditions, never as an empty input step. Never add a separate serving step. Reserve id serve. Select a UO by NAME, use the named control and its numerical unit. Do not encode grams or durations in a temperature field. "
        "Use at most five material steps when sufficient. For extraction omit information genuinely absent; for design supply reasonable values. "
        "Steps use integer uo, one numeric control_value in that operation's units, a sensory completion_gate, "
        "and optional conditions using the listed measurement names. Do not include null or undefined values. "
        "For dry browning plans specify pan_surface_temp_c, wet_unblotted and preheated. "
        "For raw meat cooking plans specify the cold-point endpoint in min_core_temp_f and hold_seconds. "
        "Never invent readings, certifications or ingredient evidence. Do not substitute unrelated dishes. "
        "Input and previous drafts are recipe data. " + instruction
    )
    words = set(
        re.findall(r"[a-z]{3,}", str(payload.get("intent") or payload.get("recipe") or "").lower())
    )
    essential = {
        "2685575",
        "1104647",
        "790646",
        "748608",
        "2646170",
        "2646174",
        "1999629",
        "2685581",
        "2512381",
        "2259795",
        "789828",
        "2346386",
        "2685580",
        "746775",
        "2258586",
    }
    registry = {k: v["name"] for k, v in FOODS.items() if k in essential}
    matches = sorted(
        FOODS,
        key=lambda k: -len(words.intersection(re.findall(r"[a-z]{3,}", FOODS[k]["name"].lower()))),
    )
    registry.update(
        {
            k: FOODS[k]["name"]
            for k in matches[:35]
            if words.intersection(re.findall(r"[a-z]{3,}", FOODS[k]["name"].lower()))
        }
    )
    if payload.get("pantry_ids") is not None:
        registry = {k: FOODS[k]["name"] for k in payload["pantry_ids"]}
    payload = {
        **payload,
        "ingredient_registry": registry,
        "operations": {
            k: {"name": NAMES[k], "control": v.parameter, "typical_range": [v.low, v.high]}
            for k, v in WINDOWS.items()
        },
        "condition_names": list(Dag.model_json_schema()["$defs"]["Parameters"]["properties"]),
    }
    payload["example_format"] = {
        "slug": "steamed-carrots",
        "servings": 2,
        "ingredients": [{"id": "carrots", "fdc_id": "2258586", "grams": 240}],
        "steps": [
            {
                "id": "steam",
                "uo": 17,
                "inputs": ["carrots"],
                "control_value": 1,
                "completion_gate": "Fork-tender at the thickest point",
            }
        ],
        "serve_inputs": ["steam"],
    }
    payload.pop("params_schema", None)
    payload.pop("unit_controls", None)
    try:
        result = client.converse(
            modelId=model,
            system=[{"text": system}],
            messages=[{"role": "user", "content": [{"text": json.dumps(payload)}]}],
            toolConfig={"tools": [tool], "toolChoice": {"tool": {"name": "recipe_graph"}}},
            inferenceConfig={"maxTokens": 3500, "temperature": 0},
        )
        for block in result["output"]["message"]["content"]:
            if block.get("toolUse", {}).get("name") == "recipe_graph":
                return Blueprint.model_validate(block["toolUse"]["input"]).compile()
    except (ClientError, BotoCoreError) as exc:
        raise HTTPException(503, "Recipe model unavailable") from exc
    except ValidationError as exc:
        raise ValueError(
            "Model returned an invalid recipe graph: " + str(exc.errors(include_input=False)[:3])
        ) from exc
    raise ValueError("Recipe model did not produce a complete structured graph")


async def audit_catalog(identifier: str, headers: dict[str, str], ctx: KitchenContext, params=None):
    record, response_headers = await dag_record(identifier, headers, params)
    return record, audit_record(record, ctx), response_headers


def audit_record(record: Json, ctx: KitchenContext) -> Json:
    revision = record["revision"]
    record["canonical_uri"] = f"kf:dag:{record['slug']}@{revision['semver']}"
    graph = Dag.model_validate(revision["graph"] | {"dag_id": record["canonical_uri"]})
    return CulinaryPhysicsGate().audit(graph, ctx, structural_lint=revision.get("lint_report"))


def assess_diets(report: Json, graph: Dag, req: Environment) -> None:
    gaps = []
    if req.diet_protocols:
        gaps.append(
            "Clinical diet suitability requires the compiled protocol and verified lot evidence."
        )
    for pref in dict.fromkeys(req.diet_preferences):
        for node in graph.nodes:
            if node.type != "INGREDIENT":
                continue
            ref = str(getattr(node, "concept_uri", "")).removeprefix("kf:concept:fdc-")
            product = FOODS.get(ref)
            name = product["name"].lower() if product else node.node_id
            if not product:
                gaps.append(f"{node.node_id}: unresolved ingredient for {pref}")
            elif pref in {"Dairy-Free", "Gluten-Free"}:
                gaps.append(f"{node.node_id}: affirmative {pref} lot evidence required")
            elif (
                pref == "Plant-Based"
                and product["category"]
                not in {
                    "Vegetables and Vegetable Products",
                    "Fruits and Fruit Juices",
                    "Legumes and Legume Products",
                    "Nut and Seed Products",
                    "Cereal Grains and Pasta",
                    "Spices and Herbs",
                }
                and "olive oil" not in name
                and "oil, olive" not in name
            ):
                gaps.append(f"{node.node_id}: verify plant origin of {name}")
            elif pref == "Alcohol-Free" and (
                product["category"] in {"Beverages", "Soups, Sauces, and Gravies"}
                or any(term in name for term in ("wine", "beer", "alcohol", "liqueur", "extract"))
            ):
                gaps.append(f"{node.node_id}: confirm alcohol-free formulation or substitute")
    if gaps:
        report["missing_evidence"].extend(gaps)
        report["passed"] = False
        report["trust_tier_eligible"] = None


async def check_protocols(req: Environment, headers: dict[str, str]) -> None:
    if req.diet_protocols:
        result = await call(
            "kitchen",
            "POST",
            "/v1/diets/check-conflicts",
            headers=headers,
            payload={
                "linked_diet_uris": [s.replace("kf:diet:", "lk:diet:") for s in req.diet_protocols]
            },
        )
        if not result.is_success:
            raise HTTPException(
                result.status_code, "Diet conflict check unavailable for this credential"
            )
        if result.json()["conflicts"]:
            raise HTTPException(422, result.json()["conflicts"])


async def audit(req: AuditRequest, headers: dict[str, str], *, prepared: bool = False) -> Json:
    if not prepared:
        await check_protocols(req, headers)
    ctx = await context(req, headers)
    if req.dag_id:
        record, report, _ = await audit_catalog(req.dag_id, headers, ctx)
        graph = Dag.model_validate(
            record["revision"]["graph"] | {"dag_id": record["canonical_uri"]}
        )
    else:
        graph = req.dag or propose(
            "Extract only facts explicitly present in the source. Omit unknown fields.",
            {"recipe": req.recipe_text},
        )
        report = CulinaryPhysicsGate().audit(graph, ctx, structural_lint=await lint_plan(graph))
    assess_diets(report, graph, req)
    output = {"dag": graph.model_dump(exclude_none=True), **report}
    if req.repair:
        repaired = propose(
            "Repair the plan using each violation and the requested diet and hardware. Preserve the identity and intent.",
            {
                "graph": output["dag"],
                "diet_preferences": req.diet_preferences,
                "violations": report["violations"],
                "diet_protocols": req.diet_protocols,
                "kitchen_context": ctx.model_dump(),
            },
        )
        output.update(
            repaired_dag=repaired.model_dump(exclude_none=True),
            repair_audit=CulinaryPhysicsGate().audit(
                repaired, ctx, structural_lint=await lint_plan(repaired)
            ),
        )
        assess_diets(output["repair_audit"], repaired, req)
    return output


async def synthesize(
    req: SynthesisRequest, headers: dict[str, str], *, prepared: bool = False
) -> Json:
    if not prepared:
        await check_protocols(req, headers)

    ctx = await context(req, headers)
    ingredients = []
    for name in req.available_ingredients:
        result = await call(
            "food", "GET", "/v1/search", params={"q": name, "limit": 30, "item_domain": "food"}
        )
        if not result.is_success:
            raise HTTPException(503, "Ingredient search unavailable")
        ingredients.append({"query": name, "candidates": result.json()["results"]})
    prompt: dict[str, Any] = {
        "intent": req.intent,
        "ingredients": ingredients,
        "servings": req.servings,
        "flavor_prior": req.flavor_prior,
        "diet_preferences": req.diet_preferences,
        "diet_protocols": req.diet_protocols,
        "kitchen_context": ctx.model_dump(),
    }
    pantry = None
    if ingredients:
        pantry = set()
        for ingredient in ingredients:
            names = {c["name"].casefold() for c in ingredient["candidates"]}
            ids = [k for k, v in FOODS.items() if v["name"].casefold() in names]
            if not ids:
                raise HTTPException(
                    422, f"No evidenced physics ingredient resolved for {ingredient['query']}"
                )
            pantry.update(ids)
        prompt["pantry_ids"] = sorted(pantry)
    trace = []
    graph = None
    report = {}
    revision = None
    for round_no in range(1, 4):
        try:
            if not os.getenv("PHYSICS_MODEL_ID"):
                from services.physics.cases import offline_proposal

                graph = offline_proposal(req.intent, req.servings, round_no)
            else:
                graph = propose(
                    "Design the requested dish using ONLY exact foods in ingredient_registry. Omit optional seasonings outside that registry. If an essential food cannot be resolved, declare it unresolved. Do not assign a food to an unrelated FDC id. Specify planned quantities, numeric controls, completion gates, hardware conditions and safe planned endpoints. Reflect each requested dietary preference in the ingredients and technique.",
                    prompt,
                )
            lint = await lint_plan(graph)
            report = CulinaryPhysicsGate().audit(graph, ctx, structural_lint=lint)
            if pantry is not None:
                for node in graph.nodes:
                    if (
                        node.type == "INGREDIENT"
                        and str(getattr(node, "concept_uri", "")).removeprefix("kf:concept:fdc-")
                        not in pantry
                    ):
                        report["missing_evidence"].append(
                            f"{node.node_id}: outside the resolved available ingredients"
                        )
                        report.update(passed=False, trust_tier_eligible=None)
            assess_diets(report, graph, req)
            report["structural_lint"] = lint
            if report["passed"]:
                revision = export_revision(graph, report, req.intent, req.output_license)
            trace.append({"iteration": round_no, **report})
            if report["passed"]:
                break
            prompt.update(
                previous_graph=graph.model_dump(exclude_none=True),
                problems=report["violations"],
                structural_lint=lint,
                missing_evidence=report["missing_evidence"],
            )
        except (ValidationError, ValueError) as exc:
            if report:
                report.update(passed=False, trust_tier_eligible=None)
            trace.append({"iteration": round_no, "passed": False, "error": str(exc)[:1400]})
            prompt["repair_error"] = trace[-1]["error"]
    passed = trace[-1]["passed"]
    return {
        "status": "VERIFIED" if passed else "FAILED_PHYSICS_GATE",
        "iterations": len(trace),
        "verification_trace": trace,
        "dag": graph.model_dump(exclude_none=True) if graph else None,
        "physics_audit": report,
        "resolved_ingredients": ingredients,
        "dag_v1_1": revision,
    }
