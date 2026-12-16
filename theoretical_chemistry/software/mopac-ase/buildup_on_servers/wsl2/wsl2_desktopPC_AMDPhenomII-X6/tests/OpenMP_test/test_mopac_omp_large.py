import os
import shutil
import time
import numpy as np
from ase.build import molecule
from ase.calculators.mopac import MOPAC


def build_c60_cluster(nx=3, ny=2, spacing=10.5):
    """Build a non-overlapping grid of C60 molecules (60 * nx * ny atoms)."""
    unit = molecule("C60")
    cluster = unit.copy()
    cluster.translate([0.0, 0.0, 0.0])
    first = True

    for ix in range(nx):
        for iy in range(ny):
            if first:
                first = False
                continue
            copy_mol = unit.copy()
            copy_mol.translate([ix * spacing, iy * spacing, 0.0])
            cluster += copy_mol
    return cluster


def benchmark_large_omp(thread_counts=(1, 2, 4, 6)):
    mopac_path = shutil.which("mopac")
    if not mopac_path:
        raise FileNotFoundError("MOPAC executable not found in PATH.")

    atoms = build_c60_cluster(nx=3, ny=2)  # 360 atoms (1,440 basis functions)
    print(f"MOPAC binary : {mopac_path}")
    print(f"System       : {atoms.get_chemical_formula()} ({len(atoms)} atoms)")
    print(f"{'Threads':<10} {'Wall Time (s)':<16} {'Speedup':<10} {'Energy (eV)':<16}")
    print("-" * 55)

    t1_time = None
    label = "mopac_omp_360"

    for n_threads in thread_counts:
        os.environ["OMP_NUM_THREADS"] = str(n_threads)
        os.environ["OPENBLAS_NUM_THREADS"] = "1"
        os.environ["OMP_WAIT_POLICY"] = "PASSIVE"

        # Use PULAY + 1SCF to benchmark dense Fock build & diagonalization
        atoms.calc = MOPAC(label=label, method="PM7", task="1SCF")

        start = time.perf_counter()
        energy = atoms.get_potential_energy()
        elapsed = time.perf_counter() - start

        if t1_time is None:
            t1_time = elapsed
        speedup = t1_time / elapsed

        print(f"{n_threads:<10} {elapsed:<16.4f} {speedup:<10.2f}x {energy:<16.6f}")

    for ext in (".mop", ".out", ".arc"):
        fname = label + ext
        if os.path.exists(fname):
            os.remove(fname)


if __name__ == "__main__":
    max_cores = os.cpu_count() or 6
    threads = [n for n in (1, 2, 4, 6) if n <= max_cores]
    benchmark_large_omp(threads)

