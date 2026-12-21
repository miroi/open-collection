Scalapack test on AMD
======================

export OMPI_FC=/usr/bin/gfortran-15
export OMPI_CC=/usr/bin/gcc-15
export OMPI_CXX=/usr/bin/g++-15

mpif90 \
    -O2 \
    -march=x86-64 \
    -mtune=generic \
    test_scalapack.f90 \
    -L"$CONDA_PREFIX/lib" \
    -Wl,-rpath,"$CONDA_PREFIX/lib" \
    -lscalapack \
    -llapack \
    -lblas \
    -o test_scalapack

ldd test_scalapack

readelf -n test_scalapack

export OPENBLAS_NUM_THREADS=1
export OMP_NUM_THREADS=1

mpirun -np 2 ./test_scalapack

set -o pipefail
mpirun -np 2 ./test_scalapack \
    2>&1 | tee test_scalapack.log

comprehensive run
------------------
(myenv) miroi@MiroPhenomII-X6:~/work/git-projects/open-collection/theoretical_chemistry/software/dirac-ase/buildup_on_servers/wsl2/wsl2_AMDPhenomII_X6/check_environment/scalapack/../check_scalapack_env.sh > check_scalapack_env.log 2>&1

directory check
~~~~~~~~~~~~~~~~
(myenv) miroi@MiroPhenomII-X6:~/work/git-projects/open-collection/theoretical_chemistry/software/dirac-ase/buildup_on_servers/wsl2/wsl2_AMDPhenomII_X6/check_environment/scalapack/.ls -lt
total 60
-rw-r--r-- 1 miroi miroi 35497 Dec 21 21:18 check_scalapack_env.log_SAVED
drwxr-xr-x 2 miroi miroi  4096 Dec 21 21:18 scalapack_env_test/
-rw-r--r-- 1 miroi miroi   855 Dec 21 21:18 readme.rst
-rwxr--r-- 1 miroi miroi 11108 Dec 21 21:05 check_scalapack_env.sh*
-rw-r--r-- 1 miroi miroi  2609 Dec 21 19:56 test_scalapack.f90
