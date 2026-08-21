"""Visual comparison of the public molecule rendering styles."""

from __future__ import annotations

from manim import DOWN, FadeIn, RoundedRectangle, Scene, Text, UP, VGroup

from chemanimate.layout import ensure_2d_coords, mol_from_smiles
from chemanimate.molecule import Molecule
from chemanimate.molecule_styles import (
    list_molecule_render_styles,
    resolve_molecule_render_style,
)

MESCALINE_FREEBASE_SMILES = "COc1cc(CCN)cc(OC)c1OC"


class MescalineMoleculeStylesDemo(Scene):
    """The same mescaline geometry rendered with all four public styles."""

    def construct(self) -> None:
        geometry = ensure_2d_coords(mol_from_smiles(MESCALINE_FREEBASE_SMILES))
        heading = VGroup(
            Text("Mescaline molecule styles", font_size=34, color="#F6F3E8"),
            Text("freebase  •  C₁₁H₁₇NO₃", font_size=19, color="#A0A8B0"),
        ).arrange(DOWN, buff=0.06).to_edge(UP, buff=0.18)

        panels = VGroup()
        for name in list_molecule_render_styles():
            style = resolve_molecule_render_style(name)
            frame = RoundedRectangle(
                width=6.45,
                height=2.78,
                corner_radius=0.14,
                stroke_color="#4B535B",
                stroke_width=1.4,
                fill_color="#17191C",
                fill_opacity=0.62,
            )
            title = Text(style.display_name, font_size=20, color="#EAE788")
            molecule = Molecule(
                mol=geometry,
                render_style=style,
                target_span=2.55,
                show_charges=True,
            )
            title.next_to(frame.get_top(), DOWN, buff=0.18)
            molecule.move_to(frame.get_center() + DOWN * 0.20)
            panel = VGroup(frame, title, molecule)
            panels.add(panel)

        panels.arrange_in_grid(rows=2, cols=2, buff=(0.35, 0.25))
        panels.next_to(heading, DOWN, buff=0.18)
        if panels.height > 6.35:
            panels.scale_to_fit_height(6.35)

        self.play(FadeIn(heading), FadeIn(panels), run_time=0.8)
        self.wait(1.2)


__all__ = ["MESCALINE_FREEBASE_SMILES", "MescalineMoleculeStylesDemo"]
