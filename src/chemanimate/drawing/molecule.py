"""Manim mobjects for small molecules."""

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
    MoleculeRenderStyle,
    PRESENTATION_PALETTE,
    charge_label_text,
    resolve_molecule_render_style,
)


class Molecule(VGroup):
    """A Manim ``VGroup`` built from an RDKit molecule.

    Parameters
    ----------
    smiles:
        Input SMILES string, or a :class:`~chemanimate.models.chemistry.Term`
        (uses ``structure_smiles``). Ignored if ``mol`` is provided.
    mol:
        Pre-built RDKit molecule.
    render_style:
        One of ``skeletal``, ``ball-and-stick``, ``space-filling``, or
        ``presentation`` (or an immutable :class:`MoleculeRenderStyle`).
        Omitted values default to ``skeletal``.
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
        render_style: str | MoleculeRenderStyle | None = None,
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

        self.render_style = resolve_molecule_render_style(render_style)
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

        self.effects = self._build_effects(atoms, bonds)
        self.bonds = self._build_bonds(atoms, bonds)
        self.atoms = self._build_atoms(atoms)
        self.add(self.effects, self.bonds, self.atoms)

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
                color=color or PRESENTATION_PALETTE.ink,
            )
        else:
            label = Text(
                caption,
                font_size=font_size,
                color=color or PRESENTATION_PALETTE.ink,
            )
        structure = VGroup(self.effects, self.bonds, self.atoms)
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
        """Logical RDKit atom positions, independent of rendering style."""

        return {a.index: a.position.copy() for a in self._atom_records}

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
        style = self.render_style
        for atom in atoms:
            parts = VGroup()
            is_hetero = atom.symbol not in ("C", "H")
            draw_disc = style.atom_mode in ("balls", "space_filling", "presentation")
            label = style.label_carbons or (style.label_heteroatoms and is_hetero)
            charged = self.show_charges and atom.formal_charge != 0

            if draw_disc:
                color = style.color_for(atom.symbol)
                circle = Circle(
                    radius=style.radius_for(atom.symbol),
                    color=style.stroke_color_for(atom.symbol),
                    fill_color=color,
                    fill_opacity=0.92 if style.atom_mode == "space_filling" else 1.0,
                    stroke_width=1.8 if style.atom_mode != "space_filling" else 1.1,
                ).move_to(atom.position)
                parts.add(circle)

            if label:
                label_color = (
                    style.color_for(atom.symbol)
                    if style.atom_mode == "skeletal"
                    else style.label_color
                )
                text = Text(
                    atom.symbol,
                    font_size=style.label_font_size,
                    color=label_color,
                    weight="BOLD",
                ).move_to(atom.position)
                parts.add(text)

            if charged:
                charge_color = (
                    style.positive_charge_color
                    if atom.formal_charge > 0
                    else style.negative_charge_color
                )
                badge = Text(
                    charge_label_text(atom.formal_charge),
                    font_size=style.charge_font_size,
                    color=charge_color,
                    weight="BOLD",
                )
                radius = max(style.radius_for(atom.symbol), 0.12)
                badge.move_to(atom.position + np.array([radius + 0.13, radius + 0.13, 0]))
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
        style = self.render_style
        if not style.show_bonds:
            return group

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
            if style.atom_mode == "skeletal":
                trim0 = 0.18 if a0.symbol not in ("C", "H") else 0.0
                trim1 = 0.18 if a1.symbol not in ("C", "H") else 0.0
            else:
                trim0 = style.radius_for(a0.symbol) * 0.72
                trim1 = style.radius_for(a1.symbol) * 0.72
            if trim0 + trim1 < length * 0.75:
                p0 = p0 + unit * trim0
                p1 = p1 - unit * trim1

            if n_lines == 2:
                offsets = [-style.bond_gap / 2, style.bond_gap / 2]
            elif n_lines == 3:
                offsets = [-style.bond_gap, 0.0, style.bond_gap]
            else:
                offsets = [0.0]

            pieces = VGroup()
            for off in offsets:
                line = Line(
                    p0 + perp * off,
                    p1 + perp * off,
                    color=style.bond_color,
                    stroke_width=style.bond_width,
                    stroke_opacity=style.bond_opacity,
                )
                pieces.add(line)
            if is_aromatic:
                pieces.add(
                    DashedLine(
                        p0 + perp * style.bond_gap,
                        p1 + perp * style.bond_gap,
                        color=style.bond_color,
                        stroke_width=max(1.2, style.bond_width * 0.62),
                        stroke_opacity=style.bond_opacity,
                        dash_length=0.08,
                        dashed_ratio=0.55,
                    )
                )
            self._bond_mobjects[tuple(sorted((bond.begin, bond.end)))] = pieces
            group.add(pieces)
        return group

    def _build_effects(
        self,
        atoms: list[Atom],
        bonds: list[Bond],
    ) -> VGroup:
        """Build restrained halo layers for presentation style only."""

        group = VGroup()
        style = self.render_style
        if style.glow_layers <= 0:
            return group
        pos = {a.index: a.position for a in atoms}
        for layer in range(style.glow_layers, 0, -1):
            opacity = 0.035 + 0.025 * (style.glow_layers - layer)
            width = style.bond_width + layer * 4.2
            for bond in bonds:
                group.add(
                    Line(
                        pos[bond.begin],
                        pos[bond.end],
                        color=style.glow_color,
                        stroke_width=width,
                        stroke_opacity=opacity,
                    )
                )
        for atom in atoms:
            if atom.symbol in ("C", "H"):
                continue
            color = style.color_for(atom.symbol)
            for layer in range(style.glow_layers, 0, -1):
                group.add(
                    Circle(
                        radius=style.radius_for(atom.symbol) + layer * 0.09,
                        color=color,
                        fill_color=color,
                        fill_opacity=0.025 * layer,
                        stroke_opacity=0,
                    ).move_to(atom.position)
                )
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
        ring_color = color or PRESENTATION_PALETTE.active
        return VGroup(
            *(
                Circle(radius=radius, color=ring_color, stroke_width=4).move_to(
                    positions[index]
                )
                for index in indices
            )
        )

    def with_style(self, render_style: str | MoleculeRenderStyle) -> "Molecule":
        """Render the exact same RDKit coordinates with another public style."""

        return type(self)(
            smiles=self.term,
            mol=self._rdkit_mol,
            render_style=render_style,
            embed_dim=self.embed_dim,
            target_span=self._target_span,
            show_charges=self.show_charges,
            caption=self._caption,
        )
