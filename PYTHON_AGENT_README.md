# LinkedIn Automation Agent (Python)

This is a Python version of the LinkedIn automation agent that uses OpenAI's function calling to help you connect with professionals on LinkedIn based on specific criteria.

## Overview

The agent converts the existing `linkedin_automation.py` into an interactive AI-powered system that can:

- **Search for professionals** on LinkedIn based on role, company, location, and other filters
- **Connect with multiple people** in a single request
- **Exclude unwanted profiles** (e.g., university recruiters)
- **Send personalized connection messages** (optional)
- **Track contacted profiles** to avoid duplicates

## Architecture

### Files

- **`index.py`** - Main agent file (Python equivalent of `agent-tutorial/index.js`)
  - OpenAI-powered agent that processes natural language requests
  - Manages conversation state and tool calls
  - Handles multi-step workflows

- **`linkedin_tool.py`** - LinkedIn automation tools wrapper
  - `LinkedInOutreachSystem` class - Core LinkedIn API wrapper
  - `find_and_connect_to_professionals()` - Main agent-callable function
  - Cleaner API designed for agent usage

- **`requirements.txt`** - Python dependencies

## Installation

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Set Up Environment Variables

Create a `.env` file in the project root with your credentials:

```env
OPENAI_API_KEY=your_openai_api_key_here
UNIPILE_API_KEY=your_unipile_api_key_here
UNIPILE_DSN=your_unipile_dsn_here
```

## Usage

### Running the Agent

```bash
python index.py
```

This starts an interactive chat where you can ask the agent to connect with professionals.

### Example Commands

1. **Connect with Software Engineers at Google (US)**
   ```
   Connect me with 5 Software Engineers at Google in the United States
   ```

2. **Connect with AI Engineers in San Francisco (no message)**
   ```
   Find 3 AI Engineers in San Francisco, no personalized message
   ```

3. **Connect with Technical Recruiters excluding universities**
   ```
   Connect me with 2 Technical Recruiters in the United States, exclude university recruiters, no message
   ```

4. **Connect with DevOps Engineers at a specific company**
   ```
   Connect me with DevOps Engineers at Datadog in Chicago
   ```

## How It Works

### Agent Flow

1. **User Input** → You ask the agent to find and connect with specific professionals
2. **Parsing** → The agent extracts search criteria (role, company, location, etc.)
3. **Confirmation** → The agent asks for confirmation of the search parameters
4. **Tool Execution** → The agent calls `find_and_connect_to_professionals()`
5. **Results** → Results are logged to `chat-log.json` and displayed

### Tool Parameters

The `find_and_connect_to_professionals()` function accepts:

- **`role`** (required): Job title/role (e.g., "Software Engineer", "Technical Recruiter")
- **`company`** (optional): Company name (e.g., "Google", "Datadog")
- **`city`** (optional): City name (e.g., "San Francisco", "New York")
- **`country`** (optional): Country name (e.g., "United States", "Canada")
- **`send_message`** (optional): Boolean - whether to send a personalized message (default: False)
- **`exclude_university`** (optional): Boolean - exclude university-related profiles (default: True)
- **`num_connections`** (optional): Number of people to connect with (default: 1)

## Features

### Advantages Over Original

1. **Natural Language Processing** - Use conversational English instead of interactive prompts
2. **Batch Operations** - Connect with multiple people in one command
3. **Smarter Filtering** - Automatically excludes duplicate profiles and unwanted recruiter types
4. **Conversation History** - Full conversation and tool call logging in `chat-log.json`
5. **State Management** - Tracks all contacted profiles automatically

### Configuration

- **Tracking File**: `contacted_profiles.json` - Stores history of all contacted profiles
- **Log File**: `chat-log.json` - Stores all conversation and tool call logs
- **Retry Logic**: Built-in delays between connection requests (30-60 seconds)

## Examples

### Example 1: Simple Connection Request

```
User: Connect me with Software Engineers at Google

Agent: I'll help you connect with Software Engineers at Google.
Let me search for candidates...

Tool Call: find_and_connect_to_professionals
  - role: "Software Engineer"
  - company: "Google"
  - num_connections: 1
  - send_message: false
  - exclude_university: true

Result: ✅ Successfully connected with John Smith (Software Engineer at Google)
```

### Example 2: Multiple Connections with Message

```
User: Find me 3 technical recruiters in Chicago with a personalized message

Agent: I'll search for 3 Technical Recruiters in Chicago and send personalized messages.

Tool Call: find_and_connect_to_professionals
  - role: "Technical Recruiter"
  - city: "Chicago"
  - country: "United States"
  - num_connections: 3
  - send_message: true
  - exclude_university: true

Result:
✅ Successfully connected with 3 recruiters:
1. Jane Doe (Tech Recruiter at ABC Company)
2. Bob Johnson (Talent Acquisition at XYZ Corp)
3. Sarah Williams (Recruiter at 123 Inc)
```

### Example 3: Specific Company and Location

```
User: Connect me with 2 DevOps engineers at Datadog in New York

Agent: I'll search for DevOps Engineers at Datadog in New York.

Tool Call: find_and_connect_to_professionals
  - role: "DevOps Engineer"
  - company: "Datadog"
  - city: "New York"
  - country: "United States"
  - num_connections: 2

Result: Connected successfully!
```

## Logging

All interactions are automatically logged to `chat-log.json`:

```json
[
  {
    "timestamp": "2025-10-20T10:30:45.123456",
    "user": "Connect me with 5 Software Engineers at Google",
    "assistant": null,
    "tool_calls": [
      {
        "tool": "find_and_connect_to_professionals",
        "args": {
          "role": "Software Engineer",
          "company": "Google",
          "num_connections": 5
        },
        "result": "✅ Successfully connected with 5 engineers..."
      }
    ]
  }
]
```

## Tracking Profiles

All contacted profiles are saved to `contacted_profiles.json`:

```json
{
  "contacted": ["profile_id_1", "profile_id_2"],
  "history": [
    {
      "profile_id": "profile_id_1",
      "name": "John Smith",
      "headline": "Software Engineer at Google",
      "company": "Google",
      "location": "Mountain View, CA",
      "message_sent": "Hey John, I'd like to connect...",
      "timestamp": "2025-10-20T10:30:45.123456"
    }
  ]
}
```

## Troubleshooting

### Issue: "No LinkedIn account found"
**Solution**: Make sure you've connected your LinkedIn account to Unipile first. Check your Unipile dashboard.

### Issue: "OPENAI_API_KEY not set"
**Solution**: Add your OpenAI API key to the `.env` file.

### Issue: "UNIPILE_API_KEY or UNIPILE_DSN not set"
**Solution**: Add your Unipile credentials to the `.env` file.

### Issue: No results found for search
**Solution**: Try broadening your search criteria (remove location, company, or adjust the role keywords).

## Comparison with JavaScript Version

| Feature | JS (index.js) | Python (index.py) |
|---------|---------------|-------------------|
| Framework | Node.js | Python 3.8+ |
| OpenAI SDK | openai npm | openai python |
| File I/O | fs module | os/pathlib |
| Tool System | Array of functions | Class-based |
| LinkedIn API | Via linkedin_automation.py | Via linkedin_tool.py |
| Logging | JSON file | JSON file |

## Migration Notes

The Python agent (`index.py`) is a complete rewrite of the JavaScript agent (`agent-tutorial/index.js`) tailored for the LinkedIn automation use case:

1. **Tool Management**: Converted from generic file tools to LinkedIn-specific tools
2. **State Management**: Uses class attributes instead of closures
3. **API Integration**: Works directly with `linkedin_tool.py` instead of Twitter/Bluesky APIs
4. **Conversation Flow**: Streamlined for LinkedIn use case

## Next Steps

To enhance the agent further, you could:

1. Add support for more LinkedIn search filters (industry, seniority level, etc.)
2. Implement smart message templates based on profile data
3. Add rate limiting and delay configuration
4. Create batch operation scheduling
5. Add analytics dashboard for connection success rates

## Support

For issues or questions:
1. Check the `.env` file setup
2. Review `chat-log.json` for tool call details
3. Check `contacted_profiles.json` for tracked profiles
4. Verify Unipile credentials and account setup
