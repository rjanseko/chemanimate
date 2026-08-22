"""Manim mobjects for a :class:`~chemanimate.process.model.Process`.

:class:`ProcessNode` is one card — title, chemical equation, optional
Henderson–Hasselbalch / Ksp annotation, metadata badges and an optional
RDKit 2D structure. :class:`ProcessGraph` lays the cards out with
:mod:`chemanimate.process.layered` and connects them with bezier
:class:`FlowConnector` edges that bow around the node columns.

Colors come from an :class:`~chemanimate.molecule.atom_style.AtomStyle`, so themes carry
through (``style_from_theme("wombat256")``).
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from manim import (
    DOWN,
    Dot,
    LEFT,
    MathTex,
    RIGHT,
    Restore,
    RoundedRectangle,
    ShowPassingFlash,
    TipableVMobject,
    UP,
    VGroup,
)

from chemanimate.stage.anim import lagged_map
from chemanimate.process.chemtex import ChemTex, chem_tex_template
from chemanimate.process.layered import place
from chemanimate.process.model import BufferNote, Edge, Process, Step
from chemanimate.stage import wrapped_text
from chemanimate.molecule.atom_style import AtomStyle
from chemanimate.molecule.themes import style_from_theme

CARD_FILL = "#161C22"
CARD_BACK = "#0E1319"


@dataclass(frozen=True)
class GraphPalette:
    """Flowchart colors derived from an :class:`AtomStyle`."""

    accent: dict[str, str]
    default_accent: str
    title: str
    equation: str
    note: str
    edge: str
    edge_label: str
    active: str
    card_fill: str = CARD_FILL
    badge_fill: str = CARD_BACK

    def accent_for(self, kind: str) -> str:
        return self.accent.get(kind, self.default_accent)


def palette_from_style(style: AtomStyle) -> GraphPalette:
    """Map element/charge colors onto node accents and edges."""
    return GraphPalette(
        accent={
            "dissolution": style.color_for("O"),
            "equilibrium": style.color_for("Ca"),
            "acid_base": style.color_for("N"),
            "precipitation": style.negative_charge_color,
            "partition": style.color_for("S"),
        },
        default_accent=style.color_for("C"),
        title=style.color_for("H"),
        equation=style.color_for("H"),
        note=style.color_for("C"),
        edge=style.bond_color,
        edge_label=style.positive_charge_color,
        active=style.positive_charge_color,
    )


def rounded_path(route, radius: float = 0.45) -> list[tuple[np.ndarray, ...]]:
    """Cubic segments along a polyline with rounded corners.

    Every control point stays between a corner and its two cut-back points, so
    unlike a smooth spline the curve never overshoots past a corner — which is
    what keeps routed edges out of the cards they pass.
    """
    segments: list[tuple[np.ndarray, ...]] = []

    def straight(start, end):
        delta = end - start
        segments.append((start, start + delta / 3, start + 2 * delta / 3, end))

    cursor = route[0]
    for before, corner, after in zip(route, route[1:], route[2:]):
        incoming, outgoing = corner - before, after - corner
        len_in = float(np.linalg.norm(incoming))
        len_out = float(np.linalg.norm(outgoing))
        if len_in < 1e-9 or len_out < 1e-9:
            continue
        unit_in, unit_out = incoming / len_in, outgoing / len_out
        cut = min(radius, len_in / 2, len_out / 2)
        entry, exit_ = corner - unit_in * cut, corner + unit_out * cut
        straight(cursor, entry)
        segments.append(
            (entry, corner - unit_in * cut * 0.45, corner + unit_out * cut * 0.45, exit_)
        )
        cursor = exit_
    straight(cursor, route[-1])
    return segments


class FlowConnector(TipableVMobject):
    """Arrow-tipped edge path (``CubicBezier`` itself is not tipable).

    Four points are read as one cubic bezier — precise exit/entry tangents for
    a short hop between neighbouring layers. Any other count is a polyline
    routed with :func:`rounded_path`.
    """

    def __init__(
        self,
        points,
        *,
        tip_length: float = 0.18,
        tip_width: float = 0.16,
        corner_radius: float = 0.45,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        route = [np.array(p, dtype=float) for p in points]
        if len(route) == 4:
            self.start_new_path(route[0])
            self.add_cubic_bezier_curve_to(*route[1:])
        else:
            segments = rounded_path(route, corner_radius)
            self.start_new_path(segments[0][0])
            for segment in segments:
                self.add_cubic_bezier_curve_to(*segment[1:])
        self.add_tip(tip_length=tip_length, tip_width=tip_width)


def common_eq_font(
    steps,
    inner_width: float,
    *,
    tex: ChemTex | None = None,
    template=None,
    font_size: int = 38,
) -> int:
    """Font size at which every equation in ``steps`` fits ``inner_width``.

    Cards look uniform only if they all shrink by the factor the widest
    equation needs, so measure once up front and share the result.
    """
    tex = tex or ChemTex()
    template = template if template is not None else chem_tex_template()
    widest = 0.0
    for step in steps:
        probe = MathTex(tex.equation(step), font_size=font_size, tex_template=template)
        widest = max(widest, float(probe.width))
    if widest <= inner_width or widest <= 0:
        return font_size
    return max(int(font_size * inner_width / widest), 8)


def badge(
    tex: str,
    *,
    template,
    color: str,
    fill: str = CARD_BACK,
    font_size: int = 15,
    pad: tuple[float, float] = (0.2, 0.13),
) -> VGroup:
    """Small rounded metadata chip (pH, phase, temperature, pKa)."""
    label = MathTex(tex, font_size=font_size, color=color, tex_template=template)
    chip = RoundedRectangle(
        width=label.width + pad[0],
        height=label.height + pad[1],
        corner_radius=0.07,
        color=color,
        fill_color=fill,
        fill_opacity=0.9,
        stroke_width=1.2,
        stroke_opacity=0.65,
    )
    label.move_to(chip.get_center())
    group = VGroup(chip, label)
    group.chip = chip
    group.label = label
    return group


class ProcessNode(VGroup):
    """One step rendered as a card.

    Parameters
    ----------
    step:
        The modelled step.
    index:
        1-based position in topological order, drawn in the corner badge.
    show_structure:
        Draw the principal product with :class:`~chemanimate.molecule.Molecule`.
    """

    def __init__(
        self,
        step: Step,
        *,
        tex: ChemTex | None = None,
        template=None,
        palette: GraphPalette | None = None,
        style: AtomStyle | None = None,
        width: float = 10.4,
        index: int | None = None,
        show_note: bool = True,
        show_badges: bool = True,
        show_structure: bool = False,
        structure_span: float = 1.5,
        title_font_size: int = 24,
        eq_font_size: int = 38,
        note_font_size: int = 24,
        badge_font_size: int = 20,
        pad: float = 0.24,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        self.step = step
        self.tex = tex or ChemTex()
        self.palette = palette or palette_from_style(style or style_from_theme())
        template = template if template is not None else chem_tex_template()
        accent = self.palette.accent_for(step.kind)
        inner = width - 2 * pad

        rows = VGroup()
        heading = wrapped_text(
            step.title,
            max_width=inner - (0.5 if index is not None else 0.0),
            font_size=title_font_size,
            color=self.palette.title,
        )
        if index is not None:
            tag = badge(
                str(index),
                template=template,
                color=accent,
                font_size=title_font_size,
                pad=(0.22, 0.14),
            )
            header = VGroup(tag, heading).arrange(RIGHT, buff=0.16, aligned_edge=UP)
        else:
            header = heading
        rows.add(header)

        if show_structure and step.products:
            from chemanimate.molecule import Molecule

            principal = step.products[0].reagent
            smiles = principal.structure_smiles or principal.components[0].smiles
            self.structure = Molecule(
                smiles,
                style=style or style_from_theme(font_size=14, bond_stroke_width=2.0),
                target_span=min(structure_span, inner),
                caption=None,
            )
            rows.add(self.structure)
        else:
            self.structure = None

        self.equation = MathTex(
            self.tex.equation(step),
            font_size=eq_font_size,
            color=self.palette.equation,
            tex_template=template,
        )
        _fit_width(self.equation, inner)
        rows.add(self.equation)

        self.note = None
        if show_note and step.note is not None:
            self.note = MathTex(
                self.tex.note(step.note),
                font_size=note_font_size,
                color=self.palette.note,
                tex_template=template,
            )

        self.badges = VGroup()
        if show_badges:
            for chip_tex, color in self._badge_specs(accent):
                self.badges.add(
                    badge(
                        chip_tex,
                        template=template,
                        color=color,
                        font_size=badge_font_size,
                    )
                )
            if len(self.badges):
                self.badges.arrange(RIGHT, buff=0.14)

        # Relation and chips share the footer row so the card stays short.
        parts = [m for m in (self.note, self.badges) if m is not None and len(m) > 0]
        footer = VGroup(*parts)
        if len(footer):
            footer.arrange(RIGHT, buff=0.45)
            _fit_width(footer, inner)
            # A narrow card shrinks its equation hard; keep the footer under it
            # so the annotation never outshouts the chemistry.
            ceiling = self.equation.height * 1.35
            if footer.height > ceiling:
                footer.scale(ceiling / footer.height)
            rows.add(footer)
        self.footer = footer

        body = rows.arrange(DOWN, buff=0.16)
        self.card = RoundedRectangle(
            width=width,
            height=body.height + 2 * pad,
            corner_radius=0.14,
            color=accent,
            fill_color=self.palette.card_fill,
            fill_opacity=0.95,
            stroke_width=2.4,
        )
        body.move_to(self.card.get_center())
        self.accent = accent
        self.body = body
        self.add(self.card, body)

    def _badge_specs(self, accent: str) -> list[tuple[str, str]]:
        step = self.step
        specs: list[tuple[str, str]] = []
        if step.ph is not None:
            specs.append((self.tex.ph(step.ph), self.palette.active))
        if step.pka is not None:
            label = step.note.label if isinstance(step.note, BufferNote) else "a"
            specs.append((self.tex.pka(step.pka, label=label), accent))
        if step.products:
            product = step.products[0]
            phase = product.phase or product.reagent.phase
            # Only a condensed principal product is worth a chip; the aqueous
            # phase is already spelled out in the equation.
            if phase in ("s", "l"):
                specs.append((rf"(\mathrm{{{phase}}})", self.palette.note))
        if step.temperature_c is not None:
            specs.append((self.tex.temperature(step.temperature_c), self.palette.note))
        return specs

    def halo(self, *, buff: float = 0.09) -> RoundedRectangle:
        """A hidden ring around the card, revealed to mark the active step."""
        ring = RoundedRectangle(
            width=self.card.width + 2 * buff,
            height=self.card.height + 2 * buff,
            corner_radius=self.card.corner_radius + buff,
            color=self.palette.active,
            fill_opacity=0.0,
            stroke_width=5.0,
        )
        ring.move_to(self.card.get_center())
        ring.set_stroke(opacity=0.0)
        return ring

    def set_active(self, active: bool, *, dim: float = 0.3) -> None:
        self.set_opacity(1.0 if active else dim)

    def dim_anim(self, opacity: float = 0.3):
        return self.animate.set_opacity(opacity)

    def undim_anim(self):
        return self.animate.set_opacity(1.0)


class ProcessGraph(VGroup):
    """A process laid out as a layered tree/DAG of :class:`ProcessNode` cards.

    Parameters
    ----------
    orientation:
        ``"vertical"`` stacks layers top→bottom, ``"horizontal"`` left→right.
    fit:
        ``(width, height)`` box the finished graph is scaled into.
    """

    def __init__(
        self,
        process: Process,
        *,
        orientation: str = "vertical",
        style: AtomStyle | None = None,
        palette: GraphPalette | None = None,
        tex: ChemTex | None = None,
        node_width: float = 11.0,
        gap: tuple[float, float] = (0.8, 0.82),
        eq_font_size: int = 38,
        edge_labels: bool = True,
        show_notes: bool = True,
        show_structures: bool = False,
        fit: tuple[float, float] | None = (13.7, 6.3),
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        if orientation not in ("vertical", "horizontal"):
            raise ValueError("orientation must be 'vertical' or 'horizontal'")
        self.process = process
        self.orientation = orientation
        self.style = style or style_from_theme()
        self.palette = palette or palette_from_style(self.style)
        self.tex = tex or ChemTex()
        self.template = chem_tex_template()
        self.placement = place(process.keys, process.edges)

        order = {key: i for i, key in enumerate(process.topological_order)}
        eq_font_size = common_eq_font(
            process,
            node_width - 0.55,
            tex=self.tex,
            template=self.template,
            font_size=eq_font_size,
        )
        self.nodes: dict[str, ProcessNode] = {}
        for key in process.keys:
            self.nodes[key] = ProcessNode(
                process.step(key),
                tex=self.tex,
                template=self.template,
                palette=self.palette,
                style=self.style,
                width=node_width,
                eq_font_size=eq_font_size,
                index=order[key] + 1,
                show_note=show_notes,
                show_structure=show_structures,
            )

        self._position(node_width, gap)
        self.node_group = VGroup(*(self.nodes[k] for k in process.keys))
        self.halos = {k: self.nodes[k].halo() for k in process.keys}
        self.halo_group = VGroup(*(self.halos[k] for k in process.keys))
        self.edges: dict[tuple[str, str], VGroup] = {}
        self.edge_group = VGroup()
        self._connect(edge_labels=edge_labels)
        self.add(self.edge_group, self.node_group, self.halo_group)
        if fit is not None:
            self.fit_into(*fit)

    # ------------------------------------------------------------------
    # Geometry
    # ------------------------------------------------------------------

    def _position(self, node_width: float, gap: tuple[float, float]) -> None:
        placement = self.placement
        across_gap, along_gap = gap
        self._lane_offset = along_gap / 2
        self._extent = (0.0, 0.0)
        rows = placement.order
        sizes = [
            max((self.nodes[k].card.height for k in row), default=0.0) for row in rows
        ]
        widths = [
            max((self.nodes[k].card.width for k in row), default=0.0) for row in rows
        ]

        offsets: list[float] = [0.0]
        for i in range(1, len(rows)):
            if self.orientation == "vertical":
                step = sizes[i - 1] / 2 + along_gap + sizes[i] / 2
            else:
                step = widths[i - 1] / 2 + along_gap + widths[i] / 2
            offsets.append(offsets[-1] + step)

        for layer, row in enumerate(rows):
            for key in row:
                slot = placement.slot[key]
                if self.orientation == "vertical":
                    point = [slot * (node_width + across_gap), -offsets[layer], 0.0]
                else:
                    pitch = max(sizes) + across_gap
                    point = [offsets[layer], -slot * pitch, 0.0]
                self.nodes[key].move_to(point)

        cards = [n.card for n in self.nodes.values()]
        if self.orientation == "vertical":
            self._extent = (
                min(float(c.get_left()[0]) for c in cards),
                max(float(c.get_right()[0]) for c in cards),
            )
        else:
            self._extent = (
                min(float(c.get_bottom()[1]) for c in cards),
                max(float(c.get_top()[1]) for c in cards),
            )

    def _side(self, edge: Edge) -> np.ndarray:
        """Which way a multi-layer edge bows: away from the layout centre."""
        outward = self.placement.slot[edge.src] >= 0
        if self.orientation == "vertical":
            return RIGHT if outward else LEFT
        return DOWN if outward else UP

    def _connect(self, *, edge_labels: bool) -> None:
        long_edges: dict[tuple[float, ...], int] = {}
        for edge in sorted(self.process.edges, key=lambda e: self.placement.span(e)):
            span = self.placement.span(edge)
            src, dst = self.nodes[edge.src].card, self.nodes[edge.dst].card
            if span <= 1:
                points = self._short_route(src, dst)
                stroke, opacity = 3.0, 1.0
            else:
                side = self._side(edge)
                key = tuple(float(v) for v in side)
                rank = long_edges.get(key, 0)
                long_edges[key] = rank + 1
                points = self._long_route(edge, side, rank)
                stroke, opacity = 2.0, 0.55
            connector = FlowConnector(
                points,
                color=self.palette.edge,
                stroke_width=stroke,
                stroke_opacity=opacity,
                tip_length=0.2,
                tip_width=0.18,
            )
            group = VGroup(connector)
            group.connector = connector
            group.edge = edge
            if edge_labels and edge.species:
                label = MathTex(
                    r"\;".join(
                        self.tex.species(self.process.reagents[key], phase=False)
                        for key in edge.species
                    ),
                    font_size=26,
                    color=self.palette.edge_label,
                    tex_template=self.template,
                )
                label.move_to(self._label_point(connector, label))
                label.set_opacity(min(1.0, opacity + 0.4))
                group.add(label)
                group.label = label
            self.edges[(edge.src, edge.dst)] = group
            self.edge_group.add(group)

    def _label_point(self, connector, label) -> np.ndarray:
        """Park a species label beside the curve's midpoint.

        The offset is horizontal only (vertical for a horizontal graph) so a
        label can never drift out of the inter-layer gap and onto a card.
        """
        mid = connector.point_from_proportion(0.5)
        if self.orientation == "vertical":
            reach = 0.14 + label.width / 2
            return mid + RIGHT * reach * (1.0 if mid[0] >= 0 else -1.0)
        reach = 0.12 + label.height / 2
        return mid + UP * reach * (1.0 if mid[1] >= 0 else -1.0)

    def _short_route(self, src, dst) -> list[np.ndarray]:
        """Leave and enter on the facing edges, biased toward the other card."""
        if self.orientation == "vertical":
            start = np.array(
                [_toward(dst, src, 0), src.get_bottom()[1], 0.0], dtype=float
            )
            end = np.array([_toward(src, dst, 0), dst.get_top()[1], 0.0], dtype=float)
            reach = max(abs(start[1] - end[1]) * 0.55, 0.22)
            return [start, start + DOWN * reach, end + UP * reach, end]
        start = np.array([src.get_right()[0], _toward(dst, src, 1), 0.0], dtype=float)
        end = np.array([dst.get_left()[0], _toward(src, dst, 1), 0.0], dtype=float)
        reach = max(abs(start[0] - end[0]) * 0.55, 0.22)
        return [start, start + RIGHT * reach, end + LEFT * reach, end]

    def _long_route(self, edge: Edge, side, rank: int) -> list[np.ndarray]:
        """Run multi-layer edges down a lane outside every card.

        Each such edge gets its own lane (``rank``) beyond the widest card, so
        lanes never cut through the columns. A same-side target is entered on
        its outer edge; a target on the opposite side is reached by traversing
        the empty gap above its layer and dropping into its top edge.
        """
        src, dst = self.nodes[edge.src].card, self.nodes[edge.dst].card
        bow = 0.55 + 0.4 * rank
        outward = side[0] > 0 if self.orientation == "vertical" else side[1] < 0
        same_side = (self.placement.slot[edge.dst] >= 0) == outward
        lo, hi = self._extent
        channel = (hi + bow) if outward else (lo - bow)

        if self.orientation == "vertical":
            start = src.get_right() if outward else src.get_left()
            if same_side:
                end = dst.get_right() if outward else dst.get_left()
                return [
                    start,
                    np.array([channel, start[1], 0.0]),
                    np.array([channel, (start[1] + end[1]) / 2, 0.0]),
                    np.array([channel, end[1], 0.0]),
                    end,
                ]
            lane = dst.get_top()[1] + self._lane_offset
            entry = dst.get_top() + side * dst.width * 0.28
            return [
                start,
                np.array([channel, start[1], 0.0]),
                np.array([channel, lane, 0.0]),
                np.array([(channel + entry[0]) / 2, lane, 0.0]),
                np.array([entry[0], lane, 0.0]),
                np.array([entry[0], entry[1], 0.0]),
            ]

        start = src.get_bottom() if outward else src.get_top()
        if same_side:
            end = dst.get_bottom() if outward else dst.get_top()
            return [
                start,
                np.array([start[0], channel, 0.0]),
                np.array([(start[0] + end[0]) / 2, channel, 0.0]),
                np.array([end[0], channel, 0.0]),
                end,
            ]
        lane = dst.get_left()[0] - self._lane_offset
        entry = dst.get_left() + side * dst.height * 0.28
        return [
            start,
            np.array([start[0], channel, 0.0]),
            np.array([lane, channel, 0.0]),
            np.array([lane, (channel + entry[1]) / 2, 0.0]),
            np.array([lane, entry[1], 0.0]),
            np.array([entry[0], entry[1], 0.0]),
        ]

    def fit_into(self, width: float, height: float) -> ProcessGraph:
        """Scale the graph into a ``width × height`` box and centre it."""
        if self.width > width > 0:
            self.scale(width / self.width)
        if self.height > height > 0:
            self.scale(height / self.height)
        self.move_to([0.0, 0.0, 0.0])
        return self

    # ------------------------------------------------------------------
    # Access
    # ------------------------------------------------------------------

    def node(self, key: str) -> ProcessNode:
        return self.nodes[key]

    def edge(self, src: str, dst: str) -> VGroup:
        return self.edges[(src, dst)]

    def layer(self, index: int) -> VGroup:
        return VGroup(*(self.nodes[k] for k in self.placement.order[index]))

    def edges_into(self, key: str) -> VGroup:
        return VGroup(*(g for (_, dst), g in self.edges.items() if dst == key))

    # ------------------------------------------------------------------
    # Animation
    # ------------------------------------------------------------------

    def reveal_by_layer(
        self,
        scene,
        *,
        run_time: float = 0.9,
        lag_ratio: float = 0.25,
        wait: float = 0.25,
    ) -> None:
        """Grow each layer in topological order, with its incoming edges.

        The whole graph is added up front (hidden) so cards keep drawing over
        edges; each layer is then restored to its saved state.
        """
        scene.add(self)
        for node in self.nodes.values():
            node.save_state()
            node.set_opacity(0.0).scale(0.94)
        for group in self.edge_group:
            group.save_state()
            group.set_opacity(0.0)

        for index, row in enumerate(self.placement.order):
            revealed = [self.nodes[k] for k in row]
            revealed += [group for k in row for group in self.edges_into(k)]
            scene.play(
                lagged_map(Restore, revealed, lag_ratio=lag_ratio),
                run_time=run_time,
            )
            if wait:
                scene.wait(wait)

    def focus(self, key: str, *, dim: float = 0.28):
        """Brighten ``key`` with its halo and dim every other node."""
        anims = [
            self.nodes[key].undim_anim(),
            self.halos[key].animate.set_stroke(opacity=1.0),
        ]
        for other, node in self.nodes.items():
            if other == key:
                continue
            anims.append(node.dim_anim(dim))
            anims.append(self.halos[other].animate.set_stroke(opacity=0.0))
        return anims

    def unfocus(self):
        anims = [node.undim_anim() for node in self.nodes.values()]
        anims += [halo.animate.set_stroke(opacity=0.0) for halo in self.halos.values()]
        return anims

    def flow(self, src: str, dst: str, *, run_time: float = 0.8, width: float = 0.5):
        """Send a light pulse along the edge ``src → dst``."""
        group = self.edges[(src, dst)]
        trail = group.connector.copy().set_stroke(
            color=self.palette.active, width=7, opacity=1.0
        )
        trail.pop_tips()
        return ShowPassingFlash(trail, time_width=width, run_time=run_time)

    def trace(self, scene, *keys: str, run_time: float = 0.7, hold: float = 0.35) -> None:
        """Walk a path: focus each node, pulsing the edge that led into it."""
        if not keys:
            keys = self.process.path_to(self.process.leaves()[-1])
        for i, key in enumerate(keys):
            anims = list(self.focus(key))
            if i and (keys[i - 1], key) in self.edges:
                anims.append(self.flow(keys[i - 1], key, run_time=run_time))
            scene.play(*anims, run_time=run_time)
            if hold:
                scene.wait(hold)

    def travellers(self, key: str, *, radius: float = 0.07) -> VGroup:
        """Dots parked on every edge leaving ``key`` (species handoff cue)."""
        dots = VGroup()
        for (src, _), group in self.edges.items():
            if src != key:
                continue
            dot = Dot(radius=radius, color=self.palette.active)
            dot.move_to(group.connector.get_start())
            dots.add(dot)
        return dots


def _fit_width(mobject, width: float) -> None:
    if mobject.width > width > 0.05:
        mobject.scale(width / mobject.width)


def _toward(target, source, axis: int) -> float:
    """Anchor coordinate on ``source``'s edge, pulled toward ``target``."""
    margin = 0.5
    lo = source.get_center()[axis] - source.length_over_dim(axis) / 2 + margin
    hi = source.get_center()[axis] + source.length_over_dim(axis) / 2 - margin
    return float(np.clip(target.get_center()[axis], min(lo, hi), max(lo, hi)))
