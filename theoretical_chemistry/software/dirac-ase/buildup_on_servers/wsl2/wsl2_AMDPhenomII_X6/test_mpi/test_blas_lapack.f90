program test_blas_lapack
    implicit none

    double precision :: A(2,2), B(2,2), C(2,2)
    double precision :: M(2,2), rhs(2)
    integer :: ipiv(2), info

    ! BLAS test: C = A * B
    A = reshape([1d0, 3d0, 2d0, 4d0], [2,2])
    B = reshape([5d0, 7d0, 6d0, 8d0], [2,2])

    C = 0d0

    call dgemm('N','N',2,2,2,1d0,A,2,B,2,0d0,C,2)

    print *, 'BLAS DGEMM result:'
    print *, C(1,:)
    print *, C(2,:)

    ! LAPACK test: solve M*x = rhs
    M = reshape([3d0,1d0,1d0,2d0],[2,2])
    rhs = [9d0,8d0]

    call dgesv(2,1,M,2,ipiv,rhs,2,info)

    print *, 'LAPACK DGESV info:', info
    print *, 'Solution:', rhs

    if (info /= 0) stop 1

end program test_blas_lapack
