"""Dial-in: citric salting + sesquihydrate."""

from __future__ import annotations

from manim import Scene

from chemanimate.blocks.citrate_salt import citrate_salting, sesquihydrate_crystallize


class CitrateSaltDemo(Scene):
    """Mes + H₃Cit → salt → (MesH)H₂Cit·1.5H₂O."""

    def construct(self) -> None:
        salt = citrate_salting(self, clear_equation=True)
        sesquihydrate_crystallize(
            self,
            mesh=salt.get("mesh"),
            anion=salt.get("anion"),
            contact=salt.get("contact"),
            cloud=salt.get("cloud"),
            clear_equation=True,
        )
        self.wait(0.6)
