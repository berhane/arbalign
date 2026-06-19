"""Shared pytest fixtures."""

import os
import pytest

from arbalign.molecule import Molecule

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")


@pytest.fixture
def mol_a():
    return Molecule.from_xyz(os.path.join(FIXTURES, "Mol-A.xyz"))


@pytest.fixture
def mol_b():
    return Molecule.from_xyz(os.path.join(FIXTURES, "Mol-B.xyz"))


@pytest.fixture
def neon_1():
    return Molecule.from_xyz(os.path.join(FIXTURES, "10-1.xyz"))


@pytest.fixture
def neon_2():
    return Molecule.from_xyz(os.path.join(FIXTURES, "10-2.xyz"))


@pytest.fixture
def xyz_a_path():
    return os.path.join(FIXTURES, "Mol-A.xyz")


@pytest.fixture
def xyz_b_path():
    return os.path.join(FIXTURES, "Mol-B.xyz")
