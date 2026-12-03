import os, subprocess, glob
from dotenv import load_dotenv
from anthropic import Anthropic


TOOLS = [              # this is the list of tool definitions available to the model through the harness.
    {
        "name": "run_command",
        "description": "Run a shell command",
        "input_schema": {
            "type": "object",
            "properties": {
                "command": {
                    "type": "string"
                }
            },
            "required": ["command"] # a "command" property is required to be provided by the model, it is the command found in the tool block and executed by the harness.
        }
    },
    {
        "name": "read_file",
        "description": "Read a file",
        "input_schema": {
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string"
                }
            },
            "required": ["file_path"] # a "file_path" property is required to be provided by the model, it is the file path found in the tool block and read by the harness.
        }
    },
    {
        "name": "write_file",
        "description": "Write to a file",
        "input_schema": {
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                },
                "content": {
                    "type": "string"
                }
            },
            "required": ["file_path", "content"] # a "file_path" property is required to be provided by the model, it is the file path found in the tool block and read by the harness.
        }
    },
    {
        "name": "edit_file",
        "description": "Edit a file",
        "input_schema": {
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                },
                "old_content": {
                    "type": "string"
                },
                "new_content": {
                    "type": "string"
                }
            },
            "required": ["file_path", "old_content", "new_content"] # a "file_path" property is required to be provided by the model, it is the file path found in the tool block and read by the harness.
        }
    },
    {
        "name": "glob_pattern",
        "description": "Search for files matching a glob pattern",
        "input_schema": {
            "type": "object",
            "properties": {
                "pattern": {
                    "type": "string",
                },
            },
            "required": ["pattern"] # a "pattern" property is required to be provided by the model, it is the glob pattern found in the tool block and searched by the harness.
        }
    },
]



def run_command(command):     # the harness's implementation of the "bash" tool. The model never sees this function: it only sees the TOOLS schema, and when it emits a tool_use named "bash", the harness calls this function and sends the output back as a tool_result.

    try: 
        result = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=30)
        out = (result.stdout + result.stderr).strip()   # the output combines the standard output and standard error, 
                                                        # so it informs the model in case of error(s) and the model can analyze it and request fix(es) to those errors.
        return out if out else "(no output)"            

    except subprocess.TimeoutExpired:
        return "Error: Timeout (30s)"

def read_file(file_path):
    try:
        with open(file_path, "r") as file:
            return file.read()
    except OSError as e:                              # missing file, a folder, no permission: tell the model, don't crash.
        return f"Error: {e}"

def write_file(file_path, content):              # whole-file tool: creates the file, or replaces everything in it.
    with open(file_path, "w") as file:
        file.write(content)
    return f"Wrote {len(content)} chars to {file_path}"   # returned (not printed) so it can become the tool_result.

def edit_file(file_path, old_content, new_content):   # partial tool: swaps one exact piece of an existing file.
    with open(file_path, "r") as file:
        text = file.read()
    if old_content not in text:                       # nothing to replace: report it to the model instead of crashing.
        return f"Error: text not found in {file_path}"
    text = text.replace(old_content, new_content, 1)  # replace only the first occurrence.
    with open(file_path, "w") as file:
        file.write(text)
    return f"Edited {file_path}"

def glob_pattern(pattern):
    matches = glob.glob(pattern, recursive=True)      # recursive=True makes "**" match any depth (without it, "**" acts like "*").
    return "\n".join(matches[:100]) or "(no matches)"  # a tool_result must be text, not a Python list; cap at 100 lines.


TOOL_FUNCTION_MAPPING = {
    "run_command": run_command,
    "read_file": read_file,
    "write_file": write_file,
    "edit_file": edit_file,
    "glob_pattern": glob_pattern,
}



def agent_loop(message_history, client, model, system = ""):    # the agent_loop function is the core of the agent, it sends the whole conversation history to the model, 
                                                                # this function also loops over the model response blocks and appends their results, including those from tools calls (if any).

    while True:   # this loop queries the model and appends its responses to the conversation history (messages).

        response = client.messages.create(               # this is the call to the model with all required parameters (including the available tools), message history and system prompt.
            model = model,
            max_tokens = 1000,
            tools = TOOLS,
            messages = message_history,
            system = system,
        )

        message_history.append(                                # this appends the model response to the conversation history (messages). It is required to be appended with assistant role, and to append the full response content (all the blocks in the response).
            {
                "role": "assistant",
                "content": response.content,
            }
        )

        if response.stop_reason != "tool_use":          # if the response stop_reason is not tool_use (for example, end_turn), the loop ends.
            return
        
        else:                                           # the else block iterates over the tool_use blocks and appends the results to the conversation history (messages).
                                                        # it is important to know that when a model ask the harness for tool(s) execution(s), the resulting output(s) must be appended as well (matched by the same id),
                                                        # only then the model can be called again without failing the loop.               

            results = []                                # this list is used to store the results of the tool calls.

            for block in response.content:              # this loops over the blocks in the response.

                if block.type == "tool_use":            # this checks if the block is a tool_use block.

                    
                    tool_function = TOOL_FUNCTION_MAPPING.get(block.name)

                    try:                                            # every tool_use must get a tool_result, even when the tool fails.
                        if tool_function is None:
                            output = f"Error: unknown tool {block.name}"
                        else:
                            output = tool_function(**block.input)
                    except Exception as e:
                        output = f"Error: {type(e).__name__}: {e}"
                    
                    print(block.name, block.input, "\n")         # this runs the command and returns the output.

                    results.append({                                # this appends the result to the results list.
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": output,
                        })

            message_history.append({                           # this appends the results to the conversation history (messages) with the user role, it is required to be appended with user role, and to append the full results content (all the blocks in the results),
                                                        # in short, this is the full answer of the harness to the model's request for tool(s) execution(s).
                "role": "user",
                "content": results,
            })



if __name__ == "__main__":                      # the main function that runs the agent loop harness.
    
    load_dotenv()                               # this function loads the environment variables from the .env file. 
    
    model = os.environ.get("MODEL_ID")          # this gets the model ID from the environment variables at .env file.

    client = Anthropic()                        # this creates a client object that is used to interact with the Anthropic API (Anthropic SDK).

    system = "Give a short and concise answer to the user's query."    # this is the system prompt that is used to guide and enforce the agent's behavior.

    message_history = []                               # the conversation history (the model's context): every user, assistant and tool_result message, resent on every call. It lives only in RAM and is lost on exit.


    while True:                                 # this is the main loop that runs the agent, takes user input and appends it to the conversation history (messages), also calls the agent loop and prints the output (last message in the conversation history).

        query = input("\nEnter a query: ")      # takes the user input.

        if query.lower() == "exit" or query.lower() == "quit" or query.lower() == "q":   # this is the exit mechanism, if the user types exit, quit, or q, the loop and the whole program ends.
            break

        else:                                   # the else block appends the user query to the conversation history, calls the agent loop, and prints the output (last message in the conversation history).
            message_history.append(                    # this appends the user query to the conversation history.
                {
                    "role": "user",
                    "content": query
                }
            )

            agent_loop(message_history, client, model, system)      # this function is the core of the agent, it sends the whole conversation history to the model.

            blocks = message_history[-1]["content"]                 # this gets the last message in the conversation history (the assistant's response).

            for block in blocks:                             # this loops over the blocks in the last message.
                if getattr(block, "type", None) == "text":   # this checks if the block is a text block.
                    print(block.text)                        # this prints the text block.