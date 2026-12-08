import numpy as np
from ase.build import fcc111, add_adsorbate
from ase.constraints import FixAtoms
from ase.optimize import BFGS
from ase.calculators.singlepoint import SinglePointCalculator
from tblite.ase import TBLite

# ---------- 1. Build Au(111) slab ----------
# Au experimental lattice constant ~4.08 Å; if tblite performs poorly on metals, 
# the lattice constant can be manually specified, e.g., a=4.17
slab = fcc111('Au', size=(2, 2, 3), vacuum=10.0)

# Fix the bottom two layers to simulate the bulk environment
tags = slab.get_tags()
constraint = FixAtoms(mask=[tag >= 2 for tag in tags])
slab.set_constraint(constraint)

# ---------- 2. Define calculator ----------
calc = TBLite(method="GFN2-xTB")
slab.calc = calc

# ---------- 3. Optimize clean slab ----------
opt_slab = BFGS(slab, logfile='opt_slab.log')
opt_slab.run(fmax=0.05)
E_slab = slab.get_potential_energy()
print(f"Clean slab energy: {E_slab:.4f} eV")

# ---------- 4. Add Hg atom and optimize adsorption structure ----------
# Common adsorption sites: 'ontop', 'bridge', 'hollow' (fcc/hcp)
# Typical initial height for Hg on Au(111) is around 2.0-2.5 Å
add_adsorbate(slab, 'Hg', height=2.2, position='hollow')
# The adsorbate has tag=0 and is not constrained

# Since constraints have already been set, ASE will automatically preserve them
# Reassign the calculator (the atoms object has changed)
slab.calc = calc

opt_ads = BFGS(slab, logfile='opt_ads.log')
opt_ads.run(fmax=0.05)
E_slab_Hg = slab.get_potential_energy()
print(f"Slab+Hg energy: {E_slab_Hg:.4f} eV")

# ---------- 5. Calculate isolated Hg atom energy ----------
from ase import Atoms
hg_atom = Atoms('Hg', positions=[(0, 0, 0)])
hg_atom.calc = calc
E_Hg = hg_atom.get_potential_energy()
print(f"Isolated Hg energy: {E_Hg:.4f} eV")

# ---------- 6. Adsorption energy ----------
E_ads = E_slab_Hg - E_slab - E_Hg
print(f"\nHg adsorption energy on Au(111): {E_ads:.4f} eV")
