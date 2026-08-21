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
balls = Molecule("COc1cc(CCN)cc(OC)c1OC", render_style="ball-and-stick")
```

## Composition model

Three layers:

| Layer | Role |
| --- | --- |
| **Props** | Stage mobjects such as `MixingBowl`, `PHMeter`, and `VesselRegion` |
| **Blocks** | Plain choreography functions `(scene, ctx) → …` |
| **Video** | Ordered scenes driven by `VideoScene` and `OutlineGuide` |

```bash
manim -pql src/chemanimate/scenes.py CieloVideo
manim -pql src/chemanimate/scenes.py MescalineMoleculeStylesDemo
```

List available scenes with `chemanimate --list-scenes`.
