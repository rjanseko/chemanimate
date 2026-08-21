"""CIELO video — dual-pane layout with full species rendering.

Left: plain-English step list synced to the beat.
Right top (~78%): molecule / ion animations with names under each species.
Right bottom (~22%): chemical equation for the active beat.
"""

from __future__ import annotations

from manim import DOWN, Dot, FadeIn, FadeOut, LEFT, RIGHT, UP, ReplacementTransform, VGroup

from chemanimate.anim import dissociate_to_ions
from chemanimate.container import VesselRegion
from chemanimate.ionic import HydrogenBond, IonicContact, WaterMolecule
from chemanimate.solution import BiphasicLayers, MixingBowl, PHMeter, ion_glyph
from chemanimate.species import (
    calcium_hydroxide_chip,
    citric_acid,
    co2_bubble,
    dihydrogen_citrate,
    mescaline,
    mescalinium,
    reagent_chip,
)
from chemanimate.stage import DualPane, named_species
from chemanimate.textui import ChemEquation
from chemanimate.themes import style_from_theme
from chemanimate.video import Scene, SceneResult, Video, VideoScene

_CA = "#FF9800"
_OH = "#EF5350"
_WATER = "#4FC3F7"


def _style(font_size: int = 14):
    return style_from_theme(
        "jmol", font_size=font_size, show_carbons=False, show_hydrogens=False
    )


def _eq(*parts, font_size: int = 28) -> ChemEquation:
    return ChemEquation(*parts, font_size=font_size)


def _scene_wet_crumbs(scene, ctx: dict) -> SceneResult:
    style = _style(14)
    pane = DualPane(
        "Wet the cactus powder with water and picking lime",
        "Lime dissolves, releasing calcium and hydroxide into the water",
        "Hydroxide builds up and the mixture turns strongly basic",
        "Hydroxide takes a proton from mescalinium, freeing mescaline",
    )
    scene.play(FadeIn(pane), run_time=0.55)

    pane.steps.activate(scene, 0)
    bowl = MixingBowl(width=2.6, height=1.8)
    pane.fit_in_anim(bowl)
    scene.play(FadeIn(bowl), run_time=0.85)
    scene.wait(0.35)

    pane.steps.activate(scene, 1)
    scene.play(FadeOut(bowl), run_time=0.4)

    chip = calcium_hydroxide_chip(font_size=26, name="calcium hydroxide")
    water_rxn = ion_glyph(
        "H₂O", color=_WATER, radius=0.32, font_size=16, caption="water"
    )
    reactants = VGroup(chip, water_rxn).arrange(RIGHT, buff=0.7)
    pane.fit_in_anim(reactants)

    eq1 = _eq(
        ("solid", r"\mathrm{Ca(OH)_2(s)}"),
        ("plus", r"+"),
        ("h2o", r"\mathrm{H_2O}"),
        ("arrow", r"\longrightarrow"),
        ("ca", r"\mathrm{Ca}^{2+}"),
        ("plus2", r"+"),
        ("oh", r"2\,\mathrm{OH}^-"),
        font_size=26,
    )
    pane.place_equation(eq1)
    scene.play(FadeIn(reactants), run_time=0.6)
    scene.add(eq1)
    scene.wait(0.35)

    ca = ion_glyph("Ca²⁺", color=_CA, radius=0.34, font_size=18, caption="calcium")
    oh1 = ion_glyph("OH⁻", color=_OH, radius=0.28, font_size=15, caption="hydroxide")
    oh2 = ion_glyph("OH⁻", color=_OH, radius=0.28, font_size=15, caption="hydroxide")
    products = VGroup(ca, oh1, oh2).arrange(RIGHT, buff=0.55)
    products.move_to(pane.anim_center)

    scene.play(
        dissociate_to_ions(chip, ca, oh1, oh2, run_time=1.3),
        FadeOut(water_rxn),
        run_time=1.35,
    )
    products.arrange(RIGHT, buff=0.55)
    scene.play(products.animate.move_to(pane.anim_center), run_time=0.45)
    scene.wait(0.3)

    pane.steps.activate(scene, 2)
    meter = PHMeter(pH=7.0, threshold=9.5, pH_min=5.0, pH_max=13.0).scale(0.62)
    meter.next_to(products, LEFT, buff=0.5)
    combo = VGroup(meter, products)
    pane.fit_in_anim(combo)
    scene.play(FadeIn(meter), run_time=0.45)
    scene.play(meter.rise_to(11.0), run_time=2.4)
    scene.wait(0.25)

    pane.steps.activate(scene, 3)
    pane.clear_equation(scene)
    scene.play(FadeOut(combo), run_time=0.45)

    mesh = mescalinium(
        target_span=1.75, caption="mescalinium", caption_font_size=18, style=style
    )
    oh = ion_glyph("OH⁻", color=_OH, radius=0.28, font_size=15, caption="hydroxide")
    reactants2 = VGroup(mesh, oh).arrange(RIGHT, buff=0.65)
    pane.fit_in_anim(reactants2)

    eq2 = _eq(
        ("mesh", r"\mathrm{MesH}^{+}"),
        ("plus1", r"+"),
        ("oh", r"\mathrm{OH}^{-}"),
        ("arrow", r"\longrightarrow"),
        ("mes", r"\mathrm{Mes}"),
        ("plus2", r"+"),
        ("water", r"\mathrm{H_2O}"),
        font_size=28,
    )
    pane.place_equation(eq2)
    scene.play(FadeIn(reactants2), run_time=0.55)
    scene.add(eq2)
    scene.wait(0.3)

    mes = mescaline(
        target_span=1.75, caption="mescaline", caption_font_size=18, style=style
    )
    h2o = ion_glyph("H₂O", color=_WATER, radius=0.28, font_size=14, caption="water")
    products2 = VGroup(mes, h2o).arrange(RIGHT, buff=0.65)
    products2.move_to(pane.anim_center)

    scene.play(
        ReplacementTransform(mesh, mes),
        ReplacementTransform(oh, h2o),
        run_time=1.4,
    )
    scene.wait(0.55)

    return SceneResult(
        debris=[pane, products2, eq2],
        ctx={"style": style},
    )


def _scene_ea_pulls(scene, ctx: dict) -> SceneResult:
    style = ctx.get("style") or _style(14)
    pane = DualPane(
        "Freebase mescaline starts in the water layer",
        "Mescaline prefers ethyl acetate and climbs into it",
        "Protonated mescaline cannot follow — it stays in water",
    )
    scene.play(FadeIn(pane), run_time=0.5)
    pane.steps.activate(scene, 0)

    jar = BiphasicLayers(width=3.0, height=3.2, organic_fraction=0.48)
    pane.fit_in_anim(jar)
    scene.play(FadeIn(jar), run_time=0.6)

    def factory():
        return mescaline(
            target_span=1.05, caption="mescaline", caption_font_size=14, style=style
        )

    aq = VesselRegion(jar, "water", margin=0.18)
    spawn = Dot(jar.get_top() + UP * 0.15, radius=0.01, fill_opacity=0)
    batch, anim = aq.admit_from(spawn, factory, n=3, spawn_scale=0.55)
    scene.add(batch)
    eq_a = _eq(
        ("aq", r"\mathrm{Mes(aq)}"),
        ("arrow", r"\rightleftharpoons"),
        ("ea", r"\mathrm{Mes(EA)}"),
        font_size=30,
    )
    pane.place_equation(eq_a)
    scene.add(eq_a)
    scene.play(anim, run_time=1.3)
    scene.wait(0.25)

    pane.steps.activate(scene, 1)
    org = VesselRegion(jar, "organic", margin=0.18)
    scene.play(aq.transfer_to(org, path_arc=0.35, run_time=1.6), run_time=1.6)
    scene.wait(0.3)

    pane.steps.activate(scene, 2)
    pane.clear_equation(scene)
    mesh = mescalinium(
        target_span=1.25, caption="mescalinium", caption_font_size=16, style=style
    )
    mesh.move_to(jar.water.get_center())
    eq_b = _eq(
        ("aq", r"\mathrm{MesH}^{+}(\mathrm{aq})"),
        ("arrow", r"\nrightarrow"),
        ("ea", r"\mathrm{MesH}^{+}(\mathrm{EA})"),
        font_size=26,
    )
    pane.place_equation(eq_b)
    scene.add(eq_b)
    scene.play(FadeIn(mesh), run_time=0.5)
    toward = jar.organic.get_center()
    home = jar.water.get_center()
    scene.play(mesh.animate.move_to(0.55 * toward + 0.45 * home), run_time=0.65)
    scene.play(mesh.animate.move_to(home), run_time=0.55)
    scene.wait(0.35)
    scene.play(FadeOut(mesh), run_time=0.35)

    swarm = org.as_group()
    return SceneResult(
        debris=[pane, jar, batch, swarm, eq_b],
        ctx={"style": style},
    )


def _scene_citrate(scene, ctx: dict) -> SceneResult:
    style = ctx.get("style") or _style(14)
    pane = DualPane(
        "Mescaline meets citric acid in the extract",
        "The acid donates a proton and an ion pair forms",
        "Three water molecules lock into the crystal hydrate",
    )
    scene.play(FadeIn(pane), run_time=0.5)
    pane.steps.activate(scene, 0)

    mes = mescaline(
        target_span=1.7, caption="mescaline", caption_font_size=18, style=style
    )
    acid = citric_acid(
        target_span=1.55, caption="citric acid", caption_font_size=18, style=style
    )
    pair0 = VGroup(mes, acid).arrange(RIGHT, buff=0.75)
    pane.fit_in_anim(pair0)

    eq0 = _eq(
        ("mes", r"\mathrm{Mes}"),
        ("plus", r"+"),
        ("acid", r"\mathrm{H_3Cit}"),
        ("arrow", r"\longrightarrow"),
        ("mesh", r"\mathrm{MesH}^{+}"),
        ("plus2", r"+"),
        ("h2cit", r"\mathrm{H_2Cit}^{-}"),
        font_size=26,
    )
    pane.place_equation(eq0)
    scene.play(FadeIn(pair0), run_time=0.65)
    scene.add(eq0)
    scene.wait(0.3)

    pane.steps.activate(scene, 1)
    mesh = mescalinium(
        target_span=1.7, caption="mescalinium", caption_font_size=18, style=style
    )
    anion = dihydrogen_citrate(
        target_span=1.55,
        caption="dihydrogen citrate",
        caption_font_size=16,
        style=style,
    )
    mesh.move_to(mes.get_center())
    anion.move_to(acid.get_center())
    contact = IonicContact(mesh, anion, color="#81D4FA")
    scene.play(
        ReplacementTransform(mes, mesh),
        ReplacementTransform(acid, anion),
        FadeIn(contact),
        run_time=1.2,
    )
    scene.wait(0.35)

    pane.steps.activate(scene, 2)
    pane.clear_equation(scene)
    eq1 = _eq(
        ("two", r"2\,(\mathrm{MesH})\mathrm{H_2Cit}"),
        ("plus", r"+"),
        ("three", r"3\,\mathrm{H_2O}"),
        ("arrow", r"\longrightarrow"),
        ("prod", r"2\,(\mathrm{MesH})\mathrm{H_2Cit}\cdot 1.5\mathrm{H_2O}"),
        font_size=22,
    )
    pane.place_equation(eq1)
    scene.add(eq1)

    waters = VGroup(
        *[
            WaterMolecule(scale=0.34, caption="water", caption_font_size=14)
            for _ in range(3)
        ]
    )
    waters[0].move_to(pane.anim_center + UP * 1.55)
    waters[1].move_to(pane.anim_center + UP * 1.25 + LEFT * 1.2)
    waters[2].move_to(pane.anim_center + UP * 1.25 + RIGHT * 1.2)
    scene.play(FadeIn(waters), run_time=0.45)
    scene.play(
        waters[0].animate.move_to(pane.anim_center + UP * 0.85),
        waters[1].animate.move_to(pane.anim_center + UP * 0.45 + LEFT * 1.0),
        waters[2].animate.move_to(pane.anim_center + UP * 0.45 + RIGHT * 1.0),
        run_time=1.1,
    )
    bonds = VGroup(
        HydrogenBond(waters[0], mesh),
        HydrogenBond(waters[0], anion),
        HydrogenBond(waters[1], mesh),
        HydrogenBond(waters[2], anion),
    )
    scene.play(FadeIn(bonds), run_time=0.5)
    scene.wait(0.5)

    group = VGroup(mesh, anion, contact, waters, bonds)
    return SceneResult(debris=[pane, group, eq1], ctx={"style": style})


def _scene_reclaim(scene, ctx: dict) -> SceneResult:
    style = ctx.get("style") or _style(14)
    pane = DualPane(
        "Leftover citric acid keeps the extract acidic",
        "Washing soda neutralizes that leftover acid",
        "Carbon dioxide bubbles off as the solvent nears neutral",
    )
    scene.play(FadeIn(pane), run_time=0.5)
    pane.steps.activate(scene, 0)

    acid = citric_acid(
        target_span=1.5, caption="citric acid", caption_font_size=18, style=style
    )
    meter = PHMeter(pH=3.5, threshold=None, pH_min=2.0, pH_max=10.0).scale(0.55)
    row0 = VGroup(acid, meter).arrange(RIGHT, buff=0.75)
    pane.fit_in_anim(row0)
    scene.play(FadeIn(row0), run_time=0.65)
    scene.wait(0.3)

    pane.steps.activate(scene, 1)
    soda = reagent_chip(
        r"\mathrm{Na_2CO_3}",
        font_size=24,
        fill_color="#90A4AE",
        stroke_color="#CFD8DC",
        name="washing soda",
    )
    soda.next_to(acid, RIGHT, buff=0.6)
    eq = _eq(
        ("acid", r"2\,\mathrm{H_3Cit}"),
        ("plus1", r"+"),
        ("soda", r"3\,\mathrm{Na_2CO_3}"),
        ("arrow", r"\longrightarrow"),
        ("salt", r"2\,\mathrm{Na_3Cit}"),
        ("plus2", r"+"),
        ("co2", r"3\,\mathrm{CO_2}\uparrow"),
        ("plus3", r"+"),
        ("water", r"3\,\mathrm{H_2O}"),
        font_size=20,
    )
    pane.place_equation(eq)
    scene.add(eq)
    scene.play(FadeIn(soda), run_time=0.5)
    scene.wait(0.25)

    pane.steps.activate(scene, 2)
    bubbles = VGroup(
        *[
            named_species(co2_bubble(0.14), "carbon dioxide", font_size=14)
            for i in range(3)
        ]
    )
    for i, b in enumerate(bubbles):
        b.move_to(pane.anim_center + LEFT * 0.9 + RIGHT * 0.9 * i + UP * 0.15)

    citrate = reagent_chip(
        r"\mathrm{Na_3Cit}",
        font_size=18,
        fill_color="#B0BEC5",
        stroke_color="#ECEFF1",
        name="sodium citrate",
    )
    water_g = ion_glyph("H₂O", color=_WATER, radius=0.24, font_size=12, caption="water")
    products = VGroup(citrate, water_g).arrange(RIGHT, buff=0.55)
    products.move_to(pane.anim_center + DOWN * 0.55)

    scene.play(
        FadeOut(acid),
        FadeOut(soda),
        FadeIn(bubbles),
        FadeIn(products),
        meter.rise_to(7.0),
        run_time=1.5,
    )
    scene.play(*[b.animate.shift(UP * 1.1) for b in bubbles], run_time=1.1)
    scene.play(FadeOut(bubbles), run_time=0.4)
    scene.wait(0.4)

    return SceneResult(
        debris=[pane, meter, products, eq],
        ctx={"style": style},
    )


class CieloVideo(VideoScene):
    """CIELO citrate path with dual-pane storytelling."""

    video = Video(
        title="CIELO",
        capture_focus=False,
        focus_factory=None,
        scenes=[
            Scene("Wet crumbs & lime basing", _scene_wet_crumbs, text_heavy=True),
            Scene("Ethyl acetate pulls", _scene_ea_pulls, text_heavy=True),
            Scene("Citrate crystallization", _scene_citrate, text_heavy=True),
            Scene("Reclaim ethyl acetate", _scene_reclaim, text_heavy=True),
        ],
    )


# Legacy Manim / import name
CieloProgram = CieloVideo
