"""Minimal Video proving outline + scenes."""

from __future__ import annotations

from manim import DOWN, FadeIn, Text, UP

from chemanimate.portrait import pretty_molecule
from chemanimate.species import mescaline
from chemanimate.themes import style_from_theme
from chemanimate.video import Scene, SceneResult, Video, VideoScene


def _scene_hello(scene, ctx: dict) -> SceneResult:
    note = Text("Scene playables return debris", font_size=28, color="#E3E0D7")
    note.move_to(UP * 0.4)
    scene.play(FadeIn(note), run_time=0.6)
    scene.wait(0.5)
    return SceneResult(debris=[note])


def _scene_molecule(scene, ctx: dict) -> SceneResult:
    style = style_from_theme("wombat256", font_size=18)
    mol = mescaline(target_span=2.4, caption="Mes", style=style)
    mol.move_to([0.0, 0.1, 0.0])
    label = Text("pretty structure beat", font_size=22, color="#CAE982")
    label.next_to(mol, DOWN, buff=0.35)
    scene.play(FadeIn(mol), FadeIn(label), run_time=0.8)
    scene.wait(0.55)
    return SceneResult(debris=[mol, label], ctx={"saw_molecule": True})


def _scene_wrap(scene, ctx: dict) -> SceneResult:
    seen = "yes" if ctx.get("saw_molecule") else "no"
    note = Text(f"ctx threaded across scenes (mol={seen})", font_size=24, color="#8AC6F2")
    note.move_to(UP * 0.2)
    scene.play(FadeIn(note), run_time=0.55)
    scene.wait(0.55)
    return SceneResult(debris=[note])


class ExampleVideo(VideoScene):
    """Toy Video: outline introduce → 3 scenes → finish with focus frames."""

    video = Video(
        title="Example Video",
        scenes=[
            Scene("Hello debris", _scene_hello),
            Scene("Show a molecule", _scene_molecule, text_heavy=True),
            Scene("Shared ctx", _scene_wrap),
        ],
        focus_factory=lambda: pretty_molecule(
            mescaline(
                target_span=1.8,
                caption=None,
                style=style_from_theme("wombat256", font_size=14),
            ),
            name="mescaline",
            formula=r"\mathrm{C}_{11}\mathrm{H}_{17}\mathrm{NO}_3",
        ),
    )


ExampleProgram = ExampleVideo
