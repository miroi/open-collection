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

# Normalization scales ("acceptable error" per quantity)
SCALE_OH = 0.01       # Å
SCALE_ANGLE = 1.0     # degrees
SCALE_DIPOLE = 0.1    # D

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

# Compute normalized RMS error for each successful method
scored = []
for method, e, oh, ang, dip in rows:
    if e is None:
        scored.append((method, e, oh, ang, dip, None))
        continue
    rms = np.sqrt(((oh - EXP_OH) / SCALE_OH) ** 2
                + ((ang - EXP_ANGLE) / SCALE_ANGLE) ** 2
                + ((dip - EXP_DIPOLE) / SCALE_DIPOLE) ** 2) / np.sqrt(3)
    scored.append((method, e, oh, ang, dip, rms))

# Sort: successful methods by RMS ascending, failures at the end
scored.sort(key=lambda r: (r[5] is None, r[5] if r[5] is not None else 0.0))

# Print comparison table
header = (f"{'Rank':<5} {'Method':<8} {'Energy(eV)':>12} {'O-H(Å)':>10} {'ΔO-H':>10} "
          f"{'Angle(°)':>10} {'ΔAngle':>10} {'Dipole(D)':>12} {'ΔDipole':>10} {'RMS':>8}")
sep = "-" * len(header)

print()
print("=" * len(header))
print("MOPAC Hamiltonian Comparison for H2O (experimental references)")
print(f"  O-H = {EXP_OH} Å,  Angle = {EXP_ANGLE}°,  Dipole = {EXP_DIPOLE} D")
print(f"  RMS = sqrt( (ΔOH/{SCALE_OH})² + (ΔAngle/{SCALE_ANGLE})² + (ΔDipole/{SCALE_DIPOLE})² ) / sqrt(3)")
print("=" * len(header))
print(header)
print(sep)

rank = 0
for method, e, oh, ang, dip, rms in scored:
    if e is None:
        print(f"{'-':<5} {method:<8} {'calculation failed':>12}")
        continue
    rank += 1
    print(f"{rank:<5} {method:<8} {e:>12.4f} {oh:>10.4f} {oh-EXP_OH:>+10.4f} "
          f"{ang:>10.2f} {ang-EXP_ANGLE:>+10.2f} "
          f"{dip:>12.4f} {dip-EXP_DIPOLE:>+10.4f} {rms:>8.3f}")

print("=" * len(header))
