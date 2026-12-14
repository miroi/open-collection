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

# 1. Experimental gas-phase equilibrium geometry of H2O (NIST: r_e = 0.9578 Å, angle = 104.48°)
r_exp = 0.9578
theta_exp = np.deg2rad(104.48)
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

def evaluate(atoms, energy, elapsed):
    minimize_rotation_and_translation(exp_atoms, atoms)
    rmsd = np.sqrt(np.mean(np.sum((atoms.positions - exp_atoms.positions) ** 2, axis=1)))
    return {
        "r_oh": atoms.get_distance(0, 1),
        "angle": atoms.get_angle(1, 0, 2),
        "rmsd": rmsd,
        "energy": energy,
        "time": elapsed,
    }

results = {}

# --- Method 1: MACE-MP (small, float64) ---
print("Running MACE-MP (small, float64)...")
torch.set_num_threads(6)
atoms_mace = base_atoms.copy()
atoms_mace.calc = mace_mp(model="small", device="cpu", default_dtype="float64")
t0 = time.perf_counter()
BFGS(atoms_mace, logfile=None).run(fmax=0.01)
e_mace = atoms_mace.get_potential_energy()
results["MACE-MP (small)"] = evaluate(atoms_mace, e_mace, time.perf_counter() - t0)

# --- Method 2: MOPAC (PM7) ---
print("Running MOPAC (PM7)...")
atoms_mopac = base_atoms.copy()
atoms_mopac.calc = MOPAC(label="h2o_mopac", method="PM7", task="1SCF GRADIENTS")
t0 = time.perf_counter()
BFGS(atoms_mopac, logfile=None).run(fmax=0.01)
e_mopac = atoms_mopac.get_potential_energy()
results["MOPAC (PM7)"] = evaluate(atoms_mopac, e_mopac, time.perf_counter() - t0)

# --- Method 3: NWChem DFT (B3LYP/6-31G*) on 6 MPI ranks ---
print("Running NWChem (B3LYP/6-31G*, 6 MPI ranks)...")
os.environ["NWCHEM_COMMAND"] = "mpirun -np 6 nwchem"
atoms_dft = base_atoms.copy()
atoms_dft.calc = NWChem(
    label="h2o_nwchem",
    theory="dft",
    xc="b3lyp",
    basis="6-31g*",
    task="optimize",
    driver={"maxiter": 50},
)
t0 = time.perf_counter()
e_dft = atoms_dft.get_potential_energy()
results["NWChem (B3LYP/6-31G*)"] = evaluate(atoms_dft, e_dft, time.perf_counter() - t0)

# --- Print Side-by-Side Comparison Table ---
print("\n" + "=" * 86)
print(f"{'Method':<23} | {'r(O-H) [Å]':<11} | {'∠H-O-H [°]':<11} | {'RMSD [Å]':<10} | {'Energy [eV]':<13} | {'Time [s]':<8}")
print("-" * 86)
print(f"{'Experiment (NIST)':<23} | {r_exp:<11.4f} | {104.48:<11.2f} | {'0.00000':<10} | {'—':<13} | {'—':<8}")
for name, data in results.items():
    print(
        f"{name:<23} | {data['r_oh']:<11.4f} | {data['angle']:<11.2f} | "
        f"{data['rmsd']:<10.5f} | {data['energy']:<13.6f} | {data['time']:<8.2f}"
    )
print("=" * 86)
