"""Headless tests for RDKit-backed process chemistry."""

from __future__ import annotations

import pytest

from chemanimate.process import StateTransition, Term, derive, reagent


def test_reagent_reports_rdkit_facts_and_hydrate_composition():
    salt = reagent(
        "calcium_chloride",
        "calcium chloride dihydrate",
        "[Ca+2].[Cl-].[Cl-]",
        tex="CaCl2 * 2 H2O",
        phase="s",
        hydrate=2,
    )

    assert salt.formula == "CaCl2H4O2"
    assert salt.charge == 0
    assert salt.component_formulas == ("Ca+2", "Cl-", "Cl-", "H2O")
    assert salt.average_mass == pytest.approx(147.01, abs=0.05)


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"smiles": "not-smiles"}, "Invalid SMILES"),
        ({"smiles": "O", "phase": "plasma"}, "Unknown phase"),
        ({"smiles": "..."}, "needs at least one SMILES component"),
    ],
)
def test_reagent_rejects_invalid_inputs(kwargs, message):
    with pytest.raises(ValueError, match=message):
        reagent("bad", "bad reagent", tex="X", **kwargs)


def test_transition_checks_atom_and_charge_balance():
    ammonium = reagent("ammonium", "ammonium", "[NH4+]", tex="NH4+")
    hydroxide = reagent("hydroxide", "hydroxide", "[OH-]", tex="OH-")
    ammonia = reagent("ammonia", "ammonia", "N", tex="NH3")
    water = reagent("water", "water", "O", tex="H2O", phase="l")

    balanced = StateTransition(
        "deprotonate",
        "ammonium",
        "ammonia",
        "Ammonium deprotonation",
        (Term(ammonium), Term(hydroxide)),
        (Term(ammonia), Term(water)),
    )
    unbalanced = StateTransition(
        "missing_water",
        "ammonium",
        "ammonia",
        "Unbalanced deprotonation",
        (Term(ammonium), Term(hydroxide)),
        (Term(ammonia),),
    )

    assert balanced.atom_balance() == {}
    assert balanced.charge_balance() == 0
    assert balanced.warnings() == []
    assert unbalanced.atom_balance() == {"H": -2.0, "O": -1.0}
    assert unbalanced.charge_balance() == 0
    assert "atom imbalance" in unbalanced.warnings()[0]


def test_derive_runs_smarts_instead_of_accepting_a_declared_product():
    ammonia = reagent("ammonia", "ammonia", "N", tex="NH3")
    ammonium = derive(
        ammonia,
        "[N:1]>>[N+:1]",
        key="ammonium",
        name="ammonium",
        tex="NH4+",
    )

    assert ammonium.canonical_smiles == "[NH4+]"
    assert ammonium.formula == "H4N+"


def test_derive_rejects_a_non_matching_transform():
    water = reagent("water", "water", "O", tex="H2O", phase="l")
    with pytest.raises(ValueError, match="does not apply"):
        derive(
            water,
            "[N:1]>>[N+:1]",
            key="impossible",
            name="impossible",
            tex="X",
        )
