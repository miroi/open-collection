from ase.build import molecule
from ase.calculators.mopac import MOPAC

# Build water molecule
atoms = molecule('H2O')

# Attach MOPAC calculator, default uses PM7 method
atoms.calc = MOPAC(label='h2o_mopac')

# Trigger calculation (single point)
energy = atoms.get_potential_energy()

# Directly read dipole moment (unit: Debye, converted by ASE)
dipole = atoms.calc.results['dipole']
print("Energy (eV):", energy)
print("Dipole moment (Debye):", dipole)
