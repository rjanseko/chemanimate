"""Chemistry records, reaction steps, SMARTS transforms, and mhchem notation.

Atom/Bond helpers feed the drawable :class:`~chemanimate.models.molecule.Molecule`.
A :class:`Term` is one formula unit in a mixture or equation. A :class:`Step`
is what happens: mapped atoms, bond and atom changes, optional electron flow.
mhchem string helpers are headless; equation drawing loads Manim on first use.
"""

from __future__ import annotations

from dataclasses import KW_ONLY, dataclass, replace
from functools import lru_cache

import numpy as np
from rdkit import Chem
from rdkit.Chem import AllChem, Descriptors, rdChemReactions, rdMolDescriptors

PHASES = ("s", "l", "g", "aq")
ROLES = (
    "substrate",
    "reagent",
    "catalyst",
    "solvent",
    "leaving_group",
    "spectator",
)
STEP_KINDS = ("elementary", "net", "phase", "association", "dissolution")
BOND_ACTIONS = ("form", "break", "change")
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
class StructureFacts:
    """Cached RDKit facts for one SMILES graph."""

    canonical: str
    formula: str
    charge: int
    average_mass: float
    atoms: tuple[tuple[str, int], ...]


@lru_cache(maxsize=None)
def structure_facts(smiles: str) -> StructureFacts:
    mol = mol_from_smiles(smiles)
    counts: dict[str, int] = {}
    for atom in mol.GetAtoms():
        counts[atom.GetSymbol()] = counts.get(atom.GetSymbol(), 0) + 1
        hydrogens = atom.GetTotalNumHs()
        if hydrogens:
            counts["H"] = counts.get("H", 0) + hydrogens
    return StructureFacts(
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


def _require_phase(phase: str) -> str:
    if phase not in PHASES:
        raise ValueError(f"Unknown phase {phase!r}; use one of {PHASES}")
    return phase


def _require_role(role: str | None) -> str | None:
    if role is not None and role not in ROLES:
        raise ValueError(f"Unknown role {role!r}; use one of {ROLES}")
    return role


def _unit_parts(smiles: str, hydrate: float = 0.0) -> tuple[tuple[str, float], ...]:
    parts = [(piece, 1.0) for piece in smiles.split(".") if piece]
    if hydrate:
        parts.append(("O", float(hydrate)))
    return tuple(parts)


def _int_prop(atom: Chem.Atom, name: str) -> int | None:
    if not atom.HasProp(name):
        return None
    return int(atom.GetIntProp(name))


@dataclass(frozen=True)
class Term:
    """A formula unit as it appears in a mixture or equation."""

    key: str
    smiles: str
    _: KW_ONLY
    tex: str
    count: float = 1.0
    phase: str = "aq"
    role: str | None = None
    marker: str | None = None
    hydrate: float = 0.0
    graph: str | None = None

    def __post_init__(self) -> None:
        _require_phase(self.phase)
        _require_role(self.role)
        parts = _unit_parts(self.smiles, self.hydrate)
        if not parts:
            raise ValueError(f"Term {self.key!r} needs at least one SMILES part")
        for smiles, _count in parts:
            structure_facts(smiles)

    def _parts(self) -> tuple[tuple[str, float], ...]:
        return _unit_parts(self.smiles, self.hydrate)

    def _totals(self) -> tuple[dict[str, float], float, float]:
        atoms: dict[str, float] = {}
        charge = 0.0
        mass = 0.0
        for smiles, count in self._parts():
            facts = structure_facts(smiles)
            for symbol, n in facts.atoms:
                atoms[symbol] = atoms.get(symbol, 0.0) + n * count
            charge += facts.charge * count
            mass += facts.average_mass * count
        return atoms, charge, mass

    @property
    def atom_counts(self) -> dict[str, float]:
        return self._totals()[0]

    @property
    def charge(self) -> float:
        return self._totals()[1]

    @property
    def average_mass(self) -> float:
        return self._totals()[2]

    @property
    def formula(self) -> str:
        return hill_formula(self.atom_counts, self.charge)

    @property
    def part_formulas(self) -> tuple[str, ...]:
        return tuple(structure_facts(smiles).formula for smiles, _count in self._parts())

    @property
    def canonical_smiles(self) -> str:
        pieces: list[str] = []
        for smiles, count in self._parts():
            reps = int(count) if float(count).is_integer() else 1
            pieces.extend([structure_facts(smiles).canonical] * max(reps, 1))
        return ".".join(pieces)

    @property
    def structure_smiles(self) -> str:
        return self.graph or self._parts()[0][0]

    def scaled(self, count: float | None = None) -> tuple[dict[str, float], float]:
        """Atom counts and charge multiplied by a stoichiometric coefficient."""
        n = self.count if count is None else count
        atoms = {symbol: value * n for symbol, value in self.atom_counts.items()}
        return atoms, self.charge * n

    def as_role(self, role: str) -> Term:
        return replace(self, role=_require_role(role))

    def marked(self, marker: str) -> Term:
        return replace(self, marker=marker)

    def __mul__(self, count: float) -> Term:
        if not isinstance(count, (int, float)):
            return NotImplemented
        return replace(self, count=float(count))

    def __rmul__(self, count: float) -> Term:
        return self.__mul__(count)

    def as_tex(self, *, include_phase: bool = True) -> str:
        """mhchem fragment (coefficient, formula, optional phase)."""
        coefficient = "" if abs(self.count - 1.0) < BALANCE_TOL else f"{self.count:g}"
        body = " ".join(part for part in (coefficient, self.tex) if part)
        if include_phase and self.phase:
            body += f" ({self.phase})"
        if self.marker:
            body += f" {self.marker}"
        return body


def format_terms(terms: tuple[Term, ...], *, include_phase: bool = True) -> str:
    """Join terms as an mhchem sum, e.g. ``2 H2O (l) + OH-``."""
    return " + ".join(term.as_tex(include_phase=include_phase) for term in terms)


def formula_to_tex(formula: str) -> str:
    """Wrap a chemical formula or equation body for mhchem."""
    return rf"\ce{{{formula}}}"


def _term_totals(terms: tuple[Term, ...]) -> tuple[dict[str, float], float]:
    """Aggregate atom counts and charge for stoichiometric terms."""
    atoms: dict[str, float] = {}
    charge = 0.0
    for term in terms:
        part_atoms, part_charge = term.scaled()
        for symbol, n in part_atoms.items():
            atoms[symbol] = atoms.get(symbol, 0.0) + n
        charge += part_charge
    return atoms, charge


@dataclass(frozen=True)
class AtomMap:
    """One atom traced from a reactant graph into a product graph."""

    reactant_index: int
    product_index: int
    symbol: str
    map_number: int | None = None


@dataclass(frozen=True)
class AtomChange:
    """Charge or hydrogen-count change on a mapped atom."""

    atom: int
    charge_from: int
    charge_to: int
    hydrogens_from: int
    hydrogens_to: int
    map_number: int | None = None


@dataclass(frozen=True)
class BondChange:
    """A bond that forms, breaks, or changes order. Atom indices are reactant indices."""

    action: str
    begin: int
    end: int
    order_from: float
    order_to: float

    def __post_init__(self) -> None:
        if self.action not in BOND_ACTIONS:
            raise ValueError(f"Unknown bond action {self.action!r}; use one of {BOND_ACTIONS}")


@dataclass(frozen=True)
class ElectronPush:
    """Curved-arrow electron flow. A 1-tuple is an atom; a 2-tuple is a bond."""

    source: tuple[int, ...]
    target: tuple[int, ...]
    electrons: int = 2

    def __post_init__(self) -> None:
        if not self.source or not self.target:
            raise ValueError("ElectronPush needs a source and a target")
        if self.electrons not in (1, 2):
            raise ValueError("ElectronPush.electrons must be 1 or 2")


@dataclass(frozen=True)
class Conditions:
    """Structured reaction conditions. ``note`` is the mhchem arrow caption."""

    note: str | None = None
    solvent: str | None = None
    temperature: str | None = None
    catalyst: str | None = None
    light: bool = False


@dataclass(frozen=True)
class Step:
    """A transformation: reactants to products, with optional mapping and changes."""

    key: str
    reactants: tuple[Term, ...]
    products: tuple[Term, ...]
    kind: str = "net"
    reversible: bool = False
    smarts: str | None = None
    mapping: tuple[AtomMap, ...] = ()
    atom_changes: tuple[AtomChange, ...] = ()
    bond_changes: tuple[BondChange, ...] = ()
    pushes: tuple[ElectronPush, ...] = ()
    conditions: Conditions | None = None

    def __post_init__(self) -> None:
        if not self.key:
            raise ValueError("Step key cannot be empty")
        if not self.reactants or not self.products:
            raise ValueError(f"Step {self.key!r} needs reactants and products")
        if self.kind not in STEP_KINDS:
            raise ValueError(f"Unknown step kind {self.kind!r}; use one of {STEP_KINDS}")

    @property
    def product(self) -> Term:
        return self.products[0]

    @property
    def arrow(self) -> str:
        return "<=>" if self.reversible else "->"

    @property
    def equation_arrow(self) -> str:
        note = self.conditions.note if self.conditions else None
        return f"{self.arrow}[{note}]" if note else self.arrow

    def equation_tex(self, *, include_phase: bool = False) -> str:
        reactants = format_terms(self.reactants, include_phase=include_phase)
        products = format_terms(self.products, include_phase=include_phase)
        return formula_to_tex(f"{reactants} {self.equation_arrow} {products}")

    def atom_balance(self) -> dict[str, float]:
        """Product minus reactant atom counts (all zero when balanced)."""
        reactant_atoms, _ = _term_totals(self.reactants)
        product_atoms, _ = _term_totals(self.products)
        symbols = reactant_atoms.keys() | product_atoms.keys()
        return {
            symbol: delta
            for symbol in symbols
            if abs(
                delta := product_atoms.get(symbol, 0.0)
                - reactant_atoms.get(symbol, 0.0)
            )
            > BALANCE_TOL
        }

    def charge_balance(self) -> float:
        """Product minus reactant net charge (zero when balanced)."""
        charge = _term_totals(self.products)[1] - _term_totals(self.reactants)[1]
        return 0.0 if abs(charge) < BALANCE_TOL else charge

    def warnings(self) -> list[str]:
        issues: list[str] = []
        delta = self.atom_balance()
        if delta:
            detail = ", ".join(f"{s}{n:+g}" for s, n in sorted(delta.items()))
            issues.append(f"{self.key}: atom imbalance ({detail})")
        charge = self.charge_balance()
        if charge:
            issues.append(f"{self.key}: charge imbalance ({charge:+g})")
        return issues

    def around(
        self,
        *,
        key: str | None = None,
        reagents: tuple[Term, ...] = (),
        coproducts: tuple[Term, ...] = (),
        reversible: bool | None = None,
        conditions: Conditions | None = None,
    ) -> Step:
        """Expand a unimolecular transform with stoichiometric reagents and coproducts."""
        return replace(
            self,
            key=key or self.key,
            reactants=(self.reactants[0], *reagents),
            products=(self.products[0], *coproducts),
            reversible=self.reversible if reversible is None else reversible,
            conditions=self.conditions if conditions is None else conditions,
        )


def _run_unimolecular(smarts: str, smiles: str) -> dict[str, tuple[Chem.Mol, Chem.Mol]]:
    """Run one-reactant SMARTS; map canonical product SMILES to (reactant, product) mols."""
    rxn = rdChemReactions.ReactionFromSmarts(smarts)
    if rxn is None:
        raise ValueError(f"Invalid reaction SMARTS: {smarts!r}")
    reactant = mol_from_smiles(smiles)
    unique: dict[str, tuple[Chem.Mol, Chem.Mol]] = {}
    for group in rxn.RunReactants((reactant,)):
        if len(group) != 1:
            raise ValueError(
                f"SMARTS {smarts!r} produced {len(group)} fragments; expected one"
            )
        product = Chem.Mol(group[0])
        try:
            Chem.SanitizeMol(product)
        except (Chem.AtomValenceException, Chem.KekulizeException, ValueError):
            continue
        unique.setdefault(Chem.MolToSmiles(product), (reactant, product))
    return unique


def _infer_changes(
    reactant: Chem.Mol, product: Chem.Mol
) -> tuple[tuple[AtomMap, ...], tuple[AtomChange, ...], tuple[BondChange, ...]]:
    mapping: list[AtomMap] = []
    product_of: dict[int, Chem.Atom] = {}
    for atom in product.GetAtoms():
        reactant_index = _int_prop(atom, "react_atom_idx")
        if reactant_index is None:
            continue
        product_of[reactant_index] = atom
        mapping.append(
            AtomMap(
                reactant_index=reactant_index,
                product_index=atom.GetIdx(),
                symbol=atom.GetSymbol(),
                map_number=_int_prop(atom, "old_mapno"),
            )
        )

    atom_changes: list[AtomChange] = []
    for reactant_index, product_atom in product_of.items():
        reactant_atom = reactant.GetAtomWithIdx(reactant_index)
        charge_from = int(reactant_atom.GetFormalCharge())
        charge_to = int(product_atom.GetFormalCharge())
        hydrogens_from = int(reactant_atom.GetTotalNumHs())
        hydrogens_to = int(product_atom.GetTotalNumHs())
        if charge_from == charge_to and hydrogens_from == hydrogens_to:
            continue
        atom_changes.append(
            AtomChange(
                atom=reactant_index,
                charge_from=charge_from,
                charge_to=charge_to,
                hydrogens_from=hydrogens_from,
                hydrogens_to=hydrogens_to,
                map_number=_int_prop(product_atom, "old_mapno"),
            )
        )

    before: dict[tuple[int, int], float] = {}
    for bond in reactant.GetBonds():
        pair = tuple(sorted((bond.GetBeginAtomIdx(), bond.GetEndAtomIdx())))
        before[pair] = float(bond.GetBondTypeAsDouble())
    after: dict[tuple[int, int], float] = {}
    for bond in product.GetBonds():
        begin = _int_prop(bond.GetBeginAtom(), "react_atom_idx")
        end = _int_prop(bond.GetEndAtom(), "react_atom_idx")
        if begin is None or end is None:
            continue
        after[tuple(sorted((begin, end)))] = float(bond.GetBondTypeAsDouble())

    bond_changes: list[BondChange] = []
    for pair in before.keys() | after.keys():
        order_from = before.get(pair)
        order_to = after.get(pair)
        if order_from is None:
            action, order_from, order_to = "form", 0.0, order_to or 0.0
        elif order_to is None:
            action, order_to = "break", 0.0
        elif abs(order_from - order_to) > BALANCE_TOL:
            action = "change"
        else:
            continue
        bond_changes.append(
            BondChange(
                action=action,
                begin=pair[0],
                end=pair[1],
                order_from=order_from,
                order_to=order_to,
            )
        )

    mapping.sort(key=lambda item: item.reactant_index)
    atom_changes.sort(key=lambda item: item.atom)
    bond_changes.sort(key=lambda item: (item.begin, item.end, item.action))
    return tuple(mapping), tuple(atom_changes), tuple(bond_changes)


def transform(
    substrate: Term,
    smarts: str,
    *,
    key: str,
    product_key: str | None = None,
    tex: str,
    phase: str | None = None,
    reagents: tuple[Term, ...] = (),
    coproducts: tuple[Term, ...] = (),
    reversible: bool = False,
    conditions: Conditions | None = None,
    pushes: tuple[ElectronPush, ...] = (),
) -> Step:
    """Run ``smarts`` on ``substrate`` and record mapping plus atom/bond changes."""
    products = _run_unimolecular(smarts, substrate.structure_smiles)
    if not products:
        raise ValueError(f"SMARTS {smarts!r} does not apply to {substrate.key!r}")
    if len(products) > 1:
        raise ValueError(
            f"SMARTS {smarts!r} on {substrate.key!r} is ambiguous: {tuple(products)}"
        )
    canonical, (reactant_mol, product_mol) = next(iter(products.items()))
    mapping, atom_changes, bond_changes = _infer_changes(reactant_mol, product_mol)
    product = Term(
        key=product_key or key,
        smiles=canonical,
        tex=tex,
        phase=phase or substrate.phase,
    )
    reactant = substrate if substrate.role else replace(substrate, role="substrate")
    return Step(
        key=key,
        reactants=(reactant, *reagents),
        products=(product, *coproducts),
        kind="elementary",
        reversible=reversible,
        smarts=smarts,
        mapping=mapping,
        atom_changes=atom_changes,
        bond_changes=bond_changes,
        pushes=pushes,
        conditions=conditions,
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
    "AtomChange",
    "AtomMap",
    "Bond",
    "BondChange",
    "ChemicalEquation",
    "Conditions",
    "ElectronPush",
    "Step",
    "Term",
    "center_and_scale",
    "chem_tex_template",
    "chemistry_label",
    "ensure_2d_coords",
    "ensure_3d_coords",
    "extract_atoms",
    "extract_bonds",
    "format_terms",
    "formula_to_tex",
    "mol_from_smiles",
    "transform",
]
