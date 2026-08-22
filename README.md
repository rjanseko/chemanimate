# chemanimate

Small-molecule visualization for [Manim Community](https://www.manim.community/)
powered by [RDKit](https://www.rdkit.org/).

Turn a SMILES string into an animatable Manim `VGroup`, or model a
reaction network as a headless graph and render one pathway through it.

Chemistry modeling never imports Manim. Drawing types (`Molecule`,
`ReactionNetworkMobject`, demo Scenes) load lazily. Canonical SMILES, formulas,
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
├── styles.py     Element palettes, render treatments, scene colors
├── models/       Structure records, reagents, Molecule, network drawing
├── process/      ReactionNetwork, ChemicalPathway (headless)
└── demos/        Narratives and runnable Scenes
```

| Package | Role |
| --- | --- |
| **`chemanimate.models`** | RDKit helpers, reagents/terms, `Molecule`, `ReactionNetworkMobject` |
| **`chemanimate.styles`** | Palettes, render treatments, and scene colors (Manim-free) |
| **`chemanimate.process`** | Headless reaction network and pathway compilation |
| **`chemanimate.demos`** | Example chemistry and Scenes |

`chemanimate.process` is headless on disk. Manim pieces
(`ReactionNetworkMobject`, `Molecule`, demo Scenes) load lazily from
`chemanimate.models` and the top-level `chemanimate` package.

## Reaction networks

The main process product is a **reaction network** — the full graph of states
and hops. `compile_chemical_pathway()` selects one route through that network.
`ReactionNetworkMobject` draws it:

```
reagent() / Term  →  ReactionNetwork  →  compile_chemical_pathway()  →  Scene
                           ↓
                  ReactionNetworkMobject
```

Transitions may be reversible, reciprocal, self-looping, or cyclic. A pathway
is always linear: `state → transition → state → …`.

```python
from chemanimate.models import Term, reagent
from chemanimate.process import compile_chemical_pathway
from chemanimate.demos import mescaline_citrate_network

oh = reagent("hydroxide", "[OH-]", tex="OH-", phase="aq")
mes = reagent(
    "mes",
    "COc1cc(CCN)cc(OC)c1OC",
    tex="Mes",
    phase="aq",
)

network = mescaline_citrate_network()
network.shortest_path("acidic", "oil")
network.strongly_connected_components
network.validate()  # [] when transitions balance

# Editorial pathway, or omit transition_ids and pass source=/target= for BFS
pathway = compile_chemical_pathway(network, source="acidic", target="oil")
```

`Reagent` exposes canonical SMILES, formula, mass, and charge.
`StateTransition` is the single operation model and checks atom and charge
balance directly. Labels use `mhchem` (`\ce{...}`).

`compile_chemical_pathway()` accepts explicit `transition_ids` or a `source` /
`target` pair. Reversible edges may be traversed backwards; irreversible ones
may not. The resulting `ChemicalPathway` is one ordered walk of
`ChemicalState`s through the network.

`ReactionNetworkMobject` builds cards and routed edges and exposes animation
factories (`focus_state`, `animate_transition`, `unfocus`). Pass `layout=` to
place nodes; the default is `circular_layout()`. Scene timing stays in demos
— see `MescalineReactionNetwork`.

## Demos

```bash
manim -pql src/chemanimate/demos/state_diagram.py MescalineReactionNetwork
manim -pql src/chemanimate/demos/cielo_from_water.py CieloFromWater
manim -pql src/chemanimate/demos/sesquihydrate_lattice.py SesquihydrateLattice
manim -pql src/chemanimate/demos/molecule_styles.py MoleculeStylesScene
```

- **`MescalineReactionNetwork`** — basing reaction network and its canonical pathway.
- **`CieloFromWater`** — conceptual CIELO narrative (water, lime, freebase,
  partition, citrate, schematic lattice).
- **`SesquihydrateLattice`** — crystallization beat alone
  (`(MesH)H2Cit * 1.5 H2O`; schematic packing, not a solved crystal).
- **`MoleculeStylesScene`** — one mescaline geometry in all four render styles.

Chemistry data for the network stories lives in `demos.mescaline` and
`demos.cactus`; the library does not hard-code a specific molecule.

## Tests

```bash
pytest
```

Coverage includes public exports (and Manim-blocked headless imports), molecule
models, styles, reagents/balance/SMARTS, reaction-network algorithms and pathway
compilation, and a check that `mhchem.sty` is installed.
