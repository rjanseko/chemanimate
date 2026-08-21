"""RDKit → Manim coordinate helpers."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from rdkit import Chem
from rdkit.Chem import AllChem


@dataclass(frozen=True)
class AtomRecord:
    index: int
    symbol: str
    position: np.ndarray  # shape (3,)
    formal_charge: int = 0


@dataclass(frozen=True)
class BondRecord:
    begin: int
    end: int
    order: float  # 1, 1.5 (aromatic), 2, 3, …


def mol_from_smiles(smiles: str, *, add_hs: bool = False) -> Chem.Mol:
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise ValueError(f"Invalid SMILES: {smiles!r}")
    if add_hs:
        mol = Chem.AddHs(mol)
    return mol


def ensure_2d_coords(mol: Chem.Mol) -> Chem.Mol:
    """Return a copy with 2D coordinates present."""
    mol = Chem.Mol(mol)
    if mol.GetNumConformers() == 0:
        AllChem.Compute2DCoords(mol)
    return mol


def ensure_3d_coords(mol: Chem.Mol, *, seed: int = 0xC0FFEE) -> Chem.Mol:
    """Embed a 3D conformer (adds H implicitly via RDKit embed)."""
    mol = Chem.Mol(mol)
    mol_h = Chem.AddHs(mol)
    params = AllChem.ETKDGv3()
    params.randomSeed = seed
    status = AllChem.EmbedMolecule(mol_h, params)
    if status != 0:
        raise RuntimeError("RDKit failed to embed a 3D conformer")
    AllChem.MMFFOptimizeMolecule(mol_h, maxIters=200)
    return mol_h


def extract_atoms(mol: Chem.Mol, conf_id: int = -1) -> list[AtomRecord]:
    conf = mol.GetConformer(conf_id)
    atoms: list[AtomRecord] = []
    for atom in mol.GetAtoms():
        pos = conf.GetAtomPosition(atom.GetIdx())
        atoms.append(
            AtomRecord(
                index=atom.GetIdx(),
                symbol=atom.GetSymbol(),
                position=np.array([pos.x, pos.y, pos.z], dtype=float),
                formal_charge=int(atom.GetFormalCharge()),
            )
        )
    return atoms


def extract_bonds(mol: Chem.Mol) -> list[BondRecord]:
    bonds: list[BondRecord] = []
    for bond in mol.GetBonds():
        bonds.append(
            BondRecord(
                begin=bond.GetBeginAtomIdx(),
                end=bond.GetEndAtomIdx(),
                order=float(bond.GetBondTypeAsDouble()),
            )
        )
    return bonds


def center_and_scale(
    positions: np.ndarray,
    *,
    target_span: float = 5.0,
) -> np.ndarray:
    """Center at origin and scale so the largest XY span ≈ target_span."""
    if positions.size == 0:
        return positions
    centered = positions - positions.mean(axis=0)
    xy = centered[:, :2]
    span = float(np.ptp(xy, axis=0).max()) if xy.size else 0.0
    if span < 1e-9:
        return centered
    return centered * (target_span / span)
