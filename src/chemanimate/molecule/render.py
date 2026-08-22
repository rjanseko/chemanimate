"""Manim mobjects for small molecules."""

from __future__ import annotations

from typing import Iterable

import numpy as np
from manim import VGroup, Circle, DashedLine, Line, Text, Dot, DOWN, WHITE
from rdkit import Chem

from chemanimate.molecule.atom_style import AtomStyle, DEFAULT_STYLE, charge_label_text
from chemanimate.molecule.layout import (
    AtomRecord,
    BondRecord,
    center_and_scale,
    ensure_2d_coords,
    ensure_3d_coords,
    extract_atoms,
    extract_bonds,
    mol_from_smiles,
)
from chemanimate.molecule.styles import (
    MoleculeRenderStyle,
    resolve_molecule_render_style,
)

class Molecule(VGroup):
    """A Manim ``VGroup`` built from an RDKit molecule.

    Parameters
    ----------
    smiles:
        Input SMILES string (ignored if ``mol`` is provided).
    mol:
        Pre-built RDKit molecule.
    style:
        Legacy atom/bond drawing preferences. Supplying this explicitly opts
        into the legacy renderer.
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
        smiles: str | None = None,
        *,
        mol: Chem.Mol | None = None,
        style: AtomStyle | None = None,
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
        if mol is None:
            mol = mol_from_smiles(smiles, add_hs=add_hs)  # type: ignore[arg-type]

        if style is not None and render_style is not None:
            raise ValueError("Use either style= or render_style=, not both")
        self.style = style or DEFAULT_STYLE
        self.render_style = (
            None if style is not None else resolve_molecule_render_style(render_style)
        )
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
            AtomRecord(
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
            label = MathTex(tex, font_size=font_size, color=color or WHITE)
        else:
            label = Text(caption, font_size=font_size, color=color)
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

    def _build_atoms(self, atoms: Iterable[AtomRecord]) -> VGroup:
        if self.render_style is not None:
            return self._build_render_style_atoms(atoms)
        group = VGroup()
        style = self.style
        for atom in atoms:
            draw = style.should_draw_atom(atom.symbol)
            label = style.should_label_atom(atom.symbol)
            charged = self.show_charges and atom.formal_charge != 0

            if not draw and not label and not charged:
                anchor = Dot(point=atom.position, radius=0.01, fill_opacity=0)
                self._atom_mobjects[atom.index] = VGroup(anchor)
                group.add(anchor)
                continue

            parts = VGroup()
            if draw or charged:
                color = style.color_for(atom.symbol)
                radius = style.radius_for(atom.symbol)
                if charged and not draw:
                    # Always show a disc under charge centers (e.g. carboxylate O).
                    draw = True
                if draw:
                    circle = Circle(
                        radius=radius,
                        color=color,
                        fill_color=color,
                        fill_opacity=1.0,
                        stroke_width=1.5,
                    )
                    circle.move_to(atom.position)
                    parts.add(circle)

            if label:
                text = Text(
                    atom.symbol,
                    font_size=style.font_size,
                    color=style.label_color,
                )
                text.move_to(atom.position)
                parts.add(text)

            if charged:
                badge = Text(
                    charge_label_text(atom.formal_charge),
                    font_size=style.charge_font_size,
                    color=style.charge_color_for(atom.formal_charge),
                )
                badge.move_to(
                    atom.position
                    + np.array([0.0, style.radius_for(atom.symbol) + 0.28, 0.0])
                )
                self._charge_mobjects[atom.index] = badge
                parts.add(badge)

            if len(parts) == 0:
                anchor = Dot(point=atom.position, radius=0.01, fill_opacity=0)
                parts.add(anchor)

            self._atom_mobjects[atom.index] = parts
            group.add(parts)
        return group

    def _build_render_style_atoms(self, atoms: Iterable[AtomRecord]) -> VGroup:
        group = VGroup()
        style = self.render_style
        assert style is not None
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
                    color="#F6F3E8" if style.atom_mode == "presentation" else color,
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
        atoms: list[AtomRecord],
        bonds: list[BondRecord],
    ) -> VGroup:
        group = VGroup()
        pos = {a.index: a.position for a in atoms}
        style = self.style
        render_style = self.render_style
        if render_style is not None and not render_style.show_bonds:
            return group

        for bond in bonds:
            p0 = pos[bond.begin]
            p1 = pos[bond.end]
            order = bond.order
            is_aromatic = 1.4 <= order < 1.6
            if order >= 2.9:
                n_lines = 3
            elif order >= (1.9 if render_style is not None else 1.4):
                n_lines = 2
            else:
                n_lines = 1

            direction = p1 - p0
            length = float(np.linalg.norm(direction))
            if length < 1e-9:
                continue
            unit = direction / length
            perp = np.array([-unit[1], unit[0], 0.0])
            if render_style is not None:
                atom_by_index = {a.index: a for a in atoms}
                a0 = atom_by_index[bond.begin]
                a1 = atom_by_index[bond.end]
                if render_style.atom_mode == "skeletal":
                    trim0 = 0.18 if a0.symbol not in ("C", "H") else 0.0
                    trim1 = 0.18 if a1.symbol not in ("C", "H") else 0.0
                else:
                    trim0 = render_style.radius_for(a0.symbol) * 0.72
                    trim1 = render_style.radius_for(a1.symbol) * 0.72
                if trim0 + trim1 < length * 0.75:
                    p0 = p0 + unit * trim0
                    p1 = p1 - unit * trim1

            if n_lines == 2:
                gap = render_style.bond_gap if render_style else style.bond_gap
                offsets = [-gap / 2, gap / 2]
            elif n_lines == 3:
                gap = render_style.bond_gap if render_style else style.bond_gap
                offsets = [-gap, 0.0, gap]
            else:
                offsets = [0.0]

            for off in offsets:
                line = Line(
                    p0 + perp * off,
                    p1 + perp * off,
                    color=render_style.bond_color if render_style else style.bond_color,
                    stroke_width=(
                        render_style.bond_width
                        if render_style
                        else style.bond_stroke_width
                    ),
                    stroke_opacity=render_style.bond_opacity if render_style else 1.0,
                )
                group.add(line)
            if is_aromatic and render_style is not None:
                aromatic = DashedLine(
                    p0 + perp * render_style.bond_gap,
                    p1 + perp * render_style.bond_gap,
                    color=render_style.bond_color,
                    stroke_width=max(1.2, render_style.bond_width * 0.62),
                    stroke_opacity=render_style.bond_opacity,
                    dash_length=0.08,
                    dashed_ratio=0.55,
                )
                group.add(aromatic)
        return group

    def _build_effects(
        self,
        atoms: list[AtomRecord],
        bonds: list[BondRecord],
    ) -> VGroup:
        """Build restrained halo layers for presentation style only."""

        group = VGroup()
        style = self.render_style
        if style is None or style.glow_layers <= 0:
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
        self, indices: Iterable[int], *, color: str = "#EAE788", radius: float = 0.32
    ) -> VGroup:
        """Create visible rings centered on logical atoms."""

        positions = self.atom_positions
        return VGroup(
            *(
                Circle(radius=radius, color=color, stroke_width=4).move_to(positions[index])
                for index in indices
            )
        )

    def with_style(self, render_style: str | MoleculeRenderStyle) -> "Molecule":
        """Render the exact same RDKit coordinates with another public style."""

        return type(self)(
            mol=self._rdkit_mol,
            render_style=render_style,
            embed_dim=self.embed_dim,
            target_span=self._target_span,
            show_charges=self.show_charges,
            caption=self._caption,
        )
