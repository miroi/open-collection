from pyscf import gto, scf, lo

# 1. Define methane molecule
mol = gto.M(
    atom='''
    C  0.0000  0.0000  0.0000
    H  0.6291  0.6291  0.6291
    H -0.6291 -0.6291  0.6291
    H -0.6291  0.6291 -0.6291
    H  0.6291 -0.6291 -0.6291
    ''',
    basis='cc-pvdz',
    unit='Angstrom'
)

# 2. RHF calculation
mf = scf.RHF(mol).run()

# 3. Pipek-Mezey localization with IAO populations
#    Must pass mf= when using pop_method='iao'
occ_orbs = mf.mo_coeff[:, mf.mo_occ > 0]
pm = lo.PipekMezey(mol, occ_orbs, mf=mf)
pm.pop_method = 'iao'
loc_orb = pm.kernel()

print("Localized orbital coefficients shape:", loc_orb.shape)
