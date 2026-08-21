"""Minimal CLI helpers."""

from __future__ import annotations

import argparse
import sys

DEMO_SCENES = [
    "CieloFromWater",
    "SesquihydrateLattice",
    "CactusToCitrateCrystals",
    "CIELO_molecules",
    "CIELO_new",
    "CieloVideo",
    "ExampleVideo",
    "PHMeterDemo",
    "LimeDissolutionDemo",
    "MixingBowlMagnifyDemo",
    "SolubilityChartDemo",
    "VesselTransferDemo",
    "CitrateHydrateDemo",
    "FreebaseDeprotonationDemo",
    "PartitionDemo",
    "CitrateSaltDemo",
    "ReclaimDemo",
    "MescalineCitrateBasingFlowchart",
    "MescalineCitrateStateDiagram",
    "ProcessStepCardDemo",
    "MescalineMoleculeStylesDemo",
    "SlideLayoutDemo",
]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="chemanimate",
        description="Molecule visualization with Manim Community + RDKit",
    )
    parser.add_argument("--version", action="store_true", help="Print package version and exit")
    parser.add_argument("--list-scenes", action="store_true", help="List demo scene names")
    args = parser.parse_args(argv)

    if args.version:
        from chemanimate import __version__

        print(__version__)
        return 0

    if args.list_scenes:
        for name in DEMO_SCENES:
            print(name)
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
