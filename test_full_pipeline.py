#!/usr/bin/env python3
"""
End-to-end integration test for the complete refactoring pipeline.

Tests the full workflow:
1. Create mock SonarQube issues
2. Orchestrator prioritizes and coordinates
3. CodeModifier applies transformations
4. TestRunner validates changes
5. Iteration loop continues until done
6. Summary printed
"""

import sys
import yaml
from pathlib import Path
from schemas.agent_message import SonarIssue, IssueSeverity, IssueType
from agents.orchestrator import OrchestratorAgent
from agents.code_modifier_agent import CodeModifierAgent
from agents.test_runner_agent import TestRunnerAgent
from utils.logger import JSONLLogger


def create_mock_issues():
    """Create mock SonarQube issues for testing."""
    return [
        SonarIssue(
            key="test:issue1",
            rule="python:S100",
            severity=IssueSeverity.MAJOR,
            message="Function name 'calc' does not conform to naming convention",
            component="calculator.py",
            line=7,
            type=IssueType.NAMING,
            code_snippet="def calc(x, y):"
        )
    ]


def load_config():
    """Load configuration."""
    config_path = Path("config/config.yaml")
    if config_path.exists():
        with open(config_path) as f:
            return yaml.safe_load(f)
    else:
        return {
            "llm": {
                "provider": "anthropic",
                "model": "claude-3-5-sonnet-20241022",
                "temperature": 0.3
            },
            "execution": {
                "mode": "automatic",  # Don't prompt user in test
                "max_iterations": 3,
                "retry_on_failure": 2
            }
        }


def test_full_pipeline():
    """Test the complete refactoring pipeline."""
    print("\n" + "=" * 70)
    print("END-TO-END PIPELINE TEST")
    print("=" * 70)

    # Setup
    config = load_config()
    project_root = Path(__file__).parent / "tests" / "test_project"

    # Initialize logger
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    logger = JSONLLogger(str(log_dir / "test_pipeline.jsonl"))

    # Initialize agents
    orchestrator = OrchestratorAgent(config, logger)
    code_modifier = CodeModifierAgent(config, project_root=str(project_root))
    test_runner = TestRunnerAgent(project_path=str(project_root))

    print(f"\n✅ Agents initialized")
    print(f"   Mode: {orchestrator.mode}")
    print(f"   Max iterations: {orchestrator.max_iterations}")
    print(f"   Project: {project_root}")

    # Create mock issues (simulating SonarQube)
    issues = create_mock_issues()

    print(f"\n📊 Initial issues: {len(issues)}")
    for issue in issues:
        print(f"   - {issue.severity.value}: {issue.message}")

    # Run initial tests (baseline)
    print(f"\n🧪 Running baseline tests...")
    initial_tests = test_runner.run_tests()

    if not initial_tests.passed:
        print(f"❌ Initial tests not passing - cannot proceed")
        for failure in initial_tests.failures:
            print(f"   {failure}")
        return False

    print(f"✅ Baseline: {initial_tests.passed_tests}/{initial_tests.total_tests} tests passing")

    # Main refactoring loop
    print(f"\n🔄 Starting refactoring loop...")

    iteration_results = []
    remaining_issues = list(issues)

    while orchestrator.should_continue(metrics={}, tests_passing=True):
        if not remaining_issues:
            print(f"\n✅ No more issues to fix")
            break

        # Run iteration
        result = orchestrator.run_iteration(
            code_modifier,
            test_runner,
            remaining_issues
        )

        iteration_results.append(result)

        # Check if we should continue
        if not result['continue']:
            print(f"\n⛔ Stopping: {result['reason']}")
            break

        # Remove fixed issue from list
        if result.get('issue_fixed'):
            remaining_issues = remaining_issues[1:]  # Remove first (highest priority)

        # Check max iterations
        if orchestrator.iteration >= orchestrator.max_iterations:
            print(f"\n⛔ Max iterations reached")
            break

    # Print summary
    orchestrator.print_summary()

    # Final validation
    print(f"🧪 Final test validation...")
    final_tests = test_runner.run_tests()

    print(f"   Total: {final_tests.total_tests} tests")
    print(f"   Passed: {final_tests.passed_tests}")
    print(f"   Failed: {final_tests.failed_tests}")
    print(f"   Time: {final_tests.execution_time:.2f}s")

    if not final_tests.passed:
        print(f"\n❌ Final tests failing!")
        for failure in final_tests.failures:
            print(f"   {failure}")
        return False

    # Success criteria
    success = (
        orchestrator.stats['issues_fixed'] > 0 and
        final_tests.passed and
        orchestrator.stats['issues_failed'] == 0
    )

    if success:
        print(f"\n{'=' * 70}")
        print(f"✅ END-TO-END PIPELINE TEST PASSED!")
        print(f"{'=' * 70}")
        print(f"✓ {orchestrator.stats['issues_fixed']} issue(s) fixed")
        print(f"✓ All {final_tests.total_tests} tests passing")
        print(f"✓ {orchestrator.iteration} iteration(s) completed")
        print(f"✓ Total test time: {orchestrator.stats['total_test_time']:.2f}s")
        print(f"{'=' * 70}\n")
    else:
        print(f"\n❌ Pipeline test failed:")
        print(f"   Issues fixed: {orchestrator.stats['issues_fixed']}")
        print(f"   Issues failed: {orchestrator.stats['issues_failed']}")
        print(f"   Tests passing: {final_tests.passed}")

    return success


def main():
    """Run the end-to-end pipeline test."""
    try:
        success = test_full_pipeline()
        return 0 if success else 1

    except Exception as e:
        print(f"\n❌ Pipeline test failed with exception:")
        print(f"   {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
