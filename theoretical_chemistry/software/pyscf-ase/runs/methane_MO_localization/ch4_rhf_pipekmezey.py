"""
CH4 RHF/cc-pVDZ  ->  IAO-Pipek-Mezey localization
-------------------------------------------------
Correct population extraction:
  pm.atomic_pops returns shape (natm, nmo, nmo)
  pop[A, i] = raw[A, i, i]   (diagonal over orbital indices)

Uses np.ptp() instead of ndarray.ptp() for NumPy 2.x compatibility.
Tries several initial guesses to escape PM local minima and keeps
the solution with the most equivalent set of four valence orbitals.
"""

import numpy as np
from pyscf import gto, scf, lo
from pyscf.tools import cubegen

# 1. Molecule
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

# 2. RHF
mf = scf.RHF(mol).run()
print(f"\nRHF energy = {mf.e_tot:.10f} Ha")
print(f"Number of occupied orbitals = {np.count_nonzero(mf.mo_occ)}")
occ_orbs = mf.mo_coeff[:, mf.mo_occ > 0]
nocc = occ_orbs.shape[1]

# 3. Try several initial guesses, keep the most "sp3-like" result
def analyze(loc_orb):
    """Return (pop, core_idx, valence_idx, c_vals, spread)."""
    pm = lo.PipekMezey(mol, occ_orbs, mf=mf)
    pm.pop_method = 'iao'
    # Re-run only the analysis, not localization, by wrapping:
    return None  # placeholder; we will inline below


def populations(loc_orb):
    pm = lo.PipekMezey(mol, occ_orbs, mf=mf)
    pm.pop_method = 'iao'
    raw = np.asarray(pm.atomic_pops(mol, loc_orb))
    if raw.ndim == 3:
        return np.einsum('aii->ai', raw)
    return raw


def score(loc_orb):
    pop = populations(loc_orb)
    core_idx = int(np.argmax(pop[0, :]))
    val = [i for i in range(nocc) if i != core_idx]
    c = np.array([pop[0, i] for i in val])
    # Want: C-dominated (mean high) AND four equivalent (spread small)
    return c.mean() - 5.0 * (c.max() - c.min())


best = None
for guess in ['atomic', 'random', 'random', 'random', 'random']:
    pm = lo.PipekMezey(mol, occ_orbs, mf=mf)
    pm.pop_method = 'iao'
    pm.init_guess = guess
    try:
        loc_orb = pm.kernel()
    except Exception as e:
        print(f"init_guess='{guess}' failed: {e}")
        continue
    s = score(loc_orb)
    print(f"init_guess='{guess}'  score = {s:.4f}")
    if best is None or s > best[0]:
        best = (s, loc_orb, guess)

score_best, loc_orb, guess_best = best
print(f"\nBest init_guess = '{guess_best}'  (score = {score_best:.4f})")

# 4. Final populations
pop = populations(loc_orb)
print("\nPer-atom populations per localized orbital:")
print(np.round(pop, 4))

orb_sums = pop.sum(axis=0)
print(f"\nOrbital sums: {np.round(orb_sums, 4)}")

# 5. Core vs valence
core_idx = int(np.argmax(pop[0, :]))
valence_idx = [i for i in range(nocc) if i != core_idx]
print(f"\nCore orbital: {core_idx}  "
      f"(C={pop[0, core_idx]:.4f}, H sum={pop[1:, core_idx].sum():.4f})")
print(f"Valence orbitals: {valence_idx}")

# 6. Equivalence check
print("\nValence orbital analysis:")
print(f"{'orb':>4} {'C pop':>8} {'H max':>8} {'H atom':>8} {'C+H':>8}")

c_vals = []
for i in valence_idx:
    h = pop[1:, i]
    hm = float(h.max())
    ha = int(h.argmax()) + 1
    c = float(pop[0, i])
    c_vals.append(c)
    print(f"{i:>4} {c:>8.4f} {hm:>8.4f} {ha:>8} {c+hm:>8.4f}")

c_vals = np.array(c_vals)
spread = c_vals.max() - c_vals.min()
print(f"\nC population: mean={c_vals.mean():.4f}, "
      f"std={c_vals.std():.6f}, max-min={spread:.6f}")

if spread < 1e-3 and c_vals.mean() > 0.5:
    print("=> Four equivalent sp3-like C-H bond orbitals.")
else:
    print("=> Not equivalent or not C-dominated; "
          "try more random restarts or a different locmethod.")

# 7. Cube files
for i in range(nocc):
    cubegen.orbital(mol, f'ibo_{i}.cube', loc_orb[:, i])
    print(f"Wrote ibo_{i}.cube")

print("\nDone.")
