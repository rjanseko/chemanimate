# chemanimate architecture

chemanimate turns RDKit chemistry into Manim Community visuals. The package
keeps chemical modeling headless and loads drawing code only when a renderer or
Scene is requested.

For installation and quick-start examples, see [README.md](README.md).

## Design principles

**Headless chemistry, lazy drawing.** `styles.py`, `canvas.py`,
`models/chem.py`, and the core of `process/` do not import Manim. `Molecule`,
`ChemicalEquation`, `StateDiagramMobject`, and demo Scenes load lazily through
package `__getattr__` hooks.

**RDKit is the source of chemical truth.** Canonical SMILES, formulas, masses,
charges, coordinates, and reaction SMARTS come from RDKit. `Step` and
`StateTransition` use atom and charge accounting rather than formula-string
comparison.

**The graph is cyclic; the plan is linear.** `ChemicalStateDiagram` represents
the real state space, including reversible transitions, reciprocal edges,
self-loops, and cycles. `compile_state_plan()` selects one deterministic
traversal for animation.

**The renderer consumes the model.** `StateDiagramMobject` draws states and
transitions but does not decide chemistry. Scene orchestration remains in
`demos/`.

## Package map

```
src/chemanimate/
├── styles.py        Element palettes and molecule render styles  (headless)
├── canvas.py        Shared dark presentation palette             (headless)
├── models/
│   ├── chem.py        Atom/Bond records and RDKit helpers        (headless)
│   ├── molecule.py    Molecule mobject                           (Manim)
│   └── equation.py    mhchem labels and ChemicalEquation         (Manim)
├── process/
│   ├── model.py       Reagent, Term, Step, SMARTS derivation     (headless)
│   ├── state.py       ChemicalStateDiagram and graph algorithms  (headless)
│   ├── plan.py        StatePlan and compile_state_plan           (headless)
│   ├── chemtex.py     State-card LaTeX source formatting         (headless)
│   ├── draw.py        Cards, connectors, badges, wrapped text    (Manim)
│   └── state_diagram.py  StateDiagramMobject                     (Manim)
└── demos/
    ├── mescaline.py       Reagents, state graph, canonical plan  (headless)
    ├── cactus.py          Cactus-to-citrate state narrative      (headless)
    ├── state_diagram.py   MescalineStateDiagram                  (Manim)
    ├── cielo_from_water.py
    ├── sesquihydrate_lattice.py
    ├── molecule_styles.py
    └── util.py
```

```mermaid
graph TD
    Demos --> Process
    Demos --> Models
    Demos --> Canvas
    Process --> Models
    Process --> Styles
    Models --> Styles
```

## State-diagram pipeline

```mermaid
graph LR
    Reagents["reagent(): Reagent and Term"] --> Graph["ChemicalStateDiagram"]
    Graph --> Plan["compile_state_plan(): StatePlan"]
    Graph --> Renderer["StateDiagramMobject"]
    Plan --> Scene["MescalineStateDiagram Scene"]
    Renderer --> Scene
```

### 1. Chemistry (`process/model.py`)

`reagent()` builds a bench-level species from one or more RDKit components.
Ions, salts, and fractional hydrates share the same model. `derive()` runs a
single-substrate reaction SMARTS and fails if it does not apply or produces
ambiguous products.

`Term` adds stoichiometry and optional phase/marker overrides. `Step` checks
atom and charge balance and is also the balance adapter used by
`StateTransition`.

### 2. State graph (`process/state.py`)

`ChemicalState` stores a species population plus optional observables such as
pH, phase, temperature, and solvent. `StateTransition` connects two states and
carries its own balanced reactants/products.

`ChemicalStateDiagram` validates endpoint keys and provides:

- stable breadth-first reachability and shortest paths;
- Tarjan strongly connected components;
- cycle and equilibrium-pair detection;
- transition lookup and chemical balance diagnostics.

### 3. Traversal plan (`process/plan.py`)

`compile_state_plan()` accepts either explicit `transition_ids` for editorial
control or a `source`/`target` pair for stable shortest-path selection.
Reversible edges may be traversed backward; irreversible edges may not.

The result stores one validated, alternating tuple of `StateSegment`s:

```
state → transition → state → transition → state
```

`states`, `transitions`, IDs, and reversal flags are derived properties, so
there is no duplicated plan data to drift out of sync.

### 4. State renderer (`process/state_diagram.py`)

`StateDiagramMobject` lays states out on a deterministic ellipse, routes
reciprocal and self-loop transitions, adds compact equations, and exposes
animation factories for focusing a state or pulsing a transition. It never
calls `Scene.play()` itself.

`demos/state_diagram.py` owns the Scene loop that walks a `StatePlan`. This
keeps rendering reusable while leaving timing and editorial choices in demos.

## Chemical notation

`mhchem` is a required external TeX package. `models/equation.py` owns the
mhchem-enabled `TexTemplate`, labels, and `ChemicalEquation`.
`process/chemtex.py` only assembles valid mhchem source for state-card
compositions and transitions; it does not import Manim. The test suite checks
that `kpsewhich mhchem.sty` resolves before rendering.

## Public API boundary

`chemanimate.process` is a headless barrel for chemistry, graph, and plan
types. Manim types remain lazy top-level exports:

- `StateDiagramMobject`
- `ChemicalStateCard`
- `Molecule`
- `ChemicalEquation`
- demo Scenes

Tests explicitly block Manim and import the eager process API to protect this
boundary.

## Testing strategy

```
tests/
├── test_api.py            Public exports and Manim-blocked imports
├── test_models.py         Atom/Bond extraction, molecules, notation
├── test_process_model.py  Reagents, balance, SMARTS derivation
├── test_state.py          Graph algorithms and plan compilation
├── test_styles.py         Style registry and themes
└── test_tex_environment.py Required TeX/mhchem installation
```

The tests exercise real mescaline and cactus models rather than mocks.
Rendering is verified separately with a Manim dry run of
`MescalineStateDiagram`.

## Adding a state-diagram narrative

1. Define reagents with `reagent()` and `derive()`.
2. Build `ChemicalState`s and every chemically meaningful
   `StateTransition`, including reversible and cyclic paths.
3. Assert `diagram.validate() == []` in a test.
4. Compile an explicit editorial path or a shortest path with
   `compile_state_plan()`.
5. Create a demo Scene that builds `StateDiagramMobject` and plays its
   `focus_state()`, `animate_transition()`, and `unfocus()` animation factories.

## Removed legacy architecture

Earlier versions included a separate acyclic `Process`/`ProcessGraph`, a
`StateVideoPresenter`, and a molecular-spec/presenter branch hard-coded around
the mescaline demo. The cyclic `ChemicalStateDiagram` is now the only graph
model, and `process/` supports one product: modeling, selecting, and rendering
chemical state diagrams.
