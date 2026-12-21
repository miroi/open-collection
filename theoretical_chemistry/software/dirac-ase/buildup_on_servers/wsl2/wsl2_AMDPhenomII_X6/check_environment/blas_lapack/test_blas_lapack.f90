program test_blas_lapack

    use, intrinsic :: iso_fortran_env, only: real64, output_unit, error_unit
    implicit none

    integer, parameter :: dp = real64
    real(dp), parameter :: tolerance = 1.0e-12_dp

    integer :: blas_failures
    integer :: lapack_failures
    integer :: total_failures

    blas_failures = 0
    lapack_failures = 0

    write(output_unit, '(A)') &
        '============================================================'
    write(output_unit, '(A)') &
        'BLAS / LAPACK NUMERICAL VALIDATION'
    write(output_unit, '(A)') &
        '============================================================'

    write(output_unit, '(A,ES12.4)') &
        'Numerical tolerance: ', tolerance

    ! --------------------------------------------------------
    ! BLAS tests
    ! --------------------------------------------------------

    call test_dgemm(blas_failures)
    call test_ddot(blas_failures)
    call test_daxpy(blas_failures)

    ! --------------------------------------------------------
    ! LAPACK tests
    ! --------------------------------------------------------

    call test_dgesv(lapack_failures)
    call test_dpotrf(lapack_failures)

    ! --------------------------------------------------------
    ! Final summary
    ! --------------------------------------------------------

    total_failures = blas_failures + lapack_failures

    write(output_unit, '(A)') ''
    write(output_unit, '(A)') &
        '============================================================'
    write(output_unit, '(A)') 'FINAL NUMERICAL TEST SUMMARY'
    write(output_unit, '(A)') &
        '============================================================'

    write(output_unit, '(A,I0)') &
        'BLAS failures:   ', blas_failures

    write(output_unit, '(A,I0)') &
        'LAPACK failures: ', lapack_failures

    write(output_unit, '(A,I0)') &
        'Total failures:  ', total_failures

    if (blas_failures == 0) then
        write(output_unit, '(A)') 'BLAS TEST PASSED'
    else
        write(output_unit, '(A)') 'BLAS TEST FAILED'
    endif

    if (lapack_failures == 0) then
        write(output_unit, '(A)') 'LAPACK TEST PASSED'
    else
        write(output_unit, '(A)') 'LAPACK TEST FAILED'
    endif

    if (total_failures == 0) then
        write(output_unit, '(A)') 'ALL NUMERICAL TESTS PASSED'
    else
        write(error_unit, '(A)') 'NUMERICAL VALIDATION FAILED'
        stop 1
    endif

contains

    ! ========================================================
    ! BLAS DGEMM
    !
    ! C = A * B
    !
    ! A = [1 2]
    !     [3 4]
    !
    ! B = [5 6]
    !     [7 8]
    !
    ! Expected:
    !
    ! C = [19 22]
    !     [43 50]
    ! ========================================================

    subroutine test_dgemm(failures)

        integer, intent(inout) :: failures

        real(dp) :: a(2,2), b(2,2), c(2,2)
        real(dp) :: expected(2,2)
        real(dp) :: error

        write(output_unit, '(A)') ''
        write(output_unit, '(A)') 'TEST 1: BLAS DGEMM'

        a = reshape([ &
            1.0_dp, 3.0_dp, &
            2.0_dp, 4.0_dp ], [2,2])

        b = reshape([ &
            5.0_dp, 7.0_dp, &
            6.0_dp, 8.0_dp ], [2,2])

        expected = reshape([ &
            19.0_dp, 43.0_dp, &
            22.0_dp, 50.0_dp ], [2,2])

        c = 0.0_dp

        call dgemm( &
            'N', 'N', &
            2, 2, 2, &
            1.0_dp, &
            a, 2, &
            b, 2, &
            0.0_dp, &
            c, 2)

        error = maxval(abs(c - expected))

        write(output_unit, '(A)') 'Computed matrix:'
        write(output_unit, '(2F16.8)') c(1,:)
        write(output_unit, '(2F16.8)') c(2,:)

        write(output_unit, '(A,ES12.4)') &
            'Maximum absolute error: ', error

        call check_result('DGEMM', error, failures)

    end subroutine test_dgemm

    ! ========================================================
    ! BLAS DDOT
    !
    ! x = [1,2,3]
    ! y = [4,5,6]
    !
    ! dot(x,y) = 32
    ! ========================================================

    subroutine test_ddot(failures)

        integer, intent(inout) :: failures

        real(dp) :: x(3), y(3)
        real(dp) :: result, error

        real(dp), external :: ddot

        write(output_unit, '(A)') ''
        write(output_unit, '(A)') 'TEST 2: BLAS DDOT'

        x = [1.0_dp, 2.0_dp, 3.0_dp]
        y = [4.0_dp, 5.0_dp, 6.0_dp]

        result = ddot(3, x, 1, y, 1)

        error = abs(result - 32.0_dp)

        write(output_unit, '(A,F16.8)') &
            'Computed dot product: ', result

        write(output_unit, '(A,ES12.4)') &
            'Absolute error: ', error

        call check_result('DDOT', error, failures)

    end subroutine test_ddot

    ! ========================================================
    ! BLAS DAXPY
    !
    ! y = alpha*x + y
    !
    ! alpha = 2
    ! x = [1,2,3]
    ! y = [4,5,6]
    !
    ! Expected y = [6,9,12]
    ! ========================================================

    subroutine test_daxpy(failures)

        integer, intent(inout) :: failures

        real(dp) :: x(3), y(3)
        real(dp) :: expected(3)
        real(dp) :: error

        write(output_unit, '(A)') ''
        write(output_unit, '(A)') 'TEST 3: BLAS DAXPY'

        x = [1.0_dp, 2.0_dp, 3.0_dp]
        y = [4.0_dp, 5.0_dp, 6.0_dp]

        expected = [6.0_dp, 9.0_dp, 12.0_dp]

        call daxpy(3, 2.0_dp, x, 1, y, 1)

        error = maxval(abs(y - expected))

        write(output_unit, '(A)') 'Computed vector:'
        write(output_unit, '(3F16.8)') y

        write(output_unit, '(A,ES12.4)') &
            'Maximum absolute error: ', error

        call check_result('DAXPY', error, failures)

    end subroutine test_daxpy

    ! ========================================================
    ! LAPACK DGESV
    !
    ! Solve A*x = b
    !
    ! A = [3 1]
    !     [1 2]
    !
    ! b = [9,8]
    !
    ! Expected x = [2,3]
    ! ========================================================

    subroutine test_dgesv(failures)

        integer, intent(inout) :: failures

        real(dp) :: a(2,2), rhs(2)
        real(dp) :: expected(2)
        real(dp) :: error

        integer :: ipiv(2)
        integer :: info

        write(output_unit, '(A)') ''
        write(output_unit, '(A)') 'TEST 4: LAPACK DGESV'

        a = reshape([ &
            3.0_dp, 1.0_dp, &
            1.0_dp, 2.0_dp ], [2,2])

        rhs = [9.0_dp, 8.0_dp]

        expected = [2.0_dp, 3.0_dp]

        call dgesv(2, 1, a, 2, ipiv, rhs, 2, info)

        write(output_unit, '(A,I0)') &
            'DGESV INFO: ', info

        if (info /= 0) then
            failures = failures + 1
            write(error_unit, '(A)') 'DGESV FAILED'
            return
        endif

        error = maxval(abs(rhs - expected))

        write(output_unit, '(A)') 'Computed solution:'
        write(output_unit, '(2F16.8)') rhs

        write(output_unit, '(A,ES12.4)') &
            'Maximum absolute error: ', error

        call check_result('DGESV', error, failures)

    end subroutine test_dgesv

    ! ========================================================
    ! LAPACK DPOTRF
    !
    ! Cholesky factorization:
    !
    ! A = L * transpose(L)
    !
    ! A = [4 2]
    !     [2 3]
    !
    ! Expected:
    !
    ! L = [2 0]
    !     [1 sqrt(2)]
    ! ========================================================

    subroutine test_dpotrf(failures)

        integer, intent(inout) :: failures

        real(dp) :: a(2,2)
        real(dp) :: expected(2,2)
        real(dp) :: error

        integer :: info

        write(output_unit, '(A)') ''
        write(output_unit, '(A)') 'TEST 5: LAPACK DPOTRF'

        a = reshape([ &
            4.0_dp, 2.0_dp, &
            2.0_dp, 3.0_dp ], [2,2])

        expected = 0.0_dp

        expected(1,1) = 2.0_dp
        expected(2,1) = 1.0_dp
        expected(2,2) = sqrt(2.0_dp)

        call dpotrf('L', 2, a, 2, info)

        write(output_unit, '(A,I0)') &
            'DPOTRF INFO: ', info

        if (info /= 0) then
            failures = failures + 1
            write(error_unit, '(A)') 'DPOTRF FAILED'
            return
        endif

        ! LAPACK only defines the requested triangle.
        ! Ignore the unchanged upper triangle.

        a(1,2) = 0.0_dp

        error = maxval(abs(a - expected))

        write(output_unit, '(A)') 'Computed Cholesky factor:'
        write(output_unit, '(2F16.8)') a(1,:)
        write(output_unit, '(2F16.8)') a(2,:)

        write(output_unit, '(A,ES12.4)') &
            'Maximum absolute error: ', error

        call check_result('DPOTRF', error, failures)

    end subroutine test_dpotrf

    ! ========================================================
    ! Shared numerical validation
    ! ========================================================

    subroutine check_result(name, error, failures)

        character(len=*), intent(in) :: name
        real(dp), intent(in) :: error
        integer, intent(inout) :: failures

        ! The comparison also rejects NaN because
        ! NaN <= tolerance evaluates to false.

        if (error <= tolerance) then

            write(output_unit, '(A)') &
                trim(name) // ' PASSED'

        else

            failures = failures + 1

            write(error_unit, '(A)') &
                trim(name) // ' FAILED'

        endif

    end subroutine check_result

end program test_blas_lapack
