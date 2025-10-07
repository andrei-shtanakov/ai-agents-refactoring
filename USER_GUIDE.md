# AI Code Refactoring System - User Guide

Complete guide for using the AI-powered code refactoring system.

## Table of Contents
1. [Installation](#installation)
2. [Configuration](#configuration)
3. [Basic Usage](#basic-usage)
4. [Execution Modes](#execution-modes)
5. [Command Reference](#command-reference)
6. [Features](#features)
7. [Workflow](#workflow)
8. [Logs and Monitoring](#logs-and-monitoring)
9. [Troubleshooting](#troubleshooting)

---

## Installation

### Prerequisites
- Python 3.10 or higher
- Docker and Docker Compose
- Git
- 4GB RAM minimum

### Step 1: Clone Repository
```bash
git clone <repository-url>
cd ai-agents-refactoring
```

### Step 2: Install Dependencies
```bash
# Using pip
pip install -r requirements.txt

# Or using uv (faster)
uv pip install -r requirements.txt
```

### Step 3: Start SonarQube
```bash
docker-compose up -d
```

Wait 2-3 minutes for SonarQube to start, then access http://localhost:9000

**Default credentials:** `admin` / `admin` (you'll be prompted to change on first login)

### Step 4: Configure SonarQube
1. Create a new project in SonarQube UI
2. Generate an authentication token: User → My Account → Security → Generate Token
3. Note your project key (e.g., `my-project`)

### Step 5: Configure Environment
```bash
# Copy example files
cp .env.example .env
cp config/config.example.yaml config/config.yaml

# Edit .env
nano .env
```

Add your credentials:
```bash
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
SONAR_TOKEN=squ_...
```

Edit `config/config.yaml` with your SonarQube project key.

---

## Configuration

### Configuration File: `config/config.yaml`

```yaml
llm:
  provider: "anthropic"      # "openai" or "anthropic"
  model: "claude-3-5-sonnet-20241022"  # or "gpt-4"
  temperature: 0.3           # Lower = more deterministic (0.0-1.0)

sonarqube:
  url: "http://localhost:9000"
  token: "${SONAR_TOKEN}"    # References .env variable
  project_key: "my-project"  # Your SonarQube project key

execution:
  mode: "interactive"        # interactive | automatic | dry-run
  max_iterations: 10         # Maximum refactoring iterations
  retry_on_failure: 3        # Retries for failed modifications

priorities:                  # Issue severity order
  - "CRITICAL"
  - "BLOCKER"
  - "MAJOR"
  - "MINOR"

issue_types:
  enabled:
    - "naming"               # Fix naming conventions
    - "complexity"           # Reduce code complexity
    - "duplication"          # Remove duplicate code

logging:
  level: "INFO"              # DEBUG | INFO | WARNING | ERROR
  format: "jsonl"            # JSONL for structured logs
  directory: "logs"          # Log output directory
```

### Environment Variables: `.env`

```bash
# LLM API Keys (one is required)
OPENAI_API_KEY=sk-your-openai-key-here
ANTHROPIC_API_KEY=sk-ant-your-anthropic-key-here

# SonarQube
SONAR_TOKEN=squ_your-sonarqube-token-here

# Optional
PYTHONPATH=.
```

---

## Basic Usage

### Analyze Your Project with SonarQube First

Before refactoring, run SonarQube analysis:

```bash
cd your-project
sonar-scanner \
  -Dsonar.projectKey=my-project \
  -Dsonar.sources=. \
  -Dsonar.host.url=http://localhost:9000 \
  -Dsonar.login=your-token
```

Or create `sonar-project.properties`:
```properties
sonar.projectKey=my-project
sonar.sources=.
sonar.python.version=3.10
sonar.exclusions=tests/**,venv/**
```

Then run:
```bash
sonar-scanner
```

### Run Refactoring

```bash
# Interactive mode (recommended for first use)
python main.py --project /path/to/your/project --mode interactive

# Automatic mode (applies changes automatically)
python main.py --project /path/to/your/project --mode automatic

# Dry-run mode (shows what would be changed)
python main.py --project /path/to/your/project --mode dry-run
```

---

## Execution Modes

### 1. Interactive Mode (Default)

**Best for:** First-time users, critical projects, learning

User approves each change before it's applied.

**Example session:**
```
🔄 Iteration 1/10
==================================================
📊 Analyzing code with SonarQube...
Found 12 issues:
  - CRITICAL: 2
  - MAJOR: 5
  - MINOR: 5

🤔 Analyzing issues...
🎯 Target: Cognitive Complexity is too high (18 > 15)
   File: src/utils.py:45
   Strategy: Extract nested conditionals to helper function

Apply this change? [y/n]: y

✏️  Applying changes...
✅ Extracted _validate_user_input() helper function, reduced complexity to 12

🧪 Running tests...
✅ All 47 tests passing (0.8s)
```

**User responses:**
- `y` or `yes` - Apply the change
- `n` or `no` - Skip this change or stop
- `skip` - Skip this issue and continue
- `stop` - Stop refactoring immediately

### 2. Automatic Mode

**Best for:** CI/CD pipelines, trusted projects, batch processing

Applies all changes automatically based on configuration.

```bash
python main.py --project ./my-project --mode automatic
```

**Safety:** Still stops if tests fail or metrics degrade.

### 3. Dry-Run Mode

**Best for:** Planning, previewing changes, testing setup

Shows what would be changed without modifying files.

```bash
python main.py --project ./my-project --mode dry-run
```

**Output:** Detailed log of planned changes without file modifications.

---

## Command Reference

### Main Command

```bash
python main.py [OPTIONS]
```

### Required Arguments

| Argument | Description | Example |
|----------|-------------|---------|
| `--project` | Path to project to refactor | `--project ./my-app` |

### Optional Arguments

| Argument | Description | Default | Example |
|----------|-------------|---------|---------|
| `--config` | Configuration file path | `config/config.yaml` | `--config custom.yaml` |
| `--mode` | Execution mode | From config | `--mode interactive` |
| `--sonar-url` | SonarQube server URL | `http://localhost:9000` | `--sonar-url http://sonar.company.com` |
| `--sonar-token` | SonarQube auth token | From .env | `--sonar-token squ_abc123` |
| `--sonar-project` | SonarQube project key | From config | `--sonar-project my-app` |

### Examples

```bash
# Basic usage with defaults
python main.py --project ./my-app

# Custom config file
python main.py --project ./my-app --config config/production.yaml

# Override mode
python main.py --project ./my-app --mode automatic

# Custom SonarQube server
python main.py --project ./my-app \
  --sonar-url http://sonar.company.com \
  --sonar-token squ_custom_token \
  --sonar-project company-app

# Dry-run with custom config
python main.py --project ./my-app \
  --mode dry-run \
  --config config/aggressive.yaml
```

---

## Features

### 1. Issue Types

#### Naming Issues
Fixes Python naming conventions:
- Functions/methods: `snake_case`
- Classes: `PascalCase`
- Constants: `UPPER_CASE`
- Private methods: `_leading_underscore`

**Example:**
```python
# Before
def calcTotal(x, y):
    return x + y

# After
def calculate_total(x, y):
    return x + y
```

#### Complexity Issues
Reduces cognitive complexity using:
- Early returns
- Guard clauses
- Extract method refactoring
- Flatten nested conditionals

**Example:**
```python
# Before (complexity: 18)
def process_data(data, flag1, flag2, flag3):
    if flag1:
        if flag2:
            if flag3:
                if data > 100:
                    return data * 2
                else:
                    return data
            else:
                return data - 1
        else:
            return data + 1
    else:
        return data

# After (complexity: 8)
def process_data(data, flag1, flag2, flag3):
    if not flag1:
        return data
    if not flag2:
        return data + 1
    if not flag3:
        return data - 1
    return _process_complex_case(data)

def _process_complex_case(data):
    if data > 100:
        return data * 2
    return data
```

#### Duplication Issues *(Planned)*
Removes duplicate code blocks by:
- Extracting common logic
- Creating shared helper functions
- Using inheritance/composition

### 2. Safety Mechanisms

#### Test Validation
- **Pre-check:** All tests must pass before refactoring starts
- **Per-change:** Tests run after each modification
- **Auto-rollback:** Failed tests prevent change from being applied

#### Iteration Limits
- Maximum iterations prevent infinite loops (default: 10)
- Stop conditions trigger when goals are met

#### Human Oversight
- Interactive mode requires approval for each change
- Clear visibility into what's being modified

#### Audit Trail
- All decisions logged in JSONL format
- Includes: what changed, why, when, and result

### 3. Metrics Tracking

Monitors and reports:
- **Technical debt** (hours to fix)
- **Maintainability rating** (A-E scale)
- **Reliability rating** (A-E scale)
- **Code smells** (count)
- **Test execution time**
- **Issues fixed per iteration**

### 4. Stop Conditions

Refactoring stops when:
- ✅ All Critical/Blocker issues resolved
- ✅ Max iterations reached
- ✅ No actionable issues remain
- ❌ Tests fail and can't be fixed
- ❌ Quality metrics degrade
- 🛑 User stops in interactive mode

---

## Workflow

### Typical Refactoring Session

```
1. Preparation
   ├─ Run SonarQube analysis on your project
   ├─ Ensure all tests are passing
   └─ Commit current state to git

2. Initialization
   ├─ System validates tests pass
   ├─ Fetches issues from SonarQube
   └─ Orchestrator prioritizes issues

3. Iteration Loop
   ├─ Select highest priority issue
   ├─ Generate refactoring strategy
   ├─ [Interactive] Request user approval
   ├─ Apply code transformation
   ├─ Run tests to validate
   ├─ Log results
   └─ Check stop conditions

4. Completion
   ├─ Display final metrics
   ├─ Show summary of changes
   └─ Point to audit log
```

### Best Practices

#### Before Refactoring
1. **Commit your work:** `git commit -am "Pre-refactoring checkpoint"`
2. **Ensure tests pass:** Run your test suite manually
3. **Review SonarQube issues:** Understand what will be fixed
4. **Start with interactive mode:** Get familiar with changes

#### During Refactoring
1. **Review each change carefully** in interactive mode
2. **Watch test results** - they're your safety net
3. **Stop if confused** - you can always restart
4. **Monitor the log file** for detailed activity

#### After Refactoring
1. **Review changes:** `git diff`
2. **Run full test suite:** Even if system says they passed
3. **Check metrics:** Verify improvements in SonarQube
4. **Commit selectively:** You can cherry-pick good changes

---

## Logs and Monitoring

### Log File Location

```
logs/refactoring_YYYYMMDD.jsonl
```

Example: `logs/refactoring_20251002.jsonl`

### Log Format

Each line is a JSON event:

```json
{"timestamp": "2025-10-02T14:30:15.123", "event_type": "iteration", "iteration": 1, "issues_found": 12, "issues_fixed": 1, "metrics": {...}}
{"timestamp": "2025-10-02T14:30:20.456", "event_type": "decision", "agent": "orchestrator", "issue": {...}, "decision": "fix", "reasoning": "..."}
{"timestamp": "2025-10-02T14:30:25.789", "event_type": "modification", "file": "src/utils.py", "issue_key": "AX123", "success": true, "changes": "..."}
```

### Viewing Logs

```bash
# Tail logs in real-time
tail -f logs/refactoring_$(date +%Y%m%d).jsonl

# Pretty-print with jq
cat logs/refactoring_20251002.jsonl | jq .

# Filter by event type
grep '"event_type":"modification"' logs/refactoring_20251002.jsonl | jq .

# Count events
grep '"event_type":"modification"' logs/refactoring_20251002.jsonl | wc -l
```

### Console Output

Real-time feedback shows:
- 🚀 System initialization
- 📊 Issues found per severity
- 🎯 Current target and strategy
- ✏️ Changes being applied
- 🧪 Test results
- ✅/❌ Success or failure
- 📈 Final summary

---

## Troubleshooting

### SonarQube Issues

**Problem:** Can't connect to SonarQube

**Solutions:**
```bash
# Check if running
docker ps | grep sonarqube

# Start if stopped
docker-compose up -d

# Check logs
docker logs sonarqube

# Wait for startup (can take 2-3 minutes)
curl http://localhost:9000/api/system/status
```

**Problem:** No issues found

**Solutions:**
- Verify project was analyzed: Check SonarQube UI
- Confirm project key matches config
- Run analysis manually: `sonar-scanner`
- Check for supported issue types in results

### Test Issues

**Problem:** Initial tests failing

**Solution:** Fix tests before refactoring. System requires passing tests to start.

```bash
cd your-project
pytest -v
```

**Problem:** Tests fail after refactoring

**What happens:**
- Change is not applied
- System logs the failure
- System continues to next issue (interactive) or stops (automatic)

**What to do:**
- Review what was attempted in logs
- Check if tests need updating
- Consider if issue should be skipped

### Configuration Issues

**Problem:** Config file not found

**Solution:** System uses defaults, but you should create one:
```bash
cp config/config.example.yaml config/config.yaml
```

**Problem:** API key not working

**Solutions:**
- Check `.env` file exists and has correct keys
- Verify no quotes around keys in `.env`
- Ensure environment variables are loaded: `source .env`
- Test key directly with provider's API

### Import Errors

**Problem:** Module not found errors

**Solutions:**
```bash
# Ensure in project root
cd /path/to/ai-agents-refactoring

# Reinstall dependencies
pip install -r requirements.txt

# Check Python version
python --version  # Should be 3.10+

# Verify virtual environment active
which python  # Should point to venv
```

### Performance Issues

**Problem:** Refactoring is slow

**Common causes:**
- SonarQube API calls
- LLM API calls
- Test suite execution time

**Solutions:**
- Reduce `max_iterations` in config
- Filter to specific issue types
- Use faster LLM model (e.g., GPT-3.5 instead of GPT-4)
- Optimize test suite

### Getting Help

**Check logs:**
```bash
tail -50 logs/refactoring_$(date +%Y%m%d).jsonl | jq .
```

**Enable debug logging:**
```yaml
# config/config.yaml
logging:
  level: "DEBUG"
```

**Common debugging steps:**
1. Verify SonarQube is running and accessible
2. Confirm project has been analyzed
3. Check all tests pass manually
4. Validate API keys in `.env`
5. Review log file for errors
6. Try dry-run mode first

---

## Quick Reference Card

### Common Commands
```bash
# Interactive refactoring
python main.py --project ./my-app

# Automatic refactoring
python main.py --project ./my-app --mode automatic

# Preview changes only
python main.py --project ./my-app --mode dry-run

# View logs
tail -f logs/refactoring_$(date +%Y%m%d).jsonl
```

### Interactive Mode Responses
- `y` / `yes` → Apply change
- `n` / `no` → Skip/stop
- `skip` → Skip this issue
- `stop` → Stop completely

### File Locations
- Config: `config/config.yaml`
- Environment: `.env`
- Logs: `logs/refactoring_YYYYMMDD.jsonl`
- Test project: `tests/test_project/`

### Support Resources
- Documentation: `README.md`, `CLAUDE.md`
- Examples: `tests/test_project/`
- Logs: `logs/` directory
