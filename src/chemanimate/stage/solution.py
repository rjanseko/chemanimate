"""Solution-phase cartoons: ions, pH, and biphasic partitioning."""

from __future__ import annotations

import numpy as np
from manim import (
    BLUE,
    BLUE_A,
    DOWN,
    Dot,
    GREY_B,
    LEFT,
    MathTex,
    ORANGE,
    PI,
    RIGHT,
    UP,
    WHITE,
    YELLOW,
    Circle,
    RoundedRectangle,
    Text,
    VGroup,
)


def ion_glyph(
    label: str,
    *,
    color=YELLOW,
    radius: float = 0.32,
    font_size: int = 20,
    caption: str | None = None,
    caption_font_size: int = 18,
) -> VGroup:
    """Circular ion badge (OH⁻, Ca²⁺, CO₃²⁻, …) with optional under-label."""
    disc = Circle(
        radius=radius,
        color=color,
        fill_color=color,
        fill_opacity=0.85,
        stroke_width=1.5,
    )
    text = Text(label, font_size=font_size, color=WHITE)
    text.move_to(disc.get_center())
    body = VGroup(disc, text)
    if caption is None:
        return body
    tag = Text(caption, font_size=caption_font_size)
    tag.next_to(body, DOWN, buff=0.12)
    return VGroup(body, tag)


def reagent_chip(
    tex: str,
    *,
    font_size: int = 36,
    fill_color: str = GREY_B,
    stroke_color: str | None = None,
    fill_opacity: float = 0.92,
    name: str | None = None,
    name_font_size: int = 18,
) -> VGroup:
    """Rounded reagent badge with optional plain-English name underneath."""
    label = MathTex(tex, font_size=font_size, color=WHITE)
    pad_x, pad_y = 0.45, 0.32
    chip = RoundedRectangle(
        width=label.width + pad_x,
        height=label.height + pad_y,
        corner_radius=0.12,
        color=stroke_color or fill_color,
        fill_color=fill_color,
        fill_opacity=fill_opacity,
        stroke_width=2.5,
    )
    label.move_to(chip.get_center())
    body = VGroup(chip, label)
    if name:
        tag = Text(name, font_size=name_font_size, color="#CFD8DC")
        group = VGroup(body, tag).arrange(DOWN, buff=0.14)
        group.chip = chip
        group.label = label
        group.name_tag = tag
        return group
    body.chip = chip
    body.label = label
    return body


def calcium_hydroxide_chip(
    *, font_size: int = 36, name: str | None = "calcium hydroxide"
) -> VGroup:
    """Simple Ca(OH)₂(s) reagent chip (slaked / picking lime)."""
    return reagent_chip(
        r"\mathrm{Ca(OH)_2(s)}",
        font_size=font_size,
        fill_color="#78909C",
        stroke_color="#B0BEC5",
        name=name,
    )


def co2_bubble(radius: float = 0.18) -> VGroup:
    """Tiny CO₂ bubble glyph."""
    bubble = Circle(
        radius=radius,
        color=BLUE_A,
        fill_color=BLUE_A,
        fill_opacity=0.35,
        stroke_width=1.5,
    )
    label = MathTex(r"\mathrm{CO_2}", font_size=16, color=BLUE_A)
    label.move_to(bubble.get_center())
    return VGroup(bubble, label)


class BiphasicLayers(VGroup):
    """Schematic aqueous (bottom) + organic (top) layers in a vessel."""

    def __init__(
        self,
        *,
        width: float = 5.5,
        height: float = 3.4,
        organic_fraction: float = 0.5,
        organic_label: str = "EtOAc",
        aqueous_label: str = "H₂O (aq)",
        organic_color: str = "#C4A35A",
        aqueous_color=BLUE,
        vessel: str = "rect",
        show_fraction_labels: bool = False,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        organic_fraction = float(np.clip(organic_fraction, 0.05, 0.95))
        aqueous_fraction = 1.0 - organic_fraction

        if vessel == "jar":
            vessel_mob = RoundedRectangle(
                width=width,
                height=height,
                corner_radius=0.22,
                color="#ECEFF1",
                stroke_width=3,
                fill_opacity=0.04,
                fill_color="#ECEFF1",
            )
            rim = RoundedRectangle(
                width=width * 0.72,
                height=0.22,
                corner_radius=0.06,
                color="#B0BEC5",
                stroke_width=2,
                fill_opacity=0.15,
            )
            rim.next_to(vessel_mob, UP, buff=0.02)
            vessel_group = VGroup(vessel_mob, rim)
        elif vessel == "beaker":
            vessel_mob = RoundedRectangle(
                width=width,
                height=height,
                corner_radius=0.08,
                color="#ECEFF1",
                stroke_width=3,
                fill_opacity=0.04,
            )
            spout = RoundedRectangle(
                width=0.35,
                height=0.55,
                corner_radius=0.05,
                color="#ECEFF1",
                stroke_width=2,
                fill_opacity=0.06,
            )
            spout.move_to(vessel_mob.get_corner(UP + RIGHT) + LEFT * 0.05 + DOWN * 0.1)
            vessel_group = VGroup(vessel_mob, spout)
        else:
            vessel_mob = RoundedRectangle(
                width=width,
                height=height,
                corner_radius=0.12,
                color=WHITE,
                stroke_width=2,
                fill_opacity=0,
            )
            vessel_group = VGroup(vessel_mob)

        inner_w = width - 0.18
        aq_h = (height - 0.14) * aqueous_fraction
        org_h = (height - 0.14) * organic_fraction

        water = RoundedRectangle(
            width=inner_w,
            height=max(aq_h, 0.15),
            corner_radius=0.1 if vessel == "jar" else 0.08,
            color=aqueous_color,
            fill_color=aqueous_color,
            fill_opacity=0.4,
            stroke_width=0,
        )
        organic = RoundedRectangle(
            width=inner_w,
            height=max(org_h, 0.15),
            corner_radius=0.08,
            color=organic_color,
            fill_color=organic_color,
            fill_opacity=0.42,
            stroke_width=0,
        )
        water.align_to(vessel_mob, DOWN)
        water.shift(UP * 0.07)
        organic.next_to(water, UP, buff=0.0)

        if show_fraction_labels:
            pct_org = int(round(organic_fraction * 100))
            pct_aq = 100 - pct_org
            water_label = Text(
                f"{aqueous_label}  ·  {pct_aq}%",
                font_size=15,
                color="#90CAF9",
            )
            org_label = Text(
                f"{organic_label}  ·  {pct_org}%",
                font_size=15,
                color="#FFE082",
            )
        else:
            water_label = Text(aqueous_label, font_size=18, color=aqueous_color)
            org_label = Text(organic_label, font_size=18, color="#E8D5A3")

        water_label.move_to(water.get_center())
        org_label.move_to(organic.get_center())

        self.vessel = vessel_mob
        self.vessel_group = vessel_group
        self.water = water
        self.etoac = organic
        self.organic = organic
        self.water_center = water.get_center()
        self.etoac_center = organic.get_center()
        self.organic_center = organic.get_center()
        self.organic_fraction = organic_fraction
        self.add(vessel_group, water, organic, water_label, org_label)

    def random_point_in_water(self, *, margin: float = 0.2) -> np.ndarray:
        w = max(self.water.width - 2 * margin, 0.1)
        h = max(self.water.height - 2 * margin, 0.05)
        dx = (np.random.random() - 0.5) * w
        dy = (np.random.random() - 0.5) * h
        return np.array(self.water.get_center()) + np.array([dx, dy, 0.0])

    def random_point_in_organic(self, *, margin: float = 0.2) -> np.ndarray:
        w = max(self.organic.width - 2 * margin, 0.1)
        h = max(self.organic.height - 2 * margin, 0.05)
        dx = (np.random.random() - 0.5) * w
        dy = (np.random.random() - 0.5) * h
        return np.array(self.organic.get_center()) + np.array([dx, dy, 0.0])


def oh_cloud(n: int = 5, *, spread: float = 1.4) -> VGroup:
    """Cluster of OH⁻ glyphs."""
    ions = VGroup()
    for i in range(n):
        angle = 2 * np.pi * i / max(n, 1)
        ion = ion_glyph("OH⁻", color=BLUE, radius=0.28, font_size=16)
        ion.move_to(spread * np.array([np.cos(angle), np.sin(angle), 0.0]) * 0.55)
        ions.add(ion)
    return ions


class MescalineSolubilityChart(VGroup):
    """Schematic: freebase Mes preference for nonpolar solvent vs pH.

    Uses a Henderson–Hasselbalch-style sigmoid centered on ``pKa`` (~9.5 for
    MesH⁺), so nonpolar solubility rises sharply once the medium is basic.
    """

    def __init__(
        self,
        *,
        width: float = 4.0,
        height: float = 2.55,
        pH_min: float = 5.0,
        pH_max: float = 13.0,
        pKa: float = 9.5,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        from manim import Axes, DashedLine

        self.pH_min = pH_min
        self.pH_max = pH_max
        self.pKa = pKa

        axes = Axes(
            x_range=[pH_min, pH_max, 2],
            y_range=[0, 1.05, 0.25],
            x_length=width,
            y_length=height,
            tips=False,
            axis_config={
                "include_numbers": False,
                "stroke_width": 2,
                "color": "#B0BEC5",
            },
        )
        self.axes = axes

        def solubility(pH: float) -> float:
            # Fraction freebase ≈ 1 / (1 + 10^(pKa − pH)); proxy for nonpolar uptake
            return float(1.0 / (1.0 + 10.0 ** (pKa - pH)))

        self._S = solubility
        curve = axes.plot(
            solubility,
            x_range=[pH_min, pH_max],
            color="#FFE082",
            stroke_width=3.5,
        )
        self.curve = curve

        # pKa guide
        pka_line = DashedLine(
            axes.c2p(pKa, 0),
            axes.c2p(pKa, 1.0),
            color=ORANGE,
            stroke_width=2,
        )
        pka_tag = Text(f"pKa≈{pKa:.1f}", font_size=14, color=ORANGE)
        pka_tag.next_to(pka_line, UP, buff=0.08)

        xlabel = Text("pH", font_size=16, color="#ECEFF1")
        xlabel.next_to(axes.x_axis, DOWN, buff=0.18)
        ylabel = Text("Mes in nonpolar", font_size=15, color="#FFE082")
        ylabel.next_to(axes.y_axis, LEFT, buff=0.12).rotate(PI / 2)

        # Endpoint tick labels
        lo = Text(f"{int(pH_min)}", font_size=14, color="#90A4AE")
        hi = Text(f"{int(pH_max)}", font_size=14, color="#90A4AE")
        lo.next_to(axes.c2p(pH_min, 0), DOWN, buff=0.1)
        hi.next_to(axes.c2p(pH_max, 0), DOWN, buff=0.1)

        self.marker = Dot(axes.c2p(pH_min, solubility(pH_min)), radius=0.08, color="#FF8A65")

        title = Text("nonpolar solubility", font_size=18, color="#ECEFF1")
        title.next_to(axes, UP, buff=0.2)

        self.add(
            axes, curve, pka_line, pka_tag, xlabel, ylabel, lo, hi, self.marker, title
        )

    def set_marker_ph(self, pH: float) -> None:
        """Snap marker to ``pH`` on the solubility curve."""
        pH = float(np.clip(pH, self.pH_min, self.pH_max))
        self.marker.move_to(self.axes.c2p(pH, self._S(pH)))

    def marker_anim(self, pH: float, *, rate_func=None):
        """Move the chart marker to ``pH`` along the solubility curve."""
        from manim import smooth as default_smooth

        pH = float(np.clip(pH, self.pH_min, self.pH_max))
        target = self.axes.c2p(pH, self._S(pH))
        rf = rate_func if rate_func is not None else default_smooth
        return self.marker.animate(rate_func=rf).move_to(target)
