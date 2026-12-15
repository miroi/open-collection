import os
import shutil
import time
import numpy as np
from ase.build import molecule
from ase.calculators.nwchem import NWChem
from ase.optimize import BFGS
from ase.vibrations import Vibrations

# Allocate 6 MPI ranks (1 OpenMP thread per rank) for AMD Phenom II X6
n_cores = os.cpu_count() or 6
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["NWCHEM_COMMAND"] = f"mpirun -np {n_cores} nwchem"

# 1. NIST experimental gas-phase values for H2 (r_e = 0.7414 Å, harmonic ω_e = 4401.2 cm^-1)
r_exp = 0.7414
freq_exp = 4401.2

# 2. Build a slightly stretched H2 molecule and attach NWChem (B3LYP/6-31G*)
atoms = molecule("H2")
atoms.set_distance(0, 1, 0.80)

atoms.calc = NWChem(
    label="h2_nwchem",
    theory="dft",
    xc="b3lyp",
    basis="6-31g*",
    task="gradient",
)

print(f"Running NWChem (B3LYP/6-31G*) on {n_cores} MPI ranks for H2...")
t0 = time.perf_counter()

# 3. Geometry optimization
opt_traj = "h2_optimization.traj"
opt = BFGS(atoms, trajectory=opt_traj, logfile=None)
opt.run(fmax=0.005)
r_calc = atoms.get_distance(0, 1)

# 4. Harmonic vibrational frequency calculation (finite differences)
vib_dir = "vib_h2"
if os.path.exists(vib_dir):
    shutil.rmtree(vib_dir)

vib = Vibrations(atoms, name=vib_dir)
vib.run()
freqs_cm1 = vib.get_frequencies().real
freq_calc = float(np.max(freqs_cm1))  # Highest mode is the H-H stretching frequency
vib.clean()

elapsed = time.perf_counter() - t0

# 5. Print comparison table against NIST experiment
r_diff = r_calc - r_exp
r_pct = (r_diff / r_exp) * 100.0
f_diff = freq_calc - freq_exp
f_pct = (f_diff / freq_exp) * 100.0

print(f"\nCompleted in {elapsed:.2f} s ({opt.nsteps} BFGS steps)\n")
header = f"{'Property':<18} | {'NWChem DFT':<12} | {'Exp (NIST)':<12} | {'Diff':<10} | {'Dev [%]':<9}"
print("=" * len(header))
print(header)
print("-" * len(header))
print(f"{'r(H-H) [Å]':<18} | {r_calc:<12.4f} | {r_exp:<12.4f} | {r_diff:<+10.4f} | {r_pct:<+9.2f}")
print(f"{'ω(H-H) [cm⁻¹]':<18} | {freq_calc:<12.1f} | {freq_exp:<12.1f} | {f_diff:<+10.1f} | {f_pct:<+9.2f}")
print("=" * len(header))

# 6. List ASE trajectory files generated in the current directory
traj_files = sorted(
    filename for filename in os.listdir(".")
    if filename.lower().endswith(".traj") and os.path.isfile(filename)
)
print("\nASE trajectory files (.traj):")
if traj_files:
    for filename in traj_files:
        print(f"  {filename} ({os.path.getsize(filename)} bytes)")
else:
    print("  No .traj files found.")

