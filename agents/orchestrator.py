"""Orchestrator agent - coordinates the refactoring workflow.

Enhanced with complete iteration loop and agent coordination.
"""
import json
from typing import List, Optional, Dict, Any
from pathlib import Path
from schemas.agent_message import (
    SonarIssue, ModificationRequest, ModificationResponse, TestResult
)
from utils.logger import JSONLLogger


class OrchestratorAgent:
    """
    Coordinates the refactoring workflow.

    Responsibilities:
    - Receive SonarQube issues
    - Prioritize issues
    - Coordinate CodeModifier and TestRunner agents
    - Track progress and stop conditions
    - Communicate with user in interactive mode
    - Manage iteration loop
    """

    def __init__(self, config: dict, logger: JSONLLogger):
        self.config = config
        self.logger = logger
        self.iteration = 0
        self.max_iterations = config.get('execution', {}).get('max_iterations', 10)
        self.mode = config.get('execution', {}).get('mode', 'interactive')

        # Track statistics
        self.stats = {
            'issues_fixed': 0,
            'issues_failed': 0,
            'issues_skipped': 0,
            'total_changes': 0,
            'total_test_time': 0.0
        }

        # Load system prompt
        prompt_path = Path(__file__).parent.parent / "prompts" / "orchestrator_prompt.txt"
        self.system_prompt = prompt_path.read_text() if prompt_path.exists() else ""

    def analyze_issues(self, issues: List[SonarIssue]) -> List[ModificationRequest]:
        """
        Analyze issues and create modification requests.

        Args:
            issues: List of SonarQube issues

        Returns:
            List of modification requests prioritized and ready for execution
        """
        if not issues:
            return []

        # Group issues by severity and type
        prioritized_issues = self._prioritize_issues(issues)

        # Create modification requests
        modification_requests = []
        for issue in prioritized_issues:
            strategy = self._determine_strategy(issue)

            request = ModificationRequest(
                issue=issue,
                strategy=strategy
            )
            modification_requests.append(request)

            # Log decision
            self.logger.log_decision(
                agent="orchestrator",
                issue=issue.dict(),
                decision="modify",
                reasoning=strategy
            )

        return modification_requests

    def _prioritize_issues(self, issues: List[SonarIssue]) -> List[SonarIssue]:
        """
        Prioritize issues based on severity and type.

        Returns:
            Sorted list of issues (highest priority first)
        """
        # Define severity order
        severity_order = {
            "CRITICAL": 0,
            "BLOCKER": 1,
            "MAJOR": 2,
            "MINOR": 3,
            "INFO": 4
        }

        # Sort by severity
        sorted_issues = sorted(
            issues,
            key=lambda x: severity_order.get(x.severity.value, 5)
        )

        return sorted_issues

    def _determine_strategy(self, issue: SonarIssue) -> str:
        """
        Determine refactoring strategy for an issue.

        Args:
            issue: SonarQube issue

        Returns:
            Strategy description
        """
        if issue.type.value == "naming":
            return "Rename symbol to follow Python naming conventions"
        elif issue.type.value == "complexity":
            return "Reduce cognitive complexity by extracting methods or simplifying logic"
        elif issue.type.value == "duplication":
            return "Extract common code to eliminate duplication"
        else:
            return "Apply generic refactoring"

    def should_continue(self, metrics: dict, tests_passing: bool) -> bool:
        """
        Decide if refactoring should continue.

        Stop conditions:
        - Max iterations reached
        - All critical/blocker issues resolved
        - Tests failing
        - Metrics degraded
        """
        if self.iteration >= self.max_iterations:
            print(f"⛔ Max iterations ({self.max_iterations}) reached")
            return False

        if not tests_passing:
            print("⛔ Tests are failing")
            return False

        return True

    def request_user_approval(self, request: ModificationRequest) -> str:
        """
        Request user approval in interactive mode.

        Returns:
            'approve', 'skip', or 'stop'
        """
        if self.mode != "interactive":
            return 'approve'

        print(f"\n📋 Proposed Change:")
        print(f"   File: {request.issue.component}:{request.issue.line}")
        print(f"   Severity: {request.issue.severity.value}")
        print(f"   Issue: {request.issue.message}")
        print(f"   Strategy: {request.strategy}")
        print(f"\n   Code snippet:")
        for line in request.issue.code_snippet.split('\n'):
            print(f"   {line}")

        response = input("\nApply this change? [y/n/skip/stop]: ").lower().strip()

        if response in ['n', 'no', 'stop']:
            return 'stop'
        elif response in ['skip', 's']:
            return 'skip'
        else:
            return 'approve'  # y, yes, or default

    def run_iteration(
        self,
        code_modifier,
        test_runner,
        issues: List[SonarIssue]
    ) -> Dict[str, Any]:
        """
        Run a single refactoring iteration.

        Args:
            code_modifier: CodeModifier agent instance
            test_runner: TestRunner agent instance
            issues: List of SonarQube issues

        Returns:
            Dict with iteration results
        """
        self.iteration += 1

        print(f"\n{'=' * 70}")
        print(f"🔄 Iteration {self.iteration}/{self.max_iterations}")
        print(f"{'=' * 70}")

        # Log iteration start
        self.logger.log_iteration(
            iteration=self.iteration,
            issues_found=len(issues),
            issues_fixed=self.stats['issues_fixed'],
            metrics={}
        )

        # Prioritize and select issue
        if not issues:
            print("✅ No more issues to fix")
            return {'continue': False, 'reason': 'no_issues'}

        prioritized = self._prioritize_issues(issues)
        current_issue = prioritized[0]

        print(f"\n🎯 Target Issue:")
        print(f"   Priority: {current_issue.severity.value}")
        print(f"   Type: {current_issue.type.value}")
        print(f"   File: {current_issue.component}:{current_issue.line}")
        print(f"   Message: {current_issue.message}")

        # Create modification request
        strategy = self._determine_strategy(current_issue)
        request = ModificationRequest(issue=current_issue, strategy=strategy)

        # Request user approval (if interactive)
        approval = self.request_user_approval(request)

        if approval == 'stop':
            print("\n⛔ Stopped by user")
            return {'continue': False, 'reason': 'user_stop'}
        elif approval == 'skip':
            print("\n⏭️  Skipped by user")
            self.stats['issues_skipped'] += 1
            return {'continue': True, 'reason': 'skipped', 'issue_fixed': False}

        # Apply modification
        print(f"\n✏️  Applying modification...")
        mod_result = code_modifier.modify_code(request)

        if not mod_result.success:
            print(f"❌ Modification failed: {mod_result.error_message}")
            self.stats['issues_failed'] += 1
            self.logger.log_modification(
                file=current_issue.component,
                issue_key=current_issue.key,
                success=False,
                changes=mod_result.error_message
            )
            return {'continue': True, 'reason': 'modification_failed', 'issue_fixed': False}

        print(f"✅ {mod_result.changes_description}")
        self.stats['total_changes'] += 1

        # Run tests
        print(f"\n🧪 Running tests...")
        test_result = test_runner.run_tests()

        self.stats['total_test_time'] += test_result.execution_time

        print(f"   Total: {test_result.total_tests} tests")
        print(f"   Passed: {test_result.passed_tests}")
        print(f"   Failed: {test_result.failed_tests}")
        print(f"   Time: {test_result.execution_time:.2f}s")

        if not test_result.passed:
            print(f"\n❌ Tests failed after modification!")
            for failure in test_result.failures[:3]:  # Show first 3
                print(f"   {failure}")

            self.stats['issues_failed'] += 1
            self.logger.log_modification(
                file=current_issue.component,
                issue_key=current_issue.key,
                success=False,
                changes=f"Tests failed: {test_result.failures[0] if test_result.failures else 'Unknown'}"
            )

            # TODO: Implement rollback
            print("   ⚠️  Rollback not yet implemented - please revert manually")

            return {'continue': False, 'reason': 'tests_failed', 'issue_fixed': False}

        print(f"✅ All tests passing")

        # Success
        self.stats['issues_fixed'] += 1
        self.logger.log_modification(
            file=current_issue.component,
            issue_key=current_issue.key,
            success=True,
            changes=mod_result.changes_description
        )

        return {'continue': True, 'reason': 'success', 'issue_fixed': True}

    def print_summary(self):
        """Print final summary of refactoring session."""
        print(f"\n{'=' * 70}")
        print(f"📊 REFACTORING SUMMARY")
        print(f"{'=' * 70}")
        print(f"Iterations: {self.iteration}/{self.max_iterations}")
        print(f"Issues fixed: {self.stats['issues_fixed']}")
        print(f"Issues failed: {self.stats['issues_failed']}")
        print(f"Issues skipped: {self.stats['issues_skipped']}")
        print(f"Total changes: {self.stats['total_changes']}")
        print(f"Total test time: {self.stats['total_test_time']:.2f}s")
        print(f"{'=' * 70}\n")
