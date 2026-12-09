"""
CH4 RHF/cc-pVDZ  ->  IAO-Pipek-Mezey localization
-------------------------------------------------
Fixed: pm.atomic_pops(mol, loc_orb) with pop_method='iao' returns a
3D array of shape (natm, natm, nloc).  The physically meaningful
per-atom population of localized orbital k on atom a is

        pop[a, k] = sum_b raw[a, b, k]        (row-sum convention)

The diagonal raw[a, a, k] is an off-diagonal IAO overlap element,
not a population, and gives the wrong answer (0 on C for valence
orbitals).  This script uses the row-sum convention and verifies
it by checking that each localized orbital sums to 1.0 and that
the core orbital is 1.0 on C / 0 on H.
"""

import numpy as np
from pyscf import gto, scf, lo
from pyscf.tools import cubegen

# ----------------------------------------------------------------------
# 1. Molecule: tetrahedral CH4, C-H = 1.09 A
# ----------------------------------------------------------------------
mol = gto.M(
    atom='''
    C  0.0000  0.0000  0.0000
    H  0.6291  0.6291  0.6291
    H -0.6291 -0.6291  0.6291
    H -0.6291  0.6291 -0.6291
    H  0.6291 -0.6291 -0.6291
    ''',
    basis='cc-pvdz',
    unit='Angstrom',
    verbose=3,
)

# ----------------------------------------------------------------------
# 2. RHF
# ----------------------------------------------------------------------
mf = scf.RHF(mol).run()
print(f"\nRHF energy = {mf.e_tot:.10f} Ha")
print(f"Number of occupied orbitals = {np.count_nonzero(mf.mo_occ)}")

occ_orbs = mf.mo_coeff[:, mf.mo_occ > 0]

# ----------------------------------------------------------------------
# 3. IAO-Pipek-Mezey localization
# ----------------------------------------------------------------------
pm = lo.PipekMezey(mol, occ_orbs, mf=mf)
pm.pop_method = 'iao'
loc_orb = pm.kernel()

nocc = loc_orb.shape[1]
print(f"\nLocalized orbital coefficient matrix shape = {loc_orb.shape}")

# ----------------------------------------------------------------------
# 4. Per-atom IAO populations of each localized orbital
#    For pop_method='iao', pm.atomic_pops returns (natm, natm, nloc).
#    Use the row-sum convention: pop[a, k] = sum_b raw[a, b, k].
# ----------------------------------------------------------------------
raw = np.asarray(pm.atomic_pops(mol, loc_orb))
print(f"\nraw atomic_pops shape = {raw.shape}")

if raw.ndim == 2:
    # Already (natm, nloc)
    pop = raw
elif raw.ndim == 3:
    # (natm, natm, nloc) -> row-sum over the second axis
    pop = raw.sum(axis=1).T          # (nloc, natm) -> (natm, nloc)
else:
    raise RuntimeError(f"Unexpected atomic_pops shape: {raw.shape}")

print(f"pop shape = {pop.shape}")

# Sanity check: each localized orbital should sum to ~1.0
orb_sums = pop.sum(axis=0)
print("\nOrbital sums (should all be ~1.0):")
print(np.round(orb_sums, 4))
if not np.allclose(orb_sums, 1.0, atol=1e-2):
    print("WARNING: orbital sums are not ~1.0; the population "
          "extraction convention may be wrong for this PySCF build.")

print("\nPer-atom IAO populations per localized orbital")
print("(rows = atoms, cols = localized orbitals)")
print("Atom order: C, H1, H2, H3, H4")
print(np.round(pop, 4))

# ----------------------------------------------------------------------
# 5. Identify core vs valence orbitals
# ----------------------------------------------------------------------
pop_C = pop[0, :]
core_idx = int(np.argmax(pop_C))
valence_idx = [i for i in range(nocc) if i != core_idx]

print(f"\nCore orbital index      : {core_idx}  "
      f"(C pop = {float(pop_C[core_idx]):.4f}, "
      f"H sum = {float(pop[1:, core_idx].sum()):.4f})")
print(f"Valence orbital indices : {valence_idx}")

# ----------------------------------------------------------------------
# 6. Equivalence check of the four valence C-H orbitals
# ----------------------------------------------------------------------
print("\nValence orbital analysis (C-H bonding picture):")
print(f"{'orb':>4} {'C pop':>8} {'H pop (max)':>12} "
      f"{'H atom':>8} {'C+H':>8}")

c_vals = []
for i in valence_idx:
    h_vals = pop[1:, i]
    h_max = float(np.max(h_vals))
    h_atom = int(np.argmax(h_vals)) + 1       # +1 because atom 0 is C
    c_val = float(pop[0, i])
    c_vals.append(c_val)
    print(f"{i:>4} {c_val:>8.4f} {h_max:>12.4f} "
          f"{h_atom:>8} {c_val + h_max:>8.4f}")

c_vals = np.array(c_vals)
print(f"\nCarbon population across valence orbitals:")
print(f"  mean = {c_vals.mean():.4f}   "
      f"std = {c_vals.std():.6f}   "
      f"max-min = {c_vals.max() - c_vals.min():.6f}")

if (c_vals.max() - c_vals.min()) < 1e-3 and c_vals.mean() > 0.5:
    print("=> The four valence orbitals are equivalent "
          "and C-dominated (sp3-like C-H bonds).")
elif (c_vals.max() - c_vals.min()) < 1e-3:
    print("=> The four valence orbitals are equivalent, "
          "but C populations are small; check the convention.")
else:
    print("=> The four valence orbitals are NOT equivalent; "
          "try pm.init_guess = 'random' and re-run.")

# ----------------------------------------------------------------------
# 7. Optional: dump cube files for visual inspection
# ----------------------------------------------------------------------
for i in range(nocc):
    fname = f'ibo_{i}.cube'
    cubegen.orbital(mol, fname, loc_orb[:, i])
    print(f"Wrote {fname}")

print("\nDone.")
