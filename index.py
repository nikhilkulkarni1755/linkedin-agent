#!/usr/bin/env python3
"""
LinkedIn Agent - Python version of the Node.js agent
Uses OpenAI's function calling to manage LinkedIn connection tasks
"""

import os
import sys
import json
import logging
from datetime import datetime
from typing import Any
from dotenv import load_dotenv
from openai import OpenAI

from linkedin_tool import find_and_connect_to_professionals
from analytics_tool import count_successful_connection_requests, get_weekly_connection_statistics
from connection_status_checker import check_linkedin_connection_progress

# Load environment variables
load_dotenv()

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize OpenAI client
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# Chat log file
CHAT_LOG_FILE = "chat-log.json"


class Agent:
    """
    AI Agent for LinkedIn automation using OpenAI function calling
    """

    def __init__(self, model: str = "gpt-4"):
        """
        Initialize the agent

        Args:
            model: OpenAI model to use (default: gpt-4)
        """
        self.model = model
        self.conversation = []
        self.tools = self._define_tools()
        self.tool_functions = {
            "find_and_connect_to_professionals": find_and_connect_to_professionals,
            "count_successful_connection_requests": count_successful_connection_requests,
            "get_weekly_connection_statistics": get_weekly_connection_statistics,
            "check_linkedin_connection_progress": check_linkedin_connection_progress
        }

    def _define_tools(self) -> list:
        """Define available tools for the agent"""
        return [
            {
                "type": "function",
                "function": {
                    "name": "find_and_connect_to_professionals",
                    "description": "Find and connect with LinkedIn professionals based on role, location, company, and other criteria. Can connect with multiple people in one call.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "role": {
                                "type": "string",
                                "description": "Job role or title to search for (e.g., 'Software Engineer', 'Technical Recruiter', 'AI Engineer', 'DevOps Engineer')"
                            },
                            "company": {
                                "type": "string",
                                "description": "Optional: Company name to filter by (e.g., 'Google', 'Datadog', 'Meta')"
                            },
                            "city": {
                                "type": "string",
                                "description": "Optional: City to filter by (e.g., 'San Francisco', 'New York', 'Chicago')"
                            },
                            "country": {
                                "type": "string",
                                "description": "Optional: Country to filter by (e.g., 'United States', 'Canada', 'United Kingdom')"
                            },
                            "personalized_message": {
                                "type": "string",
                                "description": "Custom personalized message to send with the connection request. Use {first_name} as a placeholder for the recipient's first name. If not provided, connection will be sent without a message."
                            },
                            "exclude_university": {
                                "type": "boolean",
                                "description": "Whether to exclude university-related profiles (default: true)",
                                "default": True
                            },
                            "num_connections": {
                                "type": "integer",
                                "description": "Number of professionals to connect with (default: 1)",
                                "default": 1
                            }
                        },
                        "required": ["role"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "count_successful_connection_requests",
                    "description": "Count successful connection requests sent on a specific date. Shows breakdown of successful requests (with messages) vs total requests. Useful for tracking daily outreach metrics and staying within rate limits.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "date": {
                                "type": "string",
                                "description": "Target date in YYYY-MM-DD format. If not provided, uses today's date."
                            }
                        }
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_weekly_connection_statistics",
                    "description": "Get connection request statistics for the last 7 days. Shows daily breakdown with success rates and weekly totals.",
                    "parameters": {
                        "type": "object",
                        "properties": {}
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "check_linkedin_connection_progress",
                    "description": "Check and update the progress of LinkedIn connection requests. Verifies which contacted profiles have actually accepted the connection request and updates their status. Should be run daily to track connection success rate.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "show_insights": {
                                "type": "boolean",
                                "description": "Whether to show detailed insights about connection progress (default: true)",
                                "default": True
                            }
                        }
                    }
                }
            }
        ]

    def _log_to_file(self, log_entry: dict) -> None:
        """
        Save conversation to log file

        Args:
            log_entry: Dictionary containing the log entry
        """
        log_data = []
        if os.path.exists(CHAT_LOG_FILE):
            try:
                with open(CHAT_LOG_FILE, 'r') as f:
                    log_data = json.load(f)
            except json.JSONDecodeError:
                logger.warning("Could not parse existing log file. Overwriting.")

        log_data.append(log_entry)

        with open(CHAT_LOG_FILE, 'w') as f:
            json.dump(log_data, f, indent=2)

    def _print_colored(self, text: str, color: str = "default", end: str = "\n") -> None:
        """
        Print colored text to console

        Args:
            text: Text to print
            color: Color name ('blue', 'cyan', 'yellow', 'green', 'red', 'gray', 'default')
            end: Line ending (default: newline)
        """
        colors = {
            "blue": "\x1b[94m",
            "cyan": "\x1b[96m",
            "yellow": "\x1b[93m",
            "green": "\x1b[92m",
            "red": "\x1b[91m",
            "gray": "\x1b[90m",
            "reset": "\x1b[0m"
        }

        color_code = colors.get(color, "")
        reset_code = colors["reset"]

        if color == "default":
            print(text, end=end)
        else:
            print(f"{color_code}{text}{reset_code}", end=end)

    def _execute_tool(self, tool_name: str, tool_input: dict) -> str:
        """
        Execute a tool function

        Args:
            tool_name: Name of the tool to execute
            tool_input: Input parameters for the tool

        Returns:
            Result of the tool execution as a string
        """
        if tool_name not in self.tool_functions:
            return f"Error: Unknown tool '{tool_name}'"

        try:
            # Execute the tool
            result = self.tool_functions[tool_name](**tool_input)
            return str(result)
        except Exception as e:
            return f"Error executing {tool_name}: {str(e)}"

    def _process_response(self, response: Any) -> bool:
        """
        Process response from OpenAI and handle tool calls

        Args:
            response: Response from OpenAI API

        Returns:
            True if processing should continue, False if conversation should end
        """
        message = response.choices[0].message

        # Check if there are tool calls
        if message.tool_calls:
            # Add assistant's tool calls to conversation
            self.conversation.append({
                "role": "assistant",
                "content": None,
                "tool_calls": [
                    {
                        "id": tool_call.id,
                        "type": "function",
                        "function": {
                            "name": tool_call.function.name,
                            "arguments": tool_call.function.arguments
                        }
                    }
                    for tool_call in message.tool_calls
                ]
            })

            # Log tool calls
            tool_logs = []

            # Process each tool call
            for tool_call in message.tool_calls:
                tool_name = tool_call.function.name
                tool_args = json.loads(tool_call.function.arguments)

                self._print_colored(f"Tool Call: {tool_name} with args: {json.dumps(tool_args)}", "cyan")

                # Execute the tool
                result = self._execute_tool(tool_name, tool_args)
                print(result)

                # Add tool result to conversation
                self.conversation.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": result
                })

                tool_logs.append({
                    "tool": tool_name,
                    "args": tool_args,
                    "result": result
                })

            # Log to file
            self._log_to_file({
                "timestamp": datetime.now().isoformat(),
                "user": self.conversation[-len(message.tool_calls)-1]["content"] if len(self.conversation) > len(message.tool_calls) else "tool_call",
                "assistant": None,
                "tool_calls": tool_logs
            })

            return True  # Continue processing

        else:
            # No tool calls, just a response message
            self.conversation.append(message)
            self._print_colored(f"Assistant: {message.content}", "yellow")

            # Log to file
            self._log_to_file({
                "timestamp": datetime.now().isoformat(),
                "user": self.conversation[-2]["content"] if len(self.conversation) >= 2 else "unknown",
                "assistant": message.content,
                "tool_calls": None
            })

            return False  # Stop processing

    def run(self) -> None:
        """
        Main agent loop - processes user input and manages conversation
        """
        self._print_colored("Chat with OpenAI (use 'ctrl-c' to quit)", "blue")
        self._print_colored("You: ", "blue", end="")
        sys.stdout.flush()

        try:
            while True:
                # Read user input
                try:
                    user_input = input()
                except EOFError:
                    break

                if not user_input.strip():
                    self._print_colored("You: ", "blue", end="")
                    sys.stdout.flush()
                    continue

                # Initialize conversation with system message if first message
                if not self.conversation:
                    self.conversation.append({
                        "role": "system",
                        "content": """You are a helpful LinkedIn automation assistant. Your job is to help users connect with professionals on LinkedIn based on their criteria and track their outreach metrics.

Available tools:
1. find_and_connect_to_professionals: Search and connect with professionals on LinkedIn
2. count_successful_connection_requests: Count successful connection requests for a specific date
3. get_weekly_connection_statistics: Get outreach statistics for the last 7 days

When the user asks you to connect with people, use the find_and_connect_to_professionals tool to do so.

Extract the search criteria from the user's request:
- role: The job title or role they're looking for
- company: The company (if specified)
- city: The city (if specified)
- country: The country (if specified)
- personalized_message: If the user provides a custom message, extract it exactly as written. The message can include {first_name} as a placeholder which will be replaced with the recipient's first name.
- exclude_university: Whether to exclude university recruiters (default: yes unless they say to include them)
- num_connections: How many people to connect with (default: 1, but if they say "multiple", "several", or "connect with X people", adjust accordingly)

When the user asks about connection statistics or how many requests they've sent, use the count_successful_connection_requests or get_weekly_connection_statistics tools.

IMPORTANT: If the user provides a personalized message in their request, pass it exactly to the personalized_message parameter. Do NOT modify or paraphrase their message.

Example user input: "Connect me with 3 recruiters at Google with this message: Hi {first_name}! I'm excited about roles at Google. My resume: [link]"
You should extract:
- role: "recruiter"
- company: "Google"
- num_connections: 3
- personalized_message: "Hi {first_name}! I'm excited about roles at Google. My resume: [link]"

Always confirm what you're about to do before executing the tool.
Stop once you've completed the requested task."""
                    })

                # Add user message
                self.conversation.append({
                    "role": "user",
                    "content": user_input
                })

                # Process with OpenAI (up to 5 steps)
                for step in range(5):
                    self._print_colored(f"Step {step + 1}/5", "gray")

                    try:
                        # Call OpenAI
                        response = client.chat.completions.create(
                            model=self.model,
                            messages=self.conversation,
                            tools=self.tools,
                            tool_choice="auto",
                            max_tokens=1024
                        )

                        # Process response
                        continue_processing = self._process_response(response)

                        if not continue_processing:
                            break  # Stop if no more tool calls

                    except Exception as e:
                        logger.error(f"Error calling OpenAI: {str(e)}")
                        self._print_colored(f"Error: {str(e)}", "red")
                        break

                # Prompt for next input
                self._print_colored("You: ", "blue", end="")
                sys.stdout.flush()

        except KeyboardInterrupt:
            self._print_colored("\n\nGoodbye!", "blue")
            sys.exit(0)


def main():
    """Main entry point"""
    agent = Agent(model="gpt-4")
    agent.run()


if __name__ == "__main__":
    main()
