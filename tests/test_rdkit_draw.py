"""RDKit SVG drawings for terms and steps. Headless — no Manim."""

from chemanimate.demos.cielo_chemistry import LIME, WATER
from chemanimate.demos.cielo_fumarate_chemistry import CRYSTAL_STEP, SALT_STEP
from chemanimate.drawing.rdkit_draw import reaction_from_step, step_to_svg, term_to_svg
from chemanimate.models import Term, transform


def test_term_to_svg_is_an_svg():
    svg = term_to_svg(WATER)
    assert "<svg" in svg
    assert "path" in svg


def test_term_to_svg_draws_inorganic_hydrogens():
    svg = term_to_svg(WATER)
    assert "atom-0" in svg
    assert svg.count("bond-") >= 2


def test_term_to_svg_draws_lime_fragments():
    svg = term_to_svg(LIME)
    assert "<svg" in svg
    assert svg.count("<path") > 4


def test_step_to_svg_draws_reactants_arrow_and_products():
    svg = step_to_svg(CRYSTAL_STEP)
    assert "<svg" in svg
    assert svg.count("<path") > term_to_svg(CRYSTAL_STEP.reactants[0]).count("<path")
    reaction = reaction_from_step(CRYSTAL_STEP)
    assert reaction.GetNumReactantTemplates() == len(CRYSTAL_STEP.reactants)
    assert reaction.GetNumProductTemplates() == len(CRYSTAL_STEP.products)


def test_step_to_svg_uses_real_mols_not_smarts_queries():
    """Mapped SMARTS would draw generic [N:1] atoms, not mescaline."""
    svg = step_to_svg(SALT_STEP)
    assert "<svg" in svg
    assert svg.count("<path") > 40


def test_mapped_elementary_step_to_svg():
    ammonia = Term("ammonia", "N", tex="NH3")
    step = transform(ammonia, "[N:1]>>[N+:1]", key="ammonium", tex="NH4+")
    svg = step_to_svg(step)
    assert "<svg" in svg
    assert reaction_from_step(step).GetNumReactantTemplates() == 1
    assert reaction_from_step(step).GetNumProductTemplates() == 1
