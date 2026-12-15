import warnings
from importlib.metadata import PackageNotFoundError, version

import numpy as np
import torch
from ase import Atoms
from ase.build import molecule, minimize_rotation_and_translation
from ase.optimize import BFGS
from mace.calculators import mace_mp

warnings.filterwarnings("ignore")
torch.set_num_threads(6)

# 0. Print versions of the main software packages
try:
    mace_version = version("mace-torch")
except PackageNotFoundError:
    mace_version = "unknown (distribution 'mace-torch' not found)"

print("=== Software Versions ===")
print(f"ASE:  {__import__('ase').__version__}")
print(f"MACE: {mace_version}")
print(f"torch: {torch.__version__}")
print()

# 1. Define experimental gas-phase equilibrium geometry of H2O (NIST: r_e = 0.9578 Å, angle = 104.48°)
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

# 2. Build a distorted starting structure and optimize with MACE-MP (float64)
atoms = molecule("H2O")
atoms.rattle(stdev=0.05, seed=42)
atoms.calc = mace_mp(model="small", device="cpu", default_dtype="float64")

opt = BFGS(atoms, logfile=None)
opt.run(fmax=0.01)

# 3. Align MACE coordinates onto experimental coordinates in-place and compute RMSD
minimize_rotation_and_translation(exp_atoms, atoms)
rmsd = np.sqrt(np.mean(np.sum((atoms.positions - exp_atoms.positions) ** 2, axis=1)))

# 4. Compare internal coordinates and aligned Cartesian positions
r_mace = atoms.get_distance(0, 1)
angle_mace = atoms.get_angle(1, 0, 2)

print(f"Final Energy: {atoms.get_potential_energy():.6f} eV\n")
print("=== Internal Coordinates (MACE vs. Exp) ===")
print(f"O-H bond:  {r_mace:.4f} Å  (Exp: {r_exp:.4f} Å | Diff: {r_mace - r_exp:+.4f} Å)")
print(f"H-O-H ang: {angle_mace:.2f}°   (Exp: 104.48°  | Diff: {angle_mace - 104.48:+.2f}°)\n")

print("=== Aligned Cartesian Coordinates (Å) ===")
print(f"All-atom RMSD: {rmsd:.5f} Å\n")
for i, sym in enumerate(atoms.get_chemical_symbols()):
    p_m = atoms.positions[i]
    p_e = exp_atoms.positions[i]
    print(
        f"{sym}{i}: MACE=({p_m[0]:+.4f}, {p_m[1]:+.4f}, {p_m[2]:+.4f}) | "
        f"Exp=({p_e[0]:+.4f}, {p_e[1]:+.4f}, {p_e[2]:+.4f})"
    )

