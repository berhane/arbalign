"""Main alignment algorithm: Kuhn-Munkres reordering + Kabsch RMSD."""

from __future__ import annotations

import itertools
from typing import List, Optional, Tuple

import numpy as np
from scipy.optimize import linear_sum_assignment

from .core import kabsch_rmsd, kabsch_superpose
from .molecule import Molecule

# All 6 axis permutations × 8 sign combinations = 48 isometries of R³
_SWAPS = [
    (0, 1, 2), (0, 2, 1), (1, 0, 2),
    (1, 2, 0), (2, 0, 1), (2, 1, 0),
]
_REFLECTIONS = [
    (1, 1, 1), (-1, 1, 1), (1, -1, 1), (1, 1, -1),
    (-1, -1, 1), (-1, 1, -1), (1, -1, -1), (-1, -1, -1),
]


class AlignResult:
    """Outcome of an :func:`align` call.

    Attributes
    ----------
    initial_rmsd : float
        Kabsch RMSD between A and B before any reordering.
    sorted_rmsd : float
        Kabsch RMSD after sorting both structures by element symbol.
    best_rmsd : float
        Kabsch RMSD after optimal Kuhn-Munkres reordering (and, unless
        ``simple=True``, axes swaps and reflections).
    swap : tuple of int
        Best axis permutation, e.g. ``(0, 2, 1)`` means x→x, y→z, z→y.
    reflection : tuple of int
        Best sign flip, e.g. ``(-1, -1, -1)`` means negate all axes.
    aligned : Molecule
        B with atoms reordered and coordinates superposed onto A.  Atom
        order and element labels match the *original* (unsorted) B input.
    """

    def __init__(
        self,
        initial_rmsd: float,
        sorted_rmsd: float,
        best_rmsd: float,
        swap: Tuple[int, int, int],
        reflection: Tuple[int, int, int],
        aligned: Molecule,
    ) -> None:
        self.initial_rmsd = initial_rmsd
        self.sorted_rmsd = sorted_rmsd
        self.best_rmsd = best_rmsd
        self.swap = swap
        self.reflection = reflection
        self.aligned = aligned

    def __repr__(self) -> str:
        return (
            f"AlignResult(initial={self.initial_rmsd:.3f}, "
            f"sorted={self.sorted_rmsd:.3f}, "
            f"best={self.best_rmsd:.3f})"
        )


def align(
    mol_a: Molecule,
    mol_b: Molecule,
    simple: bool = False,
    verbose: bool = False,
) -> AlignResult:
    """Optimally align *mol_b* onto *mol_a* using the Kuhn-Munkres algorithm.

    The function searches for the atom reordering of *mol_b* (within each
    element type) and, unless ``simple=True``, the best combination of axis
    swaps and reflections, that minimises the Kabsch RMSD between the two
    structures.

    Parameters
    ----------
    mol_a : Molecule
        Reference structure.
    mol_b : Molecule
        Structure to be aligned; must have the same composition as *mol_a*.
    simple : bool
        When True skip axes swaps and reflections (one Kuhn-Munkres
        assignment only, ~48× faster).
    verbose : bool
        Print the RMSD for every (swap, reflection) candidate tried.

    Returns
    -------
    AlignResult
        Contains the best RMSD and the aligned *mol_b* in the original
        atom order, superposed onto *mol_a* by the Kabsch rotation.

    Raises
    ------
    ValueError
        If the two molecules differ in atom count or composition.
    """
    mol_a.validate_compatible(mol_b)

    # --- sorted copies (elements grouped) ----------------------------------------
    sorted_a, _ = mol_a.sorted_copy()
    sorted_b, b_orig_order = mol_b.sorted_copy()

    # --- baseline RMSDs ----------------------------------------------------------
    initial_rmsd = kabsch_rmsd(mol_a.coords, mol_b.coords)
    sorted_rmsd = kabsch_rmsd(sorted_a.coords, sorted_b.coords)

    if initial_rmsd < 1e-6:
        # Already identical; skip the search
        return AlignResult(
            initial_rmsd=initial_rmsd,
            sorted_rmsd=sorted_rmsd,
            best_rmsd=initial_rmsd,
            swap=(0, 1, 2),
            reflection=(1, 1, 1),
            aligned=Molecule(mol_b.labels, mol_b.coords.copy(), mol_b.title),
        )

    elements = sorted_a.unique_elements()

    # Pre-compute per-element index arrays (into the sorted coords)
    a_elem_idx = {e: sorted_a.indices_of(e) for e in elements}
    b_elem_idx = {e: sorted_b.indices_of(e) for e in elements}

    # Centered coordinates of A (fixed throughout)
    A_c = sorted_a.coords - sorted_a.coords.mean(axis=0)

    swaps = _SWAPS[:1] if simple else _SWAPS
    reflects = _REFLECTIONS[:1] if simple else _REFLECTIONS

    best_rmsd = float("inf")
    best_swap = (0, 1, 2)
    best_reflection = (1, 1, 1)
    best_b_sorted_coords: Optional[np.ndarray] = None

    for swap, reflect in itertools.product(swaps, reflects):
        reflect_arr = np.array(reflect, dtype=float)

        # Transform B's centered coordinates
        B_c = sorted_b.coords - sorted_b.coords.mean(axis=0)
        B_t = B_c[:, swap] * reflect_arr

        # Per-element Kuhn-Munkres assignment
        B_perm = B_t.copy()
        for elem in elements:
            ai = a_elem_idx[elem]
            bi = b_elem_idx[elem]

            A_elem = A_c[ai]          # shape (k, 3)
            B_elem = B_t[bi]          # shape (k, 3)

            # Cost matrix: pairwise Euclidean distances
            diff = A_elem[:, np.newaxis, :] - B_elem[np.newaxis, :, :]
            cost = np.linalg.norm(diff, axis=2)

            _, col_ind = linear_sum_assignment(cost)
            B_perm[bi] = B_t[bi][col_ind]

        r = kabsch_rmsd(A_c, B_perm)

        if verbose:
            print(f"Swap: {swap}  Refl: {reflect}  RMSD: {r:.6f}")

        if r < best_rmsd:
            best_rmsd = r
            best_swap = swap
            best_reflection = reflect
            best_b_sorted_coords = B_perm

    # --- Kabsch superpose the best result onto A ---------------------------------
    assert best_b_sorted_coords is not None
    superposed_sorted = kabsch_superpose(best_b_sorted_coords, A_c)
    # Shift into A's actual (non-centred) frame
    superposed_sorted = superposed_sorted + sorted_a.coords.mean(axis=0)

    # --- Restore original atom order of B ----------------------------------------
    # b_orig_order[i] = original index that became position i after sorting,
    # so assigning restored_coords[b_orig_order] = superposed_sorted puts each
    # atom back in its original slot.
    restored_coords = np.empty_like(superposed_sorted)
    restored_coords[b_orig_order] = superposed_sorted

    aligned_mol = Molecule(mol_b.labels, restored_coords, mol_b.title)

    return AlignResult(
        initial_rmsd=initial_rmsd,
        sorted_rmsd=sorted_rmsd,
        best_rmsd=best_rmsd,
        swap=best_swap,
        reflection=best_reflection,
        aligned=aligned_mol,
    )
