"""Molecular animation driven by the shared CIELO state-video roadmap."""

from __future__ import annotations

from manim import MovingCameraScene

from chemanimate.process.state_molecule_presenter import StateMoleculePresenter
from chemanimate.videos.cielo_new import cielo_state_video_plan


class CIELO_molecules(MovingCameraScene):
    """Follow the compiled state roadmap with RDKit molecular actors."""

    def construct(self) -> None:
        presenter = StateMoleculePresenter(cielo_state_video_plan())
        presenter.show_overview(self)
        presenter.enter_molecular_mode(self)
        presenter.present(self)
        presenter.finish(self)


CIELOMolecules = CIELO_molecules

__all__ = ["CIELOMolecules", "CIELO_molecules"]
