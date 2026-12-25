#
# Au bulk UFF geometry optimization with OpenBabel (non-PBC aware)
# Compare against experimental lattice constant

import io
from ase.build import bulk
from ase.io import write
from openbabel import pybel
from openbabel import openbabel as ob

# Experimental reference (300 K)
A_EXP = 4.078  # Angstrom

# 1. Create the bulk structure
atoms = bulk('Au', 'fcc', a=4.08, cubic=True)
atoms = atoms.repeat((2, 2, 2))
print(f"Total atoms: {len(atoms)}")
print(f"Initial lattice a: 4.08 A (experimental: {A_EXP} A)")

# 2. Convert to CIF and read into Pybel
cif_buffer = io.BytesIO()
write(cif_buffer, atoms, format='cif')
cif_string = cif_buffer.getvalue().decode('utf-8')
mol = pybel.readstring("cif", cif_string)

# 3. Check PBC preservation
if mol.unitcell:
    print(f"\nUnit cell preserved: a = {mol.unitcell.GetA():.2f} A")
    print(f"Atoms: {len(mol.atoms)}")

# 4. UFF geometry optimization (NOTE: OpenBabel UFF does NOT use PBC)
print("\n--- Running UFF optimization (non-PBC aware) ---")
ff = ob.OBForceField.FindForceField("UFF")
setup_ok = ff.Setup(mol.OBMol)
if not setup_ok:
    print("ERROR: UFF setup failed")
else:
    print("UFF setup successful")
    ff.ConjugateGradients(500, 1.0e-4)
    ff.GetCoordinates(mol.OBMol)
    print("UFF optimization completed")

# 5. Extract optimized coordinates and compare
# Note: UFF optimization in OpenBabel does not preserve PBC,
# so the "lattice constant" after optimization is not meaningful
# for a periodic crystal. We report the RMS displacement instead.
opt_coords = []
for atom in mol.atoms:
    opt_coords.append(atom.coords)

# Calculate RMS displacement from initial positions
import numpy as np
init_coords = atoms.get_positions()
opt_coords = np.array(opt_coords)
rmsd = np.sqrt(np.mean(np.sum((opt_coords - init_coords)**2, axis=1)))
print(f"\nRMS displacement after UFF optimization: {rmsd:.4f} A")
print("(Large RMSD indicates UFF is distorting the crystal, as expected without PBC)")

# 6. Write outputs
mol.write("cif", "Au_bulk_uff_optimized.cif", overwrite=True)
print("\nWrote Au_bulk_uff_optimized.cif")

write("Au_bulk_uff.extxyz", atoms, format="extxyz")
print("Wrote Au_bulk_uff.extxyz (original structure)")
