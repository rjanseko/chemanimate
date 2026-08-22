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
from manim import FadeIn, Indicate, Scene
from chemanimate import Molecule, PRESENTATION_PALETTE

class Demo(Scene):
    def construct(self):
        mol = Molecule("CN1C=NC2=C1C(=O)N(C(=O)N2C)C")
        self.play(FadeIn(mol))
        self.play(Indicate(mol.atoms_by_symbol("N"), color=PRESENTATION_PALETTE.cation))
```

Selectable 2D styles are `skeletal`, `ball-and-stick`, `space-filling`, and
`presentation`. They share one RDKit coordinate layout; only the Manim drawing
changes. `space-filling` is a 2D van-der-Waals-inspired representation, not a
3D conformer. Skeletal and presentation drawing use the dark-canvas palette;
ball-and-stick and space-filling use CPK element colors.

```python
from chemanimate import Molecule, list_molecule_render_styles

list_molecule_render_styles()
mol = Molecule("COc1cc(CCN)cc(OC)c1OC")
balls = mol.with_style("ball-and-stick")
```

## Package layout

```
src/chemanimate/
├── styles.py     Element palettes, render treatments, scene colors
├── models/
│   ├── chemistry.py  Reagents, SMARTS, mhchem strings; equation drawing (lazy)
│   ├── state.py      Reaction networks, pathways; network drawing (lazy)
│   └── molecule.py   Molecule mobject (lazy)
└── demos/        CieloFromWater — styles, network, water-to-crystals
```

| Package | Role |
| --- | --- |
| **`chemanimate.models`** | RDKit helpers, reagents, `ReactionNetwork`, `Molecule`, `ReactionNetworkMobject` |
| **`chemanimate.styles`** | Palettes, render treatments, and scene colors (Manim-free) |
| **`chemanimate.demos`** | One Scene: styles, basing network, conceptual CIELO path |

Chemistry modeling never imports Manim. Drawing types (`Molecule`,
`ReactionNetworkMobject`, `CieloFromWater`) load lazily. Graph types and
notation live in `models/state.py` and `models/chemistry.py`.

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
from chemanimate.models import Term, reagent, compile_chemical_pathway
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
place nodes; the default is `circular_layout()`. Scene timing stays in the
demo — see `CieloFromWater`.

## Demo

```bash
manim -pql src/chemanimate/demos/cielo.py CieloFromWater
manim -pqh src/chemanimate/demos/cielo.py CieloFromWater
```

**`CieloFromWater`** is the single Scene: four mescaline render styles, the
basing reaction network and its canonical pathway, then the conceptual path
from water-on-crumbs through partition to a schematic
`(MesH)H2Cit * 1.5 H2O` lattice. Chemistry data lives in that same script.
The lattice is packing stoichiometry, not a solved crystal.

## Tests

```bash
pytest
```

Coverage includes public exports (and Manim-blocked headless imports), molecule
models, styles, reagents/balance/SMARTS, reaction-network algorithms and pathway
compilation, and a check that `mhchem.sty` is installed.
