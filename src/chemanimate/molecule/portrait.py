"""Pretty-print cards: rendered molecule + systemic name + formula."""

from __future__ import annotations

from manim import DOWN, MathTex, Text, VGroup

from chemanimate.molecule.render import Molecule
from chemanimate.molecule.atom_style import style_from_theme


class MoleculePortrait(VGroup):
    """Compact identity card for a molecule.

    Layout (top → bottom)::

        [ structure ]
        systemic / IUPAC name
        chemical formula (MathTex)
    """

    def __init__(
        self,
        molecule: Molecule,
        *,
        name: str,
        formula: str,
        name_font_size: int = 22,
        formula_font_size: int = 32,
        name_color: str = "#E3E0D7",
        formula_color: str = "#CAE982",
        buff: float = 0.28,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        self.molecule = molecule
        if getattr(molecule, "caption_mobject", None) is not None:
            molecule.remove(molecule.caption_mobject)
            molecule.caption_mobject = None

        self.name_mob = Text(name, font_size=name_font_size, color=name_color)
        self.formula_mob = MathTex(formula, font_size=formula_font_size, color=formula_color)

        stack = VGroup(molecule, self.name_mob, self.formula_mob).arrange(
            DOWN, buff=buff
        )
        self.add(stack)

    def hide_labels(self) -> MoleculePortrait:
        """Park name/formula invisible for a staged snap-in."""
        self.name_mob.set_opacity(0)
        self.formula_mob.set_opacity(0)
        return self

    def snap_name(self) -> None:
        """IUPAC / systemic name appears fully formed (no Write)."""
        self.name_mob.set_opacity(1)

    def snap_formula(self) -> None:
        """Formula appears fully formed (no Write)."""
        self.formula_mob.set_opacity(1)

    def reveal_labels(self, scene, *, hold: float = 0.45) -> None:
        """Name snaps immediately, brief pause, then formula snaps."""
        self.snap_name()
        if hold > 0:
            scene.wait(hold)
        self.snap_formula()

    @staticmethod
    def from_smiles(
        smiles: str,
        *,
        name: str,
        formula: str,
        target_span: float = 3.2,
        theme: str = "wombat256",
        show_carbons: bool = False,
        show_hydrogens: bool = False,
        font_size: int = 18,
        bond_stroke_width: float = 2.5,
        **kwargs,
    ) -> MoleculePortrait:
        style = style_from_theme(
            theme,
            show_carbons=show_carbons,
            show_hydrogens=show_hydrogens,
            font_size=font_size,
            bond_stroke_width=bond_stroke_width,
        )
        mol = Molecule(
            smiles,
            style=style,
            target_span=target_span,
            show_charges=True,
            caption=None,
        )
        return MoleculePortrait(mol, name=name, formula=formula, **kwargs)


def pretty_molecule(
    molecule: Molecule | None = None,
    *,
    name: str,
    formula: str,
    smiles: str | None = None,
    theme: str = "wombat256",
    target_span: float = 3.2,
    show_carbons: bool = False,
    show_hydrogens: bool = False,
    font_size: int = 18,
    bond_stroke_width: float = 2.5,
    **kwargs,
) -> MoleculePortrait:
    """Factory: skeletal wombat style matching lattice / salt drawings."""
    if molecule is None:
        if not smiles:
            raise ValueError("pretty_molecule needs molecule= or smiles=")
        return MoleculePortrait.from_smiles(
            smiles,
            name=name,
            formula=formula,
            theme=theme,
            target_span=target_span,
            show_carbons=show_carbons,
            show_hydrogens=show_hydrogens,
            font_size=font_size,
            bond_stroke_width=bond_stroke_width,
            **kwargs,
        )
    return MoleculePortrait(molecule, name=name, formula=formula, **kwargs)
