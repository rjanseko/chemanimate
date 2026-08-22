"""Chemistry records, reaction steps, SMARTS transforms, and mhchem notation.

Atom/Bond helpers feed the drawable :class:`~chemanimate.drawing.molecule.Molecule`.
A :class:`Term` is one formula unit in a mixture or equation. A :class:`Step`
is what happens: mapped atoms, bond and atom changes, optional electron flow.
mhchem string helpers are headless.
"""

from __future__ import annotations

from dataclasses import KW_ONLY, dataclass, replace
from functools import lru_cache
from pathlib import Path

import numpy as np
from rdkit import Chem
from rdkit.Chem import AllChem, Descriptors, rdChemReactions, rdMolDescriptors

PHASES = ("s", "l", "g", "aq")
ROLES = (
    "substrate",
    "reagent",
    "catalyst",
    "solvent",
    "leaving_group",
    "spectator",
)
STEP_KINDS = ("elementary", "net", "phase", "association", "dissolution")
BOND_ACTIONS = ("form", "break", "change")
BALANCE_TOL = 1e-6
AMMONIUM_DEPROTONATION = "[NX4+;H3:1]>>[NX3+0;H2:1]"
CARBOXYL_DEPROTONATION = (
    "[CX3:1](=[OX1:2])[OX2H1:3]>>[CX3:1](=[OX1:2])[O-:3]"
)
_AMMONIUM_DEPROTONATIONS = (
    "[NX4+;H4:1]>>[NX3+0;H3:1]",
    AMMONIUM_DEPROTONATION,
    "[NX4+;H2:1]>>[NX3+0;H1:1]",
    "[NX4+;H1:1]>>[NX3+0;H0:1]",
)
DEPROTONATION_SMARTS = (*_AMMONIUM_DEPROTONATIONS, CARBOXYL_DEPROTONATION)


@dataclass(frozen=True)
class Atom:
    index: int
    symbol: str
    position: np.ndarray  # shape (3,)
    formal_charge: int = 0


@dataclass(frozen=True)
class Bond:
    begin: int
    end: int
    order: float  # 1, 1.5 (aromatic), 2, 3, …


def contact_support(atoms: list[Atom], bonds: list[Bond], index: int) -> int | None:
    """Neighbor a charged atom approaches through (C of C–N / C–O, else H)."""
    by_index = {atom.index: atom for atom in atoms}
    neighbors: list[Atom] = []
    for bond in bonds:
        other = (
            bond.end
            if bond.begin == index
            else bond.begin
            if bond.end == index
            else None
        )
        if other is not None and other in by_index:
            neighbors.append(by_index[other])
    heavies = [atom for atom in neighbors if atom.symbol != "H"]
    hydrogens = [atom for atom in neighbors if atom.symbol == "H"]
    if heavies:
        return heavies[0].index
    if hydrogens:
        return hydrogens[0].index
    return None


def contact_approach(
    atoms: list[Atom], bonds: list[Bond], index: int
) -> np.ndarray | None:
    """Unit vector from the supporting neighbor through atom ``index``.

    Ionic / hydrogen-bond approach, not a covalent bond angle. Ammonium
    uses C→N so N–H···O can sit near 180°. Carboxylate uses C→O.
    Hydroxide uses H→O. 2D layouts keep ``z = 0``.
    """
    support = contact_support(atoms, bonds, index)
    if support is None:
        return None
    by_index = {atom.index: atom for atom in atoms}
    vec = by_index[index].position - by_index[support].position
    norm = float(np.linalg.norm(vec))
    if norm < 1e-6:
        return None
    return vec / norm


def receiver_oxygen_indices(atoms: list[Atom]) -> tuple[int, ...]:
    """Carboxylate oxygens that accept an ionic contact (formal O⁻)."""
    return tuple(
        atom.index
        for atom in atoms
        if atom.symbol == "O" and atom.formal_charge < 0
    )


def pair_by_axis(
    donors: list[np.ndarray],
    receivers: list[np.ndarray],
    *,
    axis: int = 1,
    receiver_axis: int | None = None,
    reverse: bool = True,
    receiver_reverse: bool | None = None,
) -> tuple[int, ...]:
    """Match each donor to a receiver by sorting along an axis.

    Default: both along *y*, high to high, so stacked cations dock onto
    stacked oxygens without crossing. For a horizontal fumarate, pass
    ``receiver_axis=0`` and ``receiver_reverse=False`` so the upper cation
    takes the left-hand O⁻.
    """
    if len(donors) != len(receivers):
        raise ValueError(
            f"Need equally many donors and receivers; got {len(donors)} and "
            f"{len(receivers)}"
        )
    if not donors:
        return ()
    rec_axis = axis if receiver_axis is None else receiver_axis
    rec_reverse = reverse if receiver_reverse is None else receiver_reverse
    donor_order = sorted(
        range(len(donors)),
        key=lambda index: float(donors[index][axis]),
        reverse=reverse,
    )
    receiver_order = sorted(
        range(len(receivers)),
        key=lambda index: float(receivers[index][rec_axis]),
        reverse=rec_reverse,
    )
    assigned = [0] * len(donors)
    for donor, receiver in zip(donor_order, receiver_order):
        assigned[donor] = receiver
    return tuple(assigned)


def mol_from_smiles(smiles: str, *, add_hs: bool = False) -> Chem.Mol:
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise ValueError(f"Invalid SMILES: {smiles!r}")
    if add_hs:
        mol = Chem.AddHs(mol)
    return mol


def _inorganic_fragment(mol: Chem.Mol) -> bool:
    return all(atom.GetSymbol() != "C" for atom in mol.GetAtoms())


def _with_explicit_hs(mol: Chem.Mol, add_hs: bool | None) -> Chem.Mol:
    if add_hs is False:
        return mol
    if add_hs is True or _inorganic_fragment(mol):
        return Chem.AddHs(mol)
    return mol


def _fragment_span(mol: Chem.Mol) -> float:
    conf = mol.GetConformer()
    xs = [conf.GetAtomPosition(i).x for i in range(mol.GetNumAtoms())]
    ys = [conf.GetAtomPosition(i).y for i in range(mol.GetNumAtoms())]
    if not xs:
        return 0.0
    return max(max(xs) - min(xs), max(ys) - min(ys))


def _scale_fragment(mol: Chem.Mol, factor: float) -> None:
    if abs(factor - 1.0) < 1e-9:
        return
    conf = mol.GetConformer()
    count = mol.GetNumAtoms()
    cx = sum(conf.GetAtomPosition(i).x for i in range(count)) / count
    cy = sum(conf.GetAtomPosition(i).y for i in range(count)) / count
    for index in range(count):
        pos = conf.GetAtomPosition(index)
        conf.SetAtomPosition(
            index,
            (cx + (pos.x - cx) * factor, cy + (pos.y - cy) * factor, pos.z),
        )


def _rotate_xy(mol: Chem.Mol, angle: float, origin: np.ndarray) -> None:
    conf = mol.GetConformer()
    cos_a, sin_a = float(np.cos(angle)), float(np.sin(angle))
    for index in range(mol.GetNumAtoms()):
        pos = conf.GetAtomPosition(index)
        x, y = pos.x - origin[0], pos.y - origin[1]
        conf.SetAtomPosition(
            index,
            (origin[0] + cos_a * x - sin_a * y, origin[1] + sin_a * x + cos_a * y, pos.z),
        )


def _face_charged_atoms(mol: Chem.Mol, direction: np.ndarray) -> None:
    """Rotate so the contact approach (C→N / C→O) matches ``direction``."""
    atoms = extract_atoms(mol)
    bonds = extract_bonds(mol)
    charged = [atom for atom in atoms if atom.formal_charge != 0]
    if not charged:
        return
    centroid = sum((atom.position[:2] for atom in atoms), start=np.zeros(2))
    centroid /= max(len(atoms), 1)
    target = np.asarray(direction, dtype=float)[:2]
    site = max(
        charged,
        key=lambda atom: float(np.dot(atom.position[:2] - centroid, target)),
    )
    approach = contact_approach(atoms, bonds, site.index)
    if approach is None:
        vec = site.position[:2] - centroid
        if float(np.linalg.norm(vec)) < 1e-6:
            return
        approach = np.array([vec[0], vec[1], 0.0])
    angle = float(
        np.arctan2(target[1], target[0]) - np.arctan2(approach[1], approach[0])
    )
    _rotate_xy(mol, angle, centroid)


def _align_charge_axis(mol: Chem.Mol, axis: np.ndarray) -> None:
    """Spread two charge sites along ``axis`` (fumarate between two cations)."""
    atoms = extract_atoms(mol)
    charged = [atom for atom in atoms if atom.formal_charge != 0]
    if len(charged) < 2:
        return
    vec = charged[1].position[:2] - charged[0].position[:2]
    if float(np.linalg.norm(vec)) < 1e-6:
        return
    target = np.asarray(axis, dtype=float)[:2]
    angle = float(np.arctan2(target[1], target[0]) - np.arctan2(vec[1], vec[0]))
    centroid = sum((atom.position[:2] for atom in atoms), start=np.zeros(2))
    centroid /= max(len(atoms), 1)
    _rotate_xy(mol, angle, centroid)


def _orient_charged_fragments(mols: list[Chem.Mol]) -> None:
    """Align each ion's C–N / C–O approach toward its opposite-charge neighbor."""
    charges = [int(Chem.GetFormalCharge(mol)) for mol in mols]
    for index, mol in enumerate(mols):
        if charges[index] == 0:
            continue
        left = next(
            (other for other in range(index - 1, -1, -1) if charges[other] * charges[index] < 0),
            None,
        )
        right = next(
            (other for other in range(index + 1, len(mols)) if charges[other] * charges[index] < 0),
            None,
        )
        if left is not None and right is not None:
            _align_charge_axis(mol, np.array([1.0, 0.0]))
            continue
        if right is not None:
            _face_charged_atoms(mol, np.array([1.0, 0.0]))
        elif left is not None:
            _face_charged_atoms(mol, np.array([-1.0, 0.0]))


def _translate_xy(mol: Chem.Mol, delta) -> None:
    conf = mol.GetConformer()
    dx, dy = float(delta[0]), float(delta[1])
    for index in range(mol.GetNumAtoms()):
        pos = conf.GetAtomPosition(index)
        conf.SetAtomPosition(index, (pos.x + dx, pos.y + dy, pos.z))


def _charged_xy(mol: Chem.Mol) -> np.ndarray | None:
    conf = mol.GetConformer()
    points = [
        np.array([conf.GetAtomPosition(atom.GetIdx()).x, conf.GetAtomPosition(atom.GetIdx()).y])
        for atom in mol.GetAtoms()
        if atom.GetFormalCharge() != 0
    ]
    if not points:
        return None
    return sum(points) / len(points)


def _center_fragment(mol: Chem.Mol, xy) -> None:
    conf = mol.GetConformer()
    count = mol.GetNumAtoms()
    if count == 0:
        return
    cx = sum(conf.GetAtomPosition(i).x for i in range(count)) / count
    cy = sum(conf.GetAtomPosition(i).y for i in range(count)) / count
    _translate_xy(mol, (xy[0] - cx, xy[1] - cy))


IONIC_PACK_DISTANCE = 1.55


def _place_inorganic_salt(mols: list[Chem.Mol], *, contact: float = IONIC_PACK_DISTANCE) -> Chem.Mol | None:
    """Pack a cation with its anions as one formula unit (HO–Ca–OH)."""
    laid = [ensure_2d_coords(mol) for mol in mols]
    charges = [int(Chem.GetFormalCharge(mol)) for mol in laid]
    cations = [mol for mol, charge in zip(laid, charges) if charge > 0]
    anions = [mol for mol, charge in zip(laid, charges) if charge < 0]
    if len(cations) != 1 or not anions:
        return None
    cation = cations[0]
    _center_fragment(cation, (0.0, 0.0))
    count = len(anions)
    for index, anion in enumerate(anions):
        angle = np.pi if count == 2 and index == 0 else (
            0.0 if count == 2 else index * (2.0 * np.pi / count)
        )
        direction = np.array([np.cos(angle), np.sin(angle)])
        _face_charged_atoms(anion, -direction)
        site = _charged_xy(anion)
        if site is None:
            _center_fragment(anion, direction * contact)
            continue
        desired = direction * contact
        _translate_xy(anion, desired - site)
    combined = cation
    for extra in anions:
        combined = Chem.CombineMols(combined, extra)
    return combined


def _place_fragments(mols: list[Chem.Mol], *, gap: float = 2.8) -> Chem.Mol:
    """Give each fragment its own 2D layout and sit them in a row.

    Combined salts otherwise share one RDKit canvas and pile on top of each
    other (mescalinium + citrate + water as one overlapping scribble).
    Inorganic salts such as Ca(OH)₂ pack around the cation instead of a row.
    Each connected organic piece is scaled to the largest fragment so hydrate
    water stays readable next to an organic.
    """
    if mols and all(_inorganic_fragment(mol) for mol in mols):
        packed = _place_inorganic_salt(mols)
        if packed is not None:
            return packed
    laid = [ensure_2d_coords(mol) for mol in mols]
    spans = [_fragment_span(piece) for piece in laid]
    target = max(spans) if spans else 0.0
    for piece, span in zip(laid, spans):
        if span > 1e-6 and target > 1e-6:
            _scale_fragment(piece, target / span)
    _orient_charged_fragments(laid)
    cursor = 0.0
    for piece in laid:
        conf = piece.GetConformer()
        xs = [conf.GetAtomPosition(i).x for i in range(piece.GetNumAtoms())]
        ys = [conf.GetAtomPosition(i).y for i in range(piece.GetNumAtoms())]
        min_x = min(xs)
        max_x = max(xs)
        charged_ys = [
            conf.GetAtomPosition(i).y
            for i in range(piece.GetNumAtoms())
            if piece.GetAtomWithIdx(i).GetFormalCharge() != 0
        ]
        mid_y = (
            sum(charged_ys) / len(charged_ys)
            if charged_ys
            else 0.5 * (min(ys) + max(ys))
        )
        for index in range(piece.GetNumAtoms()):
            pos = conf.GetAtomPosition(index)
            conf.SetAtomPosition(
                index, (pos.x - min_x + cursor, pos.y - mid_y, pos.z)
            )
        cursor += (max_x - min_x) + gap
    combined = laid[0]
    for extra in laid[1:]:
        combined = Chem.CombineMols(combined, extra)
    return combined


def mol_from_term(term: Term, *, add_hs: bool | None = None) -> Chem.Mol:
    """RDKit mol for drawing every formula unit in ``term``.

    Inorganic fragments get explicit hydrogens so water and hydroxide render
    as H–O–H / H–O⁻ rather than a lone oxygen letter. Organic skeletons stay
    skeletal. Mapping/SMARTS still use :attr:`Term.structure_smiles`.
    """
    pieces: list[Chem.Mol] = []
    for smiles, count in term._parts():
        fragment = _with_explicit_hs(mol_from_smiles(smiles), add_hs)
        copies = max(1, int(count))
        pieces.extend(Chem.Mol(fragment) for _ in range(copies))
    if len(pieces) == 1:
        return pieces[0]
    return _place_fragments(pieces)


def ensure_2d_coords(mol: Chem.Mol) -> Chem.Mol:
    """Return a copy with 2D coordinates present."""
    mol = Chem.Mol(mol)
    if mol.GetNumConformers() == 0:
        AllChem.Compute2DCoords(mol)
    return mol


IONIC_PACK_DISTANCE_3D = 2.75
CA_O_DISTANCE_3D = 2.40
WATER_PACK_DISTANCE_3D = 2.80


def _atom_xyz(mol: Chem.Mol, index: int) -> np.ndarray:
    pos = mol.GetConformer().GetAtomPosition(index)
    return np.array([pos.x, pos.y, pos.z], dtype=float)


def _centroid_xyz(mol: Chem.Mol) -> np.ndarray:
    count = mol.GetNumAtoms()
    if count == 0:
        return np.zeros(3)
    return sum((_atom_xyz(mol, index) for index in range(count)), start=np.zeros(3)) / count


def _translate_xyz(mol: Chem.Mol, delta) -> None:
    conf = mol.GetConformer()
    dx, dy, dz = float(delta[0]), float(delta[1]), float(delta[2])
    for index in range(mol.GetNumAtoms()):
        pos = conf.GetAtomPosition(index)
        conf.SetAtomPosition(index, (pos.x + dx, pos.y + dy, pos.z + dz))


def _rotate_about(mol: Chem.Mol, matrix: np.ndarray, origin: np.ndarray) -> None:
    conf = mol.GetConformer()
    origin = np.asarray(origin, dtype=float)
    for index in range(mol.GetNumAtoms()):
        pos = _atom_xyz(mol, index)
        new = origin + matrix @ (pos - origin)
        conf.SetAtomPosition(index, (float(new[0]), float(new[1]), float(new[2])))


def _rotation_aligning(source: np.ndarray, target: np.ndarray) -> np.ndarray:
    src = np.asarray(source, dtype=float)
    dst = np.asarray(target, dtype=float)
    src_n = float(np.linalg.norm(src))
    dst_n = float(np.linalg.norm(dst))
    if src_n < 1e-9 or dst_n < 1e-9:
        return np.eye(3)
    src = src / src_n
    dst = dst / dst_n
    cosine = float(np.clip(np.dot(src, dst), -1.0, 1.0))
    if cosine > 1.0 - 1e-9:
        return np.eye(3)
    if cosine < -1.0 + 1e-9:
        helper = np.array([1.0, 0.0, 0.0]) if abs(src[0]) < 0.9 else np.array([0.0, 1.0, 0.0])
        axis = np.cross(src, helper)
        axis = axis / float(np.linalg.norm(axis))
        return 2.0 * np.outer(axis, axis) - np.eye(3)
    cross = np.cross(src, dst)
    skew = np.array(
        [
            [0.0, -cross[2], cross[1]],
            [cross[2], 0.0, -cross[0]],
            [-cross[1], cross[0], 0.0],
        ]
    )
    factor = (1.0 - cosine) / float(np.dot(cross, cross))
    return np.eye(3) + skew + skew @ skew * factor


def _charged_atoms(mol: Chem.Mol) -> list[Atom]:
    return [atom for atom in extract_atoms(mol) if atom.formal_charge != 0]


def _contact_site(mol: Chem.Mol, direction: np.ndarray) -> Atom | None:
    charged = _charged_atoms(mol)
    if not charged:
        return None
    centroid = _centroid_xyz(mol)
    target = np.asarray(direction, dtype=float)
    norm = float(np.linalg.norm(target))
    if norm < 1e-9:
        return charged[0]
    target = target / norm
    return max(
        charged, key=lambda atom: float(np.dot(atom.position - centroid, target))
    )


def _face_charged_atoms_3d(mol: Chem.Mol, direction: np.ndarray) -> None:
    """Rotate so the contact approach (C→N / C→O) matches ``direction``."""
    site = _contact_site(mol, direction)
    if site is None:
        return
    approach = contact_approach(extract_atoms(mol), extract_bonds(mol), site.index)
    centroid = _centroid_xyz(mol)
    if approach is None:
        vec = site.position - centroid
        if float(np.linalg.norm(vec)) < 1e-6:
            return
        approach = vec
    _rotate_about(mol, _rotation_aligning(approach, direction), centroid)


def _align_charge_axis_3d(mol: Chem.Mol, axis: np.ndarray) -> None:
    charged = _charged_atoms(mol)
    if len(charged) < 2:
        return
    vec = charged[1].position - charged[0].position
    if float(np.linalg.norm(vec)) < 1e-6:
        return
    _rotate_about(mol, _rotation_aligning(vec, axis), _centroid_xyz(mol))


def _combine_mols(mols: list[Chem.Mol]) -> Chem.Mol:
    combined = mols[0]
    for extra in mols[1:]:
        combined = Chem.CombineMols(combined, extra)
    return combined


def _contact_distance_3d(left: Chem.Mol, right: Chem.Mol) -> float:
    if _inorganic_fragment(left) or _inorganic_fragment(right):
        return CA_O_DISTANCE_3D
    return IONIC_PACK_DISTANCE_3D


def _place_inorganic_salt_3d(
    mols: list[Chem.Mol], *, contact: float = CA_O_DISTANCE_3D
) -> Chem.Mol | None:
    """Pack a cation with its anions as one formula unit (HO–Ca–OH)."""
    charges = [int(Chem.GetFormalCharge(mol)) for mol in mols]
    cations = [mol for mol, charge in zip(mols, charges) if charge > 0]
    anions = [mol for mol, charge in zip(mols, charges) if charge < 0]
    if len(cations) != 1 or not anions:
        return None
    cation = cations[0]
    _translate_xyz(cation, -_centroid_xyz(cation))
    count = len(anions)
    for index, anion in enumerate(anions):
        angle = (
            np.pi
            if count == 2 and index == 0
            else (0.0 if count == 2 else index * (2.0 * np.pi / count))
        )
        direction = np.array([np.cos(angle), np.sin(angle), 0.0])
        _face_charged_atoms_3d(anion, -direction)
        site = _contact_site(anion, -direction)
        desired = direction * contact
        if site is None:
            _translate_xyz(anion, desired - _centroid_xyz(anion))
            continue
        _translate_xyz(anion, desired - _atom_xyz(anion, site.index))
    return _combine_mols([cation, *anions])


def _pack_pair_3d(cation: Chem.Mol, anion: Chem.Mol) -> Chem.Mol:
    axis = np.array([1.0, 0.0, 0.0])
    _face_charged_atoms_3d(cation, axis)
    _face_charged_atoms_3d(anion, -axis)
    contact = _contact_distance_3d(cation, anion)
    cation_site = _contact_site(cation, axis)
    anion_site = _contact_site(anion, -axis)
    if cation_site is not None:
        _translate_xyz(cation, -_atom_xyz(cation, cation_site.index))
    else:
        _translate_xyz(cation, -_centroid_xyz(cation))
    target = axis * contact
    if anion_site is not None:
        _translate_xyz(anion, target - _atom_xyz(anion, anion_site.index))
    else:
        _translate_xyz(anion, target - _centroid_xyz(anion))
    return _combine_mols([cation, anion])


def _pack_sandwich_3d(left: Chem.Mol, anion: Chem.Mol, right: Chem.Mol) -> Chem.Mol:
    axis = np.array([1.0, 0.0, 0.0])
    _align_charge_axis_3d(anion, axis)
    _face_charged_atoms_3d(left, axis)
    _face_charged_atoms_3d(right, -axis)
    _translate_xyz(anion, -_centroid_xyz(anion))
    charged = sorted(_charged_atoms(anion), key=lambda atom: atom.position[0])
    left_oxygen, right_oxygen = charged[0], charged[-1]
    left_site = _contact_site(left, axis)
    right_site = _contact_site(right, -axis)
    left_contact = _contact_distance_3d(left, anion)
    right_contact = _contact_distance_3d(right, anion)
    if left_site is not None:
        _translate_xyz(
            left,
            (left_oxygen.position - axis * left_contact)
            - _atom_xyz(left, left_site.index),
        )
    else:
        _translate_xyz(
            left, left_oxygen.position - axis * left_contact - _centroid_xyz(left)
        )
    if right_site is not None:
        _translate_xyz(
            right,
            (right_oxygen.position + axis * right_contact)
            - _atom_xyz(right, right_site.index),
        )
    else:
        _translate_xyz(
            right, right_oxygen.position + axis * right_contact - _centroid_xyz(right)
        )
    return _combine_mols([left, anion, right])


def _orient_charged_fragments_3d(mols: list[Chem.Mol]) -> None:
    charges = [int(Chem.GetFormalCharge(mol)) for mol in mols]
    axis = np.array([1.0, 0.0, 0.0])
    for index, mol in enumerate(mols):
        if charges[index] == 0:
            continue
        left = next(
            (
                other
                for other in range(index - 1, -1, -1)
                if charges[other] * charges[index] < 0
            ),
            None,
        )
        right = next(
            (
                other
                for other in range(index + 1, len(mols))
                if charges[other] * charges[index] < 0
            ),
            None,
        )
        if left is not None and right is not None:
            _align_charge_axis_3d(mol, axis)
            continue
        if right is not None:
            _face_charged_atoms_3d(mol, axis)
        elif left is not None:
            _face_charged_atoms_3d(mol, -axis)


def _pack_row_3d(mols: list[Chem.Mol], *, gap: float = 3.2) -> Chem.Mol:
    _orient_charged_fragments_3d(mols)
    cursor = 0.0
    for piece in mols:
        xs = [_atom_xyz(piece, index)[0] for index in range(piece.GetNumAtoms())]
        min_x, max_x = min(xs), max(xs)
        charged = _charged_atoms(piece)
        mid = (
            sum((atom.position[1:] for atom in charged), start=np.zeros(2)) / len(charged)
            if charged
            else _centroid_xyz(piece)[1:]
        )
        _translate_xyz(piece, (cursor - min_x, -float(mid[0]), -float(mid[1])))
        cursor += (max_x - min_x) + gap
    return _combine_mols(mols)


def _is_water(mol: Chem.Mol) -> bool:
    symbols = sorted(atom.GetSymbol() for atom in mol.GetAtoms())
    return symbols == ["H", "H", "O"] or symbols == ["O"]


def _water_oxygen_index(mol: Chem.Mol) -> int:
    return next(
        (atom.GetIdx() for atom in mol.GetAtoms() if atom.GetSymbol() == "O"),
        0,
    )


def _face_water_hydrogen(water: Chem.Mol, toward: np.ndarray) -> None:
    """Point one O–H along ``toward`` so the water can hydrogen-bond."""
    atoms = extract_atoms(water)
    oxygen = next(atom for atom in atoms if atom.symbol == "O")
    hydrogen = next(atom for atom in atoms if atom.symbol == "H")
    approach = hydrogen.position - oxygen.position
    if float(np.linalg.norm(toward)) < 1e-6 or float(np.linalg.norm(approach)) < 1e-6:
        return
    _rotate_about(water, _rotation_aligning(approach, toward), oxygen.position)


def _ionic_contact_oxygens(host: Chem.Mol) -> set[int]:
    atoms = extract_atoms(host)
    cations = [atom for atom in atoms if atom.formal_charge > 0]
    oxygens = [atom for atom in atoms if atom.symbol == "O"]
    reserved: set[int] = set()
    for cation in cations:
        if not oxygens:
            break
        nearest = min(
            oxygens,
            key=lambda atom: float(np.linalg.norm(atom.position - cation.position)),
        )
        if float(np.linalg.norm(nearest.position - cation.position)) < 3.5:
            reserved.add(nearest.index)
    return reserved


def _place_waters_3d(waters: list[Chem.Mol], host: Chem.Mol) -> Chem.Mol:
    """Sit hydrate waters as O–H···O contacts on unused host oxygens."""
    if not waters:
        return host
    reserved = _ionic_contact_oxygens(host)
    sites = [
        atom
        for atom in extract_atoms(host)
        if atom.symbol == "O" and atom.index not in reserved
    ] or [atom for atom in extract_atoms(host) if atom.symbol == "O"]
    if not sites:
        sites = extract_atoms(host)
    cations = [
        atom.position for atom in extract_atoms(host) if atom.formal_charge > 0
    ]
    packed = host
    used: set[int] = set()
    placed: list[np.ndarray] = []
    for water in waters:
        available = [site for site in sites if site.index not in used] or sites
        occupied = [site.position for site in sites if site.index in used] + placed
        if occupied:
            site = max(
                available,
                key=lambda atom: min(
                    float(np.linalg.norm(atom.position - point))
                    for point in occupied
                ),
            )
        else:
            site = available[0]
        used.add(site.index)
        away = np.zeros(3)
        for cation in cations:
            vec = site.position - cation
            norm = float(np.linalg.norm(vec))
            if norm > 1e-6:
                away += vec / norm
        if float(np.linalg.norm(away)) < 1e-6:
            away = np.array([0.0, 0.0, 1.0])
        away = away / float(np.linalg.norm(away))
        if away[2] < 0.25:
            away = away + np.array([0.0, 0.0, 0.9])
            away = away / float(np.linalg.norm(away))
        target = site.position + away * WATER_PACK_DISTANCE_3D
        _face_water_hydrogen(water, site.position - target)
        oxygen = _water_oxygen_index(water)
        _translate_xyz(water, target - _atom_xyz(water, oxygen))
        host_atoms = extract_atoms(host)
        hold = away
        for _ in range(12):
            water_o = _atom_xyz(water, oxygen)
            _translate_xyz(
                water, site.position + hold * WATER_PACK_DISTANCE_3D - water_o
            )
            water_o = _atom_xyz(water, oxygen)
            clash = None
            clash_d = 2.15
            for atom in host_atoms:
                if atom.symbol == "H" or atom.index == site.index:
                    continue
                span = float(np.linalg.norm(water_o - atom.position))
                if span < clash_d:
                    clash_d = span
                    clash = atom.position
            if clash is None:
                break
            push = water_o - clash
            if float(np.linalg.norm(push)) < 1e-6:
                push = away
            hold = hold + 0.7 * push / float(np.linalg.norm(push))
            if float(np.linalg.norm(hold)) < 1e-6:
                hold = away
            hold = hold / float(np.linalg.norm(hold))
        _face_water_hydrogen(water, site.position - _atom_xyz(water, oxygen))
        _translate_xyz(
            water, site.position + hold * WATER_PACK_DISTANCE_3D - _atom_xyz(water, oxygen)
        )
        placed.append(_atom_xyz(water, oxygen))
        packed = Chem.CombineMols(packed, water)
    return packed


def _pack_repeated_pairs_3d(
    cations: list[Chem.Mol], anions: list[Chem.Mol]
) -> Chem.Mol:
    """Two (or more) 1:1 ion pairs side by side — a sesquihydrate cell."""
    gap = 7.2
    pairs = []
    for index, (cation, anion) in enumerate(zip(cations, anions)):
        pair = _pack_pair_3d(cation, anion)
        _translate_xyz(pair, (0.0, index * gap, 0.0))
        pairs.append(pair)
    return _combine_mols(pairs)


def _hydrate_cell(hydrate: float) -> tuple[int, int]:
    """Smallest drawable cell: ``(formula-unit repeats, water count)``.

    A sesquihydrate (1.5) becomes two salts and three waters so the
    3D model can show the true hydrate stoichiometry.
    """
    if hydrate <= BALANCE_TOL:
        return 1, 0
    for repeats in range(1, 9):
        waters = repeats * hydrate
        if abs(waters - round(waters)) < 1e-6:
            return repeats, int(round(waters))
    return 1, max(1, int(hydrate + 1.0 - 1e-9))


def _embed_term_3d(term: Term, *, seed: int) -> Chem.Mol:
    repeats, water_count = _hydrate_cell(term.hydrate)
    pieces: list[Chem.Mol] = []
    for smiles, count in term._parts():
        if term.hydrate and smiles == "O":
            continue
        fragment = _with_explicit_hs(mol_from_smiles(smiles), None)
        copies = max(1, int(count)) * repeats
        pieces.extend(Chem.Mol(fragment) for _ in range(copies))
    if water_count:
        water = _with_explicit_hs(mol_from_smiles("O"), True)
        pieces.extend(Chem.Mol(water) for _ in range(water_count))
    if not pieces:
        raise RuntimeError("RDKit failed to embed a 3D conformer")
    embedded = [
        _embed_fragment_3d(fragment, seed=seed + index * 17)
        for index, fragment in enumerate(pieces)
    ]
    return _place_fragments_3d(embedded)


def _pack_ions_3d(mols: list[Chem.Mol]) -> Chem.Mol:
    waters = [mol for mol in mols if _is_water(mol)]
    ions = [mol for mol in mols if not _is_water(mol)]
    body = ions or mols
    charges = [int(Chem.GetFormalCharge(mol)) for mol in body]
    cations = [mol for mol, charge in zip(body, charges) if charge > 0]
    anions = [mol for mol, charge in zip(body, charges) if charge < 0]
    if len(cations) == 1 and len(anions) == 1:
        packed = _pack_pair_3d(cations[0], anions[0])
    elif len(cations) == 2 and len(anions) == 1:
        packed = _pack_sandwich_3d(cations[0], anions[0], cations[1])
    elif cations and anions and len(cations) == len(anions):
        packed = _pack_repeated_pairs_3d(cations, anions)
    else:
        packed = _pack_row_3d(body)
    return _place_waters_3d(waters, packed)


def _place_fragments_3d(mols: list[Chem.Mol]) -> Chem.Mol:
    if len(mols) == 1:
        return mols[0]
    if all(_inorganic_fragment(mol) for mol in mols):
        packed = _place_inorganic_salt_3d(mols)
        if packed is not None:
            return packed
    return _pack_ions_3d(mols)


def _embed_fragment_3d(mol: Chem.Mol, *, seed: int) -> Chem.Mol:
    mol_h = Chem.AddHs(Chem.Mol(mol))
    if mol_h.GetNumAtoms() == 0:
        return mol_h
    if mol_h.GetNumAtoms() == 1:
        conf = Chem.Conformer(1)
        conf.SetAtomPosition(0, (0.0, 0.0, 0.0))
        mol_h.RemoveAllConformers()
        mol_h.AddConformer(conf, assignId=True)
        return mol_h
    params = AllChem.ETKDGv3()
    params.randomSeed = int(seed) % (2**31)
    status = AllChem.EmbedMolecule(mol_h, params)
    if status != 0:
        params.useRandomCoords = True
        status = AllChem.EmbedMolecule(mol_h, params)
    if status != 0:
        raise RuntimeError("RDKit failed to embed a 3D conformer")
    AllChem.MMFFOptimizeMolecule(mol_h, maxIters=200)
    return mol_h


def ensure_3d_coords(
    mol: Chem.Mol | Term, *, seed: int = 0xC0FFEE
) -> Chem.Mol:
    """Embed each fragment in 3D, then pack ions at a contact distance.

    Adds hydrogens for ETKDG+MMFF. Disconnected salts are not one
    distance-geometry soup: opposite-charge sites face each other at an
    N···O or Ca···O contact. A ``Term`` with ``hydrate`` uses the smallest
    integer cell (sesquihydrate → two salts + three waters) and hydrogen-
    bonds those waters to unused host oxygens.
    """
    if isinstance(mol, Term):
        return _embed_term_3d(mol, seed=seed)
    mol = Chem.Mol(mol)
    fragments = Chem.GetMolFrags(mol, asMols=True)
    if not fragments:
        fragments = (mol,)
    embedded = [
        _embed_fragment_3d(fragment, seed=seed + index * 17)
        for index, fragment in enumerate(fragments)
    ]
    return _place_fragments_3d(list(embedded))


_MODEL_RADIUS = {"H": 0.30, "C": 0.52, "N": 0.50, "O": 0.48, "Ca": 0.85}
_MODEL_COLOR = {
    "H": (0.965, 0.953, 0.910),
    "C": (0.620, 0.659, 0.702),
    "N": (0.533, 0.722, 0.965),
    "O": (0.898, 0.471, 0.427),
    "Ca": (0.533, 0.722, 0.965),
    "S": (0.918, 0.906, 0.533),
    "P": (0.792, 0.914, 0.510),
    "F": (0.584, 0.894, 0.329),
    "Cl": (0.584, 0.894, 0.329),
    "Br": (0.898, 0.471, 0.427),
    "I": (0.843, 0.529, 1.000),
}
_BOND_RADIUS = 0.12
_3D_FORMATS = {
    ".sdf": "sdf",
    ".sd": "sdf",
    ".mol": "mol",
    ".mdl": "mol",
    ".pdb": "pdb",
    ".xyz": "xyz",
    ".gltf": "gltf",
}


def write_3d_model(
    source: Chem.Mol | Term,
    path: str | Path,
    *,
    seed: int = 0xC0FFEE,
) -> Path:
    """Write a packed 3D conformer as SDF, MOL, PDB, XYZ, or glTF.

    ``Term`` values go through :func:`ensure_3d_coords`, including the
    hydrate cell. Chemistry formats keep the coordinates; ``.gltf`` is a
    ball-and-stick mesh for a 3D viewer.
    """
    dest = Path(path)
    kind = _3D_FORMATS.get(dest.suffix.lower())
    if kind is None:
        raise ValueError(
            f"Unsupported 3D model type {dest.suffix!r}; "
            f"use {', '.join(sorted(_3D_FORMATS))}"
        )
    if isinstance(source, Term):
        mol = ensure_3d_coords(source, seed=seed)
        mol.SetProp("_Name", source.key)
    else:
        mol = ensure_3d_coords(source, seed=seed)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if kind == "sdf":
        writer = Chem.SDWriter(str(dest))
        writer.write(mol)
        writer.close()
    elif kind == "mol":
        Chem.MolToMolFile(mol, str(dest))
    elif kind == "pdb":
        Chem.MolToPDBFile(mol, str(dest))
    elif kind == "xyz":
        Chem.MolToXYZFile(mol, str(dest))
    else:
        dest.write_text(_gltf_ball_and_stick(mol), encoding="utf-8")
    return dest


def _unit(vector: np.ndarray) -> np.ndarray:
    norm = float(np.linalg.norm(vector))
    if norm < 1e-9:
        return np.array([0.0, 1.0, 0.0])
    return vector / norm


def _quat_from_to(source: np.ndarray, target: np.ndarray) -> list[float]:
    src = _unit(source)
    dst = _unit(target)
    cosine = float(np.clip(np.dot(src, dst), -1.0, 1.0))
    if cosine > 1.0 - 1e-9:
        return [0.0, 0.0, 0.0, 1.0]
    if cosine < -1.0 + 1e-9:
        helper = np.array([1.0, 0.0, 0.0]) if abs(src[0]) < 0.9 else np.array([0.0, 1.0, 0.0])
        axis = _unit(np.cross(src, helper))
        return [float(axis[0]), float(axis[1]), float(axis[2]), 0.0]
    cross = np.cross(src, dst)
    return [
        float(cross[0]),
        float(cross[1]),
        float(cross[2]),
        float(1.0 + cosine),
    ]


def _icosphere(subdivisions: int = 2) -> tuple[np.ndarray, np.ndarray]:
    phi = (1.0 + 5**0.5) / 2.0
    verts = [
        (-1, phi, 0),
        (1, phi, 0),
        (-1, -phi, 0),
        (1, -phi, 0),
        (0, -1, phi),
        (0, 1, phi),
        (0, -1, -phi),
        (0, 1, -phi),
        (phi, 0, -1),
        (phi, 0, 1),
        (-phi, 0, -1),
        (-phi, 0, 1),
    ]
    faces = [
        (0, 11, 5),
        (0, 5, 1),
        (0, 1, 7),
        (0, 7, 10),
        (0, 10, 11),
        (1, 5, 9),
        (5, 11, 4),
        (11, 10, 2),
        (10, 7, 6),
        (7, 1, 8),
        (3, 9, 4),
        (3, 4, 2),
        (3, 2, 6),
        (3, 6, 8),
        (3, 8, 9),
        (4, 9, 5),
        (2, 4, 11),
        (6, 2, 10),
        (8, 6, 7),
        (9, 8, 1),
    ]
    points = [_unit(np.array(vert, dtype=float)) for vert in verts]
    lookup: dict[tuple[int, int], int] = {}

    def midpoint(left: int, right: int) -> int:
        key = (left, right) if left < right else (right, left)
        if key not in lookup:
            lookup[key] = len(points)
            points.append(_unit(points[left] + points[right]))
        return lookup[key]

    for _ in range(subdivisions):
        refined: list[tuple[int, int, int]] = []
        for a, b, c in faces:
            ab, bc, ca = midpoint(a, b), midpoint(b, c), midpoint(c, a)
            refined.extend(((a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)))
        faces = refined
    return np.stack(points), np.array(faces, dtype=np.uint16)


def _cylinder(sides: int = 12) -> tuple[np.ndarray, np.ndarray]:
    angles = np.linspace(0.0, 2.0 * np.pi, sides, endpoint=False)
    ring = np.stack([np.cos(angles), np.zeros(sides), np.sin(angles)], axis=1)
    verts = np.vstack([ring, ring + np.array([0.0, 1.0, 0.0])])
    faces: list[tuple[int, int, int]] = []
    for index in range(sides):
        nxt = (index + 1) % sides
        faces.append((index, nxt, sides + index))
        faces.append((nxt, sides + nxt, sides + index))
    return verts, np.array(faces, dtype=np.uint16)


def _pack_mesh(verts: np.ndarray, faces: np.ndarray) -> tuple[bytes, int, int, list[float]]:
    positions = verts.astype(np.float32)
    if verts.shape[0] and np.allclose(np.ptp(verts[:, 1]), 1.0, atol=1e-3):
        normals = np.array(verts, copy=True)
        normals[:, 1] = 0.0
        norms = np.linalg.norm(normals, axis=1, keepdims=True)
        normals = np.divide(normals, np.maximum(norms, 1e-9)).astype(np.float32)
    else:
        normals = verts.astype(np.float32)
    indices = faces.astype(np.uint16).reshape(-1)
    payload = positions.tobytes() + normals.tobytes() + indices.tobytes()
    payload += b"\x00" * ((-len(payload)) % 4)
    bounds = [float(v) for v in (*positions.min(axis=0), *positions.max(axis=0))]
    return payload, positions.nbytes, normals.nbytes, bounds


def _gltf_ball_and_stick(mol: Chem.Mol) -> str:
    import base64
    import json

    sphere_v, sphere_f = _icosphere(2)
    cyl_v, cyl_f = _cylinder()
    sphere_bytes, sphere_pos, sphere_norm, sphere_box = _pack_mesh(sphere_v, sphere_f)
    cyl_bytes, cyl_pos, cyl_norm, cyl_box = _pack_mesh(cyl_v, cyl_f)
    blob = sphere_bytes + cyl_bytes
    sphere_idx = sphere_pos + sphere_norm
    cyl_off = len(sphere_bytes)
    atoms = extract_atoms(mol)
    bonds = extract_bonds(mol)
    colors = sorted({atom.symbol for atom in atoms} | {"bond"})
    materials = []
    color_index = {}
    for symbol in colors:
        rgb = _MODEL_COLOR.get(symbol, (0.965, 0.953, 0.910))
        if symbol == "bond":
            rgb = (0.890, 0.878, 0.843)
        color_index[symbol] = len(materials)
        materials.append(
            {
                "name": symbol,
                "pbrMetallicRoughness": {
                    "baseColorFactor": [rgb[0], rgb[1], rgb[2], 1.0],
                    "metallicFactor": 0.05,
                    "roughnessFactor": 0.55,
                },
            }
        )
    meshes = []
    mesh_for_symbol: dict[str, int] = {}
    for symbol in colors:
        if symbol == "bond":
            meshes.append(
                {
                    "name": "bond",
                    "primitives": [
                        {
                            "attributes": {"POSITION": 3, "NORMAL": 4},
                            "indices": 5,
                            "material": color_index["bond"],
                        }
                    ],
                }
            )
            mesh_for_symbol["bond"] = len(meshes) - 1
            continue
        meshes.append(
            {
                "name": symbol,
                "primitives": [
                    {
                        "attributes": {"POSITION": 0, "NORMAL": 1},
                        "indices": 2,
                        "material": color_index[symbol],
                    }
                ],
            }
        )
        mesh_for_symbol[symbol] = len(meshes) - 1
    nodes = []
    for atom in atoms:
        radius = _MODEL_RADIUS.get(atom.symbol, 0.50)
        nodes.append(
            {
                "mesh": mesh_for_symbol[atom.symbol],
                "translation": [float(v) for v in atom.position],
                "scale": [radius, radius, radius],
                "name": atom.symbol,
            }
        )
    axis = np.array([0.0, 1.0, 0.0])
    by_index = {atom.index: atom for atom in atoms}
    for bond in bonds:
        start = by_index[bond.begin].position
        end = by_index[bond.end].position
        span = end - start
        length = float(np.linalg.norm(span))
        if length < 1e-6:
            continue
        quat = _quat_from_to(axis, span)
        qn = float(np.linalg.norm(quat))
        rotation = [q / qn for q in quat]
        radius = _BOND_RADIUS * (1.15 if bond.order >= 1.5 else 1.0)
        nodes.append(
            {
                "mesh": mesh_for_symbol["bond"],
                "translation": [float(v) for v in start],
                "rotation": rotation,
                "scale": [radius, length, radius],
                "name": "bond",
            }
        )
    document = {
        "asset": {"version": "2.0", "generator": "chemanimate"},
        "scene": 0,
        "scenes": [{"nodes": list(range(len(nodes)))}],
        "nodes": nodes,
        "meshes": meshes,
        "materials": materials,
        "accessors": [
            {
                "bufferView": 0,
                "componentType": 5126,
                "count": len(sphere_v),
                "type": "VEC3",
                "min": sphere_box[:3],
                "max": sphere_box[3:],
            },
            {
                "bufferView": 1,
                "componentType": 5126,
                "count": len(sphere_v),
                "type": "VEC3",
            },
            {
                "bufferView": 2,
                "componentType": 5123,
                "count": int(sphere_f.size),
                "type": "SCALAR",
            },
            {
                "bufferView": 3,
                "componentType": 5126,
                "count": len(cyl_v),
                "type": "VEC3",
                "min": cyl_box[:3],
                "max": cyl_box[3:],
            },
            {
                "bufferView": 4,
                "componentType": 5126,
                "count": len(cyl_v),
                "type": "VEC3",
            },
            {
                "bufferView": 5,
                "componentType": 5123,
                "count": int(cyl_f.size),
                "type": "SCALAR",
            },
        ],
        "bufferViews": [
            {"buffer": 0, "byteOffset": 0, "byteLength": sphere_pos, "target": 34962},
            {
                "buffer": 0,
                "byteOffset": sphere_pos,
                "byteLength": sphere_norm,
                "target": 34962,
            },
            {
                "buffer": 0,
                "byteOffset": sphere_idx,
                "byteLength": len(sphere_bytes) - sphere_idx,
                "target": 34963,
            },
            {"buffer": 0, "byteOffset": cyl_off, "byteLength": cyl_pos, "target": 34962},
            {
                "buffer": 0,
                "byteOffset": cyl_off + cyl_pos,
                "byteLength": cyl_norm,
                "target": 34962,
            },
            {
                "buffer": 0,
                "byteOffset": cyl_off + cyl_pos + cyl_norm,
                "byteLength": len(cyl_bytes) - cyl_pos - cyl_norm,
                "target": 34963,
            },
        ],
        "buffers": [
            {
                "byteLength": len(blob),
                "uri": "data:application/octet-stream;base64,"
                + base64.b64encode(blob).decode("ascii"),
            }
        ],
    }
    return json.dumps(document)


def extract_atoms(mol: Chem.Mol, conf_id: int = -1) -> list[Atom]:
    conf = mol.GetConformer(conf_id)
    atoms: list[Atom] = []
    for atom in mol.GetAtoms():
        pos = conf.GetAtomPosition(atom.GetIdx())
        atoms.append(
            Atom(
                index=atom.GetIdx(),
                symbol=atom.GetSymbol(),
                position=np.array([pos.x, pos.y, pos.z], dtype=float),
                formal_charge=int(atom.GetFormalCharge()),
            )
        )
    return atoms


def extract_bonds(mol: Chem.Mol) -> list[Bond]:
    bonds: list[Bond] = []
    for bond in mol.GetBonds():
        bonds.append(
            Bond(
                begin=bond.GetBeginAtomIdx(),
                end=bond.GetEndAtomIdx(),
                order=float(bond.GetBondTypeAsDouble()),
            )
        )
    return bonds


def center_and_scale(
    positions: np.ndarray,
    *,
    target_span: float = 5.0,
    min_source_span: float = 0.0,
    scale_span: float | None = None,
) -> np.ndarray:
    """Center at origin and scale so the largest XY span ≈ target_span.

    ``min_source_span`` is a floor on the pre-scale width so a two-atom ion
    does not get stretched to the same on-screen span as a full organic.
    ``scale_span`` overrides the bounding-box width (use the largest fragment
    of a salt so the pieces keep organic size instead of shrinking as a block).
    """
    if positions.size == 0:
        return positions
    centered = positions - positions.mean(axis=0)
    xy = centered[:, :2]
    span = float(np.ptp(xy, axis=0).max()) if xy.size else 0.0
    if span < 1e-9 and not scale_span:
        return centered
    source = span if scale_span is None else scale_span
    return centered * (target_span / max(source, min_source_span, 1e-9))


@dataclass(frozen=True)
class StructureFacts:
    """Cached RDKit facts for one SMILES graph."""

    canonical: str
    formula: str
    charge: int
    average_mass: float
    atoms: tuple[tuple[str, int], ...]


@lru_cache(maxsize=None)
def structure_facts(smiles: str) -> StructureFacts:
    mol = mol_from_smiles(smiles)
    counts: dict[str, int] = {}
    for atom in mol.GetAtoms():
        counts[atom.GetSymbol()] = counts.get(atom.GetSymbol(), 0) + 1
        hydrogens = atom.GetTotalNumHs()
        if hydrogens:
            counts["H"] = counts.get("H", 0) + hydrogens
    return StructureFacts(
        canonical=Chem.MolToSmiles(mol),
        formula=rdMolDescriptors.CalcMolFormula(mol),
        charge=int(Chem.GetFormalCharge(mol)),
        average_mass=float(Descriptors.MolWt(mol)),
        atoms=tuple(sorted(counts.items())),
    )


def hill_formula(counts: dict[str, float], charge: float = 0.0) -> str:
    """Hill-order formula with an RDKit-style charge suffix (``C6H5O7-3``).

    Carbon then hydrogen lead when carbon is present, otherwise everything is
    alphabetical. Fractional counts (hydrates) are kept as decimals.
    """

    def render(symbol: str) -> str:
        n = counts[symbol]
        if abs(n - 1.0) < BALANCE_TOL:
            return symbol
        return f"{symbol}{int(n) if float(n).is_integer() else f'{n:g}'}"

    if "C" in counts:
        order = [s for s in ("C", "H") if s in counts]
        order += sorted(s for s in counts if s not in ("C", "H"))
    else:
        order = sorted(counts)
    body = "".join(render(s) for s in order if counts[s])
    if abs(charge) < BALANCE_TOL:
        return body
    sign = "+" if charge > 0 else "-"
    magnitude = abs(charge)
    tail = sign if abs(magnitude - 1.0) < BALANCE_TOL else f"{sign}{magnitude:g}"
    return body + tail


def _require_phase(phase: str) -> str:
    if phase not in PHASES:
        raise ValueError(f"Unknown phase {phase!r}; use one of {PHASES}")
    return phase


def _require_role(role: str | None) -> str | None:
    if role is not None and role not in ROLES:
        raise ValueError(f"Unknown role {role!r}; use one of {ROLES}")
    return role


def _unit_parts(smiles: str, hydrate: float = 0.0) -> tuple[tuple[str, float], ...]:
    parts = [(piece, 1.0) for piece in smiles.split(".") if piece]
    if hydrate:
        parts.append(("O", float(hydrate)))
    return tuple(parts)


def _int_prop(atom: Chem.Atom, name: str) -> int | None:
    if not atom.HasProp(name):
        return None
    return int(atom.GetIntProp(name))


@dataclass(frozen=True)
class Term:
    """A formula unit as it appears in a mixture or equation."""

    key: str
    smiles: str
    _: KW_ONLY
    tex: str
    count: float = 1.0
    phase: str = "aq"
    role: str | None = None
    marker: str | None = None
    hydrate: float = 0.0
    graph: str | None = None

    def __post_init__(self) -> None:
        _require_phase(self.phase)
        _require_role(self.role)
        parts = _unit_parts(self.smiles, self.hydrate)
        if not parts:
            raise ValueError(f"Term {self.key!r} needs at least one SMILES part")
        for smiles, _count in parts:
            structure_facts(smiles)

    def _parts(self) -> tuple[tuple[str, float], ...]:
        return _unit_parts(self.smiles, self.hydrate)

    def _totals(self) -> tuple[dict[str, float], float, float]:
        atoms: dict[str, float] = {}
        charge = 0.0
        mass = 0.0
        for smiles, count in self._parts():
            facts = structure_facts(smiles)
            for symbol, n in facts.atoms:
                atoms[symbol] = atoms.get(symbol, 0.0) + n * count
            charge += facts.charge * count
            mass += facts.average_mass * count
        return atoms, charge, mass

    @property
    def atom_counts(self) -> dict[str, float]:
        return self._totals()[0]

    @property
    def charge(self) -> float:
        return self._totals()[1]

    @property
    def average_mass(self) -> float:
        return self._totals()[2]

    @property
    def formula(self) -> str:
        return hill_formula(self.atom_counts, self.charge)

    @property
    def part_formulas(self) -> tuple[str, ...]:
        return tuple(structure_facts(smiles).formula for smiles, _count in self._parts())

    @property
    def canonical_smiles(self) -> str:
        pieces: list[str] = []
        for smiles, count in self._parts():
            reps = int(count) if float(count).is_integer() else 1
            pieces.extend([structure_facts(smiles).canonical] * max(reps, 1))
        return ".".join(pieces)

    @property
    def structure_smiles(self) -> str:
        return self.graph or self._parts()[0][0]

    def scaled(self, count: float | None = None) -> tuple[dict[str, float], float]:
        """Atom counts and charge multiplied by a stoichiometric coefficient."""
        n = self.count if count is None else count
        atoms = {symbol: value * n for symbol, value in self.atom_counts.items()}
        return atoms, self.charge * n

    def as_role(self, role: str) -> Term:
        return replace(self, role=_require_role(role))

    def marked(self, marker: str) -> Term:
        return replace(self, marker=marker)

    def __mul__(self, count: float) -> Term:
        if not isinstance(count, (int, float)):
            return NotImplemented
        return replace(self, count=float(count))

    def __rmul__(self, count: float) -> Term:
        return self.__mul__(count)

    def as_tex(self, *, include_phase: bool = True) -> str:
        """mhchem fragment (coefficient, formula, optional phase)."""
        coefficient = "" if abs(self.count - 1.0) < BALANCE_TOL else f"{self.count:g}"
        body = " ".join(part for part in (coefficient, self.tex) if part)
        if include_phase and self.phase:
            body += f" ({self.phase})"
        if self.marker:
            body += f" {self.marker}"
        return body


def format_terms(terms: tuple[Term, ...], *, include_phase: bool = True) -> str:
    """Join terms as an mhchem sum, e.g. ``2 H2O (l) + OH-``."""
    return " + ".join(term.as_tex(include_phase=include_phase) for term in terms)


def formula_to_tex(formula: str) -> str:
    """Wrap a chemical formula or equation body for mhchem."""
    return rf"\ce{{{formula}}}"


def _term_totals(terms: tuple[Term, ...]) -> tuple[dict[str, float], float]:
    """Aggregate atom counts and charge for stoichiometric terms."""
    atoms: dict[str, float] = {}
    charge = 0.0
    for term in terms:
        part_atoms, part_charge = term.scaled()
        for symbol, n in part_atoms.items():
            atoms[symbol] = atoms.get(symbol, 0.0) + n
        charge += part_charge
    return atoms, charge


@dataclass(frozen=True)
class AtomMap:
    """One atom traced from a reactant graph into a product graph."""

    reactant_index: int
    product_index: int
    symbol: str
    map_number: int | None = None


@dataclass(frozen=True)
class AtomChange:
    """Charge or hydrogen-count change on a mapped atom."""

    atom: int
    charge_from: int
    charge_to: int
    hydrogens_from: int
    hydrogens_to: int
    map_number: int | None = None


@dataclass(frozen=True)
class BondChange:
    """A bond that forms, breaks, or changes order. Atom indices are reactant indices."""

    action: str
    begin: int
    end: int
    order_from: float
    order_to: float

    def __post_init__(self) -> None:
        if self.action not in BOND_ACTIONS:
            raise ValueError(f"Unknown bond action {self.action!r}; use one of {BOND_ACTIONS}")


@dataclass(frozen=True)
class ElectronPush:
    """Curved-arrow electron flow. A 1-tuple is an atom; a 2-tuple is a bond."""

    source: tuple[int, ...]
    target: tuple[int, ...]
    electrons: int = 2

    def __post_init__(self) -> None:
        if not self.source or not self.target:
            raise ValueError("ElectronPush needs a source and a target")
        if self.electrons not in (1, 2):
            raise ValueError("ElectronPush.electrons must be 1 or 2")


@dataclass(frozen=True)
class Conditions:
    """Structured reaction conditions. ``note`` is the mhchem arrow caption."""

    note: str | None = None
    solvent: str | None = None
    temperature: str | None = None
    catalyst: str | None = None
    light: bool = False


@dataclass(frozen=True)
class Step:
    """A transformation: reactants to products, with optional mapping and changes."""

    key: str
    reactants: tuple[Term, ...]
    products: tuple[Term, ...]
    kind: str = "net"
    reversible: bool = False
    smarts: str | None = None
    mapping: tuple[AtomMap, ...] = ()
    atom_changes: tuple[AtomChange, ...] = ()
    bond_changes: tuple[BondChange, ...] = ()
    pushes: tuple[ElectronPush, ...] = ()
    conditions: Conditions | None = None

    def __post_init__(self) -> None:
        if not self.key:
            raise ValueError("Step key cannot be empty")
        if not self.reactants or not self.products:
            raise ValueError(f"Step {self.key!r} needs reactants and products")
        if self.kind not in STEP_KINDS:
            raise ValueError(f"Unknown step kind {self.kind!r}; use one of {STEP_KINDS}")

    @property
    def product(self) -> Term:
        return self.products[0]

    @property
    def substrate(self) -> Term:
        """Primary reactant: the term marked ``substrate``, else ``reactants[0]``."""
        for term in self.reactants:
            if term.role == "substrate":
                return term
        return self.reactants[0]

    @property
    def arrow(self) -> str:
        return "<=>" if self.reversible else "->"

    @property
    def equation_arrow(self) -> str:
        note = self.conditions.note if self.conditions else None
        return f"{self.arrow}[{note}]" if note else self.arrow

    def equation_tex(self, *, include_phase: bool = False) -> str:
        reactants = format_terms(self.reactants, include_phase=include_phase)
        products = format_terms(self.products, include_phase=include_phase)
        return formula_to_tex(f"{reactants} {self.equation_arrow} {products}")

    def equation_parts(self, *, include_phase: bool = False) -> tuple[tuple[str, str], ...]:
        """Named mhchem fragments for a highlightable :class:`~chemanimate.drawing.equation.ChemicalEquation`."""
        parts: list[tuple[str, str]] = []
        for index, term in enumerate(self.reactants):
            if index:
                parts.append((f"plus_r{index}", formula_to_tex("+")))
            parts.append(
                (term.key, formula_to_tex(term.as_tex(include_phase=include_phase)))
            )
        parts.append(("arrow", formula_to_tex(self.equation_arrow)))
        for index, term in enumerate(self.products):
            if index:
                parts.append((f"plus_p{index}", formula_to_tex("+")))
            parts.append(
                (term.key, formula_to_tex(term.as_tex(include_phase=include_phase)))
            )
        return tuple(parts)

    def atom_balance(self) -> dict[str, float]:
        """Product minus reactant atom counts (all zero when balanced)."""
        reactant_atoms, _ = _term_totals(self.reactants)
        product_atoms, _ = _term_totals(self.products)
        symbols = reactant_atoms.keys() | product_atoms.keys()
        return {
            symbol: delta
            for symbol in symbols
            if abs(
                delta := product_atoms.get(symbol, 0.0)
                - reactant_atoms.get(symbol, 0.0)
            )
            > BALANCE_TOL
        }

    def charge_balance(self) -> float:
        """Product minus reactant net charge (zero when balanced)."""
        charge = _term_totals(self.products)[1] - _term_totals(self.reactants)[1]
        return 0.0 if abs(charge) < BALANCE_TOL else charge

    def warnings(self) -> list[str]:
        issues: list[str] = []
        delta = self.atom_balance()
        if delta:
            detail = ", ".join(f"{s}{n:+g}" for s, n in sorted(delta.items()))
            issues.append(f"{self.key}: atom imbalance ({detail})")
        charge = self.charge_balance()
        if charge:
            issues.append(f"{self.key}: charge imbalance ({charge:+g})")
        return issues

    def around(
        self,
        *,
        key: str | None = None,
        reagents: tuple[Term, ...] = (),
        coproducts: tuple[Term, ...] = (),
        reversible: bool | None = None,
        conditions: Conditions | None = None,
    ) -> Step:
        """Append stoichiometric spectators. Mapped partners already on the Step stay."""
        return replace(
            self,
            key=key or self.key,
            reactants=(*self.reactants, *reagents),
            products=(*self.products, *coproducts),
            reversible=self.reversible if reversible is None else reversible,
            conditions=self.conditions if conditions is None else conditions,
        )


def _reaction_from_smarts(smarts: str) -> rdChemReactions.ChemicalReaction:
    rxn = rdChemReactions.ReactionFromSmarts(smarts)
    if rxn is None:
        raise ValueError(f"Invalid reaction SMARTS: {smarts!r}")
    return rxn


def _sanitize_product(mol: Chem.Mol) -> Chem.Mol | None:
    product = Chem.Mol(mol)
    try:
        Chem.SanitizeMol(product)
    except (Chem.AtomValenceException, Chem.KekulizeException, ValueError):
        return None
    return product


def _run_reaction(
    smarts: str, smiles: tuple[str, ...]
) -> dict[tuple[str, ...], tuple[tuple[Chem.Mol, ...], tuple[Chem.Mol, ...]]]:
    """Run SMARTS on reactant SMILES; map product-SMILES tuples to mols."""
    rxn = _reaction_from_smarts(smarts)
    needed = rxn.GetNumReactantTemplates()
    if len(smiles) != needed:
        raise ValueError(
            f"SMARTS {smarts!r} needs {needed} reactant(s); got {len(smiles)}"
        )
    reactants = tuple(mol_from_smiles(item) for item in smiles)
    unique: dict[tuple[str, ...], tuple[tuple[Chem.Mol, ...], tuple[Chem.Mol, ...]]] = {}
    for group in rxn.RunReactants(reactants):
        products: list[Chem.Mol] = []
        skipped = False
        for mol in group:
            product = _sanitize_product(mol)
            if product is None:
                skipped = True
                break
            products.append(product)
        if skipped:
            continue
        unique.setdefault(
            tuple(Chem.MolToSmiles(item) for item in products),
            (reactants, tuple(products)),
        )
    return unique


def _infer_changes(
    reactant: Chem.Mol, product: Chem.Mol
) -> tuple[tuple[AtomMap, ...], tuple[AtomChange, ...], tuple[BondChange, ...]]:
    mapping: list[AtomMap] = []
    product_of: dict[int, Chem.Atom] = {}
    for atom in product.GetAtoms():
        reactant_index = _int_prop(atom, "react_atom_idx")
        source = _int_prop(atom, "react_idx")
        if reactant_index is None or (source is not None and source != 0):
            continue
        product_of[reactant_index] = atom
        mapping.append(
            AtomMap(
                reactant_index=reactant_index,
                product_index=atom.GetIdx(),
                symbol=atom.GetSymbol(),
                map_number=_int_prop(atom, "old_mapno"),
            )
        )

    atom_changes: list[AtomChange] = []
    for reactant_index, product_atom in product_of.items():
        reactant_atom = reactant.GetAtomWithIdx(reactant_index)
        charge_from = int(reactant_atom.GetFormalCharge())
        charge_to = int(product_atom.GetFormalCharge())
        hydrogens_from = int(reactant_atom.GetTotalNumHs())
        hydrogens_to = int(product_atom.GetTotalNumHs())
        if charge_from == charge_to and hydrogens_from == hydrogens_to:
            continue
        atom_changes.append(
            AtomChange(
                atom=reactant_index,
                charge_from=charge_from,
                charge_to=charge_to,
                hydrogens_from=hydrogens_from,
                hydrogens_to=hydrogens_to,
                map_number=_int_prop(product_atom, "old_mapno"),
            )
        )

    before: dict[tuple[int, int], float] = {}
    for bond in reactant.GetBonds():
        pair = tuple(sorted((bond.GetBeginAtomIdx(), bond.GetEndAtomIdx())))
        before[pair] = float(bond.GetBondTypeAsDouble())
    after: dict[tuple[int, int], float] = {}
    for bond in product.GetBonds():
        begin = _int_prop(bond.GetBeginAtom(), "react_atom_idx")
        end = _int_prop(bond.GetEndAtom(), "react_atom_idx")
        if begin is None or end is None:
            continue
        after[tuple(sorted((begin, end)))] = float(bond.GetBondTypeAsDouble())

    bond_changes: list[BondChange] = []
    for pair in before.keys() | after.keys():
        order_from = before.get(pair)
        order_to = after.get(pair)
        if order_from is None:
            action, order_from, order_to = "form", 0.0, order_to or 0.0
        elif order_to is None:
            action, order_to = "break", 0.0
        elif abs(order_from - order_to) > BALANCE_TOL:
            action = "change"
        else:
            continue
        bond_changes.append(
            BondChange(
                action=action,
                begin=pair[0],
                end=pair[1],
                order_from=order_from,
                order_to=order_to,
            )
        )

    mapping.sort(key=lambda item: item.reactant_index)
    atom_changes.sort(key=lambda item: item.atom)
    bond_changes.sort(key=lambda item: (item.begin, item.end, item.action))
    return tuple(mapping), tuple(atom_changes), tuple(bond_changes)


def _tex_labels(tex: str | tuple[str, ...], count: int) -> tuple[str, ...]:
    labels = tex if isinstance(tex, tuple) else (tex,)
    if len(labels) != count:
        raise ValueError(f"SMARTS produced {count} product(s); tex has {len(labels)}")
    return labels


def _product_keys(
    *,
    key: str,
    product_key: str | None,
    product_keys: tuple[str, ...] | None,
    count: int,
) -> tuple[str, ...]:
    if product_keys is not None:
        if len(product_keys) != count:
            raise ValueError(
                f"SMARTS produced {count} product(s); product_keys has {len(product_keys)}"
            )
        return product_keys
    if count == 1:
        return (product_key or key,)
    raise ValueError("Multiple SMARTS products need product_keys=")


def transform(
    substrate: Term,
    smarts: str,
    *,
    key: str,
    product_key: str | None = None,
    product_keys: tuple[str, ...] | None = None,
    tex: str | tuple[str, ...],
    phase: str | None = None,
    reagents: tuple[Term, ...] = (),
    coproducts: tuple[Term, ...] = (),
    reversible: bool = False,
    conditions: Conditions | None = None,
    pushes: tuple[ElectronPush, ...] = (),
) -> Step:
    """Run ``smarts`` and record mapping plus atom/bond changes on the substrate.

    Extra reactant templates consume leading ``reagents``. Extra product
    templates become Step products. Mapping always describes substrate → the
    first product, so playback can morph one molecule. Curved arrows stay in
    ``pushes`` (skeletal implicit H cannot infer them).
    """
    rxn = _reaction_from_smarts(smarts)
    mapped_reagents = reagents[: rxn.GetNumReactantTemplates() - 1]
    spectators = reagents[rxn.GetNumReactantTemplates() - 1 :]
    outcomes = _run_reaction(
        smarts,
        (substrate.structure_smiles, *(item.structure_smiles for item in mapped_reagents)),
    )
    if not outcomes:
        raise ValueError(f"SMARTS {smarts!r} does not apply to {substrate.key!r}")
    if len(outcomes) > 1:
        raise ValueError(
            f"SMARTS {smarts!r} on {substrate.key!r} is ambiguous: {tuple(outcomes)}"
        )
    canonicals, (reactant_mols, product_mols) = next(iter(outcomes.items()))
    mapping, atom_changes, bond_changes = _infer_changes(
        reactant_mols[0], product_mols[0]
    )
    labels = _tex_labels(tex, len(product_mols))
    keys = _product_keys(
        key=key,
        product_key=product_key,
        product_keys=product_keys,
        count=len(product_mols),
    )
    origins = (substrate, *mapped_reagents)
    products = tuple(
        Term(
            key=item_key,
            smiles=smiles,
            tex=label,
            phase=(
                phase
                if index == 0 and phase is not None
                else origins[index].phase
                if index < len(origins)
                else substrate.phase
            ),
        )
        for index, (item_key, smiles, label) in enumerate(
            zip(keys, canonicals, labels)
        )
    )
    reactant = substrate if substrate.role else replace(substrate, role="substrate")
    partners = tuple(
        item if item.role else replace(item, role="reagent") for item in mapped_reagents
    )
    return Step(
        key=key,
        reactants=(reactant, *partners, *spectators),
        products=(*products, *coproducts),
        kind="elementary",
        reversible=reversible,
        smarts=smarts,
        mapping=mapping,
        atom_changes=atom_changes,
        bond_changes=bond_changes,
        pushes=pushes,
        conditions=conditions,
    )


def _smarts_applies(smarts: str, smiles: str) -> bool:
    try:
        return bool(_run_reaction(smarts, (smiles,)))
    except ValueError:
        return False


def _choose_deprotonation_smarts(acid: Term, smarts: str | None) -> str:
    if smarts is not None:
        return smarts
    matches = [
        template
        for template in DEPROTONATION_SMARTS
        if _smarts_applies(template, acid.structure_smiles)
    ]
    if not matches:
        raise ValueError(f"No deprotonation SMARTS applies to {acid.key!r}")
    if len(matches) > 1:
        raise ValueError(
            f"Ambiguous deprotonation site on {acid.key!r}; pass smarts="
        )
    return matches[0]


def _inferred_product_tex(acid: Term, smarts: str) -> str | tuple[str, ...]:
    outcomes = _run_reaction(smarts, (acid.structure_smiles,))
    if not outcomes:
        raise ValueError(f"SMARTS {smarts!r} does not apply to {acid.key!r}")
    canonicals = next(iter(outcomes))
    labels = tuple(structure_facts(smiles).formula for smiles in canonicals)
    return labels[0] if len(labels) == 1 else labels


def _is_hydroxide(term: Term) -> bool:
    return structure_facts(term.structure_smiles).canonical == "[OH-]"


def _water_term() -> Term:
    return Term("water", "O", tex="H2O", phase="l")


def deprotonate(
    acid: Term,
    *,
    key: str,
    tex: str | None = None,
    product_key: str | None = None,
    step_key: str | None = None,
    smarts: str | None = None,
    base: Term | None = None,
    coproduct: Term | None = None,
    reversible: bool = False,
    phase: str | None = None,
    conditions: Conditions | None = None,
    pushes: tuple[ElectronPush, ...] = (),
) -> Step:
    """Build an elementary proton-loss step from ammonium or carboxyl SMARTS.

    ``key`` names the conjugate-base product (same as :func:`transform`).
    Pass ``step_key`` when the network hop should differ, e.g. ``deprotonate``.
    ``base=`` hydroxide appends water unless ``coproduct`` is set.
    """
    chosen = _choose_deprotonation_smarts(acid, smarts)
    labels = tex if tex is not None else _inferred_product_tex(acid, chosen)
    step = transform(
        acid,
        chosen,
        key=key,
        product_key=product_key,
        tex=labels,
        phase=phase,
        reversible=reversible if base is None else False,
        conditions=conditions if base is None else None,
        pushes=pushes,
    )
    if base is None:
        return replace(step, key=step_key) if step_key else step
    if coproduct is None and _is_hydroxide(base):
        coproduct = _water_term()
    if conditions is None and _is_hydroxide(base):
        conditions = Conditions(note="OH-")
    return step.around(
        key=step_key or step.key,
        reagents=(base if base.role else base.as_role("reagent"),),
        coproducts=(coproduct,) if coproduct is not None else (),
        reversible=reversible,
        conditions=conditions,
    )


def _canonical_part_counts(term: Term) -> dict[str, float]:
    counts: dict[str, float] = {}
    for smiles, count in term._parts():
        canon = structure_facts(smiles).canonical
        counts[canon] = counts.get(canon, 0.0) + count * term.count
    return counts


def _merged_part_counts(terms: tuple[Term, ...]) -> dict[str, float]:
    merged: dict[str, float] = {}
    for term in terms:
        for smiles, count in _canonical_part_counts(term).items():
            merged[smiles] = merged.get(smiles, 0.0) + count
    return merged


def _counts_match(left: dict[str, float], right: dict[str, float]) -> bool:
    keys = left.keys() | right.keys()
    return all(
        abs(left.get(key, 0.0) - right.get(key, 0.0)) <= BALANCE_TOL for key in keys
    )


def _ion_tex(smiles: str) -> str:
    facts = structure_facts(smiles)
    if facts.canonical == "[OH-]":
        return "OH-"
    if facts.canonical == "O":
        return "H2O"
    body = hill_formula(dict(facts.atoms), 0.0)
    if abs(facts.charge) < BALANCE_TOL:
        return body
    sign = "+" if facts.charge > 0 else "-"
    magnitude = abs(facts.charge)
    if abs(magnitude - 1.0) < BALANCE_TOL:
        return f"{body}{sign}"
    tail = int(magnitude) if float(magnitude).is_integer() else f"{magnitude:g}"
    return f"{body}^{tail}{sign}"


def _ion_phase(smiles: str, phase: str) -> str:
    return "l" if structure_facts(smiles).canonical == "O" else phase


def _infer_ion_products(salt: Term, *, phase: str) -> tuple[Term, ...]:
    grouped: dict[str, float] = {}
    order: list[str] = []
    for smiles, count in salt._parts():
        canon = structure_facts(smiles).canonical
        if canon not in grouped:
            order.append(canon)
        grouped[canon] = grouped.get(canon, 0.0) + count * salt.count
    return tuple(
        Term(
            key=structure_facts(smiles).formula,
            smiles=smiles,
            tex=_ion_tex(smiles),
            count=grouped[smiles],
            phase=_ion_phase(smiles, phase),
        )
        for smiles in order
    )


def dissociate(
    salt: Term,
    *,
    key: str,
    products: tuple[Term, ...] | None = None,
    reversible: bool = True,
    phase: str = "aq",
) -> Step:
    """Split an ionic salt into its ion (and hydrate-water) products.

    Uses ``kind="dissolution"`` so pathway playback fades contacts and
    separates fragments. Pass ``products=`` to keep named ion Terms.
    """
    parts = salt._parts()
    if len(parts) < 2:
        raise ValueError(f"Term {salt.key!r} has no ionic fragments to dissociate")
    ions = products if products is not None else _infer_ion_products(salt, phase=phase)
    if not _counts_match(_canonical_part_counts(salt), _merged_part_counts(ions)):
        raise ValueError(
            f"products for {salt.key!r} do not match the salt fragments"
        )
    reactant = salt if salt.role else salt.as_role("substrate")
    return Step(
        key=key,
        reactants=(reactant,),
        products=ions,
        kind="dissolution",
        reversible=reversible,
    )


__all__ = [
    "Atom",
    "AtomChange",
    "AtomMap",
    "Bond",
    "BondChange",
    "Conditions",
    "ElectronPush",
    "Step",
    "Term",
    "center_and_scale",
    "contact_approach",
    "contact_support",
    "pair_by_axis",
    "receiver_oxygen_indices",
    "ensure_2d_coords",
    "ensure_3d_coords",
    "extract_atoms",
    "extract_bonds",
    "format_terms",
    "formula_to_tex",
    "AMMONIUM_DEPROTONATION",
    "CARBOXYL_DEPROTONATION",
    "deprotonate",
    "dissociate",
    "mol_from_smiles",
    "mol_from_term",
    "transform",
    "write_3d_model",
]
