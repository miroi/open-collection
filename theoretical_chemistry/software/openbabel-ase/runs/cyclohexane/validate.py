#!/usr/bin/env python3
"""
validate.py — Consolidated validation for the Open Babel UFF + ASE cyclohexane example.

Checks performed:
  1. Finite-difference force check (analytic vs. numerical)
  2. Final geometry bond lengths (C-C, C-H) with bond counts
  3. Trajectory sanity (frame count, monotonic energy, fmax trend)
  4. Final structure summary (formula, atom count, energy, fmax)

Usage:
    python validate.py
    python validate.py --traj cyclohexane_uff_opt.traj --xyz cyclohexane_uff_opt.xyz
"""

import argparse
import sys
from pathlib import Path

import numpy as np

from ase.io import read
from ase.calculators.fd import calculate_numerical_forces

# Import the calculator and structure builder from the main script
from run_uff_opt import OpenBabelFFCalculator, smiles_to_atoms


# ---------------------------------------------------------------------------
# 1. Finite-difference force check
# ---------------------------------------------------------------------------
def check_finite_difference(forcefield="uff", smiles="C1CCCCC1", eps=1e-4):
    print("\n[1] Finite-difference force check")
    print("-" * 60)

    atoms = smiles_to_atoms(smiles, steps=5)
    atoms.calc = OpenBabelFFCalculator(forcefield=forcefield)

    f_analytic = atoms.get_forces()
    f_numeric = calculate_numerical_forces(atoms, eps=eps)

    diff_same = np.abs(f_analytic - f_numeric).max()
    diff_opp = np.abs(f_analytic + f_numeric).max()

    print(f"    max |f_analytic - f_numeric| = {diff_same:.3e}")
    print(f"    max |f_analytic + f_numeric| = {diff_opp:.3e}")

    if diff_same < 1e-3:
        print("    PASS: analytic forces match numerical (same sign)")
        return True, "same"
    elif diff_opp < 1e-3:
        print("    FAIL: analytic forces are NEGATED relative to numerical")
        print("          Remove the minus sign in OpenBabelFFCalculator.calculate")
        return False, "opposite"
    else:
        print("    FAIL: analytic forces do not match numerical in either sign")
        print("          Check units, indexing, or force field setup")
        return False, "mismatch"


# ---------------------------------------------------------------------------
# 2. Bond-length verification
# ---------------------------------------------------------------------------
def check_bond_lengths(xyz_path, cc_cutoff=1.8, ch_cutoff=1.3):
    print("\n[2] Bond-length verification")
    print("-" * 60)

    atoms = read(xyz_path)
    d = atoms.get_all_distances()

    # Identify carbon and hydrogen indices
    c_idx = [i for i, n in enumerate(atoms.numbers) if n == 6]
    h_idx = [i for i, n in enumerate(atoms.numbers) if n == 1]

    cc = d[np.ix_(c_idx, c_idx)]
    cc = cc[(cc > 0.1) & (cc < cc_cutoff)]

    ch = d[np.ix_(c_idx, h_idx)]
    ch = ch[ch < ch_cutoff]

    ok = True

    if len(cc) > 0:
        n_cc = len(cc) // 2
        print(f"    C-C bonded: {cc.min():.3f} - {cc.max():.3f} Å  (n={n_cc})")
        if not (1.45 < cc.min() and cc.max() < 1.65):
            print("    WARN: C-C bond lengths outside expected range (1.45-1.65 Å)")
            ok = False
        else:
            print("    PASS: C-C bond lengths in expected range")
    else:
        print("    WARN: no C-C bonds found within cutoff")
        ok = False

    if len(ch) > 0:
        n_ch = len(ch)
        print(f"    C-H bonded: {ch.min():.3f} - {ch.max():.3f} Å  (n={n_ch})")
        if not (1.00 < ch.min() and ch.max() < 1.20):
            print("    WARN: C-H bond lengths outside expected range (1.00-1.20 Å)")
            ok = False
        else:
            print("    PASS: C-H bond lengths in expected range")
    else:
        print("    WARN: no C-H bonds found within cutoff")
        ok = False

    # Topology check for cyclohexane: 6 C-C, 12 C-H
    if len(cc) // 2 == 6 and len(ch) == 12:
        print("    PASS: cyclohexane topology (6 C-C, 12 C-H)")
    else:
        print(f"    WARN: unexpected topology (expected 6 C-C, 12 C-H; "
              f"got {len(cc)//2} C-C, {len(ch)} C-H)")
        ok = False

    return ok


# ---------------------------------------------------------------------------
# 3. Trajectory sanity check
# ---------------------------------------------------------------------------
def check_trajectory(traj_path, fmax_target=0.05):
    print("\n[3] Trajectory sanity check")
    print("-" * 60)

    traj = read(traj_path, index=":")
    n = len(traj)
    print(f"    frames: {n}")

    if n < 2:
        print("    WARN: fewer than 2 frames — optimization may have taken no steps")
        return False

    energies = np.array([a.get_potential_energy() for a in traj])
    fmaxs = np.array([np.abs(a.get_forces()).max() for a in traj])

    de = np.diff(energies)
    n_increase = int(np.sum(de > 1e-6))
    monotonic = n_increase == 0

    print(f"    E0 = {energies[0]:.6f} eV  ->  E_final = {energies[-1]:.6f} eV")
    print(f"    dE = {energies[-1] - energies[0]:+.6f} eV")
    print(f"    fmax: {fmaxs[0]:.4f} -> {fmaxs[-1]:.4f} eV/Å")
    print(f"    energy-increasing steps: {n_increase}/{n-1}")

    ok = True
    if energies[-1] >= energies[0]:
        print("    FAIL: final energy is not lower than initial")
        ok = False
    else:
        print("    PASS: final energy lower than initial")

    if fmaxs[-1] < fmax_target:
        print(f"    PASS: final fmax {fmaxs[-1]:.4f} < target {fmax_target}")
    else:
        print(f"    FAIL: final fmax {fmaxs[-1]:.4f} >= target {fmax_target}")
        ok = False

    if monotonic:
        print("    PASS: energy monotonically decreasing")
    else:
        print(f"    INFO: {n_increase} non-monotonic step(s) (normal BFGS line search)")

    return ok


# ---------------------------------------------------------------------------
# 4. Final structure summary
# ---------------------------------------------------------------------------
def summarize_structure(xyz_path):
    print("\n[4] Final structure summary")
    print("-" * 60)

    atoms = read(xyz_path)
    print(f"    formula   : {atoms.get_chemical_formula()}")
    print(f"    n_atoms   : {len(atoms)}")
    try:
        print(f"    energy    : {atoms.get_potential_energy():.6f} eV")
        print(f"    fmax      : {np.abs(atoms.get_forces()).max():.4f} eV/Å")
    except Exception:
        print("    energy/forces not available in this file")
    return True


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description="Validate ASE + Open Babel UFF example")
    parser.add_argument("--traj", default="cyclohexane_uff_opt.traj",
                        help="trajectory file (default: %(default)s)")
    parser.add_argument("--xyz", default="cyclohexane_uff_opt.xyz",
                        help="final structure file (default: %(default)s)")
    parser.add_argument("--forcefield", default="uff",
                        help="Open Babel force field (default: %(default)s)")
    parser.add_argument("--fmax-target", type=float, default=0.05,
                        help="convergence threshold (default: %(default)s)")
    args = parser.parse_args()

    print("=" * 60)
    print("Consolidated validation: ASE + Open Babel UFF (cyclohexane)")
    print("=" * 60)

    results = {}

    ok_fd, sign = check_finite_difference(forcefield=args.forcefield)
    results["finite_difference"] = ok_fd

    if Path(args.xyz).exists():
        results["bond_lengths"] = check_bond_lengths(args.xyz)
    else:
        print(f"\n[2] Skipped: {args.xyz} not found")
        results["bond_lengths"] = False

    if Path(args.traj).exists():
        results["trajectory"] = check_trajectory(args.traj, args.fmax_target)
    else:
        print(f"\n[3] Skipped: {args.traj} not found")
        results["trajectory"] = False

    if Path(args.xyz).exists():
        summarize_structure(args.xyz)

    # Summary
    print("\n" + "=" * 60)
    print("Summary")
    print("=" * 60)
    for k, v in results.items():
        print(f"  {k:20s}: {'PASS' if v else 'FAIL'}")

    all_ok = all(results.values())
    print("\n" + ("ALL CHECKS PASSED" if all_ok else "SOME CHECKS FAILED"))
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
