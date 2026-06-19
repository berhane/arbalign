#!/usr/bin/env python3
"""
genTypes.py

Reads an XYZ file and writes a new XYZ-like file (prefixed with 't-') where
each atom label is replaced by its SYBYL atom type (e.g. C.3, O.2, N.am).
SYBYL types encode hybridization and are used by ArbAlign for type-based
atom matching instead of plain element matching.

Requires: openbabel (pip install openbabel-wheel)

Usage: python3 genTypes.py <file.xyz>
  Eg.: python3 genTypes.py molecule.xyz  ->  writes t-molecule.xyz
"""

import sys
import argparse
from openbabel import openbabel as ob


def gen_types(xyz_file):
    """
    xyz_file - path to input XYZ file

    Reads xyz_file, extracts SYBYL atom types via OpenBabel's Mol2 conversion,
    and writes a new file named 't-<xyz_file>' with SYBYL types as atom labels.
    """
    mol = ob.OBMol()
    conv = ob.OBConversion()
    conv.SetInAndOutFormats('xyz', 'mol2')
    conv.ReadFile(mol, xyz_file)
    mol2_str = conv.WriteString(mol)

    # Parse the @<TRIPOS>ATOM section: fields are
    #   idx  name  x  y  z  sybyl_type  residue_num  residue_name  charge
    sybyl_types = []
    coords = []
    in_atom_section = False
    for line in mol2_str.splitlines():
        if '@<TRIPOS>ATOM' in line:
            in_atom_section = True
            continue
        if in_atom_section and '@<TRIPOS>BOND' in line:
            break
        if in_atom_section:
            parts = line.split()
            if len(parts) > 5:
                sybyl_types.append(parts[5])
                coords.append((parts[2], parts[3], parts[4]))

    with open(xyz_file) as f:
        num_atoms = f.readline().strip()
        title = f.readline().strip()

    out_file = 't-' + xyz_file
    with open(out_file, 'w') as f:
        f.write(num_atoms + '\n')
        f.write(title + '\n')
        for stype, (x, y, z) in zip(sybyl_types, coords):
            f.write('%s %s %s %s\n' % (stype, x, y, z))

    return out_file


def main():
    parser = argparse.ArgumentParser(
        description='Replace atom labels in an XYZ file with SYBYL atom types.')
    parser.add_argument('xyz', metavar='file.xyz', type=str,
                        help='Input XYZ file')
    args = parser.parse_args()
    out = gen_types(args.xyz)
    print('SYBYL-typed file written to ' + out)


if __name__ == '__main__':
    main()
