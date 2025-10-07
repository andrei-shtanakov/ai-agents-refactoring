"""Main entry point for AI refactoring system."""
import sys
import argparse
from pathlib import Path
import yaml
from dotenv import load_dotenv

from adapters.sonar_mcp_adapter import SonarMCPAdapter
from agents.orchestrator import OrchestratorAgent
from agents.code_modifier_agent import CodeModifierAgent
from agents.test_runner_agent import TestRunnerAgent
from utils.logger import JSONLLogger


def load_config(config_path: str) -> dict:
    """Load configuration from YAML file."""
    with open(config_path) as f:
        config = yaml.safe_load(f)

    # Expand environment variables
    if 'sonarqube' in config and 'token' in config['sonarqube']:
        import os
        token = config['sonarqube']['token']
        if token.startswith('${') and token.endswith('}'):
            env_var = token[2:-1]
            config['sonarqube']['token'] = os.getenv(env_var, '')

    return config


def main():
    """Main execution function."""
    parser = argparse.ArgumentParser(description='AI Code Refactoring System')
    parser.add_argument('--project', required=True, help='Path to project to refactor')
    parser.add_argument('--config', default='config/config.yaml', help='Config file path')
    parser.add_argument('--mode', choices=['interactive', 'automatic', 'dry-run'],
                       help='Execution mode (overrides config)')
    parser.add_argument('--sonar-url', default='http://localhost:9000', help='SonarQube URL')
    parser.add_argument('--sonar-token', help='SonarQube token')
    parser.add_argument('--sonar-project', help='SonarQube project key')
    args = parser.parse_args()

    # Load environment and config
    load_dotenv()

    # Try to load config file, use defaults if not found
    try:
        config = load_config(args.config)
    except FileNotFoundError:
        print(f"⚠️  Config file not found: {args.config}")
        print("Using default configuration...")
        config = {
            'execution': {
                'mode': 'interactive',
                'max_iterations': 10,
                'retry_on_failure': 3
            },
            'priorities': ['CRITICAL', 'BLOCKER', 'MAJOR', 'MINOR'],
            'sonarqube': {
                'url': args.sonar_url,
                'token': args.sonar_token or '',
                'project_key': args.sonar_project or ''
            }
        }

    # Override with CLI arguments
    if args.mode:
        config['execution']['mode'] = args.mode
    if args.sonar_token:
        config['sonarqube']['token'] = args.sonar_token
    if args.sonar_project:
        config['sonarqube']['project_key'] = args.sonar_project

    # Initialize components
    logger = JSONLLogger()
    sonar = SonarMCPAdapter(
        config['sonarqube']['url'],
        config['sonarqube']['token'],
        config['sonarqube']['project_key']
    )
    orchestrator = OrchestratorAgent(config, logger)
    code_modifier = CodeModifierAgent(config, args.project)
    test_runner = TestRunnerAgent(args.project)

    print("🚀 AI Code Refactoring System")
    print(f"📁 Project: {args.project}")
    print(f"⚙️  Mode: {config['execution']['mode']}")
    print()

    # Initial test run
    print("🧪 Running initial tests...")
    initial_tests = test_runner.run_tests()
    if not initial_tests.passed:
        print("❌ Initial tests failing. Fix tests before refactoring.")
        sys.exit(1)
    print(f"✅ All {initial_tests.total_tests} tests passing")
    print()

    # Main refactoring loop
    print("📊 Fetching issues from SonarQube...")
    all_issues = sonar.fetch_issues(config.get('priorities', ['CRITICAL', 'BLOCKER', 'MAJOR']))

    if not all_issues:
        print("✨ No issues found. Code looks good!")
        return

    print(f"Found {len(all_issues)} issues:")
    for severity in config.get('priorities', ['CRITICAL', 'BLOCKER', 'MAJOR', 'MINOR']):
        count = len([i for i in all_issues if i.severity.value == severity])
        if count > 0:
            print(f"  - {severity}: {count}")
    print()

    # Use orchestrator's iteration loop
    remaining_issues = list(all_issues)

    while orchestrator.should_continue(metrics={}, tests_passing=True):
        if not remaining_issues:
            print("✅ All issues resolved!")
            break

        # Run single iteration
        result = orchestrator.run_iteration(
            code_modifier,
            test_runner,
            remaining_issues
        )

        # Handle result
        if not result['continue']:
            if result['reason'] == 'user_stop':
                print("\n⛔ Stopped by user")
            elif result['reason'] == 'tests_failed':
                print("\n❌ Tests failed - stopping refactoring")
            elif result['reason'] == 'no_issues':
                print("\n✅ No more issues to fix")
            break

        # Remove fixed issue
        if result.get('issue_fixed'):
            remaining_issues = remaining_issues[1:]

        # Check max iterations
        if orchestrator.iteration >= orchestrator.max_iterations:
            print(f"\n⛔ Max iterations ({orchestrator.max_iterations}) reached")
            break

    # Print summary
    orchestrator.print_summary()

    # Final metrics
    print("📊 Final Metrics from SonarQube:")
    final_metrics = sonar.get_metrics()
    if final_metrics:
        if 'debt_hours' in final_metrics:
            print(f"   Technical Debt: {final_metrics['debt_hours']:.1f} hours")
        if 'sqale_rating' in final_metrics:
            print(f"   Maintainability: Rating {final_metrics['sqale_rating']}")
        if 'reliability_rating' in final_metrics:
            print(f"   Reliability: Rating {final_metrics['reliability_rating']}")
        if 'code_smells' in final_metrics:
            print(f"   Code Smells: {final_metrics['code_smells']}")
    print(f"\n📝 Full log: {logger.log_file}\n")


if __name__ == '__main__':
    main()
