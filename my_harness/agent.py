import os, subprocess
from dotenv import load_dotenv
from anthropic import Anthropic

TOOLS = [              # this the list of tools definitions available to the model through the harness.
    {
        "name": "bash",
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
    }
]

def run_command(command):     # this is an auxiliary function available to the model through the harness as a tool, it runs a shell command and returns the output.

    try: 
        result = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=30)
        out = (result.stdout + result.stderr).strip()   # the output combines the standard output and standard error, 
                                                        # so it informs the model in case of error(s) and the model can analyze it and request fix(es) to those errors.
        return out if out else "(no output)"            

    except subprocess.TimeoutExpired:
        return "Error: Timeout (30s)"



def agent_loop(messages, client, model, system = ""):    # the agent_loop function is the core of the agent, it takes the user query and response history in memory and hands it over to the model, 
                                                         # this function also loops over the model response blocks and appends their results, including those from tools calls (if any).

    while True:   # this is the loop queries the model and appends its reponses to memory (messages).

        response = client.messages.create(               # this is the call to the model with all required parameters (including the available tools), message history and system prompt.
            model = model,
            max_tokens = 1000,
            tools = TOOLS,
            messages = messages,
            system = system,
        )

        messages.append(                                # this appends the model response to memory (messages). It is required to be appended with assistant role, and to append the full response content (all the blocks in the response).
            {
                "role": "assistant",
                "content": response.content,
            }
        )

        if response.stop_reason != "tool_use":          # if the response stop_reason is not tool_use (for example, end_turn), the loop ends.
            return
        
        else:                                           # the else block iterates over the tool_use blocks and appends the results to memory (messages).
                                                        # it is important to know that when a model ask the harness for tool(s) execution(s), the resulting output(s) must be appended as well (matched by the same id),
                                                        # only then the model can be called again without failing the loop.               

            results = []                                # this list is used to store the results of the tool calls.

            for block in response.content:              # this loops over the blocks in the response.

                if block.type == "tool_use":            # this checks if the block is a tool_use block.

                    output = run_command(block.input["command"])    # this runs the command and returns the output.

                    results.append({                                # this appends the result to the results list.
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": output,
                        })

            messages.append({                           # this appends the results to memory (messages) with the user role, it is required to be appended with user role, and to append the full results content (all the blocks in the results),
                                                        # in short, this the full answer of the harness to the model's request for tool(s) execution(s).
                "role": "user",
                "content": results,
            })



if __name__ == "__main__":                      # the main function that runs the agent loop harness.
    
    load_dotenv()                               # this function loads the environment variables from the .env file. 
    
    model = os.environ.get("MODEL_ID")          # currently using: claude-opus-5-5, this gets the model ID from the environment variables at .env file.

    client = Anthropic()                        # this creates a client object that is used to interact with the Anthropic API (Anthropic SDK).

    system = "Give a short and concise answer to the user's query."    # this is the system prompt that is used to guide and enforce the agent's behavior.

    messages = []                               # this list of messages will work as the agent's MEMORY, it is used to store the conversation history that works as context for the agent.


    while True:                                 # this is the main loop that runs the agent, takes user input and appends it to memory (messages), also calls the agent loop and prints the output (last message in memory).

        query = input("\nEnter a query: ")      # takes the user input.

        if query.lower() == "exit" or query.lower() == "quit" or query.lower() == "q":   # this is the exit mechanism, if the user types exit, quit, or q, the loop and the whole program ends.
            break

        else:                                   # the else block appends the user query to memory, calls the agent loop, and prints the output (last message in memory).
            messages.append(                    # this appends the user query to memory.
                {
                    "role": "user",
                    "content": query
                }
            )

            agent_loop(messages, client, model, system)      # this function is the core of the agent, it takes the user query and modelresponse(s) history in memory and hands it over to the model.

            blocks = messages[-1]["content"]                 # this gets the last message in memory (the assistant's response).

            for block in blocks:                             # this loops over the blocks in the last message.
                if getattr(block, "type", None) == "text":   # this checks if the block is a text block.
                    print(block.text)                        # this prints the text block.