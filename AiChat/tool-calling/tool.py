from datetime import datetime
from anthropic.types import ToolParam
from anthropic import Anthropic
import sys
from pathlib import Path
from dotenv import load_dotenv
from anthropic.types import Message
import json

# Make the parent AiChat directory importable (execute_query, config live there)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import config
load_dotenv()

client = Anthropic()

messages = []

def add_user_message(message):
    messages.append({
        'role': 'user',
        'content': message.content if isinstance(message, Message) else message
    })

    return messages

def add_assistant_message(message):
    messages.append({
        'role': 'assistant',
        'content': message.content if isinstance(message, Message) else message
    })

    return messages


def get_current_datetime(date_format="%Y-%m-%d %H:%M:%S"):
    if not date_format:
        raise ValueError("format can't be empty")
    return datetime.now().strftime(date_format)

get_Current_datetime_schema = ToolParam({
  "name": "get_current_datetime",
  "description": "Returns the current date and time as a formatted string, using the clock of the machine running the tool. Use this whenever the answer depends on the current date or time, such as 'what day is it', 'how long until X', or timestamping something, because you have no clock of your own. It takes no information from the user's request other than an optional output format. The time is the server's local time and carries no timezone information, so don't present it as the user's local time unless you know the two match. If no format is given, the result looks like '2026-11-25 09:08:00'. This tool only reads the clock. It cannot convert timezones, do date arithmetic, or look up past or future dates.",
  "input_schema": {
    "type": "object",
    "properties": {
      "date_format": {
        "type": "string",
        "description": "Optional. A Python strftime format string that controls how the date and time are rendered. Common codes: %Y (4-digit year), %m (month 01-12), %d (day 01-31), %H (hour 00-23), %M (minute), %S (second), %A (weekday name), %B (month name). Example: '%A, %B %d, %Y' returns 'Wednesday, November 25, 2026'. Must not be an empty string. Defaults to '%Y-%m-%d %H:%M:%S' when omitted.",
        "default": "%Y-%m-%d %H:%M:%S",
        "minLength": 1
      }
    },
    "required": []
  }
})

def call_claude(message, tools=None): 
    param = {
        "model": config.model,
        "max_tokens": config.max_tokens,
        "messages": message
    }

    if tools:
        param['tools'] = tools

    response = client.messages.create(**param)
    return response

def run_tool(tool_name, tool_input):
    if tool_name == 'get_current_datetime':
        return get_current_datetime(**tool_input)

def run_tools(message):
    tools_requests = [block for block in message.content if block.type =='tool_use']
    tools_response = []

    for tool in tools_requests:
        print(f"calling tool {tool.name}")
        try:
            output = run_tool(tool.name, tool.input)

            tool_response = {"tool_use_id": tool.id,
                             'type':'tool_result',
                             'content':json.dumps(output),
                             'is_error': False
                            }
        except Exception as e:
            print(f"error in tool calling {e}")
            tool_response = {"tool_use_id": tool.id,
                             'type':'tool_result',
                             'content':f'Error {e}',
                             'is_error': True
                            }
            
        tools_response.append(tool_response)
    return tools_response

def test(input):
    message = add_user_message(input)
    tools = [get_Current_datetime_schema]

    while True:
        print(f"calling claude with input {input}")
        response = call_claude(message, tools)
        print(f"get response from claude")

        if response.stop_reason != 'tool_use':
            break

        add_assistant_message(response)
        print(f'calling tools')
        tool_response = run_tools(response)
        print(f'tool call is successful')
        add_user_message(tool_response)

    print(f"final response: {response.content[0].text}")

input = "What is the exact time, formatted as HH:MM:SS?"
test(input)
