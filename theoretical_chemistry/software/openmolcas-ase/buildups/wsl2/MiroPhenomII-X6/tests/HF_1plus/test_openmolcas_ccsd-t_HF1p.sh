#!/usr/bin/env bash
# =============================================================================
# OpenMolcas open-shell CCSD(T) smoke test: HF+ cation (doublet) / 6-31G
#
# HF+ has 9 electrons: 4 doubly-occupied orbitals + 1 SOMO.
# This gives a non-trivial CCSD(T) calculation (unlike LiH+ which only has
# 1 doubly-occupied orbital and cannot form double excitations).
#
# No frozen orbitals — all electrons are correlated.
#
# Workflow:
#   &GATEWAY  -> geometry / basis setup
#   &SEWARD   -> integrals
#   &RASSCF   -> single-determinant ROHF-like reference (4 inactive + 1 active)
#   &MOTRA    -> integral transformation (JobIph)
#   &CCSDT    -> CCSD + noniterative triples (CCT)
# =============================================================================

set -u

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
BUILD_DIR="${1:-$SCRIPT_DIR}"

# Locate pymolcas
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
    exit 1
fi

echo "Using pymolcas: $PYMOLCAS"

# ISA check
for exe in chcc ccsdt; do
    BIN="$BUILD_DIR/bin/${exe}.exe"
    if [[ -x "$BIN" ]] && command -v readelf >/dev/null 2>&1; then
        ISA_NOTE="$(readelf -n "$BIN" 2>/dev/null | grep -m1 'ISA needed' || true)"
        [[ -n "$ISA_NOTE" ]] && echo "${exe}.exe ISA note: $ISA_NOTE"
    fi
done

# Runtime environment
export MOLCAS_WORKDIR="$HOME/molcas_scratch"
export MOLCAS_MEM=2048
export MOLCAS_DISK=20000
export MOLCAS_NPROCS=1
mkdir -p "$MOLCAS_WORKDIR"

# Input: HF+ / 6-31G with no frozen orbitals
INPUT_FILE="/tmp/hf_plus_ccsdt.input"
cat > "$INPUT_FILE" <<'EOF'
&GATEWAY
  Coord
    2
    HF+ cation
    F 0.0 0.0 0.0
    H 0.0 0.0 0.917
  Basis = 6-31G
  Group = C1
&SEWARD
&RASSCF
  Title = HF+ cation (doublet)
  Spin = 2
  Symmetry = 1
  Nactel = 1 0 0
  Inactive = 4 0 0 0
  Ras2 = 1 0 0 0
  OutOrbitals
  Canonical
&MOTRA
  JobIph
&CCSDT
  CCT
  Iterations = 50
  Shift = 0.2,0.2
  Denominators = 2
  Extrapolation = 5,4
  Adaptation = 1
  Triples = 3
  T3Denominators = 0
EOF

echo "----- input -----"
cat "$INPUT_FILE"
echo "-----------------"

# Run
RUNDIR="$MOLCAS_WORKDIR/hf_plus_ccsdt_test_$(date +%Y%m%d_%H%M%S)"
mkdir -p "$RUNDIR"
cd "$RUNDIR" || exit 1

LOG_FILE="$RUNDIR/hf_plus_ccsdt.log"

if "$PYMOLCAS" "$INPUT_FILE" > "$LOG_FILE" 2>&1; then
    STATUS=0
    echo "pymolcas finished successfully (exit 0)."
else
    STATUS=$?
    echo "pymolcas exited with status $STATUS." >&2
fi

echo
echo "Log file: $LOG_FILE"
echo "Last 80 lines:"
tail -n 80 "$LOG_FILE"

echo
if grep -qiE 'Happy landing' "$LOG_FILE"; then
    echo "RESULT: SUCCESS — 'Happy landing!' found."
else
    echo "RESULT: 'Happy landing!' NOT found — inspect $LOG_FILE" >&2
fi

echo
echo "CCSD / CCSD(T) energy lines:"
grep -iE 'Total energy|Correlation energy|Reference energy|Triples|\(T\)' "$LOG_FILE" | tail -n 10 || \
    echo "  (no CCSD energy line found)"

echo
echo "RASSCF reference energy:"
grep -iE 'RASSCF root number  1 Total energy' "$LOG_FILE" || \
    echo "  (no RASSCF energy line matched)"

exit $STATUS
