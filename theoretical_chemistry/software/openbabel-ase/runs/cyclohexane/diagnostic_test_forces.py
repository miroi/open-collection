import numpy as np
from ase.calculators.fd import calculate_numerical_forces
from run_uff_opt import smiles_to_atoms, OpenBabelFFCalculator

atoms = smiles_to_atoms("C1CCCCC1")
atoms.calc = OpenBabelFFCalculator("uff")

f_analytic = atoms.get_forces()
f_numeric = calculate_numerical_forces(atoms, eps=1e-4)

print("max |f_analytic - f_numeric| =", np.abs(f_analytic - f_numeric).max())
print("max |f_analytic + f_numeric| =", np.abs(f_analytic + f_numeric).max())
