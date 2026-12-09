CH4 MO Localization
===================

python ch4_rhf_pipekmezey.py  > ch4_rhf_pipekmezey.py_logfile

analyze
-------
python analyze_ibos.py > analyze_ibos.py_logfile

display
-------
pip install pymovis

pymovis ibo_0.cube
Saved ibo_0.png

pymovis ibo_1.cube
Saved ibo_1.png

pymovis ibo_2.cube
Saved ibo_2.png

pymovis ibo_3.cube
Saved ibo_3.png

pymovis ibo_4.cube
Saved ibo_4.png

display and manipulate
----------------------
conda install -c conda-forge mayavi

python -m ase.visualize.mlab ibo_1.cube
python -m ase.visualize.mlab ibo_1.cube -c -0.03,0.03

THE BEST
~~~~~~~~
python view_ibos_3d.py


