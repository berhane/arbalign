"""ArbAlign: optimal RMSD-based alignment of arbitrarily ordered molecular isomers."""

from .align import AlignResult, align
from .molecule import Molecule

__version__ = "2.0.0"
__all__ = ["Molecule", "align", "AlignResult"]
