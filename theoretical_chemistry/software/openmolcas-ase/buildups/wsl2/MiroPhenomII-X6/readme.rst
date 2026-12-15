OpenMolcas on WSL2 MiroPhenomII-X6
===================================

clone 
------
git clone https://gitlab.com/Molcas/OpenMolcas.git

cd OpenMolcas
git submodule update --init External/lapack
git submodule update --init --recursive
(base) miroi@MiroPhenomII-X6:~/work/software/openmolcas-gitlab/OpenMolcas/.git submodule update --init --recursive
Submodule 'External/NECI' (https://github.com/fkfest/NECI_STABLE.git) registered for path 'External/NECI'
Submodule 'External/efp' (https://github.com/libefp2/libefp) registered for path 'External/efp'
Submodule 'External/libmsym' (https://github.com/mcodev31/libmsym.git) registered for path 'External/libmsym'
Submodule 'External/libwfa' (https://github.com/libwfa/libwfa.git) registered for path 'External/libwfa'
Cloning into '/home/miroi/work/software/openmolcas-gitlab/OpenMolcas/External/NECI'...

Cloning into '/home/miroi/work/software/openmolcas-gitlab/OpenMolcas/External/efp'...
Cloning into '/home/miroi/work/software/openmolcas-gitlab/OpenMolcas/External/libmsym'...
Cloning into '/home/miroi/work/software/openmolcas-gitlab/OpenMolcas/External/libwfa'...
Submodule path 'External/NECI': checked out '558e88c5ae6c30d0505a9badbc69111be0866ba1'
Submodule 'External/fypp' (https://github.com/aradi/fypp.git) registered for path 'External/NECI/External/fypp'
Cloning into '/home/miroi/work/software/openmolcas-gitlab/OpenMolcas/External/NECI/External/fypp'...
Submodule path 'External/NECI/External/fypp': checked out 'abd25189d2ee1055bfe4c359189e3b8f841230f5'
Submodule path 'External/efp': checked out '7d1ff5fd2bd3c26a411473a1853d0ad37d823e61'
Submodule path 'External/libmsym': checked out '0e0b831c17839b3a60feae282a61636253d5d38c'
Submodule path 'External/libwfa': checked out 'a44aca25a30795008ca3326467cf619a474cb9f1'
(base) miroi@MiroPhenomII-X6:~/work/software/openmolcas-gitlab/OpenMolcas/.

cd ..


create conda environment for buildup
-------------------------------------

conda create -n openmolcas-v1 -c conda-forge \
  "_x86_64-microarch-level=1" \
  "python=3.12" \
  "cmake<3.30" \
  "gcc=13" "gxx=13" "gfortran=13" \
  make openmpi "hdf5=*=mpi_openmpi*" \
  openblas armadillo libboost-devel gsl pyparsing

conda remove --force cmake rhash
pip install cmake
hash -r
which cmake && cmake --version

conda install -c conda-forge "libboost-devel=1.86.*"

CC=mpicc FC=mpifort CXX=mpicxx cmake \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_PREFIX_PATH=$CONDA_PREFIX \
  -DMPI=ON \
  -DGA=ON \
  -DGA_BUILD=ON \
  -DOPENMP=ON \
  -DLINALG=Internal \
  -DHDF5=ON \
  -DTOOLS=ON \
  -DDMRG=ON \
  -DNEVPT2=ON \
  -DWFA=ON \
  -DMSYM=ON \
  -DFDE=ON \
  -DEFPLIB=ON \
  -DGEN1INT=ON \
  ..

make -j6






