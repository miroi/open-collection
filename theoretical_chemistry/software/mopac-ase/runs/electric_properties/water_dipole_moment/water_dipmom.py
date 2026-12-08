import os
import numpy as np

os.environ["ASE_MOPAC_COMMAND"] = (
    "/home/miroi/miniconda3/envs/mace_env/bin/mopac PREFIX.mop > /dev/null 2>&1"
)

from ase.build import molecule
from ase.calculators.mopac import MOPAC
from ase.optimize import BFGS
from ase.units import Debye

# Experimental reference values for gas-phase H2O
EXP_OH = 0.9572       # Å
EXP_ANGLE = 104.52    # degrees
EXP_DIPOLE = 1.85     # D

METHODS = ['AM1', 'PM3', 'RM1', 'PM6', 'PM7']


def analyze_water(method):
    """Optimize H2O with given MOPAC Hamiltonian and return properties."""
    atoms = molecule('H2O')
    atoms.calc = MOPAC(label=f'h2o_{method.lower()}',
                       method=method,
                       task='1SCF GRADIENTS')

    opt = BFGS(atoms, logfile=f'h2o_{method.lower()}_bfgs.log')
    opt.run(fmax=0.02)

    energy = atoms.get_potential_energy()
    dipole = np.linalg.norm(atoms.calc.results['dipole']) / Debye

    pos = atoms.get_positions()
    oh = (np.linalg.norm(pos[1] - pos[0])
          + np.linalg.norm(pos[2] - pos[0])) / 2.0

    v1 = pos[1] - pos[0]
    v2 = pos[2] - pos[0]
    cos_a = np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2))
    angle = np.degrees(np.arccos(np.clip(cos_a, -1.0, 1.0)))

    return energy, oh, angle, dipole


# Collect results
rows = []
for method in METHODS:
    print(f"Running {method} ...", end=" ", flush=True)
    try:
        e, oh, ang, dip = analyze_water(method)
        rows.append((method, e, oh, ang, dip))
        print("done")
    except Exception as exc:
        rows.append((method, None, None, None, None))
        print(f"FAILED ({exc})")

# Print comparison table
header = f"{'Method':<8} {'Energy(eV)':>12} {'O-H(Å)':>10} {'ΔO-H':>10} {'Angle(°)':>10} {'ΔAngle':>10} {'Dipole(D)':>12} {'ΔDipole':>10}"
sep = "-" * len(header)

print()
print("=" * len(header))
print("MOPAC Hamiltonian Comparison for H2O (experimental references)")
print(f"  O-H = {EXP_OH} Å,  Angle = {EXP_ANGLE}°,  Dipole = {EXP_DIPOLE} D")
print("=" * len(header))
print(header)
print(sep)

for method, e, oh, ang, dip in rows:
    if e is None:
        print(f"{method:<8} {'calculation failed':>12}")
        continue
    print(f"{method:<8} {e:>12.4f} {oh:>10.4f} {oh-EXP_OH:>+10.4f} "
          f"{ang:>10.2f} {ang-EXP_ANGLE:>+10.2f} "
          f"{dip:>12.4f} {dip-EXP_DIPOLE:>+10.4f}")

print("=" * len(header))
