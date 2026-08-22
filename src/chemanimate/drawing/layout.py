"""Headless node placement for reaction-network graphs.

Manim-free: layouts return coordinates, not mobjects. Used by
:class:`~chemanimate.drawing.network.ReactionNetworkMobject`.
"""

from __future__ import annotations

import math
from collections import deque
from collections.abc import Sequence

import numpy as np


def circular_layout(
    keys: tuple[str, ...],
    *,
    radius: tuple[float, float] = (5.0, 2.25),
    start_angle: float = math.pi,
) -> dict[str, np.ndarray]:
    """Deterministic elliptical layout, stable in declaration order."""
    count = max(len(keys), 1)
    rx, ry = radius
    return {
        key: np.array(
            [
                rx * math.cos(start_angle - 2 * math.pi * index / count),
                ry * math.sin(start_angle - 2 * math.pi * index / count),
                0.0,
            ]
        )
        for index, key in enumerate(keys)
    }


def _process_ranks(
    keys: tuple[str, ...],
    edges: Sequence[tuple[str, str]],
) -> dict[str, int]:
    """Longest-path ranks on the DAG left after dropping cycle-closing edges."""
    if not keys:
        return {}
    declared = {key: index for index, key in enumerate(keys)}
    adjacency: dict[str, list[str]] = {key: [] for key in keys}
    indegree = {key: 0 for key in keys}
    for source, target in edges:
        if source == target or source not in declared or target not in declared:
            continue
        adjacency[source].append(target)
        indegree[target] += 1

    white, gray, black = 0, 1, 2
    color = {key: white for key in keys}
    dag: dict[str, list[str]] = {key: [] for key in keys}

    def walk(node: str) -> None:
        color[node] = gray
        for nxt in sorted(adjacency[node], key=declared.__getitem__):
            if color[nxt] == gray:
                continue
            dag[node].append(nxt)
            if color[nxt] == white:
                walk(nxt)
        color[node] = black

    starts = [key for key in keys if indegree[key] == 0] or [keys[0]]
    for start in starts:
        if color[start] == white:
            walk(start)
    for key in keys:
        if color[key] == white:
            walk(key)

    remaining = {key: 0 for key in keys}
    for dests in dag.values():
        for target in dests:
            remaining[target] += 1
    rank = {key: 0 for key in keys}
    queue = deque(key for key in keys if remaining[key] == 0)
    while queue:
        node = queue.popleft()
        for nxt in dag[node]:
            rank[nxt] = max(rank[nxt], rank[node] + 1)
            remaining[nxt] -= 1
            if remaining[nxt] == 0:
                queue.append(nxt)
    return rank


def _wrap_columns(count: int) -> int:
    if count <= 3:
        return max(count, 1)
    if count == 4:
        return 2
    return min(count, max(3, round(math.sqrt(count * 1.6))))


def process_layout(
    keys: tuple[str, ...],
    edges: Sequence[tuple[str, str]] = (),
    *,
    spacing: tuple[float, float] = (3.8, 2.45),
    wrap: int | None = None,
) -> dict[str, np.ndarray]:
    """Place states as a process: ranks run left to right, chains wrap in a snake.

    Cycle-closing edges are ignored for ranking so a basing network reads as
    acidic → … → oil instead of sitting on an ellipse. Layers with parallel
    states stay in columns. A linear chain wraps so the graph stays compact.
    """
    if not keys:
        return {}
    dx, dy = spacing
    rank = _process_ranks(keys, edges)
    declared = {key: index for index, key in enumerate(keys)}
    layers: dict[int, list[str]] = {}
    for key in keys:
        layers.setdefault(rank[key], []).append(key)
    for layer in layers.values():
        layer.sort(key=declared.__getitem__)
    occupancy = max(len(layer) for layer in layers.values())
    positions: dict[str, np.ndarray] = {}
    if occupancy == 1:
        ordered = sorted(keys, key=lambda key: (rank[key], declared[key]))
        columns = wrap if wrap is not None else _wrap_columns(len(ordered))
        columns = max(columns, 1)
        for index, key in enumerate(ordered):
            row, column = divmod(index, columns)
            if row % 2:
                column = columns - 1 - (index % columns)
            positions[key] = np.array([column * dx, -row * dy, 0.0])
    else:
        for layer_rank, layer in layers.items():
            offset = (len(layer) - 1) / 2
            for index, key in enumerate(layer):
                positions[key] = np.array(
                    [layer_rank * dx, (offset - index) * dy, 0.0]
                )
    points = np.stack(list(positions.values()))
    center = points.mean(axis=0)
    center[2] = 0.0
    return {key: point - center for key, point in positions.items()}


__all__ = ["circular_layout", "process_layout"]
