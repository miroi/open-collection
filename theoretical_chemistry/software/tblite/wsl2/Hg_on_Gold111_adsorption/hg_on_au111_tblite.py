import numpy as np
from ase.build import fcc111, add_adsorbate
from ase.constraints import FixAtoms
from ase.optimize import BFGS
from ase.calculators.calculator import CalculationFailed
from tblite.ase import TBLite

# ---------- 1. Build Au(111) slab ----------
slab = fcc111('Au', size=(2, 2, 3), vacuum=10.0, a=4.08)

# Fix bottom two layers (tags 2 and 3)
tags = slab.get_tags()
slab.set_constraint(FixAtoms(mask=[tag >= 2 for tag in tags]))

# ---------- 2. Calculator with aggressive convergence settings ----------
def make_calc():
    return TBLite(
        method="GFN2-xTB",
        electronic_temperature=3000,   # very high smearing for metallic Au
        max_iterations=1000,
        mixer_damping=0.1,             # slow, stable charge mixing
    )

# ---------- 3. Optimize clean slab ----------
slab.calc = make_calc()
try:
    BFGS(slab, logfile='opt_slab.log').run(fmax=0.1, steps=200)
except CalculationFailed as e:
    print("Clean slab optimization failed:", e)
    raise

E_slab = slab.get_potential_energy()
print(f"Clean slab energy: {E_slab:.4f} eV")

# ---------- 4. Add Hg at fcc hollow site ONLY ----------
# 'fcc' places Hg above the fcc hollow (third layer atom underneath)
add_adsorbate(slab, 'Hg', height=2.3, position='fcc')

slab.calc = make_calc()
try:
    BFGS(slab, logfile='opt_ads.log').run(fmax=0.1, steps=200)
except CalculationFailed as e:
    print("Adsorption optimization failed:", e)
    raise

E_slab_Hg = slab.get_potential_energy()
print(f"Slab+Hg energy: {E_slab_Hg:.4f} eV")

# ---------- 5. Isolated Hg ----------
from ase import Atoms
hg = Atoms('Hg', positions=[(0, 0, 0)], cell=[15, 15, 15], pbc=True)
hg.calc = make_calc()
E_Hg = hg.get_potential_energy()
print(f"Isolated Hg energy: {E_Hg:.4f} eV")

# ---------- 6. Adsorption energy ----------
E_ads = E_slab_Hg - E_slab - E_Hg
print(f"\nHg adsorption energy on Au(111) fcc hollow: {E_ads:.4f} eV")
