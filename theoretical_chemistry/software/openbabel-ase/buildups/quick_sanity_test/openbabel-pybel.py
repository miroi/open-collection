from openbabel import pybel
mol = pybel.readstring("smi", "CCO")
mol.addh()
mol.make3D()
print(mol.write("xyz"))
