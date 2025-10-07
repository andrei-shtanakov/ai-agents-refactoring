"""Test runner agent - executes tests and analyzes results.

Enhanced with better timing, error handling, and detailed failure reporting.
"""
import subprocess
import json
import time
from typing import Dict, List, Optional
from pathlib import Path
from schemas.agent_message import TestResult


class TestRunnerAgent:
    """
    Executes pytest and analyzes test results.

    Workflow:
    1. Run pytest with verbose output
    2. Parse results
    3. Extract timing information
    4. Return structured test result
    5. Provide detailed failure analysis
    """

    def __init__(self, project_path: str, timeout: int = 120):
        """
        Initialize test runner.

        Args:
            project_path: Path to project root
            timeout: Test execution timeout in seconds (default: 120)
        """
        self.project_path = Path(project_path)
        self.timeout = timeout

    def run_tests(self, test_path: Optional[str] = None) -> TestResult:
        """
        Run tests and return results.

        Args:
            test_path: Optional specific test file/directory to run

        Returns:
            TestResult with pass/fail status and details
        """
        start_time = time.time()

        try:
            # Build pytest command
            cmd = ['python', '-m', 'pytest', '-v', '--tb=short']
            if test_path:
                cmd.append(test_path)

            # Run pytest
            result = subprocess.run(
                cmd,
                cwd=self.project_path,
                capture_output=True,
                text=True,
                timeout=self.timeout
            )

            execution_time = time.time() - start_time

            # Parse pytest output
            output = result.stdout + result.stderr
            lines = output.split('\n')

            # Count test results
            total_tests = 0
            passed_tests = 0
            failed_tests = 0
            failures = []

            for line in lines:
                if ' PASSED' in line:
                    passed_tests += 1
                    total_tests += 1
                elif ' FAILED' in line:
                    failed_tests += 1
                    total_tests += 1
                    failures.append(line.strip())
                elif ' ERROR' in line:
                    failed_tests += 1
                    total_tests += 1
                    failures.append(f"ERROR: {line.strip()}")

            # Extract summary line for more accurate counts
            for line in lines:
                if ' passed' in line or ' failed' in line:
                    summary = self._parse_summary_line(line)
                    if summary:
                        total_tests = summary['total']
                        passed_tests = summary['passed']
                        failed_tests = summary['failed']
                        break

            # Extract detailed failure messages
            if failed_tests > 0:
                failures = self._extract_detailed_failures(output)

            return TestResult(
                passed=result.returncode == 0,
                total_tests=total_tests,
                passed_tests=passed_tests,
                failed_tests=failed_tests,
                execution_time=execution_time,
                failures=failures
            )

        except subprocess.TimeoutExpired:
            execution_time = time.time() - start_time
            return TestResult(
                passed=False,
                total_tests=0,
                passed_tests=0,
                failed_tests=0,
                execution_time=execution_time,
                failures=[f"Tests timed out after {self.timeout} seconds"]
            )

        except Exception as e:
            execution_time = time.time() - start_time
            return TestResult(
                passed=False,
                total_tests=0,
                passed_tests=0,
                failed_tests=0,
                execution_time=execution_time,
                failures=[f"Error running tests: {str(e)}"]
            )

    def _parse_summary_line(self, line: str) -> Optional[Dict[str, int]]:
        """Parse pytest summary line to extract counts."""
        import re

        # Match patterns like "5 passed in 0.03s" or "3 failed, 7 passed in 1.2s"
        passed_match = re.search(r'(\d+)\s+passed', line)
        failed_match = re.search(r'(\d+)\s+failed', line)

        if passed_match or failed_match:
            passed = int(passed_match.group(1)) if passed_match else 0
            failed = int(failed_match.group(1)) if failed_match else 0
            return {
                'passed': passed,
                'failed': failed,
                'total': passed + failed
            }

        return None

    def _extract_detailed_failures(self, output: str) -> List[str]:
        """Extract detailed failure messages from pytest output."""
        failures = []
        lines = output.split('\n')

        in_failure_section = False
        current_failure = []

        for line in lines:
            # Start of failure section
            if '___ ' in line or 'FAILED ' in line:
                if current_failure:
                    failures.append('\n'.join(current_failure))
                current_failure = [line]
                in_failure_section = True
            # End of failure section
            elif in_failure_section and (line.startswith('=') or line.startswith('_')):
                if current_failure:
                    failures.append('\n'.join(current_failure))
                    current_failure = []
                in_failure_section = False
            # Continuation of failure
            elif in_failure_section:
                current_failure.append(line)

        # Add last failure if exists
        if current_failure:
            failures.append('\n'.join(current_failure))

        # If no detailed failures, extract simple ones
        if not failures:
            for line in lines:
                if 'FAILED' in line or 'ERROR' in line:
                    failures.append(line.strip())

        return failures

    def _extract_failures(self, report: Dict) -> List[str]:
        """Extract failure messages from test report."""
        failures = []
        for test in report.get('tests', []):
            if test['outcome'] == 'failed':
                failures.append(f"{test['nodeid']}: {test['call']['longrepr']}")
        return failures
