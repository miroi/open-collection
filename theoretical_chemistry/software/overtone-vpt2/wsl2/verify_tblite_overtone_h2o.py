from ase.build import molecule
from ase.optimize import BFGS
from tblite.ase import TBLite
from overtone import calculate_anharmonics

def setup_calculator():
    return TBLite(method="GFN2-xTB", verbosity=0, accuracy=0.01)

atoms = molecule("H2O")
atoms.calc = setup_calculator()
BFGS(atoms).run(fmax=1e-4)

result = calculate_anharmonics(atoms, setup_calculator, "water",
                               derivative_source="forces", intensities=True, max_quanta=3)
result.transitions_table()
