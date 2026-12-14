from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

Percent = Annotated[float, Field(ge=0, le=100)]
Mass = Annotated[float, Field(gt=0, le=1000000)]
Cookware = Literal[
    "cast_iron_10in",
    "clad_ss_3ply_12in",
    "aluminum_10in",
    "carbon_steel_12in",
    "enameled_ci_6qt",
    "copper_lined_10in",
    "nonstick_ptfe_10in",
    "pyrex_glass_9x13",
]
Salt = Literal["diamond_crystal_kosher", "maldon_flake", "morton_kosher", "fine_table_salt"]


class Payload(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class KitchenContext(Payload):
    elevation_ft: float = Field(0, ge=-1500, le=16000)
    cookware_id: Cookware = "clad_ss_3ply_12in"
    burner_watts: float = Field(1800, gt=0, le=50000)


class Elevation(KitchenContext):
    calculator: Literal["elevation_bp"]


class Pan(KitchenContext):
    calculator: Literal["pan_collapse"]
    preheat_temp_c: float = Field(230, ge=20, le=350)
    water_start_c: float = Field(20, ge=0, le=80)
    surface_water_g: float = Field(24, ge=0, le=5000)


class Lethality(Payload):
    calculator: Literal["fsis_lethality"]
    product: Literal["chicken_5pct_fat", "beef_pork"]
    core_temp_f: float = Field(150, ge=32, le=250)


class Collagen(Payload):
    calculator: Literal["collagen_arrhenius"]
    temp_c: float = Field(90.6, ge=40, le=130)


class Umami(Payload):
    calculator: Literal["yamaguchi_euc"]
    glu_mg_100g: float = Field(100, ge=0, le=100000)
    asp_mg_100g: float = Field(0, ge=0, le=100000)
    imp_mg_100g: float = Field(0, ge=0, le=100000)
    gmp_mg_100g: float = Field(0, ge=0, le=100000)


class Emulsion(Payload):
    calculator: Literal["stokes_emulsion"]
    droplet_radius_um: float = Field(5, gt=0, le=1000)
    viscosity_cp: float = Field(10, gt=0.001, le=1000000)
    density_difference_kg_m3: float = Field(80, ge=0, le=2000)


class Ethanol(Payload):
    calculator: Literal["ethanol_retention"]
    method: Literal["flambe", "stirred_off_heat", "overnight_cold", "simmer"]
    minutes: float = Field(15, ge=0, le=1440)


class SaltConverter(Payload):
    calculator: Literal["salt_converter"]
    salt: Salt
    teaspoons: float = Field(1, ge=0, le=10000)


Simulation = Annotated[
    Elevation | Pan | Lethality | Collagen | Umami | Emulsion | Ethanol | SaltConverter,
    Field(discriminator="calculator"),
]


class Taste(Payload):
    symptom: Literal[
        "flat",
        "salty_hollow",
        "watery",
        "sharp",
        "heavy_cloying",
        "muddy",
        "one_dimensional",
        "greasy_broken",
        "harsh_bitter",
    ]
    dish_weight_g: Mass
    salinity_pct: Percent | None = None
    ph: float | None = Field(None, ge=0, le=14)
    serving_temp_c: float = Field(55, ge=-20, le=100)
