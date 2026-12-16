OpenMolcas on WSL2 MiroPhenomII-X6
===================================

clone 
------
git clone https://gitlab.com/Molcas/OpenMolcas.git

cd OpenMolcas
(base) miroi@MiroPhenomII-X6:~/work/software/openmolcas-gitlab/OpenMolcas/.git submodule update --init --recursive
cd ..


create conda environment for buildup
-------------------------------------

conda create -n openmolcas-env -c conda-forge \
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
conda install -n openmolcas-env "armadillo<12"

configure and compile
----------------------
sudo apt install build-essential gfortran libopenmpi-dev openmpi-bin

export OMPI_CC=/usr/bin/gcc
export OMPI_CXX=/usr/bin/g++
export OMPI_FC=/usr/bin/gfortran
export CC=$CONDA_PREFIX/bin/mpicc
export FC=$CONDA_PREFIX/bin/mpifort
export CXX=$CONDA_PREFIX/bin/mpicxx
export OMPI_CXXFLAGS="-std=c++14"
export CMAKE_POLICY_VERSION_MINIMUM=3.5

cd ~/work/software/openmolcas-gitlab/OpenMolcas/build
rm -rf *

cmake -DCMAKE_BUILD_TYPE=Release \
      -DCMAKE_PREFIX_PATH=$CONDA_PREFIX \
      -DCMAKE_CXX_STANDARD=14 -DCMAKE_CXX_STANDARD_REQUIRED=ON \
      -DCMAKE_CXX_FLAGS="-std=c++14" \
      -DCMAKE_POLICY_VERSION_MINIMUM=3.5 \
      -DMPI=ON -DGA=ON -DGA_BUILD=ON -DOPENMP=ON \
      -DLINALG=Internal -DHDF5=ON -DHDF5_PREFER_PARALLEL=TRUE \
      -DTOOLS=ON -DDMRG=OFF -DNEVPT2=OFF -DWFA=ON -DMSYM=ON \
      -DFDE=ON -DEFPLIB=ON .. \
      > cmake.log 2>&1

make -j6 > build.log 2>&1


