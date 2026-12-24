#
#
#  Working example: SMILES → 3D → ASE → Open Babel UFF energy/forces
#
#
import sys
import numpy as np
from io import StringIO

from openbabel import openbabel
from openbabel import pybel

from ase.io.xyz import read_xyz
from ase.io import write
from ase.calculators.calculator import Calculator, all_properties
from ase.units import kJ, mol
from ase.optimize import BFGS

import ase

# ---------- 0. Version report ----------
def print_versions():
    print("=" * 60)
    print("Environment / library versions")
    print("=" * 60)
    print(f"Python       : {sys.version.split()[0]}")
    print(f"ASE          : {ase.__version__}")
    print(f"Open Babel   : {openbabel.OBReleaseVersion()}")
    try:
        import openbabel as _ob_pkg
        print(f"openbabel pkg: {getattr(_ob_pkg, '__version__', 'n/a')}")
    except Exception:
        pass
    print(f"NumPy        : {np.__version__}")
    try:
        import scipy
        print(f"SciPy        : {scipy.__version__}")
    except Exception:
        pass
    try:
        import matplotlib
        print(f"Matplotlib   : {matplotlib.__version__}")
    except Exception:
        pass
    print("=" * 60)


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

        # Open Babel returns gradient = -force; ASE wants forces.
        # GetGradient requires an OBAtom* (1-based indexing via GetAtom).
        forces = np.zeros((len(atoms), 3))
        for i in range(obmol.NumAtoms()):
            ob_atom = obmol.GetAtom(i + 1)
            grad = obff.GetGradient(ob_atom)
            forces[i] = -np.array([grad.GetX(), grad.GetY(), grad.GetZ()]) * kJ / mol

        self.results["energy"] = energy
        self.results["forces"] = forces


# ---------- 3. Run it ----------
if __name__ == "__main__":
    print_versions()

    atoms = smiles_to_atoms("C1CCCCC1")   # cyclohexane
    print(f"Loaded {len(atoms)} atoms from SMILES")
    print("Initial energy:",
          OpenBabelFFCalculator().get_potential_energy(atoms), "eV")

    atoms.calc = OpenBabelFFCalculator(forcefield="uff")

    # Trajectory file: ASE native .traj format (append every step)
    traj_path = "cyclohexane_uff_opt.traj"

    opt = BFGS(atoms,
               logfile="uff_opt.log",
               trajectory=traj_path)

    opt.run(fmax=0.05)

    print("Optimized energy:", atoms.get_potential_energy(), "eV")
    print("Max force:", np.abs(atoms.get_forces()).max(), "eV/Å")

    # Final optimized structure
    write("cyclohexane_uff_opt.xyz", atoms)

    # Also export the whole trajectory as multi-frame XYZ for inspection
    write("cyclohexane_uff_opt_all.xyz", traj_path, format="xyz")

    # Quick trajectory summary
    from ase.io import read
    traj = read(traj_path, index=":")
    print(f"Trajectory written: {traj_path} ({len(traj)} frames)")
    print(f"Multi-frame XYZ   : cyclohexane_uff_opt_all.xyz")

