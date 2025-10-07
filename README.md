# AI Code Refactoring System

Automated code quality improvement using multi-agent AI system powered by SonarQube analysis.

## Overview

Intelligent system that automatically refactors Python code using specialized AI agents. Iteratively improves code quality while ensuring all tests remain passing.

**Core flow:** `SonarQube Analysis → AI Orchestrator → Specialized Agents → Code Changes → Tests → Repeat`

## Quick Start

```bash
# 1. Start SonarQube
docker-compose up -d

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure
cp .env.example .env
# Edit .env with your API keys

# 4. Run refactoring
python main.py --project tests/test_project --mode interactive

# 5. View logs
tail -f logs/refactoring_$(date +%Y%m%d).jsonl
```

## Architecture

### Agents
- **Orchestrator** - Coordinates workflow and prioritizes issues
- **CodeModifier** - Applies LibCST transformations
- **TestRunner** - Executes pytest and validates changes
- **SonarQube Adapter** - Interfaces with SonarQube via REST API

### Communication
- Between agents: JSON schemas (Pydantic models)
- With LLM: Natural language prompts
- Logging: JSONL format for auditability

## Supported Refactoring Types

1. **Naming** - Variable/function/class naming conventions
2. **Complexity** - Cognitive complexity reduction via early returns, guard clauses
3. **Duplication** - Code deduplication *(planned)*

## Execution Modes

### Interactive (Default)
User approves each change before application.

### Automatic
Applies changes automatically based on configured thresholds.

### Dry-run
Analyzes and plans without making changes.

## Configuration

```yaml
# config/config.yaml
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
```

## Project Structure

```
ai-refactoring-system/
├── agents/              # AI agents (orchestrator, code modifier, test runner)
├── adapters/            # SonarQube MCP adapter
├── transformers/        # LibCST transformers (naming, complexity, duplication)
├── schemas/             # Pydantic models for communication
├── prompts/             # LLM system prompts
├── config/              # Configuration files
├── tests/test_project/  # Sample project with intentional issues
├── logs/                # JSONL audit logs
└── main.py              # Entry point
```

## Safety Features

- **Small iterations** - One change at a time
- **Continuous testing** - Tests run after each change
- **Human oversight** - Interactive mode approval
- **Rollback ready** - Git-based version control
- **Max iterations** - Protection against infinite loops
- **Audit trail** - JSONL logs of all decisions

## Metrics Tracked

- Technical debt (hours)
- Maintainability rating (A-E)
- Reliability rating (A-E)
- Issues by severity
- Test execution time
- Iteration count

## Technical Stack

| Component | Technology |
|-----------|-----------|
| Language | Python 3.10+ |
| Agent Framework | AutoGen |
| LLM | GPT-4 / Claude |
| Code Analysis | SonarQube (Docker) |
| Code Modification | LibCST |
| Testing | pytest |

## Current Status

**✅ Completed:**
- Project structure and configuration
- Pydantic schemas for agent communication
- SonarQube adapter (partial)
- Orchestrator, CodeModifier, TestRunner agents
- Naming and complexity transformers
- JSONL logging
- Main pipeline
- Test project with intentional issues

**🚧 In Progress:**
- Integration testing
- End-to-end validation

**⏳ Planned:**
- Complete SonarQube adapter
- Duplication eliminator
- Full test coverage

## Resources

- [SonarQube API Docs](https://docs.sonarqube.org/latest/extend/web-api/)
- [LibCST Docs](https://libcst.readthedocs.io/)
- [AutoGen Docs](https://microsoft.github.io/autogen/)

## License

MIT License
