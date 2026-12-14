import os
import time
import warnings
import numpy as np
import torch
from ase import Atoms
from ase.build import molecule, minimize_rotation_and_translation
from ase.optimize import BFGS
from ase.calculators.mopac import MOPAC
from ase.calculators.nwchem import NWChem
from mace.calculators import mace_mp

warnings.filterwarnings("ignore")

# Automatically detect physical cores (6 on AMD Phenom II X6)
n_cores = os.cpu_count() or 6
print(f"Detected {n_cores} CPU cores.\n")

# 1. Experimental gas-phase equilibrium geometry of H2O (NIST: r_e = 0.9578 Å, angle = 104.48°)
r_exp = 0.9578
ang_exp = 104.48
theta_exp = np.deg2rad(ang_exp)
exp_atoms = Atoms(
    "OH2",
    positions=[
        [0.0, 0.0, 0.0],
        [0.0,  r_exp * np.sin(theta_exp / 2), -r_exp * np.cos(theta_exp / 2)],
        [0.0, -r_exp * np.sin(theta_exp / 2), -r_exp * np.cos(theta_exp / 2)],
    ],
)

# 2. Identical rattled starting geometry for all three methods
base_atoms = molecule("H2O")
base_atoms.rattle(stdev=0.05, seed=42)

def evaluate(atoms, elapsed):
    minimize_rotation_and_translation(exp_atoms, atoms)
    rmsd = np.sqrt(np.mean(np.sum((atoms.positions - exp_atoms.positions) ** 2, axis=1)))
    r_oh = atoms.get_distance(0, 1)
    angle = atoms.get_angle(1, 0, 2)
    r_dev = ((r_oh - r_exp) / r_exp) * 100.0
    ang_dev = ((angle - ang_exp) / ang_exp) * 100.0
    return {
        "r_oh": r_oh,
        "r_dev": r_dev,
        "angle": angle,
        "ang_dev": ang_dev,
        "rmsd": rmsd,
        "time": elapsed,
    }

results = {}

# --- Method 1: MACE-MP (small, float64) using all OpenMP/PyTorch threads ---
print(f"Running MACE-MP (small, float64) on {n_cores} threads...")
os.environ["OMP_NUM_THREADS"] = str(n_cores)
torch.set_num_threads(n_cores)
atoms_mace = base_atoms.copy()
atoms_mace.calc = mace_mp(model="small", device="cpu", default_dtype="float64")
t0 = time.perf_counter()
BFGS(atoms_mace, logfile=None).run(fmax=0.01)
results["MACE-MP (small)"] = evaluate(atoms_mace, time.perf_counter() - t0)

# --- Method 2: MOPAC (PM7) using all OpenMP threads ---
print(f"Running MOPAC (PM7) on {n_cores} threads...")
os.environ["OMP_NUM_THREADS"] = str(n_cores)
atoms_mopac = base_atoms.copy()
atoms_mopac.calc = MOPAC(label="h2o_mopac", method="PM7", task=f"1SCF GRADIENTS THREADS={n_cores}")
t0 = time.perf_counter()
BFGS(atoms_mopac, logfile=None).run(fmax=0.01)
results["MOPAC (PM7)"] = evaluate(atoms_mopac, time.perf_counter() - t0)

# --- Method 3: NWChem DFT (B3LYP/6-31G*) using MPI ranks with 1 OpenMP thread each ---
print(f"Running NWChem (B3LYP/6-31G*) on {n_cores} MPI ranks...")
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["NWCHEM_COMMAND"] = f"mpirun -np {n_cores} nwchem"
atoms_dft = base_atoms.copy()
atoms_dft.calc = NWChem(
    label="h2o_nwchem",
    theory="dft",
    xc="b3lyp",
    basis="6-31g*",
    task="gradient",
)
t0 = time.perf_counter()
BFGS(atoms_dft, logfile=None).run(fmax=0.01)
results["NWChem (B3LYP/6-31G*)"] = evaluate(atoms_dft, time.perf_counter() - t0)

# --- Print Side-by-Side Comparison Table ---
header = (
    f"{'Method':<23} | {'r(O-H) [Å]':<10} | {'Δr [%]':<9} | "
    f"{'∠H-O-H [°]':<10} | {'Δ∠ [%]':<9} | {'RMSD [Å]':<9} | {'Time [s]':<8}"
)
sep = "-" * len(header)
print("\n" + "=" * len(header))
print(header)
print(sep)
print(
    f"{'Experiment (NIST)':<23} | {r_exp:<10.4f} | {'0.00':<9} | "
    f"{ang_exp:<10.2f} | {'0.00':<9} | {'0.00000':<9} | {'—':<8}"
)
for name, data in results.items():
    print(
        f"{name:<23} | {data['r_oh']:<10.4f} | {data['r_dev']:<+9.2f} | "
        f"{data['angle']:<10.2f} | {data['ang_dev']:<+9.2f} | "
        f"{data['rmsd']:<9.5f} | {data['time']:<8.2f}"
    )
print("=" * len(header))
