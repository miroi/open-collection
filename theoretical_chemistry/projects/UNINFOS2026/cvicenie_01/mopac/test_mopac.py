import os
import time
import numpy as np
from ase.build import molecule, minimize_rotation_and_translation
from ase.calculators.mopac import MOPAC
from ase.optimize import BFGS

# Use all available CPU cores (6 on Phenom II X6)
n_cores = os.cpu_count() or 6
os.environ["OMP_NUM_THREADS"] = str(n_cores)

# 1. Experimental gas-phase structure of trans-ethanol (CCCBDB / Harmony et al.)
# Atom ordering in ASE's molecule("CH3CH2OH"): C0(methyl) - C1(methylene) - O2 - H3(hydroxyl) - H4..H8
exp_params = {
    "r(C-C) [Å]": 1.512,
    "r(C-O) [Å]": 1.425,
    "r(O-H) [Å]": 0.945,
    "∠C-C-O [°]": 107.8,
    "∠C-O-H [°]": 108.5,
}

# Reference experimental geometry for Cartesian RMSD alignment
exp_atoms = molecule("CH3CH2OH")

# 2. Build a rattled starting structure and attach MOPAC (PM7)
atoms = molecule("CH3CH2OH")
atoms.rattle(stdev=0.05, seed=42)

atoms.calc = MOPAC(
    label="ethanol_mopac",
    method="PM7",
    task=f"1SCF GRADIENTS THREADS={n_cores}",
)

print(f"Running MOPAC (PM7) optimization on {n_cores} threads...")
t0 = time.perf_counter()
opt = BFGS(atoms, logfile=None)
opt.run(fmax=0.01)
elapsed = time.perf_counter() - t0

# 3. Align optimized geometry onto reference coordinates in-place and compute RMSD
minimize_rotation_and_translation(exp_atoms, atoms)
rmsd = np.sqrt(np.mean(np.sum((atoms.positions - exp_atoms.positions) ** 2, axis=1)))

# 4. Extract calculated internal coordinates (C0, C1, O2, H3)
calc_params = {
    "r(C-C) [Å]": atoms.get_distance(0, 1),
    "r(C-O) [Å]": atoms.get_distance(1, 2),
    "r(O-H) [Å]": atoms.get_distance(2, 3),
    "∠C-C-O [°]": atoms.get_angle(0, 1, 2),
    "∠C-O-H [°]": atoms.get_angle(1, 2, 3),
}

# 5. Print summary and comparison table
print(f"\nConverged in {opt.nsteps} BFGS steps ({elapsed:.2f} s) | All-atom RMSD: {rmsd:.5f} Å\n")
header = f"{'Parameter':<14} | {'MOPAC (PM7)':<12} | {'Experiment':<12} | {'Diff':<10} | {'Dev [%]':<9}"
print("=" * len(header))
print(header)
print("-" * len(header))
for key, exp_val in exp_params.items():
    calc_val = calc_params[key]
    diff = calc_val - exp_val
    pct = (diff / exp_val) * 100.0
    print(f"{key:<14} | {calc_val:<12.4f} | {exp_val:<12.4f} | {diff:<+10.4f} | {pct:<+9.2f}")
print("=" * len(header))

