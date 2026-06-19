"""Command-line interface for ArbAlign."""

from __future__ import annotations

import argparse
import os
import sys
from typing import Optional

from .align import align
from .molecule import Molecule


_DESCRIPTION = """\
ArbAlign: optimal alignment of arbitrarily ordered molecular isomers.

Given two isomers A and B in XYZ format, ArbAlign reorders the atoms of B
(within each element type) and applies the best combination of axis swaps and
reflections to minimise the Kabsch root-mean-square deviation (RMSD) between
the two structures.  The search covers all 48 combinations of axis permutations
and sign flips by default (use --simple for a single assignment).

The aligned B structure is written to <B>-aligned_to-<A>.xyz with coordinates
properly superposed onto A via the Kabsch rotation.
"""

_EPILOG = """\
Citation
--------
Berhane Temelso, Joel M. Mabey, Toshiro Kubota, Nana Appiah-padi, George C. Shields
J. Chem. Info. Model. 2017, 57(5), 1045-1054
https://doi.org/10.1021/acs.jcim.6b00546
"""


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="arbalign",
        description=_DESCRIPTION,
        epilog=_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("xyz_a", metavar="A.xyz", help="Reference structure")
    p.add_argument("xyz_b", metavar="B.xyz", help="Structure to align onto A")
    p.add_argument(
        "-s", "--simple",
        action="store_true",
        help="Skip axes swaps and reflections (~48× faster, lower quality)",
    )
    p.add_argument(
        "-n", "--no-hydrogens",
        dest="no_hydrogens",
        action="store_true",
        help="Ignore hydrogen atoms",
    )
    p.add_argument(
        "-b", "--by",
        choices=["l", "t", "c"],
        default="l",
        metavar="{l,t,c}",
        help=(
            "Group atoms for assignment by: "
            "l=element label (default), "
            "t=SYBYL atom type (requires openbabel-wheel), "
            "c=MNA connectivity code (requires openbabel-wheel)"
        ),
    )
    p.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Print RMSD for every (swap, reflection) candidate",
    )
    p.add_argument(
        "-o", "--output",
        metavar="FILE",
        default=None,
        help="Output file name (default: <B>-aligned_to-<A>.xyz)",
    )
    return p


def _default_output(xyz_a: str, xyz_b: str, no_hydrogens: bool) -> str:
    stem_a = os.path.basename(xyz_a)
    stem_b = os.path.splitext(os.path.basename(xyz_b))[0]
    suffix = "-noHydrogens" if no_hydrogens else ""
    return f"{stem_b}-aligned_to-{stem_a}{suffix}"


def _relabel(mol: Molecule, xyz_path: str, by: str) -> Molecule:
    """Apply the requested labelling strategy."""
    if by == "l":
        return mol
    if by == "t":
        from .labeling import label_by_sybyl
        return label_by_sybyl(mol, xyz_path)
    if by == "c":
        from .labeling import label_by_mna
        return label_by_mna(mol, xyz_path)
    raise ValueError(f"Unknown labelling mode: {by!r}")


def main(argv: Optional[list] = None) -> int:
    """Entry point for the ``arbalign`` command."""
    parser = _build_parser()
    args = parser.parse_args(argv)

    # --- Load molecules ----------------------------------------------------------
    try:
        mol_a_orig = Molecule.from_xyz(args.xyz_a, no_hydrogens=args.no_hydrogens)
        mol_b_orig = Molecule.from_xyz(args.xyz_b, no_hydrogens=args.no_hydrogens)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Error reading input: {exc}", file=sys.stderr)
        return 1

    # --- Validate composition ----------------------------------------------------
    try:
        mol_a_orig.validate_compatible(mol_b_orig)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    # --- Apply optional relabelling for type/connectivity matching ---------------
    try:
        mol_a = _relabel(mol_a_orig, args.xyz_a, args.by)
        mol_b = _relabel(mol_b_orig, args.xyz_b, args.by)
    except (ImportError, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    # --- Print atom composition --------------------------------------------------
    counts = sorted(mol_a.element_counts().items(), key=lambda kv: kv[1], reverse=True)
    print(counts)

    # --- Run alignment -----------------------------------------------------------
    result = align(mol_a, mol_b, simple=args.simple, verbose=args.verbose)

    # --- Report ------------------------------------------------------------------
    if not args.simple:
        print(f"Swap Transform:       {result.swap}")
        print(f"Reflection Transform: {result.reflection}")

    if result.best_rmsd < result.initial_rmsd:
        if not args.verbose:
            print("(Use -v / --verbose to see per-candidate RMSDs)")
        print(f"Initial unsorted RMSD: {result.initial_rmsd:.3f}")
        print(f"Initial   sorted RMSD: {result.sorted_rmsd:.3f}")
        print(f"Best             RMSD: {result.best_rmsd:.3f}")
    else:
        print("The initial alignment is already optimal.")
        print(f"Initial and final RMSD: {result.initial_rmsd:.3f}")

    # --- Write aligned structure -------------------------------------------------
    # The aligned molecule already carries the original element labels and order.
    # For superposition we used the working (possibly relabelled) coordinates, but
    # we write with the original element labels.
    out_mol = Molecule(
        mol_b_orig.labels,
        result.aligned.coords,
        mol_b_orig.title,
    )

    out_path = args.output or _default_output(args.xyz_a, args.xyz_b, args.no_hydrogens)
    out_mol.to_xyz(out_path, title=out_path)
    print(f"Best alignment of {args.xyz_b} with {args.xyz_a} written to {out_path}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
