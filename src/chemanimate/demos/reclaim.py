"""Neutralize excess citric acid with washing soda; reclaim EA."""

from __future__ import annotations

from manim import DOWN, FadeIn, FadeOut, RIGHT, Scene, UP, VGroup

from chemanimate.stage.anim import sync_blink, sync_unblink
from chemanimate.demos.mescaline import citric_acid
from chemanimate.stage.solution import PHMeter, co2_bubble, reagent_chip
from chemanimate.stage.textui import ChemEquation
from chemanimate.molecule.themes import style_from_theme

_ACID = "#EF5350"
_CO2 = "#42A5F5"


def reclaim_ethyl_acetate(
    scene: Scene,
    *,
    meter=None,
    origin=None,
    style=None,
    clear_equation: bool = True,
    eq_buff: float = 0.95,
) -> dict:
    """2 H₃Cit + 3 Na₂CO₃ → 2 Na₃Cit + 3 CO₂↑ + 3 H₂O."""
    sty = style or style_from_theme(
        "jmol", font_size=14, show_carbons=False, show_hydrogens=False
    )
    center = origin if origin is not None else [0.0, 0.1, 0.0]

    acid = citric_acid(target_span=1.6, caption=r"H₃Cit", style=sty)
    soda = reagent_chip(
        r"\mathrm{Na_2CO_3}",
        font_size=28,
        fill_color="#90A4AE",
        stroke_color="#CFD8DC",
    )
    acid.move_to([center[0] - 2.1, center[1], 0.0])
    soda.move_to([center[0] + 2.1, center[1], 0.0])

    eq = ChemEquation(
        ("acid", r"2\,\mathrm{H_3Cit}"),
        ("plus1", r"+"),
        ("soda", r"3\,\mathrm{Na_2CO_3}"),
        ("arrow", r"\longrightarrow"),
        ("salt", r"2\,\mathrm{Na_3Cit}"),
        ("plus2", r"+"),
        ("co2", r"3\,\mathrm{CO_2}\uparrow"),
        ("plus3", r"+"),
        ("water", r"3\,\mathrm{H_2O}"),
        font_size=26,
    )
    eq.to_edge(DOWN, buff=eq_buff)

    scene.play(FadeIn(acid), FadeIn(soda), run_time=0.7)
    if meter is not None:
        # Meter already set acidic; show it, no jump
        scene.play(FadeIn(meter), run_time=0.45)
    eq.snap_on(scene)

    # Reactants: acid ↔ citric structure, soda ↔ chip
    scene.play(*sync_blink(eq, "acid", target=acid, color=_ACID), run_time=0.65)
    scene.play(*sync_unblink(eq, "acid"), run_time=0.2)
    scene.play(*sync_blink(eq, "soda", target=soda, color="#90A4AE"), run_time=0.65)
    scene.play(*sync_unblink(eq, "soda"), run_time=0.2)

    bubbles = VGroup(
        *[
            co2_bubble(radius=0.14).move_to([center[0] + dx, center[1] - 0.2, 0.0])
            for dx in (-0.6, -0.1, 0.45)
        ]
    )
    haze = VGroup(
        *[
            reagent_chip(
                r"\mathrm{Na_3Cit}",
                font_size=16,
                fill_color="#B0BEC5",
                stroke_color="#ECEFF1",
            ).scale(0.55)
            for _ in range(3)
        ]
    )
    for i, h in enumerate(haze):
        h.move_to([center[0] - 0.8 + 0.8 * i, center[1] - 0.9, 0.0])

    scene.play(
        FadeOut(acid),
        FadeOut(soda),
        FadeIn(bubbles),
        FadeIn(haze),
        run_time=0.9,
    )
    # Products: CO₂ ↔ bubbles; salt ↔ haze; pH rises smoothly toward neutral EA
    anims = [
        *[b.animate.shift(UP * 1.4) for b in bubbles],
        *sync_blink(eq, "co2", target=bubbles, color=_CO2),
        *sync_blink(eq, "salt", target=haze, color="#90A4AE"),
    ]
    if meter is not None:
        anims.insert(0, meter.rise_to(7.0))
    scene.play(*anims, run_time=2.2)
    scene.play(*sync_unblink(eq, "co2", "salt"), run_time=0.3)
    scene.play(FadeOut(bubbles), run_time=0.4)
    scene.wait(0.3)

    if clear_equation:
        scene.play(FadeOut(eq, shift=DOWN * 0.1), run_time=0.35)
        eq = None

    return {"haze": haze, "meter": meter, "equation": eq, "bubbles": None}


class ReclaimDemo(Scene):
    """2 H₃Cit + 3 Na₂CO₃ → citrate + CO₂ + H₂O."""

    def construct(self) -> None:
        meter = PHMeter(pH=3.5, threshold=None, pH_min=2.0, pH_max=10.0)
        meter.scale(0.7).to_edge(RIGHT, buff=0.45).shift(DOWN * 0.1)
        reclaim_ethyl_acetate(self, meter=meter, clear_equation=True)
        self.wait(0.5)
