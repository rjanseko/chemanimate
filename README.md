# chemanimate

Small-molecule visualization for [Manim Community](https://www.manim.community/)
powered by [RDKit](https://www.rdkit.org/).

Turn a SMILES string into an animatable Manim `VGroup`, or model a
reaction network as a headless graph and render one pathway through it.

Chemistry modeling never imports Manim. Drawing types (`Molecule`,
`ReactionNetworkMobject`) live in `chemanimate.drawing` and load lazily from
the package root. Canonical SMILES, formulas, masses, charges, and reaction
SMARTS come from RDKit. Chemical labels require the TeX `mhchem` package.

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
from chemanimate import Molecule, PALETTE

class Demo(Scene):
    def construct(self):
        mol = Molecule("CN1C=NC2=C1C(=O)N(C(=O)N2C)C")
        self.play(FadeIn(mol))
        self.play(Indicate(mol.atoms_by_symbol("N"), color=PALETTE.cation))
```

Molecules draw as a skeletal formula on one dark-canvas palette. Heteroatoms use the palette's cation/anion/active colors; carbon is implicit.

## Package layout

```
src/chemanimate/
├── models/       Term, Step, reaction networks (Manim-free)
│   ├── chemistry.py
│   └── state.py
├── drawing/      Molecule, equations, palette, PathwayPlayer
│   └── styles.py One scene palette (Manim-free)
└── demos/        Cielo chemistry (headless) + CieloFromWater Scene
```

| Package | Role |
| --- | --- |
| **`chemanimate.models`** | RDKit helpers, terms, steps, `ReactionNetwork` |
| **`chemanimate.drawing`** | Manim mobjects, graph layout, palette, plus `PathwayPlayer` |
| **`chemanimate.demos`** | Headless Cielo network plus one Scene |

Chemistry modeling never imports Manim. Drawing types (`Molecule`,
`ReactionNetworkMobject`, `PathwayPlayer`, `CieloFromWater`) load lazily from
the package root. Graph types and notation live in `models/state.py` and
`models/chemistry.py`.

## Reaction networks

The main process product is a **reaction network** — the full graph of states
and hops. `compile_chemical_pathway()` selects one route through that network.
`PathwayPlayer` walks it:

```
Term / transform() → Step → ReactionNetwork → compile_chemical_pathway()
                                                    ↓
                                              PathwayPlayer → Scene
                                                    ↑
                                      ReactionNetworkMobject, equation, molecule
```

Transitions may be reversible, reciprocal, self-looping, or cyclic. A pathway
is always linear: `state → transition → state → …`.

```python
from chemanimate.models import Term, compile_chemical_pathway, deprotonate, dissociate
from chemanimate.demos import mescaline_citrate_network

oh = Term("hydroxide", "[OH-]", tex="OH-", phase="aq")
ammonium = Term("ammonium", "[NH4+]", tex="NH4+")
freebase = deprotonate(
    ammonium, key="ammonia", tex="NH3", base=oh, reversible=True,
)
lime = Term("lime", "[Ca+2].[OH-].[OH-]", tex="Ca(OH)2", phase="s")
ions = dissociate(lime, key="lime_reservoir")

network = mescaline_citrate_network()
network.shortest_path("acidic", "oil")
network.strongly_connected_components
network.validate()  # [] when transitions balance

# Editorial pathway, or omit transition_ids and pass source=/target= for BFS
pathway = compile_chemical_pathway(network, source="acidic", target="oil")
```

A `Term` is one formula unit (SMILES, coefficient, phase, optional role).
`deprotonate()` picks ammonium or carboxyl SMARTS and returns an elementary
`Step`. `dissociate()` splits a dotted ionic salt into ion products as
`kind="dissolution"`. `transform()` runs arbitrary reaction SMARTS — one
substrate, or extra reactant templates filled from `reagents=` — and returns
a `Step` with atom mapping plus charge, hydrogen, and bond changes on the
substrate. Extra product fragments become
extra Step products. Mapping always describes substrate → first product, so
`PathwayPlayer` can morph one molecule. `step_animations()` turns that `Step`
into Manim animations on a reactant `Molecule` (highlight atoms, flash bonds,
fade charge badges, electron-push arrows). Curved arrows stay in `pushes=`
because skeletal implicit H cannot infer them. `Step.around()` appends
stoichiometric spectators. Physical hops (phase change, precipitation) are
editorial `Step`s with a `kind`. `StateTransition` is a network edge that
carries a `Step` and checks atom and charge balance. Labels use `mhchem`
(`\ce{...}`).

`compile_chemical_pathway()` accepts explicit `transition_ids` or a `source` /
`target` pair. Reversible edges may be traversed backwards; irreversible ones
may not. The resulting `ChemicalPathway` is one ordered walk of
`ChemicalState`s through the network.

`PathwayPlayer` turns that walk into synchronized beats. Each hop is one
`StateTransition`. When the equation is staged, every reactant and product is
also drawn as a `Molecule`. Wide steps stack the product row under the
reactants instead of shrinking every species to fit one line. Inorganic
species such as water and hydroxide get
explicit hydrogens so they render as H–O–H / H–O⁻ rather than a lone oxygen.
One `scene.play()` flashes the graph edge and pulses the reactants; a second
`scene.play()` pulses the products and fades them in beside the arrow.
Chemistry is one `stage` group: the next hop fades that group instead of
its children. Mapped hops Restore a product already parented in the
substrate slot (never a new VGroup of existing atoms). Phase hops only
fade the right-hand products.
Pass `overlay=` so scenery can ride those clocks without authoring chemistry
Indicates. `show_graph=False` hides the network mobject when the Scene is
molecules-and-equation only. The Scene owns camera and optional scenery.
Substrate is the Term with `role="substrate"`, else `step.reactants[0]`.

Pass `depict="rdkit"` to draw each hop with RDKit's `MolDraw2DSVG` /
`DrawReaction` instead of per-atom Manim `Molecule`s. That is a static
scheme: fades between reaction drawings, no mapped morph and no ionic dock.
`RdkitMolecule` and `RdkitTransition` wrap those SVGs as `SVGMobject`s so
they stay in a `VGroup` stage. Dock motion still uses Manim `Molecule`.

```python
from manim import Scene
from chemanimate import PathwayPlayer
from chemanimate.demos import mescaline_citrate_network, mescaline_citrate_pathway

class Demo(Scene):
    def construct(self):
        PathwayPlayer(
            mescaline_citrate_network(),
            mescaline_citrate_pathway(),
        ).play(self)
```

`ReactionNetworkMobject` builds cards and routed edges and exposes animation
factories (`focus_state`, `animate_transition`, `unfocus`). Pass `layout=` to
place nodes; the default is `process_layout()`, which ranks the graph as a
left-to-right process. `circular_layout()` remains available for an ellipse.
Both live in `chemanimate.drawing` (Manim-free coordinates, not chemistry).
`PathwayPlayer` draws only the compiled walk; recycle hops such as
`acid_reset` stay on the headless network. Pass `transitions=` to draw a
different subset.

## Demo

```bash
manim -pql src/chemanimate/demos/cielo.py CieloFromWater
manim -pqh src/chemanimate/demos/cielo.py CieloFromWater
manim -pql src/chemanimate/demos/cielo_fumarate.py CieloFumarateFromWater
manim -pql src/chemanimate/demos/cielo_fumarate.py MescalineFumarateCrystallize
manim -pql src/chemanimate/demos/cielo_fumarate.py CieloFumarateRdkit
```

**`CieloFromWater`** is the citrate Scene. **`CieloFumarateFromWater`** is the
same walk with fumaric acid. Both start from cactus powder as an unknown
mescaline salt `(MesH)X` (the counterion is not identified). Citrate ends as
the sesquihydrate; fumarate ends as anhydrous hemifumarate `(MesH)2Fum`.
`PathwayPlayer` walks the pathway and, for each step, draws every species as a
`Molecule` plus that step's chemical equation. **`CieloFumarateRdkit`** is the
same fumarate walk with `depict="rdkit"`: one RDKit reaction drawing per hop
and the mhchem equation. **`MescalineFumarateCrystallize`**
is the salt-forming cartoon: two `MesH+` on the left, a tilted `Fum^2-` on
the right that drops, levels, and gathers to the center while the cations
start docking onto each carboxylate oxygen.
Chemistry data lives in
`demos/cielo_chemistry.py` and `demos/cielo_fumarate_chemistry.py`. The
acidic-to-oil basing networks stay available as headless data; they are not
the demo opening.

## Tests

```bash
pytest
```

Coverage is five files: public exports and mhchem (`test_api`), terms/steps/styles/Molecule (`test_models`), reaction-network algorithms plus the demo integration check (`test_state`), `PathwayPlayer` beats (`test_playback`), and RDKit SVG drawings (`test_rdkit_draw`).
