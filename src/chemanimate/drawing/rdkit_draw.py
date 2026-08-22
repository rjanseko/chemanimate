"""RDKit 2D drawings for terms and steps. Manim-free.

``MolDraw2DSVG`` / ``DrawReaction`` produce a static scheme. They do not
expose per-atom mobjects, so dock motion and mapped morphs stay on
:class:`~chemanimate.drawing.molecule.Molecule`.
"""

from __future__ import annotations

from rdkit import Chem
from rdkit.Chem import rdChemReactions
from rdkit.Chem.Draw import rdMolDraw2D

from chemanimate.models.chemistry import Step, Term, ensure_2d_coords, mol_from_term
from chemanimate.drawing.styles import ELEMENT_COLOR, PALETTE


def _colour(hexcolor: str, alpha: float = 1.0) -> tuple[float, float, float, float]:
    digits = hexcolor.lstrip("#")
    red, green, blue = (int(digits[index : index + 2], 16) / 255.0 for index in (0, 2, 4))
    return (red, green, blue, alpha)


def _atom_palette() -> dict[int, tuple[float, float, float, float]]:
    table = Chem.GetPeriodicTable()
    return {
        table.GetAtomicNumber(symbol): _colour(hexcolor)
        for symbol, hexcolor in ELEMENT_COLOR.items()
    }


def apply_draw_options(opts) -> None:
    """Dark-canvas atom colors, ink bonds, no opaque background rect."""
    opts.clearBackground = False
    opts.bondLineWidth = 2.2
    opts.singleColourBonds = True
    opts.singleColourWedgeBonds = True
    opts.explicitMethyl = False
    opts.addAtomIndices = False
    opts.padding = 0.08
    opts.minFontSize = 10
    opts.maxFontSize = 18
    opts.setSymbolColour(_colour(PALETTE.ink))
    opts.setAnnotationColour(_colour(PALETTE.ink))
    opts.setLegendColour(_colour(PALETTE.ink))
    opts.updateAtomPalette(_atom_palette())


def _prepared(term: Term):
    return rdMolDraw2D.PrepareMolForDrawing(ensure_2d_coords(mol_from_term(term)))


def reaction_from_step(step: Step):
    """Build a :class:`~rdkit.Chem.rdChemReactions.ChemicalReaction` from term mols.

    SMARTS templates draw generic query atoms. Actual ``mol_from_term`` mols
    keep mescaline, lime, and salt fragments looking like themselves.
    """
    reaction = rdChemReactions.ChemicalReaction()
    for term in step.reactants:
        reaction.AddReactantTemplate(_prepared(term))
    for term in step.products:
        reaction.AddProductTemplate(_prepared(term))
    return reaction


def term_to_svg(
    term: Term,
    *,
    width: int = 480,
    height: int = 360,
    legend: str | None = None,
) -> str:
    """SVG for one formula unit."""
    drawer = rdMolDraw2D.MolDraw2DSVG(width, height)
    apply_draw_options(drawer.drawOptions())
    if legend:
        drawer.DrawMolecule(_prepared(term), legend=legend)
    else:
        drawer.DrawMolecule(_prepared(term))
    drawer.FinishDrawing()
    return drawer.GetDrawingText()


def step_to_svg(step: Step, *, width: int = 1400, height: int = 380) -> str:
    """SVG reaction scheme: reactants, plus signs, arrow, products."""
    drawer = rdMolDraw2D.MolDraw2DSVG(width, height)
    apply_draw_options(drawer.drawOptions())
    drawer.DrawReaction(reaction_from_step(step))
    drawer.FinishDrawing()
    return drawer.GetDrawingText()


__all__ = [
    "apply_draw_options",
    "reaction_from_step",
    "step_to_svg",
    "term_to_svg",
]
