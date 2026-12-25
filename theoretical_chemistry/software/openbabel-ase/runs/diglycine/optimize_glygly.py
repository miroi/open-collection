import numpy as np
from openbabel import openbabel as ob
from openbabel import pybel

from ase import Atoms
from ase.calculators.calculator import Calculator, all_changes
from ase.optimize import BFGS
from ase.io import write
from ase.build import minimize_rotation_and_translation


class OpenBabelForceFieldCalculator(Calculator):
    """Custom ASE Calculator wrapping Open Babel's OBForceField."""

    implemented_properties = ["energy", "forces"]

    # Conversion factor: 1 kJ/mol = 0.010364269656262174 eV
    KJMOL_TO_EV = 0.010364269656262174

    def __init__(self, obmol_template: ob.OBMol, forcefield: str = "mmff94", **kwargs):
        super().__init__(**kwargs)
        # Clone the OBMol so bond orders, aromaticity, and atom types stay intact
        self.obmol = ob.OBMol(obmol_template)
        self.ff_name = forcefield

        self.ff = ob.OBForceField.FindForceField(self.ff_name)
        if self.ff is None:
            raise ValueError(f"Force field '{self.ff_name}' not found in Open Babel.")

        if not self.ff.Setup(self.obmol):
            raise RuntimeError(f"Failed to set up '{self.ff_name}' for this molecule.")

        unit = self.ff.GetUnit()  # Returns "kcal/mol" or "kJ/mol"
        if unit == "kcal/mol":
            self.unit_to_ev = 4.184 * self.KJMOL_TO_EV
        elif unit == "kJ/mol":
            self.unit_to_ev = self.KJMOL_TO_EV
        else:
            raise ValueError(f"Unsupported Open Babel energy unit: {unit}")

    def calculate(self, atoms=None, properties=["energy", "forces"], system_changes=all_changes):
        super().calculate(atoms, properties, system_changes)

        # 1. Push updated ASE coordinates (Angstroms) into OBMol
        positions = self.atoms.get_positions()
        for i, pos in enumerate(positions):
            ob_atom = self.obmol.GetAtom(i + 1)  # Open Babel uses 1-based indexing
            ob_atom.SetVector(float(pos[0]), float(pos[1]), float(pos[2]))

        # 2. Update coordinates in the force field and evaluate energy + forces
        self.ff.SetCoordinates(self.obmol)
        energy_raw = self.ff.Energy(True)  # True = compute analytical gradients/forces
        energy_ev = energy_raw * self.unit_to_ev

        # 3. Extract analytical forces: in Open Babel, GetGradient() returns -dE/dx
        forces_ev_ang = np.zeros((len(self.atoms), 3), dtype=float)
        for i in range(len(self.atoms)):
            ob_atom = self.obmol.GetAtom(i + 1)
            grad = self.ff.GetGradient(ob_atom)
            forces_ev_ang[i, 0] = grad.GetX() * self.unit_to_ev
            forces_ev_ang[i, 1] = grad.GetY() * self.unit_to_ev
            forces_ev_ang[i, 2] = grad.GetZ() * self.unit_to_ev

        self.results["energy"] = energy_ev
        self.results["forces"] = forces_ev_ang


def load_mol_as_ase_and_ob(filepath: str):
    """Reads an MDL .mol/.sdf file via Pybel and constructs an aligned ASE Atoms object."""
    pybel_mol = next(pybel.readfile("mol", filepath))
    obmol = pybel_mol.OBMol

    symbols = []
    positions = []
    for atom in pybel_mol.atoms:
        symbols.append(atom.atomicnum)
        positions.append(atom.coords)

    ase_atoms = Atoms(numbers=symbols, positions=positions)
    return ase_atoms, obmol


def save_obmol(obmol_template: ob.OBMol, positions: np.ndarray, out_filepath: str, fmt: str = "mol"):
    """Saves updated coordinates back into a chemical file (.mol, .pdb, etc.) preserving bonds."""
    mol_copy = ob.OBMol(obmol_template)
    for i, pos in enumerate(positions):
        ob_atom = mol_copy.GetAtom(i + 1)
        ob_atom.SetVector(float(pos[0]), float(pos[1]), float(pos[2]))

    conv = ob.OBConversion()
    conv.SetOutFormat(fmt)
    conv.WriteFile(mol_copy, out_filepath)


def compute_rmsd(ref_atoms: Atoms, opt_atoms: Atoms, heavy_only: bool = False) -> float:
    """Computes optimal Kabsch-aligned RMSD (in Angstroms) between two ASE Atoms objects."""
    ref = ref_atoms.copy()
    opt = opt_atoms.copy()

    if heavy_only:
        heavy_mask = [atom.symbol != "H" for atom in ref]
        ref = ref[heavy_mask]
        opt = opt[heavy_mask]

    # Align 'opt' onto 'ref' via Kabsch algorithm (translation + rotation)
    minimize_rotation_and_translation(ref, opt)
    diff = ref.get_positions() - opt.get_positions()
    return float(np.sqrt(np.mean(np.sum(diff**2, axis=1))))


def main():
    input_file = "chemspider10690.mol"
    force_fields = ["mmff94", "mmff94s", "gaff", "uff"]

    # Load reference structure
    ref_atoms, ref_obmol = load_mol_as_ase_and_ob(input_file)
    print(f"Loaded '{input_file}' ({len(ref_atoms)} atoms: {ref_atoms.get_chemical_formula()})\n")

    results_summary = []

    for ff_name in force_fields:
        print(f"--- Optimizing with force field: {ff_name.upper()} ---")
        atoms = ref_atoms.copy()

        try:
            calc = OpenBabelForceFieldCalculator(ref_obmol, forcefield=ff_name)
        except Exception as exc:
            print(f"Skipping {ff_name}: {exc}\n")
            continue

        atoms.calc = calc
        initial_energy = atoms.get_potential_energy()

        # Define output filenames for trajectory, log, and final geometries
        traj_out = f"chemspider10690_opt_{ff_name}.traj"
        log_out = f"chemspider10690_opt_{ff_name}.log"
        xyz_out = f"chemspider10690_opt_{ff_name}.xyz"
        mol_out = f"chemspider10690_opt_{ff_name}.mol"

        # Run ASE BFGS geometry optimization using context manager
        with BFGS(atoms, trajectory=traj_out, logfile=log_out) as opt:
            opt.run(fmax=0.01, steps=500)
            nsteps = opt.nsteps

        final_energy = atoms.get_potential_energy()
        delta_e = final_energy - initial_energy

        # Save final optimized geometry in both .xyz (ASE) and .mol (Open Babel, keeps bonds)
        write(xyz_out, atoms)
        save_obmol(ref_obmol, atoms.get_positions(), mol_out, fmt="mol")

        # Compare against original chemspider10690.mol
        rmsd_all = compute_rmsd(ref_atoms, atoms, heavy_only=False)
        rmsd_heavy = compute_rmsd(ref_atoms, atoms, heavy_only=True)

        results_summary.append({
            "ff": ff_name,
            "steps": nsteps,
            "e_init": initial_energy,
            "e_final": final_energy,
            "delta_e": delta_e,
            "rmsd_all": rmsd_all,
            "rmsd_heavy": rmsd_heavy,
            "traj_out": traj_out,
            "log_out": log_out,
        })
        print(
            f"Converged in {nsteps} steps | Final E: {final_energy:.4f} eV | "
            f"Heavy RMSD: {rmsd_heavy:.4f} Å | Saved: {traj_out}, {log_out}\n"
        )

    # Print comparison summary table
    print("=" * 84)
    print(f"{'Force Field':<12} {'Steps':<7} {'E_init (eV)':<13} {'E_final (eV)':<13} {'All-Atom RMSD':<15} {'Heavy RMSD':<12}")
    print("-" * 84)
    for r in results_summary:
        print(
            f"{r['ff']:<12} {r['steps']:<7} {r['e_init']:<13.4f} {r['e_final']:<13.4f} "
            f"{r['rmsd_all']:<15.4f} {r['rmsd_heavy']:<12.4f}"
        )
    print("=" * 84)


if __name__ == "__main__":
    main()

