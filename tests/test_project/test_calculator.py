"""Tests for calculator module."""
import pytest
from calculator import (
    add_numbers, process_data, calculate_area_rectangle, calculate_area_square,
    function_with_shadowing, create_calculator, calculate_fibonacci,
    complex_with_side_effects, create_multiplier, counter
)
import calculator  # For resetting global counter

def test_calc():
    """Test basic calc function."""
    assert add_numbers(2, 3) == 5
    assert add_numbers(-1, 1) == 0

def test_process_data():
    """Test process_data function."""
    assert process_data(150, True, True, True) == 300
    assert process_data(150, False, False, False) == 150

def test_calculate_area_rectangle():
    """Test rectangle area calculation."""
    assert calculate_area_rectangle(4, 5) == 20
    with pytest.raises(ValueError):
        calculate_area_rectangle(-1, 5)

def test_calculate_area_square():
    """Test square area calculation."""
    assert calculate_area_square(4) == 16
    with pytest.raises(ValueError):
        calculate_area_square(-1)

# Edge case tests
def test_name_shadowing():
    """Test that name shadowing is handled correctly."""
    result = function_with_shadowing()  # Call the calculator function
    assert result == 20  # Should use local variable, not function

def test_lambda_reference():
    """Test that function references in lambdas work after refactoring."""
    result = create_calculator()
    assert result == 7  # 3 + 4

def test_recursive_function():
    """Test that recursive function renaming preserves correctness."""
    assert calculate_fibonacci(0) == 0
    assert calculate_fibonacci(1) == 1
    assert calculate_fibonacci(5) == 5  # 0,1,1,2,3,5
    assert calculate_fibonacci(7) == 13

def test_side_effects_order():
    """CRITICAL: Test that side effect order is preserved.

    This test will fail if refactoring changes the order of counter increments.
    """
    calculator.counter = 0  # Reset global counter

    # Case 1: value <= 10, no side effects
    result1 = complex_with_side_effects(5)
    assert result1 == 5
    assert calculator.counter == 0

    # Case 2: 10 < value <= 20, one side effect
    calculator.counter = 0
    result2 = complex_with_side_effects(15)
    assert calculator.counter == 1
    assert result2 == 16  # 15 + 1

    # Case 3: value > 20, two side effects in order
    calculator.counter = 0
    result3 = complex_with_side_effects(25)
    assert calculator.counter == 3  # +1, then +2
    assert result3 == 75  # 25 * 3

def test_closure_scope():
    """Test that closures are preserved correctly."""
    multiplier = create_multiplier()
    assert multiplier(10) == 50  # 10 * 5 (closure's calc, not function)
