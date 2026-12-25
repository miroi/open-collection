import os
import numpy as np
from ase.io import read

def measure_geometry(atoms):
    """Extracts peptide bond lengths, backbone dihedrals, and H-bond distances for chemspider10690."""
    # 0-based indices mapped directly from chemspider10690.mol atom table:
    # O1=0, O2=1, O3=2, N4=3, N5=4, C6=5, C7=6, C8=7, C9=8, H12=11, H15=14, H16=15, H17=16

    # 1. Key Bond Lengths (Angstroms)
    d_co_pep = atoms.get_distance(6, 0)   # C7=O1 (peptide carbonyl)
    d_cn_pep = atoms.get_distance(6, 3)   # C7-N4 (peptide amide bond)
    d_nc_ca2 = atoms.get_distance(3, 5)   # N4-C6 (amide N to C_alpha2)
    d_co_cbx = atoms.get_distance(8, 2)   # C9=O3 (carboxyl carbonyl)
    d_coh_cbx = atoms.get_distance(8, 1)  # C9-O2 (carboxyl hydroxyl)

    # 2. Backbone Torsion Angles (Degrees, wrapped to [-180, 180])
    def wrap_deg(angle):
        return ((angle + 180.0) % 360.0) - 180.0

    # psi_1: N5(4) - C8(7) - C7(6) - N4(3)
    psi_1 = wrap_deg(atoms.get_dihedral(4, 7, 6, 3))
    # omega: C8(7) - C7(6) - N4(3) - C6(5)  (peptide bond planarity: ~180 deg = trans)
    omega = wrap_deg(atoms.get_dihedral(7, 6, 3, 5))
    # phi_2: C7(6) - N4(3) - C6(5) - C9(8)
    phi_2 = wrap_deg(atoms.get_dihedral(6, 3, 5, 8))
    # psi_2: N4(3) - C6(5) - C9(8) - O2(1)
    psi_2 = wrap_deg(atoms.get_dihedral(3, 5, 8, 1))

    # 3. Shortest Intramolecular O...H Non-Bonded Distances (Angstroms)
    # Exclude covalently bonded O2-H17 pair (indices 1 and 16)
    oxygen_indices = [0, 1, 2]
    hydrogen_indices = [9, 10, 11, 12, 13, 14, 15, 16]
    covalent_pairs = {(1, 16)}

    hbonds = []
    for o_idx in oxygen_indices:
        for h_idx in hydrogen_indices:
            if (o_idx, h_idx) in covalent_pairs:
                continue
            dist = atoms.get_distance(o_idx, h_idx)
            hbonds.append((dist, f"O{o_idx+1}...H{h_idx+1}"))

    hbonds.sort(key=lambda x: x[0])
    shortest_oh_dist, shortest_oh_label = hbonds[0]

    # Also track specific N5...H17 (amine N accepting carboxyl H) distance
    d_n5_h17 = atoms.get_distance(4, 16)

    return {
        "C=O(pep)": d_co_pep,
        "C-N(pep)": d_cn_pep,
        "N-Ca2": d_nc_ca2,
        "C=O(cbx)": d_co_cbx,
        "C-O(cbx)": d_coh_cbx,
        "psi1": psi_1,
        "omega": omega,
        "phi2": phi_2,
        "psi2": psi_2,
        "min_OH_dist": shortest_oh_dist,
        "min_OH_pair": shortest_oh_label,
        "N5...H17": d_n5_h17,
    }

def main():
    structures = [
        ("Initial (MOL)", "chemspider10690.mol"),
        ("MMFF94", "chemspider10690_opt_mmff94.xyz"),
        ("MMFF94s", "chemspider10690_opt_mmff94s.xyz"),
        ("GAFF", "chemspider10690_opt_gaff.xyz"),
        ("UFF", "chemspider10690_opt_uff.xyz"),
    ]

    records = []
    for label, path in structures:
        if not os.path.exists(path):
            print(f"Warning: '{path}' not found, skipping.")
            continue
        atoms = read(path)
        metrics = measure_geometry(atoms)
        records.append((label, metrics))

    # Table 1: Bond Lengths
    print("=" * 78)
    print("1. KEY PEPTIDE & CARBOXYL BOND LENGTHS (Å)")
    print("-" * 78)
    print(f"{'Structure':<16} {'C=O(pep)':<11} {'C-N(pep)':<11} {'N-Ca2':<11} {'C=O(cbx)':<11} {'C-O(cbx)':<11}")
    print("-" * 78)
    for label, m in records:
        print(
            f"{label:<16} {m['C=O(pep)']:<11.4f} {m['C-N(pep)']:<11.4f} {m['N-Ca2']:<11.4f} "
            f"{m['C=O(cbx)']:<11.4f} {m['C-O(cbx)']:<11.4f}"
        )

    # Table 2: Backbone Torsion Angles
    print("\n" + "=" * 78)
    print("2. BACKBONE TORSION ANGLES (Degrees, [-180°, +180°])")
    print("-" * 78)
    print(f"{'Structure':<16} {'psi1 (N-C-C-N)':<16} {'omega (C-C-N-C)':<17} {'phi2 (C-N-C-C)':<16} {'psi2 (N-C-C-O)':<16}")
    print("-" * 78)
    for label, m in records:
        print(
            f"{label:<16} {m['psi1']:<16.2f} {m['omega']:<17.2f} "
            f"{m['phi2']:<16.2f} {m['psi2']:<16.2f}"
        )

    # Table 3: Intramolecular Hydrogen Bonds
    print("\n" + "=" * 78)
    print("3. SHORTEST INTRAMOLECULAR HYDROGEN-BOND CONTACTS (Å)")
    print("-" * 78)
    print(f"{'Structure':<16} {'Shortest O...H':<16} {'Atom Pair':<14} {'N5(amine)...H17(OH)':<20}")
    print("-" * 78)
    for label, m in records:
        print(
            f"{label:<16} {m['min_OH_dist']:<16.4f} {m['min_OH_pair']:<14} {m['N5...H17']:<20.4f}"
        )
    print("=" * 78)

if __name__ == "__main__":
    main()

