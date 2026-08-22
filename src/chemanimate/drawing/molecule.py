"""Manim mobjects for small molecules (skeletal formula)."""

from __future__ import annotations

from typing import Iterable

import numpy as np
from manim import VGroup, Circle, DashedLine, Line, Text, Dot, DOWN
from rdkit import Chem

from chemanimate.models.chemistry import (
    Atom,
    Bond,
    Term,
    _with_explicit_hs,
    center_and_scale,
    contact_support,
    ensure_2d_coords,
    ensure_3d_coords,
    extract_atoms,
    extract_bonds,
    mol_from_smiles,
    mol_from_term,
)
from chemanimate.drawing.styles import (
    BOND_GAP,
    BOND_WIDTH,
    CHARGE_FONT_SIZE,
    CHARGE_RADIUS,
    COMPACT_INORGANIC_BOND,
    HETERO_RADIUS,
    HYDROGEN_FONT_SIZE,
    HYDROGEN_RADIUS,
    IONIC_DOT_RADIUS,
    IONIC_DOT_SPACING,
    LABEL_FONT_SIZE,
    PALETTE,
    charge_color,
    charge_label_text,
    element_color,
)


def atom_radius(atom: Atom) -> float:
    """Disk radius for heteroatoms. Carbon is a skeletal vertex (no disk)."""
    if atom.symbol == "C":
        return 0.0
    if atom.symbol == "H":
        return HYDROGEN_RADIUS
    return HETERO_RADIUS


def _label_on_fill(fill: str) -> str:
    """Pick ink or canvas so the element letter stays readable on ``fill``."""
    hexcolor = fill.lstrip("#")
    if len(hexcolor) != 6:
        return PALETTE.ink
    red, green, blue = (int(hexcolor[i : i + 2], 16) / 255.0 for i in (0, 2, 4))
    luminance = 0.2126 * red + 0.7152 * green + 0.0722 * blue
    return PALETTE.canvas if luminance > 0.5 else PALETTE.ink


def ionic_contact_pairs(atoms: list[Atom], bonds: list[Bond]) -> tuple[tuple[int, int], ...]:
    """Closest opposite-charge atoms on each cation/anion fragment pair.

    Covalent connectivity defines fragments. Neutral pieces (hydrate water)
    are skipped. This is a drawing contact, not an RDKit bond.
    """
    by_index = {atom.index: atom for atom in atoms}
    parent = {index: index for index in by_index}

    def find(index: int) -> int:
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    for bond in bonds:
        left, right = find(bond.begin), find(bond.end)
        if left != right:
            parent[right] = left

    fragments: dict[int, list[int]] = {}
    for index in by_index:
        fragments.setdefault(find(index), []).append(index)

    charged: list[tuple[list[int], int]] = []
    for members in fragments.values():
        net = sum(by_index[index].formal_charge for index in members)
        if net != 0:
            charged.append((members, net))

    pairs: list[tuple[int, int]] = []
    for index, (left, left_charge) in enumerate(charged):
        for right, right_charge in charged[index + 1 :]:
            if left_charge * right_charge >= 0:
                continue
            left_sites = [
                atom
                for atom in left
                if by_index[atom].formal_charge * left_charge > 0
            ] or left
            right_sites = [
                atom
                for atom in right
                if by_index[atom].formal_charge * right_charge > 0
            ] or right
            best: tuple[int, int] | None = None
            best_span = float("inf")
            for begin in left_sites:
                for end in right_sites:
                    span = float(
                        np.linalg.norm(
                            by_index[begin].position - by_index[end].position
                        )
                    )
                    if span < best_span:
                        best_span = span
                        best = (begin, end)
            if best is not None:
                pairs.append(tuple(sorted(best)))
    return tuple(pairs)


def draw_ionic_contact(
    start,
    end,
    *,
    color: str | None = None,
) -> VGroup:
    """Dotted ion-pair stroke between two points (already in drawing space)."""
    p0 = np.asarray(start, dtype=float)
    p1 = np.asarray(end, dtype=float)
    direction = p1 - p0
    length = float(np.linalg.norm(direction[:2]))
    dots = VGroup()
    if length < 1e-9:
        return dots
    unit = direction / length
    trim = min(0.24, length * 0.16)
    inner = length - 2 * trim
    if inner < IONIC_DOT_SPACING:
        return dots
    count = max(3, int(round(inner / IONIC_DOT_SPACING)) + 1)
    ink = color or PALETTE.contact
    for index in range(count):
        t = trim + inner * (index / (count - 1))
        dots.add(
            Dot(
                point=p0 + unit * t,
                radius=IONIC_DOT_RADIUS,
                color=ink,
                fill_opacity=0.95,
            )
        )
    return dots


def ionic_contacts(
    atoms: list[Atom],
    bonds: list[Bond],
    *,
    color: str | None = None,
) -> VGroup:
    """Draw dotted contacts for every opposite-charge fragment pair."""
    positions = {atom.index: atom.position for atom in atoms}
    group = VGroup()
    for begin, end in ionic_contact_pairs(atoms, bonds):
        group.add(draw_ionic_contact(positions[begin], positions[end], color=color))
    return group


def _compact_inorganic_fragments(
    mol: Chem.Mol,
    positions: np.ndarray,
    *,
    bond: float = COMPACT_INORGANIC_BOND,
) -> np.ndarray:
    """Pull hydroxide (and water) atoms together after organic-sized scaling.

    Carbon fragments stay put. Each small inorganic piece is scaled about its
    own centroid so Ca(OH)₂ packing does not collapse.
    """
    out = np.array(positions, copy=True)
    for fragment in Chem.GetMolFrags(mol):
        if any(mol.GetAtomWithIdx(index).GetSymbol() == "C" for index in fragment):
            continue
        if len(fragment) < 2 or len(fragment) > 3:
            continue
        xyz = out[list(fragment)]
        if len(fragment) == 2:
            span = float(np.linalg.norm(xyz[0] - xyz[1]))
            target = bond
        else:
            xy = xyz[:, :2]
            span = float(np.ptp(xy, axis=0).max()) if xy.size else 0.0
            target = bond * 1.4
        if span < 1e-9 or span <= target:
            continue
        mid = xyz.mean(axis=0)
        out[list(fragment)] = mid + (xyz - mid) * (target / span)
    return out


def _largest_fragment_span(mol: Chem.Mol, positions: np.ndarray) -> float | None:
    """Width of the largest disconnected organic piece, or None.

    Inorganic salts such as Ca(OH)₂ scale as one formula unit so the ions
    stay a compact HO–Ca–OH. Organic salts still scale to the largest
    fragment so mescaline does not shrink beside citrate.
    """
    if all(mol.GetAtomWithIdx(index).GetSymbol() != "C" for index in range(mol.GetNumAtoms())):
        return None
    fragments = Chem.GetMolFrags(mol)
    if len(fragments) <= 1 or positions.size == 0:
        return None
    spans = []
    for fragment in fragments:
        xy = positions[list(fragment)][:, :2]
        spans.append(float(np.ptp(xy, axis=0).max()) if xy.size else 0.0)
    return max(spans) if spans else None


def _charge_offset(atom: Atom, atoms: list[Atom], bonds: list[Bond]) -> np.ndarray:
    """Put the charge badge opposite bonded neighbors so H–O⁻ stays a bond."""
    positions = {item.index: item.position for item in atoms}
    toward = np.zeros(3)
    for bond in bonds:
        other = bond.end if bond.begin == atom.index else bond.begin if bond.end == atom.index else None
        if other is None or other not in positions:
            continue
        toward = toward + (positions[other] - atom.position)
    toward[2] = 0.0
    norm = float(np.linalg.norm(toward))
    radius = atom_radius(atom)
    gap = radius + CHARGE_RADIUS + 0.05
    if norm < 1e-6:
        return np.array([gap, gap * 0.7, 0.0])
    return -toward / norm * gap


def face_charge_along(molecule: Molecule, direction) -> None:
    """Rotate so C→N / C→O (ionic approach) points along ``direction``."""
    if molecule.net_charge == 0:
        return
    charged = [
        atom
        for atom in molecule._atom_records
        if atom.formal_charge * molecule.net_charge > 0 and molecule.has_atom(atom.index)
    ]
    if not charged:
        return
    origin = molecule.get_center()
    target = np.asarray(direction, dtype=float)
    if target.shape[0] < 3:
        target = np.array([target[0], target[1], 0.0])
    target[2] = 0.0
    site = max(
        charged,
        key=lambda atom: float(
            np.dot(molecule.atom_center(atom.index)[:2] - origin[:2], target[:2])
        ),
    )
    support = contact_support(molecule._atom_records, molecule._bond_records, site.index)
    site_point = molecule.atom_center(site.index)
    if support is not None and molecule.has_atom(support):
        vec = np.asarray(site_point - molecule.atom_center(support), dtype=float)
    else:
        vec = np.asarray(site_point - origin, dtype=float)
    vec[2] = 0.0
    if float(np.linalg.norm(vec)) < 1e-6:
        return
    angle = float(np.arctan2(target[1], target[0]) - np.arctan2(vec[1], vec[0]))
    molecule.rotate(angle, about_point=origin)


def orient_ions_in_row(molecules: list) -> None:
    """Face each gallery ion's C–N / C–O approach toward its opposite-charge neighbor."""
    charges = [mol.net_charge for mol in molecules]
    for index, molecule in enumerate(molecules):
        if charges[index] == 0:
            continue
        left = next(
            (other for other in range(index - 1, -1, -1) if charges[other] * charges[index] < 0),
            None,
        )
        right = next(
            (other for other in range(index + 1, len(molecules)) if charges[other] * charges[index] < 0),
            None,
        )
        if left is not None and right is not None:
            continue
        if right is not None:
            face_charge_along(molecule, (1.0, 0.0))
        elif left is not None:
            face_charge_along(molecule, (-1.0, 0.0))


class Molecule(VGroup):
    """A Manim ``VGroup`` built from an RDKit molecule as a skeletal formula.

    Parameters
    ----------
    smiles:
        Input SMILES string, or a :class:`~chemanimate.models.chemistry.Term`
        (every formula unit, including hydrate water). Ignored if ``mol``
        is provided.
    mol:
        Pre-built RDKit molecule.
    embed_dim:
        ``2`` for RDKit 2D layout, ``3`` for a 3D conformer (each fragment
        ETKDG+MMFF, then ions packed at an N···O / Ca···O contact).
        Named ``embed_dim`` so it does not clash with Manim's geometric ``dim``.
    target_span:
        Approximate on-screen width/height of the structure.
    add_hs:
        ``None`` (default) adds explicit hydrogens on inorganic fragments so
        water and hydroxide are drawn as H–O–H / H–O⁻. Organic skeletons stay
        skeletal. ``True`` / ``False`` force the choice.
    show_charges:
        Draw formal-charge badges on charged atoms.
    min_source_span:
        Floor on the RDKit width used for scaling. Small ions keep a readable
        bond (H–O⁻, not a stretched line and not a collapsed O⁻ blob).
    caption:
        Optional species label drawn underneath (e.g. ``"[MesH]⁺"``, ``"OH⁻"``).
    """

    def __init__(
        self,
        smiles: str | Term | None = None,
        *,
        mol: Chem.Mol | None = None,
        embed_dim: int = 2,
        target_span: float = 5.0,
        add_hs: bool | None = None,
        show_charges: bool = True,
        caption: str | None = None,
        caption_font_size: int = 20,
        min_source_span: float = 2.4,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        if mol is None and smiles is None:
            raise ValueError("Provide either smiles= or mol=")
        self.term: Term | None = smiles if isinstance(smiles, Term) else None
        self.embed_dim = embed_dim
        self.show_charges = show_charges
        self._target_span = target_span
        self._caption = caption
        if embed_dim == 3 and self.term is not None and mol is None:
            self._rdkit_mol = ensure_3d_coords(self.term)
        else:
            if mol is None:
                if isinstance(smiles, Term):
                    mol = mol_from_term(smiles, add_hs=add_hs)
                else:
                    mol = _with_explicit_hs(mol_from_smiles(smiles), add_hs)
            self._rdkit_mol = (
                ensure_3d_coords(mol) if embed_dim == 3 else ensure_2d_coords(mol)
            )

        raw_atoms = extract_atoms(self._rdkit_mol)
        bonds = extract_bonds(self._rdkit_mol)
        raw = np.stack([a.position for a in raw_atoms])
        scaled = center_and_scale(
            raw,
            target_span=target_span,
            min_source_span=min_source_span,
            scale_span=_largest_fragment_span(self._rdkit_mol, raw),
        )
        scaled = _compact_inorganic_fragments(self._rdkit_mol, scaled)
        atoms = [
            Atom(
                index=a.index,
                symbol=a.symbol,
                position=scaled[i],
                formal_charge=a.formal_charge,
            )
            for i, a in enumerate(raw_atoms)
        ]

        self._atom_records = atoms
        self._bond_records = bonds
        self._atom_mobjects: dict[int, VGroup] = {}
        self._atom_disks: dict[int, Circle] = {}
        self._charge_mobjects: dict[int, VGroup] = {}
        self._bond_mobjects: dict[tuple[int, int], VGroup] = {}

        self._ionic_pairs = ionic_contact_pairs(atoms, bonds)
        self.bonds = self._build_bonds(atoms, bonds)
        self.ionic = ionic_contacts(atoms, bonds)
        self.atoms = self._build_atoms(atoms)
        self.add(self.bonds, self.ionic, self.atoms)
        self._ionic_mobjects = {
            pair: self.ionic[index] for index, pair in enumerate(self._ionic_pairs)
        }

        self.caption_mobject: Text | None = None
        if caption:
            self.set_caption(caption, font_size=caption_font_size)

    def set_caption(
        self,
        caption: str,
        *,
        font_size: int = 22,
        buff: float = 0.22,
        color=None,
        latex: bool = False,
    ) -> Text | MathTex:
        """Place or replace a species label underneath the structure."""
        from manim import MathTex

        if self.caption_mobject is not None:
            self.remove(self.caption_mobject)
        if latex or (caption.startswith("$") and caption.endswith("$")):
            tex = caption[1:-1] if caption.startswith("$") else caption
            label = MathTex(
                tex,
                font_size=font_size,
                color=color or PALETTE.ink,
            )
        else:
            label = Text(
                caption,
                font_size=font_size,
                color=color or PALETTE.ink,
            )
        structure = VGroup(self.bonds, self.ionic, self.atoms)
        label.next_to(structure, DOWN, buff=buff)
        self.caption_mobject = label
        self.add(label)
        return label

    @property
    def rdkit_mol(self) -> Chem.Mol:
        return self._rdkit_mol

    @property
    def net_charge(self) -> int:
        return sum(a.formal_charge for a in self._atom_records)

    @property
    def atom_positions(self) -> dict[int, np.ndarray]:
        """Logical RDKit atom positions."""

        return {a.index: a.position.copy() for a in self._atom_records}

    @property
    def atom_indices(self) -> tuple[int, ...]:
        return tuple(atom.index for atom in self._atom_records)

    @property
    def bond_pairs(self) -> tuple[tuple[int, int], ...]:
        return tuple(tuple(sorted((bond.begin, bond.end))) for bond in self._bond_records)

    def has_atom(self, index: int) -> bool:
        return index in self._atom_mobjects

    def atom(self, index: int) -> VGroup:
        """Return the Manim group for atom ``index``."""
        return self._atom_mobjects[index]

    def atoms_by_symbol(self, symbol: str) -> VGroup:
        return VGroup(
            *(
                self._atom_mobjects[a.index]
                for a in self._atom_records
                if a.symbol == symbol and a.index in self._atom_mobjects
            )
        )

    def charged_atoms(self) -> VGroup:
        return VGroup(
            *(
                self._atom_mobjects[a.index]
                for a in self._atom_records
                if a.formal_charge != 0 and a.index in self._atom_mobjects
            )
        )

    def atom_center(self, index: int):
        """Center of the element disk, not the atom group (which includes the charge)."""
        disk = self._atom_disks.get(index)
        if disk is not None:
            return disk.get_center()
        return self.atom(index).get_center()

    def charge_badge(self, index: int) -> VGroup | None:
        """Formal-charge disk on atom ``index``, or ``None``."""
        return self._charge_mobjects.get(index)

    def has_bond(self, begin: int, end: int) -> bool:
        return tuple(sorted((begin, end))) in self._bond_mobjects

    def bond(self, begin: int, end: int) -> VGroup:
        """Return the Manim group for the bond between ``begin`` and ``end``."""
        return self._bond_mobjects[tuple(sorted((begin, end)))]

    def has_ionic_contact(self, begin: int, end: int) -> bool:
        return tuple(sorted((begin, end))) in self._ionic_mobjects

    def ionic_contact(self, begin: int, end: int):
        """Return the dotted ion-pair stroke between ``begin`` and ``end``."""
        return self._ionic_mobjects[tuple(sorted((begin, end)))]

    def _build_atoms(self, atoms: Iterable[Atom]) -> VGroup:
        atoms = list(atoms)
        group = VGroup()
        for atom in atoms:
            parts = VGroup()
            charged = self.show_charges and atom.formal_charge != 0
            fill = element_color(atom.symbol)
            radius = atom_radius(atom)

            if radius > 1e-9:
                disk = Circle(
                    radius=radius,
                    color=fill,
                    fill_color=fill,
                    fill_opacity=1.0,
                    stroke_width=1.4,
                ).move_to(atom.position)
                parts.add(disk)
                self._atom_disks[atom.index] = disk
                parts.add(
                    Text(
                        atom.symbol,
                        font_size=LABEL_FONT_SIZE if atom.symbol != "H" else HYDROGEN_FONT_SIZE,
                        color=_label_on_fill(fill),
                        weight="BOLD",
                    ).move_to(atom.position)
                )
            else:
                parts.add(Dot(point=atom.position, radius=0.01, fill_opacity=0))

            if charged:
                badge_fill = charge_color(atom.formal_charge)
                badge = VGroup(
                    Circle(
                        radius=CHARGE_RADIUS,
                        color=badge_fill,
                        fill_color=badge_fill,
                        fill_opacity=1.0,
                        stroke_width=1.4,
                    ),
                    Text(
                        charge_label_text(atom.formal_charge),
                        font_size=CHARGE_FONT_SIZE,
                        color=_label_on_fill(badge_fill),
                        weight="BOLD",
                    ),
                )
                badge.move_to(
                    atom.position + _charge_offset(atom, atoms, self._bond_records)
                )
                self._charge_mobjects[atom.index] = badge
                parts.add(badge)

            self._atom_mobjects[atom.index] = parts
            group.add(parts)
        return group

    def _build_bonds(
        self,
        atoms: list[Atom],
        bonds: list[Bond],
    ) -> VGroup:
        group = VGroup()
        pos = {a.index: a.position for a in atoms}
        atom_by_index = {a.index: a for a in atoms}
        for bond in bonds:
            p0 = pos[bond.begin]
            p1 = pos[bond.end]
            order = bond.order
            is_aromatic = 1.4 <= order < 1.6
            if order >= 2.9:
                n_lines = 3
            elif order >= 1.9:
                n_lines = 2
            else:
                n_lines = 1

            direction = p1 - p0
            length = float(np.linalg.norm(direction))
            if length < 1e-9:
                continue
            unit = direction / length
            perp = np.array([-unit[1], unit[0], 0.0])
            a0 = atom_by_index[bond.begin]
            a1 = atom_by_index[bond.end]
            trim0 = atom_radius(a0)
            trim1 = atom_radius(a1)
            max_trim = length * 0.42
            if trim0 + trim1 > max_trim and length > 1e-9:
                scale = max_trim / (trim0 + trim1)
                trim0 *= scale
                trim1 *= scale
            if trim0 + trim1 < length * 0.75:
                p0 = p0 + unit * trim0
                p1 = p1 - unit * trim1

            if n_lines == 2:
                offsets = [-BOND_GAP / 2, BOND_GAP / 2]
            elif n_lines == 3:
                offsets = [-BOND_GAP, 0.0, BOND_GAP]
            else:
                offsets = [0.0]

            pieces = VGroup()
            for off in offsets:
                pieces.add(
                    Line(
                        p0 + perp * off,
                        p1 + perp * off,
                        color=PALETTE.bond,
                        stroke_width=BOND_WIDTH,
                    )
                )
            if is_aromatic:
                pieces.add(
                    DashedLine(
                        p0 + perp * BOND_GAP,
                        p1 + perp * BOND_GAP,
                        color=PALETTE.bond,
                        stroke_width=max(1.2, BOND_WIDTH * 0.62),
                        dash_length=0.08,
                        dashed_ratio=0.55,
                    )
                )
            self._bond_mobjects[tuple(sorted((bond.begin, bond.end)))] = pieces
            group.add(pieces)
        return group

    def highlight_atoms(
        self,
        indices: Iterable[int],
        *,
        color: str | None = None,
        radius: float = 0.32,
    ) -> VGroup:
        """Create visible rings centered on logical atoms."""

        positions = self.atom_positions
        ring_color = color or PALETTE.active
        return VGroup(
            *(
                Circle(radius=radius, color=ring_color, stroke_width=4).move_to(
                    positions[index]
                )
                for index in indices
            )
        )
