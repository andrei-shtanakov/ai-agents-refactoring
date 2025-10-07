"""SonarQube to MCP adapter."""
import requests
from typing import List, Dict, Any
from schemas.agent_message import SonarIssue, IssueSeverity, IssueType


class SonarMCPAdapter:
    """Adapts SonarQube REST API to MCP format."""

    def __init__(self, base_url: str, token: str, project_key: str):
        self.base_url = base_url.rstrip('/')
        self.token = token
        self.project_key = project_key
        self.session = requests.Session()
        self.session.auth = (token, '')

    def fetch_issues(self, severities: List[str] = None) -> List[SonarIssue]:
        """
        Fetch issues from SonarQube and convert to internal format.

        Args:
            severities: Filter by severity levels

        Returns:
            List of SonarIssue objects
        """
        params = {
            'componentKeys': self.project_key,
            'resolved': 'false',
            'ps': 500  # page size
        }

        if severities:
            params['severities'] = ','.join(severities)

        try:
            response = self.session.get(
                f'{self.base_url}/api/issues/search',
                params=params
            )
            response.raise_for_status()
            data = response.json()

            issues = []
            for issue_data in data.get('issues', []):
                # Get code snippet
                component = issue_data.get('component', '')
                line = issue_data.get('line', 0)
                code_snippet = self.get_code_snippet(component, line) if line > 0 else ""

                # Classify issue type
                rule_key = issue_data.get('rule', '')
                issue_type = self._classify_issue_type(rule_key)

                # Create SonarIssue object
                issue = SonarIssue(
                    key=issue_data.get('key', ''),
                    rule=rule_key,
                    severity=IssueSeverity(issue_data.get('severity', 'INFO')),
                    type=issue_type,
                    component=component,
                    line=line,
                    message=issue_data.get('message', ''),
                    code_snippet=code_snippet
                )
                issues.append(issue)

            return issues

        except requests.exceptions.RequestException as e:
            print(f"Error fetching issues from SonarQube: {e}")
            return []

    def get_code_snippet(self, component: str, line: int, context: int = 5) -> str:
        """
        Fetch code snippet around the issue line.

        Args:
            component: File path
            line: Line number
            context: Lines of context before/after

        Returns:
            Code snippet as string
        """
        try:
            response = self.session.get(
                f'{self.base_url}/api/sources/raw',
                params={'key': component}
            )
            response.raise_for_status()

            lines = response.text.split('\n')
            start = max(0, line - context - 1)
            end = min(len(lines), line + context)

            snippet_lines = []
            for i in range(start, end):
                prefix = ">>> " if i == line - 1 else "    "
                snippet_lines.append(f"{prefix}{i+1}: {lines[i]}")

            return '\n'.join(snippet_lines)

        except requests.exceptions.RequestException:
            # If API access fails, try to read from local file
            # Extract actual file path from component key
            file_path = component.split(':', 1)[-1] if ':' in component else component
            try:
                from pathlib import Path
                # Try to find the file locally
                if Path(file_path).exists():
                    with open(file_path) as f:
                        lines = f.readlines()
                    start = max(0, line - context - 1)
                    end = min(len(lines), line + context)

                    snippet_lines = []
                    for i in range(start, end):
                        prefix = ">>> " if i == line - 1 else "    "
                        snippet_lines.append(f"{prefix}{i+1}: {lines[i].rstrip()}")
                    return '\n'.join(snippet_lines)
            except Exception:
                pass
            return f"[Code snippet at line {line} - unable to fetch]"

    def get_metrics(self) -> Dict[str, Any]:
        """
        Fetch current project metrics.

        Returns:
            Dictionary with metrics (debt, coverage, ratings)
        """
        metric_keys = [
            'sqale_index',  # Technical debt
            'coverage',
            'sqale_rating',  # Maintainability rating
            'reliability_rating',
            'security_rating',
            'bugs',
            'vulnerabilities',
            'code_smells'
        ]

        try:
            response = self.session.get(
                f'{self.base_url}/api/measures/component',
                params={
                    'component': self.project_key,
                    'metricKeys': ','.join(metric_keys)
                }
            )
            response.raise_for_status()
            data = response.json()

            metrics = {}
            for measure in data.get('component', {}).get('measures', []):
                metric = measure.get('metric')
                value = measure.get('value')
                metrics[metric] = value

            # Convert debt from minutes to hours
            if 'sqale_index' in metrics:
                metrics['debt_hours'] = float(metrics['sqale_index']) / 60

            return metrics

        except requests.exceptions.RequestException as e:
            print(f"Error fetching metrics: {e}")
            return {}

    def _classify_issue_type(self, rule_key: str) -> IssueType:
        """
        Map SonarQube rule to internal issue type.

        Rule mappings:
        - python:S100, python:S101, python:S117 -> NAMING
        - python:S3776, python:S1541 -> COMPLEXITY
        - python:S1192, python:CPD -> DUPLICATION
        """
        rule_lower = rule_key.lower()

        # Naming convention rules
        naming_rules = ['s100', 's101', 's117', 's120']
        if any(rule in rule_lower for rule in naming_rules):
            return IssueType.NAMING

        # Complexity rules
        complexity_rules = ['s3776', 's1541', 'complexity']
        if any(rule in rule_lower for rule in complexity_rules):
            return IssueType.COMPLEXITY

        # Duplication rules
        duplication_rules = ['s1192', 'cpd', 'duplication']
        if any(rule in rule_lower for rule in duplication_rules):
            return IssueType.DUPLICATION

        # Default to naming for unknown rules
        return IssueType.NAMING
