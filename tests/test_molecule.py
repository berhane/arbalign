"""Tests for the Molecule class."""

import os
import tempfile

import numpy as np
import pytest

from arbalign.molecule import Molecule


def _simple_mol():
    return Molecule(
        ["C", "O", "H", "C"],
        np.array([[0.0, 0.0, 0.0],
                  [1.0, 0.0, 0.0],
                  [2.0, 0.0, 0.0],
                  [0.0, 1.0, 0.0]]),
        "test",
    )


class TestMoleculeConstruction:
    def test_basic(self):
        mol = _simple_mol()
        assert len(mol) == 4
        assert mol.labels == ["C", "O", "H", "C"]

    def test_label_coord_mismatch_raises(self):
        with pytest.raises(ValueError, match="labels length"):
            Molecule(["C", "O"], np.zeros((3, 3)))

    def test_coords_converted_to_float(self):
        mol = Molecule(["C"], np.array([[1, 2, 3]]))
        assert mol.coords.dtype == float


class TestFromXyz:
    def test_roundtrip(self, mol_a):
        with tempfile.NamedTemporaryFile(suffix=".xyz", delete=False) as f:
            path = f.name
        try:
            mol_a.to_xyz(path)
            mol2 = Molecule.from_xyz(path)
            assert mol2.labels == mol_a.labels
            assert np.allclose(mol2.coords, mol_a.coords, atol=1e-5)
        finally:
            os.unlink(path)

    def test_no_hydrogens(self, mol_a):
        mol_h = Molecule.from_xyz(
            os.path.join(os.path.dirname(__file__), "fixtures", "Mol-A.xyz"),
            no_hydrogens=True,
        )
        assert "H" not in mol_h.labels
        assert len(mol_h) < len(mol_a)


class TestMoleculeQueries:
    def test_element_counts(self):
        mol = _simple_mol()
        assert mol.element_counts() == {"C": 2, "O": 1, "H": 1}

    def test_unique_elements(self):
        mol = _simple_mol()
        assert mol.unique_elements() == ["C", "H", "O"]

    def test_indices_of(self):
        mol = _simple_mol()
        assert mol.indices_of("C") == [0, 3]
        assert mol.indices_of("O") == [1]

    def test_centroid(self):
        mol = _simple_mol()
        expected = np.mean(mol.coords, axis=0)
        assert np.allclose(mol.centroid(), expected)


class TestMoleculeTransformations:
    def test_centered_centroid_at_origin(self):
        mol = _simple_mol()
        centered = mol.centered()
        assert np.allclose(centered.centroid(), np.zeros(3), atol=1e-12)

    def test_centered_does_not_mutate(self):
        mol = _simple_mol()
        orig_centroid = mol.centroid().copy()
        mol.centered()
        assert np.allclose(mol.centroid(), orig_centroid)

    def test_with_labels(self):
        mol = _simple_mol()
        new_labels = ["C.3", "O.2", "H", "C.ar"]
        mol2 = mol.with_labels(new_labels)
        assert mol2.labels == new_labels
        assert np.allclose(mol2.coords, mol.coords)
        assert mol.labels == ["C", "O", "H", "C"]  # original unchanged

    def test_sorted_copy(self):
        mol = _simple_mol()  # labels: C O H C
        sorted_mol, order = mol.sorted_copy()
        assert sorted_mol.labels == sorted(mol.labels)
        # verify coords are consistent with the order mapping
        for sorted_i, orig_i in enumerate(order):
            assert sorted_mol.labels[sorted_i] == mol.labels[orig_i]
            assert np.allclose(sorted_mol.coords[sorted_i], mol.coords[orig_i])


class TestValidateCompatible:
    def test_compatible(self):
        mol = _simple_mol()
        mol2 = mol.with_labels(mol.labels)
        mol.validate_compatible(mol2)  # should not raise

    def test_different_count_raises(self):
        mol = _simple_mol()
        mol2 = Molecule(["C"], np.zeros((1, 3)))
        with pytest.raises(ValueError, match="Atom count"):
            mol.validate_compatible(mol2)

    def test_different_composition_raises(self):
        mol = _simple_mol()
        mol2 = Molecule(["N", "O", "H", "C"], mol.coords.copy())
        with pytest.raises(ValueError, match="Atom type"):
            mol.validate_compatible(mol2)
