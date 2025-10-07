"""Transformer for reducing cognitive complexity."""
import libcst as cst
from typing import Optional
from transformers.base_transformer import BaseTransformer


class ComplexityReducer(BaseTransformer):
    """
    Reduces cognitive complexity through:
    - Extracting nested conditions to separate functions
    - Early returns
    - Guard clauses
    - Simplifying boolean expressions
    """

    def __init__(self, target_function: str, simplified_code: str):
        """
        Initialize complexity reducer.

        Args:
            target_function: Name of function to simplify
            simplified_code: Pre-generated simplified version with helper functions
        """
        super().__init__()
        self.target_function = target_function
        self.simplified_code = simplified_code
        self.simplified_main_node = None
        self.helper_nodes = []

        # Parse the simplified code to get the new function nodes
        try:
            module = cst.parse_module(simplified_code)
            # Extract all function definitions from the module
            for statement in module.body:
                if isinstance(statement, cst.FunctionDef):
                    if statement.name.value == target_function:
                        self.simplified_main_node = statement
                    else:
                        self.helper_nodes.append(statement)
        except Exception as e:
            print(f"Error parsing simplified code: {e}")

    def leave_FunctionDef(self, original_node: cst.FunctionDef,
                          updated_node: cst.FunctionDef) -> cst.FunctionDef | cst.FlattenSentinel[cst.FunctionDef]:
        """
        Replace complex function with simplified version and add helper functions.
        """
        if original_node.name.value == self.target_function and self.simplified_main_node:
            self.record_change(
                0,  # Line number not tracked yet
                f"Reduced complexity of '{self.target_function}' and added {len(self.helper_nodes)} helper function(s)"
            )
            # Return the main function followed by helper functions
            if self.helper_nodes:
                # Use FlattenSentinel to insert multiple nodes
                return cst.FlattenSentinel([self.simplified_main_node, cst.EmptyLine(), cst.EmptyLine()] + self.helper_nodes)
            return self.simplified_main_node

        return updated_node

    def get_changes_description(self) -> str:
        return f"Reduced complexity in function '{self.target_function}'"


def simplify_process_data() -> str:
    """
    Hardcoded simplification for the process_data function.
    This is a temporary solution - in production, this would use an LLM.
    """
    return '''def process_data(data, flag1, flag2, flag3):
    """Process data with simplified logic."""
    # Early return for simplest case
    if not flag1:
        return data

    if not flag2:
        return data + 1

    if not flag3:
        return data - 1

    # Handle the complex case
    return _process_complex_data(data)


def _process_complex_data(data):
    """Helper function for complex data processing."""
    if data > 100:
        if data < 200:
            return data * 2
        else:
            return data * 3
    else:
        return data
'''
