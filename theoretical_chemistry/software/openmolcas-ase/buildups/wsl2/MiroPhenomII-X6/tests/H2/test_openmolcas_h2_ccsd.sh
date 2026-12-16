#!/usr/bin/env bash
# =============================================================================
# OpenMolcas CCSD smoke test: H2 / 6-31G
#
# Workflow:
#   &GATEWAY  -> geometry / basis setup
#   &SEWARD   -> integrals
#   &SCF      -> Hartree-Fock reference (initial orbitals)
#   &RASSCF   -> closed-shell single-reference using CHARGE=0
#                (RASSCF auto-determines inactive/secondary partitioning)
#   &MOTRA    -> integral transformation (JobIph)
#   &CCSDT    -> CCSD calculation
#
# Uses 6-31G (4 basis functions for H2) so that the CCSDT integral map
# is non-empty. With STO-3G (2 basis functions) the map is degenerate and
# getmap.F90 hits EOF.
#
# Verifies that the CCSD module (ccsdt) is built and runs correctly
# on this CPU (baseline x86-64, Phenom II X6 friendly).
#
# Usage:
#   chmod +x test_openmolcas_h2_ccsd.sh
#   ./test_openmolcas_h2_ccsd.sh [path/to/build/dir]
# =============================================================================

set -u

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
BUILD_DIR="${1:-$SCRIPT_DIR}"

# -----------------------------------------------------------------------------
# 1. Locate pymolcas
# -----------------------------------------------------------------------------
PYMOLCAS=""
for candidate in \
    "$BUILD_DIR/pymolcas" \
    "$BUILD_DIR/bin/pymolcas" \
    "/opt/OpenMolcas/bin/pymolcas" \
    "$HOME/OpenMolcas/bin/pymolcas"
do
    if [[ -x "$candidate" ]]; then
        PYMOLCAS="$candidate"
        break
    fi
done

if [[ -z "$PYMOLCAS" ]]; then
    echo "ERROR: pymolcas not found." >&2
    echo "       Looked in: $BUILD_DIR, /opt/OpenMolcas/bin, \$HOME/OpenMolcas/bin" >&2
    echo "       Pass the build directory as the first argument." >&2
    exit 1
fi

echo "Using pymolcas: $PYMOLCAS"
echo "Build directory: $BUILD_DIR"
echo

# -----------------------------------------------------------------------------
# 2. ISA sanity check on the CCSD executables
# -----------------------------------------------------------------------------
for exe in chcc ccsdt; do
    BIN="$BUILD_DIR/bin/${exe}.exe"
    if [[ -x "$BIN" ]] && command -v readelf >/dev/null 2>&1; then
        ISA_NOTE="$(readelf -n "$BIN" 2>/dev/null | grep -m1 'ISA needed' || true)"
        if [[ -n "$ISA_NOTE" ]]; then
            echo "${exe}.exe ISA note: $ISA_NOTE"
            if echo "$ISA_NOTE" | grep -qE 'x86-64-v[234]'; then
                echo "WARNING: ${exe}.exe still declares x86-64-v2/v3 — it may not run on Phenom II." >&2
            else
                echo "OK: ${exe}.exe is baseline-only."
            fi
        fi
    fi
done
echo

# -----------------------------------------------------------------------------
# 3. Molcas runtime environment
# -----------------------------------------------------------------------------
export MOLCAS_WORKDIR="$HOME/molcas_scratch"
export MOLCAS_MEM=2048
export MOLCAS_DISK=20000
export MOLCAS_NPROCS=1

mkdir -p "$MOLCAS_WORKDIR"
echo "MOLCAS_WORKDIR = $MOLCAS_WORKDIR"
echo "MOLCAS_MEM     = $MOLCAS_MEM MB"
echo "MOLCAS_DISK    = $MOLCAS_DISK MB"
echo "MOLCAS_NPROCS  = $MOLCAS_NPROCS"
echo

# -----------------------------------------------------------------------------
# 4. Write the CCSD input — H2 / 6-31G
# -----------------------------------------------------------------------------
# H2 / 6-31G has 4 basis functions and 2 electrons.
#
# RASSCF reference: closed-shell single-reference via CHARGE=0
#   Charge = 0       -> RASSCF auto-determines: 1 inactive orbital (sigma),
#                       3 secondary orbitals (sigma* + 2 extra), 0 active
#   OutOrbitals      -> write orbitals to the RunFile / JOBIPH
#   Canonical        -> produce canonical orbitals (required by CCSDT)
#
# MOTRA:
#   JobIph           -> transform the two-electron integrals using the
#                       orbitals written by RASSCF (job Iph)
#
# CCSDT:
#   CCSD             -> run coupled-cluster singles and doubles
#                       (use CCT for CCSD(T))
# -----------------------------------------------------------------------------
INPUT_FILE="/tmp/h2_ccsd.input"

cat > "$INPUT_FILE" <<'EOF'
&GATEWAY
  Coord
    2
    H2 test
    H 0.0 0.0 0.0
    H 0.0 0.0 0.74
  Basis = 6-31G
&SEWARD
&SCF
&RASSCF
  Spin = 1
  Charge = 0
  OutOrbitals
  Canonical
&MOTRA
  JobIph
&CCSDT
  CCSD
EOF

echo "Wrote input file: $INPUT_FILE"
echo "----- input -----"
cat "$INPUT_FILE"
echo "-----------------"
echo

# -----------------------------------------------------------------------------
# 5. Run pymolcas
# -----------------------------------------------------------------------------
RUNDIR="$MOLCAS_WORKDIR/h2_ccsd_test_$(date +%Y%m%d_%H%M%S)"
mkdir -p "$RUNDIR"
cd "$RUNDIR" || { echo "ERROR: cannot cd to $RUNDIR" >&2; exit 1; }

echo "Running CCSD calculation in: $RUNDIR"
echo

LOG_FILE="$RUNDIR/h2_ccsd.log"

if "$PYMOLCAS" "$INPUT_FILE" > "$LOG_FILE" 2>&1; then
    STATUS=0
    echo "pymolcas finished successfully (exit 0)."
else
    STATUS=$?
    echo "pymolcas exited with status $STATUS." >&2
fi

echo
echo "Log file: $LOG_FILE"
echo "Last 80 lines of the log:"
echo "------------------------------------------------------------"
tail -n 80 "$LOG_FILE"
echo "------------------------------------------------------------"

# -----------------------------------------------------------------------------
# 6. Success / error checks
# -----------------------------------------------------------------------------
echo
if grep -qiE 'Happy landing' "$LOG_FILE"; then
    echo "RESULT: SUCCESS — 'Happy landing!' found."
else
    echo "RESULT: 'Happy landing!' NOT found — inspect $LOG_FILE" >&2
fi

# Pull the CCSD energy lines (CCSDT output format: Total energy (diff),
# Correlation energy, Reference energy)
echo
echo "CCSD energy lines:"
grep -iE 'Total energy|Correlation energy|Reference energy' "$LOG_FILE" | tail -n 5 || \
    echo "  (no CCSD energy line matched — check the log manually)"

# Also pull SCF and RASSCF energies for reference
echo
echo "Reference energies:"
grep -iE 'Total SCF energy|RASSCF root number  1 Total energy' "$LOG_FILE" || \
    echo "  (no SCF/RASSCF energy line matched)"

# Common error markers
if grep -qiE 'MOLCAS_MEM is not defined|Unable to open molcas.env|_MEMORY_ERROR_|Segmentation fault|MPI_ABORT|Orthonormalization Error|Requested module not available|Fortran runtime error' "$LOG_FILE"; then
    echo
    echo "RESULT: runtime error markers found in log." >&2
    echo "        See $LOG_FILE for details." >&2
fi

exit $STATUS
