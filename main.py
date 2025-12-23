from dotenv import load_dotenv
from google import genai
import requests
import json
import os

load_dotenv()

def run_command(cmd:str):
    result = os.system(cmd)
    return result

def write_file(data_str: str):
    """
    Expects a string in the format "filename|content"
    Example: "todo_app/index.html|<html>...</html>"
    """
    try:
        filename, content = data_str.split("|", 1)
        # Ensure the directory exists
        os.makedirs(os.path.dirname(filename), exist_ok=True)
        with open(filename, "w", encoding="utf-8") as f:
            f.write(content)
        return f"Successfully created {filename}"
    except Exception as e:
        return f"Error creating file: {str(e)}"


def get_wheather(city: str):
    url = f"https://wttr.in/{city.lower()}?format=%C+%t"
    try:
        response = requests.get(url)
        if response.status_code == 200:
            return response.text.strip()
        else:
            return "Error: Could not retrieve weather."
    except Exception as e:
        return f"Error: {str(e)}"

tools = {
    "get_weather": get_wheather,
    "get_wheather": get_wheather,
    "run_command":run_command,
    "write_file": write_file
}

# 2. The System Instruction (From your images)
SYSTEM_PROMPT = """
You're an expert AI Assistant in resolving user queries using chain of thought.
You work on START, PLAN and OUTPUT steps.
You need to first PLAN what needs to be done. The PLAN can be multiple steps.
Once you think enough PLAN has been done, finally you can give an OUTPUT.
You can also call a tool if required from the list of available tools.
for every tool call wait for the observe step which is the output from the called tool.


Rules:
- Strictly Follow the given JSON output format
- Only run one step at a time.
- The sequence of steps is START (where user gives an input), PLAN (That can be...

1. For planning/thinking: {"step": "PLAN", "content": "your reasoning here"}
2. For calling a tool: {"step": "TOOL", "tool": "tool_name", "input": "input_value"}
3. For the final answer: {"step": "OUTPUT", "content": "final answer"}

Available Tools : 
- get_wheather(city:str) Takes city name as an input and returns the wheather info about city.
- run_command(cmd:str) Takes a system windows command as string and executes the command and returns the output from that command
- write_file(data:str): Takes "filename|content" and writes the content to that file path.

Example:
START: What is the weather in Delhi?
{"step": "PLAN", "content": "User wants weather for Delhi."}
{"step": "PLAN", "content": "I need to check available tools."}
{"step": "PLAN", "content": "Great We have get_wheather tool available for thi s query."}
{"step": "PLAN", "content": "I need to call get_wheather tool for delhi as input for city."}
{"step": "TOOL", "tool": "get_weather", "input": "delhi"}
{"step": "OBSERVE", "tool": "get_weather", "output": "The Temperature of delhi is cloudy with 20 C"}
{"step": "PLAN", "content": "I got the wheather information about the delhi."}

{"step": "OUTPUT", "content": "The weather in Delhi is 20°C with some cloudy sky."} 

"""


client = genai.Client()

chat = client.chats.create(
    model="gemini-2.5-flash-lite",
    config={
        "system_instruction": SYSTEM_PROMPT,
        "temperature": 0
    }
)

def run_agent():
    user_prompt = input("START: ")
    current_message = user_prompt
    i =   1
    while True:
       
        response = chat.send_message(current_message)
        response_text = response.text.strip()
        
     
        print(f"{i}th  {response_text}")
        i+=1
      
        if '"step": "OUTPUT"' in response_text:
            break

        if '"step": "TOOL"' in response_text:
            try:
                lines = response_text.splitlines()
                json_line = [l for l in lines if '{"step": "TOOL"' in l][0]
                data = json.loads(json_line)
                
                tool_name = data.get("tool")
                city_input = data.get("input")

                if tool_name in tools:
                    result = tools[tool_name](city_input)
                    current_message = f'{{"step": "OBSERVE", "tool": "{tool_name}", "output": "{result}"}}'
                    print(f"--- SYSTEM OBSERVED: {result} ---")
                else:
                    current_message = "Error: Tool not recognized."
            except Exception as e:
                current_message = f"Error parsing tool call: {str(e)}"
        else:
            current_message = "Continue to the next step."



run_agent()