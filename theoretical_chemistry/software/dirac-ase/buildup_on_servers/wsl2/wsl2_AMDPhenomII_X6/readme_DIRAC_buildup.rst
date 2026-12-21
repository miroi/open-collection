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

(myenv) miroi@MiroPhenomII-X6:~/work/software/dirac-gitlab/dirac/build_phenom_mpi_gcc15ubuntu/.m -j4

(myenv) miroi@MiroPhenomII-X6:~/work/software/dirac-gitlab/dirac/build_phenom_mpi_gcc15ubuntu/.ldd dirac.x
        linux-vdso.so.1 (0x000076163455e000)
        libmpi_mpifh.so.40 => /home/miroi/miniforge3/envs/myenv/lib/libmpi_mpifh.so.40 (0x00007616344e1000)
        libmpi.so.40 => /home/miroi/miniforge3/envs/myenv/lib/libmpi.so.40 (0x0000761620400000)
        libgfortran.so.5 => /home/miroi/miniforge3/envs/myenv/lib/libgfortran.so.5 (0x0000761620000000)
        libm.so.6 => /usr/lib/x86_64-linux-gnu/libm.so.6 (0x000076161feda000)
        libmvec.so.1 => /usr/lib/x86_64-linux-gnu/libmvec.so.1 (0x000076161fddf000)
        libgomp.so.1 => /home/miroi/miniforge3/envs/myenv/lib/libgomp.so.1 (0x000076161fccf000)
        libgcc_s.so.1 => /home/miroi/miniforge3/envs/myenv/lib/libgcc_s.so.1 (0x00007616344aa000)
        libc.so.6 => /usr/lib/x86_64-linux-gnu/libc.so.6 (0x000076161fa00000)
        libucc.so.1 => /home/miroi/miniforge3/envs/myenv/lib/./libucc.so.1 (0x00007616207c2000)
        libopen-pal.so.80 => /home/miroi/miniforge3/envs/myenv/lib/./libopen-pal.so.80 (0x000076161f8dc000)
        libdl.so.2 => /usr/lib/x86_64-linux-gnu/libdl.so.2 (0x00007616344a3000)
        libfabric.so.1 => /home/miroi/miniforge3/envs/myenv/lib/./libfabric.so.1 (0x000076161f70d000)
        libucp.so.0 => /home/miroi/miniforge3/envs/myenv/lib/./libucp.so.0 (0x000076161f62f000)
        libucs.so.0 => /home/miroi/miniforge3/envs/myenv/lib/./libucs.so.0 (0x000076162039a000)
        libucm.so.0 => /home/miroi/miniforge3/envs/myenv/lib/./libucm.so.0 (0x0000761634487000)
        libuct.so.0 => /home/miroi/miniforge3/envs/myenv/lib/./libuct.so.0 (0x0000761620784000)
        libnl-route-3.so.200 => /home/miroi/miniforge3/envs/myenv/lib/./libnl-route-3.so.200 (0x000076161fc37000)
        libnl-3.so.200 => /home/miroi/miniforge3/envs/myenv/lib/./libnl-3.so.200 (0x0000761620375000)
        libpthread.so.0 => /usr/lib/x86_64-linux-gnu/libpthread.so.0 (0x000076162077f000)
        librt.so.1 => /usr/lib/x86_64-linux-gnu/librt.so.1 (0x000076162077a000)
        libutil.so.1 => /usr/lib/x86_64-linux-gnu/libutil.so.1 (0x0000761620370000)
        libevent_core-2.1.so.7 => /home/miroi/miniforge3/envs/myenv/lib/./libevent_core-2.1.so.7 (0x000076161f5f6000)
        libevent_pthreads-2.1.so.7 => /home/miroi/miniforge3/envs/myenv/lib/./libevent_pthreads-2.1.so.7 (0x000076162036b000)
        libhwloc.so.15 => /home/miroi/miniforge3/envs/myenv/lib/./libhwloc.so.15 (0x000076161f598000)
        libpmix.so.2 => /home/miroi/miniforge3/envs/myenv/lib/./libpmix.so.2 (0x000076161f200000)
        /lib64/ld-linux-x86-64.so.2 (0x0000761634560000)
        libquadmath.so.0 => /home/miroi/miniforge3/envs/myenv/lib/./libquadmath.so.0 (0x000076161f54f000)
        librdmacm.so.1 => /home/miroi/miniforge3/envs/myenv/lib/././librdmacm.so.1 (0x000076161f52d000)
        libefa.so.1 => /home/miroi/miniforge3/envs/myenv/lib/././libefa.so.1 (0x000076161fc25000)
        libibverbs.so.1 => /home/miroi/miniforge3/envs/myenv/lib/././libibverbs.so.1 (0x000076161f508000)
        libatomic.so.1 => /home/miroi/miniforge3/envs/myenv/lib/././libatomic.so.1 (0x000076161f4fc000)
        libxml2.so.2 => /home/miroi/miniforge3/envs/myenv/lib/././libxml2.so.2 (0x000076161f09b000)
        libz.so.1 => /home/miroi/miniforge3/envs/myenv/lib/./././libz.so.1 (0x000076161f4e1000)
        liblzma.so.5 => /home/miroi/miniforge3/envs/myenv/lib/./././liblzma.so.5 (0x000076161f4af000)
        libiconv.so.2 => /home/miroi/miniforge3/envs/myenv/lib/./././libiconv.so.2 (0x000076161ef88000)
(myenv) miroi@MiroPhenomII-X6:~/work/software/dirac-gitlab/dirac/build_phenom_mpi_gcc15ubuntu/.

(myenv) miroi@MiroPhenomII-X6:~/work/software/dirac-gitlab/dirac/build_phenom_mpi_gcc15ubuntu/.ctest -VV -L short
 
 8/108 Test  #97: bed_isotropic ..................................   Passed   16.78 sec
 9/108 Test  #98: localization ...................................   Passed   26.99 sec

11/108 Test #100: krci_properties_omega_tdm ......................   Passed    2.96 sec


(myenv) miroi@MiroPhenomII-X6:~/work/software/dirac-gitlab/dirac/build_phenom_mpi_gcc15ubuntu/.export DIRAC_MPI_COMMAND="mpirun -np 2"
(myenv) miroi@MiroPhenomII-X6:~/work/software/dirac-gitlab/dirac/build_phenom_mpi_gcc15ubuntu/.ctest -L short
Test project /home/miroi/work/software/dirac-gitlab/dirac/build_phenom_mpi_gcc15ubuntu
        Start  33: mcscf_h2o
  1/108 Test  #33: mcscf_h2o ......................................***Failed    5.22 sec
        Start  53: eedm_mhyp_ensps_krci
  2/108 Test  #53: eedm_mhyp_ensps_krci ...........................   Passed   10.32 sec
        Start  92: e_edm_finite_field_fscc
  3/108 Test  #92: e_edm_finite_field_fscc ........................   Passed    4.95 sec
        Start  93: reladc_dip
  4/108 Test  #93: reladc_dip .....................................   Passed    3.98 sec
        Start  94: x2c-SCF_to_4c-SCF
  5/108 Test  #94: x2c-SCF_to_4c-SCF ..............................   Passed    8.60 sec
        Start  95: xyz_symmetry_recognition
  6/108 Test  #95: xyz_symmetry_recognition .......................   Passed   37.07 sec
        Start  96: nmqm_operator
  7/108 Test  #96: nmqm_operator ..................................   Passed   17.19 sec
        Start  97: bed_isotropic
  8/108 Test  #97: bed_isotropic ..................................   Passed   11.10 sec
        Start  98: localization
  9/108 Test  #98: localization ...................................   Passed   27.86 sec
        Start  99: krci_properties_perm_dipmom
 10/108 Test  #99: krci_properties_perm_dipmom ....................   Passed    8.46 sec
        Start 100: krci_properties_omega_tdm
 11/108 Test #100: krci_properties_omega_tdm ......................   Passed    3.00 sec
        Start 101: huckel_start
 12/108 Test #101: huckel_start ...................................   Passed   15.50 sec
       Start 102: cosci_tmom
 13/108 Test #102: cosci_tmom .....................................   Passed   11.65 sec
        Start 103: reladc_sipeigv
 14/108 Test #103: reladc_sipeigv .................................   Passed    4.00 sec
        Start 104: bed_anisotropic
 15/108 Test #104: bed_anisotropic ................................   Passed   10.82 sec
        Start 105: response_lao_magnetiz_dft
 16/108 Test #105: response_lao_magnetiz_dft ......................   Passed   13.11 sec
        Start 106: dft_pp86
 17/108 Test #106: dft_pp86 .......................................   Passed   17.69 sec
        Start 107: bss_energy
 18/108 Test #107: bss_energy .....................................   Passed    8.50 sec
        Start 108: acmoin
 19/108 Test #108: acmoin .........................................   Passed   24.72 sec
        Start 109: ashift
 20/108 Test #109: ashift .........................................   Passed    7.11 sec
        Start 110: dft_cam
 21/108 Test #110: dft_cam ........................................   Passed   12.66 sec
        Start 111: eomee_fc_cvs
 22/108 Test #111: eomee_fc_cvs ...................................   Passed   17.78 sec
        Start 112: response_lao_shield
 23/108 Test #112: response_lao_shield ............................   Passed   18.29 sec
        Start 113: response_lao_magnetiz
 24/108 Test #113: response_lao_magnetiz ..........................   Passed   16.40 sec
        Start 114: response_hf_polarizability
 25/108 Test #114: response_hf_polarizability .....................   Passed   11.65 sec
        Start 115: response_pv_efg
 26/108 Test #115: response_pv_efg ................................   Passed    3.97 sec
        Start 116: reladc_fano
 27/108 Test #116: reladc_fano ....................................   Passed    2.07 sec
        Start 117: cosci_methods
 28/108 Test #117: cosci_methods ..................................   Passed   19.32 sec
        Start 118: response_nonrel
