"""Citric salting + sesquihydrate lattice in ethyl acetate."""

from __future__ import annotations

from manim import (
    DOWN,
    Dot,
    FadeIn,
    FadeOut,
    Indicate,
    MathTex,
    ReplacementTransform,
    Scene,
    UP,
    VGroup,
)

from chemanimate.stage.anim import sync_blink, sync_unblink
from chemanimate.demos.mescaline import (
    MESCALINE_CITRATE_FORMULA,
    citric_acid,
    dihydrogen_citrate,
    mescaline,
    mescalinium,
)
from chemanimate.molecule.ionic import IonicContact, WaterMolecule
from chemanimate.stage import EQ_BOTTOM, STAGE_Y
from chemanimate.stage.textui import ChemEquation
from chemanimate.molecule.themes import style_from_theme


def citrate_salting(
    scene: Scene,
    *,
    origin=None,
    style=None,
    clear_equation: bool = True,
    eq_buff: float = 0.95,
) -> dict:
    """Mes + H₃Cit → MesH⁺ + H₂Cit⁻ (then salt formula)."""
    sty = style or style_from_theme(
        "jmol", font_size=15, show_carbons=False, show_hydrogens=False
    )
    center = origin if origin is not None else [0.0, 0.25, 0.0]

    mes = mescaline(target_span=1.9, caption="Mes", style=sty)
    acid = citric_acid(target_span=1.7, caption=r"H₃Cit", style=sty)
    mes.move_to([center[0] - 2.0, center[1], 0.0])
    acid.move_to([center[0] + 2.0, center[1], 0.0])

    eq_salt = ChemEquation(
        ("mes", r"\mathrm{Mes}"),
        ("plus1", r"+"),
        ("acid", r"\mathrm{H_3Cit}"),
        ("arrow", r"\longrightarrow"),
        ("product", r"(\mathrm{MesH})\mathrm{H_2Cit}"),
        font_size=32,
    )
    eq_ions = ChemEquation(
        ("mes", r"\mathrm{Mes}"),
        ("plus1", r"+"),
        ("acid", r"\mathrm{H_3Cit}"),
        ("arrow", r"\longrightarrow"),
        ("mesh", r"\mathrm{MesH}^{+}"),
        ("plus2", r"+"),
        ("h2cit", r"\mathrm{H_2Cit}^{-}"),
        font_size=30,
    )
    eq_salt.to_edge(DOWN, buff=eq_buff)
    eq_ions.to_edge(DOWN, buff=eq_buff)

    scene.play(FadeIn(mes), FadeIn(acid), run_time=0.75)
    eq_salt.snap_on(scene)
    scene.play(*sync_blink(eq_salt, "mes", target=mes, color="#3050F8"), run_time=0.65)
    scene.play(*sync_unblink(eq_salt, "mes"), run_time=0.2)
    scene.play(*sync_blink(eq_salt, "acid", target=acid, color="#EF5350"), run_time=0.65)
    scene.play(*sync_unblink(eq_salt, "acid"), run_time=0.2)

    mesh = mescalinium(target_span=1.9, caption=r"[MesH]⁺", style=sty)
    anion = dihydrogen_citrate(target_span=1.7, caption=r"H₂Cit⁻", style=sty)
    mesh.move_to([center[0] - 1.6, center[1], 0.0])
    anion.move_to([center[0] + 1.6, center[1], 0.0])
    contact = IonicContact(mesh, anion, color="#81D4FA")

    scene.play(
        ReplacementTransform(eq_salt, eq_ions),
        ReplacementTransform(mes, mesh),
        ReplacementTransform(acid, anion),
        FadeIn(contact),
        run_time=1.15,
    )
    mesh_charge = mesh.charged_atoms()
    scene.play(
        *sync_blink(
            eq_ions,
            "mesh",
            target=mesh_charge if len(mesh_charge) else mesh,
            color="#3050F8",
        ),
        run_time=0.7,
    )
    scene.play(*sync_unblink(eq_ions, "mesh"), run_time=0.2)
    scene.play(
        *sync_blink(eq_ions, "h2cit", target=anion, color="#EF5350"),
        run_time=0.7,
    )
    scene.play(*sync_unblink(eq_ions, "h2cit"), run_time=0.25)

    # Cloud / precipitate dots
    cloud = VGroup(
        *[
            Dot(radius=0.06, color="#ECEFF1").move_to(
                [center[0] + dx, center[1] + dy, 0.0]
            )
            for dx, dy in [
                (-0.4, 0.9),
                (0.2, 1.05),
                (0.7, 0.75),
                (-0.8, 0.55),
                (0.0, 1.25),
            ]
        ]
    )
    scene.play(FadeIn(cloud, lag_ratio=0.15), run_time=0.8)
    scene.wait(0.3)

    if clear_equation:
        scene.play(FadeOut(eq_ions, shift=DOWN * 0.1), run_time=0.35)
        eq_ions = None

    return {
        "mesh": mesh,
        "anion": anion,
        "contact": contact,
        "cloud": cloud,
        "equation": eq_ions,
    }


def sesquihydrate_crystallize(
    scene: Scene,
    *,
    mesh=None,
    anion=None,
    contact=None,
    cloud=None,
    style=None,
    clear_equation: bool = True,
    eq_buff: float | None = None,
) -> dict:
    """Show three full lattice waters around one ion pair (not a full crystal)."""
    from chemanimate.molecule.ionic import HydrogenBond

    sty = style or style_from_theme(
        "jmol", font_size=14, show_carbons=False, show_hydrogens=False
    )
    buff = EQ_BOTTOM if eq_buff is None else eq_buff

    # Stoichiometry: 2 formula units share 3 H₂O → show the three waters explicitly
    eq = ChemEquation(
        ("two", r"2\,(\mathrm{MesH})\mathrm{H_2Cit}"),
        ("plus", r"+"),
        ("three", r"3\,\mathrm{H_2O}"),
        ("arrow", r"\longrightarrow"),
        ("prod", r"2\,(\mathrm{MesH})\mathrm{H_2Cit}\cdot 1.5\mathrm{H_2O}"),
        font_size=26,
    )
    eq.to_edge(DOWN, buff=buff)
    eq.snap_on(scene)

    fades = [m for m in (mesh, anion, contact, cloud) if m is not None]
    if fades:
        scene.play(*[FadeOut(m) for m in fades], run_time=0.5)

    cat = mescalinium(target_span=1.85, caption=r"[MesH]⁺", style=sty)
    an = dihydrogen_citrate(target_span=1.65, caption=r"H₂Cit⁻", style=sty)
    cat.move_to([-1.7, STAGE_Y - 0.15, 0.0])
    an.move_to([1.7, STAGE_Y - 0.15, 0.0])
    bond = IonicContact(cat, an, color="#81D4FA")

    waters = VGroup(*[WaterMolecule(scale=0.34) for _ in range(3)])
    waters[0].move_to([0.0, STAGE_Y + 1.55, 0.0])
    waters[1].move_to([-1.05, STAGE_Y + 1.15, 0.0])
    waters[2].move_to([1.05, STAGE_Y + 1.15, 0.0])

    scene.play(FadeIn(cat), FadeIn(an), FadeIn(bond), run_time=0.55)
    scene.play(FadeIn(waters), run_time=0.45)
    scene.play(
        waters[0].animate.move_to([0.0, STAGE_Y + 0.85, 0.0]),
        waters[1].animate.move_to([-0.85, STAGE_Y + 0.55, 0.0]),
        waters[2].animate.move_to([0.85, STAGE_Y + 0.55, 0.0]),
        *sync_blink(eq, "three", target=waters, color="#4FC3F7"),
        run_time=1.15,
    )
    scene.play(*sync_unblink(eq, "three"), run_time=0.25)

    hbonds = VGroup(
        HydrogenBond(waters[0], cat),
        HydrogenBond(waters[0], an),
        HydrogenBond(waters[1], cat),
        HydrogenBond(waters[2], an),
    )
    formula = MathTex(
        r"3\,\mathrm{H_2O}\ \text{per}\ 2\ \text{formula units}",
        font_size=28,
        color="#4FC3F7",
    )
    formula.next_to(VGroup(cat, an, waters), UP, buff=0.28)

    scene.play(FadeIn(hbonds), FadeIn(formula), run_time=0.55)
    scene.play(
        Indicate(waters, color="#4FC3F7", scale_factor=1.08),
        *sync_blink(eq, "prod", color="#4FC3F7"),
        run_time=0.8,
    )
    scene.play(*sync_unblink(eq, "prod"), run_time=0.25)
    scene.wait(0.35)

    group = VGroup(cat, an, bond, waters, hbonds, formula)
    if clear_equation:
        scene.play(FadeOut(eq, shift=DOWN * 0.1), run_time=0.35)
        eq = None

    return {
        "pair": group,
        "waters": waters,
        "formula": formula,
        "equation": eq,
        "product_label": MESCALINE_CITRATE_FORMULA,
    }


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
