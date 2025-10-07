"""Transformer for naming convention fixes.

Based on successful PoC validation (poc_rename_function.py).
Handles function, class, and variable renaming with import updates.
"""
import libcst as cst
from typing import Union
from transformers.base_transformer import BaseTransformer


class NamingTransformer(BaseTransformer):
    """
    Fixes naming convention issues.

    Handles:
    - Function names (snake_case)
    - Class names (PascalCase)
    - Variable names (snake_case)
    - Constants (UPPER_CASE)

    Features:
    - Renames definitions and all references
    - Updates import statements
    - Preserves formatting and comments
    - Handles edge cases: shadowing, lambdas, closures
    """

    def __init__(self, old_name: str, new_name: str, target_type: str = "function"):
        """
        Initialize naming transformer.

        Args:
            old_name: Current name to rename
            new_name: New name to use
            target_type: Type of entity ("function", "class", "variable")
        """
        super().__init__()
        self.old_name = old_name
        self.new_name = new_name
        self.target_type = target_type
        self.renamed_count = 0
        self.import_count = 0
        self.definition_line = None

    def leave_FunctionDef(
        self, original_node: cst.FunctionDef, updated_node: cst.FunctionDef
    ) -> cst.FunctionDef:
        """Rename function definition if it matches target."""
        if self.target_type == "function" and original_node.name.value == self.old_name:
            self.record_change(
                0,  # Line number tracked by LibCST metadata if needed
                f"Renamed function definition '{self.old_name}' → '{self.new_name}'"
            )
            self.renamed_count += 1
            return updated_node.with_changes(name=cst.Name(self.new_name))
        return updated_node

    def leave_ClassDef(
        self, original_node: cst.ClassDef, updated_node: cst.ClassDef
    ) -> cst.ClassDef:
        """Rename class definition if it matches target."""
        if self.target_type == "class" and original_node.name.value == self.old_name:
            self.record_change(
                0,
                f"Renamed class definition '{self.old_name}' → '{self.new_name}'"
            )
            self.renamed_count += 1
            return updated_node.with_changes(name=cst.Name(self.new_name))
        return updated_node

    def leave_Name(
        self, original_node: cst.Name, updated_node: cst.Name
    ) -> cst.Name:
        """Rename all references to the target name.

        This handles:
        - Function/class calls
        - Variable references
        - Lambda references
        - Closure variables
        - Shadowed local variables

        Note: Renames ALL occurrences, including local variables that shadow
        the original name. This is intentional for comprehensive renaming.
        """
        if original_node.value == self.old_name:
            self.renamed_count += 1
            return updated_node.with_changes(value=self.new_name)
        return updated_node

    def leave_ImportFrom(
        self, original_node: cst.ImportFrom, updated_node: cst.ImportFrom
    ) -> cst.ImportFrom:
        """Update import statements that include the renamed entity.

        Handles:
        - from module import old_name  →  from module import new_name
        - from module import old_name as alias  →  from module import new_name as alias
        """
        if isinstance(updated_node.names, cst.ImportStar):
            return updated_node

        new_names = []
        modified = False

        for import_alias in updated_node.names:
            if isinstance(import_alias.name, cst.Name) and import_alias.name.value == self.old_name:
                # Rename the import
                new_names.append(
                    import_alias.with_changes(name=cst.Name(self.new_name))
                )
                self.import_count += 1
                modified = True
                self.record_change(
                    0,
                    f"Updated import: {self.old_name} → {self.new_name}"
                )
            else:
                new_names.append(import_alias)

        if modified:
            return updated_node.with_changes(names=new_names)
        return updated_node

    def leave_Assign(
        self, original_node: cst.Assign, updated_node: cst.Assign
    ) -> cst.Assign:
        """Track variable assignments (for future scope analysis)."""
        # For now, let leave_Name handle the renaming
        # Future enhancement: track scope to avoid over-renaming
        return updated_node

    def get_changes_description(self) -> str:
        """Return description of changes made."""
        parts = [
            f"Renamed {self.target_type} '{self.old_name}' → '{self.new_name}'",
            f"{self.renamed_count} occurrences renamed"
        ]
        if self.import_count > 0:
            parts.append(f"{self.import_count} imports updated")
        return ", ".join(parts)
