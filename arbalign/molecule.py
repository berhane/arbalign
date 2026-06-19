"""Molecule data class and XYZ file I/O."""

from __future__ import annotations

from collections import Counter
from typing import List, Optional, Tuple

import numpy as np


class Molecule:
    """Atom labels and 3-D Cartesian coordinates for one structure.

    Attributes
    ----------
    labels : list of str
        Element symbol (or relabelled type) for each atom.
    coords : ndarray, shape (N, 3)
        Cartesian coordinates in Angstrom.
    title : str
        Comment line from the XYZ file.
    """

    def __init__(self, labels: List[str], coords: np.ndarray, title: str = "") -> None:
        if len(labels) != len(coords):
            raise ValueError(
                f"labels length ({len(labels)}) != coords rows ({len(coords)})"
            )
        self.labels: List[str] = list(labels)
        self.coords: np.ndarray = np.asarray(coords, dtype=float)
        self.title: str = title

    # ------------------------------------------------------------------
    # Construction
    # ------------------------------------------------------------------

    @classmethod
    def from_xyz(cls, path: str, no_hydrogens: bool = False) -> "Molecule":
        """Read a standard XYZ file.

        Parameters
        ----------
        path : str
            Path to the `.xyz` file.
        no_hydrogens : bool
            When True, atoms whose symbol starts with 'H' are skipped.
        """
        with open(path) as fh:
            n = int(fh.readline())
            title = fh.readline().strip()
            labels: List[str] = []
            rows: List[List[float]] = []
            for _ in range(n):
                parts = fh.readline().split()
                elem = parts[0].upper()
                if no_hydrogens and elem.startswith("H"):
                    continue
                labels.append(elem)
                rows.append([float(parts[1]), float(parts[2]), float(parts[3])])
        coords = np.array(rows) if rows else np.empty((0, 3), dtype=float)
        return cls(labels, coords, title)

    # ------------------------------------------------------------------
    # Output
    # ------------------------------------------------------------------

    def to_xyz(self, path: str, title: Optional[str] = None) -> None:
        """Write this molecule to an XYZ file.

        Parameters
        ----------
        path : str
            Destination file path.
        title : str, optional
            Override the comment line; defaults to ``self.title``.
        """
        t = title if title is not None else self.title
        with open(path, "w") as fh:
            fh.write(f"{len(self.labels)}\n{t}\n")
            for label, (x, y, z) in zip(self.labels, self.coords):
                fh.write(f"{label}  {x:12.6f}  {y:12.6f}  {z:12.6f}\n")

    # ------------------------------------------------------------------
    # Queries
    # ------------------------------------------------------------------

    def __len__(self) -> int:
        return len(self.labels)

    def __repr__(self) -> str:
        return f"Molecule(n={len(self)}, title={self.title!r})"

    def element_counts(self) -> dict:
        """Return {element: count} for all atom types present."""
        return dict(Counter(self.labels))

    def unique_elements(self) -> List[str]:
        """Return sorted list of unique element symbols."""
        return sorted(set(self.labels))

    def indices_of(self, element: str) -> List[int]:
        """Return list of atom indices whose label equals *element*."""
        return [i for i, lbl in enumerate(self.labels) if lbl == element]

    def centroid(self) -> np.ndarray:
        """Return the geometric centroid (mean of all coordinates)."""
        return self.coords.mean(axis=0)

    # ------------------------------------------------------------------
    # Transformations (return new Molecule; never mutate self)
    # ------------------------------------------------------------------

    def centered(self) -> "Molecule":
        """Return a copy translated so the centroid is at the origin."""
        return Molecule(self.labels, self.coords - self.centroid(), self.title)

    def with_labels(self, new_labels: List[str]) -> "Molecule":
        """Return a copy with different labels but the same coordinates."""
        return Molecule(new_labels, self.coords.copy(), self.title)

    def sorted_copy(self) -> Tuple["Molecule", List[int]]:
        """Return a label-sorted copy and the original index mapping.

        Atoms are sorted by (label, x, y) so atoms of the same element
        are contiguous — required for the per-element Hungarian assignment.

        Returns
        -------
        sorted_mol : Molecule
        orig_indices : list of int
            ``orig_indices[i]`` is the index in *self* that landed at
            position *i* in *sorted_mol*.
        """
        order = sorted(
            range(len(self)),
            key=lambda i: (self.labels[i], self.coords[i, 0], self.coords[i, 1]),
        )
        new_labels = [self.labels[i] for i in order]
        new_coords = self.coords[order]
        return Molecule(new_labels, new_coords, self.title), order

    def validate_compatible(self, other: "Molecule") -> None:
        """Raise ValueError if *other* has different composition than self."""
        if len(self) != len(other):
            raise ValueError(
                f"Atom count mismatch: {len(self)} vs {len(other)}"
            )
        if self.element_counts() != other.element_counts():
            raise ValueError(
                f"Atom type mismatch:\n"
                f"  mol A: {self.element_counts()}\n"
                f"  mol B: {other.element_counts()}"
            )
