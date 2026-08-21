"""Sugiyama-style layered layout for a process DAG (pure Python, no graphviz).

Three passes: longest-path layer assignment, barycentre sweeps to reduce
crossings within each layer, then priority packing to pull every node toward
its neighbours' mean slot while keeping a minimum gap. Coordinates come back in
*slot* units; the Manim layer scales them by measured node sizes.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from chemanimate.process.model import Edge


def assign_layers(nodes: Sequence[str], edges: Iterable[Edge]) -> dict[str, int]:
    """Longest-path layering; raises when the graph has a cycle."""
    parents: dict[str, list[str]] = {n: [] for n in nodes}
    for edge in edges:
        if edge.src in parents and edge.dst in parents:
            parents[edge.dst].append(edge.src)

    layer: dict[str, int] = {}
    pending = list(nodes)
    while pending:
        progressed = False
        for node in list(pending):
            if all(p in layer for p in parents[node]):
                depths = [layer[p] for p in parents[node]]
                layer[node] = 1 + max(depths) if depths else 0
                pending.remove(node)
                progressed = True
        if not progressed:
            raise ValueError(f"Cyclic graph; cannot layer {sorted(pending)}")
    return layer


def _layer_lists(layer: dict[str, int], nodes: Sequence[str]) -> list[list[str]]:
    span = max(layer.values(), default=-1) + 1
    order: list[list[str]] = [[] for _ in range(span)]
    for node in nodes:
        order[layer[node]].append(node)
    return order


def crossings(order: Sequence[Sequence[str]], edges: Iterable[Edge]) -> int:
    """Edge crossings between adjacent layers (long edges are ignored)."""
    index = {n: i for row in order for i, n in enumerate(row)}
    layer = {n: d for d, row in enumerate(order) for n in row}
    short = [
        (index[e.src], index[e.dst])
        for e in edges
        if e.src in layer and e.dst in layer and layer[e.dst] - layer[e.src] == 1
    ]
    total = 0
    for i, (a1, b1) in enumerate(short):
        for a2, b2 in short[i + 1 :]:
            if (a1 - a2) * (b1 - b2) < 0:
                total += 1
    return total


def order_layers(
    layer: dict[str, int],
    edges: Iterable[Edge],
    nodes: Sequence[str],
    *,
    sweeps: int = 4,
) -> list[list[str]]:
    """Barycentre sweeps down and up; keeps the ordering with fewest crossings."""
    edges = tuple(edges)
    parents: dict[str, list[str]] = {n: [] for n in nodes}
    children: dict[str, list[str]] = {n: [] for n in nodes}
    for edge in edges:
        if edge.src in parents and edge.dst in parents:
            parents[edge.dst].append(edge.src)
            children[edge.src].append(edge.dst)

    order = _layer_lists(layer, nodes)
    best, best_cost = [row[:] for row in order], crossings(order, edges)

    def barycentre(node: str, neighbours: dict[str, list[str]], pos: dict[str, int]) -> float:
        marks = [pos[n] for n in neighbours[node] if n in pos]
        return sum(marks) / len(marks) if marks else float(pos.get(node, 0))

    for sweep in range(sweeps):
        downward = sweep % 2 == 0
        rows = range(1, len(order)) if downward else range(len(order) - 2, -1, -1)
        for row in rows:
            pos = {n: i for r in order for i, n in enumerate(r)}
            side = parents if downward else children
            order[row].sort(key=lambda n: (barycentre(n, side, pos), n))
        cost = crossings(order, edges)
        if cost < best_cost:
            best, best_cost = [row[:] for row in order], cost
    return best


def assign_slots(
    order: Sequence[Sequence[str]],
    edges: Iterable[Edge],
    *,
    min_gap: float = 1.0,
    iterations: int = 4,
) -> dict[str, float]:
    """Slot x per node: neighbour mean, packed to ``min_gap``, globally centred."""
    edges = tuple(edges)
    parents: dict[str, list[str]] = {}
    children: dict[str, list[str]] = {}
    for row in order:
        for node in row:
            parents.setdefault(node, [])
            children.setdefault(node, [])
    for edge in edges:
        if edge.src in parents and edge.dst in parents:
            parents[edge.dst].append(edge.src)
            children[edge.src].append(edge.dst)

    slot: dict[str, float] = {}
    for row in order:
        for i, node in enumerate(row):
            slot[node] = (i - (len(row) - 1) / 2) * min_gap

    def pack(row: Sequence[str], desired: dict[str, float]) -> None:
        if not row:
            return
        xs = [desired[n] for n in row]
        for i in range(1, len(xs)):
            xs[i] = max(xs[i], xs[i - 1] + min_gap)
        shift = sum(desired[n] for n in row) / len(row) - sum(xs) / len(xs)
        for node, x in zip(row, xs):
            slot[node] = x + shift

    for step in range(iterations):
        downward = step % 2 == 0
        rows = range(len(order)) if downward else range(len(order) - 1, -1, -1)
        for row_index in rows:
            row = order[row_index]
            side = parents if downward else children
            desired = {}
            for node in row:
                marks = [slot[n] for n in side[node] if n in slot]
                desired[node] = sum(marks) / len(marks) if marks else slot[node]
            pack(row, desired)

    if slot:
        lo, hi = min(slot.values()), max(slot.values())
        centre = (lo + hi) / 2
        for node in slot:
            slot[node] -= centre
    return slot


@dataclass(frozen=True)
class Placement:
    """Layered layout result in slot units."""

    layer: dict[str, int]
    order: tuple[tuple[str, ...], ...]
    slot: dict[str, float]

    @property
    def depth(self) -> int:
        return len(self.order)

    @property
    def width(self) -> float:
        if not self.slot:
            return 0.0
        return max(self.slot.values()) - min(self.slot.values())

    def index(self, key: str) -> int:
        return self.order[self.layer[key]].index(key)

    def span(self, edge: Edge) -> int:
        return self.layer[edge.dst] - self.layer[edge.src]


def place(
    nodes: Sequence[str],
    edges: Iterable[Edge],
    *,
    sweeps: int = 4,
    min_gap: float = 1.0,
) -> Placement:
    """Layer, order and slot every node in one call."""
    edges = tuple(edges)
    layer = assign_layers(nodes, edges)
    order = order_layers(layer, edges, nodes, sweeps=sweeps)
    slot = assign_slots(order, edges, min_gap=min_gap)
    return Placement(
        layer=layer,
        order=tuple(tuple(row) for row in order),
        slot=slot,
    )
