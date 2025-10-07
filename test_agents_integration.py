#!/usr/bin/env python3
"""
Integration test for CodeModifier and TestRunner agents.

Tests the complete workflow:
1. CodeModifier receives a naming issue
2. CodeModifier gets LLM decision
3. CodeModifier transforms files
4. TestRunner validates changes
5. All tests pass
"""

import sys
from pathlib import Path
import yaml
from schemas.agent_message import (
    SonarIssue, IssueType, IssueSeverity,
    ModificationRequest, ModificationResponse, TestResult
)
from agents.code_modifier_agent import CodeModifierAgent
from agents.test_runner_agent import TestRunnerAgent


def load_config():
    """Load configuration for agents."""
    config_path = Path("config/config.yaml")
    if config_path.exists():
        with open(config_path) as f:
            return yaml.safe_load(f)
    else:
        # Default config
        return {
            "llm": {
                "provider": "anthropic",
                "model": "claude-3-5-sonnet-20241022",
                "temperature": 0.3
            }
        }


def test_naming_issue_workflow():
    """Test complete workflow for naming issue."""
    print("=" * 70)
    print("INTEGRATION TEST: CodeModifier + TestRunner")
    print("=" * 70)

    # Load config
    config = load_config()

    # Initialize agents
    project_root = Path(__file__).parent / "tests" / "test_project"
    code_modifier = CodeModifierAgent(config, project_root=str(project_root))
    test_runner = TestRunnerAgent(project_path=str(project_root))

    # Create a naming issue (simulating SonarQube)
    issue = SonarIssue(
        key="test:issue1",
        rule="python:S100",
        severity=IssueSeverity.MAJOR,
        message="Function 'calc' violates naming conventions",
        component="calculator.py",
        line=7,
        type=IssueType.NAMING,
        code_snippet="def calc(x, y):"
    )

    print("\n📋 Issue Details:")
    print(f"   Rule: {issue.rule}")
    print(f"   Message: {issue.message}")
    print(f"   File: {issue.component}:{issue.line}")
    print(f"   Snippet: {issue.code_snippet}")

    # Create modification request
    request = ModificationRequest(
        issue=issue,
        strategy="Use LLM to suggest better name following Python conventions"
    )

    # Step 1: Run tests BEFORE modification (should pass)
    print("\n🧪 Step 1: Running tests BEFORE modification...")
    initial_test_result = test_runner.run_tests()

    print(f"   Total tests: {initial_test_result.total_tests}")
    print(f"   Passed: {initial_test_result.passed_tests}")
    print(f"   Failed: {initial_test_result.failed_tests}")
    print(f"   Time: {initial_test_result.execution_time:.2f}s")

    if not initial_test_result.passed:
        print("\n❌ FAILED: Initial tests not passing - cannot proceed")
        for failure in initial_test_result.failures:
            print(f"   {failure}")
        return False

    print("   ✅ All tests passing before modification")

    # Step 2: Apply modification
    print("\n🔧 Step 2: Applying code modification...")
    modification_result = code_modifier.modify_code(request)

    if not modification_result.success:
        print(f"\n❌ FAILED: Modification failed")
        print(f"   Error: {modification_result.error_message}")
        return False

    print(f"   ✅ Modification applied successfully")
    print(f"   Changes: {modification_result.changes_description}")

    # Step 3: Run tests AFTER modification (should still pass)
    print("\n🧪 Step 3: Running tests AFTER modification...")
    final_test_result = test_runner.run_tests()

    print(f"   Total tests: {final_test_result.total_tests}")
    print(f"   Passed: {final_test_result.passed_tests}")
    print(f"   Failed: {final_test_result.failed_tests}")
    print(f"   Time: {final_test_result.execution_time:.2f}s")

    if not final_test_result.passed:
        print("\n❌ FAILED: Tests broken after modification")
        for failure in final_test_result.failures:
            print(f"   {failure}")
        return False

    print("   ✅ All tests passing after modification")

    # Step 4: Validate results
    print("\n📊 Step 4: Validation")

    # Check that test counts match
    if initial_test_result.total_tests != final_test_result.total_tests:
        print(f"   ⚠️  Warning: Test count changed ({initial_test_result.total_tests} → {final_test_result.total_tests})")
    else:
        print(f"   ✅ Test count unchanged ({final_test_result.total_tests} tests)")

    # Check performance didn't degrade significantly
    if final_test_result.execution_time > initial_test_result.execution_time * 2:
        print(f"   ⚠️  Warning: Test execution slowed down significantly")
    else:
        print(f"   ✅ Performance acceptable ({final_test_result.execution_time:.2f}s)")

    # Success summary
    print("\n" + "=" * 70)
    print("✅ INTEGRATION TEST PASSED!")
    print("=" * 70)
    print(f"✓ CodeModifier successfully applied transformation")
    print(f"✓ {modification_result.changes_description}")
    print(f"✓ TestRunner confirmed all {final_test_result.total_tests} tests passing")
    print(f"✓ Test execution time: {final_test_result.execution_time:.2f}s")
    print("=" * 70)

    return True


def main():
    """Run integration test."""
    print("\n")

    try:
        success = test_naming_issue_workflow()

        if success:
            print("\n🎉 All integration tests passed!\n")
            return 0
        else:
            print("\n❌ Integration test failed\n")
            return 1

    except Exception as e:
        print(f"\n❌ Integration test failed with exception:")
        print(f"   {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
