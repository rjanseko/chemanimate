"""Manim wrappers around RDKit SVG drawings."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

from manim import SVGMobject

from chemanimate.drawing.rdkit_draw import step_to_svg, term_to_svg
from chemanimate.models.chemistry import Step, Term


class RdkitScheme(SVGMobject):
    """Load an RDKit SVG as a :class:`~manim.mobject.types.vectorized_mobject.VMobject`."""

    def __init__(self, svg: str, *, height: float = 2.4, **kwargs) -> None:
        handle, name = tempfile.mkstemp(suffix=".svg", prefix="chemanimate-")
        os.close(handle)
        path = Path(name)
        try:
            path.write_text(svg, encoding="latin-1")
            kwargs.setdefault("height", height)
            super().__init__(str(path), **kwargs)
        finally:
            path.unlink(missing_ok=True)


class RdkitMolecule(RdkitScheme):
    """One :class:`~chemanimate.models.chemistry.Term` drawn by RDKit."""

    def __init__(self, term: Term, *, height: float = 2.4, **kwargs) -> None:
        self.term = term
        super().__init__(term_to_svg(term), height=height, **kwargs)


class RdkitTransition(RdkitScheme):
    """One :class:`~chemanimate.models.chemistry.Step` as an RDKit reaction drawing."""

    def __init__(self, step: Step, *, height: float = 2.8, **kwargs) -> None:
        self.step = step
        super().__init__(step_to_svg(step), height=height, **kwargs)


__all__ = ["RdkitMolecule", "RdkitScheme", "RdkitTransition"]
