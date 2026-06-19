"""Tests for core Kabsch RMSD routines."""

import numpy as np
import pytest

from arbalign.core import kabsch_rmsd, kabsch_superpose, rmsd


def _rand_coords(n, seed=0):
    rng = np.random.default_rng(seed)
    return rng.standard_normal((n, 3))


class TestKabschRmsd:
    def test_identical_structures_give_zero(self):
        A = _rand_coords(10)
        assert kabsch_rmsd(A, A) < 1e-10

    def test_pure_translation_gives_zero(self):
        A = _rand_coords(10)
        B = A + np.array([3.0, -1.0, 5.0])
        assert kabsch_rmsd(A, B) < 1e-10

    def test_pure_rotation_gives_zero(self):
        A = _rand_coords(10)
        theta = np.radians(37)
        R = np.array([
            [np.cos(theta), -np.sin(theta), 0],
            [np.sin(theta),  np.cos(theta), 0],
            [0,              0,              1],
        ])
        B = A @ R.T
        assert kabsch_rmsd(A, B) < 1e-9

    def test_symmetric(self):
        A = _rand_coords(10, seed=1)
        B = _rand_coords(10, seed=2)
        assert abs(kabsch_rmsd(A, B) - kabsch_rmsd(B, A)) < 1e-10

    def test_nonzero_for_distinct_structures(self):
        A = _rand_coords(10, seed=1)
        B = _rand_coords(10, seed=2)
        assert kabsch_rmsd(A, B) > 0.1

    def test_handles_reflection(self):
        A = _rand_coords(6, seed=3)
        B = A * np.array([-1, 1, 1])
        r = kabsch_rmsd(A, B)
        assert r >= 0.0


class TestKabschSuperpose:
    def test_superpose_reduces_rmsd(self):
        A = _rand_coords(8, seed=4)
        B = _rand_coords(8, seed=5)
        B_sup = kabsch_superpose(B, A)
        plain = np.sqrt(np.mean(np.sum((A - B_sup) ** 2, axis=1)))
        assert plain < rmsd(A, B)

    def test_superpose_identical_structures(self):
        A = _rand_coords(8)
        B_sup = kabsch_superpose(A, A)
        assert np.allclose(B_sup, A, atol=1e-10)

    def test_superpose_translation(self):
        A = _rand_coords(8)
        B = A + np.array([5.0, 2.0, -3.0])
        B_sup = kabsch_superpose(B, A)
        assert np.allclose(B_sup, A, atol=1e-9)

    def test_superpose_rotation(self):
        A = _rand_coords(8)
        theta = np.radians(120)
        R = np.array([
            [np.cos(theta), -np.sin(theta), 0],
            [np.sin(theta),  np.cos(theta), 0],
            [0,              0,              1],
        ])
        B = A @ R.T
        B_sup = kabsch_superpose(B, A)
        assert np.allclose(B_sup, A, atol=1e-9)


class TestRmsd:
    def test_identical(self):
        A = _rand_coords(5)
        assert rmsd(A, A) == 0.0

    def test_known_value(self):
        A = np.zeros((4, 3))
        B = np.ones((4, 3))
        assert abs(rmsd(A, B) - np.sqrt(3)) < 1e-10
