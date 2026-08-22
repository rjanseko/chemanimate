"""Ionic dissolution choreography and Ca(OH)₂ dial-in."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from manim import (
    DOWN,
    FadeIn,
    FadeOut,
    MovingCameraScene,
    ORANGE,
    RIGHT,
    ReplacementTransform,
    Scene,
    UP,
    VGroup,
    smooth,
)

from chemanimate.anim import dissociate_to_ions, sync_blink, sync_unblink
from chemanimate.demos.species import calcium_hydroxide_chip
from chemanimate.solution import PHMeter, WaterBeaker, ion_glyph
from chemanimate.textui import ChemEquation


@dataclass
class DissolutionIon:
    """One product ion for :func:`ionic_dissolution`."""

    label: str
    color: str = "#4FC3F7"
    radius: float = 0.34
    font_size: int = 18
    caption: str | None = None
    offset: tuple[float, float] = (0.0, 0.0)
    eq_key: str | None = None


def _swap_equation(
    scene: Scene,
    current: ChemEquation | None,
    new_eq: ChemEquation | None,
    *,
    eq_buff: float = 0.95,
) -> ChemEquation | None:
    if new_eq is None:
        if current is not None:
            scene.play(FadeOut(current, shift=DOWN * 0.15), run_time=0.45)
        return None

    new_eq.to_edge(DOWN, buff=eq_buff)
    if current is None:
        new_eq.snap_on(scene)
    else:
        scene.play(ReplacementTransform(current, new_eq), run_time=0.55)
    return new_eq


def ionic_dissolution(
    scene: Scene,
    *,
    solid,
    ions: list[DissolutionIon],
    eq_solid: ChemEquation,
    eq_dissoc: ChemEquation,
    beaker=None,
    meter=None,
    origin=None,
    show_meter: bool = True,
    ph_stops: tuple[float, ...] | None = (8.2, 9.2, 10.2, 11.0),
    disperse: bool = True,
    clear_equation: bool = True,
    eq_buff: float = 0.95,
) -> dict:
    """Solid → solvated ions (+ optional pH climb). Returns a ctx dict."""
    if beaker is None:
        beaker = WaterBeaker(width=2.6, height=2.5, fill_fraction=0.7)
        beaker.move_to(origin if origin is not None else [0.0, -0.35, 0.0])
    if show_meter and meter is None:
        meter = PHMeter(pH=8.0, threshold=9.5, pH_min=5.0, pH_max=13.0)
        meter.scale(0.72).to_edge(RIGHT, buff=0.35).shift(DOWN * 0.1)

    solid.move_to(beaker.get_center() + UP * 2.6)
    ctx: dict = {
        "beaker": beaker,
        "meter": meter,
        "chip": solid,
        "ions_spec": ions,
    }
    current_eq: ChemEquation | None = None

    # Beat 1 — solid + formula
    current_eq = _swap_equation(scene, current_eq, eq_solid, eq_buff=eq_buff)
    anims = [FadeIn(beaker, scale=0.96), FadeIn(solid, shift=DOWN * 0.15)]
    if meter is not None:
        anims.insert(1, FadeIn(meter))
    scene.play(*anims, run_time=1.0)
    scene.play(
        *sync_blink(eq_solid, "solid", target=solid, color="#FFB74D"),
        run_time=0.75,
    )
    scene.play(*sync_unblink(eq_solid, "solid"), run_time=0.35)
    scene.wait(0.35)

    # Beat 2 — drop + dissociate
    current_eq = _swap_equation(scene, current_eq, eq_dissoc, eq_buff=eq_buff)
    scene.play(
        solid.animate(rate_func=smooth).move_to(beaker.water.get_center()),
        run_time=1.15,
    )
    ion_mobs = []
    for spec in ions:
        g = ion_glyph(
            spec.label,
            color=spec.color,
            radius=spec.radius,
            font_size=spec.font_size,
            caption=spec.caption or spec.label,
        )
        ox, oy = spec.offset
        g.move_to(beaker.water_center + np.array([ox, oy, 0.0]))
        ion_mobs.append(g)
    ctx["ions"] = VGroup(*ion_mobs)
    for i, g in enumerate(ion_mobs):
        ctx[f"ion_{i}"] = g
    scene.play(dissociate_to_ions(solid, *ion_mobs, run_time=1.4), run_time=1.45)

    seen: set[str] = set()
    for spec, g in zip(ions, ion_mobs):
        key = spec.eq_key
        if key is None or key in seen:
            continue
        seen.add(key)
        mates = VGroup(
            *[m for s, m in zip(ions, ion_mobs) if s.eq_key == key]
        )
        scene.play(
            *sync_blink(eq_dissoc, key, target=mates, color=spec.color),
            run_time=0.7,
        )
        scene.play(*sync_unblink(eq_dissoc, key), run_time=0.3)
    scene.wait(0.3)

    # Beat 3 — disperse + pH
    if disperse or (show_meter and ph_stops):
        moves = []
        if disperse:
            for i, (spec, g) in enumerate(zip(ions, ion_mobs)):
                ox, oy = spec.offset
                moves.append(
                    g.animate.move_to(
                        beaker.water_center
                        + np.array(
                            [
                                ox * 1.15,
                                oy * 1.1 + (0.08 if i % 2 else -0.05),
                                0.0,
                            ]
                        )
                    )
                )
        if meter is not None and ph_stops:
            moves.append(meter.climb(*ph_stops, total_time=2.2))
        if moves:
            scene.play(*moves, run_time=2.2)
        scene.wait(0.35)

    if clear_equation and current_eq is not None:
        scene.play(FadeOut(current_eq, shift=DOWN * 0.12), run_time=0.4)
        current_eq = None
    ctx["equation"] = current_eq
    return ctx


def calcium_hydroxide_dissolution(
    scene: Scene,
    *,
    meter=None,
    beaker=None,
    chip=None,
    origin=None,
    clear_equation: bool = True,
) -> dict:
    """Ca(OH)₂(s) → Ca²⁺ + 2 OH⁻."""
    if chip is None:
        chip = calcium_hydroxide_chip(font_size=34)

    eq_solid = ChemEquation(("solid", r"\mathrm{Ca(OH)_2(s)}"), font_size=40)
    eq_dissoc = ChemEquation(
        ("solid", r"\mathrm{Ca(OH)_2(s)}"),
        ("arrow", r"\xrightarrow{\mathrm{H_2O}}"),
        ("ca", r"\mathrm{Ca}^{2+}"),
        ("plus", r"+"),
        ("oh", r"2\,\mathrm{OH}^-"),
        font_size=36,
    )
    ions = [
        DissolutionIon(
            "Ca²⁺",
            color=ORANGE,
            radius=0.36,
            caption="Ca²⁺",
            offset=(-0.75, 0.0),
            eq_key="ca",
        ),
        DissolutionIon(
            "OH⁻",
            color="#4FC3F7",
            caption="OH⁻",
            offset=(0.05, 0.18),
            eq_key="oh",
        ),
        DissolutionIon(
            "OH⁻",
            color="#4FC3F7",
            caption="OH⁻",
            offset=(0.85, -0.12),
            eq_key="oh",
        ),
    ]
    ctx = ionic_dissolution(
        scene,
        solid=chip,
        ions=ions,
        eq_solid=eq_solid,
        eq_dissoc=eq_dissoc,
        beaker=beaker,
        meter=meter,
        origin=origin,
        clear_equation=clear_equation,
    )
    ions_g = ctx.get("ions")
    if ions_g is not None and len(ions_g) >= 3:
        ctx["ca"] = ions_g[0]
        ctx["oh1"] = ions_g[1]
        ctx["oh2"] = ions_g[2]
        ctx["oh"] = VGroup(ions_g[1], ions_g[2])
    return ctx


class LimeDissolutionDemo(MovingCameraScene):
    """Ionic dissolution of picking lime in water."""

    def construct(self) -> None:
        calcium_hydroxide_dissolution(self, clear_equation=True)
        self.wait(0.8)


# Back-compat name used in older docs / muscle memory
CalciumHydroxideInWater = LimeDissolutionDemo
