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
    center_and_scale,
    ensure_2d_coords,
    ensure_3d_coords,
    extract_atoms,
    extract_bonds,
    mol_from_smiles,
)
from chemanimate.styles import (
    BOND_GAP,
    BOND_WIDTH,
    CHARGE_FONT_SIZE,
    HETERO_TRIM,
    LABEL_FONT_SIZE,
    PALETTE,
    charge_label_text,
    element_color,
)


class Molecule(VGroup):
    """A Manim ``VGroup`` built from an RDKit molecule as a skeletal formula.

    Parameters
    ----------
    smiles:
        Input SMILES string, or a :class:`~chemanimate.models.chemistry.Term`
        (uses ``structure_smiles``). Ignored if ``mol`` is provided.
    mol:
        Pre-built RDKit molecule.
    embed_dim:
        ``2`` for RDKit 2D layout, ``3`` for embedded 3D conformer.
        Named ``embed_dim`` so it does not clash with Manim's geometric ``dim``.
    target_span:
        Approximate on-screen width/height of the structure.
    show_charges:
        Draw formal-charge badges on charged atoms.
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
        add_hs: bool = False,
        show_charges: bool = True,
        caption: str | None = None,
        caption_font_size: int = 20,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        if mol is None and smiles is None:
            raise ValueError("Provide either smiles= or mol=")
        self.term: Term | None = smiles if isinstance(smiles, Term) else None
        if isinstance(smiles, Term):
            smiles = smiles.structure_smiles
        if mol is None:
            mol = mol_from_smiles(smiles, add_hs=add_hs)  # type: ignore[arg-type]

        self.embed_dim = embed_dim
        self.show_charges = show_charges
        self._target_span = target_span
        self._caption = caption
        self._rdkit_mol = (
            ensure_3d_coords(mol) if embed_dim == 3 else ensure_2d_coords(mol)
        )

        raw_atoms = extract_atoms(self._rdkit_mol)
        bonds = extract_bonds(self._rdkit_mol)
        scaled = center_and_scale(
            np.stack([a.position for a in raw_atoms]),
            target_span=target_span,
        )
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
        self._charge_mobjects: dict[int, Text] = {}
        self._bond_mobjects: dict[tuple[int, int], VGroup] = {}

        self.bonds = self._build_bonds(atoms, bonds)
        self.atoms = self._build_atoms(atoms)
        self.add(self.bonds, self.atoms)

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
        structure = VGroup(self.bonds, self.atoms)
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

    def charge_badge(self, index: int) -> Text | None:
        """Formal-charge badge on atom ``index``, or ``None``."""
        return self._charge_mobjects.get(index)

    def has_bond(self, begin: int, end: int) -> bool:
        return tuple(sorted((begin, end))) in self._bond_mobjects

    def bond(self, begin: int, end: int) -> VGroup:
        """Return the Manim group for the bond between ``begin`` and ``end``."""
        return self._bond_mobjects[tuple(sorted((begin, end)))]

    def _build_atoms(self, atoms: Iterable[Atom]) -> VGroup:
        group = VGroup()
        for atom in atoms:
            parts = VGroup()
            is_hetero = atom.symbol not in ("C", "H")
            charged = self.show_charges and atom.formal_charge != 0

            if is_hetero:
                parts.add(
                    Text(
                        atom.symbol,
                        font_size=LABEL_FONT_SIZE,
                        color=element_color(atom.symbol),
                        weight="BOLD",
                    ).move_to(atom.position)
                )

            if charged:
                charge_color = (
                    PALETTE.cation if atom.formal_charge > 0 else PALETTE.anion
                )
                badge = Text(
                    charge_label_text(atom.formal_charge),
                    font_size=CHARGE_FONT_SIZE,
                    color=charge_color,
                    weight="BOLD",
                )
                badge.move_to(atom.position + np.array([0.25, 0.25, 0]))
                self._charge_mobjects[atom.index] = badge
                parts.add(badge)

            # Skeletal carbons remain selectable without adding visible dots.
            if len(parts) == 0:
                parts.add(Dot(point=atom.position, radius=0.01, fill_opacity=0))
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
            trim0 = HETERO_TRIM if a0.symbol not in ("C", "H") else 0.0
            trim1 = HETERO_TRIM if a1.symbol not in ("C", "H") else 0.0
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
