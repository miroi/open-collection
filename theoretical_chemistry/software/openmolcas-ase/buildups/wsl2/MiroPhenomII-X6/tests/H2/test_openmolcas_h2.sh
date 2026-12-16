#!/usr/bin/env bash
# =============================================================================
# OpenMolcas smoke test: H2 / STO-3G
#
# Verifies that the freshly built OpenMolcas binaries:
#   1. Load correctly on this CPU (no x86-64-v2/v3 ISA failure)
#   2. Find the Molcas runtime environment (molcas.env / MOLCAS_MEM)
#   3. Run a minimal &GATEWAY / &SEWARD calculation end-to-end
#
# Usage:
#   chmod +x test_openmolcas_h2.sh
#   ./test_openmolcas_h2.sh [path/to/build/dir]
#
# If no build dir is given, the script uses the directory it lives in.
# =============================================================================

set -u                      # error on unset variables (but not -e: we want to
                            # handle failures gracefully and print diagnostics)

# -----------------------------------------------------------------------------
# 1. Locate the OpenMolcas build directory and pymolcas launcher
# -----------------------------------------------------------------------------
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
BUILD_DIR="${1:-$SCRIPT_DIR}"

PYMOLCAS="$BUILD_DIR/pymolcas"

if [[ ! -d "$BUILD_DIR" ]]; then
    echo "ERROR: build directory not found: $BUILD_DIR" >&2
    exit 1
fi

if [[ ! -x "$PYMOLCAS" ]]; then
    # Fall back to a few common locations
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
fi

if [[ ! -x "$PYMOLCAS" ]]; then
    echo "ERROR: pymolcas not found or not executable." >&2
    echo "       Looked in: $BUILD_DIR and common install prefixes." >&2
    echo "       Pass the build directory as the first argument:" >&2
    echo "           ./test_openmolcas_h2.sh /path/to/OpenMolcas/build" >&2
    exit 1
fi

echo "Using pymolcas: $PYMOLCAS"
echo "Build directory: $BUILD_DIR"
echo

# -----------------------------------------------------------------------------
# 2. Sanity-check that the binaries are baseline-ISA (Phenom II / K10 friendly)
# -----------------------------------------------------------------------------
# This is optional but useful: we check the ISA note on seward.exe if present.
SEWARD="$BUILD_DIR/bin/seward.exe"
if [[ -x "$SEWARD" ]] && command -v readelf >/dev/null 2>&1; then
    ISA_NOTE="$(readelf -n "$SEWARD" 2>/dev/null | grep -m1 'ISA needed' || true)"
    if [[ -n "$ISA_NOTE" ]]; then
        echo "seward.exe ISA note: $ISA_NOTE"
        if echo "$ISA_NOTE" | grep -qE 'x86-64-v[234]'; then
            echo "WARNING: seward.exe still declares x86-64-v2/v3 — it may not run" >&2
            echo "         on a CPU without SSE4.1/SSE4.2 (e.g. Phenom II X6)." >&2
        else
            echo "OK: seward.exe is baseline-only."
        fi
    fi
    echo
fi

# -----------------------------------------------------------------------------
# 3. Set the required Molcas runtime variables
# -----------------------------------------------------------------------------
export MOLCAS_WORKDIR="$HOME/molcas_scratch"
export MOLCAS_MEM=2048
export MOLCAS_DISK=20000
export MOLCAS_NPROCS=1

# Make sure the work directory exists
mkdir -p "$MOLCAS_WORKDIR"
echo "MOLCAS_WORKDIR = $MOLCAS_WORKDIR"
echo "MOLCAS_MEM     = $MOLCAS_MEM MB"
echo "MOLCAS_DISK    = $MOLCAS_DISK MB"
echo "MOLCAS_NPROCS  = $MOLCAS_NPROCS"
echo

# -----------------------------------------------------------------------------
# 4. Create the H2 / STO-3G input file
# -----------------------------------------------------------------------------
INPUT_FILE="/tmp/h2.input"

cat > "$INPUT_FILE" <<'EOF'
&GATEWAY
  Coord
    2
    H2 test
    H 0.0 0.0 0.0
    H 0.0 0.0 0.74
  Basis = STO-3G
&SEWARD
EOF

echo "Wrote input file: $INPUT_FILE"
echo "----- input -----"
cat "$INPUT_FILE"
echo "-----------------"
echo

# -----------------------------------------------------------------------------
# 5. Run pymolcas
# -----------------------------------------------------------------------------
# pymolcas is a Python launcher; it will:
#   - locate the OpenMolcas binaries and data files
#   - set up the runtime environment (or read molcas.env)
#   - run &GATEWAY, then &SEWARD
#
# We run it from a clean working directory under MOLCAS_WORKDIR so the
# calculation does not pollute the source/build tree.
# -----------------------------------------------------------------------------
RUNDIR="$MOLCAS_WORKDIR/h2_test_$(date +%Y%m%d_%H%M%S)"
mkdir -p "$RUNDIR"
cd "$RUNDIR" || { echo "ERROR: cannot cd to $RUNDIR" >&2; exit 1; }

echo "Running calculation in: $RUNDIR"
echo

LOG_FILE="$RUNDIR/h2.log"

if "$PYMOLCAS" "$INPUT_FILE" > "$LOG_FILE" 2>&1; then
    STATUS=0
    echo "pymolcas finished successfully (exit 0)."
else
    STATUS=$?
    echo "pymolcas exited with status $STATUS." >&2
fi

echo
echo "Log file: $LOG_FILE"
echo "Last 60 lines of the log:"
echo "------------------------------------------------------------"
tail -n 60 "$LOG_FILE"
echo "------------------------------------------------------------"

# -----------------------------------------------------------------------------
# 6. Quick success check: look for typical OpenMolcas completion markers
# -----------------------------------------------------------------------------
echo
if grep -qiE 'Happy landing|Stop Module|Total CPU time|timing' "$LOG_FILE"; then
    echo "RESULT: likely SUCCESS (found OpenMolcas completion markers)."
else
    echo "RESULT: could not confirm success — inspect $LOG_FILE" >&2
fi

# Also look for common runtime errors
if grep -qiE 'MOLCAS_MEM is not defined|Unable to open molcas.env|_MEMORY_ERROR_|Segmentation fault|MPI_ABORT' "$LOG_FILE"; then
    echo "RESULT: runtime error markers found in log." >&2
    echo "        See $LOG_FILE for details." >&2
fi

exit $STATUS
