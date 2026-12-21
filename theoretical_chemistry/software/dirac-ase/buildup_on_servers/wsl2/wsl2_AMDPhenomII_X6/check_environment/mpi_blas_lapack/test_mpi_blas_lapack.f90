program test_mpi_blas_lapack

    use mpi
    implicit none

    integer, parameter :: dp = kind(1.0d0)
    integer :: ierr, rank, nprocs
    integer :: n, ntasks, task, info
    integer :: i, j, failures_local, failures_global
    integer, allocatable :: ipiv(:)

    real(dp), allocatable :: a(:,:), b(:,:), c(:,:)
    real(dp), allocatable :: m(:,:), rhs(:,:), xtrue(:)

    real(dp) :: t0, t1
    real(dp) :: t_blas_local, t_lapack_local
    real(dp) :: t_blas, t_lapack, t_total
    real(dp) :: err_local, err_global
    real(dp) :: checksum_local, checksum_global
    real(dp) :: expected_value, scale

    character(len=32) :: arg

    call MPI_Init(ierr)
    call MPI_Comm_rank(MPI_COMM_WORLD, rank, ierr)
    call MPI_Comm_size(MPI_COMM_WORLD, nprocs, ierr)

    n = 200
    ntasks = 24

    call get_command_argument(1, arg)
    if (len_trim(arg) > 0) then
        read(arg, *, iostat=ierr) n
        if (ierr /= 0) n = -1
    endif

    call get_command_argument(2, arg)
    if (len_trim(arg) > 0) then
        read(arg, *, iostat=ierr) ntasks
        if (ierr /= 0) ntasks = -1
    endif

    if (n < 2 .or. n > 2000 .or. ntasks < 1 .or. &
        ntasks > 100000) then
        if (rank == 0) print *, 'Invalid N or NTASKS'
        call MPI_Abort(MPI_COMM_WORLD, 1, ierr)
    endif

    allocate(a(n,n), b(n,n), c(n,n))
    allocate(m(n,n), rhs(n,1), xtrue(n), ipiv(n))

    ! Matrices chosen to give an analytically known DGEMM result.
    a = 0.0_dp
    b = 0.0_dp

    do i = 1, n
        a(i,i) = 2.0_dp
        b(i,i) = 3.0_dp
    enddo

    ! LAPACK system: diagonal matrix with known solution x = 1.
    xtrue = 1.0_dp

    t_blas_local = 0.0_dp
    t_lapack_local = 0.0_dp
    err_local = 0.0_dp
    checksum_local = 0.0_dp
    failures_local = 0

    call MPI_Barrier(MPI_COMM_WORLD, ierr)

    t0 = MPI_Wtime()

    ! Distribute a fixed total number of tasks among ranks.
    do task = rank + 1, ntasks, nprocs

        ! ------------------------------------------
        ! BLAS DGEMM
        ! ------------------------------------------

        c = 0.0_dp

        t1 = MPI_Wtime()

        call dgemm('N','N',n,n,n, &
                   1.0_dp,a,n,b,n,0.0_dp,c,n)

        t_blas_local = t_blas_local + MPI_Wtime() - t1

        ! Expected C = 6*I.
        do j = 1, n
            do i = 1, n
                expected_value = 0.0_dp
                if (i == j) expected_value = 6.0_dp

                err_local = max(err_local, &
                    abs(c(i,j) - expected_value))
            enddo
        enddo

        checksum_local = checksum_local + sum(c)

        ! ------------------------------------------
        ! LAPACK DGESV
        ! ------------------------------------------

        m = 0.0_dp

        do i = 1, n
            m(i,i) = 2.0_dp + real(i,dp)/real(n,dp)
        enddo

        rhs(:,1) = 0.0_dp

        do i = 1, n
            rhs(i,1) = m(i,i)
        enddo

        t1 = MPI_Wtime()

        call dgesv(n,1,m,n,ipiv,rhs,n,info)

        t_lapack_local = t_lapack_local + MPI_Wtime() - t1

        if (info /= 0) then
            failures_local = failures_local + 1
        else
            err_local = max(err_local, &
                maxval(abs(rhs(:,1) - xtrue)))
        endif

    enddo

    ! Synchronize before completing wall-time measurement.
    call MPI_Barrier(MPI_COMM_WORLD, ierr)

    t_total = MPI_Wtime() - t0

    ! Maximum computation time among MPI processes.
    call MPI_Allreduce(t_blas_local,t_blas,1, &
        MPI_DOUBLE_PRECISION,MPI_MAX,MPI_COMM_WORLD,ierr)

    call MPI_Allreduce(t_lapack_local,t_lapack,1, &
        MPI_DOUBLE_PRECISION,MPI_MAX,MPI_COMM_WORLD,ierr)

    call MPI_Allreduce(MPI_IN_PLACE,t_total,1, &
        MPI_DOUBLE_PRECISION,MPI_MAX,MPI_COMM_WORLD,ierr)

    call MPI_Allreduce(err_local,err_global,1, &
        MPI_DOUBLE_PRECISION,MPI_MAX,MPI_COMM_WORLD,ierr)

    call MPI_Allreduce(checksum_local,checksum_global,1, &
        MPI_DOUBLE_PRECISION,MPI_SUM,MPI_COMM_WORLD,ierr)

    call MPI_Allreduce(failures_local,failures_global,1, &
        MPI_INTEGER,MPI_SUM,MPI_COMM_WORLD,ierr)

    if (rank == 0) then

        print *, '========================================'
        print *, 'MPI + BLAS + LAPACK BENCHMARK'
        print *, '========================================'

        print *, 'MPI processes:', nprocs
        print *, 'Matrix dimension:', n
        print *, 'Total tasks:', ntasks

        print *, 'BLAS time (s):', t_blas
        print *, 'LAPACK time (s):', t_lapack
        print *, 'Total time (s):', t_total

        print *, 'Maximum error:', err_global
        print *, 'Checksum:', checksum_global

        scale = abs(checksum_global - &
                    6.0_dp*real(n,dp)*real(ntasks,dp))

        print *, 'Checksum error:', scale

        if (failures_global == 0 .and. &
            err_global < 1.0d-10 .and. scale < 1.0d-8) then

            print *, 'MPI BLAS LAPACK TEST PASSED'

        else

            print *, 'MPI BLAS LAPACK TEST FAILED'

        endif

    endif

    deallocate(a,b,c,m,rhs,xtrue,ipiv)

    call MPI_Finalize(ierr)

    if (failures_global /= 0 .or. &
        err_global >= 1.0d-10 .or. scale >= 1.0d-8) stop 1

end program test_mpi_blas_lapack
