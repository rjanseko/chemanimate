"""PowerPoint-like slide layouts: full media, title+content, two-content."""

from __future__ import annotations

from manim import DOWN, VGroup

from chemanimate.molecule.labels import chemistry_label
from chemanimate.molecule import Molecule
from chemanimate.demos.mescaline import DIHYDROGEN_CITRATE_SMILES, MESCALINE_SMILES, MESCALINIUM_SMILES
from chemanimate.stage.slides import FullMedia, SlideScene, TitleContent, TwoContent


class SlideLayoutDemo(SlideScene):
    """Cycle the three presentation layouts with the same chemistry actors."""

    def construct(self) -> None:
        self.present(
            TitleContent(
                "Title and content",
                "One well under the heading — the default chemistry slide",
            )
        )
        self.fill("main", Molecule(MESCALINE_SMILES, target_span=5.4))
        self.say("Single pane with title: the stage is one open well")
        self.wait(0.55)

        self.present(
            TwoContent(
                "Two content",
                "Side-by-side media wells, not a step list",
                left_label="MesH+",
                right_label="H2Cit-",
            )
        )
        self.fill("left", Molecule(MESCALINIUM_SMILES, target_span=3.4), run_time=0.45)
        self.fill("right", Molecule(DIHYDROGEN_CITRATE_SMILES, target_span=3.2), run_time=0.45)
        self.say("Dual pane with title: two equal chemistry stages")
        self.wait(0.55)

        self.present(FullMedia())
        lattice = chemistry_label("(MesH)H2Cit * 1.5 H2O", font_size=52)
        molecule = Molecule(MESCALINIUM_SMILES, target_span=6.2)
        self.fill("main", VGroup(molecule, lattice).arrange(DOWN, buff=0.45))
        self.wait(1.0)


__all__ = ["SlideLayoutDemo"]
