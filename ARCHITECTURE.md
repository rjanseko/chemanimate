# chemanimate architecture

chemanimate turns real chemistry — SMILES strings, balanced reactions, acid/base
state spaces — into Manim Community animations. This document explains how the
package is layered, why it is layered that way, and how a change flows from a
chemical model to pixels.

For install instructions and quick-start examples, see [README.md](README.md).

## Design principles

**1. Headless chemistry, Manim shell.**
Every package is split along one line: modules that model chemistry never
import Manim, and modules that draw never invent chemistry. The headless side
(`models/chem.py`, `styles.py`, `process/model.py`, `process/state.py`,
`process/plan.py`, `process/state_molecules.py`) is plain dataclasses over
RDKit and runs in any Python process — including pytest, with no LaTeX, no
ffmpeg, and no display. The Manim side (`models/molecule.py`,
`models/equation.py`, `process/state_diagram.py`,
`process/state_molecule_presenter.py`, `process/draw.py`, the demo Scenes) consumes
those frozen specifications and only decides *how* things look and move.

**2. RDKit is the single source of chemical truth.**
Canonical SMILES, Hill formulas, masses, charges, 2D coordinates, and reaction
SMARTS all come from RDKit. Nothing in the package hand-writes a formula that
RDKit could compute, and balance checks (`Step.atom_balance()`,
`Step.charge_balance()`) are exact atom/charge accounting, not string
comparison.

**3. Compile, then present.**
Animation content is decided ahead of time by pure functions that return frozen
dataclasses (`compile_state_plan()` → `StatePlan`, `compile_molecular_spec()` →
`MolecularSpec`). The Manim presenter executes a finished specification; it
never makes chemistry decisions mid-animation. This keeps the interesting logic
unit-testable and makes renders deterministic.

**4. Lazy imports keep the headless path headless.**
`chemanimate/__init__.py` and `chemanimate/models/__init__.py` import the
Manim-free names eagerly and route drawing classes (`Molecule`,
`ChemicalEquation`, `StateDiagramMobject`, the Scenes) through a module-level
`__getattr__`. `import chemanimate` therefore works on a machine without Manim,
and `tests/test_api.py` enforces this by blocking Manim and importing the
chemistry API anyway.

## Package map

```
src/chemanimate/
├── styles.py        Element palettes, render styles, AtomStyle   (headless)
├── canvas.py        Shared dark presentation palette             (headless)
├── models/          Atoms, bonds, molecules, chemical notation
│   ├── chem.py        Atom/Bond records + RDKit helpers          (headless)
│   ├── molecule.py    Molecule mobject                           (Manim)
│   └── equation.py    ChemicalEquation, chemistry_label          (Manim)
├── process/         State diagrams and the compile pipeline
│   ├── model.py       Reagent, Term, Step, Transform             (headless)
│   ├── state.py       ChemicalState(Diagram), StateTransition    (headless)
│   ├── plan.py        StatePlan, compile_state_plan              (headless)
│   ├── state_molecules.py  MolecularSpec, compile_molecular_spec (headless)
│   ├── chemtex.py     ChemTex — mhchem LaTeX with fallback       (Manim)
│   ├── draw.py        Graph chrome, wrapped_text, ion_glyph       (Manim)
│   ├── state_diagram.py    StateDiagramMobject, ChemicalStateCard(Manim)
│   └── state_molecule_presenter.py  StateMoleculePresenter       (Manim)
└── demos/           Narrative examples and runnable Scenes
    ├── mescaline.py   Reagents, state diagram, canonical plan    (mixed)
    ├── cactus.py      Cactus → citrate crystals narrative        (mixed)
    ├── cielo_from_water.py     CieloFromWater scene              (Manim)
    ├── sesquihydrate_lattice.py SesquihydrateLattice scene       (Manim)
    ├── molecule_styles.py      MoleculeStylesScene               (Manim)
    └── util.py        Shared choreography beats                  (Manim)
```

Dependency direction is strictly downward in this diagram:

```mermaid
graph TD
    demos --> process
    demos --> models
    demos --> canvas
    process --> models
    process --> styles
    models --> styles
```

`styles.py` and `models/chem.py` are the foundation; nothing they import comes
from elsewhere in the package.

## The pipeline: from SMILES to Scene

The core product is the **chemical state diagram** pipeline. It runs in five
stages, and each stage's output is a frozen, inspectable value:

```mermaid
graph LR
    A["reagent()<br/>Reagent, Term"] --> B["ChemicalStateDiagram<br/>states + transitions"]
    B --> C["compile_state_plan()<br/>StatePlan"]
    C --> D["compile_molecular_spec()<br/>MolecularSpec"]
    D --> E["StateMoleculePresenter<br/>Manim Scene"]
```

### Stage 1 — Reagents (`process/model.py`)

`reagent()` builds a `Reagent`: a multiset of RDKit `Component`s with a phase,
TeX label, and optional hydrate count. Ions, salts, and fractional hydrates
("1.5 H₂O") all describe one bench-level species. `mol_facts()` caches the
RDKit-derived canonical SMILES, Hill formula, mass, and charge per component.
`derive()` applies a single-substrate reaction SMARTS (`Transform`) to produce
a new reagent from an old one — how mescalinium is derived from mescaline, for
example.

A `Term` is a stoichiometric coefficient on a reagent. A `Step` couples
reactant and product terms and verifies atom and charge balance to
`BALANCE_TOL`. `BufferNote` and `ConstantNote` attach pKa/Ksp/logP annotations
that presenters can display.

### Stage 2 — The state diagram (`process/state.py`)

A `ChemicalState` is a system snapshot: a species population (terms) plus
observables such as pH, phase, and solvent. A `StateTransition` is a directed
edge between two states carrying its own reactant/product terms; it adapts to
the shared `Step` machinery via `as_step()`, so transitions get the same
balance checking as steps.

`ChemicalStateDiagram` is deliberately *not* a DAG. Transitions may be
reversible, reciprocal, self-looping, or cyclic, because real chemistry is:
lime keeps dissolving as citrate consumes hydroxide, freebase oil redissolves,
acidification returns the salt. The diagram provides graph algorithms over
this structure:

- `reachable(source)` — breadth-first discovery (excludes the source itself)
- `shortest_path(source, target)` — stable BFS shortest path
- `strongly_connected_components` — Tarjan SCCs; equilibria count as
  bidirectional
- `cycles` — multi-node SCCs plus self-loops not already inside a larger cycle
- `equilibrium_pairs` — states linked by a reversible edge or reciprocal
  one-way edges
- `validate()` — dangling-key and balance diagnostics

### Stage 3 — Plan compilation (`process/plan.py`)

A graph with cycles cannot be animated directly; a video is linear.
`compile_state_plan()` selects one deterministic traversal and freezes it as a
`StatePlan`. You can specify the path two ways:

- **Editorial:** pass explicit `transition_ids` (the mescaline demo pins its
  canonical five-transition path this way).
- **Automatic:** pass `source` and `target`; the compiler uses the diagram's
  stable shortest path.

Reversible edges may be traversed backwards (recorded in
`reversed_transitions`); irreversible edges may not, and the compiler raises on
a discontinuous path. The result is an alternating sequence of `StateSegment`s
— state, transition, state, … — plus `omitted_transition_ids`, so a presenter
governed by `branch_policy="announce"` can still gesture at the branches the
traversal skipped.

### Stage 4 — Molecular specification (`process/state_molecules.py`)

`compile_molecular_spec()` decides *what to draw* for every segment of a plan,
still without Manim:

- **Actor selection** — `select_principal_species()` picks which species in a
  state population get drawn. Water is suppressed, simple ions become compact
  glyphs, organic scaffolds get full structures. Ordered
  `selection_overrides` let a narrative pin its own cast per state.
- **Continuity** — for each transition, `ContinuityPair`s record how actors
  relate across the cut: shared scaffold (a deprotonation keeps the skeleton
  and highlights the changed site), association (ions gathering into a salt,
  explicitly schematic), or phase movement (freebase migrating to an oil
  region).

The output `MolecularSpec` covers every plan segment exactly once, which the
compiler asserts.

### Stage 5 — Presentation (`process/state_molecule_presenter.py`)

`StateMoleculePresenter` is the only stage that draws. Its lifecycle maps
directly onto a Scene's `construct()`:

```python
presenter = StateMoleculePresenter(mescaline_citrate_plan())
presenter.show_overview(scene)        # full diagram as orientation
presenter.enter_molecular_mode(scene) # shrink diagram to a minimap
presenter.present(scene)              # play every segment in plan order
presenter.finish(scene)               # closing beat
```

It renders actors with RDKit-derived `Molecule` structures (or `ion_glyph`s),
keeps the `StateDiagramMobject` visible as a navigation minimap with the
current state highlighted, and executes the continuity choreography the spec
recorded. Any Scene that calls this lifecycle in `construct()` renders the
full pipeline.

## Supporting layers

### `models/` — molecules and notation

`chem.py` extracts `Atom`/`Bond` records from RDKit mols (`mol_from_smiles`,
`ensure_2d_coords`, `extract_atoms`, `center_and_scale`, …). `molecule.py`
builds the `Molecule` mobject from those records: skeletal line-angle formula
by default, with `with_style()` switching among `skeletal`, `ball-and-stick`,
`space-filling`, and `presentation` — one coordinate layout, four drawing
treatments. `equation.py` owns chemical notation: `ChemicalEquation`,
`chemistry_label()`, and `formula_to_tex()`.

### `styles.py` — the one style catalog

All appearance data lives in this single headless module: element color
palettes (`CPK_COLORS`, `THEMES`), per-atom styling (`AtomStyle`,
`DEFAULT_STYLE`, `style_from_theme()`), and whole-molecule render treatments
(`MoleculeRenderStyle` and the `list_/resolve_molecule_render_styles`
registry). Manim color constants were flattened to hex strings so the module
stays importable without Manim.

### `process/chemtex.py` and `process/draw.py`

`ChemTex` renders chemical LaTeX through mhchem when the TeX installation has
it (`mhchem_available()`) and falls back to plain LaTeX when it doesn't.
`draw.py` is the shared process presentation chrome — `GraphPalette`,
`FlowConnector` (routed, arrowed connectors), `badge()`, `rounded_path()`,
`wrapped_text()`, and `ion_glyph()` — used by `StateDiagramMobject` and
`StateMoleculePresenter`.

### `canvas.py` — presentation palette

The root `canvas.py` defines the dark presentation palette (`CANVAS`, `PANEL`,
`INK`, `MUTED`, `ACTIVE`, plus semantic colors like `WATER`, `CATION`,
`ANION`). It stays Manim-free by exposing hex strings. Presentation helpers
specific to state diagrams live with their consumers in `process/draw.py`;
unused generic animation and layout abstractions were removed.

### `demos/` — narratives and runnable Scenes

`demos/` contains chemistry *narratives* and the Scenes that render them: the
mescaline citrate system (`mescaline.py` defines the reagents, the state
diagram, and the canonical `mescaline_citrate_plan()`), the cactus-to-crystals
story (`cactus.py`), two conceptual scenes (`CieloFromWater`,
`SesquihydrateLattice`), and `MoleculeStylesScene` (the render-style catalog
on one geometry). Demo chemistry stays in demos; the library never hard-codes
a specific molecule.

## Testing strategy

```
tests/
├── test_api.py     Every name in chemanimate.__all__ resolves; the
│                   chemistry API imports with Manim blocked
├── test_models.py  Atom/Bond extraction, Molecule construction, equations
├── test_styles.py  Render-style registry, AtomStyle, theme resolution
└── test_state.py   Diagram algorithms, plan compilation (including
                    reversibility and error cases), molecular specs
```

Because stages 1–4 of the pipeline are headless, the tests exercise real
chemistry — the actual mescaline citrate diagram, not mocks — and still run in
under two seconds. Only Scene rendering requires Manim's full toolchain.

## Adding a new narrative

1. **Define reagents** in a new `demos/<name>.py` with `reagent()` and
   `derive()`. Give every species a TeX label and phase.
2. **Model the state space**: `ChemicalState`s for each population the story
   visits, `StateTransition`s for every real edge — including the reverse and
   cyclic ones. Run `diagram.validate()` in a test.
3. **Pin the traversal** with `compile_state_plan(transition_ids=…)` for
   editorial control, or let `source`/`target` shortest-path it.
4. **Check the cast**: `compile_molecular_spec(plan)` and adjust
   `selection_overrides` until each state shows the species that matter.
5. **Render it** by instantiating `StateMoleculePresenter(plan)` inside a
   Scene and calling its lifecycle (`show_overview`, `enter_molecular_mode`,
   `present`, `finish`) from `construct()`.

## History: what this architecture replaced

Earlier iterations carried a parallel `Process` DAG model (`Process`, `Edge`,
`ProcessGraph`, a layered Sugiyama-style layout in `layered.py`) and a
`StateVideoPresenter`. The DAG could not express reversibility, self-loops, or
cycles — which the actual chemistry required — so the cyclic
`ChemicalStateDiagram` became the only graph model, the DAG machinery was
deleted, and the "video" vocabulary was renamed to "plan"
(`compile_state_plan`, `StatePlan`, `MolecularSpec`). The shared drawing chrome
survived in `process/draw.py`.
