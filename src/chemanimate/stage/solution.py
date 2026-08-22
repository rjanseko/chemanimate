"""Solution-phase cartoons: ions, pH, and biphasic partitioning."""

from __future__ import annotations

import numpy as np
from manim import (
    BLUE,
    BLUE_A,
    BLUE_E,
    DOWN,
    Dot,
    GREY_B,
    LEFT,
    MathTex,
    ORANGE,
    PI,
    RED,
    RIGHT,
    UP,
    WHITE,
    YELLOW,
    Circle,
    DecimalNumber,
    RoundedRectangle,
    Text,
    VGroup,
    always_redraw,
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


class PHMeter(VGroup):
    """Vertical pH meter (default scale **5–13**).

    The bar's background color tracks the current pH using a universal
    indicator strip palette (red/orange acid → yellow/green near neutral →
    blue/purple base). A marker on the bar shows the reading; values are
    always clamped to ``[pH_min, pH_max]``.

    Drive with ``rise_to(11.2)`` or ``climb(9, 10, 11)``.
    """

    def __init__(
        self,
        *,
        pH: float = 7.0,
        pH_min: float = 5.0,
        pH_max: float = 13.0,
        height: float = 3.8,
        bar_width: float = 0.42,
        threshold: float | None = None,
        tick_step: float = 1.0,
        label_step: float | None = None,
        show_readout: bool = True,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        from manim import Line, ValueTracker

        if pH_max <= pH_min:
            raise ValueError("pH_max must be greater than pH_min")

        self.pH_min = float(pH_min)
        self.pH_max = float(pH_max)
        self.bar_height = float(height)
        self.bar_width = float(bar_width)
        self.threshold = threshold
        self.tick_step = float(tick_step)
        self.label_step = (
            float(label_step) if label_step is not None else float(tick_step)
        )
        self.show_readout = show_readout

        start = float(np.clip(pH, self.pH_min, self.pH_max))
        self.tracker = ValueTracker(start)

        # Static outline; colored body + marker are always_redraw'd from live geometry
        shell = RoundedRectangle(
            width=bar_width,
            height=height,
            corner_radius=0.08,
            color="#90A4AE",
            fill_opacity=0.0,
            stroke_width=2.5,
        )
        self.shell = shell

        title = Text("pH", font_size=22, color="#ECEFF1")
        title.next_to(shell, UP, buff=0.14)
        self.title = title

        self.value = DecimalNumber(
            start, num_decimal_places=1, font_size=26, color="#ECEFF1"
        )
        self.value.next_to(shell, DOWN, buff=0.18)

        def sync_readout(mob):
            mob.set_value(self.current_ph())
            mob.set_color(self._color_for_ph(self.current_ph()))

        if show_readout:
            self.value.add_updater(sync_readout)
        else:
            self.value.set_opacity(0)

        # Keep legacy name used by callers that look for .track
        self.track = shell
        self.body = always_redraw(self._make_body)
        self.marker = always_redraw(self._make_marker)
        self.scale_group = self._build_scale()

        parts: list = [self.body, shell, self.marker, self.scale_group, title]
        if show_readout:
            parts.append(self.value)

        if threshold is not None and self.pH_min <= threshold <= self.pH_max:
            frac_t = self.ph_to_frac(threshold)
            tick = Line(
                np.array([0.0, 0.0, 0.0]),
                np.array([0.34, 0.0, 0.0]),
                color=ORANGE,
                stroke_width=3,
            )
            tick.move_to(
                [
                    shell.get_right()[0] + 0.2,
                    shell.get_bottom()[1] + frac_t * height,
                    0.0,
                ]
            )
            mark = Text(f"pKa≈{threshold:.1f}", font_size=14, color=ORANGE)
            mark.next_to(tick, RIGHT, buff=0.08)
            self.threshold_tick = tick
            self.threshold_label = mark
            parts.extend([tick, mark])

        self.add(*parts)

    # ------------------------------------------------------------------
    # Mapping / color
    # ------------------------------------------------------------------

    def ph_to_frac(self, pH: float) -> float:
        """Map absolute pH → fraction in ``[0, 1]`` along the bar."""
        return float(
            np.clip(
                (float(pH) - self.pH_min) / (self.pH_max - self.pH_min),
                0.0,
                1.0,
            )
        )

    def current_ph(self) -> float:
        return float(np.clip(self.tracker.get_value(), self.pH_min, self.pH_max))

    def _y_for_ph(self, pH: float) -> float:
        """World y of ``pH`` on the live (possibly scaled/moved) shell."""
        frac = self.ph_to_frac(pH)
        bottom = float(self.shell.get_bottom()[1])
        top = float(self.shell.get_top()[1])
        return bottom + frac * (top - bottom)

    def _make_body(self):
        """Full bar background colored by the current pH."""
        color = self._color_for_ph(self.current_ph())
        body = RoundedRectangle(
            width=float(self.shell.width) * 0.92,
            height=float(self.shell.height) * 0.96,
            corner_radius=0.07,
            color=color,
            fill_color=color,
            fill_opacity=0.88,
            stroke_width=0,
        )
        body.move_to(self.shell.get_center())
        return body

    def _make_marker(self):
        """Point on the bar at the current pH (clamped to the shell)."""
        from manim import Dot, Line

        y = self._y_for_ph(self.current_ph())
        x = float(self.shell.get_center()[0])
        half_w = float(self.shell.width) * 0.55
        color = "#FFFFFF"
        needle = Line(
            [x - half_w, y, 0.0],
            [x + half_w, y, 0.0],
            color=color,
            stroke_width=3.5,
        )
        tip = Dot(point=[x, y, 0.0], radius=0.09, color=color)
        tip.set_sheen(0.3, RIGHT)
        return VGroup(needle, tip)

    def _build_scale(self) -> VGroup:
        from manim import Line

        shell = self.shell
        ticks = VGroup()
        labels = VGroup()
        vals = list(np.arange(self.pH_min, self.pH_max + 1e-9, self.tick_step))
        if abs(vals[-1] - self.pH_max) > 1e-6:
            vals.append(self.pH_max)

        for ph in vals:
            y = shell.get_bottom()[1] + self.ph_to_frac(ph) * self.bar_height
            x = shell.get_left()[0]
            major = abs(ph - round(ph / self.label_step) * self.label_step) < 1e-6
            tick_len = 0.16 if major else 0.09
            tick = Line(
                [x - tick_len, y, 0],
                [x - 0.02, y, 0],
                color="#B0BEC5" if major else "#78909C",
                stroke_width=2.0 if major else 1.2,
            )
            ticks.add(tick)
            if major:
                text = f"{int(round(ph))}" if abs(ph - round(ph)) < 1e-6 else f"{ph:.1f}"
                lab = Text(text, font_size=16, color="#ECEFF1")
                lab.next_to(tick, LEFT, buff=0.08)
                labels.add(lab)

        self.ticks = ticks
        self.tick_labels = labels
        return VGroup(ticks, labels)

    # ------------------------------------------------------------------
    # Animations
    # ------------------------------------------------------------------

    def set_ph(self, pH: float) -> None:
        """Instant absolute pH (clamped)."""
        self.tracker.set_value(float(np.clip(pH, self.pH_min, self.pH_max)))

    def rise_to(self, pH: float, *, rate_func=None):
        """Animate smoothly to absolute ``pH`` (clamped to the scale)."""
        from manim import smooth as default_smooth

        rf = rate_func if rate_func is not None else default_smooth
        target = float(np.clip(pH, self.pH_min, self.pH_max))
        return self.tracker.animate(rate_func=rf).set_value(target)

    def climb(self, *stops: float, total_time: float | None = None, step_time: float = 0.7):
        """Smooth single rise through ``stops`` (uses first→last if multiple).

        Prefer :meth:`rise_to` for one continuous ramp. Multi-stop ``climb``
        still animates as one smooth ramp from the current value to the
        final stop (avoids stair-step jumps).
        """
        if not stops:
            raise ValueError("climb() needs at least one pH stop")
        target = float(stops[-1])
        rt = total_time if total_time is not None else step_time * len(stops)
        # Return a single smooth rise — callers that ``play(climb(...), run_time=)``
        # still get continuous motion; Succession of steps caused jumps.
        from manim import smooth

        return self.tracker.animate(rate_func=smooth, run_time=rt).set_value(
            float(np.clip(target, self.pH_min, self.pH_max))
        )

    def play_climb(self, scene, *stops: float, step_time: float = 0.7, **play_kwargs):
        scene.play(self.climb(*stops, step_time=step_time), **play_kwargs)

    @staticmethod
    def _color_for_ph(pH: float) -> str:
        """Universal indicator strip palette.

        - Red → orange (pH 0–6): acidic
        - Yellow → green (pH 7–8): neutral to slightly alkaline
        - Blue → purple (pH 9–14): strongly basic
        """
        stops = [
            (0.0, np.array([211, 47, 47])),     # red
            (3.0, np.array([239, 108, 0])),      # orange-red
            (6.0, np.array([251, 140, 0])),      # orange
            (7.0, np.array([253, 216, 53])),     # yellow
            (8.0, np.array([104, 159, 56])),     # green
            (9.0, np.array([30, 136, 229])),     # blue
            (11.5, np.array([94, 53, 177])),     # blue-violet
            (14.0, np.array([123, 31, 162])),    # purple
        ]
        p = float(pH)
        if p <= stops[0][0]:
            rgb = stops[0][1]
        elif p >= stops[-1][0]:
            rgb = stops[-1][1]
        else:
            rgb = stops[0][1]
            for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
                if p0 <= p <= p1:
                    t = (p - p0) / (p1 - p0)
                    rgb = (1 - t) * c0 + t * c1
                    break
        return "#{:02X}{:02X}{:02X}".format(
            int(np.clip(rgb[0], 0, 255)),
            int(np.clip(rgb[1], 0, 255)),
            int(np.clip(rgb[2], 0, 255)),
        )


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


class WaterBeaker(VGroup):
    """Single-phase aqueous vessel for dissolution cartoons."""

    def __init__(
        self,
        *,
        width: float = 2.8,
        height: float = 2.6,
        fill_fraction: float = 0.72,
        label: str = "H₂O",
        color=BLUE,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        vessel = RoundedRectangle(
            width=width,
            height=height,
            corner_radius=0.1,
            color="#ECEFF1",
            stroke_width=3,
            fill_opacity=0.04,
        )
        spout = RoundedRectangle(
            width=0.32,
            height=0.5,
            corner_radius=0.05,
            color="#ECEFF1",
            stroke_width=2,
            fill_opacity=0.06,
        )
        spout.move_to(vessel.get_corner(UP + RIGHT) + LEFT * 0.05 + DOWN * 0.08)

        water_h = (height - 0.16) * float(np.clip(fill_fraction, 0.2, 0.95))
        water = RoundedRectangle(
            width=width - 0.18,
            height=water_h,
            corner_radius=0.08,
            color=color,
            fill_color=color,
            fill_opacity=0.4,
            stroke_width=0,
        )
        water.align_to(vessel, DOWN)
        water.shift(UP * 0.08)

        tag = Text(label, font_size=18, color="#90CAF9")
        tag.move_to(water.get_center())

        self.vessel = vessel
        self.water = water
        self.water_center = water.get_center()
        self.add(vessel, spout, water, tag)


def oh_cloud(n: int = 5, *, spread: float = 1.4) -> VGroup:
    """Cluster of OH⁻ glyphs."""
    ions = VGroup()
    for i in range(n):
        angle = 2 * np.pi * i / max(n, 1)
        ion = ion_glyph("OH⁻", color=BLUE, radius=0.28, font_size=16)
        ion.move_to(spread * np.array([np.cos(angle), np.sin(angle), 0.0]) * 0.55)
        ions.add(ion)
    return ions


class MixingBowl(VGroup):
    """Wide mixing bowl: cactus-powder paste (wet crumbs)."""

    def __init__(
        self,
        *,
        width: float = 2.6,
        height: float = 1.85,
        water_fraction: float = 0.42,
        powder_color: str = "#7A8F4E",
        powder_dark: str = "#5C6E3A",
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        # Bowl filled with cactus-powder tone (not bare grey)
        rim = RoundedRectangle(
            width=width,
            height=height,
            corner_radius=0.45,
            color="#A8B88A",
            stroke_width=3.5,
            fill_color=powder_color,
            fill_opacity=0.92,
        )
        water_h = (height - 0.2) * float(np.clip(water_fraction, 0.2, 0.7))
        water = RoundedRectangle(
            width=width - 0.28,
            height=water_h,
            corner_radius=0.22,
            color="#81C784",
            fill_color="#AED581",
            fill_opacity=0.35,
            stroke_width=0,
        )
        water.align_to(rim, DOWN).shift(UP * 0.12)

        powder = VGroup()
        rng = np.random.default_rng(17)
        for _ in range(42):
            d = Dot(
                radius=float(rng.uniform(0.04, 0.09)),
                color=powder_dark if rng.random() < 0.45 else "#C4A35A",
            )
            d.move_to(
                rim.get_center()
                + np.array(
                    [
                        float(rng.uniform(-(width - 0.55) * 0.4, (width - 0.55) * 0.4)),
                        float(rng.uniform(-(height - 0.5) * 0.35, (height - 0.5) * 0.38)),
                        0.0,
                    ]
                )
            )
            powder.add(d)

        tag = Text("wet crumbs", font_size=16, color="#C5E1A5")
        tag.next_to(rim, DOWN, buff=0.12)

        self.rim = rim
        self.water = water
        self.powder = powder
        self.water_center = water.get_center()
        self.add(rim, water, powder, tag)


class MagnifyCallout(VGroup):
    """Circular magnified inset (default: aqueous blue field)."""

    def __init__(
        self,
        *,
        radius: float = 1.35,
        color: str = "#E3F2FD",
        fill_color: str = "#1565C0",
        fill_opacity: float = 0.88,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        from manim import Circle

        lens = Circle(
            radius=radius,
            color=color,
            stroke_width=3.5,
            fill_color=fill_color,
            fill_opacity=fill_opacity,
        )
        rim = Circle(radius=radius + 0.06, color="#90CAF9", stroke_width=2)
        self.lens = lens
        self.radius = radius
        self.content = VGroup()
        self.leader = None
        self.add(rim, lens, self.content)

    @property
    def center_point(self):
        return self.lens.get_center()

    def link_to(self, source_point, *, color: str = "#90A4AE"):
        """Dashed leader from ``source_point`` to the lens edge."""
        from manim import DashedLine

        if self.leader is not None:
            self.remove(self.leader)
        start = np.array(source_point, dtype=float)
        end = np.array(self.lens.get_left(), dtype=float)
        self.leader = DashedLine(start, end, color=color, stroke_width=2, dash_length=0.1)
        self.add(self.leader)
        return self.leader

    def set_content(self, *mobs) -> None:
        self.content.submobjects = []
        for m in mobs:
            self.content.add(m)
        if len(self.content) > 0:
            self.content.move_to(self.lens.get_center())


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
        x_pka = axes.c2p(pKa, 0)
        y_pka = axes.c2p(pKa, solubility(pKa))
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
        self._meter_follow = None

    def set_marker_ph(self, pH: float) -> None:
        """Snap marker to ``pH`` on the solubility curve."""
        pH = float(np.clip(pH, self.pH_min, self.pH_max))
        self.marker.move_to(self.axes.c2p(pH, self._S(pH)))

    def follow_meter(self, meter) -> None:
        """Keep the marker locked to ``meter``'s live pH (continuous sync)."""
        self.unfollow_meter()
        self._meter_follow = meter
        self.set_marker_ph(meter.current_ph())

        def _sync(mob):
            self.set_marker_ph(meter.current_ph())

        self.marker.add_updater(_sync)

    def unfollow_meter(self) -> None:
        self.marker.clear_updaters()
        self._meter_follow = None

    def marker_anim(self, pH: float, *, rate_func=None):
        """Move the chart marker to ``pH`` along the solubility curve.

        Prefer :meth:`follow_meter` + ``meter.rise_to`` so meter and chart
        stay continuous and simultaneous.
        """
        from manim import smooth as default_smooth

        pH = float(np.clip(pH, self.pH_min, self.pH_max))
        target = self.axes.c2p(pH, self._S(pH))
        rf = rate_func if rate_func is not None else default_smooth
        return self.marker.animate(rate_func=rf).move_to(target)
