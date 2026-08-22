"""Visual comparison of the public molecule rendering styles."""

from __future__ import annotations

from manim import DOWN, FadeIn, RoundedRectangle, Scene, Text, UP, VGroup

from chemanimate.demos.mescaline import MESCALINE_SMILES
from chemanimate.models import Molecule, ensure_2d_coords, mol_from_smiles
from chemanimate.styles import (
    PRESENTATION_PALETTE,
    list_molecule_render_styles,
    resolve_molecule_render_style,
)


class MoleculeStylesScene(Scene):
    """The same mescaline geometry rendered with all four public styles."""

    def construct(self) -> None:
        self.camera.background_color = PRESENTATION_PALETTE.canvas
        geometry = ensure_2d_coords(mol_from_smiles(MESCALINE_SMILES))
        heading = VGroup(
            Text(
                "One geometry, four render styles",
                font_size=32,
                color=PRESENTATION_PALETTE.ink,
            ),
            Text(
                "mescaline  ·  C₁₁H₁₇NO₃",
                font_size=18,
                color=PRESENTATION_PALETTE.muted,
            ),
        ).arrange(DOWN, buff=0.05).to_edge(UP, buff=0.16)

        panels = VGroup()
        for name in list_molecule_render_styles():
            style = resolve_molecule_render_style(name)
            frame = RoundedRectangle(
                width=6.35,
                height=2.75,
                corner_radius=0.14,
                stroke_color=PRESENTATION_PALETTE.frame,
                stroke_width=1.3,
                fill_color=PRESENTATION_PALETTE.panel,
                fill_opacity=0.92,
            )
            title = Text(
                style.display_name,
                font_size=19,
                color=PRESENTATION_PALETTE.active,
            )
            molecule = Molecule(
                mol=geometry,
                render_style=style,
                target_span=4.4,
                show_charges=True,
            ).scale(0.57)
            title.next_to(frame.get_top(), DOWN, buff=0.16)
            molecule.move_to(frame.get_center() + DOWN * 0.22)
            panels.add(VGroup(frame, title, molecule))

        panels.arrange_in_grid(rows=2, cols=2, buff=(0.28, 0.22))
        panels.next_to(heading, DOWN, buff=0.14)
        self.play(FadeIn(heading), FadeIn(panels), run_time=0.7)
        self.wait(0.6)


__all__ = ["MoleculeStylesScene"]
