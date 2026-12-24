#
#a Verify final bond lengths (optional)
#
from ase.io import read
import numpy as np
a = read('cyclohexane_uff_opt.xyz')
d = a.get_all_distances()
cc = d[:6,:6]; cc = cc[cc > 0.1]
ch = d[:6,6:]
print('C-C range:', round(cc.min(),3), '-', round(cc.max(),3), 'Å')
print('C-H range:', round(ch.min(),3), '-', round(ch.max(),3), 'Å')
