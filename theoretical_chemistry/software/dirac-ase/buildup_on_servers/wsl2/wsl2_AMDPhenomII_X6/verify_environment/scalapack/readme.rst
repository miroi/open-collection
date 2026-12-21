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


