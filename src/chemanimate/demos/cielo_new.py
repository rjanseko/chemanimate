"""State-diagram-driven CIELO basing video."""

from __future__ import annotations

from manim import FadeIn, MovingCameraScene, Text, VGroup

from chemanimate.demos.deprotonation import freebase_deprotonation
from chemanimate.demos.mescaline import (
    MESCALINE_CITRATE_TRANSITION_PATH,
    mescaline_citrate_video_plan,
)
from chemanimate.demos.partition import partition_freebase
from chemanimate.process.state_molecule_presenter import StateMoleculePresenter
from chemanimate.process.state_video import StateVideoSegment
from chemanimate.process.state_video_presenter import StateVideoPresenter
from chemanimate.stage.solution import BiphasicLayers

# Editorial traversal through the cyclic state space. Calcium-citrate
# precipitation is on the main path; lime equilibrium and return edges stay
# visible on the overview but are announced rather than traversed.
CIELO_TRANSITION_PATH = MESCALINE_CITRATE_TRANSITION_PATH


def cielo_state_video_plan():
    """Compile the shared editorial traversal from the state diagram."""
    return mescaline_citrate_video_plan()


def _present_deprotonation(scene, presenter, segment: StateVideoSegment):
    result = freebase_deprotonation(
        scene,
        origin=[-2.2, 0.25, 0.0],
        style=presenter.style,
        clear_equation=True,
    )
    return VGroup(
        *[item for item in (result.get("mes"), result.get("note")) if item is not None]
    )


def _present_partition(scene, presenter, segment: StateVideoSegment):
    label = Text("Freebase oils into the organic phase", font_size=27, color="#ECEFF1")
    label.move_to([-2.1, 2.5, 0.0])
    jar = BiphasicLayers(width=3.0, height=3.15, organic_fraction=0.48)
    jar.move_to([-2.1, 0.25, 0.0])
    scene.play(FadeIn(label), FadeIn(jar), run_time=0.45)
    result = partition_freebase(
        scene,
        jar,
        n=4,
        style=presenter.style,
        clear_equation=True,
    )
    return VGroup(label, jar, result["swarm"])


class CIELO_new(MovingCameraScene):
    """Build the chemical state map, then execute one traversal from that map."""

    def construct(self) -> None:
        plan = cielo_state_video_plan()
        presenter = StateVideoPresenter(
            plan,
            transition_presenters={
                "deprotonate": _present_deprotonation,
                "oil_out": _present_partition,
            },
        )
        presenter.show_overview(self)
        presenter.enter_detail_mode(self)
        presenter.present(self)
        presenter.finish(self)


# Conventional alias for Python callers; Ryan's requested public Manim name is
# deliberately retained above and exported through chemanimate.scenes.
CIELONew = CIELO_new


class CIELO_molecules(MovingCameraScene):
    """Follow the compiled state roadmap with RDKit molecular actors."""

    def construct(self) -> None:
        presenter = StateMoleculePresenter(cielo_state_video_plan())
        presenter.show_overview(self)
        presenter.enter_molecular_mode(self)
        presenter.present(self)
        presenter.finish(self)


CIELOMolecules = CIELO_molecules

__all__ = [
    "CIELO_TRANSITION_PATH",
    "CIELONew",
    "CIELO_new",
    "CIELOMolecules",
    "CIELO_molecules",
    "cielo_state_video_plan",
]
