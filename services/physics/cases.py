"""KFF-authored worked plans. All temperatures and holds here are design targets."""

from typing import Any

from services.physics.gate import Dag

# Each row is a material transform: ID, unit operation, primary control, gate and inputs.
CASES = {
    "chicken-pan-sauce": (
        "Pan-seared chicken with shallot pan sauce",
        {"chicken": (2646170, 600), "onion": (790646, 50), "butter": (789828, 30)},
        [
            ("prep", 5, 12, "Measure uniform thickness", ["chicken"], {}),
            ("brine", 1, 1, "Dry pellicle", ["prep"], {}),
            (
                "sear",
                8,
                50,
                "Probe the coldest core to 165 °F for retail service",
                ["brine"],
                {"min_core_temp_f": 165, "hold_seconds": 1, "protein_class": "chicken_5pct_fat"},
            ),
            ("rest", 27, 5, "Probe plateau on a vented rack", ["sear"], {}),
            ("sweat", 6, 115, "Translucent shallots", ["onion"], {}),
            ("mount", 24, 76, "Glossy sauce", ["sweat", "butter"], {"temp_c": 76}),
            ("finish", 28, 60, "Plate sauce beneath the sliced chicken", ["rest", "mount"], {}),
        ],
        {
            "prep": {"wash_raw_poultry": True},
            "sear": {
                "pan_floor_occupancy_pct": 90,
                "wet_unblotted": True,
                "clock_only": True,
                "pull_temp_f": 170,
                "target_final_temp_f": 165,
                "has_minced_garlic": True,
                "temp_c": 165,
                "duration_min": 8,
            },
            "mount": {"temp_c": 100, "soft_herbs": True, "duration_min": 10, "salt_teaspoons": 1},
        },
    ),
    "braised-chuck": (
        "Red wine braised beef chuck",
        {"beef": (2646174, 1300), "carrot": (2258586, 150), "paste": (2685580, 45)},
        [
            ("prep", 5, 10, "Check uniform blocks", ["beef"], {}),
            ("sear", 8, 50, "Brown in batches", ["prep"], {}),
            ("sweat", 6, 115, "Tender mirepoix", ["carrot"], {"tender": True}),
            ("bloom", 21, 60, "Brick red paste", ["sweat", "paste"], {}),
            (
                "braise",
                14,
                70,
                "Probe-tender throughout",
                ["bloom", "sear"],
                {
                    "temp_c": 92,
                    "protein_class": "beef_pork",
                    "min_core_temp_f": 195,
                    "hold_seconds": 1,
                },
            ),
            ("finish", 28, 60, "Garnish with fresh gremolata", ["braise"], {}),
        ],
        {
            "sear": {"pan_floor_occupancy_pct": 95, "wet_unblotted": True},
            "sweat": {
                "firm_roots_or_legumes": True,
                "tender": False,
                "adds_acid_ph": 3.7,
                "has_minced_garlic": True,
                "temp_c": 160,
                "duration_min": 5,
            },
            "braise": {"temp_c": 100, "soft_herbs": True, "duration_min": 75},
            "finish": {"flavor_contrast": False, "acid_finish": False},
        },
    ),
    "mushroom-risotto": (
        "Wild mushroom and Parmigiano risotto",
        {
            "rice": (2512381, 300),
            "mushrooms": (1999629, 350),
            "cheese": (2259795, 80),
            "butter": (789828, 45),
        },
        [
            ("prep", 5, 10, "Reserve surface starch", ["rice"], {}),
            ("saute", 7, 50, "Brown mushroom edges", ["mushrooms"], {}),
            ("simmer", 15, 92, "Tender grains retaining a firm center", ["prep"], {"temp_c": 92}),
            (
                "mount",
                24,
                76,
                "Off-heat mantecatura",
                ["simmer", "cheese", "butter"],
                {"temp_c": 76},
            ),
            ("finish", 28, 60, "Add crisp mushrooms at service", ["mount", "saute"], {}),
        ],
        {
            "prep": {"rinsed_risotto": True},
            "saute": {
                "pan_floor_occupancy_pct": 90,
                "wet_unblotted": True,
                "has_minced_garlic": True,
                "temp_c": 160,
                "duration_min": 4,
            },
            "simmer": {"clock_only": True},
            "mount": {"pre_shredded_cheese": True, "temp_c": 100},
            "finish": {"sealed_crust": True},
        },
    ),
    "roasted-brussels-sprouts": (
        "Roasted Brussels sprouts with garlic",
        {
            "sprouts": (2685575, 900),
            "oil": (748608, 40),
            "garlic": (1104647, 8),
            "salt": (746775, 9),
        },
        [
            ("prep", 5, 10, "Halve and dry sprouts", ["sprouts", "oil", "salt"], {}),
            ("roast", 11, 50, "Single layer, deep mahogany cut faces", ["prep"], {"tender": True}),
            ("bloom", 21, 30, "Pale gold garlic", ["garlic"], {}),
            ("finish", 28, 60, "Glaze off heat", ["roast", "bloom"], {}),
        ],
        {
            "prep": {"salt_teaspoons": 0.5, "firm_roots_or_legumes": True, "adds_acid_ph": 2.5},
            "roast": {
                "pan_floor_occupancy_pct": 95,
                "wet_unblotted": True,
                "clock_only": True,
                "has_minced_garlic": True,
                "temp_c": 177,
                "duration_min": 45,
                "soft_herbs": True,
            },
        },
    ),
    "tomato-basil-soup": (
        "Velvety tomato-basil cream soup",
        {
            "tomatoes": (2685581, 1500),
            "onion": (790646, 140),
            "cream": (2346386, 180),
            "paste": (2685580, 45),
        },
        [
            ("sweat", 6, 110, "Translucent aromatics", ["onion"], {}),
            ("bloom", 21, 75, "Brick-red paste", ["sweat", "paste"], {}),
            ("simmer", 15, 91, "Gentle simmer until tender", ["bloom", "tomatoes"], {}),
            ("blend", 29, 90, "Pass a fine sieve", ["simmer"], {}),
            (
                "temper",
                26,
                60,
                "Smooth cream, no curds",
                ["cream", "blend"],
                {"temp_c": 76, "base_ph": 4.5, "dairy_fat_pct": 36},
            ),
            ("finish", 28, 60, "Add raw basil at service", ["temper"], {}),
        ],
        {
            "sweat": {"has_minced_garlic": True, "temp_c": 160, "duration_min": 5},
            "simmer": {"soft_herbs": True, "duration_min": 30, "temp_c": 100, "starch_pct": 6},
            "temper": {"temp_c": 100, "dairy_fat_pct": 1},
            "finish": {"flavor_contrast": False, "acid_finish": False},
        },
    ),
}


def case_graph(slug: str, flawed: bool = False, servings: int = 4) -> Dag:
    from services.physics.operations import WINDOWS

    _, ingredients, steps, faults = CASES[slug]
    nodes: list[dict[str, Any]] = []
    edges = []
    for key, (fdc, mass) in ingredients.items():
        nodes.append(
            dict(
                type="INGREDIENT",
                node_id=key,
                concept_uri=f"kf:concept:fdc-{fdc}",
                si_unit="g",
                quantity=mass * servings / 4,
            )
        )
    for key, op, control, gate, parents, extra in steps:
        uo = f"UO-{op:02}"
        params = {"controls": {WINDOWS[uo].parameter: control}, "completion_gate": gate, **extra}
        if op in (7, 8, 11):
            params.update(
                pan_floor_occupancy_pct=control,
                pan_surface_temp_c=200,
                wet_unblotted=False,
                preheated=True,
            )
        if flawed:
            params.update(faults.get(key, {}))
        nodes.append(
            dict(
                type="PROCESS",
                node_id=key,
                operation="CUT" if op == 5 else "BLEND" if op == 29 else "COOK",
                hardware_capability="DRY_HEAT"
                if op == 11
                else "MANUAL_PREP"
                if op in (1, 5, 27, 28)
                else "BLEND"
                if op == 29
                else "INDUCTION",
                uo_id=uo,
                process_spec_ref=f"kf:spec:kps-{3200 + op}",
                params=params,
            )
        )
        edges.extend(
            dict(type="PRECEDES", from_node_id=parent, to_node_id=key) for parent in parents
        )
    nodes.append(
        dict(type="CONSUMPTION", node_id="serve", service_mode="IMMEDIATE", servings=servings)
    )
    edges.append(dict(type="PRECEDES", from_node_id=steps[-1][0], to_node_id="serve"))
    return Dag.model_validate(dict(dag_id=f"kf:dag:{slug}@1.0.0", nodes=nodes, edges=edges))


def offline_proposal(intent: str, servings: int, iteration: int) -> Dag:
    for slug, (name, _, _, _) in CASES.items():
        if intent.lower() in {slug, name.lower()}:
            return case_graph(slug, flawed=iteration == 1, servings=servings)
    raise ValueError("Offline synthesis supports the five named monograph cases")
