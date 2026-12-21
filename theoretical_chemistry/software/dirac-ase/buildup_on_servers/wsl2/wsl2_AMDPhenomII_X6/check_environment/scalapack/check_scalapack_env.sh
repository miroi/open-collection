#!/usr/bin/env bash

# ============================================================
# ScaLAPACK / Open MPI / Conda Environment Diagnostic
#
# Target:
#   Conda environment: myenv
#   CPU: AMD Phenom II X6 1090T
#   Compiler: Ubuntu GCC/GFortran 15
#   MPI: Conda Open MPI
#   BLAS/LAPACK/ScaLAPACK: Conda
#
# Usage:
#   conda activate myenv
#   bash check_scalapack_env.sh
#
# ============================================================

set -uo pipefail

# ------------------------------------------------------------
# Configuration
# ------------------------------------------------------------

EXPECTED_ENV="myenv"
MPI_PROCESSES=2

SYSTEM_FC="/usr/bin/gfortran-15"
SYSTEM_CC="/usr/bin/gcc-15"
SYSTEM_CXX="/usr/bin/g++-15"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

RESULT_DIR="${SCRIPT_DIR}/scalapack_env_test"

mkdir -p "$RESULT_DIR"

LOGFILE="${RESULT_DIR}/environment_check.log"
SUMMARY="${RESULT_DIR}/summary.txt"
PACKAGES="${RESULT_DIR}/conda_packages.txt"
TEST_SOURCE="${SCRIPT_DIR}/test_scalapack.f90"
TEST_BINARY="${RESULT_DIR}/test_scalapack"
TEST_OUTPUT="${RESULT_DIR}/scalapack_output.log"

: > "$LOGFILE"
: > "$SUMMARY"

exec > >(tee -a "$LOGFILE") 2>&1

PASS=0
FAIL=0
WARN=0

# ------------------------------------------------------------
# Reporting functions
# ------------------------------------------------------------

section() {
    echo
    echo "============================================================"
    echo "$1"
    echo "============================================================"
}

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

warn() {
    echo "[WARN] $1"
    echo "[WARN] $1" >> "$SUMMARY"
    ((WARN+=1))
}

check_program() {
    local program="$1"

    if command -v "$program" >/dev/null 2>&1; then
        echo
        echo "Program: $program"
        command -v "$program"
        "$program" --version 2>&1 | head -n 2 || true
        pass "$program available"
    else
        warn "$program not found"
    fi
}

check_library() {
    local name="$1"

    if compgen -G "$CONDA_PREFIX/lib/${name}.so*" >/dev/null; then
        echo
        echo "$name:"
        ls -l "$CONDA_PREFIX"/lib/"${name}".so*
        pass "$name available"
    else
        fail "$name not found in Conda"
    fi
}

# ------------------------------------------------------------
# 1. System information
# ------------------------------------------------------------

section "1. SYSTEM INFORMATION"

date
hostname
uname -a

echo
echo "CPU:"
lscpu | grep -E \
    'Architecture|Model name|CPU\(s\)|Thread|Core' || true

echo
echo "Memory:"
free -h || true

echo
echo "CPU ISA flags:"
grep -m1 '^flags' /proc/cpuinfo || true

if grep -qw sse4_2 /proc/cpuinfo; then
    echo "SSE4.2 supported"
else
    echo "SSE4.2 unavailable"
fi

# ------------------------------------------------------------
# 2. Conda environment
# ------------------------------------------------------------

section "2. CONDA ENVIRONMENT"

if [[ -z "${CONDA_PREFIX:-}" ]]; then
    fail "No active Conda environment"
    exit 1
fi

echo "CONDA_DEFAULT_ENV=${CONDA_DEFAULT_ENV:-unknown}"
echo "CONDA_PREFIX=$CONDA_PREFIX"

if [[ "${CONDA_DEFAULT_ENV:-}" == "$EXPECTED_ENV" ]]; then
    pass "Correct Conda environment active"
else
    fail "Expected Conda environment: $EXPECTED_ENV"
fi

if command -v conda >/dev/null 2>&1; then

    conda --version
    conda info --envs

    echo
    echo "Recording all installed Conda packages..."

    if conda list > "$PACKAGES"; then
        pass "Conda package inventory saved"
    else
        fail "Could not obtain Conda package inventory"
    fi

    cat "$PACKAGES"

    echo
    echo "Relevant scientific packages:"

    grep -Ei \
        'gcc|gxx|gfortran|openmpi|mpi|blas|lapack|scalapack|cmake|numpy|python|sysroot|binutils' \
        "$PACKAGES" || true

else
    fail "conda command unavailable"
fi

# ------------------------------------------------------------
# 3. System compilers
# ------------------------------------------------------------

section "3. SYSTEM COMPILERS"

for compiler in \
    "$SYSTEM_FC" \
    "$SYSTEM_CC" \
    "$SYSTEM_CXX"
do
    if [[ -x "$compiler" ]]; then
        "$compiler" --version | head -n 1
        pass "$compiler available"
    else
        fail "$compiler unavailable"
    fi
done

# ------------------------------------------------------------
# 4. MPI compiler configuration
# ------------------------------------------------------------

section "4. MPI COMPILER CONFIGURATION"

export OMPI_FC="$SYSTEM_FC"
export OMPI_CC="$SYSTEM_CC"
export OMPI_CXX="$SYSTEM_CXX"

echo "OMPI_FC=$OMPI_FC"
echo "OMPI_CC=$OMPI_CC"
echo "OMPI_CXX=$OMPI_CXX"

MPI_READY=1

for program in mpif90 mpicc mpicxx mpirun; do

    if command -v "$program" >/dev/null 2>&1; then
        echo "$program -> $(command -v "$program")"
        pass "$program available"
    else
        fail "$program missing"
        MPI_READY=0
    fi

done

if [[ "$MPI_READY" -eq 1 ]]; then

    echo
    mpirun --version

    echo
    echo "MPI wrapper compiler commands:"

    mpif90 --showme:command
    mpicc --showme:command
    mpicxx --showme:command

    echo
    echo "MPI Fortran linker flags:"
    mpif90 --showme:link

    for entry in \
        "mpif90:$SYSTEM_FC" \
        "mpicc:$SYSTEM_CC" \
        "mpicxx:$SYSTEM_CXX"
    do
        wrapper="${entry%%:*}"
        expected="${entry#*:}"

        actual="$("$wrapper" --showme:command 2>/dev/null || true)"

        if [[ "$actual" == "$expected" ]]; then
            pass "$wrapper uses $expected"
        else
            fail "$wrapper compiler mismatch: $actual"
            MPI_READY=0
        fi
    done

fi

# ------------------------------------------------------------
# 5. Build utilities
# ------------------------------------------------------------

section "5. BUILD UTILITIES"

check_program cmake
check_program ctest
check_program ninja
check_program make
check_program pkg-config
check_program git
check_program python
check_program readelf
check_program ldd
check_program timeout

# ------------------------------------------------------------
# 6. Numerical libraries
# ------------------------------------------------------------

section "6. NUMERICAL LIBRARIES"

check_library libscalapack
check_library libblas
check_library liblapack
check_library libopenblas
check_library libmpi
check_library libmpi_usempif08

# ------------------------------------------------------------
# 7. Conda package versions
# ------------------------------------------------------------

section "7. IMPORTANT PACKAGE VERSIONS"

for package in \
    gcc \
    gfortran \
    gxx \
    openmpi \
    mpi \
    scalapack \
    libblas \
    liblapack \
    libopenblas \
    openblas \
    sysroot_linux-64 \
    binutils_impl_linux-64
do
    echo
    echo "Package: $package"

    if grep -Eq "^${package}[[:space:]]" "$PACKAGES"; then
        grep -E "^${package}[[:space:]]" "$PACKAGES"
        pass "$package installed"
    else
        warn "$package not found"
    fi
done

# ------------------------------------------------------------
# 8. ScaLAPACK source file
# ------------------------------------------------------------

section "8. SCALAPACK TEST SOURCE"

if [[ -f "$TEST_SOURCE" ]]; then
    echo "Source: $TEST_SOURCE"
    pass "ScaLAPACK test source available"
else
    fail "Missing $TEST_SOURCE"
fi

# ------------------------------------------------------------
# 9. Compile ScaLAPACK test
# ------------------------------------------------------------

section "9. COMPILE SCALAPACK TEST"

COMPILE_OK=0

if [[ "$MPI_READY" -eq 1 && -f "$TEST_SOURCE" ]]; then

    echo "Compiling with Ubuntu GFortran and Conda ScaLAPACK..."

    if mpif90 \
        -O2 \
        -march=x86-64 \
        -mtune=generic \
        "$TEST_SOURCE" \
        -L"$CONDA_PREFIX/lib" \
        -Wl,-rpath,"$CONDA_PREFIX/lib" \
        -lscalapack \
        -llapack \
        -lblas \
        -o "$TEST_BINARY"; then

        pass "ScaLAPACK compilation successful"
        COMPILE_OK=1

    else
        fail "ScaLAPACK compilation failed"
    fi

else
    fail "ScaLAPACK compilation prerequisites missing"
fi

# ------------------------------------------------------------
# 10. Executable ISA requirements
# ------------------------------------------------------------

section "10. CPU ISA COMPATIBILITY"

if [[ "$COMPILE_OK" -eq 1 ]]; then

    readelf -n "$TEST_BINARY"

    if readelf -n "$TEST_BINARY" | \
        grep -q 'x86 ISA needed: x86-64-baseline$'; then

        pass "Executable requires x86-64 baseline"

    else
        fail "Executable has unexpected ISA requirements"
    fi

fi

# ------------------------------------------------------------
# 11. Dynamic libraries
# ------------------------------------------------------------

section "11. DYNAMIC LIBRARY DEPENDENCIES"

if [[ "$COMPILE_OK" -eq 1 ]]; then

    ldd "$TEST_BINARY"

    if ldd "$TEST_BINARY" | grep -q 'not found'; then
        fail "Missing runtime libraries"
    else
        pass "All dynamic libraries resolved"
    fi

    echo
    echo "Relevant linked libraries:"

    ldd "$TEST_BINARY" | grep -Ei \
        'scalapack|lapack|blas|mpi|gfortran' || true

fi

# ------------------------------------------------------------
# 12. Execute ScaLAPACK test
# ------------------------------------------------------------

section "12. SCALAPACK MPI EXECUTION"

export OPENBLAS_NUM_THREADS=1
export OMP_NUM_THREADS=1

echo "OPENBLAS_NUM_THREADS=$OPENBLAS_NUM_THREADS"
echo "OMP_NUM_THREADS=$OMP_NUM_THREADS"

if [[ "$COMPILE_OK" -eq 1 ]]; then

    echo "Running with $MPI_PROCESSES MPI processes"

    if timeout 60 \
        mpirun -np "$MPI_PROCESSES" \
        "$TEST_BINARY" > "$TEST_OUTPUT" 2>&1; then

        cat "$TEST_OUTPUT"

        pass "ScaLAPACK MPI execution successful"

        if grep -q "SCALAPACK TEST PASSED" "$TEST_OUTPUT"; then
            pass "ScaLAPACK numerical test passed"
        else
            fail "ScaLAPACK numerical test failed"
        fi

    else
        cat "$TEST_OUTPUT"
        fail "ScaLAPACK MPI execution failed"
    fi

else
    fail "ScaLAPACK execution skipped"
fi

# ------------------------------------------------------------
# 13. Final summary
# ------------------------------------------------------------

section "13. FINAL SUMMARY"

echo
echo "PASS: $PASS"
echo "FAIL: $FAIL"
echo "WARN: $WARN"

echo
echo "Detailed results:"
cat "$SUMMARY"

echo
echo "Output files:"
echo "$LOGFILE"
echo "$SUMMARY"
echo "$PACKAGES"
echo "$TEST_OUTPUT"

echo

if [[ "$FAIL" -eq 0 ]]; then

    echo "============================================================"
    echo "SCALAPACK ENVIRONMENT TEST: PASSED"
    echo "============================================================"

    exit 0

else

    echo "============================================================"
    echo "SCALAPACK ENVIRONMENT TEST: FAILED"
    echo "============================================================"

    exit 1

fi
