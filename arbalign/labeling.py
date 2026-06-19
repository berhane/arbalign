"""Atom relabelling strategies for type- and connectivity-based alignment.

Each function takes a :class:`~arbalign.molecule.Molecule` and returns a new
one whose atom labels encode richer chemical information.  The coordinates are
unchanged; only the labels differ.

Requires the ``openbabel-wheel`` package::

    pip install openbabel-wheel
"""

from __future__ import annotations

import re
from typing import List

from .molecule import Molecule


def _require_openbabel():
    try:
        from openbabel import openbabel as ob  # noqa: F401
        return ob
    except ImportError:
        raise ImportError(
            "Atom-type and connectivity labelling require OpenBabel.\n"
            "Install it with:  pip install openbabel-wheel"
        )


def label_by_sybyl(mol: Molecule, xyz_path: str) -> Molecule:
    """Return a copy of *mol* with SYBYL atom types as labels.

    SYBYL types encode hybridisation (e.g. ``C.3``, ``C.2``, ``C.ar``,
    ``N.am``, ``O.2``).  Using them for alignment lets ArbAlign
    distinguish sp3 carbons from sp2 carbons, for example.

    Parameters
    ----------
    mol : Molecule
        Molecule to relabel (coordinates are preserved).
    xyz_path : str
        Path to the XYZ file for *mol* (used by OpenBabel for I/O).

    Returns
    -------
    Molecule
        Copy of *mol* with SYBYL type strings as ``labels``.
    """
    ob = _require_openbabel()

    ob_mol = ob.OBMol()
    conv = ob.OBConversion()
    conv.SetInAndOutFormats("xyz", "mol2")
    conv.ReadFile(ob_mol, xyz_path)
    mol2_str = conv.WriteString(ob_mol)

    sybyl_types: List[str] = []
    in_atom_section = False
    for line in mol2_str.splitlines():
        if "@<TRIPOS>ATOM" in line:
            in_atom_section = True
            continue
        if in_atom_section and "@<TRIPOS>BOND" in line:
            break
        if in_atom_section:
            parts = line.split()
            if len(parts) > 5:
                # Mol2 atom line: idx name x y z sybyl_type ...
                sybyl_types.append(parts[5].upper())

    if len(sybyl_types) != len(mol):
        raise RuntimeError(
            f"OpenBabel returned {len(sybyl_types)} SYBYL types "
            f"but molecule has {len(mol)} atoms."
        )

    return mol.with_labels(sybyl_types)


def label_by_mna(mol: Molecule, xyz_path: str) -> Molecule:
    """Return a copy of *mol* with MNA connectivity codes as labels.

    The MNA (Multilevel Neighbourhood of Atoms) descriptor at depth 1
    encodes the immediate bonding environment of each atom.  The raw
    descriptor (e.g. ``-C(-C-O-O)``) is stripped of punctuation and
    prefixed with the element symbol to give labels like ``C-CCOO``.

    Parameters
    ----------
    mol : Molecule
        Molecule to relabel.
    xyz_path : str
        Path to the XYZ file for *mol*.

    Returns
    -------
    Molecule
        Copy of *mol* with ``Element-MNAcode`` strings as ``labels``.
    """
    ob = _require_openbabel()

    ob_mol = ob.OBMol()
    conv = ob.OBConversion()
    conv.SetInAndOutFormats("xyz", "mna")
    conv.AddOption("L", ob.OBConversion.OUTOPTIONS, "1")
    conv.ReadFile(ob_mol, xyz_path)
    mna_str = conv.WriteString(ob_mol)

    mna_codes: List[str] = []
    for line in mna_str.splitlines():
        if line.startswith("#") or not line.strip():
            continue
        mna_codes.append(re.sub(r"[()-]", "", line.strip()))

    if len(mna_codes) != len(mol):
        raise RuntimeError(
            f"OpenBabel returned {len(mna_codes)} MNA codes "
            f"but molecule has {len(mol)} atoms."
        )

    new_labels = [
        f"{elem}-{code}"
        for elem, code in zip(mol.labels, mna_codes)
    ]
    return mol.with_labels(new_labels)
