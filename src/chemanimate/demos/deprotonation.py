"""MesH⁺ + OH⁻ → Mes + H₂O — freebase liberation."""

from __future__ import annotations

from manim import DOWN, FadeIn, FadeOut, LEFT, ReplacementTransform, RIGHT, Scene, UP

from chemanimate.stage.anim import sync_blink, sync_unblink
from chemanimate.demos.mescaline import mescaline, mescalinium
from chemanimate.stage.solution import MescalineSolubilityChart, PHMeter
from chemanimate.stage.textui import ChemEquation, beat_note, swap_beat_note
from chemanimate.molecule.themes import style_from_theme

_SYNC_N = "#3050F8"  # Jmol nitrogen / cation
_SYNC_O = "#EF5350"  # hydroxide / oxygen


def freebase_deprotonation(
    scene: Scene,
    *,
    meter=None,
    chart=None,
    origin=None,
    style=None,
    clear_equation: bool = True,
    eq_buff: float = 0.95,
    note=None,
) -> dict:
    """Animate MesH⁺ + OH⁻ → Mes + H₂O with paired equation↔structure blinks."""
    sty = style or style_from_theme(
        "jmol", font_size=16, show_carbons=False, show_hydrogens=False
    )
    mesh = mescalinium(target_span=2.2, caption=r"[MesH]⁺", style=sty)
    mes = mescaline(target_span=2.2, caption="Mes", style=sty)
    center = origin if origin is not None else [0.0, 0.15, 0.0]
    mesh.move_to(center)
    mes.move_to(center)

    eq = ChemEquation(
        ("mesh", r"\mathrm{MesH}^{+}"),
        ("plus1", r"+"),
        ("oh", r"\mathrm{OH}^{-}"),
        ("arrow", r"\longrightarrow"),
        ("mes", r"\mathrm{Mes}"),
        ("plus2", r"+"),
        ("water", r"\mathrm{H_2O}"),
        font_size=34,
    )
    eq.to_edge(DOWN, buff=eq_buff)

    note = swap_beat_note(
        scene, note, beat_note("Above pKa ≈ 9.5, MesH⁺ is deprotonated by OH⁻")
    )
    eq.snap_on(scene)
    scene.play(FadeIn(mesh, shift=UP * 0.1), run_time=0.7)

    charge = mesh.charged_atoms()
    target = charge if len(charge) > 0 else mesh
    scene.play(*sync_blink(eq, "mesh", target=target, color=_SYNC_N), run_time=0.75)
    scene.play(*sync_unblink(eq, "mesh"), run_time=0.3)

    scene.play(*sync_blink(eq, "oh", color=_SYNC_O), run_time=0.5)
    anims = [ReplacementTransform(mesh, mes), *sync_unblink(eq, "oh")]
    if meter is not None:
        anims.insert(0, meter.rise_to(11.2))
    scene.play(*anims, run_time=2.4)

    scene.play(*sync_blink(eq, "mes", "water", target=mes, color=_SYNC_N), run_time=0.75)
    scene.play(*sync_unblink(eq, "mes", "water"), run_time=0.3)
    scene.wait(0.3)

    if clear_equation:
        scene.play(FadeOut(eq, shift=DOWN * 0.12), run_time=0.4)
        eq = None

    return {
        "mes": mes,
        "equation": eq,
        "meter": meter,
        "chart": chart,
        "note": note,
    }


class FreebaseDeprotonationDemo(Scene):
    """Freebase liberation with meter + solubility chart."""

    def construct(self) -> None:
        chart = MescalineSolubilityChart(width=4.6, height=2.4)
        chart.to_edge(LEFT, buff=0.45).shift(DOWN * 0.2)
        meter = PHMeter(pH=8.5, threshold=9.5, pH_min=5.0, pH_max=13.0)
        meter.scale(0.7).to_edge(RIGHT, buff=0.4).shift(DOWN * 0.1)
        self.play(FadeIn(chart), FadeIn(meter), run_time=0.7)
        freebase_deprotonation(
            self, meter=meter, chart=chart, origin=[-0.2, 0.5, 0.0], clear_equation=True
        )
        self.wait(0.5)
