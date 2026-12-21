====================================
DIRAC-ASE buildup on AMD PhenomII-X6
====================================

clone
-----
miroi@MiroPhenomII-X6:~/work/software/dirac-gitlab/.git clone git@gitlab.com:dirac/dirac.git

(myenv) miroi@MiroPhenomII-X6:~/work/software/dirac-gitlab/dirac/.gsu
Submodule 'external/stieltjes' (https://gitlab.com/stieltjes/stieltjes.git) registered for path 'external/stieltjes'
Submodule 'external/unit-tests' (https://gitlab.com/dirac/unit-tests.git) registered for path 'external/unit-tests'
Cloning into '/home/miroi/work/software/dirac-gitlab/dirac/external/stieltjes'...
Cloning into '/home/miroi/work/software/dirac-gitlab/dirac/external/unit-tests'...
Submodule path 'external/stieltjes': checked out '2b2afc95171cacbfdc74e70841a926b4601755d3'
Submodule path 'external/unit-tests': checked out 'e3f563d69403bbabccadc58dcf88f86459e7db0b'


(myenv) miroi@MiroPhenomII-X6:~/work/software/dirac-gitlab/dirac/.export OMPI_FC=/usr/bin/gfortran-15
(myenv) miroi@MiroPhenomII-X6:~/work/software/dirac-gitlab/dirac/.export OMPI_CC=/usr/bin/gcc-15
(myenv) miroi@MiroPhenomII-X6:~/work/software/dirac-gitlab/dirac/.export OMPI_CXX=/usr/bin/g++-15
(myenv) miroi@MiroPhenomII-X6:~/work/software/dirac-gitlab/dirac/.mpif90 --version
GNU Fortran (Ubuntu 15.2.0-16ubuntu1) 15.2.0
Copyright (C) 2025 Free Software Foundation, Inc.
This is free software; see the source for copying conditions.  There is NO
warranty; not even for MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.

(myenv) miroi@MiroPhenomII-X6:~/work/software/dirac-gitlab/dirac/.mpicc --version
gcc-15 (Ubuntu 15.2.0-16ubuntu1) 15.2.0
Copyright (C) 2025 Free Software Foundation, Inc.
This is free software; see the source for copying conditions.  There is NO
warranty; not even for MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.

(myenv) miroi@MiroPhenomII-X6:~/work/software/dirac-gitlab/dirac/.mpicxx --versionmpif90 --showme:command
/usr/bin/g++-15 --versionmpif90
(myenv) miroi@MiroPhenomII-X6:~/work/software/dirac-gitlab/dirac/.mpicc --showme:command
/usr/bin/gcc-15
(myenv) miroi@MiroPhenomII-X6:~/work/software/dirac-gitlab/dirac/.mpicxx --showme:command
/usr/bin/g++-15
(myenv) miroi@MiroPhenomII-X6:~/work/software/dirac-gitlab/dirac/.

(myenv) miroi@MiroPhenomII-X6:~/work/software/dirac-gitlab/dirac/.export FFLAGS="-O2 -march=x86-64 -mtune=generic"
(myenv) miroi@MiroPhenomII-X6:~/work/software/dirac-gitlab/dirac/.export CFLAGS="-O2 -march=x86-64 -mtune=generic"
(myenv) miroi@MiroPhenomII-X6:~/work/software/dirac-gitlab/dirac/.export CXXFLAGS="-O2 -march=x86-64 -mtune=generic"
(myenv) miroi@MiroPhenomII-X6:~/work/software/dirac-gitlab/dirac/.
(myenv) miroi@MiroPhenomII-X6:~/work/software/dirac-gitlab/dirac/.export OPENBLAS_NUM_THREADS=1
(myenv) miroi@MiroPhenomII-X6:~/work/software/dirac-gitlab/dirac/.export OMP_NUM_THREADS=1



./setup --mpi \
    --fc=mpif90 \
    --cc=mpicc \
    --cxx=mpicxx \
    --tblis=OFF \
    --exatensor=OFF \
    --pcmsolver=OFF \
    --pelib=OFF \
    build_phenom_mpi_gcc15ubuntu \
    2>&1 | tee configure_phenom_mpi_gcc15ubuntu.log


