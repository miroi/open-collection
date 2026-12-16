import os
import shutil
import subprocess
import time
from ase.build import molecule
from ase.calculators.mopac import MOPAC


def print_environment_info():
    mopac_path = shutil.which("mopac")
    if not mopac_path:
        raise FileNotFoundError("MOPAC executable not found in PATH.")

    blas_real = os.path.realpath(
        os.path.join(os.path.dirname(mopac_path), "..", "lib", "libblas.so.3")
    )
    print(f"MOPAC binary : {mopac_path}")
    print(f"Resolved BLAS: {os.path.basename(blas_real)}")
    print(f"Logical CPUs : {os.cpu_count()}")


def build_c60_dimer():
    a1 = molecule("C60")
    a2 = a1.copy()
    a2.translate([10.0, 0.0, 0.0])
    return a1 + a2  # 120 atoms


def benchmark_threads(thread_counts=(1, 2, 4, 6)):
    atoms = build_c60_dimer()
    print(f"\nBenchmarking PM7 1SCF on {atoms.get_chemical_formula()} ({len(atoms)} atoms)...")
    print(f"{'Threads':<10} {'Wall Time (s)':<16} {'Speedup':<10} {'Energy (eV)':<16}")
    print("-" * 55)

    t1_time = None
    label = "mopac_omp_bench"

    for n_threads in thread_counts:
        os.environ["OMP_NUM_THREADS"] = str(n_threads)
        os.environ["OPENBLAS_NUM_THREADS"] = "1"
        os.environ["OMP_WAIT_POLICY"] = "PASSIVE"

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
    print_environment_info()
    max_cores = os.cpu_count() or 6
    threads = [n for n in (1, 2, 4, 6) if n <= max_cores]
    benchmark_threads(threads)

