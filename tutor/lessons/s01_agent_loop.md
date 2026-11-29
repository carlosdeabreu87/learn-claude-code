# s01: The Agent Loop: "One loop & Bash is all you need"

## Concept
The model can't act on its own. Each response is a list of content blocks, either `text` or `tool_use` (a request such as "run `ls` for me"), plus a `stop_reason`:
- `"tool_use"`: the model is waiting for tool results.
- `"end_turn"`: the model is finished.

The harness runs what the model asks for and reports back:

```
messages ──> model ──> response
   ▲                     │ append as {"role":"assistant"}
   │          stop_reason == "tool_use"? ── no ──> return
   │                     │ yes
   └── append {"role":"user", content:[tool_result...]} <── run each tool_use
```

_Restarted on learner's request (2026-11-25), with the problem framing, a worked message timeline, and the production note added._

**Problem:** without a loop, *you* are the middle layer: the model prints a command, you run it, paste the output back, repeat. The loop automates the human in the middle.

Worked timeline for "how many .py files are here?":
```
[0] user       "how many .py files are here?"
[1] assistant  [text "Let me check", tool_use id=A bash{"command":"ls *.py | wc -l"}]   stop_reason=tool_use
[2] user       [tool_result tool_use_id=A content="3"]
[3] assistant  [text "There are 3 .py files."]                                          stop_reason=end_turn
```

Production note: Claude Code checks for `tool_use` *blocks* rather than trusting `stop_reason`, because with streaming the stop reason can arrive after the blocks. Same idea, sturdier signal.

**The model decides when to stop. Your code never decides that.** There's no planner or router. The `while` loop is the agent, and every later chapter adds things around this loop without changing it.

Protocol rules:
1. Tool results go back as a **user** message. Each `tool_result` carries the `tool_use_id` of the request it answers.
2. N `tool_use` blocks in one reply → all N results go back together in **one** user message.

### Warm-up (added on the second restart)
In a Python REPL, the learner is the loop: make one `messages.create` call with the bash tool, inspect `content` and `stop_reason`, run the command by hand, and send back a `tool_result`. Observe the second response.

Warm-up log (2026-11-25, learner's notebook `tutor/lessons/s01_python_REPL.ipynb`; asked to move it to `my_harness/scratch/`):
- They rebuilt the assistant turn by hand without `name` and with `input` as the command string, not the dict, so the API returned a 400: `messages.1.content.0.tool_use.name: Field required`. Explained that the assistant turn must be echoed back exactly, and the easiest way is `"content": response.content`.
- The second call passes `tools=tools`, but they defined `TOOLS`.
- They hadn't yet appended the `tool_result` user message. Told them they would hit that error next, and that it answers check-in Q1.
- **Warm-up completed** (20:45). They echoed `response.content` back as the assistant turn, ran the command with `subprocess.run`, sent the `tool_result`, and got `end_turn` with the answer. They also tried "capital of France?", got `end_turn` with no tool call, and saw that the model decides whether to use a tool at all.
- Feedback given:
  - The second response began with a `ThinkingBlock` before the `TextBlock`, so indexing `content[0]` or `content[1]` breaks. Loop over the blocks and filter by `type`.
  - They captured only `.stdout`, so stderr is lost. That's Q3.
  - They skipped the experiment of calling again without the `tool_result` (Q1).

## Check-in
1. What would the API do if you sent the next request without a `tool_result` for a `tool_use` it made, and why?
2. The model has no memory between calls. So where does its "memory" of the last 5 tool runs actually live?
3. `run_bash` returns `stdout + stderr`. Why give the model stderr instead of hiding errors from it?

_Answers:_
- Q1, learner: "it returns an error saying that there is a tool_use request without a corresponding tool_result." That's correct for the *what*. Added the *why*: the API requires every `tool_use` to be answered by a `tool_result` in the very next user message, so the history stays consistent. Without the result, the model would be continuing from an action whose outcome it never saw. Flagged that this pairing rule comes back in s08 (compaction must not split a pair) and in s11 (recovering from errors).
- Q2, learner: the harness appends the model's full `response.content` and the tool results to `messages`, and the model rereads that list on each call. Correct. Added: the list lives in the harness's process, not on the server. It's resent in full every call, so cost and length grow each turn (which motivates s08 compaction). The harness fully controls what the model "remembers" (s09 memory, s10 prompt assembly).
- Q3, learner: stderr carries the error message, so the model can see what failed and ask for actions to fix it. Correct. Added: without stderr, a failed command often looks like empty output, so the model may assume it succeeded or retry blindly. Errors are information, and self-correction depends on seeing them (comes back in s11).
- Check-in complete. Moved to step 4 (Build).

## Spec
File: `my_harness/agent.py`. Tests: `tutor/tests/test_s01_agent_loop.py` (10 tests; `test_repl_keeps_one_history_across_turns` added 2026-11-27 at the learner's request).
- `TOOLS`: a list with one tool, `bash`. Its `input_schema` is an object with a required string `command`.
- `run_command(command: str) -> str` (renamed from `run_bash` at the learner's choice, 2026-11-27): runs in a shell and returns stdout + stderr, stripped.
  - No output → `"(no output)"`.
  - Timeout → a string starting with `"Error"`.
- `agent_loop(messages, client, model, system="")`: changes `messages` in place and returns `None`.
  - Calls `client.messages.create(model=, system=, messages=, tools=TOOLS, max_tokens=)`.
  - The client is passed in, so the tests can inject the fake.
- REPL under `if __name__ == "__main__":`: `load_dotenv()`, a real `Anthropic()` client (created only here), one `history` across turns, prints the final text.

Docs: https://docs.claude.com/en/docs/agents-and-tools/tool-use/overview

Live task: `python -m my_harness.agent`, then ask: "how many .py files are in s01_agent_loop, and what's the biggest?"

## Hints given
- (none)
- 2026-11-27, test run on request (not a hint): collection fails because `run_bash` is missing (the function is named `run_command`). With an in-memory alias, 4 passed and 5 failed: no `(no output)` case; `MODEL` global used instead of the `model` param; tool result sent as a plain string instead of `tool_result` blocks, one user message per tool; `return` inside the while loop ends it after one turn.
- 2026-11-27, level 2 (approach), empty-output test: `if result` tests the always-truthy `CompletedProcess`. Strip first, keep the text in a variable, then choose between that text and `"(no output)"` based on whether the text is empty.
- 2026-11-27, level 2 (approach), tool-result test: (a) delete the `return messages` at the end of the while body so the loop runs again; (b) instead of appending the raw output string, build a `tool_result` dict (type, tool_use_id = block.id, content = output) per tool call, collect them in a list, and append one user message with that list after the for loop.
- 2026-11-27, live run of "in which folder am I?": API 400 `messages.2.content.0.type: Field required`. Same bug as the 2 failing tests: the results list holds `{role, content}` message dicts instead of `tool_result` blocks. Fix explained: swap the `role` key for `type: "tool_result"` + `tool_use_id: block.id`.
- 2026-11-27, follow-up: learner wrote `"type": "tool_use"` instead of `"tool_result"`; API 400 `messages.2.content.0.tool_use.id: Field required`. Explained the difference: tool_use = model's request (assistant), tool_result = harness's answer (user).
- 2026-11-27, live crash: `AttributeError: 'ThinkingBlock' object has no attribute 'text'` from `content[0].text` (warm-up lesson 1). Approach given: loop over the blocks and print `.text` only where `.type == "text"`. Also pointed out: history is reset each turn ("what files are in it?" only worked because the model reran pwd), and the run used miniconda python instead of `.venv/bin/python`.
- 2026-11-27, level 3 (pseudo-code) on request for code: REPL with one history created before the loop, append the user turn, call agent_loop, print the text blocks of the last message by `.type`. No Python given (tutor rule).
- 2026-11-27, level 2: learner asked how to filter thinking blocks *from the messages list*. Corrected: never remove them from history (the API needs them back unchanged, especially during tool use); filter only when displaying: keep the blocks of the last message whose `.type == "text"`, then print their `.text`.
- 2026-11-27, added test `test_repl_keeps_one_history_across_turns` on request. It runs the `__main__` block via `runpy` with a fake `Anthropic`, a no-op `load_dotenv` and scripted `input` (two questions, then `q`). It checks that the second model call sees `[user, assistant, user]` and that both answers are printed. Failed for the right reason: `['user'] != ['user', 'assistant', 'user']`.

## Review
2026-11-28, on commit `53431ac` (pushed). 10/10 pass, compiles cleanly. No correctness bugs in the loop: assistant turn appended whole, exits on any stop_reason other than tool_use, one user message with every tool_result matched by id, blocks read by `.type`.
- Edge 1 (REPL crash): pressing Enter on an empty query sends `content: ""`. The API rejects empty user content (400), and the uncaught exception kills the REPL.
- Edge 2: Ctrl-D / Ctrl-C at the prompt prints a traceback (EOFError / KeyboardInterrupt) instead of exiting cleanly.
- Edge 3: `max_tokens=1000` is tight, and thinking counts toward it. If a response is cut off, stop_reason is `max_tokens`, the loop exits silently and the REPL prints partial text or nothing.
- Comment fixes: l.21 the model never sees `run_command`, only the `TOOLS` schema named "bash"; the harness maps the call to the function. l.93 `messages` is the conversation history/context and is lost on exit, while "memory" in this course means s09's persistent memory. l.87 "currently using claude-opus-5-5" will go stale (it comes from .env). Typos at l.5/l.37.
- Style nits: `else` after `return`/`break` is redundant; `query.lower() in (...)`; `getattr(block, "type", None)` can be `block.type` since SDK blocks always have one.
- Design differences discussed (concept only): the reference blocks a few dangerous commands, truncates huge outputs, sets a much larger max_tokens, names the cwd in a system prompt that pushes the model to act, prints a short preview of each tool output, and treats an empty query as quit.
- 2026-11-28, re-review of the comment fixes (uncommitted): l.21 and l.93 are now correct and l.87 is fixed. Replacing memory → "in the conversation history" everywhere left grammar slips ("to in the" at l.37/57/75/96/103/104, "in in the" at l.96/103/111). Still open: "takes the user query" at l.34/111, typos at l.5/l.37/l.76. 10/10 pass.
- 2026-11-28: **at the learner's explicit request (a one-time override of the no-edit rule)**, the tutor applied these wording fixes to `my_harness/agent.py` itself: comments only, no code changed. 10/10 pass. Review closed.

## Compare
- Skipped at the learner's request (2026-11-29): they compared against `s01_agent_loop/code.py` several times during the build. The design differences are recorded under Review.
