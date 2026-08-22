"""Manim CLI entry: dial-in demos + videos."""

from __future__ import annotations

from chemanimate.demos import bowl_magnify as _bowl
from chemanimate.demos import citrate_salt as _citrate
from chemanimate.demos import deprotonation as _deprot
from chemanimate.demos import dissolution as _dissolution
from chemanimate.demos import hydrate as _hydrate
from chemanimate.demos import meter as _meter
from chemanimate.demos import molecule_styles as _molecule_styles
from chemanimate.demos import partition as _partition
from chemanimate.demos import process_graph as _process
from chemanimate.demos import reclaim as _reclaim
from chemanimate.demos import solubility as _solubility
from chemanimate.demos import state_diagram as _state_diagram
from chemanimate.demos import vessel as _vessel
from chemanimate.videos import cielo as _cielo
from chemanimate.videos import cielo_molecules as _cielo_molecules
from chemanimate.videos import cielo_new as _cielo_new
from chemanimate.videos import example as _example


class ExampleVideo(_example.ExampleVideo):
    """Toy Video: outline introduce → scenes → finish with focus frames."""


class CieloVideo(_cielo.CieloVideo):
    """CIELO citrate path: lime → EtOAc → sesquihydrate → reclaim."""


class CIELO_new(_cielo_new.CIELO_new):
    """State map first, then a traversal compiled from that same map."""


CIELONew = CIELO_new


class CIELO_molecules(_cielo_molecules.CIELO_molecules):
    """State-roadmap traversal with RDKit molecular actors."""


CIELOMolecules = CIELO_molecules


ExampleProgram = ExampleVideo
CieloProgram = CieloVideo


class PHMeterDemo(_meter.PHMeterDemo):
    """Rise/climb, universal-indicator color, marker stays in bounds."""


class LimeDissolutionDemo(_dissolution.LimeDissolutionDemo):
    """Ionic dissolution of picking lime in water."""


class CalciumHydroxideInWater(LimeDissolutionDemo):
    """Alias for :class:`LimeDissolutionDemo`."""


class MixingBowlMagnifyDemo(_bowl.MixingBowlMagnifyDemo):
    """Bowl far right + magnify; lime dissoc in the lens."""


class SolubilityChartDemo(_solubility.SolubilityChartDemo):
    """Chart marker tracks pH with the meter."""


class VesselTransferDemo(_vessel.VesselTransferDemo):
    """Biphasic jar: admit into aqueous, then transfer to organic."""


class CitrateHydrateDemo(_hydrate.CitrateHydrateDemo):
    """Sesquihydrate crystallize beat."""


class FreebaseDeprotonationDemo(_deprot.FreebaseDeprotonationDemo):
    """MesH⁺ + OH⁻ → Mes + H₂O."""


class PartitionDemo(_partition.PartitionDemo):
    """Mes(aq) ⇌ Mes(EA) and MesH⁺ contrast."""


class CitrateSaltDemo(_citrate.CitrateSaltDemo):
    """Citric salting + sesquihydrate lattice."""


class ReclaimDemo(_reclaim.ReclaimDemo):
    """Neutralize excess citric with Na₂CO₃."""


class MescalineMoleculeStylesDemo(_molecule_styles.MescalineMoleculeStylesDemo):
    """Compare four render styles over identical mescaline geometry."""


class MescalineCitrateBasingFlowchart(_process.MescalineCitrateBasingFlowchart):
    """Process graph: dissolution → lime → citrate buffers → freebase."""


class ProcessStepCardDemo(_process.ProcessStepCardDemo):
    """Single step cards with RDKit structures."""


class MescalineCitrateStateDiagram(_state_diagram.MescalineCitrateStateDiagram):
    """Chemical state space: equilibria, cycles, precipitation and phase exchange."""


__all__ = [
    "ExampleVideo",
    "CieloVideo",
    "CIELO_new",
    "CIELONew",
    "CIELO_molecules",
    "CIELOMolecules",
    "ExampleProgram",
    "CieloProgram",
    "PHMeterDemo",
    "LimeDissolutionDemo",
    "CalciumHydroxideInWater",
    "MixingBowlMagnifyDemo",
    "SolubilityChartDemo",
    "VesselTransferDemo",
    "CitrateHydrateDemo",
    "FreebaseDeprotonationDemo",
    "PartitionDemo",
    "CitrateSaltDemo",
    "ReclaimDemo",
    "MescalineMoleculeStylesDemo",
    "MescalineCitrateBasingFlowchart",
    "ProcessStepCardDemo",
    "MescalineCitrateStateDiagram",
]
