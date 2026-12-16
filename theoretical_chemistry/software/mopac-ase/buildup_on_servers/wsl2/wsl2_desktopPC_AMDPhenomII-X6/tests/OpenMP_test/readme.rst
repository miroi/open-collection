MOPAC OpenMP tests
==================

python test_mopac_omp.py > test_mopac_omp.py_logfile

• Eliminated Thread Oversubscription. Locking OpenBLAS to a single thread (OPENBLAS_NUM_THREADS=1) and switching GNU OpenMP to passive barriers (OMP_WAIT_POLICY=PASSIVE) prevented nested thread collisions, cutting 6-thread runtime from over 14–22 s down to 6.09 s.
• Optimal Single-Job Setting. For molecules up to ~120 atoms (480 valence orbitals) on your AMD Phenom II X6 under WSL2, OMP_NUM_THREADS=1 remains fastest (4.88 s) because per-SCF diagonalization steps are too brief to amortize WSL2 barrier overhead.

larger system
-------------

python test_mopac_omp_large.py > python test_mopac_omp_large.py_logfile

• Why 4 Threads Beats 6 Threads. Your AMD Phenom II X6 has 6 physical cores sharing a dual-channel DDR3 memory controller without L3 cache per core, while Windows 11/WSL2 background OS tasks also compete for core time. Using 4 threads leaves 2 cores free for WSL2/Windows scheduling and prevents memory bandwidth saturation during dense LAPACK diagonalization.
• Recommended Production Configuration. Always export OPENBLAS_NUM_THREADS=1 and OMP_WAIT_POLICY=PASSIVE, then set OMP_NUM_THREADS=1 for molecules under ~150 atoms and OMP_NUM_THREADS=4 for large clusters above ~250 atoms.
