from pyscf import gto, scf, lo

mol = gto.M(atom='''C 0 0 0; H 0.63 0.63 0.63; H -0.63 -0.63 0.63; H -0.63 0.63 -0.63; H 0.63 -0.63 -0.63''', basis='ccpvdz')
mf = scf.RHF(mol).run()

# Using IBO (PM with IAO populations)
ibo = lo.PipekMezey(mol, mf.mo_coeff[:, mf.mo_occ > 0], pop_method='iao')
ibo.init_guess = 'atomic'  # or 'random' to avoid local minima
ibo.kernel()
