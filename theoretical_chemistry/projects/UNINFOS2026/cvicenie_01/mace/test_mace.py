import warnings
import torch
from ase.build import molecule
from ase.optimize import BFGS
from mace.calculators import mace_mp

# Silence PyTorch deprecation warnings for cleaner output
warnings.filterwarnings("ignore")

# Use all 6 physical cores of the Phenom II X6
torch.set_num_threads(6)

# 1. Build a slightly distorted water molecule
atoms = molecule("H2O")
atoms.rattle(stdev=0.05, seed=42)

# 2. Attach the cached MACE-MP small model (float64 is recommended for optimization)
atoms.calc = mace_mp(model="small", device="cpu", default_dtype="float64")

print(f"Initial energy: {atoms.get_potential_energy():.6f} eV")

# 3. Relax the geometry until max force < 0.01 eV/Å
opt = BFGS(atoms, logfile=None)
opt.run(fmax=0.01)

print(f"Final energy:   {atoms.get_potential_energy():.6f} eV")
print(f"Max force:      {abs(atoms.get_forces()).max():.6f} eV/Å")
print(f"O-H distance:   {atoms.get_distance(0, 1):.4f} Å")
print(f"H-O-H angle:    {atoms.get_angle(1, 0, 2):.2f}°")

