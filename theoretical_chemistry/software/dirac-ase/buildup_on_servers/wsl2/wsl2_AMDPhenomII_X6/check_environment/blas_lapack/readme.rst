===================
CHECK BLAS & LAPACK
===================

chmod +x check_blas_lapack_env.sh

set -o pipefail

./check_blas_lapack_env.sh \
    2>&1 | tee check_blas_lapack_env.log

(myenv) miroi@MiroPhenomII-X6:~/work/git-projects/open-collection/theoretical_chemistry/software/dirac-ase/buildup_on_servers/wsl2/wsl2_AMDPhenomII_X6/check_environment/blas_lapack/.ls -lt blas_lapack_env_test/
total 80
-rw-r--r-- 1 miroi miroi 30719 Dec 21 21:26 environment_check.log
-rw-r--r-- 1 miroi miroi  1092 Dec 21 21:26 summary.txt
-rw-r--r-- 1 miroi miroi  1170 Dec 21 21:26 blas_lapack_output.log
-rwxr-xr-x 1 miroi miroi 21248 Dec 21 21:26 test_blas_lapack*
-rw-r--r-- 1 miroi miroi 15488 Dec 21 21:26 conda_packages.txt
(myenv) miroi@MiroPhenomII-X6:~/work/git-projects/open-collection/theoretical_chemistry/software/dirac-ase/buildup_on_servers/wsl2/wsl2_AMDPhenomII_X6/check_environment/blas_lapack/.
