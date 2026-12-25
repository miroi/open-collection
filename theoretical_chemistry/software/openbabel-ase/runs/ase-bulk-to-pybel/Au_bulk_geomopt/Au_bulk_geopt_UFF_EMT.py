#
# Au bulk: UFF (OpenBabel, non-PBC) vs EMT (ASE, PBC-aware) vs experiment
#
# Experimental lattice constant of Au (fcc) at 300 K: a = 4.078 A
#

import io
import numpy as np
from ase.build import bulk
from ase.io import write, read
from ase.calculators.emt import EMT
from ase.optimize import BFGS
from openbabel import pybel
from openbabel import openbabel as ob

A_EXP = 4.078  # Angstrom, experimental (300 K)
INIT_A = 4.08  # initial guess (matches experiment closely)

print("=" * 60)
print("Au bulk lattice + geometry optimization comparison")
print("=" * 60)
print(f"Experimental a (300 K): {A_EXP} A\n")

# ------------------------------------------------------------------
# Part 1: EMT (PBC-aware) - find equilibrium lattice constant
# ------------------------------------------------------------------
print("--- Part 1: EMT equilibrium lattice constant (PBC-aware) ---")

def emt_energy_per_atom(a):
    """Energy per atom for fcc Au at lattice constant a."""
    atoms = bulk('Au', 'fcc', a=a, cubic=True)
    atoms.calc = EMT()
    return atoms.get_potential_energy() / len(atoms)

# Scan a range of lattice constants
a_values = np.linspace(3.9, 4.3, 21)
e_values = np.array([emt_energy_per_atom(a) for a in a_values])

# Fit parabola to the minimum for a precise estimate
coeffs = np.polyfit(a_values, e_values, 2)
a_emt = -coeffs[1] / (2 * coeffs[0])
e_min = np.polyval(coeffs, a_emt)

print(f"EMT equilibrium a:  {a_emt:.4f} A")
print(f"EMT min energy:     {e_min:.4f} eV/atom")
print(f"Error vs experiment: {abs(a_emt - A_EXP) / A_EXP * 100:.2f}%\n")

# ------------------------------------------------------------------
# Part 2: EMT full geometry + cell optimization (2x2x2 supercell)
# ------------------------------------------------------------------
print("--- Part 2: EMT geometry optimization (2x2x2 supercell) ---")

atoms = bulk('Au', 'fcc', a=INIT_A, cubic=True).repeat((2, 2, 2))
print(f"Supercell atoms: {len(atoms)}")
print(f"Initial lattice a: {INIT_A} A  (cell a = {atoms.cell.cellpar()[0]:.2f} A)")

atoms.calc = EMT()
opt = BFGS(atoms, logfile=None)
opt.run(fmax=0.01)

a_emt_opt = atoms.cell.cellpar()[0] / 2.0  # divide by 2 for 2x2x2 repeat
print(f"EMT optimized lattice a: {a_emt_opt:.4f} A")
print(f"Error vs experiment:     {abs(a_emt_opt - A_EXP) / A_EXP * 100:.2f}%")
print(f"Final energy:            {atoms.get_potential_energy() / len(atoms):.4f} eV/atom\n")

write("Au_bulk_emt_optimized.extxyz", atoms, format="extxyz")
print("Wrote Au_bulk_emt_optimized.extxyz")

# ------------------------------------------------------------------
# Part 3: OpenBabel UFF (non-PBC-aware) - for comparison
# ------------------------------------------------------------------
print("\n--- Part 3: OpenBabel UFF optimization (non-PBC-aware) ---")
print("NOTE: OpenBabel UFF does NOT use periodic boundary conditions.")
print("      This is shown only for comparison; it is NOT valid for crystals.\n")

# Convert ASE structure to Pybel via CIF
cif_buffer = io.BytesIO()
write(cif_buffer, atoms, format='cif')
cif_string = cif_buffer.getvalue().decode('utf-8')
mol = pybel.readstring("cif", cif_string)

if mol.unitcell:
    print(f"Pybel unit cell a: {mol.unitcell.GetA():.2f} A")
    print(f"Pybel atoms:       {len(mol.atoms)}")

ff = ob.OBForceField.FindForceField("UFF")
if not ff.Setup(mol.OBMol):
    print("ERROR: UFF setup failed")
else:
    ff.ConjugateGradients(500, 1.0e-4)
    ff.GetCoordinates(mol.OBMol)
    print("UFF optimization completed")

# RMS displacement from initial positions (shows crystal distortion)
init_coords = atoms.get_positions()
opt_coords = np.array([atom.coords for atom in mol.atoms])
rmsd = np.sqrt(np.mean(np.sum((opt_coords - init_coords) ** 2, axis=1)))
print(f"UFF RMS displacement: {rmsd:.4f} A")
print("(Large RMSD => UFF distorts the crystal; PBC is missing)\n")

mol.write("cif", "Au_bulk_uff_optimized.cif", overwrite=True)
print("Wrote Au_bulk_uff_optimized.cif\n")

# ------------------------------------------------------------------
# Part 4: Summary comparison
# ------------------------------------------------------------------
print("=" * 60)
print("SUMMARY")
print("=" * 60)
print(f"{'Method':<25} {'a (A)':>10} {'Error vs exp':>15}")
print("-" * 60)
print(f"{'Experiment (300 K)':<25} {A_EXP:>10.4f} {'---':>15}")
print(f"{'EMT (scan minimum)':<25} {a_emt:>10.4f} "
      f"{abs(a_emt - A_EXP) / A_EXP * 100:>14.2f}%")
print(f"{'EMT (full opt)':<25} {a_emt_opt:>10.4f} "
      f"{abs(a_emt_opt - A_EXP) / A_EXP * 100:>14.2f}%")
print(f"{'UFF (OpenBabel, no PBC)':<25} {'N/A':>10} {'not valid (RMSD '
      f'{rmsd:.2f} A)':>15}")
print("=" * 60)


