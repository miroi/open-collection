#!/usr/bin/env bash

# ============================================================
# BLAS / LAPACK / OpenBLAS / Conda Environment Diagnostic
#
# Target:
#   Conda environment: myenv
#   CPU: AMD Phenom II X6 1090T
#   Compiler: Ubuntu GFortran 15
#   BLAS/LAPACK: Conda OpenBLAS
#
# Usage:
#   conda activate myenv
#   bash check_blas_lapack_env.sh
#
# ============================================================

set -uo pipefail

# ------------------------------------------------------------
# Configuration
# ------------------------------------------------------------

EXPECTED_ENV="myenv"

SYSTEM_FC="/usr/bin/gfortran-15"
SYSTEM_CC="/usr/bin/gcc-15"
SYSTEM_CXX="/usr/bin/g++-15"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

RESULT_DIR="${SCRIPT_DIR}/blas_lapack_env_test"

mkdir -p "$RESULT_DIR"

LOGFILE="${RESULT_DIR}/environment_check.log"
SUMMARY="${RESULT_DIR}/summary.txt"
PACKAGES="${RESULT_DIR}/conda_packages.txt"

TEST_SOURCE="${SCRIPT_DIR}/test_blas_lapack.f90"
TEST_BINARY="${RESULT_DIR}/test_blas_lapack"
TEST_OUTPUT="${RESULT_DIR}/blas_lapack_output.log"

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
        'gcc|gxx|gfortran|blas|lapack|openblas|numpy|python|sysroot|binutils' \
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
# 4. Build utilities
# ------------------------------------------------------------

section "4. BUILD UTILITIES"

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
# 5. Numerical libraries
# ------------------------------------------------------------

section "5. NUMERICAL LIBRARIES"

check_library libblas
check_library liblapack
check_library libopenblas

# ------------------------------------------------------------
# 6. Conda package versions
# ------------------------------------------------------------

section "6. IMPORTANT PACKAGE VERSIONS"

for package in \
    gcc \
    gfortran \
    gxx \
    libblas \
    libcblas \
    liblapack \
    libopenblas \
    openblas \
    numpy \
    scipy \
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
# 7. BLAS/LAPACK source
# ------------------------------------------------------------

section "7. BLAS/LAPACK TEST SOURCE"

if [[ -f "$TEST_SOURCE" ]]; then
    echo "Source: $TEST_SOURCE"
    pass "BLAS/LAPACK test source available"
else
    fail "Missing $TEST_SOURCE"
fi

# ------------------------------------------------------------
# 8. Compile BLAS/LAPACK test
# ------------------------------------------------------------

section "8. COMPILE BLAS/LAPACK TEST"

COMPILE_OK=0

if [[ -x "$SYSTEM_FC" && -f "$TEST_SOURCE" ]]; then

    echo "Compiling with Ubuntu GFortran and Conda BLAS/LAPACK..."

    if "$SYSTEM_FC" \
        -O2 \
        -march=x86-64 \
        -mtune=generic \
        "$TEST_SOURCE" \
        -L"$CONDA_PREFIX/lib" \
        -Wl,-rpath,"$CONDA_PREFIX/lib" \
        -llapack \
        -lblas \
        -o "$TEST_BINARY"; then

        pass "BLAS/LAPACK compilation successful"
        COMPILE_OK=1

    else
        fail "BLAS/LAPACK compilation failed"
    fi

else
    fail "BLAS/LAPACK compilation prerequisites missing"
fi

# ------------------------------------------------------------
# 9. CPU ISA compatibility
# ------------------------------------------------------------

section "9. CPU ISA COMPATIBILITY"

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
# 10. Dynamic dependencies
# ------------------------------------------------------------

section "10. DYNAMIC LIBRARY DEPENDENCIES"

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
        'blas|lapack|gfortran|gomp' || true

fi

# ------------------------------------------------------------
# 11. Execute numerical test
# ------------------------------------------------------------

section "11. BLAS/LAPACK EXECUTION"

export OPENBLAS_NUM_THREADS=1
export OMP_NUM_THREADS=1

echo "OPENBLAS_NUM_THREADS=$OPENBLAS_NUM_THREADS"
echo "OMP_NUM_THREADS=$OMP_NUM_THREADS"

if [[ "$COMPILE_OK" -eq 1 ]]; then

    if timeout 60 \
        "$TEST_BINARY" > "$TEST_OUTPUT" 2>&1; then

        cat "$TEST_OUTPUT"

        pass "BLAS/LAPACK execution successful"

        if grep -q "BLAS TEST PASSED" "$TEST_OUTPUT"; then
            pass "BLAS numerical test passed"
        else
            fail "BLAS numerical test failed"
        fi

        if grep -q "LAPACK TEST PASSED" "$TEST_OUTPUT"; then
            pass "LAPACK numerical test passed"
        else
            fail "LAPACK numerical test failed"
        fi

    else
        cat "$TEST_OUTPUT"
        fail "BLAS/LAPACK execution failed"
    fi

else
    fail "BLAS/LAPACK execution skipped"
fi

# ------------------------------------------------------------
# 12. Final summary
# ------------------------------------------------------------

section "12. FINAL SUMMARY"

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
    echo "BLAS/LAPACK ENVIRONMENT TEST: PASSED"
    echo "============================================================"

    exit 0

else

    echo "============================================================"
    echo "BLAS/LAPACK ENVIRONMENT TEST: FAILED"
    echo "============================================================"

    exit 1

fi
