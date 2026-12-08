import os
import re
import numpy as np

os.environ["ASE_MOPAC_COMMAND"] = (
    "/home/miroi/miniconda3/envs/mace_env/bin/mopac PREFIX.mop > /dev/null 2>&1"
)

from ase.build import molecule
from ase.calculators.mopac import MOPAC
from ase.optimize import BFGS
from ase.units import Debye, kcal, mol

# Experimental references
EXP_OH = 0.9572          # Å
EXP_ANGLE = 104.52       # degrees
EXP_DIPOLE = 1.85        # D
EXP_HOF_KCAL = -57.79    # kcal/mol (NIST: -241.826 kJ/mol)
EXP_ENTROPY = 188.83     # J/(mol·K) (NIST-JANAF, ideal gas)
EXP_FREQS = [1595, 3657, 3756]  # cm-1

SCALE_OH = 0.01
SCALE_ANGLE = 1.0
SCALE_DIPOLE = 0.1

METHODS = ['AM1', 'PM3', 'RM1', 'PM6', 'PM7']


def parse_thermo_from_out(outfile):
    """Parse MOPAC .out file for HOF, entropy, and vibrational frequencies."""
    with open(outfile) as f:
        text = f.read()

    hof = None
    entropy = None
    freqs = []

    # Heat of formation (kcal/mol)
    m = re.search(r'FINAL HEAT OF FORMATION\s*=\s*(-?\d+\.\d+)\s*KCAL/MOL', text)
    if m:
        hof = float(m.group(1))

    # Total entropy (cal/mol/K) -> convert to J/mol/K
    m = re.search(r'TOTAL\s+(\d+\.\d+)\s+(\d+\.\d+)\s+(\d+\.\d+)\s+(\d+\.\d+)', text)
    if m:
        # The columns are typically: TRANSLATIONAL ROTATIONAL VIBRATIONAL TOTAL
        entropy_cal = float(m.group(4))
        entropy = entropy_cal * 4.184

    # Vibrational frequencies (cm-1)
    for match in re.finditer(r'FREQ\.\s+(\d+\.\d+)', text):
        f_val = float(match.group(1))
        if f_val > 50:  # skip trivial modes
            freqs.append(f_val)

    return hof, entropy, sorted(freqs)


def analyze_water(method):
    """Optimize + FORCE calculation for H2O."""
    # Step 1: Geometry optimization
    atoms = molecule('H2O')
    atoms.calc = MOPAC(label=f'h2o_{method.lower()}_opt',
                       method=method,
                       task='1SCF GRADIENTS')
    opt = BFGS(atoms, logfile=f'h2o_{method.lower()}_opt.log')
    opt.run(fmax=0.02)

    # Geometry
    pos = atoms.get_positions()
    oh = (np.linalg.norm(pos[1] - pos[0])
          + np.linalg.norm(pos[2] - pos[0])) / 2.0
    v1 = pos[1] - pos[0]
    v2 = pos[2] - pos[0]
    cos_a = np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2))
    angle = np.degrees(np.arccos(np.clip(cos_a, -1.0, 1.0)))

    # Dipole from optimization run
    dipole = np.linalg.norm(atoms.calc.results['dipole']) / Debye
    hof = atoms.calc.results.get('final_hof', np.nan) / kcal * mol  # eV -> kcal/mol

    # Step 2: FORCE calculation for vibrations/thermo
    # Use optimized coordinates, write new input with FORCE keyword
    force_label = f'h2o_{method.lower()}_force'
    atoms.calc = MOPAC(label=force_label,
                       method=method,
                       task='FORCE')
    atoms.get_potential_energy()  # triggers the calculation

    force_hof, entropy, freqs = parse_thermo_from_out(f'{force_label}.out')

    # Use HOF from FORCE run if available (more complete)
    if force_hof is not None:
        hof = force_hof

    return hof, oh, angle, dipole, entropy, freqs


# Run all methods
rows = []
for method in METHODS:
    print(f"Running {method} (opt + force) ...", end=" ", flush=True)
    try:
        hof, oh, ang, dip, ent, freqs = analyze_water(method)
        rows.append((method, hof, oh, ang, dip, ent, freqs))
        print("done")
    except Exception as exc:
        rows.append((method, None, None, None, None, None, []))
        print(f"FAILED ({exc})")

# Compute normalized RMS (geometry + dipole only)
scored = []
for method, hof, oh, ang, dip, ent, freqs in rows:
    if hof is None:
        scored.append((method, hof, oh, ang, dip, ent, freqs, None))
        continue
    rms = np.sqrt(((oh - EXP_OH) / SCALE_OH) ** 2
                + ((ang - EXP_ANGLE) / SCALE_ANGLE) ** 2
                + ((dip - EXP_DIPOLE) / SCALE_DIPOLE) ** 2) / np.sqrt(3)
    scored.append((method, hof, oh, ang, dip, ent, freqs, rms))

scored.sort(key=lambda r: (r[7] is None, r[7] if r[7] is not None else 0.0))

# Print table
header = (f"{'Rank':<5} {'Method':<6} {'HOF(kcal)':>10} {'ΔHOF':>8} "
          f"{'O-H(Å)':>8} {'Angle(°)':>8} {'Dipole(D)':>10} "
          f"{'S(J/molK)':>10} {'RMS':>6}")
sep = "-" * len(header)

print()
print("=" * len(header))
print("MOPAC Hamiltonian Comparison for H2O")
print(f"  Exp: HOF={EXP_HOF_KCAL} kcal/mol, S={EXP_ENTROPY} J/molK")
print(f"       O-H={EXP_OH} Å, Angle={EXP_ANGLE}°, Dipole={EXP_DIPOLE} D")
print(f"  Vibrational freqs (exp): {EXP_FREQS} cm-1")
print("=" * len(header))
print(header)
print(sep)

rank = 0
for method, hof, oh, ang, dip, ent, freqs, rms in scored:
    if hof is None:
        print(f"{'-':<5} {method:<6} {'failed':>10}")
        continue
    rank += 1
    d_hof = hof - EXP_HOF_KCAL
    s_str = f"{ent:.1f}" if ent is not None else "n/a"
    print(f"{rank:<5} {method:<6} {hof:>10.2f} {d_hof:>+8.2f} "
          f"{oh:>8.4f} {ang:>8.2f} {dip:>10.4f} {s_str:>10} {rms:>6.3f}")

print("=" * len(header))

# Print vibrational frequencies comparison
print("\nVibrational Frequencies (cm-1)")
print(f"{'Method':<6} {'ν1':>10} {'ν2':>10} {'ν3':>10}")
print("-" * 40)
print(f"{'Exp':<6} {EXP_FREQS[0]:>10} {EXP_FREQS[1]:>10} {EXP_FREQS[2]:>10}")
for method, hof, oh, ang, dip, ent, freqs, rms in scored:
    if hof is None:
        continue
    f_str = [f"{x:.0f}" for x in freqs[:3]] if len(freqs) >= 3 else ["n/a"]*3
    print(f"{method:<6} {f_str[0]:>10} {f_str[1]:>10} {f_str[2]:>10}")
