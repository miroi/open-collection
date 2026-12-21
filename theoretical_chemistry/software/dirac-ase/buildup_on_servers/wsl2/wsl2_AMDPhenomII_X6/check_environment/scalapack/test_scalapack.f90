program test_scalapack
    use mpi
    implicit none

    integer, parameter :: n = 2
    integer :: ierr, rank, nprocs
    integer :: ictxt, myrow, mycol
    integer :: nprow, npcol
    integer :: desca(9), descb(9), descc(9)
    integer :: info
    integer :: lrows, lcols
    integer :: numroc
    double precision :: a(1,2), b(1,2), c(1,2)
    double precision :: expected(2,2)
    double precision :: err_local, err_global
    integer :: i, j, global_row

    external :: numroc

    call MPI_Init(ierr)
    call MPI_Comm_rank(MPI_COMM_WORLD, rank, ierr)
    call MPI_Comm_size(MPI_COMM_WORLD, nprocs, ierr)

    if (nprocs /= 2) then
        if (rank == 0) print *, 'ERROR: Run with exactly 2 MPI processes.'
        call MPI_Abort(MPI_COMM_WORLD, 1, ierr)
    endif

    nprow = 2
    npcol = 1

    call blacs_get(-1, 0, ictxt)
    call blacs_gridinit(ictxt, 'R', nprow, npcol)
    call blacs_gridinfo(ictxt, nprow, npcol, myrow, mycol)

    lrows = numroc(n, 1, myrow, 0, nprow)
    lcols = numroc(n, 2, mycol, 0, npcol)

    if (lrows /= 1 .or. lcols /= 2) then
        print *, 'ERROR: Unexpected local matrix dimensions.'
        call MPI_Abort(MPI_COMM_WORLD, 2, ierr)
    endif

    call descinit(desca, n, n, 1, 2, 0, 0, ictxt, 1, info)
    if (info /= 0) call MPI_Abort(MPI_COMM_WORLD, 3, ierr)

    call descinit(descb, n, n, 1, 2, 0, 0, ictxt, 1, info)
    if (info /= 0) call MPI_Abort(MPI_COMM_WORLD, 4, ierr)

    call descinit(descc, n, n, 1, 2, 0, 0, ictxt, 1, info)
    if (info /= 0) call MPI_Abort(MPI_COMM_WORLD, 5, ierr)

    global_row = myrow + 1

    if (global_row == 1) then
        a(1,:) = [1d0, 2d0]
        b(1,:) = [5d0, 6d0]
    else
        a(1,:) = [3d0, 4d0]
        b(1,:) = [7d0, 8d0]
    endif

    c = 0d0

    call pdgemm('N', 'N', n, n, n, &
                1d0, a, 1, 1, desca, &
                     b, 1, 1, descb, &
                0d0, c, 1, 1, descc)

    expected(1,:) = [19d0, 22d0]
    expected(2,:) = [43d0, 50d0]

    err_local = maxval(abs(c(1,:) - expected(global_row,:)))

    call MPI_Allreduce(err_local, err_global, 1, MPI_DOUBLE_PRECISION, &
                       MPI_MAX, MPI_COMM_WORLD, ierr)

    print *, 'Rank:', rank, 'BLACS row:', myrow
    print *, 'Local result:', c(1,:)

    if (rank == 0) then
        print *, 'Maximum error:', err_global

        if (err_global < 1d-12) then
            print *, 'SCALAPACK TEST PASSED'
        else
            print *, 'SCALAPACK TEST FAILED'
        endif
    endif

    call blacs_gridexit(ictxt)
    call MPI_Finalize(ierr)

    if (err_global >= 1d-12) stop 1

end program test_scalapack
