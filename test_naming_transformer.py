#!/usr/bin/env python3
"""
Test script for NamingTransformer.

Validates that the transformer works correctly for:
1. Function renaming
2. Class renaming
3. Variable renaming
4. Import updates
"""

import sys
from pathlib import Path
import libcst as cst
from transformers.naming_transformer import NamingTransformer


def test_function_rename():
    """Test function renaming."""
    print("=" * 70)
    print("TEST 1: Function Renaming")
    print("=" * 70)

    code = """
def calc(x, y):
    '''Add two numbers.'''
    return x + y

result = calc(5, 3)
"""

    module = cst.parse_module(code)
    transformer = NamingTransformer(old_name="calc", new_name="add_numbers", target_type="function")
    new_module = module.visit(transformer)

    print("Original code:")
    print(code)
    print("\nTransformed code:")
    print(new_module.code)
    print(f"\n{transformer.get_changes_description()}")

    # Validate
    assert "def add_numbers(x, y):" in new_module.code
    assert "result = add_numbers(5, 3)" in new_module.code
    assert "calc" not in new_module.code

    print("✅ Function rename test PASSED\n")
    return True


def test_class_rename():
    """Test class renaming."""
    print("=" * 70)
    print("TEST 2: Class Renaming")
    print("=" * 70)

    code = """
class myclass:
    def __init__(self):
        pass

obj = myclass()
"""

    module = cst.parse_module(code)
    transformer = NamingTransformer(old_name="myclass", new_name="MyClass", target_type="class")
    new_module = module.visit(transformer)

    print("Original code:")
    print(code)
    print("\nTransformed code:")
    print(new_module.code)
    print(f"\n{transformer.get_changes_description()}")

    # Validate
    assert "class MyClass:" in new_module.code
    assert "obj = MyClass()" in new_module.code
    assert "myclass" not in new_module.code

    print("✅ Class rename test PASSED\n")
    return True


def test_import_update():
    """Test import statement updates."""
    print("=" * 70)
    print("TEST 3: Import Updates")
    print("=" * 70)

    code = """
from calculator import calc, process_data

result = calc(2, 3)
"""

    module = cst.parse_module(code)
    transformer = NamingTransformer(old_name="calc", new_name="add_numbers", target_type="function")
    new_module = module.visit(transformer)

    print("Original code:")
    print(code)
    print("\nTransformed code:")
    print(new_module.code)
    print(f"\n{transformer.get_changes_description()}")

    # Validate
    assert "from calculator import add_numbers, process_data" in new_module.code
    assert "result = add_numbers(2, 3)" in new_module.code
    # Note: "calculator" module name is still there, just not "calc" as identifier
    assert "import calc" not in new_module.code
    assert "result = calc(" not in new_module.code

    print("✅ Import update test PASSED\n")
    return True


def test_edge_case_shadowing():
    """Test that shadowed variables are renamed (intentional behavior)."""
    print("=" * 70)
    print("TEST 4: Edge Case - Shadowing")
    print("=" * 70)

    code = """
def calc(x, y):
    return x + y

def other_func():
    calc = 10  # Local variable shadows function
    return calc * 2
"""

    module = cst.parse_module(code)
    transformer = NamingTransformer(old_name="calc", new_name="add_numbers", target_type="function")
    new_module = module.visit(transformer)

    print("Original code:")
    print(code)
    print("\nTransformed code:")
    print(new_module.code)
    print(f"\n{transformer.get_changes_description()}")

    # Validate - ALL occurrences renamed (including shadowed variable)
    assert "def add_numbers(x, y):" in new_module.code
    assert "add_numbers = 10" in new_module.code
    assert "return add_numbers * 2" in new_module.code
    assert "calc" not in new_module.code

    print("✅ Shadowing test PASSED (all occurrences renamed)\n")
    return True


def test_edge_case_lambda():
    """Test lambda references."""
    print("=" * 70)
    print("TEST 5: Edge Case - Lambda")
    print("=" * 70)

    code = """
def calc(x, y):
    return x + y

adder = lambda a, b: calc(a, b)
"""

    module = cst.parse_module(code)
    transformer = NamingTransformer(old_name="calc", new_name="add_numbers", target_type="function")
    new_module = module.visit(transformer)

    print("Original code:")
    print(code)
    print("\nTransformed code:")
    print(new_module.code)
    print(f"\n{transformer.get_changes_description()}")

    # Validate
    assert "def add_numbers(x, y):" in new_module.code
    assert "adder = lambda a, b: add_numbers(a, b)" in new_module.code
    assert "calc" not in new_module.code

    print("✅ Lambda test PASSED\n")
    return True


def test_edge_case_closure():
    """Test closure variables."""
    print("=" * 70)
    print("TEST 6: Edge Case - Closure")
    print("=" * 70)

    code = """
def calc(x, y):
    return x + y

def create_multiplier():
    calc = 5  # Closure variable
    def multiply(x):
        return x * calc
    return multiply
"""

    module = cst.parse_module(code)
    transformer = NamingTransformer(old_name="calc", new_name="add_numbers", target_type="function")
    new_module = module.visit(transformer)

    print("Original code:")
    print(code)
    print("\nTransformed code:")
    print(new_module.code)
    print(f"\n{transformer.get_changes_description()}")

    # Validate - closure variable also renamed
    assert "def add_numbers(x, y):" in new_module.code
    assert "add_numbers = 5" in new_module.code
    assert "return x * add_numbers" in new_module.code
    assert "calc" not in new_module.code

    print("✅ Closure test PASSED\n")
    return True


def test_real_calculator_file():
    """Test on actual calculator.py file."""
    print("=" * 70)
    print("TEST 7: Real File - calculator.py")
    print("=" * 70)

    # Revert calculator.py to original state first
    calc_file = Path("tests/test_project/calculator.py")
    test_file = Path("tests/test_project/test_calculator.py")
    backup_file = calc_file.with_suffix(".py.backup")

    if backup_file.exists():
        print(f"⚠️  Backup exists, using it to restore original state")
        calc_file.write_text(backup_file.read_text())

    # Read original
    original_code = calc_file.read_text()
    original_test_code = test_file.read_text()

    # Check if calc or add_numbers exists
    if "def calc(" in original_code:
        old_name = "calc"
        new_name = "add_numbers"
    elif "def add_numbers(" in original_code:
        # Already renamed, need to test something else
        print("⚠️  calc already renamed to add_numbers, testing fib → calculate_fibonacci")
        old_name = "fib"
        new_name = "calculate_fibonacci"
    else:
        print("⚠️  Neither calc nor add_numbers found, skipping")
        return True

    # Transform source file
    module = cst.parse_module(original_code)
    transformer = NamingTransformer(old_name=old_name, new_name=new_name, target_type="function")
    new_module = module.visit(transformer)

    print(f"Transforming {old_name} → {new_name} in calculator.py")
    print(f"{transformer.get_changes_description()}")

    # Write transformed code
    calc_file.write_text(new_module.code)

    # Transform test file
    test_module = cst.parse_module(original_test_code)
    test_transformer = NamingTransformer(old_name=old_name, new_name=new_name, target_type="function")
    new_test_module = test_module.visit(test_transformer)

    print(f"Transforming {old_name} → {new_name} in test_calculator.py")
    print(f"{test_transformer.get_changes_description()}")

    # Write transformed test
    test_file.write_text(new_test_module.code)

    # Run tests
    print("\n🧪 Running tests...")
    import subprocess
    result = subprocess.run(
        ["python", "-m", "pytest", "tests/test_project/test_calculator.py", "-v"],
        capture_output=True,
        text=True
    )

    if result.returncode == 0:
        print("✅ All tests PASSED after transformation")
        print("✅ Real file test PASSED\n")
        return True
    else:
        print("❌ Tests FAILED after transformation")
        print(result.stdout)
        print(result.stderr)
        # Restore originals
        calc_file.write_text(original_code)
        test_file.write_text(original_test_code)
        print("⚠️  Restored original files")
        return False


def main():
    """Run all tests."""
    print("\n" + "=" * 70)
    print("NAMING TRANSFORMER TEST SUITE")
    print("=" * 70 + "\n")

    tests = [
        test_function_rename,
        test_class_rename,
        test_import_update,
        test_edge_case_shadowing,
        test_edge_case_lambda,
        test_edge_case_closure,
        test_real_calculator_file,
    ]

    results = []
    for test in tests:
        try:
            result = test()
            results.append((test.__name__, result))
        except Exception as e:
            print(f"❌ {test.__name__} FAILED with exception: {e}")
            import traceback
            traceback.print_exc()
            results.append((test.__name__, False))

    # Summary
    print("\n" + "=" * 70)
    print("TEST SUMMARY")
    print("=" * 70)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} - {name}")

    print(f"\nTotal: {passed}/{total} tests passed")

    if passed == total:
        print("\n🎉 ALL TESTS PASSED!")
        return 0
    else:
        print(f"\n⚠️  {total - passed} test(s) failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())
