"""Chemistry records, styles, and the Molecule mobject."""

from __future__ import annotations

import numpy as np
import pytest

from chemanimate.drawing import Molecule, electron_arrows, step_animations
from chemanimate.models import (
    AMMONIUM_DEPROTONATION,
    Term,
    deprotonate,
    dissociate,
    transform,
)
from chemanimate.models.chemistry import (
    Atom,
    Bond,
    BondChange,
    Conditions,
    ElectronPush,
    center_and_scale,
    ensure_2d_coords,
    extract_atoms,
    extract_bonds,
    mol_from_smiles,
)

MESCALINE = "COc1cc(CCN)cc(OC)c1OC"


def test_atom_and_bond_extraction():
    mol = ensure_2d_coords(mol_from_smiles("CCO"))
    atoms = extract_atoms(mol)
    bonds = extract_bonds(mol)
    assert [a.symbol for a in atoms] == ["C", "C", "O"]
    assert all(isinstance(a, Atom) and a.formal_charge == 0 for a in atoms)
    assert len(bonds) == 2
    assert all(isinstance(b, Bond) and b.order == 1.0 for b in bonds)


def test_records_are_immutable():
    atom = Atom(index=0, symbol="C", position=np.zeros(3))
    with pytest.raises(AttributeError):
        atom.symbol = "N"  # type: ignore[misc]


def test_invalid_smiles_raises():
    with pytest.raises(ValueError, match="Invalid SMILES"):
        mol_from_smiles("not-a-molecule")


def test_term_counts_formula_units_including_hydrates():
    water = Term("water", "O", tex="H2O", phase="l")
    hydroxide = Term("hydroxide", "[OH-]", tex="OH-")
    lime = Term("lime", "[Ca+2].[OH-].[OH-]", tex="Ca(OH)2", phase="s")
    hydrate = Term(
        "calcium_chloride",
        "[Ca+2].[Cl-].[Cl-]",
        tex="CaCl2 * 2 H2O",
        phase="s",
        hydrate=2,
    )

    assert water.structure_smiles == "O"
    assert hydroxide.charge == -1
    assert lime.part_formulas == ("Ca+2", "HO-", "HO-")
    assert hydrate.formula == "CaCl2H4O2"
    assert hydrate.charge == 0
    assert hydrate.part_formulas == ("Ca+2", "Cl-", "Cl-", "H2O")
    assert hydrate.average_mass == pytest.approx(147.01, abs=0.05)
    assert (hydroxide * 2).count == 2
    assert hydroxide.as_role("reagent").role == "reagent"


@pytest.mark.parametrize(
    ("args", "kwargs", "message"),
    [
        (("not-smiles",), {}, "Invalid SMILES"),
        (("O",), {"phase": "plasma"}, "Unknown phase"),
        (("...",), {}, "needs at least one SMILES part"),
    ],
)
def test_term_rejects_invalid_inputs(args, kwargs, message):
    with pytest.raises(ValueError, match=message):
        Term("bad", *args, tex="X", **kwargs)


def test_transform_records_atom_changes():
    ammonia = Term("ammonia", "N", tex="NH3")
    step = transform(ammonia, "[N:1]>>[N+:1]", key="ammonium", tex="NH4+")

    assert step.kind == "elementary"
    assert step.product.canonical_smiles == "[NH4+]"
    assert step.product.formula == "H4N+"
    assert step.reactants[0].role == "substrate"
    assert len(step.atom_changes) == 1
    change = step.atom_changes[0]
    assert change.charge_from == 0 and change.charge_to == 1
    assert change.hydrogens_from == 3 and change.hydrogens_to == 4
    assert step.bond_changes == ()
    assert step.mapping[0].map_number == 1


def test_transform_records_bond_order_changes():
    step = transform(
        Term("ethene", "C=C", tex="C2H4"),
        "[C:1]=[C:2]>>[C:1]-[C:2]",
        key="reduce",
        tex="C2H6",
    )
    assert step.bond_changes == (
        BondChange(action="change", begin=0, end=1, order_from=2.0, order_to=1.0),
    )


def test_transform_maps_a_bimolecular_proton_transfer():
    ammonia = Term("ammonia", "N", tex="NH3")
    hydronium = Term("hydronium", "[OH3+]", tex="H3O+")
    step = transform(
        ammonia,
        "[N:1].[O+;H3:2]>>[N+:1].[O+0;H2:2]",
        key="protonate",
        reagents=(hydronium.as_role("reagent"),),
        product_keys=("ammonium", "water"),
        tex=("NH4+", "H2O"),
    )

    assert [term.key for term in step.reactants] == ["ammonia", "hydronium"]
    assert [term.key for term in step.products] == ["ammonium", "water"]
    assert step.product.canonical_smiles == "[NH4+]"
    assert step.products[1].canonical_smiles == "O"
    assert step.warnings() == []
    assert step.mapping[0].reactant_index == 0
    assert all(item.reactant_index == 0 for item in step.mapping)
    drawn = Molecule(ammonia)
    assert all(drawn.has_atom(item.reactant_index) for item in step.mapping)


def test_transform_keeps_cleavage_fragments_as_products():
    ethane = Term("ethane", "CC", tex="C2H6")
    step = transform(
        ethane,
        "[C:1]-[C:2]>>[C:1].[C:2]",
        key="split",
        product_keys=("left", "right"),
        tex=("CH3", "CH3"),
    )
    assert [term.canonical_smiles for term in step.products] == ["C", "C"]
    assert {item.reactant_index for item in step.mapping} == {0}


def test_transform_rejects_too_few_reagents_for_the_smarts():
    ammonia = Term("ammonia", "N", tex="NH3")
    with pytest.raises(ValueError, match="needs 2 reactant"):
        transform(
            ammonia,
            "[N:1].[O+;H3:2]>>[N+:1].[O+0;H2:2]",
            key="protonate",
            tex="NH4+",
        )


def test_transform_rejects_a_non_matching_smarts():
    water = Term("water", "O", tex="H2O", phase="l")
    with pytest.raises(ValueError, match="does not apply"):
        transform(
            water,
            "[N:1]>>[N+:1]",
            key="impossible",
            tex="X",
        )


def test_deprotonate_records_ammonium_charge_and_hydrogen_loss():
    mescalinium = Term(
        "mescalinium", "COc1cc(CC[NH3+])cc(OC)c1OC", tex="MesH+"
    )
    step = deprotonate(mescalinium, key="mescaline", tex="Mes")

    assert step.kind == "elementary"
    assert step.smarts is not None
    assert step.product.key == "mescaline"
    assert len(step.atom_changes) == 1
    change = step.atom_changes[0]
    assert change.charge_from == 1 and change.charge_to == 0
    assert change.hydrogens_from == 3 and change.hydrogens_to == 2


def test_deprotonate_records_carboxyl_charge():
    acetic = Term("acetic", "CC(=O)O", tex="AcOH")
    step = deprotonate(acetic, key="acetate")

    assert step.product.charge == -1
    change = next(item for item in step.atom_changes if item.charge_to == -1)
    assert change.charge_from == 0
    assert step.product.tex == step.product.formula


def test_deprotonate_with_hydroxide_adds_water_and_balances():
    ammonium = Term("ammonium", "[NH4+]", tex="NH4+")
    hydroxide = Term("hydroxide", "[OH-]", tex="OH-")
    step = deprotonate(
        ammonium,
        key="ammonia",
        tex="NH3",
        step_key="deprotonate",
        base=hydroxide,
        reversible=True,
    )

    assert step.key == "deprotonate"
    assert step.reversible
    assert [term.key for term in step.reactants] == ["ammonium", "hydroxide"]
    assert [term.key for term in step.products] == ["ammonia", "water"]
    assert step.conditions is not None and step.conditions.note == "OH-"
    assert step.warnings() == []


def test_deprotonate_rejects_molecules_without_an_acidic_site():
    water = Term("water", "O", tex="H2O", phase="l")
    methane = Term("methane", "C", tex="CH4")
    with pytest.raises(ValueError, match="No deprotonation SMARTS"):
        deprotonate(water, key="impossible")
    with pytest.raises(ValueError, match="No deprotonation SMARTS"):
        deprotonate(methane, key="impossible")


def test_deprotonate_requires_smarts_when_both_templates_match():
    glycinium = Term("glycinium", "[NH3+]CC(=O)O", tex="H2Gly+")
    with pytest.raises(ValueError, match="Ambiguous deprotonation site"):
        deprotonate(glycinium, key="ambiguous")
    step = deprotonate(
        glycinium,
        key="glycine",
        tex="HGly",
        smarts=AMMONIUM_DEPROTONATION,
    )
    assert step.atom_changes[0].charge_from == 1


def test_dissociate_splits_lime_into_ions():
    lime = Term("lime", "[Ca+2].[OH-].[OH-]", tex="Ca(OH)2", phase="s")
    step = dissociate(lime, key="lime_reservoir")

    assert step.kind == "dissolution"
    assert step.reversible
    assert step.reactants[0].role == "substrate"
    assert [term.key for term in step.products] == ["Ca+2", "HO-"]
    assert step.products[0].tex == "Ca^2+"
    assert step.products[1].tex == "OH-"
    assert step.products[1].count == 2
    assert step.warnings() == []


def test_dissociate_includes_hydrate_water():
    hydrate = Term(
        "calcium_chloride",
        "[Ca+2].[Cl-].[Cl-]",
        tex="CaCl2 * 2 H2O",
        phase="s",
        hydrate=2,
    )
    step = dissociate(hydrate, key="dissolve")
    keys = [term.key for term in step.products]
    assert "H2O" in keys
    water = next(term for term in step.products if term.key == "H2O")
    assert water.count == 2
    assert water.phase == "l"
    assert step.warnings() == []


def test_dissociate_rejects_a_single_fragment():
    water = Term("water", "O", tex="H2O", phase="l")
    with pytest.raises(ValueError, match="no ionic fragments"):
        dissociate(water, key="impossible")


def test_dissociate_products_override_keeps_caller_keys():
    lime = Term("lime", "[Ca+2].[OH-].[OH-]", tex="Ca(OH)2", phase="s")
    calcium = Term("calcium", "[Ca+2]", tex="Ca^2+")
    hydroxide = Term("hydroxide", "[OH-]", tex="OH-")
    step = dissociate(
        lime, key="lime_reservoir", products=(calcium, hydroxide * 2)
    )
    assert [term.key for term in step.products] == ["calcium", "hydroxide"]
    assert step.products[1].count == 2
    with pytest.raises(ValueError, match="do not match"):
        dissociate(lime, key="bad", products=(calcium,))


def test_step_equation_parts_are_named_mhchem_fragments():
    ammonia = Term("ammonia", "N", tex="NH3")
    hydronium = Term("hydronium", "[OH3+]", tex="H3O+")
    water = Term("water", "O", tex="H2O", phase="l")
    step = transform(ammonia, "[N:1]>>[N+:1]", key="ammonium", tex="NH4+")
    net = step.around(
        reagents=(hydronium.as_role("reagent"),),
        coproducts=(water,),
        conditions=Conditions(note="H3O+"),
    )

    keys = [key for key, _tex in net.equation_parts()]
    assert keys == ["ammonia", "plus_r1", "hydronium", "arrow", "ammonium", "plus_p1", "water"]
    tex = dict(net.equation_parts())
    assert tex["ammonia"] == r"\ce{NH3}"
    assert tex["arrow"] == r"\ce{->[H3O+]}"
    assert tex["water"] == r"\ce{H2O}"
    assert dict(net.equation_parts(include_phase=True))["water"] == r"\ce{H2O (l)}"


def test_step_around_adds_reagents_and_conditions():
    ammonia = Term("ammonia", "N", tex="NH3")
    hydronium = Term("hydronium", "[OH3+]", tex="H3O+")
    water = Term("water", "O", tex="H2O", phase="l")
    step = transform(ammonia, "[N:1]>>[N+:1]", key="ammonium", tex="NH4+")
    net = step.around(
        reagents=(hydronium.as_role("reagent"),),
        coproducts=(water,),
        conditions=Conditions(note="H3O+"),
    )

    assert net.equation_arrow == "->[H3O+]"
    assert [term.key for term in net.reactants] == ["ammonia", "hydronium"]
    assert [term.key for term in net.products] == ["ammonium", "water"]
    assert net.atom_changes == step.atom_changes
    assert net.substrate.key == "ammonia"
    assert step.substrate.role == "substrate"


def test_around_keeps_mapped_smarts_products():
    ammonia = Term("ammonia", "N", tex="NH3")
    hydronium = Term("hydronium", "[OH3+]", tex="H3O+")
    chloride = Term("chloride", "[Cl-]", tex="Cl-")
    step = transform(
        ammonia,
        "[N:1].[O+;H3:2]>>[N+:1].[O+0;H2:2]",
        key="protonate",
        reagents=(hydronium.as_role("reagent"),),
        product_keys=("ammonium", "water"),
        tex=("NH4+", "H2O"),
    )
    net = step.around(coproducts=(chloride,))
    assert [term.key for term in net.products] == ["ammonium", "water", "chloride"]
    assert [term.key for term in net.reactants] == ["ammonia", "hydronium"]


def test_step_substrate_falls_back_to_the_first_reactant():
    from chemanimate.models import Step

    water = Term("water", "O", tex="H2O", phase="l")
    steam = Term("steam", "O", tex="H2O", phase="g")
    hop = Step("boil", (water,), (steam,), kind="phase")
    assert hop.substrate is water
    assert hop.product is steam


def test_electron_push_is_stored_on_a_step():
    ammonia = Term("ammonia", "N", tex="NH3")
    push = ElectronPush(source=(0,), target=(0,), electrons=2)
    step = transform(
        ammonia,
        "[N:1]>>[N+:1]",
        key="ammonium",
        tex="NH4+",
        pushes=(push,),
    )
    assert step.pushes == (push,)


def test_center_and_scale_spans_target():
    positions = np.array([[0.0, 0.0, 0.0], [10.0, 0.0, 0.0]])
    scaled = center_and_scale(positions, target_span=5.0)
    assert np.isclose(np.ptp(scaled[:, 0]), 5.0)
    assert np.allclose(scaled.mean(axis=0), 0.0)


def test_center_and_scale_does_not_stretch_tiny_molecules():
    bond = np.array([[0.0, 0.0, 0.0], [1.5, 0.0, 0.0]])
    stretched = center_and_scale(bond, target_span=2.2)
    capped = center_and_scale(bond, target_span=2.2, min_source_span=5.0)
    assert np.isclose(np.ptp(stretched[:, 0]), 2.2)
    assert np.ptp(capped[:, 0]) < 1.0


def test_molecule_builds():
    m = Molecule("c1ccccc1")  # benzene
    assert len(m._atom_records) == 6
    assert len(m._bond_records) == 6
    assert m.term is None


def test_drawing_molecule_accepts_a_term():
    water = Term("water", "O", tex="H2O", phase="l")
    drawn = Molecule(water)
    assert drawn.term is water
    symbols = [atom.symbol for atom in drawn._atom_records]
    assert symbols.count("O") == 1
    assert symbols.count("H") == 2
    assert drawn.has_bond(0, 1) and drawn.has_bond(0, 2)


def test_mol_from_term_spreads_disconnected_fragments():
    from chemanimate.demos.cielo_chemistry import MESCALINE_CITRATE
    from chemanimate.models.chemistry import extract_atoms, mol_from_term

    mol = mol_from_term(MESCALINE_CITRATE)
    assert mol.GetNumConformers() == 1
    positions = np.stack([atom.position for atom in extract_atoms(mol)])
    assert np.ptp(positions[:, 0]) > 12.0


def test_mol_from_term_keeps_salt_fragments_comparable():
    from rdkit import Chem

    from chemanimate.demos.cielo_chemistry import MESCALINE_CITRATE
    from chemanimate.models.chemistry import extract_atoms, mol_from_term

    mol = mol_from_term(MESCALINE_CITRATE)
    positions = np.stack([atom.position for atom in extract_atoms(mol)])
    spans = []
    for fragment in Chem.GetMolFrags(mol):
        xy = positions[list(fragment)][:, :2]
        spans.append(float(np.ptp(xy, axis=0).max()) if xy.size else 0.0)
    assert min(spans) > max(spans) * 0.35


def test_ensure_3d_coords_embeds_a_single_molecule():
    from chemanimate.models.chemistry import ensure_3d_coords, extract_atoms

    mol = ensure_3d_coords(mol_from_smiles(MESCALINE))
    assert mol.GetNumConformers() == 1
    assert any(atom.GetSymbol() == "H" for atom in mol.GetAtoms())
    positions = np.stack([atom.position for atom in extract_atoms(mol)])
    assert float(np.ptp(positions[:, 2])) > 0.5


def test_ensure_3d_coords_packs_salt_contacts():
    from chemanimate.demos.cielo_chemistry import MESCALINE_CITRATE
    from chemanimate.drawing.molecule import ionic_contact_pairs
    from chemanimate.models.chemistry import (
        contact_approach,
        ensure_3d_coords,
        extract_atoms,
        extract_bonds,
        mol_from_term,
    )

    mol = ensure_3d_coords(mol_from_term(MESCALINE_CITRATE))
    atoms = extract_atoms(mol)
    bonds = extract_bonds(mol)
    pairs = ionic_contact_pairs(atoms, bonds)
    assert len(pairs) == 1
    by_index = {atom.index: atom for atom in atoms}
    begin, end = pairs[0]
    span = float(np.linalg.norm(by_index[begin].position - by_index[end].position))
    assert 2.4 < span < 3.2
    toward = by_index[end].position - by_index[begin].position
    toward /= np.linalg.norm(toward)
    for index, expected in ((begin, toward), (end, -toward)):
        approach = contact_approach(atoms, bonds, index)
        if approach is None:
            continue
        assert float(np.dot(approach, expected)) > 0.85


def test_ensure_3d_coords_packs_hemifumarate_sandwich():
    from chemanimate.demos.cielo_fumarate_chemistry import MESCALINE_FUMARATE
    from chemanimate.drawing.molecule import ionic_contact_pairs
    from chemanimate.models.chemistry import (
        ensure_3d_coords,
        extract_atoms,
        extract_bonds,
        mol_from_term,
    )

    mol = ensure_3d_coords(mol_from_term(MESCALINE_FUMARATE))
    atoms = extract_atoms(mol)
    pairs = ionic_contact_pairs(atoms, extract_bonds(mol))
    assert len(pairs) == 2
    by_index = {atom.index: atom for atom in atoms}
    for begin, end in pairs:
        span = float(np.linalg.norm(by_index[begin].position - by_index[end].position))
        assert 2.4 < span < 3.2
    nitrogens = [atom.position for atom in atoms if atom.symbol == "N"]
    anion = np.mean(
        [atom.position for atom in atoms if atom.formal_charge < 0], axis=0
    )
    left, right = (pos - anion for pos in nitrogens)
    assert float(np.dot(left, right)) < 0


def test_ensure_3d_coords_packs_lime():
    from chemanimate.demos.cielo_chemistry import LIME
    from chemanimate.models.chemistry import ensure_3d_coords, extract_atoms, mol_from_term

    mol = ensure_3d_coords(mol_from_term(LIME))
    atoms = extract_atoms(mol)
    calcium = next(atom.position for atom in atoms if atom.symbol == "Ca")
    oxygens = [atom.position for atom in atoms if atom.symbol == "O"]
    assert len(oxygens) == 2
    distances = [float(np.linalg.norm(oxygen - calcium)) for oxygen in oxygens]
    assert all(2.1 < distance < 2.7 for distance in distances)
    assert float(np.dot(oxygens[0] - calcium, oxygens[1] - calcium)) < 0


def test_ensure_3d_coords_keeps_hydrate_water_off_the_ions():
    from rdkit import Chem

    from chemanimate.demos.cielo_chemistry import MESCALINE_CITRATE
    from chemanimate.models.chemistry import ensure_3d_coords, extract_atoms

    mol = ensure_3d_coords(MESCALINE_CITRATE)
    atoms = extract_atoms(mol)
    waters: list[list[int]] = []
    ions: list[int] = []
    for fragment in Chem.GetMolFrags(mol):
        symbols = {mol.GetAtomWithIdx(index).GetSymbol() for index in fragment}
        if symbols <= {"O", "H"} and len(fragment) == 3:
            waters.append(list(fragment))
        else:
            ions.extend(fragment)
    assert len(waters) == 3
    host_heavy = [
        atom.position
        for atom in atoms
        if atom.symbol != "H" and atom.index in set(ions)
    ]
    hosts: list[int] = []
    for water in waters:
        water_o = next(
            atom
            for atom in atoms
            if atom.symbol == "O" and atom.index in set(water)
        )
        nearest = min(
            (
                atom
                for atom in atoms
                if atom.symbol == "O" and atom.index in set(ions)
            ),
            key=lambda host: float(np.linalg.norm(water_o.position - host.position)),
        )
        hosts.append(nearest.index)
        bond = float(np.linalg.norm(water_o.position - nearest.position))
        assert 2.15 < bond < 3.4
        heavy = min(float(np.linalg.norm(water_o.position - host)) for host in host_heavy)
        assert heavy > 2.1
    assert len(set(hosts)) == len(hosts)


def test_ensure_3d_coords_expands_sesquihydrate_to_a_cell():
    from chemanimate.demos.cielo_chemistry import MESCALINE_CITRATE
    from chemanimate.models.chemistry import ensure_3d_coords, extract_atoms

    mol = ensure_3d_coords(MESCALINE_CITRATE)
    atoms = extract_atoms(mol)
    nitrogens = [atom for atom in atoms if atom.symbol == "N"]
    oxygens = [atom for atom in atoms if atom.symbol == "O" and atom.formal_charge < 0]
    assert len(nitrogens) == 2
    for nitrogen in nitrogens:
        nearest = min(
            float(np.linalg.norm(nitrogen.position - oxygen.position))
            for oxygen in oxygens
        )
        assert 2.4 < nearest < 3.2


def test_write_3d_model_writes_sdf_and_gltf(tmp_path):
    import json

    from rdkit import Chem

    from chemanimate.models.chemistry import write_3d_model

    water = Term("water", "O", tex="H2O")
    sdf = write_3d_model(water, tmp_path / "water.sdf")
    gltf = write_3d_model(water, tmp_path / "water.gltf")
    mol = Chem.MolFromMolFile(str(sdf), removeHs=False)
    assert mol is not None
    assert mol.GetNumAtoms() == 3
    assert mol.GetNumConformers() == 1
    scene = json.loads(gltf.read_text())
    assert scene["asset"]["version"] == "2.0"
    assert scene["meshes"]
    assert scene["nodes"]
    with pytest.raises(ValueError, match="Unsupported"):
        write_3d_model(water, tmp_path / "water.obj")


def test_ionic_contact_pairs_skip_neutral_fragments():
    from chemanimate.demos.cielo_chemistry import LIME, MESCALINE_CITRATE
    from chemanimate.drawing.molecule import ionic_contact_pairs
    from chemanimate.models.chemistry import mol_from_term

    benzene = ensure_2d_coords(mol_from_smiles("c1ccccc1"))
    assert ionic_contact_pairs(extract_atoms(benzene), extract_bonds(benzene)) == ()

    lime = mol_from_term(LIME)
    lime_pairs = ionic_contact_pairs(extract_atoms(lime), extract_bonds(lime))
    assert len(lime_pairs) == 2
    calcium = next(atom.index for atom in extract_atoms(lime) if atom.symbol == "Ca")
    assert all(calcium in pair for pair in lime_pairs)

    salt = mol_from_term(MESCALINE_CITRATE)
    salt_pairs = ionic_contact_pairs(extract_atoms(salt), extract_bonds(salt))
    assert len(salt_pairs) == 1


def test_molecule_draws_ionic_contacts_on_salts():
    from manim import Dot, VGroup

    from chemanimate.demos.cielo_chemistry import LIME, MESCALINE_CITRATE
    from chemanimate.demos.cielo_fumarate_chemistry import MESCALINE_FUMARATE

    benzene = Molecule("c1ccccc1")
    assert benzene._ionic_pairs == ()
    assert len(benzene.ionic) == 0

    lime = Molecule(LIME)
    assert len(lime._ionic_pairs) == 2
    assert len(lime.ionic) == 2
    for begin, end in lime._ionic_pairs:
        assert not lime.has_bond(begin, end)
        assert lime.has_ionic_contact(begin, end)
        contact = lime.ionic_contact(begin, end)
        assert isinstance(contact, VGroup)
        assert any(isinstance(mob, Dot) for mob in contact)

    citrate = Molecule(MESCALINE_CITRATE)
    fumarate = Molecule(MESCALINE_FUMARATE)
    assert len(citrate._ionic_pairs) == 1
    assert len(fumarate._ionic_pairs) == 2
    assert citrate.ionic[0] in citrate.get_family()
    for salt in (citrate, fumarate):
        by_index = {atom.index: atom for atom in salt._atom_records}
        for begin, end in salt._ionic_pairs:
            span = float(
                np.linalg.norm(by_index[begin].position - by_index[end].position)
            )
            assert span < 3.2


def test_ionic_contacts_align_cn_and_co_approaches():
    from chemanimate.demos.cielo_chemistry import MESCALINE_CITRATE
    from chemanimate.demos.cielo_fumarate_chemistry import MESCALINE_FUMARATE
    from chemanimate.models.chemistry import contact_approach

    for term in (MESCALINE_CITRATE, MESCALINE_FUMARATE):
        salt = Molecule(term)
        by_index = {atom.index: atom for atom in salt._atom_records}
        for begin, end in salt._ionic_pairs:
            toward = by_index[end].position - by_index[begin].position
            toward[2] = 0.0
            toward /= np.linalg.norm(toward[:2])
            for index, expected in ((begin, toward), (end, -toward)):
                approach = contact_approach(
                    salt._atom_records, salt._bond_records, index
                )
                if approach is None:
                    continue
                assert float(np.dot(approach[:2], expected[:2])) > 0.85


def test_skeleton_carbons_are_vertices_and_heteros_are_filled_disks():
    from manim import Circle, Text

    from chemanimate.drawing.styles import element_color

    benzene = Molecule("c1ccccc1")
    for index in benzene.atom_indices:
        parts = benzene.atom(index).submobjects
        assert not any(type(mob) is Circle for mob in parts)
        assert not any(isinstance(mob, Text) and mob.text == "C" for mob in parts)

    water = Molecule(Term("water", "O", tex="H2O", phase="l"))
    oxygen = next(atom for atom in water._atom_records if atom.symbol == "O")
    parts = water.atom(oxygen.index).submobjects
    disk = next(mob for mob in parts if type(mob) is Circle)
    assert disk.get_fill_color().to_hex().upper() == element_color("O").upper()
    assert any(isinstance(mob, Text) and mob.text == "O" for mob in parts)


def test_inorganic_ions_draw_explicit_hydrogens_and_all_salt_parts():
    from chemanimate.models.chemistry import mol_from_term
    from chemanimate.drawing.styles import COMPACT_INORGANIC_BOND

    hydroxide = Term("hydroxide", "[OH-]", tex="OH-")
    lime = Term("lime", "[Ca+2].[OH-].[OH-]", tex="Ca(OH)2", phase="s")
    drawn_oh = Molecule(hydroxide)
    drawn_lime = Molecule(lime)
    oh_symbols = [atom.symbol for atom in drawn_oh._atom_records]
    lime_symbols = [atom.symbol for atom in drawn_lime._atom_records]
    assert oh_symbols.count("O") == 1 and oh_symbols.count("H") == 1
    assert drawn_oh.net_charge == -1
    assert drawn_oh.has_bond(0, 1)
    assert drawn_oh.charge_badge(0) is not None
    oxygen = next(atom for atom in drawn_oh._atom_records if atom.symbol == "O")
    hydrogen = next(atom for atom in drawn_oh._atom_records if atom.symbol == "H")
    assert oxygen.formal_charge == -1
    assert hydrogen.formal_charge == 0
    bond_len = float(np.linalg.norm(oxygen.position - hydrogen.position))
    assert abs(bond_len - COMPACT_INORGANIC_BOND) < 0.05
    pos = {atom.index: atom.position for atom in drawn_lime._atom_records}
    sym = {atom.index: atom.symbol for atom in drawn_lime._atom_records}
    lime_oh = [
        float(np.linalg.norm(pos[bond.begin] - pos[bond.end]))
        for bond in drawn_lime._bond_records
        if {sym[bond.begin], sym[bond.end]} == {"O", "H"}
    ]
    assert lime_oh and all(abs(length - COMPACT_INORGANIC_BOND) < 0.05 for length in lime_oh)
    assert lime_symbols.count("Ca") == 1
    assert lime_symbols.count("O") == 2
    assert lime_symbols.count("H") == 2
    facts = mol_from_term(lime)
    assert facts.GetNumAtoms() == 5


def test_lime_draws_as_compact_ho_ca_oh():
    from chemanimate.demos.cielo_chemistry import LIME

    lime = Molecule(LIME, target_span=2.2, min_source_span=2.2)
    calcium = next(atom for atom in lime._atom_records if atom.symbol == "Ca")
    oxygens = [atom for atom in lime._atom_records if atom.symbol == "O"]
    assert len(oxygens) == 2
    distances = [
        float(np.linalg.norm(oxygen.position - calcium.position)) for oxygen in oxygens
    ]
    assert all(distance < 1.4 for distance in distances)
    left = oxygens[0].position[:2] - calcium.position[:2]
    right = oxygens[1].position[:2] - calcium.position[:2]
    assert float(np.dot(left, right)) < 0
    assert lime.width < 3.5
    assert len(lime._ionic_pairs) == 2


def test_step_animations_indicate_charge_change():
    from manim import FadeOut, Indicate

    ammonia = Term("ammonia", "N", tex="NH3")
    protonate = transform(ammonia, "[N:1]>>[N+:1]", key="ammonium", tex="NH4+")
    drawn = Molecule(ammonia)
    anims = step_animations(drawn, protonate)
    assert any(isinstance(anim, Indicate) for anim in anims)

    mescalinium = Term(
        "mescalinium", "COc1cc(CC[NH3+])cc(OC)c1OC", tex="MesH+"
    )
    deprotonate = transform(
        mescalinium,
        "[NX4+;H3:1]>>[NX3+0;H2:1]",
        key="mescaline",
        tex="Mes",
    )
    cation = Molecule(mescalinium)
    anims = step_animations(cation, deprotonate)
    kinds = [type(anim) for anim in anims]
    assert Indicate in kinds
    assert FadeOut in kinds
    faded = next(anim for anim in anims if isinstance(anim, FadeOut))
    assert not faded.remover
    for anim in anims:
        if isinstance(anim, Indicate):
            assert anim.mobject in cation.get_family()


def test_step_animations_flash_bond_changes():
    from manim import Indicate, Restore

    ethene = Term("ethene", "C=C", tex="C2H4")
    step = transform(
        ethene,
        "[C:1]=[C:2]>>[C:1]-[C:2]",
        key="reduce",
        tex="C2H6",
        pushes=(ElectronPush(source=(0,), target=(1,), electrons=2),),
    )
    drawn = Molecule(ethene)
    before = len(drawn)
    assert drawn.bond(0, 1)
    anims = step_animations(drawn, step)
    assert any(isinstance(anim, Indicate) for anim in anims)
    assert any(isinstance(anim, Restore) for anim in anims)
    assert len(drawn) == before + 1
    same = transform(
        ethene,
        "[C:1]=[C:2]>>[C:1]-[C:2]",
        key="reduce",
        tex="C2H6",
        pushes=(ElectronPush(source=(0,), target=(0,), electrons=2),),
    )
    assert len(electron_arrows(drawn, same)) == 0


def test_atoms_by_symbol_and_caption():
    m = Molecule("CCO", caption="EtOH", target_span=2.0)
    assert len(m.atoms_by_symbol("O")) == 1
    assert m.caption_mobject is not None
    assert "EtOH" in m.caption_mobject.text


def test_formal_charges():
    from manim import Circle, Text

    from chemanimate.drawing.styles import charge_color, charge_label_text

    m = Molecule("COc1cc(CC[NH3+])cc(OC)c1OC")
    assert m.net_charge == 1
    assert len(m.charged_atoms()) == 1
    badges = [m.charge_badge(index) for index in m.atom_positions]
    assert sum(badge is not None for badge in badges) == 1
    badge = next(item for item in badges if item is not None)
    disk = next(mob for mob in badge.submobjects if type(mob) is Circle)
    assert disk.get_fill_color().to_hex().upper() == charge_color(1).upper()
    assert any(isinstance(mob, Text) and mob.text == "+" for mob in badge.submobjects)
    nitrogen = next(atom for atom in m._atom_records if atom.formal_charge > 0)
    n_disk = m._atom_disks[nitrogen.index]
    ring_offset = float(np.linalg.norm(m.atom_center(nitrogen.index)[:2] - n_disk.get_center()[:2]))
    group_offset = float(
        np.linalg.norm(m.atom(nitrogen.index).get_center()[:2] - n_disk.get_center()[:2])
    )
    assert ring_offset < 1e-6
    assert group_offset > ring_offset

    hydroxide = Molecule(Term("hydroxide", "[OH-]", tex="OH-"))
    minus = hydroxide.charge_badge(0)
    assert minus is not None
    minus_disk = next(mob for mob in minus.submobjects if type(mob) is Circle)
    assert minus_disk.get_fill_color().to_hex().upper() == charge_color(-1).upper()
    assert any(
        isinstance(mob, Text) and mob.text == charge_label_text(-1)
        for mob in minus.submobjects
    )


def test_molecule_exposes_atom_and_bond_lookups():
    m = Molecule("CCO")
    assert m.has_atom(0) and m.has_atom(2)
    assert not m.has_atom(99)
    assert m.atom(0)
    assert m.has_bond(0, 1) and m.has_bond(1, 0)
    assert not m.has_bond(0, 2)
    assert m.charge_badge(0) is None


def test_highlight_atoms_uses_the_palette():
    molecule = Molecule(MESCALINE)
    assert len(molecule.highlight_atoms([0, 1])) == 2


def test_formula_to_tex_wraps_mhchem_source():
    from chemanimate.models import formula_to_tex, format_terms, Term

    assert formula_to_tex("H2O") == r"\ce{H2O}"
    assert formula_to_tex("NH4+") == r"\ce{NH4+}"
    assert formula_to_tex("(MesH)H2Cit * 1.5 H2O") == (
        r"\ce{(MesH)H2Cit * 1.5 H2O}"
    )
    water = Term("water", "O", tex="H2O", phase="l", count=2)
    assert water.as_tex() == "2 H2O (l)"
    assert water.as_tex(include_phase=False) == "2 H2O"
    assert format_terms((water,)) == "2 H2O (l)"


def test_chemical_equation_is_exported():
    from manim import VGroup

    from chemanimate.drawing import ChemicalEquation, chem_tex_template

    assert issubclass(ChemicalEquation, VGroup)
    assert "mhchem" in chem_tex_template().preamble
    for method in ("piece", "flash_anims", "unflash_anims", "reveal", "pulse", "from_step"):
        assert callable(getattr(ChemicalEquation, method))


def test_palette_is_the_only_color_scheme():
    from chemanimate.drawing.styles import ELEMENT_COLOR, PALETTE, element_color

    assert element_color("O") == PALETTE.anion
    assert element_color("N") == PALETTE.cation
    assert ELEMENT_COLOR["S"] == PALETTE.active
    with pytest.raises((AttributeError, TypeError)):
        PALETTE.ink = "#000000"  # type: ignore[misc]
    with pytest.raises(TypeError):
        ELEMENT_COLOR["O"] = "#000000"  # type: ignore[index]


def test_charge_label_text():
    from chemanimate.drawing.styles import charge_label_text

    assert charge_label_text(0) == ""
    assert charge_label_text(1) == "+"
    assert charge_label_text(-1) == "−"
    assert charge_label_text(2) == "2+"
    assert charge_label_text(-3) == "3−"


def test_pair_by_axis_matches_stacked_donors_without_crossing():
    from chemanimate.models.chemistry import pair_by_axis

    donors = [np.array([-2.0, 1.0]), np.array([-2.0, -1.0])]
    receivers = [np.array([2.0, -0.8]), np.array([2.0, 0.9])]
    assert pair_by_axis(donors, receivers) == (1, 0)
    with pytest.raises(ValueError, match="equally many"):
        pair_by_axis(donors, receivers[:1])


def test_fumarate_has_two_receiver_oxygens():
    from chemanimate.demos.cielo_fumarate_chemistry import FUMARATE
    from chemanimate.models.chemistry import (
        ensure_2d_coords,
        extract_atoms,
        mol_from_term,
        receiver_oxygen_indices,
    )

    atoms = extract_atoms(ensure_2d_coords(mol_from_term(FUMARATE)))
    oxygens = receiver_oxygen_indices(atoms)
    assert len(oxygens) == 2
    by_index = {atom.index: atom for atom in atoms}
    assert all(by_index[index].formal_charge < 0 for index in oxygens)


def test_hemifumarate_dock_assigns_and_aligns_each_oxygen():
    from chemanimate.demos.cielo_chemistry import MESCALINIUM
    from chemanimate.demos.cielo_fumarate_chemistry import FUMARATE
    from chemanimate.drawing.dock import (
        apply_dock_motion,
        cation_dock_motion,
        dock_assignments,
        layout_salt_dock,
        live_approach,
        live_atom_point,
        live_charge_point,
    )
    from chemanimate.drawing.molecule import Molecule
    from chemanimate.drawing.styles import IONIC_DOCK_DISTANCE

    cations = [Molecule(MESCALINIUM, target_span=2.0) for _ in range(2)]
    anion = Molecule(FUMARATE, target_span=2.2)
    layout_salt_dock(cations, anion)
    oxygens = [
        live_atom_point(anion, atom.index)
        for atom in anion._atom_records
        if atom.formal_charge < 0
    ]
    axis = oxygens[1] - oxygens[0]
    assert abs(float(axis[0])) > abs(float(axis[1]))
    pairs = dock_assignments(cations, anion)
    assert len(pairs) == 2
    assert {pair.oxygen_index for pair in pairs} == {
        atom.index for atom in anion._atom_records if atom.formal_charge < 0
    }
    for cation in cations:
        assert cation.get_center()[0] < anion.get_center()[0]
    starts = []
    ends = []
    for pair in pairs:
        motion = cation_dock_motion(pair.cation, anion, pair.oxygen_index)
        apply_dock_motion(pair.cation, motion)
        plus = live_charge_point(pair.cation, pair.site_index)
        minus = live_charge_point(anion, pair.oxygen_index)
        cation_dir = live_approach(pair.cation, pair.site_index)
        anion_dir = live_approach(anion, pair.oxygen_index)
        assert float(np.dot(cation_dir[:2], anion_dir[:2])) < -0.85
        toward = minus - plus
        toward[2] = 0.0
        toward /= np.linalg.norm(toward)
        assert float(np.dot(cation_dir[:2], toward[:2])) > 0.85
        span = float(np.linalg.norm(plus - minus))
        assert abs(span - IONIC_DOCK_DISTANCE) < 0.08
        starts.append(plus[:2])
        ends.append(minus[:2])
    a, b = starts
    c, d = ends
    def orient(p, q, r):
        value = (r[1] - p[1]) * (q[0] - p[0]) - (r[0] - p[0]) * (q[1] - p[1])
        if abs(value) < 1e-9:
            return 0
        return 1 if value > 0 else 2
    crossed = orient(a, c, b) != orient(a, c, d) and orient(b, d, a) != orient(b, d, c)
    assert not crossed


def test_hemifumarate_intro_is_raised_and_tilted():
    from chemanimate.demos.cielo_chemistry import MESCALINIUM
    from chemanimate.demos.cielo_fumarate_chemistry import FUMARATE
    from chemanimate.drawing.dock import (
        HemifumarateDock,
        anion_settled_copy,
        cation_dock_motion,
        center_docked_targets,
        live_atom_point,
    )
    from chemanimate.drawing.molecule import Molecule

    cations = [Molecule(MESCALINIUM, target_span=2.0) for _ in range(2)]
    anion = Molecule(FUMARATE, target_span=2.2)
    dock = HemifumarateDock(cations, anion)
    dock.build()
    oxygens = [
        live_atom_point(anion, atom.index)
        for atom in anion._atom_records
        if atom.formal_charge < 0
    ]
    intro_axis = oxygens[1] - oxygens[0]
    assert abs(float(intro_axis[1])) > abs(float(intro_axis[0]))
    assert float(anion.get_center()[1]) > 0.3
    settled = anion_settled_copy(anion)
    packed = [
        live_atom_point(settled, atom.index)
        for atom in settled._atom_records
        if atom.formal_charge < 0
    ]
    packed_axis = packed[1] - packed[0]
    assert abs(float(packed_axis[0])) > abs(float(packed_axis[1]))
    assert float(settled.get_center()[1]) < float(anion.get_center()[1])
    motions = [
        cation_dock_motion(pair.cation, settled, pair.oxygen_index)
        for pair in dock.assignments
    ]
    settled, motions = center_docked_targets(dock.cations, settled, motions)
    assert abs(float(settled.get_center()[0])) < 0.9
    assert abs(float(settled.get_center()[1])) < 0.6
    assert float(anion.get_center()[0]) > 2.0
