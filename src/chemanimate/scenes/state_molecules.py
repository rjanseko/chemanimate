"""Run the StateMoleculePresenter pipeline end to end on a real plan."""

from __future__ import annotations

from manim import Scene

from chemanimate.demos.mescaline import mescaline_citrate_plan
from chemanimate.process.state_molecule_presenter import StateMoleculePresenter
from chemanimate.stage.canvas import CANVAS


class StateMoleculeScene(Scene):
    """Mescaline citrate → freebase oil, presented as molecular panels."""

    def construct(self) -> None:
        self.camera.background_color = CANVAS
        presenter = StateMoleculePresenter(mescaline_citrate_plan())
        presenter.show_overview(self)
        presenter.enter_molecular_mode(self)
        presenter.present(self)
        presenter.finish(self)
