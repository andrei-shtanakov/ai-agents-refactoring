"""Base transformer for LibCST transformations."""
import libcst as cst
from abc import ABC, abstractmethod
from typing import List, Tuple


class BaseTransformer(cst.CSTTransformer, ABC):
    """
    Base class for all code transformers.

    Subclasses must implement:
    - transform() method with specific logic
    - get_changes_description() for logging
    """

    def __init__(self):
        super().__init__()
        self.changes: List[Tuple[int, str]] = []

    @abstractmethod
    def get_changes_description(self) -> str:
        """Return human-readable description of changes made."""
        pass

    def record_change(self, line: int, description: str):
        """Record a change for logging."""
        self.changes.append((line, description))
