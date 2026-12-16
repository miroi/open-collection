import os
import shutil
import subprocess
import ase
from ase.build import molecule
from ase.calculators.mopac import MOPAC


def check_installation():
    print("=== 1. Environment & Binary Location ===")
    mopac_path = shutil.which("mopac")
    print(f"ASE version    : {ase.__version__}")
    print(f"MOPAC binary   : {mopac_path}")

    if not mopac_path:
        raise FileNotFoundError("MOPAC executable not found in PATH.")

    print("\n=== 2. MOPAC Version Info ===")
    ver_proc = subprocess.run(
        [mopac_path, "--version"], capture_output=True, text=True
    )
    print(ver_proc.stdout.strip() or ver_proc.stderr.strip())

    print("\n=== 3. Linked Shared Libraries (ldd) ===")
    ldd_proc = subprocess.run(["ldd", mopac_path], capture_output=True, text=True)
    if ldd_proc.returncode == 0:
        for line in ldd_proc.stdout.strip().splitlines():
            print(f"  {line.strip()}")
    else:
        print("  Could not run ldd:", ldd_proc.stderr.strip())


def run_test_calculation():
    print("\n=== 4. Test Calculation (H2O PM7 Optimization) ===")
    label = "mopac_install_test"
    atoms = molecule("H2O")

    # MOPAC optimizes by default; GRADIENTS prints forces for ASE,
    # and dipole moments are printed automatically without the DIPOLE keyword.
    calc = MOPAC(label=label, method="PM7", task="EF GRADIENTS")
    atoms.calc = calc

    # Trigger calculation and extract ASE properties
    energy = atoms.get_potential_energy()
    forces = atoms.get_forces()
    dipole = atoms.get_dipole_moment()

    # Note: MOPAC internal optimization updates coordinates in calc.atoms,
    # while the input `atoms` object keeps initial coordinates unless updated.
    opt_atoms = calc.atoms
    oh_bond = opt_atoms.get_distance(0, 1)
    hoh_angle = opt_atoms.get_angle(1, 0, 2)

    print(f"Potential Energy : {energy:.6f} eV")
    print(f"Max Force        : {abs(forces).max():.6f} eV/Ang")
    print(f"Dipole Moment    : {dipole} (e*Ang)")
    print(f"Opt O-H Distance : {oh_bond:.4f} Ang")
    print(f"Opt H-O-H Angle  : {hoh_angle:.2f} deg")

    # Extract specific properties from the calculator results dictionary
    print("\n=== 5. Raw MOPAC Results Dictionary ===")
    for key, val in calc.results.items():
        if key != "forces":
            print(f"  {key}: {val}")

    # Clean up generated MOPAC files
    for ext in (".mop", ".out", ".arc"):
        fname = label + ext
        if os.path.exists(fname):
            os.remove(fname)
    print("\nCleanup complete.")


if __name__ == "__main__":
    check_installation()
    run_test_calculation()

