# AI Code Refactoring System - Development Guide

AI-powered code refactoring system using SonarQube analysis and multi-agent architecture.

## Project Status: EARLY IMPLEMENTATION PHASE

⚠️ **IMPORTANT:** Most components are skeleton implementations with TODOs. This is NOT production-ready.

### ✅ Actually Completed
- Project structure and directories
- Configuration file templates
- Test dataset (`tests/test_project/calculator.py`)
- Docker setup for SonarQube
- Basic file skeletons created

### 🔨 Partial Implementation (NOT FUNCTIONAL)
- Pydantic schemas (defined but not validated)
- SonarQube adapter (methods stubbed with `pass`)
- Agents (created but core logic missing)
- Transformers (base class exists, implementations incomplete)
- Main pipeline (orchestration exists, integration missing)
- JSONL logger (implemented but not integrated)

### ❌ Critical Missing Pieces
- **LibCST + LLM integration** - No solution for how LLM suggestions become code transformations
- **SonarQube API implementation** - All fetch methods are stubs
- **Transformer logic** - How to apply actual AST changes
- **AutoGen integration** - Agent framework not connected
- **Error handling and rollback** - No implementation
- **End-to-end testing** - Nothing works together yet

### 🚨 CRITICAL ARCHITECTURAL DECISION NEEDED

**The project cannot proceed without resolving this:**

How should LLM suggestions be converted into code changes?

---

## CRITICAL ARCHITECTURAL DECISION

### The Core Problem

We have a **fundamental gap** between LLM capabilities and LibCST requirements:

```
SonarQube Issue → LLM analyzes → ??? → LibCST transformation → Modified code
                                 ^^^
                          THIS IS UNDEFINED
```

### Option A: Rule-Based Transformations (RECOMMENDED FOR MVP)

**Approach:**
- LLM only makes **decisions** (which transformation to apply, what parameters)
- Pre-written LibCST transformers execute changes
- LLM outputs structured JSON with transformation instructions

**Example Flow:**
```python
# 1. LLM receives issue
issue = "Function 'calc' violates naming convention (should be snake_case, descriptive)"

# 2. LLM outputs decision (JSON)
{
  "transformation": "rename_function",
  "old_name": "calc",
  "new_name": "calculate_sum",
  "reasoning": "Name should describe action and follow snake_case"
}

# 3. Pre-written transformer executes
NamingTransformer(old_name="calc", new_name="calculate_sum").transform(code)
```

**Pros:**
- ✅ Safe - transformations are tested and predictable
- ✅ Fast - no code generation overhead
- ✅ Deterministic - same input = same output
- ✅ Easy to debug - transformers are pre-written code

**Cons:**
- ❌ Limited - only predefined transformations work
- ❌ Inflexible - can't handle novel refactoring patterns
- ❌ Manual work - each new transformation needs coding

**MVP Scope:**
```yaml
supported_transformations:
  naming:
    - rename_function
    - rename_variable
    - rename_class
  complexity:
    - extract_early_return
    - flatten_nested_if
    - extract_method
  duplication:
    - extract_common_function
```

---

### Option B: LLM Code Generation

**Approach:**
- LLM generates complete new code
- System validates and applies changes
- Maximum flexibility, maximum risk

**Example Flow:**
```python
# 1. LLM receives code + issue
code = "def calc(x, y): return x + y"
issue = "Poor naming"

# 2. LLM generates new code
new_code = """
def calculate_sum(x: int, y: int) -> int:
    \"\"\"Calculate sum of two numbers.\"\"\"
    return x + y
"""

# 3. System validates and applies
if validate_syntax(new_code) and tests_pass():
    apply_changes(new_code)
```

**Pros:**
- ✅ Flexible - can handle any refactoring
- ✅ Smart - LLM can improve beyond rules
- ✅ Comprehensive - can fix multiple issues at once

**Cons:**
- ❌ Dangerous - LLM can generate incorrect code
- ❌ Unpredictable - same input may give different output
- ❌ Hard to debug - why did LLM change this?
- ❌ Context limits - large files won't fit
- ❌ Expensive - full code generation costs more tokens

**Major Risks:**
- Variable scope changes breaking tests
- Side effects reordered or removed
- Imports added/removed incorrectly
- Type hints changed incompatibly
- Comments/docstrings lost

---

### Option C: Hybrid (Future Enhancement)

- Start with Option A for common cases
- Fall back to Option B for complex refactorings
- Requires robust validation framework

---

### **MVP RECOMMENDATION: Option A (Rule-Based)**

**Reasoning:**
1. **De-risks the project** - proves the agent architecture works
2. **Achievable in timeline** - no unsolved technical problems
3. **Provides value** - even limited transformations help
4. **Foundation for future** - can add Option B later

**Implementation Plan:**
```python
# Phase 1: Single transformation (3-5 days)
- Implement: rename_function only
- Test: calculator.py calc → calculate_sum
- Prove: SonarQube → LLM decision → LibCST → tests pass

# Phase 2: Core transformations (5-7 days)
- Add: rename_variable, rename_class
- Add: extract_early_return
- Test: All on calculator.py

# Phase 3: Integration (3-5 days)
- Connect: All agents
- Implement: Iteration loop
- Test: End-to-end on calculator.py

# Phase 4: Polish (2-3 days)
- Error handling
- Logging
- Documentation
- Demo video

TOTAL: 13-20 days (realistic for MVP)
```

---

## Architecture

```
┌─────────────┐
│  SonarQube  │ ← Analyzes code quality
└──────┬──────┘
       │ Issues
       ▼
┌─────────────────────┐
│ Orchestrator Agent  │ ← Prioritizes & plans
└──────┬──────────────┘
       │ Modification Requests
       ▼
┌─────────────────────┐
│ Code Modifier Agent │ ← Applies LibCST transforms
└──────┬──────────────┘
       │ Modified Code
       ▼
┌─────────────────────┐
│ Test Runner Agent   │ ← Validates changes
└─────────────────────┘
```

---

## Known Risks and Mitigation Strategies

### CRITICAL RISKS

#### Risk 1: LLM Generates Incorrect Code
**Impact:** 🔴 **CRITICAL** - Breaks tests, corrupts files, introduces bugs
**Probability:** High (if using code generation approach)

**Mitigation:**
- ✅ **CHOOSE RULE-BASED APPROACH FOR MVP** (Option A)
- ✅ Always run full test suite after each change
- ✅ Git commit before refactoring session
- ✅ Implement rollback mechanism
- ✅ Start with read-only "dry-run" mode
- ❌ **DON'T** use LLM code generation without extensive validation

#### Risk 2: Variable Scope Changes Break Tests
**Impact:** 🔴 **CRITICAL** - Silent logic errors

**Example:**
```python
# Before refactoring
def process():
    calc = lambda x: x * 2  # Local variable 'calc'
    return calc(5)

# After bad refactoring (renamed 'calc' function globally)
def process():
    calculate_sum = lambda x: x * 2  # Oops! Wrong variable
    return calc(5)  # NameError!
```

**Mitigation:**
- ✅ LibCST preserves scope (if used correctly)
- ✅ Enhanced test project with scope edge cases
- ✅ Static analysis after transformation
- ✅ Test coverage requirements

#### Risk 3: Context Window Limits
**Impact:** 🟡 **MEDIUM** - Can't process large files
**Probability:** Medium for files >1000 lines

**Mitigation:**
- ✅ Extract only problematic functions (not whole files)
- ✅ Document max supported file size (500 lines for MVP)
- ✅ Chunk large functions
- ✅ Skip files exceeding limits with warning

**Example Implementation:**
```python
MAX_CONTEXT_LINES = 500

def get_function_context(file_path, function_name, line):
    """Extract only the function + 10 lines context."""
    # This fits in context window vs sending entire 5000-line file
```

### HIGH RISKS

#### Risk 4: SonarQube API Rate Limits / Costs
**Impact:** 🟡 **MEDIUM** - System stops working
**Probability:** Low for local, High for SonarCloud

**Mitigation:**
- ✅ Cache SonarQube responses (1 hour TTL)
- ✅ Filter to CRITICAL/BLOCKER only for MVP
- ✅ Implement retry with exponential backoff
- ✅ Document rate limits in setup guide

#### Risk 5: LLM API Costs
**Impact:** 🟡 **MEDIUM** - $50-200 for medium project
**Probability:** Certain

**Cost Estimate:**
```
Assumptions:
- 100 issues to fix
- 500 tokens per issue (context)
- 200 tokens per response
- $0.03 per 1K tokens (GPT-4)

Calculation:
100 issues × 700 tokens × $0.03 / 1000 = $2.10

Reality: Add 5x for retries, analysis = ~$10-15 per run
```

**Mitigation:**
- ✅ Use GPT-3.5-Turbo for simple transformations ($0.001/1K tokens)
- ✅ Cache common patterns (e.g., "calc → calculate")
- ✅ Filter to high-priority issues only
- ✅ Implement cost tracking and limits

#### Risk 6: Tests Pass But Logic Changed
**Impact:** 🔴 **CRITICAL** - Silent correctness bugs
**Probability:** Low but catastrophic

**Example:**
```python
# Before
def calculate_discount(price, is_premium):
    if is_premium:
        return price * 0.8  # 20% discount

# After bad refactoring
def calculate_discount(price, is_premium):
    if not is_premium:  # Inverted logic!
        return price
    return price * 0.8

# Tests still pass if they only check premium=True case!
```

**Mitigation:**
- ✅ Require >80% test coverage before refactoring
- ✅ Flag logic inversions during transformation
- ✅ Manual code review in interactive mode
- ⚠️ **This is why MVP uses rule-based approach**

### MEDIUM RISKS

#### Risk 7: Side Effects Reordering
**Impact:** 🟡 **MEDIUM** - Database/API calls in wrong order

**Mitigation:**
- ✅ Rule-based transformations preserve statement order
- ✅ Flag functions with side effects for manual review
- ✅ Integration tests in addition to unit tests

#### Risk 8: Import Statement Changes
**Impact:** 🟡 **MEDIUM** - Missing imports, unused imports

**Mitigation:**
- ✅ Don't modify imports in MVP
- ✅ Use tools like `isort` and `autoflake` post-refactoring
- ✅ Static analysis catches missing imports

### LOW RISKS

#### Risk 9: Lost Comments/Docstrings
**Impact:** 🟢 **LOW** - Reduced maintainability

**Mitigation:**
- ✅ LibCST preserves all comments and whitespace
- ✅ This is a key advantage over AST

#### Risk 10: Performance Degradation
**Impact:** 🟢 **LOW** - Slower refactored code

**Mitigation:**
- ✅ Out of scope for MVP
- ✅ Focus on correctness, not optimization

---

## Proof of Concept Plan

**BEFORE writing any agent code, validate the core technical approach.**

### PoC Goal
Prove that `SonarQube → LLM → LibCST → Tests` pipeline works for ONE transformation.

### PoC Scope (1-2 days)
```python
# Input: calculator.py with function `calc(x, y)`
# SonarQube issue: "Function name 'calc' violates naming conventions"
# Expected output: Function renamed to `calculate_sum(x, y)`
# Success criteria: All tests still pass
```

### PoC Implementation (Simplified)

**File: `poc_rename_function.py`**
```python
"""
Proof of concept: Rename function using LibCST based on LLM decision.
NO agents, NO AutoGen, NO complex architecture.
Just: Issue → LLM → Transformation → Test
"""
import libcst as cst
from anthropic import Anthropic

# 1. Hardcoded SonarQube issue (simulate)
issue = {
    "file": "tests/test_project/calculator.py",
    "line": 4,
    "message": "Function 'calc' violates naming convention",
    "rule": "python:S100",
    "function_name": "calc"
}

# 2. Get LLM decision
client = Anthropic(api_key="...")
response = client.messages.create(
    model="claude-3-5-sonnet-20241022",
    messages=[{
        "role": "user",
        "content": f"""
        Function '{issue['function_name']}' violates Python naming conventions.
        Suggest a better name that:
        1. Uses snake_case
        2. Is descriptive
        3. Follows PEP 8

        Respond ONLY with JSON:
        {{"new_name": "your_suggestion", "reasoning": "why"}}
        """
    }]
)

decision = json.loads(response.content[0].text)
# Expected: {"new_name": "calculate_sum", "reasoning": "..."}

# 3. Apply transformation with LibCST
class RenameFunctionTransformer(cst.CSTTransformer):
    def __init__(self, old_name, new_name):
        self.old_name = old_name
        self.new_name = new_name

    def leave_FunctionDef(self, original, updated):
        if original.name.value == self.old_name:
            return updated.with_changes(name=cst.Name(self.new_name))
        return updated

    def leave_Name(self, original, updated):
        if original.value == self.old_name:
            return updated.with_changes(value=self.new_name)
        return updated

# Read, transform, write
source = open(issue['file']).read()
module = cst.parse_module(source)
transformer = RenameFunctionTransformer(
    issue['function_name'],
    decision['new_name']
)
new_module = module.visit(transformer)
open(issue['file'], 'w').write(new_module.code)

# 4. Run tests
result = subprocess.run(['pytest', 'tests/test_project/'], capture_output=True)
if result.returncode == 0:
    print(f"✅ SUCCESS: Renamed {issue['function_name']} → {decision['new_name']}")
    print(f"✅ All tests passing")
else:
    print(f"❌ FAILED: Tests broken after rename")
    # Rollback here
```

### PoC Success Criteria

- [ ] LLM suggests appropriate name
- [ ] LibCST successfully renames function AND all call sites
- [ ] Tests still pass after transformation
- [ ] Original formatting preserved (whitespace, comments)

### PoC Failure Scenarios to Test

1. **Function used in lambda:** `calc = lambda x: calc(x)`
2. **Function name shadowed:** `def other(): calc = 5`
3. **Recursive function:** `def calc(n): return calc(n-1)`

### After PoC Success

**THEN** build agents architecture around proven approach.

---

## Quick Start

### Setup
```bash
# Install dependencies
pip install -r requirements.txt

# Start SonarQube
docker-compose up -d

# Configure environment
cp .env.example .env
# Edit .env with your API keys
```

### Run
```bash
# Interactive mode
python main.py --project tests/test_project --mode interactive

# Automatic mode
python main.py --project tests/test_project --mode automatic

# Dry-run mode (no changes)
python main.py --project tests/test_project --mode dry-run
```

## Key Components

### Schemas (`schemas/`)
- **agent_message.py**: Pydantic models for agent communication
  - `SonarIssue`: Represents code quality issues
  - `ModificationRequest/Response`: Code change requests
  - `TestResult`: Test execution results

### Adapters (`adapters/`)
- **sonar_mcp_adapter.py**: Translates SonarQube REST API to internal format
  - Fetches issues by severity
  - Retrieves code snippets
  - Gets project metrics

### Agents (`agents/`)
- **orchestrator.py**: Coordinates refactoring workflow
  - Prioritizes issues
  - Creates modification strategies
  - Manages stop conditions

- **code_modifier_agent.py**: Applies LibCST transformations
  - Selects appropriate transformer
  - Applies code changes
  - Returns modification results

- **test_runner_agent.py**: Runs pytest and analyzes results
  - Executes test suite
  - Parses test results
  - Reports failures

### Transformers (`transformers/`)
- **base_transformer.py**: Abstract base for all transformers
- **naming_transformer.py**: Fixes naming convention issues
- **complexity_reducer.py**: Simplifies complex code using early returns and guard clauses

### Utilities (`utils/`)
- **logger.py**: JSONL structured logging for decisions and actions

## Test Project

Located in `tests/test_project/calculator.py` with intentional issues:

1. **Naming Issue**: `calc()` should be `calculate_sum()`
2. **Complexity Issue**: `process_data()` has nested conditionals (✅ Fixed - now uses early returns)
3. **Duplication Issue**: Area calculation functions share validation logic

All tests in `test_calculator.py` must remain passing after refactoring.

## Configuration

### config/config.yaml
```yaml
llm:
  provider: "anthropic"  # or "openai"
  model: "claude-3-5-sonnet-20241022"
  temperature: 0.3

sonarqube:
  url: "http://localhost:9000"
  token: "${SONAR_TOKEN}"
  project_key: "your-project-key"

execution:
  mode: "interactive"
  max_iterations: 10
  retry_on_failure: 3

priorities:
  - "CRITICAL"
  - "BLOCKER"
  - "MAJOR"
  - "MINOR"

issue_types:
  enabled:
    - "naming"
    - "complexity"
    - "duplication"
```

## Next Steps

### Immediate Tasks
1. Complete SonarQube adapter methods (`fetch_issues`, `get_metrics`)
2. Implement duplication eliminator transformer
3. Add integration tests
4. Test end-to-end pipeline with real SonarQube data

### Future Enhancements
1. Support more issue types (security, performance)
2. Add visualization dashboard for refactoring progress
3. Support multiple programming languages
4. Improve LLM prompts for better refactoring strategies
5. Add rollback functionality for failed changes

## Development Guidelines

### Adding New Issue Types
1. Add to `IssueType` enum in `schemas/agent_message.py`
2. Create transformer in `transformers/`
3. Add rule mapping in `SonarMCPAdapter._classify_issue_type()`
4. Update orchestrator prompt

### Testing Strategy
- Unit tests for transformers (verify AST changes)
- Integration tests for full pipeline
- Test with both passing and failing scenarios
- Verify all tests remain passing after refactoring

### Logging
All decisions and modifications logged to `logs/refactoring_YYYYMMDD.jsonl`:
```json
{"timestamp": "...", "event_type": "decision", "agent": "orchestrator", ...}
{"timestamp": "...", "event_type": "modification", "file": "...", ...}
{"timestamp": "...", "event_type": "iteration", "issues_found": 3, ...}
```

## Troubleshooting

**SonarQube not accessible:**
- Check Docker: `docker ps | grep sonarqube`
- Wait 2-3 minutes after startup
- Verify port 9000 is free

**No issues found:**
- Run SonarQube analysis first: `sonar-scanner` in project directory
- Check project key matches config
- Verify analysis completed successfully

**Tests failing:**
- Check Python environment is activated
- Install pytest: `pip install pytest`
- Run tests manually: `cd tests/test_project && pytest -v`

**Import errors:**
- Ensure all `__init__.py` files exist
- Check PYTHONPATH includes project root
- Verify virtual environment is activated
