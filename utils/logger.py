"""JSONL logging for agent decisions and actions."""
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Any


class JSONLLogger:
    """Structured logger for refactoring actions."""

    def __init__(self, log_dir: str = "logs"):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d")
        self.log_file = self.log_dir / f"refactoring_{timestamp}.jsonl"

    def log_event(self, event_type: str, data: Dict[str, Any]):
        """
        Log an event in JSONL format.

        Args:
            event_type: Type of event (analysis, modification, test, etc.)
            data: Event data dictionary
        """
        event = {
            "timestamp": datetime.now().isoformat(),
            "event_type": event_type,
            **data
        }

        with open(self.log_file, 'a') as f:
            f.write(json.dumps(event) + '\n')

    def log_iteration(self, iteration: int, issues_found: int,
                     issues_fixed: int, metrics: Dict[str, Any]):
        """Log iteration summary."""
        self.log_event("iteration", {
            "iteration": iteration,
            "issues_found": issues_found,
            "issues_fixed": issues_fixed,
            "metrics": metrics
        })

    def log_decision(self, agent: str, issue: Dict, decision: str, reasoning: str):
        """Log agent decision."""
        self.log_event("decision", {
            "agent": agent,
            "issue": issue,
            "decision": decision,
            "reasoning": reasoning
        })

    def log_modification(self, file: str, issue_key: str,
                        success: bool, changes: str):
        """Log code modification."""
        self.log_event("modification", {
            "file": file,
            "issue_key": issue_key,
            "success": success,
            "changes": changes
        })
