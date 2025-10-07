#!/usr/bin/env python3
"""
Proof of Concept: Rename function using LibCST based on LLM decision.

Goal: Validate that SonarQube → LLM → LibCST → Tests pipeline works.
NO agents, NO AutoGen, NO complex architecture.
Just: Issue → LLM → Transformation → Test

Success criteria:
1. LLM suggests appropriate name for 'calc' function
2. LibCST successfully renames function AND all call sites
3. Tests still pass after transformation
4. Original formatting preserved (whitespace, comments)
"""

import json
import subprocess
import sys
from pathlib import Path
from typing import Dict, Any
import libcst as cst
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()


class RenameFunctionTransformer(cst.CSTTransformer):
    """LibCST transformer to rename a function and all its references."""

    def __init__(self, old_name: str, new_name: str):
        self.old_name = old_name
        self.new_name = new_name
        self.rename_count = 0
        super().__init__()

    def leave_FunctionDef(
        self, original_node: cst.FunctionDef, updated_node: cst.FunctionDef
    ) -> cst.FunctionDef:
        """Rename function definition."""
        if original_node.name.value == self.old_name:
            self.rename_count += 1
            print(f"  ✓ Renamed function definition: {self.old_name} → {self.new_name}")
            return updated_node.with_changes(name=cst.Name(self.new_name))
        return updated_node

    def leave_Name(
        self, original_node: cst.Name, updated_node: cst.Name
    ) -> cst.Name:
        """Rename all references to the function."""
        if original_node.value == self.old_name:
            return updated_node.with_changes(value=self.new_name)
        return updated_node

    def leave_ImportFrom(
        self, original_node: cst.ImportFrom, updated_node: cst.ImportFrom
    ) -> cst.ImportFrom:
        """Update imports that include the renamed function."""
        if isinstance(updated_node.names, cst.ImportStar):
            return updated_node

        new_names = []
        for name in updated_node.names:
            if isinstance(name.name, cst.Name) and name.name.value == self.old_name:
                # Rename the import
                new_names.append(name.with_changes(name=cst.Name(self.new_name)))
                print(f"  ✓ Renamed in import: {self.old_name} → {self.new_name}")
            else:
                new_names.append(name)

        return updated_node.with_changes(names=new_names)


def get_llm_decision(issue: Dict[str, Any]) -> Dict[str, str]:
    """Get rename suggestion from LLM (Anthropic Claude)."""
    print(f"\n📤 Asking LLM for rename suggestion...")

    api_key = os.getenv('ANTHROPIC_API_KEY')
    if not api_key:
        raise ValueError("ANTHROPIC_API_KEY not found in .env file")

    try:
        from anthropic import Anthropic

        client = Anthropic(api_key=api_key)

        prompt = f"""Function '{issue['function_name']}' violates Python naming conventions.

Current context:
- File: {issue['file']}
- Line: {issue['line']}
- Function: {issue['function_name']}
- Issue: {issue['message']}

Suggest a better name that:
1. Uses snake_case
2. Is descriptive (the function adds two numbers)
3. Follows PEP 8
4. Is concise but clear

Respond ONLY with valid JSON in this exact format:
{{"new_name": "your_suggestion", "reasoning": "brief explanation"}}

Do not include any markdown formatting or additional text."""

        response = client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=200,
            temperature=0.3,
            messages=[{
                "role": "user",
                "content": prompt
            }]
        )

        response_text = response.content[0].text.strip()
        print(f"📥 LLM response: {response_text}")

        # Parse JSON response
        decision = json.loads(response_text)

        # Validate response structure
        if 'new_name' not in decision or 'reasoning' not in decision:
            raise ValueError("LLM response missing required fields")

        print(f"✅ LLM suggests: {decision['new_name']}")
        print(f"   Reasoning: {decision['reasoning']}")

        return decision

    except ImportError:
        print("❌ anthropic package not installed. Run: pip install anthropic")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"❌ Failed to parse LLM response as JSON: {e}")
        print(f"   Response was: {response_text}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error calling LLM API: {e}")
        sys.exit(1)


def apply_transformation(file_path: Path, old_name: str, new_name: str) -> bool:
    """Apply LibCST transformation to rename function."""
    print(f"\n🔧 Applying transformation to {file_path}...")

    try:
        # Read original source
        source = file_path.read_text()

        # Parse with LibCST
        module = cst.parse_module(source)

        # Apply transformation
        transformer = RenameFunctionTransformer(old_name, new_name)
        new_module = module.visit(transformer)

        # Write modified code
        file_path.write_text(new_module.code)

        print(f"✅ Transformation applied successfully")
        print(f"   Total occurrences renamed: {transformer.rename_count}")

        return True

    except Exception as e:
        print(f"❌ Transformation failed: {e}")
        return False


def apply_transformation_to_tests(test_file: Path, old_name: str, new_name: str) -> bool:
    """Apply transformation to test files to update imports and calls."""
    print(f"\n🔧 Updating test file: {test_file}...")

    try:
        # Read original source
        source = test_file.read_text()

        # Parse with LibCST
        module = cst.parse_module(source)

        # Apply transformation
        transformer = RenameFunctionTransformer(old_name, new_name)
        new_module = module.visit(transformer)

        # Write modified code
        test_file.write_text(new_module.code)

        print(f"✅ Test file updated successfully")

        return True

    except Exception as e:
        print(f"❌ Test file update failed: {e}")
        return False


def run_tests(test_dir: Path) -> bool:
    """Run pytest and check if all tests pass."""
    print(f"\n🧪 Running tests in {test_dir}...")

    try:
        result = subprocess.run(
            ['python', '-m', 'pytest', str(test_dir), '-v'],
            capture_output=True,
            text=True,
            timeout=30
        )

        print(result.stdout)

        if result.returncode == 0:
            print("✅ All tests passing")
            return True
        else:
            print("❌ Tests failed")
            print(result.stderr)
            return False

    except subprocess.TimeoutExpired:
        print("❌ Tests timed out")
        return False
    except Exception as e:
        print(f"❌ Error running tests: {e}")
        return False


def create_backup(file_path: Path) -> Path:
    """Create backup of file before modification."""
    backup_path = file_path.with_suffix(file_path.suffix + '.backup')
    backup_path.write_text(file_path.read_text())
    print(f"💾 Backup created: {backup_path}")
    return backup_path


def restore_backup(file_path: Path, backup_path: Path):
    """Restore file from backup."""
    file_path.write_text(backup_path.read_text())
    backup_path.unlink()
    print(f"↩️  Restored from backup")


def main():
    """Run the proof of concept."""
    print("=" * 70)
    print("PROOF OF CONCEPT: Rename Function with LLM + LibCST")
    print("=" * 70)

    # 1. Define simulated SonarQube issue
    issue = {
        "file": "tests/test_project/calculator.py",
        "line": 7,
        "message": "Function 'calc' violates naming convention (python:S100)",
        "rule": "python:S100",
        "function_name": "calc"
    }

    print(f"\n📋 Simulated SonarQube Issue:")
    print(f"   File: {issue['file']}")
    print(f"   Line: {issue['line']}")
    print(f"   Issue: {issue['message']}")
    print(f"   Function: {issue['function_name']}")

    # Resolve paths
    project_root = Path(__file__).parent
    file_path = project_root / issue['file']
    test_dir = project_root / 'tests' / 'test_project'
    test_file = test_dir / 'test_calculator.py'

    if not file_path.exists():
        print(f"❌ File not found: {file_path}")
        sys.exit(1)

    # 2. Create backups
    backup_path = create_backup(file_path)
    test_backup_path = create_backup(test_file)

    try:
        # 3. Get LLM decision
        decision = get_llm_decision(issue)
        new_name = decision['new_name']

        # 4. Apply transformation to source file
        success = apply_transformation(file_path, issue['function_name'], new_name)

        if not success:
            print("\n❌ POC FAILED: Transformation error")
            restore_backup(file_path, backup_path)
            restore_backup(test_file, test_backup_path)
            sys.exit(1)

        # 5. Apply transformation to test file
        test_success = apply_transformation_to_tests(test_file, issue['function_name'], new_name)

        if not test_success:
            print("\n❌ POC FAILED: Test file transformation error")
            restore_backup(file_path, backup_path)
            restore_backup(test_file, test_backup_path)
            sys.exit(1)

        # 6. Run tests
        tests_pass = run_tests(test_dir)

        # 7. Report results
        print("\n" + "=" * 70)
        if tests_pass:
            print("✅ POC SUCCESS!")
            print(f"   ✓ LLM suggested appropriate name: {new_name}")
            print(f"   ✓ LibCST transformed source code successfully")
            print(f"   ✓ LibCST transformed test code successfully")
            print(f"   ✓ All tests passing")
            print(f"   ✓ Function renamed: {issue['function_name']} → {new_name}")
            print("\n🎉 Core technical approach validated!")
            print("=" * 70)

            # Keep the changes
            backup_path.unlink()
            test_backup_path.unlink()
            print(f"\n💡 Changes kept in:")
            print(f"   - {file_path}")
            print(f"   - {test_file}")
            print(f"   To revert: git checkout {file_path} {test_file}")

        else:
            print("❌ POC FAILED: Tests broken after transformation")
            print("=" * 70)
            restore_backup(file_path, backup_path)
            restore_backup(test_file, test_backup_path)
            sys.exit(1)

    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user")
        restore_backup(file_path, backup_path)
        restore_backup(test_file, test_backup_path)
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ POC FAILED: Unexpected error: {e}")
        restore_backup(file_path, backup_path)
        restore_backup(test_file, test_backup_path)
        sys.exit(1)


if __name__ == '__main__':
    main()
