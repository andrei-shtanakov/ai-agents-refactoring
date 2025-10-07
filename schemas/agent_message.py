"""Pydantic models for agent communication."""
from enum import Enum
from typing import Optional, List
from pydantic import BaseModel, Field


class MessageType(str, Enum):
    ANALYSIS_REQUEST = "analysis_request"
    ANALYSIS_RESPONSE = "analysis_response"
    MODIFICATION_REQUEST = "modification_request"
    MODIFICATION_RESPONSE = "modification_response"
    TEST_REQUEST = "test_request"
    TEST_RESPONSE = "test_response"


class IssueSeverity(str, Enum):
    CRITICAL = "CRITICAL"
    BLOCKER = "BLOCKER"
    MAJOR = "MAJOR"
    MINOR = "MINOR"
    INFO = "INFO"


class IssueType(str, Enum):
    NAMING = "naming"
    COMPLEXITY = "complexity"
    DUPLICATION = "duplication"


class SonarIssue(BaseModel):
    """Represents a SonarQube issue."""
    key: str
    rule: str
    severity: IssueSeverity
    type: IssueType
    component: str  # file path
    line: int
    message: str
    code_snippet: str


class ModificationRequest(BaseModel):
    """Request to modify code."""
    type: MessageType = MessageType.MODIFICATION_REQUEST
    issue: SonarIssue
    strategy: str = Field(description="Proposed refactoring strategy")


class ModificationResponse(BaseModel):
    """Response from code modification."""
    type: MessageType = MessageType.MODIFICATION_RESPONSE
    success: bool
    modified_code: Optional[str] = None
    error_message: Optional[str] = None
    changes_description: str


class TestResult(BaseModel):
    """Result of test execution."""
    passed: bool
    total_tests: int
    passed_tests: int
    failed_tests: int
    execution_time: float
    failures: List[str] = []
