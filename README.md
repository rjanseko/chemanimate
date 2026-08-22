# chemanimate

Small-molecule visualization for [Manim Community](https://www.manim.community/)
powered by [RDKit](https://www.rdkit.org/).

Turn a SMILES string into an animatable Manim `VGroup` with a skeletal
line-angle formula by default, multi-bond lines, and helpers for highlighting
atom subsets.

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
3D conformer.

```python
from chemanimate import Molecule, list_molecule_render_styles

list_molecule_render_styles()
mol = Molecule("COc1cc(CCN)cc(OC)c1OC")
balls = mol.with_style("ball-and-stick")
```

## Package layout

| Package | Role |
| --- | --- |
| **`chemanimate.molecule`** | RDKit geometry, 2D styles, ionic cartoons |
| **`chemanimate.stage`** | Slides, vessels, meters, animation helpers |
| **`chemanimate.process`** | Reaction DAGs and chemical state diagrams |
| **`chemanimate.demos`** | Scenes; mescaline chemistry lives in `demos.mescaline` |

```bash
manim -pql src/chemanimate/scenes.py CieloFromWater
manim -pql src/chemanimate/scenes.py SesquihydrateLattice
manim -pql src/chemanimate/scenes.py MescalineMoleculeStylesDemo
```

List available scenes with `chemanimate --list-scenes`.

## Slide layouts

PowerPoint-like frames, not the legacy CIELO step-list dual pane.
`TitleContent` is a title plus one stage. `TwoContent` is a title plus two
side-by-side media wells. `FullMedia` is content only.

```python
from chemanimate.stage.slides import FullMedia, SlideScene, TitleContent, TwoContent

class Ions(SlideScene):
    def construct(self):
        self.present(TwoContent("Salt ions", left_label="MesH+", right_label="H2Cit-"))
        self.fill("left", cation)
        self.fill("right", anion)
        self.say("Two media wells under one title")
```

```bash
manim -pql src/chemanimate/scenes.py SlideLayoutDemo
```

`CieloFromWater` is the preferred conceptual CIELO animation: water on crumbs,
lime, freebase, partition, citrate salt, then a schematic sesquihydrate
lattice. `SesquihydrateLattice` is the crystallization beat on its own:
mescalinium and hydrogen citrate combine with 1.5 water per formula unit
(`2 × 1.5 = 3` waters in the repeat cell) and tile into a lattice. Both use
the dark presentation canvas; they are schematic packing, not a solved
crystal structure.

## Process graphs

Model a multi-step chemical process as a Manim-free RDKit DAG, then render it
as a layered flowchart:

```python
from chemanimate.process import Process, Step, Term, reagent
from chemanimate.process.flowchart import ProcessGraph

oh = reagent("hydroxide", "hydroxide", "[OH-]", tex="OH-", phase="aq")
mes = reagent("mes", "mescaline", "COc1cc(CCN)cc(OC)c1OC", phase="aq")
```

`Reagent` exposes canonical SMILES, formula, mass and charge. `Step` checks atom
and charge balance, while `Process` validates edges, topological order and
layers. `ChemTex` uses mhchem when available and includes a plain-LaTeX
fallback.

```bash
manim -pql src/chemanimate/scenes.py MescalineCitrateBasingFlowchart
manim -pql src/chemanimate/scenes.py ProcessStepCardDemo
```

## Chemical state diagrams

State diagrams model possible species populations, protonation and phase
states. Unlike process DAGs, their transitions may be reversible, reciprocal,
self-looping or cyclic.

```python
from chemanimate.process import compile_state_video
from chemanimate.demos import mescaline_citrate_state_diagram

model = mescaline_citrate_state_diagram()
model.shortest_path("acidic", "oil")
model.strongly_connected_components
plan = compile_state_video(model, source="acidic", target="oil")
```

`ChemicalStateDiagram` provides reachability, shortest paths, SCC detection and
equilibrium-pair lookup. `compile_state_video()` selects a deterministic
traversal while retaining exact state and transition objects for the Manim
presenter.

```bash
manim -pql src/chemanimate/scenes.py MescalineCitrateStateDiagram
manim -pql src/chemanimate/scenes.py CIELO_new
```

## State-driven molecular videos

`compile_molecular_video()` turns the same selected state traversal into a
Manim-free presentation specification. It selects principal species, supports
ordered state overrides, and records scaffold, association and phase-movement
continuity for every segment.

`StateMoleculePresenter` renders that specification with RDKit-derived
structures while the state diagram remains visible as a navigation minimap.
Water is suppressed, simple ions use compact glyphs, and inorganic association
remains explicitly schematic.

```bash
manim -pql --disable_caching src/chemanimate/scenes.py CIELO_molecules
```
