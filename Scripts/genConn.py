#!/usr/bin/env python3
"""
genConn.py

Reads an XYZ file and writes a new XYZ-like file (prefixed with 'c-') where
each atom label is replaced by 'Element-MNAcode'.  The MNA code (Multilevel
Neighborhood of Atoms, depth=1) encodes the immediate bonding environment of
each atom and is used by ArbAlign for connectivity-based atom matching.

Requires: openbabel (pip install openbabel-wheel)

Usage: python3 genConn.py <file.xyz>
  Eg.: python3 genConn.py molecule.xyz  ->  writes c-molecule.xyz
"""

import sys
import re
import argparse
from openbabel import openbabel as ob


def gen_conn(xyz_file):
    """
    xyz_file - path to input XYZ file

    Reads xyz_file, generates depth-1 MNA descriptors via OpenBabel, and
    writes a new file named 'c-<xyz_file>' with 'Element-MNAcode' as labels.

    The MNA descriptor characters '(', ')', and '-' are stripped so that the
    label is a compact string of element symbols encoding the neighbourhood
    (e.g. '-O(-C)' becomes 'OC', '-C(-C-O-O)' becomes 'CCOO').
    """
    mol = ob.OBMol()
    conv = ob.OBConversion()
    conv.SetInAndOutFormats('xyz', 'mna')
    conv.AddOption('L', ob.OBConversion.OUTOPTIONS, '1')
    conv.ReadFile(mol, xyz_file)
    mna_str = conv.WriteString(mol)

    # Skip comment lines; strip ()- from each descriptor
    mna_codes = []
    for line in mna_str.splitlines():
        if line.startswith('#') or not line.strip():
            continue
        mna_codes.append(re.sub(r'[()-]', '', line.strip()))

    with open(xyz_file) as f:
        lines = f.readlines()

    num_atoms = lines[0].strip()
    title = lines[1].strip()
    atom_lines = []
    for line in lines[2:]:
        parts = line.split()
        if parts:
            atom_lines.append((parts[0], parts[1], parts[2], parts[3]))

    out_file = 'c-' + xyz_file
    with open(out_file, 'w') as f:
        f.write(num_atoms + '\n')
        f.write(title + '\n')
        for (element, x, y, z), mna in zip(atom_lines, mna_codes):
            label = '%s-%s' % (element, mna)
            f.write('%s\t %s\t %s\t %s\n' % (label, x, y, z))

    return out_file


def main():
    parser = argparse.ArgumentParser(
        description='Replace atom labels in an XYZ file with MNA connectivity codes.')
    parser.add_argument('xyz', metavar='file.xyz', type=str,
                        help='Input XYZ file')
    args = parser.parse_args()
    out = gen_conn(args.xyz)
    print('Connectivity-typed file written to ' + out)


if __name__ == '__main__':
    main()
