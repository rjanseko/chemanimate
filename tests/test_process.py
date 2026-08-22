"""Process-graph modelling: species, balance, layout and chemistry LaTeX."""

import pytest

from chemanimate.process import (
    ChemTex,
    Edge,
    Process,
    Step,
    Term,
    apply_smarts,
    crossings,
    derive,
    place,
    plain_formula,
    reagent,
)
from chemanimate.demos.mescaline import (
    AMMONIUM_DEPROTONATION,
    CARBOXYL_DEPROTONATION,
    mescaline_citrate_basing,
)
from chemanimate.demos.mescaline import (
    CITRATE_SMILES,
    HYDROGEN_CITRATE_SMILES,
    MESCALINE_SMILES,
)

MHCHEM = ChemTex(mhchem=True)
PLAIN = ChemTex(mhchem=False)


# --- species -----------------------------------------------------------------


def test_ion_formula_and_charge():
    cation = reagent("mesh", "mescalinium", "COc1cc(CC[NH3+])cc(OC)c1OC", tex="MesH+")
    assert cation.formula == "C11H18NO3+"
    assert cation.charge == 1
    assert cation.component_formulas == ("C11H18NO3+",)
    assert round(cation.exact_mass, 4) == 212.1281


def test_hydrate_components_and_fractional_formula():
    salt = mescaline_citrate_basing().reagents["citrate_salt"]
    assert len(salt.components) == 3
    assert salt.components[-1].count == 1.5
    assert salt.formula == "C17H28NO11.5"
    assert salt.charge == 0
    assert round(salt.average_mass, 2) == 430.41


def test_multi_component_canonical_smiles():
    lime = reagent("lime", "slaked lime", "[Ca+2].[OH-].[OH-]", tex="Ca(OH)2", phase="s")
    assert lime.canonical_smiles == "[Ca+2].[OH-].[OH-]"
    assert lime.formula == "CaH2O2"
    assert lime.charge == 0


def test_bad_smiles_and_phase_are_rejected():
    with pytest.raises(ValueError):
        reagent("junk", "junk", "not-a-smiles", tex="X")
    with pytest.raises(ValueError):
        reagent("water", "water", "O", tex="H2O", phase="plasma")


# --- RDKit transforms --------------------------------------------------------


def test_smarts_derives_citrate_series():
    assert apply_smarts(CARBOXYL_DEPROTONATION, "OC(=O)CC(O)(CC(=O)O)C(=O)[O-]") == (
        HYDROGEN_CITRATE_SMILES,
    )
    assert apply_smarts(CARBOXYL_DEPROTONATION, HYDROGEN_CITRATE_SMILES) == (
        CITRATE_SMILES,
    )


def test_derived_reagent_matches_repo_smiles():
    process = mescaline_citrate_basing()
    assert process.reagents["mescaline"].canonical_smiles == MESCALINE_SMILES
    assert process.reagents["citrate"].canonical_smiles == CITRATE_SMILES


def test_derive_rejects_inapplicable_smarts():
    water = reagent("water", "water", "O", tex="H2O", phase="l")
    with pytest.raises(ValueError):
        derive(water, AMMONIUM_DEPROTONATION, key="x", name="x", tex="X")


# --- balance -----------------------------------------------------------------


def test_every_mescaline_step_balances():
    assert mescaline_citrate_basing().validate() == []


def test_atom_and_charge_imbalance_are_reported():
    hydroxide = reagent("oh", "hydroxide", "[OH-]", tex="OH-")
    water = reagent("water", "water", "O", tex="H2O", phase="l")
    broken = Step(
        key="broken",
        title="missing a proton",
        reactants=(Term(hydroxide),),
        products=(Term(water),),
    )
    assert broken.atom_balance() == {"H": 1.0}
    assert broken.charge_balance() == 1.0
    issues = broken.warnings()
    assert any("atom imbalance" in text for text in issues)
    assert any("charge imbalance" in text for text in issues)


# --- graph -------------------------------------------------------------------


def _branching_process() -> Process:
    a = reagent("a", "a", "O", tex="A")
    b = reagent("b", "b", "N", tex="B")
    c = reagent("c", "c", "C", tex="C")
    d = reagent("d", "d", "S", tex="D")
    e = reagent("e", "e", "P", tex="E")

    def step(key, reactants, products, **kw):
        return Step(
            key=key,
            title=key,
            reactants=tuple(Term(r) for r in reactants),
            products=tuple(Term(p) for p in products),
            **kw,
        )

    return Process(
        title="branch",
        steps=(
            step("root", [a], [b]),
            step("left", [b], [c]),
            step("right", [b], [d]),
            step("join", [c, d], [e], after=("left",)),
        ),
        spectators=(),
    )


def test_topological_order_and_layers():
    process = _branching_process()
    order = process.topological_order
    assert order.index("root") < order.index("left") < order.index("join")
    assert order.index("right") < order.index("join")
    assert process.to_layers() == (("root",), ("left", "right"), ("join",))
    assert process.depths["join"] == 2
    assert process.roots() == ("root",)
    assert process.leaves() == ("join",)


def test_branching_edges_carry_species():
    process = _branching_process()
    carried = {(e.src, e.dst): e.species for e in process.edges}
    assert carried[("root", "left")] == ("b",)
    assert carried[("left", "join")] == ("c",)
    assert carried[("right", "join")] == ("d",)


def test_spectators_do_not_create_edges():
    process = mescaline_citrate_basing()
    assert all("water" not in edge.species for edge in process.edges)


def test_cycles_raise_unless_allowed():
    a = reagent("a", "a", "O", tex="A")
    b = reagent("b", "b", "N", tex="B")
    steps = (
        Step("f", "f", (Term(a),), (Term(b),)),
        Step("g", "g", (Term(b),), (Term(a),)),
    )
    with pytest.raises(ValueError):
        Process(title="loop", steps=steps, spectators=()).topological_order
    assert Process(
        title="loop", steps=steps, spectators=(), allow_cycles=True
    ).topological_order


def test_mescaline_graph_shape_and_branch():
    process = mescaline_citrate_basing()
    layers = process.to_layers()
    assert layers[0] == ("salt_dissolution", "lime_dissolution")
    assert set(layers[3]) == {"calcium_citrate", "freebase"}
    assert layers[4] == ("oil_out",)
    # lime is the branch point: OH- feeds both buffer stages and the freebasing,
    # while Ca2+ feeds the precipitation branch
    assert set(process.successors["lime_dissolution"]) == {
        "citrate_pka2",
        "citrate_pka3",
        "calcium_citrate",
        "freebase",
    }
    assert process.path_to("oil_out")[0] == "salt_dissolution"
    assert process.path_to("oil_out")[-1] == "oil_out"


def test_layered_placement_orders_and_centres():
    process = _branching_process()
    placement = place(process.keys, process.edges)
    assert placement.depth == 3
    assert placement.slot["root"] == pytest.approx(placement.slot["join"])
    left, right = placement.order[1]
    assert placement.slot[left] < placement.slot[right]
    assert placement.span(Edge("root", "join")) == 2


def test_crossing_count_reacts_to_order():
    edges = (Edge("a", "d"), Edge("b", "c"))
    assert crossings((("a", "b"), ("c", "d")), edges) == 1
    assert crossings((("a", "b"), ("d", "c")), edges) == 0


# --- LaTeX -------------------------------------------------------------------


def test_plain_formula_compiles_mhchem_subset():
    assert plain_formula("H2O") == r"\mathrm{H}_{2}\mathrm{O}"
    assert plain_formula("MesH+") == r"\mathrm{MesH}^{+}"
    assert plain_formula("Cit^3-") == r"\mathrm{Cit}^{3-}"
    assert plain_formula("Ca3(Cit)2") == (
        r"\mathrm{Ca}_{3}(\mathrm{Cit})_{2}"
    )
    assert r"\cdot" in plain_formula("(MesH)H2Cit * 1.5 H2O")


def test_equation_both_latex_paths():
    step = mescaline_citrate_basing().step("citrate_pka2")
    mhchem = MHCHEM.equation(step)
    assert mhchem.startswith(r"\ce{") and "->" in mhchem
    assert r"H2Cit- (aq)" in mhchem

    plain = PLAIN.equation(step)
    assert r"\ce{" not in plain
    assert r"\longrightarrow" in plain
    assert r"\mathrm{H}_{2}\mathrm{Cit}^{-}(\mathrm{aq})" in plain


def test_arrows_markers_and_over_labels():
    process = mescaline_citrate_basing()
    lime = PLAIN.equation(process.step("lime_dissolution"))
    assert r"\rightleftharpoons" in lime
    assert r"\mathrm{Ca}^{2+}(\mathrm{aq})" in lime

    precipitate = PLAIN.equation(process.step("calcium_citrate"))
    assert r"\downarrow" in precipitate
    assert precipitate.startswith(r"3\,\mathrm{Ca}")

    dissolution = process.step("salt_dissolution")
    assert r"\xrightarrow{\mathrm{H}_{2}\mathrm{O}}" in PLAIN.equation(dissolution)
    assert "->[H2O]" in MHCHEM.equation(dissolution)


def test_metadata_and_note_rendering():
    process = mescaline_citrate_basing()
    assert MHCHEM.ph(3.9) == r"\mathrm{pH}\approx3.9"
    assert r"\text{--}" in MHCHEM.ph((9.5, 12.4))
    assert MHCHEM.pka(4.76, label="a2") == r"\mathrm{p}K_{\mathrm{a}2}=4.76"

    buffer_note = MHCHEM.note(process.step("citrate_pka2").note)
    assert r"\mathrm{p}K_{\mathrm{a}2}" in buffer_note
    assert r"\ce{HCit^2-}" in buffer_note

    ksp = PLAIN.note(process.step("lime_dissolution").note)
    assert ksp.startswith(r"K_{\mathrm{sp}}")
    assert r"\times 10^{-6}" in ksp
    assert r"[\mathrm{OH}^{-}]^{2}" in ksp

    assert PLAIN.note(process.step("oil_out").note) == r"\log P\approx0.8"
