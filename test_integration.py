"""Quick integration test to verify SonarQube connection."""
import os
from adapters.sonar_mcp_adapter import SonarMCPAdapter
from agents.test_runner_agent import TestRunnerAgent

def test_sonarqube_connection():
    """Test SonarQube adapter can fetch issues."""
    adapter = SonarMCPAdapter(
        base_url="http://localhost:9000",
        token="sqp_23d391b864b6957cea2f083ef07567655486ac99",
        project_key="ai-agents-refactoring"
    )

    print("🔍 Fetching issues from SonarQube...")
    issues = adapter.fetch_issues()

    print(f"✅ Found {len(issues)} issues")
    for issue in issues[:5]:  # Show first 5
        print(f"  - [{issue.severity.value}] {issue.type.value}: {issue.message}")
        print(f"    {issue.component}:{issue.line}")

    print("\n📊 Fetching metrics...")
    metrics = adapter.get_metrics()
    print(f"✅ Metrics: {metrics}")

def test_test_runner():
    """Test the test runner agent."""
    print("\n🧪 Running tests...")
    runner = TestRunnerAgent("tests/test_project")
    result = runner.run_tests()

    print(f"✅ Tests: {result.passed_tests}/{result.total_tests} passed")
    print(f"   Status: {'✅ PASSED' if result.passed else '❌ FAILED'}")

if __name__ == "__main__":
    test_sonarqube_connection()
    test_test_runner()
