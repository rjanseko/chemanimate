# chemanimate

Small-molecule visualization for [Manim Community](https://www.manim.community/)
powered by [RDKit](https://www.rdkit.org/).

Turn a SMILES string into an animatable Manim `VGroup` with a skeletal
line-angle formula by default, multi-bond lines, and helpers for highlighting
atom subsets.

For the package's layering, the state-diagram pipeline, and how to build a new
narrative, see [ARCHITECTURE.md](ARCHITECTURE.md).

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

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

| Package | Role |
| --- | --- |
| **`chemanimate.models`** | `Atom`/`Bond` records, RDKit helpers, `Molecule`, `ChemicalEquation` |
| **`chemanimate.styles`** | Element palettes, render treatments, `AtomStyle` (Manim-free) |
| **`chemanimate.canvas`** | Shared dark presentation palette (Manim-free) |
| **`chemanimate.process`** | RDKit reagents/steps, chemical state diagrams, plan compilation |
| **`chemanimate.demos`** | Example narratives and Scenes; mescaline chemistry in `demos.mescaline` |

```bash
manim -pql src/chemanimate/demos/cielo_from_water.py CieloFromWater
manim -pql src/chemanimate/demos/sesquihydrate_lattice.py SesquihydrateLattice
manim -pql src/chemanimate/demos/molecule_styles.py MoleculeStylesScene
```

`CieloFromWater` is the preferred conceptual CIELO animation: water on crumbs,
lime, freebase, partition, citrate salt, then a schematic sesquihydrate
lattice. `SesquihydrateLattice` is the crystallization beat on its own:
mescalinium and hydrogen citrate combine with 1.5 water per formula unit
(`2 × 1.5 = 3` waters in the repeat cell) and tile into a lattice. Both use
the dark presentation canvas; they are schematic packing, not a solved
crystal structure.

## Chemical state diagrams

State diagrams model possible species populations, protonation and phase
states. Transitions may be reversible, reciprocal, self-looping or cyclic. The
underlying chemistry types are Manim-free and RDKit-backed:

```python
from chemanimate.process import Step, Term, reagent

oh = reagent("hydroxide", "hydroxide", "[OH-]", tex="OH-", phase="aq")
mes = reagent("mes", "mescaline", "COc1cc(CCN)cc(OC)c1OC", phase="aq")
```

`Reagent` exposes canonical SMILES, formula, mass and charge; `Step` checks
atom and charge balance. `ChemTex` uses mhchem when available and includes a
plain-LaTeX fallback.

```python
from chemanimate.process import compile_state_plan
from chemanimate.demos import mescaline_citrate_state_diagram

model = mescaline_citrate_state_diagram()
model.shortest_path("acidic", "oil")
model.strongly_connected_components
plan = compile_state_plan(model, source="acidic", target="oil")
```

`ChemicalStateDiagram` provides reachability, shortest paths, SCC detection and
equilibrium-pair lookup. `compile_state_plan()` selects a deterministic
traversal while retaining exact state and transition objects for the Manim
presenter.

## State-driven molecular presentation

`compile_molecular_spec()` turns a selected state traversal into a Manim-free
presentation specification. It selects principal species, supports ordered
state overrides, and records scaffold, association and phase-movement
continuity for every segment.

`StateMoleculePresenter` renders that specification with RDKit-derived
structures while the state diagram remains visible as a navigation minimap.
Water is suppressed, simple ions use compact glyphs, and inorganic association
remains explicitly schematic. Run it by calling the presenter's lifecycle
(`show_overview`, `enter_molecular_mode`, `present`, `finish`) inside a Scene's
`construct()`.
