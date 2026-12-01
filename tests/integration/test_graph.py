import pytest
import sqlalchemy as sa
from sqlalchemy.exc import IntegrityError

from packages.core.models import FormulationIngredientEdge, IngredientNode


def add_edge(db, formulation, parent, child, depth, order=0):
    db.add(
        FormulationIngredientEdge(
            formulation_id=formulation.id,
            parent_node_id=parent.id if parent else None,
            child_node_id=child.id,
            order_index=order,
            depth=depth,
            is_sub_ingredient=parent is not None,
        )
    )
    db.flush()


def test_recursive_composition_and_cycle_prevention(db, formulation):
    soup, broth, salt, mix = [
        IngredientNode(name=n) for n in ("Soup base", "Broth", "Salt", "Seasoning")
    ]
    db.add_all([soup, broth, salt, mix])
    db.flush()
    add_edge(db, formulation, None, soup, 0)
    add_edge(db, formulation, soup, broth, 1)
    add_edge(db, formulation, broth, salt, 2)
    add_edge(db, formulation, soup, mix, 1, 1)
    add_edge(db, formulation, mix, salt, 2)
    rows = db.execute(
        sa.text("""
        WITH RECURSIVE parts(node_id, level) AS (
            SELECT child_node_id, 0 FROM canonical_core.formulation_ingredient_edges
            WHERE formulation_id = :fid AND parent_node_id IS NULL
            UNION ALL
            SELECT edge.child_node_id, parts.level + 1 FROM parts
            JOIN canonical_core.formulation_ingredient_edges edge ON edge.parent_node_id = parts.node_id
            WHERE edge.formulation_id = :fid
        )
        SELECT n.name, p.level FROM parts p JOIN canonical_core.ingredient_nodes n ON p.node_id = n.id
        ORDER BY p.level, n.name"""),
        {"fid": formulation.id},
    ).all()
    assert rows == [("Soup base", 0), ("Broth", 1), ("Seasoning", 1), ("Salt", 2), ("Salt", 2)]
    with pytest.raises(IntegrityError, match="ingredient cycle"), db.begin_nested():
        add_edge(db, formulation, salt, soup, 3)


@pytest.mark.parametrize("isolation", ["READ COMMITTED", "REPEATABLE READ"])
def test_competing_edits_cannot_form_a_cycle(db_engine, isolation):
    """Both writers start with independent roots and try to add opposite edges."""
    from uuid import uuid4

    from sqlalchemy.exc import DBAPIError
    from sqlalchemy.orm import Session

    from packages.core.enums import ItemDomain, LicenseTier
    from packages.core.models import CanonicalProduct, ProductFormulation
    from packages.core.schemas import NutritionProfile

    with Session(db_engine) as setup, setup.begin():
        product = CanonicalProduct(
            slug=uuid4().hex, canonical_name="Fixture", item_domain=ItemDomain.FOOD
        )
        left, right = IngredientNode(name="Left"), IngredientNode(name="Right")
        setup.add_all([left, right, product])
        setup.flush()
        form = ProductFormulation(
            product_id=product.id,
            version_num=1,
            nutrition_jsonb=NutritionProfile().model_dump(),
            storage_profile_jsonb={},
            packaging_hierarchy_jsonb={},
            content_hash="fixture",
            license_tier=LicenseTier.PUBLIC_FACTUAL_CLEAN,
        )
        setup.add(form)
        setup.flush()
        add_edge(setup, form, None, left, 0)
        add_edge(setup, form, None, right, 0, 1)
        fid, lid, rid = form.id, left.id, right.id

    with (
        db_engine.connect().execution_options(isolation_level=isolation) as second,
        Session(second) as later,
    ):
        later_form = later.get(ProductFormulation, fid)
        later_left, later_right = later.get(IngredientNode, lid), later.get(IngredientNode, rid)
        with Session(db_engine) as first, first.begin():
            add_edge(
                first,
                first.get(ProductFormulation, fid),
                first.get(IngredientNode, lid),
                first.get(IngredientNode, rid),
                1,
            )
        with pytest.raises(DBAPIError) as exc:
            add_edge(later, later_form, later_right, later_left, 1)
        assert exc.value.orig.sqlstate == ("23514" if isolation == "READ COMMITTED" else "40001")
