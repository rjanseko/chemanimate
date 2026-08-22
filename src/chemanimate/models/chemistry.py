"""Chemistry records, reagents, SMARTS derivation, and mhchem notation.

Atom/Bond helpers feed :class:`~chemanimate.models.molecule.Molecule`.
:class:`Reagent` is a multiset of RDKit components, so ions, salts and
fractional hydrates (``1.5 H2O``) all describe one bench-level species.
Reaction networks consume these models. mhchem string helpers are headless;
:class:`ChemicalEquation` and :func:`chemistry_label` load Manim on first use.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from rdkit import Chem
from rdkit.Chem import AllChem, Descriptors, rdChemReactions, rdMolDescriptors

PHASES = ("s", "l", "g", "aq")
BALANCE_TOL = 1e-6


@dataclass(frozen=True)
class Atom:
    index: int
    symbol: str
    position: np.ndarray  # shape (3,)
    formal_charge: int = 0


@dataclass(frozen=True)
class Bond:
    begin: int
    end: int
    order: float  # 1, 1.5 (aromatic), 2, 3, …


def mol_from_smiles(smiles: str, *, add_hs: bool = False) -> Chem.Mol:
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise ValueError(f"Invalid SMILES: {smiles!r}")
    if add_hs:
        mol = Chem.AddHs(mol)
    return mol


def ensure_2d_coords(mol: Chem.Mol) -> Chem.Mol:
    """Return a copy with 2D coordinates present."""
    mol = Chem.Mol(mol)
    if mol.GetNumConformers() == 0:
        AllChem.Compute2DCoords(mol)
    return mol


def ensure_3d_coords(mol: Chem.Mol, *, seed: int = 0xC0FFEE) -> Chem.Mol:
    """Embed a 3D conformer (adds H implicitly via RDKit embed)."""
    mol = Chem.Mol(mol)
    mol_h = Chem.AddHs(mol)
    params = AllChem.ETKDGv3()
    params.randomSeed = seed
    status = AllChem.EmbedMolecule(mol_h, params)
    if status != 0:
        raise RuntimeError("RDKit failed to embed a 3D conformer")
    AllChem.MMFFOptimizeMolecule(mol_h, maxIters=200)
    return mol_h


def extract_atoms(mol: Chem.Mol, conf_id: int = -1) -> list[Atom]:
    conf = mol.GetConformer(conf_id)
    atoms: list[Atom] = []
    for atom in mol.GetAtoms():
        pos = conf.GetAtomPosition(atom.GetIdx())
        atoms.append(
            Atom(
                index=atom.GetIdx(),
                symbol=atom.GetSymbol(),
                position=np.array([pos.x, pos.y, pos.z], dtype=float),
                formal_charge=int(atom.GetFormalCharge()),
            )
        )
    return atoms


def extract_bonds(mol: Chem.Mol) -> list[Bond]:
    bonds: list[Bond] = []
    for bond in mol.GetBonds():
        bonds.append(
            Bond(
                begin=bond.GetBeginAtomIdx(),
                end=bond.GetEndAtomIdx(),
                order=float(bond.GetBondTypeAsDouble()),
            )
        )
    return bonds


def center_and_scale(
    positions: np.ndarray,
    *,
    target_span: float = 5.0,
) -> np.ndarray:
    """Center at origin and scale so the largest XY span ≈ target_span."""
    if positions.size == 0:
        return positions
    centered = positions - positions.mean(axis=0)
    xy = centered[:, :2]
    span = float(np.ptp(xy, axis=0).max()) if xy.size else 0.0
    if span < 1e-9:
        return centered
    return centered * (target_span / span)


@dataclass(frozen=True)
class MolFacts:
    """Cached RDKit facts for one component SMILES."""

    canonical: str
    formula: str
    charge: int
    average_mass: float
    atoms: tuple[tuple[str, int], ...]


@lru_cache(maxsize=None)
def mol_facts(smiles: str) -> MolFacts:
    mol = mol_from_smiles(smiles)
    counts: dict[str, int] = {}
    for atom in mol.GetAtoms():
        counts[atom.GetSymbol()] = counts.get(atom.GetSymbol(), 0) + 1
        hydrogens = atom.GetTotalNumHs()
        if hydrogens:
            counts["H"] = counts.get("H", 0) + hydrogens
    return MolFacts(
        canonical=Chem.MolToSmiles(mol),
        formula=rdMolDescriptors.CalcMolFormula(mol),
        charge=int(Chem.GetFormalCharge(mol)),
        average_mass=float(Descriptors.MolWt(mol)),
        atoms=tuple(sorted(counts.items())),
    )


def hill_formula(counts: dict[str, float], charge: float = 0.0) -> str:
    """Hill-order formula with an RDKit-style charge suffix (``C6H5O7-3``).

    Carbon then hydrogen lead when carbon is present, otherwise everything is
    alphabetical. Fractional counts (hydrates) are kept as decimals.
    """

    def render(symbol: str) -> str:
        n = counts[symbol]
        if abs(n - 1.0) < BALANCE_TOL:
            return symbol
        return f"{symbol}{int(n) if float(n).is_integer() else f'{n:g}'}"

    if "C" in counts:
        order = [s for s in ("C", "H") if s in counts]
        order += sorted(s for s in counts if s not in ("C", "H"))
    else:
        order = sorted(counts)
    body = "".join(render(s) for s in order if counts[s])
    if abs(charge) < BALANCE_TOL:
        return body
    sign = "+" if charge > 0 else "-"
    magnitude = abs(charge)
    tail = sign if abs(magnitude - 1.0) < BALANCE_TOL else f"{sign}{magnitude:g}"
    return body + tail


@dataclass(frozen=True)
class Component:
    """One RDKit-parseable piece of a reagent, with a fractional count."""

    smiles: str
    count: float = 1.0

    @property
    def facts(self) -> MolFacts:
        return mol_facts(self.smiles)


@dataclass(frozen=True)
class Reagent:
    """A bench-level species: ion, molecule, salt, or hydrate."""

    key: str
    components: tuple[Component, ...]
    tex: str
    phase: str = "aq"
    structure_smiles: str | None = None

    @property
    def atom_counts(self) -> dict[str, float]:
        totals: dict[str, float] = {}
        for component in self.components:
            for symbol, n in component.facts.atoms:
                totals[symbol] = totals.get(symbol, 0.0) + n * component.count
        return totals

    @property
    def charge(self) -> float:
        return sum(c.facts.charge * c.count for c in self.components)

    @property
    def average_mass(self) -> float:
        return sum(c.facts.average_mass * c.count for c in self.components)

    @property
    def formula(self) -> str:
        """Empirical formula over all components (fractional hydrates included)."""
        return hill_formula(self.atom_counts, self.charge)

    @property
    def component_formulas(self) -> tuple[str, ...]:
        return tuple(c.facts.formula for c in self.components)

    @property
    def canonical_smiles(self) -> str:
        """Dot-joined canonical SMILES. Fractional components appear once."""
        parts: list[str] = []
        for component in self.components:
            count = component.count
            reps = int(count) if float(count).is_integer() else 1
            parts.extend([component.facts.canonical] * max(reps, 1))
        return ".".join(parts)


def reagent(
    key: str,
    smiles: str,
    *,
    tex: str,
    phase: str = "aq",
    hydrate: float = 0.0,
    structure: str | None = None,
) -> Reagent:
    """Build a :class:`Reagent` from dot-separated SMILES plus optional hydrate."""
    if phase not in PHASES:
        raise ValueError(f"Unknown phase {phase!r}; use one of {PHASES}")
    components = [Component(part) for part in smiles.split(".") if part]
    if not components:
        raise ValueError(f"Reagent {key!r} needs at least one SMILES component")
    for component in components:
        component.facts
    if hydrate:
        components.append(Component("O", float(hydrate)))
    return Reagent(
        key=key,
        components=tuple(components),
        tex=tex,
        phase=phase,
        structure_smiles=structure or components[0].smiles,
    )


@dataclass(frozen=True)
class Term:
    """A reagent with stoichiometry, optional phase override and state marker."""

    reagent: Reagent
    count: float = 1.0
    phase: str | None = None
    marker: str | None = None

    def as_tex(self, *, include_phase: bool = True) -> str:
        """mhchem fragment for this term (coefficient, formula, optional phase)."""
        coefficient = "" if abs(self.count - 1.0) < BALANCE_TOL else f"{self.count:g}"
        body = " ".join(part for part in (coefficient, self.reagent.tex) if part)
        phase = (self.phase or self.reagent.phase) if include_phase else None
        if phase:
            body += f" ({phase})"
        if self.marker:
            body += f" {self.marker}"
        return body


def format_terms(terms: tuple[Term, ...], *, include_phase: bool = True) -> str:
    """Join terms as an mhchem sum, e.g. ``2 H2O (l) + OH-``."""
    return " + ".join(term.as_tex(include_phase=include_phase) for term in terms)


def formula_to_tex(formula: str) -> str:
    """Wrap a chemical formula or equation body for mhchem."""
    return rf"\ce{{{formula}}}"


@lru_cache(maxsize=None)
def _apply_smarts(smarts: str, smiles: str) -> tuple[str, ...]:
    """Run a one-reactant reaction SMARTS; return unique canonical products."""
    rxn = rdChemReactions.ReactionFromSmarts(smarts)
    if rxn is None:
        raise ValueError(f"Invalid reaction SMARTS: {smarts!r}")
    mol = mol_from_smiles(smiles)
    products: set[str] = set()
    for group in rxn.RunReactants((mol,)):
        for product in group:
            try:
                Chem.SanitizeMol(product)
            except (Chem.AtomValenceException, Chem.KekulizeException, ValueError):
                continue
            products.add(Chem.MolToSmiles(product))
    return tuple(sorted(products))


def _substrate_smiles(reagent: Reagent) -> str:
    return reagent.structure_smiles or reagent.components[0].smiles


def _term_totals(terms: tuple[Term, ...]) -> tuple[dict[str, float], float]:
    """Aggregate atom counts and charge for stoichiometric terms."""
    atoms: dict[str, float] = {}
    charge = 0.0
    for term in terms:
        for symbol, count in term.reagent.atom_counts.items():
            atoms[symbol] = atoms.get(symbol, 0.0) + count * term.count
        charge += term.reagent.charge * term.count
    return atoms, charge


def derive(
    source: Reagent,
    smarts: str,
    *,
    key: str,
    tex: str,
    phase: str | None = None,
) -> Reagent:
    """Build a product reagent by running ``smarts`` on ``source``."""
    products = _apply_smarts(smarts, _substrate_smiles(source))
    if not products:
        raise ValueError(f"SMARTS {smarts!r} does not apply to {source.key!r}")
    if len(products) > 1:
        raise ValueError(
            f"SMARTS {smarts!r} on {source.key!r} is ambiguous: {products}"
        )
    return reagent(
        key=key,
        smiles=products[0],
        tex=tex,
        phase=phase or source.phase,
    )


_DRAWING = frozenset(
    {"ChemicalEquation", "chem_tex_template", "chemistry_label"}
)


def _install_drawing() -> None:
    from manim import (
        DOWN,
        FadeIn,
        Indicate,
        LaggedStart,
        MathTex,
        RIGHT,
        TexTemplate,
        VGroup,
    )

    from chemanimate.styles import PRESENTATION_PALETTE

    def chem_tex_template() -> TexTemplate:
        """Build the package's required mhchem-enabled Manim TeX template."""
        template = TexTemplate()
        template.add_to_preamble(r"\usepackage[version=4]{mhchem}")
        return template

    def chemistry_label(formula: str, **kwargs):
        """Create a Manim MathTex label with mhchem."""
        kwargs.setdefault("color", PRESENTATION_PALETTE.ink)
        return MathTex(
            formula_to_tex(formula),
            tex_template=chem_tex_template(),
            **kwargs,
        )

    class ChemicalEquation(VGroup):
        """A LaTeX equation split into named, highlightable parts."""

        def __init__(
            self,
            *parts: tuple[str, str],
            font_size: int = 44,
            color=PRESENTATION_PALETTE.ink,
            buff: float = 0.25,
            **kwargs,
        ) -> None:
            super().__init__(**kwargs)
            self._order: list[str] = []
            self._tex: dict[str, str] = {}
            self.parts: dict[str, MathTex] = {}
            self._base_color = color
            mobs = []
            for key, tex in parts:
                mob = MathTex(
                    tex,
                    font_size=font_size,
                    color=color,
                    tex_template=chem_tex_template(),
                )
                self.parts[key] = mob
                self._tex[key] = tex
                self._order.append(key)
                mobs.append(mob)
            self._row = VGroup(*mobs).arrange(RIGHT, buff=buff)
            self.add(self._row)

        def __getitem__(self, key: str) -> MathTex:
            return self.parts[key]

        def piece(self, *keys: str) -> VGroup:
            return VGroup(*(self.parts[k] for k in keys))

        def reset_colors(self) -> None:
            for mob in self.parts.values():
                mob.set_color(self._base_color)

        def flash_anims(self, *keys: str, color=PRESENTATION_PALETTE.active):
            return [self.parts[k].animate.set_color(color) for k in keys]

        def unflash_anims(self, *keys: str):
            return [self.parts[k].animate.set_color(self._base_color) for k in keys]

        def reveal_anims(self):
            """Instant full-glyph appearance for each fragment (no stroke Write)."""
            return [FadeIn(self.parts[k], run_time=0.05) for k in self._order]

        def reveal(self, *, lag: float = 0.0, run_time: float | None = None):
            """Show the equation as finished text.

            Default: whole row snaps in. If ``lag > 0``, fragments pop in sequence
            (pause between parts) — each fragment is still fully formed, never
            letter-stroked.
            """
            n = max(len(self._order), 1)
            if lag <= 0 or n == 1:
                return FadeIn(self, run_time=0.12 if run_time is None else run_time)
            rt = run_time if run_time is not None else max(0.2, lag * (n - 1) + 0.1)
            return LaggedStart(
                *self.reveal_anims(), lag_ratio=min(lag, 0.9), run_time=rt
            )

        def snap_on(self, scene) -> None:
            """Add the fully-formed equation with no animation."""
            scene.add(self)

        def pulse(
            self, *keys: str, color=PRESENTATION_PALETTE.active, scale: float = 1.15
        ):
            """Indicate named fragments (good paired with molecule Indicate)."""
            return [
                Indicate(self.parts[k], color=color, scale_factor=scale) for k in keys
            ]

        def to_edge_equation(self, *, buff: float | None = None):
            """Park the equation near the bottom with standard padding."""
            self.to_edge(DOWN, buff=0.88 if buff is None else buff)
            return self

    globals().update(
        {
            "ChemicalEquation": ChemicalEquation,
            "chem_tex_template": chem_tex_template,
            "chemistry_label": chemistry_label,
        }
    )


def __getattr__(name: str):
    if name not in _DRAWING:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    _install_drawing()
    return globals()[name]


def __dir__():
    return sorted(set(globals()) | _DRAWING)


__all__ = [
    "Atom",
    "Bond",
    "ChemicalEquation",
    "Reagent",
    "Term",
    "center_and_scale",
    "chem_tex_template",
    "chemistry_label",
    "derive",
    "ensure_2d_coords",
    "ensure_3d_coords",
    "extract_atoms",
    "extract_bonds",
    "format_terms",
    "formula_to_tex",
    "mol_from_smiles",
    "reagent",
]
