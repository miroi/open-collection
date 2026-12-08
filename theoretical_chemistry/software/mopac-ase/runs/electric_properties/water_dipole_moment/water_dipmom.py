import os
import numpy as np

# Set MOPAC path (keep your existing configuration)
os.environ["ASE_MOPAC_COMMAND"] = (
    "/home/miroi/miniconda3/envs/mace_env/bin/mopac PREFIX.mop 2> /dev/null"
)

from ase.build import molecule
from ase.calculators.mopac import MOPAC
from ase.optimize import BFGS
from ase.units import Debye

# Build water molecule
atoms = molecule('H2O')

# Attach MOPAC calculator, PM7 method, with gradients
atoms.calc = MOPAC(label='h2o_opt', method='PM7', task='1SCF GRADIENTS')

# Run geometric optimization
opt = BFGS(atoms, trajectory='h2o_opt.traj')
opt.run(fmax=0.02)

# Read optimized energy and dipole moment
energy = atoms.get_potential_energy()
dipole = atoms.calc.results['dipole']
dipole_magnitude = np.linalg.norm(dipole) / Debye  # Convert back to Debye

# Calculate geometric parameters
positions = atoms.get_positions()
# Assuming atoms[0] is O, atoms[1] and atoms[2] are H
oh1 = np.linalg.norm(positions[1] - positions[0])
oh2 = np.linalg.norm(positions[2] - positions[0])
oh_avg = (oh1 + oh2) / 2.0

# Calculate H-O-H bond angle
v1 = positions[1] - positions[0]
v2 = positions[2] - positions[0]
cos_angle = np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2))
angle_rad = np.arccos(np.clip(cos_angle, -1.0, 1.0))
angle_deg = np.degrees(angle_rad)

# Experimental reference values (gas phase)
exp_oh = 0.9572  # Å [citation:4]
exp_angle = 104.52  # degrees [citation:4]
exp_dipole = 1.85  # D [citation:10][citation:15]

print("=" * 60)
print("MOPAC (PM7) Optimized Geometry and Properties of H2O")
print("=" * 60)
print(f"Energy:              {energy:.4f} eV")
print(f"O-H bond length:     {oh_avg:.4f} Å  (experimental: {exp_oh} Å, deviation: {oh_avg-exp_oh:+.4f} Å)")
print(f"H-O-H bond angle:    {angle_deg:.2f}°  (experimental: {exp_angle}°, deviation: {angle_deg-exp_angle:+.2f}°)")
print(f"Dipole moment:       {dipole_magnitude:.4f} D  (experimental: ~{exp_dipole} D, deviation: {dipole_magnitude-exp_dipole:+.4f} D)")
print("=" * 60)
