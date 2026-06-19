"""Kabsch RMSD and related geometric primitives."""

from __future__ import annotations

import numpy as np


def kabsch_rmsd(A: np.ndarray, B: np.ndarray) -> float:
    """Minimum RMSD between two coordinate sets under rotation and translation.

    Both sets are translated to the origin before the optimal rotation is
    found via singular-value decomposition (Kabsch, 1976).

    Parameters
    ----------
    A, B : ndarray, shape (N, 3)
        Paired coordinate sets.

    Returns
    -------
    float
        Root-mean-square deviation after optimal superposition.
    """
    A = np.asarray(A, dtype=float)
    B = np.asarray(B, dtype=float)
    A = A - A.mean(axis=0)
    B = B - B.mean(axis=0)

    R = _kabsch_rotation(A, B)
    A_rot = A @ R
    return float(np.sqrt(np.mean(np.sum((A_rot - B) ** 2, axis=1))))


def kabsch_superpose(
    mob: np.ndarray,
    ref: np.ndarray,
) -> np.ndarray:
    """Translate and rotate *mob* onto *ref* and return the superposed coordinates.

    Parameters
    ----------
    mob : ndarray, shape (N, 3)
        Mobile (moving) coordinate set.
    ref : ndarray, shape (N, 3)
        Reference (fixed) coordinate set.

    Returns
    -------
    ndarray, shape (N, 3)
        *mob* after optimal superposition onto *ref*.
    """
    mob = np.asarray(mob, dtype=float)
    ref = np.asarray(ref, dtype=float)

    mob_c = mob - mob.mean(axis=0)
    ref_c = ref - ref.mean(axis=0)

    # Find R s.t. mob_c @ R ≈ ref_c
    R = _kabsch_rotation(mob_c, ref_c)
    return ref.mean(axis=0) + mob_c @ R


def _kabsch_rotation(A: np.ndarray, B: np.ndarray) -> np.ndarray:
    """Return rotation matrix R minimising ||A @ R - B||.

    A and B must already be centred at the origin.
    Handles the reflection ambiguity by checking det(V)·det(W).
    """
    C = A.T @ B
    V, _S, Wt = np.linalg.svd(C)
    if np.linalg.det(V) * np.linalg.det(Wt) < 0.0:
        _S[-1] = -_S[-1]
        V[:, -1] = -V[:, -1]
    return V @ Wt


def rmsd(A: np.ndarray, B: np.ndarray) -> float:
    """Plain (non-superposed) RMSD between two coordinate sets."""
    A = np.asarray(A, dtype=float)
    B = np.asarray(B, dtype=float)
    return float(np.sqrt(np.mean(np.sum((A - B) ** 2, axis=1))))
