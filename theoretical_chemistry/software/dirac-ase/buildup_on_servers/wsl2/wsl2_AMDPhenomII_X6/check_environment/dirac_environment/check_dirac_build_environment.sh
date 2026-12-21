#!/usr/bin/env bash
# DIRAC pre-build audit: read-only with respect to Conda, Ubuntu and DIRAC source.
# Generated test binaries and logs are written only to RESULT_DIR.
set -uo pipefail
EXPECTED_ENV=${EXPECTED_ENV:-myenv}
SYSTEM_CC=${SYSTEM_CC:-/usr/bin/gcc-15}
SYSTEM_CXX=${SYSTEM_CXX:-/usr/bin/g++-15}
SYSTEM_FC=${SYSTEM_FC:-/usr/bin/gfortran-15}
DIRAC_SOURCE=${DIRAC_SOURCE:-$HOME/work/software/dirac-gitlab/dirac}
DIRAC_BUILD=${DIRAC_BUILD:-$DIRAC_SOURCE/build}
SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
RESULT_DIR=${RESULT_DIR:-$SCRIPT_DIR/dirac_build_diagnostics}
mkdir -p "$RESULT_DIR"
LOG=$RESULT_DIR/environment.log
SUMMARY=$RESULT_DIR/summary.txt
: > "$LOG"; : > "$SUMMARY"
exec > >(tee -a "$LOG") 2>&1
PASS=0; FAIL=0; WARN=0
pass(){ echo "[PASS] $*" | tee -a "$SUMMARY"; ((PASS+=1)); }
fail(){ echo "[FAIL] $*" | tee -a "$SUMMARY"; ((FAIL+=1)); }
warn(){ echo "[WARN] $*" | tee -a "$SUMMARY"; ((WARN+=1)); }
section(){ printf '\n========== %s ==========\n' "$*"; }
have(){ command -v "$1" >/dev/null 2>&1; }
required(){ if have "$1" && "$1" --version >/dev/null 2>&1; then pass "$1 runs ($(command -v "$1"))"; else fail "$1 missing or cannot run"; fi; }
optional(){ if have "$1"; then pass "$1 found ($(command -v "$1"))"; else warn "$1 not found (feature-dependent)"; fi; }
isa(){
  local file=$1 label=$2 notes
  notes=$(readelf -n "$file" 2>&1) || { fail "$label ELF notes unreadable"; return; }
  printf '%s\n' "$notes" > "$RESULT_DIR/$(basename "$file").notes.txt"
  if grep -Eq 'x86 ISA needed:.*x86-64-v[234]' <<< "$notes"; then fail "$label declares x86-64-v2/v3/v4";
  elif grep -q 'x86 ISA needed: x86-64-baseline' <<< "$notes"; then pass "$label declares x86-64-baseline";
  else warn "$label has no explicit ISA-needed baseline note"; fi
}
runbin(){ local label=$1 bin=$2; shift 2; if timeout 60 "$bin" "$@"; then pass "$label execution"; else fail "$label execution"; fi; }
section 'SYSTEM / CPU / MEMORY'
date; hostname; uname -a
cat /etc/os-release 2>/dev/null || true
lscpu | grep -E 'Architecture:|Model name:|CPU\(s\):|Core\(s\) per socket:' || true
free -h; df -h "$RESULT_DIR"
if grep -qw sse4_2 /proc/cpuinfo; then pass 'SSE4.2 supported'; else warn 'SSE4.2 absent: use x86-64 baseline binaries'; fi
section 'CONDA AND UBUNTU INVENTORIES'
if [[ -z ${CONDA_PREFIX:-} || ${CONDA_DEFAULT_ENV:-} != "$EXPECTED_ENV" ]]; then
  fail "Activate Conda $EXPECTED_ENV (current: ${CONDA_DEFAULT_ENV:-none})"; exit 1
fi
pass "Conda $EXPECTED_ENV active at $CONDA_PREFIX"
if have conda; then
  conda --version
  conda list > "$RESULT_DIR/conda_packages.txt" && pass 'Conda package inventory' || fail 'Conda package inventory'
  conda list --explicit > "$RESULT_DIR/conda_explicit.txt" || warn 'Conda explicit inventory unavailable'
  conda env export > "$RESULT_DIR/conda_environment.yml" || warn 'Conda YAML export unavailable'
else fail 'conda command missing'; fi
if have dpkg-query; then dpkg-query -W -f='${Package}\t${Version}\t${Status}\n' > "$RESULT_DIR/ubuntu_packages.txt" && pass 'Ubuntu package inventory' || warn 'Ubuntu package inventory'; fi
for pkg in openmpi mpi libblas liblapack libopenblas scalapack gcc gfortran gxx sysroot_linux-64 binutils_impl_linux-64 hdf5 fftw; do
  if awk -v p="$pkg" '$1==p {print; found=1} END {exit !found}' "$RESULT_DIR/conda_packages.txt"; then pass "Conda $pkg"; else warn "Conda $pkg absent"; fi
done
section 'COMPILERS AND BUILD TOOLS'
for cc in "$SYSTEM_CC" "$SYSTEM_CXX" "$SYSTEM_FC"; do
  if [[ -x $cc ]] && "$cc" --version >/dev/null 2>&1; then "$cc" --version | head -n 1; pass "$cc runs"; else fail "$cc unavailable"; fi
done
for tool in cmake ctest ninja make git python pkg-config readelf ldd ar ranlib timeout; do required "$tool"; done
for tool in flex bison perl patch wget curl h5cc h5fc; do optional "$tool"; done
printf 'PATH=%s\n' "$PATH"
for var in FC CC CXX FFLAGS FCFLAGS CFLAGS CXXFLAGS LDFLAGS OMPI_FC OMPI_CC OMPI_CXX LD_LIBRARY_PATH CONDA_BUILD_SYSROOT OPENBLAS_NUM_THREADS OMP_NUM_THREADS TENSOR_EXECUTOR; do
  printf '%s=%s\n' "$var" "${!var:-<unset>}"
done
section 'COMPILER SMOKE TESTS'
cat > "$RESULT_DIR/smoke.c" <<'SRC'
#include <stdio.h>
int main(void){puts("C OK");return 0;}
SRC
cat > "$RESULT_DIR/smoke.cpp" <<'SRC'
#include <iostream>
int main(){std::cout << "C++ OK\n";return 0;}
SRC
cat > "$RESULT_DIR/smoke.f90" <<'SRC'
program smoke
print *, 'Fortran OK'
end program
SRC
for spec in "C|$SYSTEM_CC|c" "CXX|$SYSTEM_CXX|cpp" "Fortran|$SYSTEM_FC|f90"; do
  IFS='|' read -r label compiler ext <<< "$spec"
  binary="$RESULT_DIR/smoke_$label"
  if "$compiler" -O2 -march=x86-64 -mtune=generic "$RESULT_DIR/smoke.$ext" -o "$binary"; then
    pass "$label compilation"; isa "$binary" "$label"; runbin "$label" "$binary"
  else fail "$label compilation"; fi
done
section 'MPI WRAPPERS AND EXECUTION'
# Set overrides only in this diagnostic subprocess; never modify the parent shell.
export OMPI_FC="$SYSTEM_FC" OMPI_CC="$SYSTEM_CC" OMPI_CXX="$SYSTEM_CXX"
mpi_ok=1
for spec in "mpif90|$SYSTEM_FC" "mpicc|$SYSTEM_CC" "mpicxx|$SYSTEM_CXX"; do
  IFS='|' read -r wrapper expected <<< "$spec"
  if ! have "$wrapper"; then fail "$wrapper missing"; mpi_ok=0; continue; fi
  actual=$("$wrapper" --showme:command 2>/dev/null || true)
  echo "$wrapper: $(command -v "$wrapper") -> $actual"
  if [[ $actual == "$expected" ]]; then pass "$wrapper backend correct"; else fail "$wrapper backend mismatch"; mpi_ok=0; fi
done
if have mpirun; then mpirun --version | head -n 1; else fail 'mpirun missing'; mpi_ok=0; fi
if ((mpi_ok)); then
  mpif90 --showme:link
  cat > "$RESULT_DIR/mpi.f90" <<'SRC'
program test
use mpi
implicit none
integer :: ierr, rank, nproc, total
call MPI_Init(ierr)
call MPI_Comm_rank(MPI_COMM_WORLD,rank,ierr)
call MPI_Comm_size(MPI_COMM_WORLD,nproc,ierr)
call MPI_Allreduce(rank,total,1,MPI_INTEGER,MPI_SUM,MPI_COMM_WORLD,ierr)
if (nproc /= 2 .or. total /= 1) call MPI_Abort(MPI_COMM_WORLD,7,ierr)
print *, 'MPI rank',rank,'of',nproc
call MPI_Finalize(ierr)
end program
SRC
  if mpif90 -O2 -march=x86-64 -mtune=generic "$RESULT_DIR/mpi.f90" -o "$RESULT_DIR/mpi_test"; then
    pass 'MPI compilation'; isa "$RESULT_DIR/mpi_test" MPI
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 runbin 'MPI -np 2' mpirun -np 2 "$RESULT_DIR/mpi_test"
  else fail 'MPI compilation'; fi
fi
section 'BLAS/LAPACK ABI AND RUNTIME'
for lib in libblas liblapack libopenblas libscalapack libmpi; do
  if [[ -e "$CONDA_PREFIX/lib/$lib.so" ]]; then pass "$lib exists"; else warn "$lib absent"; fi
done
# Small test exercises 32-bit Fortran integers, DGEMM and DGESV, including numerical checks.
cat > "$RESULT_DIR/math.f90" <<'SRC'
program math
implicit none
integer :: info, ipiv(2)
double precision :: a(2,2),b(2,2),c(2,2),m(2,2),rhs(2)
a=reshape([1d0,3d0,2d0,4d0],[2,2])
b=reshape([5d0,7d0,6d0,8d0],[2,2])
c=0d0
call dgemm('N','N',2,2,2,1d0,a,2,b,2,0d0,c,2)
if(maxval(abs(c-reshape([19d0,43d0,22d0,50d0],[2,2])))>1d-10) stop 1
m=reshape([3d0,1d0,1d0,2d0],[2,2]); rhs=[9d0,8d0]
call dgesv(2,1,m,2,ipiv,rhs,2,info)
if(info/=0 .or. maxval(abs(rhs-[2d0,3d0]))>1d-10) stop 2
print *, 'LP64-style DGEMM/DGESV OK'
end program
SRC
if "$SYSTEM_FC" -O2 -march=x86-64 "$RESULT_DIR/math.f90" -L"$CONDA_PREFIX/lib" -Wl,-rpath,"$CONDA_PREFIX/lib" -llapack -lblas -o "$RESULT_DIR/math_test"; then
  pass 'BLAS/LAPACK link'; isa "$RESULT_DIR/math_test" 'BLAS/LAPACK'
  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 runbin 'BLAS/LAPACK LP64-style' "$RESULT_DIR/math_test"
  ldd "$RESULT_DIR/math_test" > "$RESULT_DIR/math_ldd.txt"
  if grep -q 'not found' "$RESULT_DIR/math_ldd.txt"; then fail 'BLAS/LAPACK missing runtime library'; else pass 'BLAS/LAPACK dynamic dependencies resolved'; fi
else fail 'BLAS/LAPACK link'; fi
warn 'LP64-style test is not a complete proof of BLAS integer ABI; inspect DIRAC CMake runtime probe separately'
section 'OPTIONAL DEPENDENCIES'
for pkg in hdf5 boost fftw zlib; do
  if [[ -f "$CONDA_PREFIX/lib/pkgconfig/$pkg.pc" ]]; then pass "$pkg pkg-config file"; else warn "$pkg pkg-config metadata absent"; fi
done
if have h5cc; then h5cc -showconfig 2>/dev/null | head -n 12 || true; fi
if have h5fc; then h5fc -show 2>/dev/null || true; fi
find "$CONDA_PREFIX/lib" -maxdepth 1 \( -name 'libhdf5*' -o -name 'libboost*' \) -print 2>/dev/null || true
section 'DIRAC SOURCE, OPTIONS, SUBMODULES'
if [[ -f "$DIRAC_SOURCE/setup" && -f "$DIRAC_SOURCE/CMakeLists.txt" ]]; then
  pass "DIRAC source detected: $DIRAC_SOURCE"
  if have git && git -C "$DIRAC_SOURCE" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    git -C "$DIRAC_SOURCE" rev-parse HEAD
    git -C "$DIRAC_SOURCE" submodule status --recursive > "$RESULT_DIR/git_submodules.txt" || warn 'Git submodule inspection failed'
    if grep -Eq '^[-+U]' "$RESULT_DIR/git_submodules.txt"; then warn 'Submodules uninitialized, changed, or conflicted'; else pass 'No flagged submodule statuses'; fi
  fi
  grep -R -n -E 'option\(ENABLE_(TBLIS|EXATENSOR|PELIB|PCMSOLVER)|ENABLE_MATH_INT_TEST|TENSOR_EXECUTOR' "$DIRAC_SOURCE/CMakeLists.txt" "$DIRAC_SOURCE/cmake" 2>/dev/null | head -n 60 > "$RESULT_DIR/dirac_options.txt" || true
  echo "DIRAC options recorded: $RESULT_DIR/dirac_options.txt"
else fail "DIRAC source not found: $DIRAC_SOURCE"; fi
section 'EXISTING CMAKE CACHE (READ ONLY)'
cache="$DIRAC_BUILD/CMakeCache.txt"
if [[ -f $cache ]]; then
  warn "Existing CMake cache: $cache; use a fresh build directory after changing compilers"
  grep -E '^(CMAKE_(C|CXX|Fortran)_COMPILER|ENABLE_(MPI|TBLIS|EXATENSOR|64BIT_INTEGERS|MATH_INT_TEST)|TENSOR_EXECUTOR|BLAS_LIBRARIES|LAPACK_LIBRARIES):' "$cache" | tee "$RESULT_DIR/cache_selected.txt" || true
  for key in CMAKE_C_COMPILER CMAKE_CXX_COMPILER CMAKE_Fortran_COMPILER; do
    grep -E "^${key}:" "$cache" || true
  done
  if grep -Eq '^ENABLE_(TBLIS|EXATENSOR):BOOL=ON' "$cache"; then warn 'Tensor libraries enabled in existing cache; BLIS auto-detection failed previously on this CPU'; fi
  if grep -Eq '^ENABLE_64BIT_INTEGERS:BOOL=OFF' "$cache"; then pass 'DIRAC default integer mode 32-bit in cache'; fi
  if [[ -f "$DIRAC_BUILD/CMakeFiles/CMakeConfigureLog.yaml" ]]; then
    grep -n -m 12 -E 'CPU ISA level|blas_test_run|BLIS|config.mk' "$DIRAC_BUILD/CMakeFiles/CMakeConfigureLog.yaml" || true
  fi
else pass "No cache at $DIRAC_BUILD"; fi
section 'FINAL SUMMARY'
printf 'PASS=%d FAIL=%d WARN=%d\n' "$PASS" "$FAIL" "$WARN"
echo "Report directory: $RESULT_DIR"
cat "$SUMMARY"
if ((FAIL)); then exit 1; fi
exit 0

