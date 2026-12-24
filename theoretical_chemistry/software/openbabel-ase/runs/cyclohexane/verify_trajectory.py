## Verify the trajectory is sensible
from ase.io import read
t = read('cyclohexane_uff_opt.traj', index=':')
print(len(t), 'frames')
for i, a in enumerate(t):
    print(f'{i:2d}  E = {a.get_potential_energy():.6f} eV  fmax = {abs(a.get_forces()).max():.4f}')
