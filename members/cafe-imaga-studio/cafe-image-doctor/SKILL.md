---
name: cafe-image-doctor
description: Environment diagnostic and .env setup for cafe-image-base and SN_* API credentials (image generation not working, missing API key, 环境检查 / 生图报错 / 配置 SN_API_KEY). Use when image generation or recognition fails due to environment configuration, when cafe-image-base installation or dependencies need verification, or before setting up cafe-infographic. Writes user-confirmed settings to .env and reloads them.
metadata:
  project: SenseNova-Skills
  tier: 0
  category: infrastructure
  user_visible: true
---
# cafe-image-doctor

> **速览（Quick Reference）**
> - **输入**：当前 shell 环境、.env 文件与报错症状
> - **输出**：逐项检查报告（目录/依赖/环境变量）、经用户确认写入的 .env 配置
> - **不适用**：非图像体系的环境问题（PPT 环境请用 cafe-ppt-doctor）
> - **模型 API 依赖**：调用更新后的 cafe-image-base Configs.validate_configs() 校验凭证（SN_* 优先，且已识别 OPENAI_API_KEY / OPENAI_BASE_URL / IMAGE_GEN_* 回退变量），所以配非 SenseNova 兼容端点时也能通过检查


## Overview

`cafe-image-doctor` is an infrastructure skill (tier 0) that validates the SenseNova-Skills environment before running other skills. It ensures SenseNova-Skills project is properly installed and configured.

This skill performs comprehensive checks including:

- Installation verification of SenseNova-Skills project
- Python dependency validation
- Environment variable configuration checks, with interactive prompts to configure missing required variables and save them to `.env`
- Automatic environment reload after configuration changes, with agent restart suggestion if reload fails

## Usage

Run the doctor check to validate your environment:

```bash
# Basic check
python scripts/check_environment.py

# Verbose output with detailed diagnostics
python scripts/check_environment.py --verbose
```

## Output Format

### Text Output

```
=== SenseNova-Skills Environment Check ===

[1/3] Checking cafe-image-base installation...
  ✅ Installation looks good

[2/3] Checking Python dependencies...
  ✅ Python 3.11.0
  ✅ All required packages installed

[3/3] Checking environment variables...
  ❌ SN_IMAGE_GEN_API_KEY: Image generation API key is not set; configure SN_API_KEY, or configure SN_IMAGE_GEN_API_KEY only for an image-generation-specific override

  Some required environment variables are missing.
  Enter values below to save them to /path/to/.env.
  Press Enter to skip a variable.

  SN_API_KEY: <user input>

  ✅ Saved to /path/to/.env: SN_API_KEY
  🔄 Reloading environment...
  ✅ Environment reloaded successfully

=== Summary ===
✅ Environment is properly configured
```

If reload fails, the output will suggest restarting the agent:

```
  ✅ Saved to /path/to/.env: SN_API_KEY
  🔄 Reloading environment...
  ⚠️  Failed to reload environment: <error message>
  💡 Suggestion: Restart the agent to apply new configuration
```

### Error Output

When checks fail:

```
=== SenseNova-Skills Environment Check ===

[1/3] Checking cafe-image-base installation...
  ❌ cafe-image-base directory not found
  Expected location: /path/to/skills/cafe-image-base

[2/3] Checking Python dependencies...
  ❌ Missing packages: httpx, pillow
  Run: pip install -r skills/cafe-image-base/requirements.txt

=== Summary ===
❌ Environment check failed
Please fix the errors above before using SenseNova-Skills.
```

## Troubleshooting

### cafe-image-base Not Found

**Problem:** `cafe-image-base` directory not found

**Solution:**

```bash
# Ensure you're in the project root
cd /path/to/SenseNova-Skills

# Verify the directory exists
ls -la skills/cafe-image-base
```

### Missing Dependencies

**Problem:** Required Python packages not installed

**Solution:**

```bash
# Install dependencies
pip install -r skills/cafe-image-base/requirements.txt

# Or use a virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r skills/cafe-image-base/requirements.txt
```

### Missing Environment Variables

**Problem:** Required environment variables not set

**Solution:**

```bash
# If all capabilities use the same gateway, set only the global values.
export SN_API_KEY="your-api-key"
export SN_BASE_URL="https://your-api-endpoint.com"

# Or create a .env file
cat > .env << EOF
SN_API_KEY=your-api-key
SN_BASE_URL=https://token.sensenova.cn/v1
SN_CHAT_TYPE=openai-completions
SN_CHAT_MODEL=sensenova-6.8-flash-lite
EOF

# Load .env file
source .env  # Or use a tool like python-dotenv
```

Fallback priority is capability-specific variable > domain shared variable > global variable. For example, text calls use `SN_TEXT_API_KEY` -> `SN_CHAT_API_KEY` -> `SN_API_KEY`; vision calls use `SN_VISION_API_KEY` -> `SN_CHAT_API_KEY` -> `SN_API_KEY`; image generation uses `SN_IMAGE_GEN_API_KEY` -> `SN_API_KEY`.

#### Windows: keys silently resolve as empty or stale

`prepare_env()` in `cafe-image-base` loads `~/.hermes/.env` by hardcoded path, but on Windows Hermes home is `%LOCALAPPDATA%\hermes`, so the real `.env` is never read and the skill falls back to the *agent process env* (stale values from when Hermes started).

Symptom: `python scripts/check_environment.py` reports `SN_API_KEY:` empty while the same `.env` clearly sets it, or a 401 persists after editing the key.

Fix: point `~/.hermes/.env` at the real file once:

```powershell
New-Item -ItemType SymbolicLink -Path "$HOME\.hermes\.env" -Target "$env:LOCALAPPDATA\hermes\.env"
```

After that, edits to the real `.env` take effect on the next skill run without restarting Hermes.

### API Connectivity Issues

**Problem:** Cannot reach API endpoints

**Solution:**

1. Verify network connectivity
2. Check firewall settings
3. Verify API endpoint URLs are correct
4. Test with curl:

   ```bash
   curl -I https://your-api-endpoint.com
   ```

## Integration with Other Skills

This skill is designed to be run before using other skills in the SenseNova-Skills project:

```bash
# 1. Run doctor check
python skills/cafe-image-doctor/scripts/check_environment.py

# 2. If checks pass, use other skills
python skills/cafe-image-base/scripts/cafe_agent_runner.py cafe-image-generate \
    --prompt "A beautiful landscape"
```

## Command-Line Options

| Option | Description |
|--------|-------------|
| `--verbose` | Show detailed diagnostic information |
| `--help` | Show help message |

## Exit Codes

| Code | Meaning |
|------|---------|
| `0` | All checks passed |
| `1` | One or more checks failed |

## See Also

- `cafe-image-base/SKILL.md` - Base-layer skill documentation
- `cafe-image-base/references/api_spec.md` - API specification
- `cafe-infographic/SKILL.md` - Example of a skill that depends on cafe-image-base