#!/usr/bin/env bash

set -uo pipefail

EXPECTED_ENV="myenv"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

RESULT_DIR="$SCRIPT_DIR/mpi_blas_lapack_results"

mkdir -p "$RESULT_DIR"

LOG="$RESULT_DIR/environment.log"
CSV="$RESULT_DIR/performance.csv"
SUMMARY="$RESULT_DIR/summary.txt"

SOURCE="$SCRIPT_DIR/test_mpi_blas_lapack.f90"
BINARY="$RESULT_DIR/test_mpi_blas_lapack"

MATRIX_SIZE="${MATRIX_SIZE:-200}"
TASKS="${TASKS:-24}"

PASS=0
FAIL=0

: > "$LOG"
: > "$SUMMARY"

exec > >(tee -a "$LOG") 2>&1

pass() {
    echo "[PASS] $1"
    echo "[PASS] $1" >> "$SUMMARY"
    ((PASS+=1))
}

fail() {
    echo "[FAIL] $1"
    echo "[FAIL] $1" >> "$SUMMARY"
    ((FAIL+=1))
}

section() {
    echo
    echo "=================================================="
    echo "$1"
    echo "=================================================="
}

section "1. SYSTEM INFORMATION"

date
hostname
uname -a

lscpu | grep -E \
    'Architecture|Model name|CPU\(s\)|Core'

free -h

section "2. CONDA ENVIRONMENT"

if [[ "${CONDA_DEFAULT_ENV:-}" != "$EXPECTED_ENV" ]]; then
    fail "Expected Conda environment myenv"
    exit 1
fi

pass "Conda environment myenv active"

echo "CONDA_PREFIX=$CONDA_PREFIX"

conda --version

conda list > "$RESULT_DIR/conda_packages.txt"

echo
echo "Relevant packages:"

grep -Ei \
    'openmpi|mpi|blas|lapack|openblas|gcc|gfortran|sysroot' \
    "$RESULT_DIR/conda_packages.txt" || true

section "3. COMPILER CONFIGURATION"

export OMPI_FC=/usr/bin/gfortran-15
export OMPI_CC=/usr/bin/gcc-15
export OMPI_CXX=/usr/bin/g++-15

for compiler in \
    "$OMPI_FC" \
    "$OMPI_CC" \
    "$OMPI_CXX"
do
    if [[ -x "$compiler" ]]; then
        "$compiler" --version | head -n 1
        pass "$compiler available"
    else
        fail "$compiler missing"
        exit 1
    fi
done

section "4. MPI CONFIGURATION"

for program in mpif90 mpicc mpicxx mpirun; do
    if command -v "$program" >/dev/null 2>&1; then
        echo "$program -> $(command -v "$program")"
        pass "$program available"
    else
        fail "$program missing"
        exit 1
    fi
done

mpirun --version

echo
echo "MPI Fortran backend:"
mpif90 --showme:command

echo
echo "MPI linker flags:"
mpif90 --showme:link

if [[ "$(mpif90 --showme:command)" == "$OMPI_FC" ]]; then
    pass "MPI uses Ubuntu GFortran"
else
    fail "MPI Fortran backend mismatch"
    exit 1
fi

section "5. NUMERICAL LIBRARIES"

for library in libblas liblapack libopenblas libmpi; do

    if [[ -e "$CONDA_PREFIX/lib/$library.so" ]]; then
        pass "$library available"
    else
        fail "$library missing"
        exit 1
    fi

done

section "6. BUILD UTILITIES"

for program in cmake ctest ninja make pkg-config readelf ldd; do
    if command -v "$program" >/dev/null 2>&1; then
        echo "$program -> $(command -v "$program")"
        pass "$program available"
    else
        fail "$program missing"
    fi
done

section "7. COMPILATION"

if [[ ! -f "$SOURCE" ]]; then
    fail "Missing Fortran source: $SOURCE"
    exit 1
fi

if mpif90 \
    -O2 \
    -march=x86-64 \
    -mtune=generic \
    "$SOURCE" \
    -L"$CONDA_PREFIX/lib" \
    -Wl,-rpath,"$CONDA_PREFIX/lib" \
    -llapack \
    -lblas \
    -o "$BINARY"; then

    pass "MPI BLAS LAPACK compilation"

else
    fail "Compilation failed"
    exit 1
fi

section "8. CPU ISA CHECK"

readelf -n "$BINARY"

if readelf -n "$BINARY" | \
    grep -q 'x86 ISA needed: x86-64-baseline$'; then

    pass "x86-64 baseline compatible"

else
    fail "Unexpected CPU ISA requirement"
    exit 1
fi

section "9. RUNTIME LIBRARIES"

ldd "$BINARY" | tee "$RESULT_DIR/ldd.txt"

if grep -q 'not found' "$RESULT_DIR/ldd.txt"; then
    fail "Missing runtime libraries"
    exit 1
else
    pass "Runtime libraries resolved"
fi

section "10. MPI PERFORMANCE BENCHMARK"

export OPENBLAS_NUM_THREADS=1
export OMP_NUM_THREADS=1

echo "OPENBLAS_NUM_THREADS=$OPENBLAS_NUM_THREADS"
echo "OMP_NUM_THREADS=$OMP_NUM_THREADS"

echo "np,blas_seconds,lapack_seconds,total_seconds" > "$CSV"

for NP in 1 2 4; do

    echo
    echo "=========================================="
    echo "Running MPI benchmark with -np $NP"
    echo "=========================================="

    OUT="$RESULT_DIR/mpi_np${NP}.log"

    if timeout 300 \
        mpirun -np "$NP" "$BINARY" \
        "$MATRIX_SIZE" "$TASKS" \
        2>&1 | tee "$OUT"; then

        if grep -q "MPI BLAS LAPACK TEST PASSED" "$OUT"; then

            pass "MPI -np $NP numerical test"

            BLAS_TIME=$(awk '/BLAS time \(s\):/ {print $NF}' "$OUT")
            LAPACK_TIME=$(awk '/LAPACK time \(s\):/ {print $NF}' "$OUT")
            TOTAL_TIME=$(awk '/Total time \(s\):/ {print $NF}' "$OUT")

            echo "$NP,$BLAS_TIME,$LAPACK_TIME,$TOTAL_TIME" >> "$CSV"

        else
            fail "MPI -np $NP numerical verification"
        fi

    else
        fail "MPI -np $NP execution"
    fi

done

section "11. PERFORMANCE SUMMARY"

echo
echo "Performance CSV:"
cat "$CSV"

echo
echo "Speedup and parallel efficiency:"

awk -F, '
NR==1 {next}

$1==1 {
    baseline=$4
}

baseline>0 && $4>0 {
    speedup=baseline/$4
    efficiency=100*speedup/$1

    printf "NP=%d  Time=%10.6f s  Speedup=%7.3f  Efficiency=%6.1f%%\n", \
        $1,$4,speedup,efficiency
}
' "$CSV"

section "12. FINAL RESULTS"

echo
echo "PASS=$PASS"
echo "FAIL=$FAIL"

cat "$SUMMARY"

echo
echo "Results directory:"
echo "$RESULT_DIR"

if [[ "$FAIL" -eq 0 ]]; then
    echo "MPI BLAS LAPACK ENVIRONMENT TEST PASSED"
    exit 0
else
    echo "MPI BLAS LAPACK ENVIRONMENT TEST FAILED"
    exit 1
fi
