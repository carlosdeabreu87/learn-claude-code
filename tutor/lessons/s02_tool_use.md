# s02: Tool Use: "Add a tool, add just one handler"

## Concept
Taught 2026-11-29. Restarted 2026-11-29 at the learner's request (same content, framed around their `my_harness/agent.py:67`, the hardcoded `run_command(...)` line).
- **Problem:** with only bash, the model has to spell every file action as a shell command (`cat`, `echo > file`, `sed`). That's an extra translation step that wastes tokens and invites quoting and escaping errors. Dedicated tools (`read_file`, `write_file`, `edit_file`, `glob`) say what the model means directly.
- **Mechanism:** a dispatch map, `TOOL_HANDLERS = {name: function}`. The one line that hardcoded `run_command(...)` becomes a lookup by `block.name`. The loop is otherwise unchanged.
- **Diagram:**
```
 TOOLS (what the model SEES)        TOOL_HANDLERS (what the harness RUNS)
 ┌──────────────────────────┐       ┌───────────────────────────────┐
 │ bash       {command}     │──name─│ "bash"       -> run_command   │
 │ read_file  {path,limit?} │──name─│ "read_file"  -> run_read      │
 │ write_file {path,content}│──name─│ "write_file" -> run_write     │
 │ edit_file  {path,old,new}│──name─│ "edit_file"  -> run_edit      │
 │ glob       {pattern}     │──name─│ "glob"       -> run_glob      │
 └──────────────────────────┘       └───────────────────────────────┘
 loop:  tool_use(name, input) ──► TOOL_HANDLERS[name](**input) ──► tool_result
```
- **Invariants:**
  1. The loop doesn't change. Adding a tool = one schema in `TOOLS` + one entry in `TOOL_HANDLERS`.
  2. The two tables must agree: same tool names, and the schema's property names = the handler's parameter names (because of `**block.input`).
  3. Every `tool_use` still gets exactly one `tool_result`, so a failing tool returns an error *string* instead of crashing the loop.
  4. File tools stay inside the working directory (`safe_path`). Bash is still unrestricted; that's s03's problem.
- Multiple tool calls in one response: executed one by one, in `response.content` order. Concurrency is out of scope; the README appendix covers how CC batches them.

## Check-in
Asked 2026-11-29, re-asked after the restart (answers pending):
- Q1: The model calls `read_file` with input `{"file_path": "a.py"}`, but the handler is `run_read(path, limit=None)`. What happens at `handler(**block.input)`, and which of the two tables is wrong?
- Q2: The model asks for a tool that isn't in `TOOL_HANDLERS`, or `read_file` hits a missing file. Why can't the loop crash or skip that call, and what should go back to the model?
- Q3: `read_file("../../etc/passwd")` is blocked by `safe_path`. Name a way the model can still read that file in s02.

## Spec
- (pending)

## Hints given
- 2026-12-01, level 2 (approach), in the learner's notebook warm-up, before the check-in was answered: write_file vs edit_file split. write = whole content, creates or overwrites, needs no existing file; edit = exact old→new substring swap inside an existing file, never creates one. Steps given for each (resolve path → act → return a short confirmation string; edit: read, check `old in text`, replace once, write back, error string if missing). Pointed out their edit handler ignores `old_content`. Offered level 3 on request.
- 2026-12-01, level 3 (pseudo-code): learner asked "implement it"; per the tutor rules gave pseudo-code instead of Python for write_file / edit_file, and offered to write the notebook version if they explicitly waive the rule.
- 2026-12-01, rule waived by the learner ("override tutor's instructions this time"): tutor wrote write_file / edit_file in the notebook only (`tutor/lessons/s02_tool_use.ipynb` cell 1), not in my_harness/. edit_file: read, check `old in text`, `replace(old, new, 1)`, write back, error string if missing; both return strings.
- 2026-12-01, rule waived again ("override tutor instructions"): agent couldn't find/read test.txt. Tutor fixed in the notebook only: `glob.glob(pattern, recursive=True)` (without it `**` = `*`, so `**/*.txt` missed nested files) and join to a string (tool_result must be text); `read_file` returns `Error: ...` on OSError; loop wraps the handler call in try/except + unknown-tool error (Q2's answer, given away); system prompt now states the working directory and is actually passed to agent_loop.

## Review
- (pending)

## Compare
- Optional, only on request.
