# Mimamori Strands Agent

AI-powered monitoring request configuration agent built with [Strands Agents](https://github.com/strands-ai/strands) framework.

English | [日本語](README_ja.md)

## Overview

This project implements an interactive conversational agent that helps users configure monitoring systems through natural dialogue. The agent collects requirements step-by-step and generates structured monitoring configuration (MCP Request JSON).

**Key Features:**
- 🤖 **Conversational Interface** - Natural language interaction for complex configuration
- 🔧 **7 Specialized Tools** - Modular tools for step-by-step data collection
- 💾 **Session Management** - Pause and resume conversations anytime
- 📊 **State Tracking** - Explicit state management with progress monitoring
- ✅ **Validation** - Built-in configuration validation before saving
- 🪝 **Observability** - Hook system for logging and debugging
- ☁️ **AWS Bedrock Integration** - Powered by Claude 3.5 Sonnet via Bedrock

## Prerequisites

- Python 3.10 or higher
- [uv](https://github.com/astral-sh/uv) package manager
- AWS credentials configured (for Bedrock access)
- AWS Bedrock access to `claude-sonnet-4-5` model in `us-east-1`

## Installation

```bash
# Setup with uv
uv venv
uv sync

# Configure AWS credentials (if not already configured)
aws configure
```

## Usage

### Interactive Session

Start an interactive conversation with the agent:

```bash
uv run python mimamori_strands_implementation.py
```

The agent will guide you through:
1. **Monitoring Target** - What you want to monitor
2. **Cameras & Sensors** - Hardware configuration
3. **Data Metrics** - What data to record
4. **Alert Conditions** - When to trigger alerts
5. **Notifications** - How to send alerts
6. **Validation** - Review and save configuration

**Session Management:**
- Existing sessions are automatically detected
- Resume from where you left off
- Type `status` to check progress
- Type `x` to exit (progress is saved)

### Programmatic Usage

Use the agent in your Python code:

```python
from mimamori_strands_implementation import create_mimamori_agent

# Create agent
agent = create_mimamori_agent(session_id="my-session")

# Run conversation
result = agent("I want to monitor chickens in a poultry farm for heat stress")
print(result.message)
```

## How It Works

### Architecture

```
User Input
    ↓
Agent (Claude 3.5 Sonnet via Bedrock)
    ↓
Tool Selection (7 tools available)
    ↓
Agent State Update
    ↓
Session Persistence (FileSessionManager)
    ↓
Response to User
```

### 7 Specialized Tools

1. **`set_monitoring_target`** - Define what to monitor
2. **`configure_cameras`** - Setup cameras and sensors
3. **`define_metrics`** - Specify data to record
4. **`configure_alerts`** - Set alert conditions
5. **`alert_send_to`** - Configure notification methods
6. **`validate_and_save`** - Validate and save configuration
7. **`check_progress`** - Check current progress

### State Management

Agent state tracks:
- Current configuration stage
- Collected data for each component
- Progress percentage
- Validation status

### Output Format

The agent generates a **MCP (Model Context Protocol) Request JSON**:

```json
{
  "jsonrpc": "2.0",
  "id": "uuid-here",
  "method": "execute_monitoring",
  "params": {
    "monitoring_id": "livestock_20250116_120000",
    "execution_config": {
      "target": { ... },
      "image_sources": [ ... ],
      "sensors": [ ... ],
      "metrics": [ ... ],
      "alert_rules": [ ... ],
      "notification_settings": { ... }
    }
  }
}
```

Saved to: `mimamori_request.json`

## Example Conversation

```
You: I want to monitor chickens for heat stress

Agent: I'll help you set up monitoring for chicken heat stress. Let me start by
       setting up the basic monitoring target.
       [Calls: set_monitoring_target]
       ✓ Target set: Chicken Heat Stress Monitoring

       Next, please tell me about the cameras and sensors you have available.

You: I have 2 cameras in the poultry house and temperature/humidity sensors

Agent: [Calls: configure_cameras]
       ✓ Cameras configured: 2 camera(s), 2 sensor(s)

       What specific data should we record from the monitoring?

You: Count total chickens, count stressed chickens, calculate stress ratio

Agent: [Calls: define_metrics]
       ✓ Metrics defined: 3 metric(s)

       Should we set up alert conditions?

You: Yes, alert if more than 30% show heat stress

Agent: [Calls: configure_alerts]
       ✓ Alert conditions set: 1 rule(s)

       How should notifications be sent when alerts trigger?

You: Send email to farm-alerts@example.com

Agent: [Calls: alert_send_to]
       ✓ Notifications configured: 1 method(s)

       [Calls: validate_and_save]
       ✅ Configuration saved successfully!

       Summary:
       - Title: Chicken Heat Stress Monitoring
       - Cameras: 2
       - Metrics: 3
       - Alert rules: 1

       The monitoring request has been saved to mimamori_request.json.
```

## Project Structure

```
079_ActNodeAgent/
├── mimamori_strands_implementation.py  # Main implementation (513 lines)
├── pyproject.toml                       # Project configuration
├── uv.lock                              # Dependency lock file
├── .python-version                      # Python version specification
├── .gitignore                           # Git ignore rules
├── README.md                            # This file
├── LICENSE                              # MIT-0 License
├── docs/                                # Documentation
│   ├── CODE_EXPLANATION.md              # Detailed code explanation
│   └── FILES_GUIDE.md                   # File organization guide
├── run_strands_demo.sh                  # Demo script
├── reset_sessions.sh                    # Session cleanup script
└── sessions/                            # Session storage (auto-generated)
```

## Advanced Features

### Session Management

```bash
# Reset all sessions
./reset_sessions.sh

# Or manually
rm -rf ./sessions/*
```

### S3 Session Storage

For production, use S3-backed sessions:

```python
agent = create_mimamori_agent(
    session_id="production-001",
    use_s3=True  # Stores sessions in S3
)
```

Requires:
- S3 bucket: `mimamori-sessions`
- AWS credentials with S3 access

### Hooks and Observability

The implementation includes a hook system that logs all tool calls:

```
INFO:__main__:🔧 Calling tool: set_monitoring_target
DEBUG:__main__:   Input: {'title': '...', ...}
INFO:__main__:✓ Tool completed: set_monitoring_target
```

Enable debug logging:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## Documentation

- **[Code Explanation](docs/CODE_EXPLANATION.md)** - Detailed technical documentation
- **[Files Guide](docs/FILES_GUIDE.md)** - Project file organization

## Development

### Running Tests

```bash
uv run pytest
```

### Code Formatting

```bash
uv run black mimamori_strands_implementation.py
```

## Technologies

- **[Strands Agents](https://github.com/strands-ai/strands)** - AI agent framework
- **[AWS Bedrock](https://aws.amazon.com/bedrock/)** - Managed AI service
- **[Claude 3.5 Sonnet](https://www.anthropic.com/claude)** - Anthropic's AI model
- **[uv](https://github.com/astral-sh/uv)** - Fast Python package manager

## License

This project is licensed under the [MIT-0 License](LICENSE) - see the LICENSE file for details.

## Contributing

Contributions are welcome! Please feel free to submit issues or pull requests.

## Acknowledgments

Built with [Strands Agents](https://github.com/strands-ai/strands) framework and powered by Claude 3.5 Sonnet via AWS Bedrock.