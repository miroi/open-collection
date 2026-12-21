#!/usr/bin/env bash

# ============================================================
# DIRAC / Conda / GNU / Open MPI environment diagnostic
#
# Checks:
#   - Conda environment
#   - GNU Fortran, C, C++ compilers
#   - MPI compiler wrappers
#   - Build utilities
#   - Scientific libraries
#   - MPI compilation and execution
#
# Tested environment target:
#   Conda: myenv
#   GCC: 15.3.0
#   Open MPI: 5.0.8
#
# Usage:
#   conda activate myenv
#   bash check_dirac_env.sh
#
# ============================================================

set -uo pipefail

# ------------------------------------------------------------
# Configuration
# ------------------------------------------------------------

EXPECTED_ENV="myenv"
MPI_PROCESSES=2

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

RESULT_DIR="${SCRIPT_DIR}/dirac_env_test"

mkdir -p "$RESULT_DIR"

LOGFILE="${RESULT_DIR}/environment_check.log"
SUMMARY="${RESULT_DIR}/summary.txt"

: > "$LOGFILE"
: > "$SUMMARY"

exec > >(tee -a "$LOGFILE") 2>&1

PASS=0
FAIL=0
WARN=0

# ------------------------------------------------------------
# Output formatting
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

# ------------------------------------------------------------
# Compiler and program checks
# ------------------------------------------------------------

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

check_conda_path() {

    local program="$1"
    local location

    location="$(command -v "$program" 2>/dev/null || true)"

    if [[ -z "$location" ]]; then
        fail "$program not found"
        return
    fi

    echo "$program -> $location"

    case "$location" in

        "$CONDA_PREFIX"/bin/*)
            pass "$program comes from Conda"
            ;;

        *)
            fail "$program is outside active Conda environment"
            ;;

    esac
}

# ------------------------------------------------------------
# 1. Basic system information
# ------------------------------------------------------------

section "1. SYSTEM INFORMATION"

date
hostname
uname -a

echo
echo "CPU information:"
lscpu 2>/dev/null | grep -E \
    'Architecture|Model name|CPU\(s\)|Thread|Core' || true

echo
echo "Memory:"
free -h 2>/dev/null || true

# ------------------------------------------------------------
# 2. Conda environment
# ------------------------------------------------------------

section "2. CONDA ENVIRONMENT"

if [[ -z "${CONDA_PREFIX:-}" ]]; then

    fail "No active Conda environment"

    echo "Activate myenv before running this script."

    exit 1
fi

echo "CONDA_DEFAULT_ENV=${CONDA_DEFAULT_ENV:-unknown}"
echo "CONDA_PREFIX=$CONDA_PREFIX"

if [[ "${CONDA_DEFAULT_ENV:-}" == "$EXPECTED_ENV" ]]; then
    pass "Correct Conda environment active"
else
    warn "Expected environment: $EXPECTED_ENV"
fi

if command -v conda >/dev/null 2>&1; then

    conda --version
    conda info --envs

    echo
    echo "Installed relevant packages:"

    conda list | grep -Ei \
        'gcc|gxx|gfortran|openmpi|mpich|cmake|ninja|blas|lapack|hdf5|python|numpy' \
        || true

else
    warn "conda command unavailable"
fi

# ------------------------------------------------------------
# 3. Remove previous MPI compiler overrides
# ------------------------------------------------------------

section "3. MPI COMPILER OVERRIDES"

echo "Previous environment values:"

echo "OMPI_FC=${OMPI_FC:-unset}"
echo "OMPI_CC=${OMPI_CC:-unset}"
echo "OMPI_CXX=${OMPI_CXX:-unset}"

# Remove overrides inside this script.
# The parent shell environment is not modified.

unset OMPI_FC
unset OMPI_CC
unset OMPI_CXX

pass "MPI compiler overrides removed for diagnostic"

# ------------------------------------------------------------
# 4. GNU compilers
# ------------------------------------------------------------

section "4. GNU COMPILERS"

check_program x86_64-conda-linux-gnu-gfortran
check_program x86_64-conda-linux-gnu-gcc
check_program x86_64-conda-linux-gnu-g++
check_program gfortran
check_program gcc
check_program g++

# ------------------------------------------------------------
# 5. MPI wrapper checks
# ------------------------------------------------------------

section "5. MPI WRAPPERS"

MPI_READY=1

for program in mpif90 mpicc mpicxx mpirun; do

    if command -v "$program" >/dev/null 2>&1; then

        check_conda_path "$program"

    else

        fail "$program missing"

        MPI_READY=0
    fi

done

if [[ "$MPI_READY" -eq 1 ]]; then

    echo
    echo "MPI version:"
    mpirun --version

    echo
    echo "Underlying Fortran compiler:"
    mpif90 --showme:command

    echo
    echo "Underlying C compiler:"
    mpicc --showme:command

    echo
    echo "Underlying C++ compiler:"
    mpicxx --showme:command

    echo
    echo "Fortran MPI compile flags:"
    mpif90 --showme:compile

    echo
    echo "Fortran MPI linker flags:"
    mpif90 --showme:link

    echo
    echo "MPI library directories:"
    mpif90 --showme:libdirs

    echo
    echo "MPI libraries:"
    mpif90 --showme:libs

    # Check that wrapper backends are Conda compilers.

    for wrapper in mpif90 mpicc mpicxx; do

        backend="$("$wrapper" --showme:command 2>/dev/null)"

        backend_program="${backend%% *}"

        backend_path="$(command -v "$backend_program" 2>/dev/null || true)"

        echo
        echo "$wrapper backend: $backend_path"

        if [[ "$backend_path" == "$CONDA_PREFIX"/bin/* ]]; then

            pass "$wrapper uses Conda compiler"

        else

            fail "$wrapper does not use Conda compiler"

            MPI_READY=0

        fi

    done

fi

# ------------------------------------------------------------
# 6. Build utilities
# ------------------------------------------------------------

section "6. BUILD UTILITIES"

check_program cmake
check_program ctest
check_program make
check_program ninja
check_program python
check_program git
check_program pkg-config

# ------------------------------------------------------------
# 7. Scientific library inspection
# ------------------------------------------------------------

section "7. SCIENTIFIC LIBRARIES"

echo
echo "Available library files:"

for library in \
    libblas \
    liblapack \
    libopenblas \
    libhdf5 \
    libmpi \
    libmpi_usempif08 \
    libmpi_mpifh
do

    echo
    echo "Checking $library"

    matches=(
        "$CONDA_PREFIX"/lib/"$library".so
        "$CONDA_PREFIX"/lib/"$library".so.*
        "$CONDA_PREFIX"/lib/"$library".a
    )

    found=0

    for file in "${matches[@]}"; do

        if [[ -e "$file" ]]; then

            echo "Found: $file"

            found=1

        fi

    done

    if [[ "$found" -eq 1 ]]; then
        pass "$library available"
    else
        warn "$library not found in Conda lib"
    fi

done

# ------------------------------------------------------------
# 8. Python and NumPy
# ------------------------------------------------------------

section "8. PYTHON ENVIRONMENT"

python - <<'PY'
import sys

print("Python executable:", sys.executable)
print("Python version:", sys.version)

try:
    import numpy
    print("NumPy version:", numpy.__version__)
    print("NumPy location:", numpy.__file__)
except ImportError:
    print("NumPy not installed")
PY

# ------------------------------------------------------------
# 9. Create Fortran MPI test program
# ------------------------------------------------------------

section "9. CREATE MPI TEST PROGRAM"

TEST_SOURCE="${RESULT_DIR}/test_mpi.f90"
TEST_BINARY="${RESULT_DIR}/test_mpi"
TEST_OUTPUT="${RESULT_DIR}/mpi_output.txt"

cat > "$TEST_SOURCE" <<'EOF'
program test_mpi

    use mpi

    implicit none

    integer :: ierr
    integer :: rank
    integer :: nprocs

    call MPI_Init(ierr)

    call MPI_Comm_rank(MPI_COMM_WORLD, rank, ierr)

    call MPI_Comm_size(MPI_COMM_WORLD, nprocs, ierr)

    print *, "Hello from rank", rank, "of", nprocs

    call MPI_Finalize(ierr)

end program test_mpi
EOF

echo "Created: $TEST_SOURCE"

# ------------------------------------------------------------
# 10. Compile MPI test
# ------------------------------------------------------------

section "10. COMPILE MPI PROGRAM"

COMPILE_OK=0

if [[ "$MPI_READY" -eq 1 ]]; then

    echo "Compiling with mpif90..."

    if mpif90 \
        -O2 \
        -Wall \
        "$TEST_SOURCE" \
        -o "$TEST_BINARY"; then

        pass "MPI Fortran compilation successful"

        COMPILE_OK=1

    else

        fail "MPI Fortran compilation failed"

    fi

else

    fail "MPI compilation skipped because MPI setup is invalid"

fi

# ------------------------------------------------------------
# 11. Check executable dependencies
# ------------------------------------------------------------

section "11. MPI EXECUTABLE DEPENDENCIES"

if [[ "$COMPILE_OK" -eq 1 ]]; then

    echo "Executable:"
    ls -lh "$TEST_BINARY"

    echo
    echo "Dynamic libraries:"
    ldd "$TEST_BINARY" || true

    if ldd "$TEST_BINARY" | grep -q "not found"; then

        fail "Missing runtime libraries"

    else

        pass "No missing runtime libraries detected"

    fi

fi

# ------------------------------------------------------------
# 12. Execute MPI test
# ------------------------------------------------------------

section "12. MPI EXECUTION TEST"

if [[ "$COMPILE_OK" -eq 1 ]]; then

    echo "Running with $MPI_PROCESSES MPI processes"

    if timeout 60 \
        mpirun -np "$MPI_PROCESSES" \
        "$TEST_BINARY" > "$TEST_OUTPUT" 2>&1; then

        cat "$TEST_OUTPUT"

        pass "MPI execution completed"

        # Check expected MPI output.

        if grep -Eq \
            "Hello from rank[[:space:]]+0 of[[:space:]]+$MPI_PROCESSES" \
            "$TEST_OUTPUT" \
            && grep -Eq \
            "Hello from rank[[:space:]]+1 of[[:space:]]+$MPI_PROCESSES" \
            "$TEST_OUTPUT"; then

            pass "MPI ranks verified"

        else

            fail "MPI rank output incorrect"

        fi

    else

        cat "$TEST_OUTPUT"

        fail "MPI execution failed"

    fi

else

    fail "MPI execution skipped"

fi

# ------------------------------------------------------------
# 13. Final report
# ------------------------------------------------------------

section "13. FINAL DIAGNOSTIC SUMMARY"

echo
echo "PASS: $PASS"
echo "FAIL: $FAIL"
echo "WARN: $WARN"

echo
echo "Detailed results:"
cat "$SUMMARY"

echo
echo "Log file:"
echo "$LOGFILE"

echo
echo "Test directory:"
echo "$RESULT_DIR"

echo

if [[ "$FAIL" -eq 0 ]]; then

    echo "============================================================"
    echo "MPI DIAGNOSTIC: ALL REQUIRED CHECKS PASSED"
    echo "============================================================"

    exit 0

else

    echo "============================================================"
    echo "MPI DIAGNOSTIC: PROBLEMS DETECTED"
    echo "============================================================"

    exit 1

fi
