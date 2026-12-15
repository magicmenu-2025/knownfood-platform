"""Representative service profiles for the composer. Actual product facts take precedence."""

from .pairing_engine import Component, Physical, Sensory
from .rheology import Mode


def sides(mode: Mode) -> list[Component]:
    clinical = mode == "clinical_iddsi"
    rows = [
        (2, "Root puree", (82.0, -0.5, 12.0), "plinth", 85.0, 5.8),
        (
            3,
            "Carrot puree" if clinical else "Glazed carrots",
            (45.5, 28.0, 29.8),
            "rosette" if clinical else "baton",
            65.0,
            5.5,
        ),
        (4, "Smooth herb jus", (28.0, 12.0, 14.0), "bridge", 25.0, 5.1),
        (
            5,
            "Smooth tart accent" if clinical else "Pickled shallot",
            (48.0, 36.0, 6.0),
            "accent",
            5.0,
            3.5,
        ),
    ]
    return [
        Component(
            component_id=f"side-{slot}",
            slot=slot,
            name=name,
            mass_g=mass,
            sensory_vector=Sensory(acidity_ph=ph, aromatic_weight=0.4),
            physical_profile=Physical(
                cie_lab=lab,
                morphology=form,
                aw=0.94,
                temp_c=58,
                texture_tier="T3" if clinical or slot != 3 else "T2",
                functional_roles={"aroma", "acid", "color"} if slot == 5 else set(),
            ),
            compounds={"herbal"} if slot == 4 else set(),
        )
        for slot, name, lab, form, mass, ph in rows
    ]
