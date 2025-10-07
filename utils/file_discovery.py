"""Utilities for discovering files that need to be transformed.

Handles:
- Finding all Python files that import a specific function/class
- Discovering test files related to source files
- Multi-file refactoring coordination
"""

import re
from pathlib import Path
from typing import List, Set, Tuple
import libcst as cst


def find_python_files(root_dir: Path, exclude_patterns: List[str] = None) -> List[Path]:
    """
    Find all Python files in a directory tree.

    Args:
        root_dir: Root directory to search
        exclude_patterns: List of patterns to exclude (e.g., ["venv", ".git", "__pycache__"])

    Returns:
        List of Path objects for Python files
    """
    if exclude_patterns is None:
        exclude_patterns = ["venv", ".venv", ".git", "__pycache__", "node_modules", ".tox"]

    python_files = []

    for py_file in root_dir.rglob("*.py"):
        # Check if file should be excluded
        should_exclude = any(pattern in str(py_file) for pattern in exclude_patterns)
        if not should_exclude:
            python_files.append(py_file)

    return python_files


def find_files_importing_function(
    root_dir: Path,
    module_name: str,
    function_name: str,
    exclude_patterns: List[str] = None
) -> List[Path]:
    """
    Find all Python files that import a specific function from a module.

    Uses grep-based approach for speed. Handles:
    - from module import function
    - from module import function as alias
    - from module import function, other

    Args:
        root_dir: Root directory to search
        module_name: Module to search for (e.g., "calculator")
        function_name: Function name to search for (e.g., "calc")
        exclude_patterns: Directories/files to exclude

    Returns:
        List of Path objects that import the function
    """
    python_files = find_python_files(root_dir, exclude_patterns)
    importing_files = []

    # Regex patterns to match imports
    patterns = [
        rf"from\s+{module_name}\s+import\s+.*\b{function_name}\b",
        rf"from\s+.*\.{module_name}\s+import\s+.*\b{function_name}\b",
        rf"import\s+{module_name}.*{function_name}",
    ]

    for py_file in python_files:
        try:
            content = py_file.read_text()
            for pattern in patterns:
                if re.search(pattern, content):
                    importing_files.append(py_file)
                    break  # Don't add same file multiple times
        except Exception as e:
            # Skip files that can't be read
            print(f"Warning: Could not read {py_file}: {e}")
            continue

    return importing_files


def find_files_importing_class(
    root_dir: Path,
    module_name: str,
    class_name: str,
    exclude_patterns: List[str] = None
) -> List[Path]:
    """
    Find all Python files that import a specific class from a module.

    Same as find_files_importing_function but for classes.
    """
    return find_files_importing_function(root_dir, module_name, class_name, exclude_patterns)


def find_test_files_for_module(module_path: Path) -> List[Path]:
    """
    Find test files related to a module.

    Strategies:
    1. test_<module_name>.py in same directory
    2. test_<module_name>.py in tests/ subdirectory
    3. test_<module_name>.py in ../tests/ directory
    4. <module_name>_test.py variants

    Args:
        module_path: Path to the module file (e.g., calculator.py)

    Returns:
        List of test file paths that exist
    """
    module_name = module_path.stem  # e.g., "calculator"
    module_dir = module_path.parent

    test_files = []

    # Pattern 1: test_<name>.py in same directory
    same_dir_test = module_dir / f"test_{module_name}.py"
    if same_dir_test.exists():
        test_files.append(same_dir_test)

    # Pattern 2: <name>_test.py in same directory
    same_dir_test_suffix = module_dir / f"{module_name}_test.py"
    if same_dir_test_suffix.exists():
        test_files.append(same_dir_test_suffix)

    # Pattern 3: tests/test_<name>.py (subdirectory)
    tests_subdir = module_dir / "tests" / f"test_{module_name}.py"
    if tests_subdir.exists():
        test_files.append(tests_subdir)

    # Pattern 4: ../tests/test_<name>.py (parent's tests dir)
    tests_parent = module_dir.parent / "tests" / f"test_{module_name}.py"
    if tests_parent.exists():
        test_files.append(tests_parent)

    # Pattern 5: tests/<module_name>/test_*.py (module-specific test directory)
    module_tests_dir = module_dir / "tests" / module_name
    if module_tests_dir.exists():
        test_files.extend(module_tests_dir.glob("test_*.py"))

    return list(set(test_files))  # Remove duplicates


class ImportAnalyzer(cst.CSTVisitor):
    """
    AST-based import analyzer using LibCST.

    More accurate than regex but slower.
    Use for critical validation after grep-based discovery.
    """

    def __init__(self, target_names: Set[str]):
        """
        Initialize analyzer.

        Args:
            target_names: Set of function/class names to look for
        """
        super().__init__()
        self.target_names = target_names
        self.imports: List[Tuple[str, str]] = []  # [(module, name)]
        self.found_targets: Set[str] = set()

    def visit_ImportFrom(self, node: cst.ImportFrom) -> None:
        """Visit 'from module import name' statements."""
        if node.module is None:
            return

        module_name = self._get_module_name(node.module)

        # Check what's being imported
        if isinstance(node.names, cst.ImportStar):
            # from module import * - assume all targets might be imported
            self.found_targets.update(self.target_names)
            return

        for imported_name in node.names:
            if isinstance(imported_name.name, cst.Name):
                name = imported_name.name.value
                if name in self.target_names:
                    self.imports.append((module_name, name))
                    self.found_targets.add(name)

    def _get_module_name(self, module: cst.Attribute | cst.Name) -> str:
        """Extract module name from AST node."""
        if isinstance(module, cst.Name):
            return module.value
        elif isinstance(module, cst.Attribute):
            # Handle module.submodule
            parts = []
            current = module
            while isinstance(current, cst.Attribute):
                if isinstance(current.attr, cst.Name):
                    parts.append(current.attr.value)
                current = current.value
            if isinstance(current, cst.Name):
                parts.append(current.value)
            return ".".join(reversed(parts))
        return ""


def analyze_imports_in_file(file_path: Path, target_names: Set[str]) -> Tuple[bool, List[Tuple[str, str]]]:
    """
    Analyze imports in a file using AST parsing.

    Args:
        file_path: Path to Python file
        target_names: Set of names to look for

    Returns:
        Tuple of (found_any, imports_list)
        found_any: True if any target was found
        imports_list: List of (module, name) tuples for found imports
    """
    try:
        code = file_path.read_text()
        tree = cst.parse_module(code)
        analyzer = ImportAnalyzer(target_names)
        # Use visit() instead of walk() - visit() is the correct method for CSTVisitor
        tree.visit(analyzer)
        return (len(analyzer.found_targets) > 0, analyzer.imports)
    except Exception as e:
        print(f"Warning: Could not analyze {file_path}: {e}")
        return (False, [])


def find_all_files_to_transform(
    root_dir: Path,
    source_file: Path,
    target_names: Set[str],
    use_ast_validation: bool = True
) -> List[Path]:
    """
    Find all files that need to be transformed for a refactoring.

    Combines grep-based discovery with optional AST validation.

    Args:
        root_dir: Root directory to search
        source_file: The source file being refactored
        target_names: Set of function/class names being renamed
        use_ast_validation: Whether to validate with AST parsing

    Returns:
        List of file paths that import the target names
    """
    module_name = source_file.stem  # e.g., "calculator" from "calculator.py"

    files_to_transform = set()

    # 1. Always include the source file itself
    files_to_transform.add(source_file)

    # 2. Find test files for the module
    test_files = find_test_files_for_module(source_file)
    files_to_transform.update(test_files)

    # 3. Grep-based discovery for each target name
    for target_name in target_names:
        importing_files = find_files_importing_function(
            root_dir, module_name, target_name
        )
        files_to_transform.update(importing_files)

    # 4. Optional: AST validation to remove false positives
    if use_ast_validation:
        validated_files = []
        for file in files_to_transform:
            if file == source_file:
                # Always include source file
                validated_files.append(file)
            else:
                # Validate that file actually imports target
                found, _ = analyze_imports_in_file(file, target_names)
                if found or file in test_files:
                    # Include if imports found OR if it's a test file
                    validated_files.append(file)
        return validated_files

    return list(files_to_transform)


# Example usage
if __name__ == "__main__":
    # Example: Find all files that import 'calc' from calculator module
    root = Path("tests/test_project")
    source = root / "calculator.py"

    print("Finding all files to transform for renaming 'calc' → 'add_numbers'...")
    files = find_all_files_to_transform(
        root_dir=root,
        source_file=source,
        target_names={"calc"},
        use_ast_validation=True
    )

    print(f"\nFound {len(files)} files:")
    for f in files:
        print(f"  - {f}")
