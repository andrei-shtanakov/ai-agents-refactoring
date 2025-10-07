"""Sample module with intentional code quality issues.

This module is designed to test the refactoring system with realistic edge cases.
"""

# Issue 1: Poor naming
def add_numbers(x, y):  # NAMING issue
    """Add two numbers."""
    return x + y

# Edge case 1: Name shadowing
def function_with_shadowing():
    """Tests that local variable 'calc' doesn't conflict with function rename."""
    add_numbers = 10  # Local variable shadows function name
    return add_numbers * 2  # Should return 20, not call function

# Edge case 2: Function used in lambda
def create_calculator():
    """Tests that function references in lambdas are handled correctly."""
    # If 'calc' is renamed, this reference must also be updated
    adder = lambda a, b: add_numbers(a, b)
    return adder(3, 4)

# Edge case 3: Recursive naming issue
def calculate_fibonacci(n):  # NAMING issue - should be 'calculate_fibonacci'
    """Recursive function to test rename with self-references."""
    if n <= 1:
        return n
    return calculate_fibonacci(n-1) + calculate_fibonacci(n-2)  # Self-references must be renamed too
def process_data(data, flag1, flag2, flag3):
    """Process data with simplified logic."""
    # Early return for simplest case
    if not flag1:
        return data

    if not flag2:
        return data + 1

    if not flag3:
        return data - 1

    # Handle the complex case
    return _process_complex_data(data)

def _process_complex_data(data):
    """Process data for the complex case (flag1, flag2, flag3 all True)."""
    if data > 100:
        if data < 200:
            return data * 2
        else:
            return data * 3
    else:
        return data

# Issue 3: Code duplication
def calculate_area_rectangle(width, height):  # DUPLICATION issue
    if width <= 0 or height <= 0:
        raise ValueError("Dimensions must be positive")
    return width * height

def calculate_area_square(side):  # DUPLICATION issue
    if side <= 0:
        raise ValueError("Dimensions must be positive")
    return side * side

# Edge case 4: Side effects ordering (critical for refactoring)
counter = 0

def complex_with_side_effects(value):
    """Tests that side effect order is preserved during refactoring.

    CRITICAL: If complexity reducer changes order, counter will be wrong.
    """
    global counter
    if value > 10:
        counter += 1  # Side effect 1
        if value > 20:
            counter += 2  # Side effect 2
            return value * counter
        return value + counter
    return value

# Edge case 5: Closure with same name
def create_multiplier():
    """Tests that closures are preserved correctly."""
    add_numbers = 5  # Different 'calc' in closure scope
    def multiply(x):
        return x * add_numbers  # Uses closure's 'calc', not the function
    return multiply
