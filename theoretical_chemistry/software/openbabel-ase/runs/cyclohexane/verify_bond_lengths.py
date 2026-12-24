#
# Verify final bond lengths
#
from ase.io import read
import numpy as np

a = read('cyclohexane_uff_opt.xyz')
d = a.get_all_distances()

# Bonded C-C: cutoff 1.8 Å
cc = d[:6, :6]
cc_bonded = cc[(cc > 0.1) & (cc < 1.8)]
print(f"C-C bonded: {cc_bonded.min():.3f} - {cc_bonded.max():.3f} Å  (n={len(cc_bonded)//2})")

# Bonded C-H: cutoff 1.3 Å
ch = d[:6, 6:]
ch_bonded = ch[ch < 1.3]
print(f"C-H bonded: {ch_bonded.min():.3f} - {ch_bonded.max():.3f} Å  (n={len(ch_bonded)})")
