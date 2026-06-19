"""End-to-end alignment tests."""

import numpy as np
import pytest

from arbalign.align import align
from arbalign.core import kabsch_rmsd
from arbalign.molecule import Molecule


class TestAlignIdentical:
    def test_identical_structures_give_zero_rmsd(self, mol_a):
        result = align(mol_a, mol_a)
        assert result.best_rmsd < 1e-6
        assert result.initial_rmsd < 1e-6

    def test_identical_structures_early_exit(self, mol_a):
        result = align(mol_a, mol_a)
        assert result.swap == (0, 1, 2)
        assert result.reflection == (1, 1, 1)


class TestAlignMolAB:
    """Regression tests against the known ArbAlign result for Mol-A / Mol-B."""

    def test_full_search_improves_rmsd(self, mol_a, mol_b):
        result = align(mol_a, mol_b)
        assert result.best_rmsd < result.initial_rmsd

    def test_full_search_rmsd_approx(self, mol_a, mol_b):
        result = align(mol_a, mol_b)
        # The original ArbAlign paper / README reports ≈ 0.746 Å for this pair.
        assert abs(result.best_rmsd - 0.746) < 0.05

    def test_simple_mode_also_improves(self, mol_a, mol_b):
        result = align(mol_a, mol_b, simple=True)
        assert result.best_rmsd < result.initial_rmsd

    def test_full_better_than_simple(self, mol_a, mol_b):
        full = align(mol_a, mol_b, simple=False)
        simple = align(mol_a, mol_b, simple=True)
        # Full search should be at least as good as simple
        assert full.best_rmsd <= simple.best_rmsd + 1e-9

    def test_aligned_mol_has_correct_shape(self, mol_a, mol_b):
        result = align(mol_a, mol_b)
        assert len(result.aligned) == len(mol_b)
        assert result.aligned.coords.shape == (len(mol_b), 3)

    def test_aligned_mol_preserves_labels(self, mol_a, mol_b):
        result = align(mol_a, mol_b)
        assert result.aligned.labels == mol_b.labels

    def test_aligned_centroid_near_mol_a(self, mol_a, mol_b):
        result = align(mol_a, mol_b)
        # After Kabsch superposition the centroids should match.
        assert np.allclose(result.aligned.coords.mean(axis=0),
                           mol_a.coords.mean(axis=0), atol=1e-6)


class TestAlignNeonClusters:
    """Neon clusters are single-element — simpler assignment problem."""

    def test_neon_full(self, neon_1, neon_2):
        result = align(neon_1, neon_2)
        assert result.best_rmsd >= 0.0
        assert result.best_rmsd < result.initial_rmsd or result.best_rmsd < 1e-6

    def test_neon_simple(self, neon_1, neon_2):
        result = align(neon_1, neon_2, simple=True)
        assert result.best_rmsd >= 0.0


class TestAlignProperties:
    def test_result_repr(self, mol_a, mol_b):
        result = align(mol_a, mol_b)
        assert "AlignResult" in repr(result)
        assert "best=" in repr(result)

    def test_sorted_rmsd_leq_initial_or_not(self, mol_a, mol_b):
        result = align(mol_a, mol_b)
        # The sorted RMSD can go either way; we only assert it's non-negative
        assert result.sorted_rmsd >= 0.0

    def test_incompatible_molecules_raise(self, mol_a):
        mol_c = Molecule(["Ne"] * 5, np.zeros((5, 3)))
        with pytest.raises(ValueError):
            align(mol_a, mol_c)

    def test_verbose_does_not_crash(self, mol_a, mol_b, capsys):
        align(mol_a, mol_b, verbose=True)
        out = capsys.readouterr().out
        assert "RMSD" in out
