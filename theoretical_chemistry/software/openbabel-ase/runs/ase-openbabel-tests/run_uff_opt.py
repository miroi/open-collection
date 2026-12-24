#
#
#  Working example: SMILES → 3D → ASE → Open Babel UFF energy/forces
#
#
import numpy as np
from io import StringIO
from pathlib import Path

import openbabel
from openbabel import pybel          # pybel is the high-level wrapper
from ase.io import read
from ase.io.xyz import read_xyz
from ase.calculators.calculator import Calculator, all_properties
from ase.units import kJ, mol
from ase.optimize import BFGS


# ---------- 1. SMILES -> 3D ASE Atoms via pybel ----------
def smiles_to_atoms(smiles: str, steps: int = 50):
    """Generate a 3D structure from SMILES using Open Babel's force field."""
    mol = pybel.readstring("smi", smiles)
    mol.addh()
    mol.make3D(forcefield="uff", steps=steps)
    xyz_block = mol.write("xyz")
    atoms = next(read_xyz(StringIO(xyz_block), slice(None)))
    return atoms


# ---------- 2. ASE Calculator wrapping Open Babel UFF ----------
class OpenBabelFFCalculator(Calculator):
    implemented_properties = ["energy", "forces"]

    def __init__(self, forcefield="uff", **kwargs):
        super().__init__(**kwargs)
        self.forcefield = forcefield

    @staticmethod
    def _atoms_to_obmol(atoms):
        obmol = openbabel.OBMol()
        for atom in atoms:
            a = obmol.NewAtom()
            a.SetAtomicNum(int(atom.number))
            x, y, z = atom.position
            a.SetVector(float(x), float(y), float(z))
        # XYZ has no bonding info -> perceive it
        obmol.ConnectTheDots()
        obmol.PerceiveBondOrders()
        return obmol

    def calculate(self, atoms=None, properties=all_properties,
                  system_changes=all_properties):
        super().calculate(atoms, properties, system_changes)

        obmol = self._atoms_to_obmol(atoms)
        obff = openbabel.OBForceField.FindForceField(self.forcefield)
        if not obff.Setup(obmol):
            raise RuntimeError(f"OB force field '{self.forcefield}' setup failed")

        energy = obff.Energy() * kJ / mol

        # Open Babel returns gradient = -force; ASE wants forces
        forces = np.zeros((len(atoms), 3))
        for i, atom in enumerate(atoms):
            grad = obff.GetGradient(atom)          # can also index with OBAtom
            forces[i] = -np.array([grad.GetX(), grad.GetY(), grad.GetZ()]) * kJ / mol

        self.results["energy"] = energy
        self.results["forces"] = forces


# ---------- 3. Run it ----------
if __name__ == "__main__":
    atoms = smiles_to_atoms("C1CCCCC1")   # cyclohexane
    print(f"Loaded {len(atoms)} atoms from SMILES")
    print("Initial energy:",
          OpenBabelFFCalculator().get_potential_energy(atoms), "eV")

    atoms.calc = OpenBabelFFCalculator(forcefield="uff")

    opt = BFGS(atoms, logfile="uff_opt.log")
    opt.run(fmax=0.05)

    print("Optimized energy:", atoms.get_potential_energy(), "eV")
    print("Max force:", np.abs(atoms.get_forces()).max(), "eV/Å")

    # Save optimized structure
    from ase.io import write
    write("cyclohexane_uff_opt.xyz", atoms)
