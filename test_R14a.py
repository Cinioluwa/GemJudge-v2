import pytest
from R14a import modified_fibonacci # Assuming solution is in solution.py

def test_zero_case():
    """Test for n=0, which should be an empty list."""
    assert modified_fibonacci(0) == []

def test_small_case():
    """Test for a small n value."""
    assert modified_fibonacci(3) == [0.0, 1.0, 1.0]

def test_first_modification_boundary():
    """Test around the 9th term, which gets modified."""
    expected = [0.0, 1.0, 1.0, 2.0, 3.0, 5.0, 8.0, 13.0, 35.0]
    # Use pytest.approx for comparing lists of floats
    assert modified_fibonacci(9) == pytest.approx(expected)

def test_larger_case_with_multiple_modifications():
    """Test a larger n that includes the 18th term modification."""
    expected_n20 = [
        0.0, 1.0, 1.0, 2.0, 3.0, 5.0, 8.0, 13.0, 35.0, 48.0, 83.0,
        131.0, 214.0, 345.0, 559.0, 904.0, 1463.0, 2661.6666666666665,
        4124.666666666666, 6786.333333333333
    ]
    assert modified_fibonacci(20) == pytest.approx(expected_n20)

def test_large_input_performance():
    """This test checks if the solution is fast enough for a large n."""
    # We don't need to check the full list, just that it completes.
    # The runner script will measure the time it takes.
    result = modified_fibonacci(1000)
    assert len(result) == 1000