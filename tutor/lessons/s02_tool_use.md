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
- (none)

## Review
- (pending)

## Compare
- Optional, only on request.
