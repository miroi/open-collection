=================================
Instalacia a overenie prostredia
=================================

AMD PhenomII X6
---------------

wget https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-Linux-x86_64.sh -O ~/miniforge.sh
bash ~/miniforge.sh -b -p ~/miniforge3

  alias con='source ~/miniforge3/bin/activate base; echo -n "miniforge activated: "; conda --version'

conda activate myenv

mamba create -n myenv python=3.12 -y

conda activate myenv


mamba install -c conda-forge ase "pytorch=*=cpu*" mopac nwchem -y
pip install mace-torch

mamba install -c conda-forge "numpy>=2.0,<2.4" -y
echo "numpy >=2.0,<2.4" >> ~/miniforge3/envs/myenv/conda-meta/pinned


mamba install -c conda-forge mopac nwchem -y


Using Materials Project MACE for MACECalculator with /home/miroi/.cache/mace/20231210mace128L0_energy_epoch249model
