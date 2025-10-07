"""Code modifier agent - applies transformations using LibCST.

Enhanced to use LLM for decision-making and NamingTransformer for execution.
Based on validated PoC and Phase 1 MVP implementation.
"""
import libcst as cst
import json
import os
from typing import Optional, Dict, Any, List, Set
from pathlib import Path
from schemas.agent_message import ModificationRequest, ModificationResponse, IssueType
from transformers.base_transformer import BaseTransformer
from transformers.naming_transformer import NamingTransformer
from utils.file_discovery import find_all_files_to_transform


class CodeModifierAgent:
    """
    Applies code modifications using LibCST.

    Workflow:
    1. Receive modification request
    2. Load and parse source file
    3. Apply appropriate transformer
    4. Generate modified code
    5. Return response with changes
    """

    def __init__(self, config: dict, project_root: str = None):
        self.config = config
        self.project_root = Path(project_root) if project_root else Path.cwd()
        self.llm_client = self._initialize_llm()

    def modify_code(self, request: ModificationRequest) -> ModificationResponse:
        """
        Apply code modification based on issue type.

        Enhanced workflow:
        1. Load source file
        2. Get LLM decision (what to rename and to what)
        3. Discover all files that need transformation
        4. Apply transformer to all files
        5. Return response

        Args:
            request: Modification request with issue details

        Returns:
            Response with modified code or error
        """
        try:
            issue = request.issue

            # 1. Load source file
            source_file = self._resolve_file_path(issue.component)
            source_code = source_file.read_text()

            # 2. Get LLM decision for what to do
            decision = self._get_llm_decision(request)

            if not decision:
                return ModificationResponse(
                    success=False,
                    error_message="Could not determine transformation from LLM",
                    changes_description="No transformation applied"
                )

            # 3. For naming issues, discover all files that need transformation
            if issue.type == IssueType.NAMING:
                files_to_transform = self._discover_files(source_file, decision)
            else:
                files_to_transform = [source_file]

            # 4. Apply transformation to all files
            results = []
            for file in files_to_transform:
                result = self._transform_file(file, decision, issue.type)
                results.append(result)

            # 5. Build response
            total_changes = sum(r['changes'] for r in results)
            files_modified = [r['file'] for r in results if r['success']]

            changes_desc = (
                f"{decision.get('transformation', 'Unknown')} applied: "
                f"{total_changes} occurrences in {len(files_modified)} file(s)"
            )

            return ModificationResponse(
                success=True,
                modified_code=source_file.read_text(),  # Return updated source
                changes_description=changes_desc
            )

        except Exception as e:
            import traceback
            return ModificationResponse(
                success=False,
                error_message=f"{type(e).__name__}: {str(e)}\n{traceback.format_exc()}",
                changes_description="Failed to apply modification"
            )

    def _get_transformer(self, request: ModificationRequest) -> Optional[BaseTransformer]:
        """Get appropriate transformer for issue type."""
        from transformers.naming_transformer import NamingTransformer
        from transformers.complexity_reducer import ComplexityReducer, simplify_process_data

        issue = request.issue

        if issue.type == IssueType.NAMING:
            # Extract old name from the issue
            # For naming issues, we need to determine the old and new names
            # This is a simplified version - production would use LLM
            old_name = self._extract_name_from_issue(issue)
            new_name = self._suggest_new_name(old_name)

            if old_name and new_name:
                return NamingTransformer(issue.line, old_name, new_name)

        elif issue.type == IssueType.COMPLEXITY:
            # For complexity issues, get the function name and simplified version
            function_name = self._extract_function_name(issue)

            if function_name == "process_data":
                # Use hardcoded simplification for demo
                simplified_code = simplify_process_data()
                return ComplexityReducer(function_name, simplified_code)

        return None

    def _extract_name_from_issue(self, issue) -> Optional[str]:
        """Extract the problematic name from the issue."""
        # Parse the component to get the symbol name
        # This is simplified - production would analyze the code
        code_snippet = issue.code_snippet
        if "def " in code_snippet:
            # Extract function name
            import re
            match = re.search(r'def\s+(\w+)\s*\(', code_snippet)
            if match:
                return match.group(1)
        return None

    def _suggest_new_name(self, old_name: str) -> Optional[str]:
        """Suggest a better name following Python conventions."""
        # Simple heuristic - production would use LLM
        if old_name == "calc":
            return "calculate_sum"
        # Add more mappings as needed
        return None

    def _extract_function_name(self, issue) -> Optional[str]:
        """Extract function name from the code snippet or source file."""
        import re

        # Try to extract from code snippet first
        if issue.code_snippet and "def " in issue.code_snippet:
            match = re.search(r'def\s+(\w+)\s*\(', issue.code_snippet)
            if match:
                return match.group(1)

        # If code snippet is empty, read the actual file
        try:
            source_code = self._load_source(issue.component)
            lines = source_code.split('\n')
            # Get the line with the function definition (issue.line is 1-indexed)
            if 0 < issue.line <= len(lines):
                target_line = lines[issue.line - 1]
                match = re.search(r'def\s+(\w+)\s*\(', target_line)
                if match:
                    return match.group(1)
                # Sometimes the function def is a few lines before
                for i in range(max(0, issue.line - 5), issue.line):
                    line = lines[i]
                    match = re.search(r'def\s+(\w+)\s*\(', line)
                    if match:
                        return match.group(1)
        except Exception as e:
            print(f"Error extracting function name: {e}")

        return None

    def _load_source(self, file_path: str) -> str:
        """Load source file content."""
        # Handle SonarQube component keys (e.g., "project:file.py")
        actual_path = file_path.split(':', 1)[-1] if ':' in file_path else file_path

        # Resolve to absolute path relative to project root
        full_path = self.project_root / actual_path
        if not full_path.exists():
            # Try without project root
            full_path = Path(actual_path)

        return full_path.read_text()

    def _save_source(self, file_path: str, content: str):
        """Save modified source file."""
        # Handle SonarQube component keys
        actual_path = file_path.split(':', 1)[-1] if ':' in file_path else file_path

        # Resolve to absolute path relative to project root
        full_path = self.project_root / actual_path
        if not full_path.parent.exists():
            # Try without project root
            full_path = Path(actual_path)

        full_path.write_text(content)

    def _initialize_llm(self):
        """Initialize LLM client based on configuration."""
        provider = self.config.get("llm", {}).get("provider", "anthropic")

        if provider == "anthropic":
            try:
                from anthropic import Anthropic
                api_key = os.getenv('ANTHROPIC_API_KEY')
                if api_key:
                    return Anthropic(api_key=api_key)
            except ImportError:
                print("Warning: anthropic package not installed")

        elif provider == "openai":
            try:
                from openai import OpenAI
                api_key = os.getenv('OPENAI_API_KEY')
                if api_key:
                    return OpenAI(api_key=api_key)
            except ImportError:
                print("Warning: openai package not installed")

        return None

    def _get_llm_decision(self, request: ModificationRequest) -> Optional[Dict[str, Any]]:
        """
        Get LLM decision on how to fix the issue.

        Returns:
            Dict with transformation details, e.g.:
            {
                "transformation": "rename_function",
                "old_name": "calc",
                "new_name": "add_numbers",
                "target_type": "function",
                "reasoning": "..."
            }
        """
        if not self.llm_client:
            # Fallback to hardcoded rules
            return self._fallback_decision(request)

        issue = request.issue

        # Build prompt based on issue type
        if issue.type == IssueType.NAMING:
            prompt = self._build_naming_prompt(issue)
        else:
            # For other types, use fallback for now
            return self._fallback_decision(request)

        # Call LLM
        try:
            provider = self.config.get("llm", {}).get("provider", "anthropic")

            if provider == "anthropic":
                response = self.llm_client.messages.create(
                    model=self.config.get("llm", {}).get("model", "claude-3-5-sonnet-20241022"),
                    max_tokens=500,
                    temperature=self.config.get("llm", {}).get("temperature", 0.3),
                    messages=[{"role": "user", "content": prompt}]
                )
                response_text = response.content[0].text.strip()

            elif provider == "openai":
                response = self.llm_client.chat.completions.create(
                    model=self.config.get("llm", {}).get("model", "gpt-4"),
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=500,
                    temperature=self.config.get("llm", {}).get("temperature", 0.3)
                )
                response_text = response.choices[0].message.content.strip()

            # Parse JSON response
            decision = json.loads(response_text)
            return decision

        except Exception as e:
            print(f"Warning: LLM call failed: {e}, using fallback")
            return self._fallback_decision(request)

    def _build_naming_prompt(self, issue) -> str:
        """Build prompt for naming issues."""
        return f"""Function/class/variable naming issue detected:

File: {issue.component}
Line: {issue.line}
Message: {issue.message}
Code snippet:
{issue.code_snippet}

Suggest a better name that:
1. Follows Python naming conventions (snake_case for functions/variables, PascalCase for classes)
2. Is descriptive and clear
3. Follows PEP 8

Respond ONLY with valid JSON in this exact format:
{{
  "transformation": "rename_function",
  "old_name": "current_name",
  "new_name": "suggested_name",
  "target_type": "function",
  "reasoning": "brief explanation"
}}

target_type should be one of: "function", "class", "variable"

Do not include any markdown formatting or additional text."""

    def _fallback_decision(self, request: ModificationRequest) -> Optional[Dict[str, Any]]:
        """Hardcoded fallback decisions when LLM is not available."""
        issue = request.issue

        if issue.type == IssueType.NAMING:
            # Extract name from code snippet
            old_name = self._extract_name_from_issue(issue)
            if old_name == "calc":
                return {
                    "transformation": "rename_function",
                    "old_name": "calc",
                    "new_name": "add_numbers",
                    "target_type": "function",
                    "reasoning": "Fallback: calc → add_numbers"
                }
            elif old_name == "fib":
                return {
                    "transformation": "rename_function",
                    "old_name": "fib",
                    "new_name": "calculate_fibonacci",
                    "target_type": "function",
                    "reasoning": "Fallback: fib → calculate_fibonacci"
                }

        return None

    def _resolve_file_path(self, component: str) -> Path:
        """Resolve file path from SonarQube component key."""
        actual_path = component.split(':', 1)[-1] if ':' in component else component
        full_path = self.project_root / actual_path

        if not full_path.exists():
            full_path = Path(actual_path)

        return full_path

    def _discover_files(self, source_file: Path, decision: Dict[str, Any]) -> List[Path]:
        """Discover all files that need transformation."""
        old_name = decision.get("old_name")
        if not old_name:
            return [source_file]

        try:
            files = find_all_files_to_transform(
                root_dir=source_file.parent,
                source_file=source_file,
                target_names={old_name},
                use_ast_validation=True
            )
            return files
        except Exception as e:
            print(f"Warning: File discovery failed: {e}, using source file only")
            return [source_file]

    def _transform_file(
        self, file_path: Path, decision: Dict[str, Any], issue_type: IssueType
    ) -> Dict[str, Any]:
        """Apply transformation to a single file."""
        try:
            code = file_path.read_text()
            module = cst.parse_module(code)

            # Get transformer based on decision
            if issue_type == IssueType.NAMING:
                transformer = NamingTransformer(
                    old_name=decision["old_name"],
                    new_name=decision["new_name"],
                    target_type=decision.get("target_type", "function")
                )
            else:
                return {"file": str(file_path), "success": False, "changes": 0, "error": "Unsupported type"}

            # Apply transformation
            new_module = module.visit(transformer)

            # Save
            file_path.write_text(new_module.code)

            return {
                "file": str(file_path),
                "success": True,
                "changes": transformer.renamed_count,
                "description": transformer.get_changes_description()
            }

        except Exception as e:
            return {
                "file": str(file_path),
                "success": False,
                "changes": 0,
                "error": str(e)
            }
