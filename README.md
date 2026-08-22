# chemanimate

Small-molecule visualization for [Manim Community](https://www.manim.community/)
powered by [RDKit](https://www.rdkit.org/).

Turn a SMILES string into an animatable Manim `VGroup`, or model a cyclic
chemical state space as a headless graph and render a deterministic traversal.

Chemistry modeling never imports Manim. Drawing types (`Molecule`,
`StateDiagramMobject`, demo Scenes) load lazily. Canonical SMILES, formulas,
masses, charges, and reaction SMARTS come from RDKit. Chemical labels require
the TeX `mhchem` package.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
kpsewhich mhchem.sty  # must print the installed package path
```

Rendering needs a TeX Live install with `mhchem` (chemistry collection).

## Quick start

```python
from manim import BLUE, FadeIn, Indicate, Scene
from chemanimate import Molecule

class Demo(Scene):
    def construct(self):
        mol = Molecule("CN1C=NC2=C1C(=O)N(C(=O)N2C)C")
        self.play(FadeIn(mol))
        self.play(Indicate(mol.atoms_by_symbol("N"), color=BLUE))
```

Selectable 2D styles are `skeletal`, `ball-and-stick`, `space-filling`, and
`presentation`. They share one RDKit coordinate layout; only the Manim drawing
changes. `space-filling` is a 2D van-der-Waals-inspired representation, not a
3D conformer. Element color palettes (`jmol`, `wombat256`, …) live in the same
catalog.

```python
from chemanimate import Molecule, list_molecule_render_styles, list_themes

list_molecule_render_styles()
list_themes()
mol = Molecule("COc1cc(CCN)cc(OC)c1OC")
balls = mol.with_style("ball-and-stick")
```

## Package layout

```
src/chemanimate/
├── styles.py     Element palettes, AtomStyle, molecule render styles (headless)
├── canvas.py     Dark presentation palette (headless)
├── models/       Atom/Bond records, Molecule, mhchem labels / ChemicalEquation
├── process/      Reagents, ChemicalStateDiagram, StatePlan, state-diagram Manim
└── demos/        Narratives and runnable Scenes
```

| Package | Role |
| --- | --- |
| **`chemanimate.models`** | RDKit helpers, `Molecule`, `ChemicalEquation`, `formula_to_tex` |
| **`chemanimate.styles`** | Palettes and render treatments (Manim-free) |
| **`chemanimate.canvas`** | Shared dark canvas colors (Manim-free) |
| **`chemanimate.process`** | Headless reagents / state graph / plan compilation |
| **`chemanimate.demos`** | Example chemistry and Scenes |

`chemanimate.process` exports only headless types. Manim pieces
(`StateDiagramMobject`, `Molecule`, demo Scenes) stay lazy on the top-level
`chemanimate` package.

## Chemical state diagrams

The main process product is a **cyclic state diagram** compiled into a linear
plan, then drawn by `StateDiagramMobject`:

```
reagent() / Term  →  ChemicalStateDiagram  →  compile_state_plan()  →  Scene
                              ↓
                     StateDiagramMobject
```

Transitions may be reversible, reciprocal, self-looping, or cyclic. Plans are
always linear: `state → transition → state → …`.

```python
from chemanimate.process import Term, compile_state_plan, reagent
from chemanimate.demos import mescaline_citrate_state_diagram

oh = reagent("hydroxide", "hydroxide", "[OH-]", tex="OH-", phase="aq")
mes = reagent(
    "mes",
    "mescaline",
    "COc1cc(CCN)cc(OC)c1OC",
    tex="Mes",
    phase="aq",
)

model = mescaline_citrate_state_diagram()
model.shortest_path("acidic", "oil")
model.strongly_connected_components
model.validate()  # [] when transitions balance

# Editorial path, or omit transition_ids and pass source=/target= for BFS
plan = compile_state_plan(model, source="acidic", target="oil")
```

`Reagent` exposes canonical SMILES, formula, mass, and charge.
`StateTransition` is the single operation model and checks atom and charge
balance directly. Labels use `mhchem` (`\ce{...}`).

`compile_state_plan()` accepts explicit `transition_ids` or a `source` /
`target` pair. Reversible edges may be traversed backwards; irreversible ones
may not. The resulting `StatePlan` stores one validated segment sequence;
`states`, `transitions`, and reversal flags are derived properties.

`StateDiagramMobject` builds cards and routed edges and exposes animation
factories (`focus_state`, `animate_transition`, `unfocus`). Scene timing stays
in demos — see `MescalineStateDiagram`.

## Demos

```bash
manim -pql src/chemanimate/demos/state_diagram.py MescalineStateDiagram
manim -pql src/chemanimate/demos/cielo_from_water.py CieloFromWater
manim -pql src/chemanimate/demos/sesquihydrate_lattice.py SesquihydrateLattice
manim -pql src/chemanimate/demos/molecule_styles.py MoleculeStylesScene
```

- **`MescalineStateDiagram`** — cyclic basing state space and its canonical plan.
- **`CieloFromWater`** — conceptual CIELO narrative (water, lime, freebase,
  partition, citrate, schematic lattice).
- **`SesquihydrateLattice`** — crystallization beat alone
  (`(MesH)H2Cit * 1.5 H2O`; schematic packing, not a solved crystal).
- **`MoleculeStylesScene`** — one mescaline geometry in all four render styles.

Chemistry data for the state stories lives in `demos.mescaline` and
`demos.cactus`; the library does not hard-code a specific molecule.

## Tests

```bash
pytest
```

Coverage includes public exports (and Manim-blocked headless imports), molecule
models, styles, reagents/balance/SMARTS, state-graph algorithms and plan
compilation, and a check that `mhchem.sty` is installed.
