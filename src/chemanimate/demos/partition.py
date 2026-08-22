"""Freebase partition into ethyl acetate (+ contrast: MesH⁺ stays aqueous)."""

from __future__ import annotations

from manim import DOWN, FadeIn, FadeOut, Scene, UP

from chemanimate.stage.anim import sync_blink, sync_unblink
from chemanimate.stage.container import VesselRegion
from chemanimate.demos.mescaline import mescaline, mescalinium
from chemanimate.stage.solution import BiphasicLayers
from chemanimate.stage.textui import ChemEquation
from chemanimate.molecule.themes import style_from_theme

_SYNC = "#3050F8"
_BLOCK = "#EF5350"


def _sty(style, font_size: int = 14):
    return style or style_from_theme(
        "jmol", font_size=font_size, show_carbons=False, show_hydrogens=False
    )


def partition_freebase(
    scene: Scene,
    jar,
    *,
    n: int = 5,
    style=None,
    clear_equation: bool = True,
    eq_buff: float = 0.95,
) -> dict:
    """Mes(aq) ⇌ Mes(EA) — blink aq with aqueous Mes, ea with organic swarm."""
    sty = _sty(style)
    aq = VesselRegion(jar, "water", margin=0.18)
    org = VesselRegion(jar, "organic", margin=0.18)

    def factory():
        return mescaline(target_span=1.05, caption=None, style=sty)

    hero = factory()
    hero.move_to(jar.get_top() + UP * 0.5)

    eq = ChemEquation(
        ("aq", r"\mathrm{Mes(aq)}"),
        ("arrow", r"\rightleftharpoons"),
        ("ea", r"\mathrm{Mes(EA)}"),
        font_size=36,
    )
    eq.to_edge(DOWN, buff=eq_buff)

    scene.play(FadeIn(hero), run_time=0.55)
    eq.snap_on(scene)
    scene.play(*sync_blink(eq, "aq", target=hero, color=_SYNC), run_time=0.7)
    scene.play(*sync_unblink(eq, "aq"), run_time=0.25)

    batch, anim = aq.admit_from(hero, factory, n=n, spawn_scale=0.32, run_time=1.35)
    scene.add(batch)
    scene.play(FadeOut(hero), anim, run_time=1.35)
    scene.wait(0.2)

    transfer = aq.transfer_to(org, path_arc=0.4, run_time=1.7)
    swarm = org.as_group()
    scene.play(
        transfer,
        *sync_blink(eq, "ea", target=swarm if len(swarm) else None, color=_SYNC),
        run_time=1.7,
    )
    scene.play(*sync_unblink(eq, "ea"), run_time=0.25)
    scene.wait(0.25)

    if clear_equation:
        scene.play(FadeOut(eq, shift=DOWN * 0.12), run_time=0.35)
        eq = None

    return {
        "jar": jar,
        "aq": aq,
        "org": org,
        "swarm": org.as_group(),
        "equation": eq,
    }


def mesh_stays_aqueous(
    scene: Scene,
    jar,
    *,
    style=None,
    clear_equation: bool = True,
    eq_buff: float = 0.95,
) -> dict:
    """Contrast: MesH⁺(aq) does not enter EA — blink cation with aq term."""
    sty = _sty(style)
    mesh = mescalinium(target_span=1.2, caption=None, style=sty)
    mesh.move_to(jar.water.get_center())

    eq = ChemEquation(
        ("aq", r"\mathrm{MesH}^{+}(\mathrm{aq})"),
        ("arrow", r"\nrightarrow"),
        ("ea", r"\mathrm{MesH}^{+}(\mathrm{EA})"),
        font_size=32,
    )
    eq.to_edge(DOWN, buff=eq_buff)
    eq.snap_on(scene)

    charge = mesh.charged_atoms()
    target = charge if len(charge) > 0 else mesh
    scene.play(FadeIn(mesh, scale=0.9), run_time=0.55)
    scene.play(*sync_blink(eq, "aq", target=target, color=_SYNC), run_time=0.75)
    scene.play(*sync_unblink(eq, "aq"), run_time=0.25)

    toward = jar.organic.get_center()
    home = jar.water.get_center()
    scene.play(mesh.animate.move_to(0.55 * toward + 0.45 * home), run_time=0.7)
    scene.play(
        mesh.animate.move_to(home),
        *sync_blink(eq, "arrow", color=_BLOCK),
        run_time=0.7,
    )
    scene.play(*sync_unblink(eq, "arrow"), run_time=0.25)
    scene.wait(0.2)

    debris = [mesh]
    if clear_equation:
        scene.play(FadeOut(mesh), FadeOut(eq, shift=DOWN * 0.12), run_time=0.45)
        eq = None
        debris = []
    return {"equation": eq, "mesh": None, "debris": debris}


class PartitionDemo(Scene):
    """Freebase partitions; protonated form does not."""

    def construct(self) -> None:
        jar = BiphasicLayers(width=3.4, height=3.5, organic_fraction=0.48)
        self.play(FadeIn(jar), run_time=0.7)
        partition_freebase(self, jar, n=5, clear_equation=True)
        mesh_stays_aqueous(self, jar, clear_equation=True)
        self.play(FadeOut(jar), run_time=0.5)
        self.wait(0.3)
