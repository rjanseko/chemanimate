"""Manim CLI entry: dial-in demos + videos."""

from __future__ import annotations

from chemanimate.demos.bowl_magnify import MixingBowlMagnifyDemo as _MixingBowlMagnifyDemo
from chemanimate.demos.cactus_to_citrate import CactusToCitrateCrystals as _CactusToCitrateCrystals
from chemanimate.demos.cielo_from_water import CieloFromWater as _CieloFromWater
from chemanimate.demos.cielo_new import CIELO_molecules as _CIELO_molecules
from chemanimate.demos.cielo_new import CIELO_new as _CIELO_new
from chemanimate.demos.citrate_salt import CitrateSaltDemo as _CitrateSaltDemo
from chemanimate.demos.deprotonation import FreebaseDeprotonationDemo as _FreebaseDeprotonationDemo
from chemanimate.demos.dissolution import LimeDissolutionDemo as _LimeDissolutionDemo
from chemanimate.demos.meter import PHMeterDemo as _PHMeterDemo
from chemanimate.demos.molecule_styles import MescalineMoleculeStylesDemo as _MescalineMoleculeStylesDemo
from chemanimate.demos.partition import PartitionDemo as _PartitionDemo
from chemanimate.demos.process_graph import MescalineCitrateBasingFlowchart as _MescalineCitrateBasingFlowchart
from chemanimate.demos.process_graph import ProcessStepCardDemo as _ProcessStepCardDemo
from chemanimate.demos.reclaim import ReclaimDemo as _ReclaimDemo
from chemanimate.demos.sesquihydrate_lattice import CitrateHydrateDemo as _CitrateHydrateDemo
from chemanimate.demos.sesquihydrate_lattice import SesquihydrateLattice as _SesquihydrateLattice
from chemanimate.demos.slide_layouts import SlideLayoutDemo as _SlideLayoutDemo
from chemanimate.demos.solubility import SolubilityChartDemo as _SolubilityChartDemo
from chemanimate.demos.state_diagram import MescalineCitrateStateDiagram as _MescalineCitrateStateDiagram
from chemanimate.demos.vessel import VesselTransferDemo as _VesselTransferDemo


class CIELO_new(_CIELO_new):
    """State map first, then a traversal compiled from that same map."""


CIELONew = CIELO_new


class CIELO_molecules(_CIELO_molecules):
    """State-roadmap traversal with RDKit molecular actors."""


CIELOMolecules = CIELO_molecules


class PHMeterDemo(_PHMeterDemo):
    """Rise/climb, universal-indicator color, marker stays in bounds."""


class LimeDissolutionDemo(_LimeDissolutionDemo):
    """Ionic dissolution of picking lime in water."""


class CalciumHydroxideInWater(LimeDissolutionDemo):
    """Alias for :class:`LimeDissolutionDemo`."""


class MixingBowlMagnifyDemo(_MixingBowlMagnifyDemo):
    """Bowl far right + magnify; lime dissoc in the lens."""


class SolubilityChartDemo(_SolubilityChartDemo):
    """Chart marker tracks pH with the meter."""


class VesselTransferDemo(_VesselTransferDemo):
    """Biphasic jar: admit into aqueous, then transfer to organic."""


class CieloFromWater(_CieloFromWater):
    """Conceptual water-on-crumbs path to a schematic sesquihydrate lattice."""


class CactusToCitrateCrystals(_CactusToCitrateCrystals):
    """Roadmap-driven water-addition-to-crystal traversal."""


class CitrateHydrateDemo(_CitrateHydrateDemo):
    """Sesquihydrate crystallize beat."""


class FreebaseDeprotonationDemo(_FreebaseDeprotonationDemo):
    """MesH⁺ + OH⁻ → Mes + H₂O."""


class PartitionDemo(_PartitionDemo):
    """Mes(aq) ⇌ Mes(EA) and MesH⁺ contrast."""


class SesquihydrateLattice(_SesquihydrateLattice):
    """MesH+ and H2Cit- combine with 1.5 H2O per salt and pack into a lattice."""


class CitrateSaltDemo(_CitrateSaltDemo):
    """Citric salting + sesquihydrate lattice."""


class ReclaimDemo(_ReclaimDemo):
    """Neutralize excess citric with Na₂CO₃."""


class MescalineMoleculeStylesDemo(_MescalineMoleculeStylesDemo):
    """Compare four render styles over identical mescaline geometry."""


class SlideLayoutDemo(_SlideLayoutDemo):
    """PowerPoint-like layouts: title+content, two-content, full media."""


class MescalineCitrateBasingFlowchart(_MescalineCitrateBasingFlowchart):
    """Process graph: dissolution → lime → citrate buffers → freebase."""


class ProcessStepCardDemo(_ProcessStepCardDemo):
    """Single step cards with RDKit structures."""


class MescalineCitrateStateDiagram(_MescalineCitrateStateDiagram):
    """Chemical state space: equilibria, cycles, precipitation and phase exchange."""


__all__ = [
    "CieloFromWater",
    "CactusToCitrateCrystals",
    "CIELO_new",
    "CIELONew",
    "CIELO_molecules",
    "CIELOMolecules",
    "PHMeterDemo",
    "LimeDissolutionDemo",
    "CalciumHydroxideInWater",
    "MixingBowlMagnifyDemo",
    "SolubilityChartDemo",
    "VesselTransferDemo",
    "CitrateHydrateDemo",
    "SesquihydrateLattice",
    "FreebaseDeprotonationDemo",
    "PartitionDemo",
    "CitrateSaltDemo",
    "ReclaimDemo",
    "MescalineMoleculeStylesDemo",
    "SlideLayoutDemo",
    "MescalineCitrateBasingFlowchart",
    "ProcessStepCardDemo",
    "MescalineCitrateStateDiagram",
]
