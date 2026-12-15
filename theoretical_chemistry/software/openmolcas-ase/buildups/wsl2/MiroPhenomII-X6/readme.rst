OpenMolcas on WSL2 MiroPhenomII-X6
===================================

create conda environment for buildup
-------------------------------------

conda create -n openmolcas -c conda-forge cmake make compilers openblas hdf5 pyparsing

git clone https://gitlab.com/Molcas/OpenMolcas.git

cd OpenMolcas
git submodule update --init External/lapack
git submodule update --init --recursive
cd ..

conda create -n openmolcas -c conda-forge cmake make compilers openblas hdf5 pyparsing
conda install -c conda-forge openmpi hdf5=*=mpi_openmpi* cmake make compilers openblas armadillo boost gsl pyparsing

(base) miroi@MiroPhenomII-X6:~/work/software/openmolcas-gitlab/OpenMolcas/.conda create -n openmolcas -c conda-forge cmake make compilers openblas hdf5 pyparsing

# To activate this environment, use
#
#     $ conda activate openmolcas
#
# To deactivate an active environment, use
#
#     $ conda deactivate


