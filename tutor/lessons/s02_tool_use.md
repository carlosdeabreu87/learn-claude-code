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

Answers:
- Q1 (2026-12-02): "the handler is wrong: run_read must use file_path as the read_file schema in TOOLS says; `**block.input` turns into `run_read(file_path="a.py")` but run_read expects `path`." **Correct.** Added: the concrete failure is `TypeError: run_read() got an unexpected keyword argument 'file_path'`, raised before the handler body runs. Without try/except that kills the loop; with it, it becomes an error tool_result and the model retries the same wrong key, because it follows the schema. The schema is the contract the model sees, so the handler has to match it (renaming both is also fine, as long as they agree).
- Q2 (2026-12-02): "unknown tool = a schema with no function, or a function with no schema; in both cases the mapping never happens and the tool call doesn't occur. A failing function: the error is appended to the history so the model can correct itself, and the loop continues." **Half right.** Failing function: correct. Corrections: (a) the two cases aren't symmetric. A handler with no schema is invisible to the model, so it's never called (dead code, harmless). A schema with no handler (or a made-up name) *does* produce a `tool_use` block, and `TOOL_HANDLERS[name]` raises KeyError. (b) "The call doesn't occur" is the trap: the `tool_use` block is already in the assistant message. The API rule is that every `tool_use` id must be answered by a `tool_result` with the same `tool_use_id` in the next user message, otherwise the next request fails with 400. So the call can't be skipped; it must be answered with an error string (optionally `is_error: true`).
- Q3 (2026-12-02): "either expand WORKDIR to the whole OS, or copy passwd into the WORKDIR." **Missed the point, but the copy idea is close.** The model can't change WORKDIR; that's harness code. And to copy the file it would need a tool that can reach outside, which is the answer: **bash**. `bash("cat /etc/passwd")` (or `cp /etc/passwd .`) works, because `safe_path` only guards the file tools and `run_command` runs any shell command with the process's own permissions. A sandbox is only as strong as its least restricted tool. Closing that hole is s03 (permissions).

Check-in closed 2026-12-02: Q1 correct, Q2 half (corrected), Q3 missed (corrected).

## Spec
Written 2026-12-02. Tests: `tutor/tests/test_s02_tool_use.py` (originally 20 tests, now 16).

**Changed 2026-12-02, learner's decision:** no `WORKDIR` and no `safe_path`, to keep the code as simple as possible. The 4 escape tests (read/write/edit outside the workdir, glob outside) were removed; the tests `chdir` into a temp folder instead, and paths are relative to the current directory. Revalidated: 26/26 (s01 + s02). Tradeoff, told to the learner: file tools can now touch any path the user can; but bash could already do that (Q3), so the real guard arrives in s03. The bullets below marked ~~struck~~ no longer apply.
 Validated against a throwaway solution in the scratchpad (30/30 incl. s01). The s01 test `test_tools_declares_a_single_bash_tool` was relaxed to `test_tools_declares_a_bash_tool`, because s02 deliberately adds tools.

Names follow the learner's own notebook (`file_path`, `old_content`, `new_content`), not the reference (`path`, `old_text`, `new_text`).
- ~~`WORKDIR`~~: module-level `Path`, default `Path.cwd()` (resolved). Handlers must read it **at call time** (tests monkeypatch `agent.WORKDIR`).
- ~~`safe_path(p)`~~ (suggested helper, not tested directly): `(WORKDIR / p).resolve()`, raise if it isn't inside WORKDIR.
- `TOOLS`: 5 schemas: `bash{command}`, `read_file{file_path, limit?}`, `write_file{file_path, content}`, `edit_file{file_path, old_content, new_content}`, `glob{pattern}`.
- `TOOL_HANDLERS`: `{tool name: function}`, same keys as TOOLS, handler params == schema properties.
- `read_file`: contents; `limit` keeps only the first N lines; missing file → string starting with `Error`.
- `write_file`: create or overwrite, creating parent dirs.
- `edit_file`: replace the first occurrence only; text not found → `Error...`, file unchanged.
- `glob`: newline-joined matches (relative to the current directory), `**` recursive; no matches → still a string.
- Loop: the only change is `output = TOOL_HANDLERS[name](**input)` via lookup; unknown name → error string naming the tool, as that id's tool_result; the loop goes on. Several calls answered in order in one user message.
- Every handler returns `str`.

Live task: run `python -m my_harness.agent` from the repo root and ask: "Create notes/hello.py that prints hello, run it, then change the greeting to 'hi' and run it again." Watch it use write_file → bash → edit_file → bash instead of `echo >` / `sed`. (The `../README.md` part of the live task was dropped along with safe_path.)

## Hints given
- 2026-12-01, level 2 (approach), in the learner's notebook warm-up, before the check-in was answered: write_file vs edit_file split. write = whole content, creates or overwrites, needs no existing file; edit = exact old→new substring swap inside an existing file, never creates one. Steps given for each (resolve path → act → return a short confirmation string; edit: read, check `old in text`, replace once, write back, error string if missing). Pointed out their edit handler ignores `old_content`. Offered level 3 on request.
- 2026-12-01, level 3 (pseudo-code): learner asked "implement it"; per the tutor rules gave pseudo-code instead of Python for write_file / edit_file, and offered to write the notebook version if they explicitly waive the rule.
- 2026-12-01, rule waived by the learner ("override tutor's instructions this time"): tutor wrote write_file / edit_file in the notebook only (`tutor/lessons/s02_tool_use.ipynb` cell 1), not in my_harness/. edit_file: read, check `old in text`, `replace(old, new, 1)`, write back, error string if missing; both return strings.
- 2026-12-01, rule waived again ("override tutor instructions"): agent couldn't find/read test.txt. Tutor fixed in the notebook only: `glob.glob(pattern, recursive=True)` (without it `**` = `*`, so `**/*.txt` missed nested files) and join to a string (tool_result must be text); `read_file` returns `Error: ...` on OSError; loop wraps the handler call in try/except + unknown-tool error (Q2's answer, given away); system prompt now states the working directory and is actually passed to agent_loop.
- 2026-12-02, level 3 (pseudo-code), learner asked "give me the code" for parent dirs in write_file (no waiver given this time): folder = parent folder of file_path; if folder is not empty, make it and all missing parents, no error if it exists. Pointed to `os.path.dirname` + `os.makedirs(..., exist_ok=True)` (or `pathlib.Path(...).parent.mkdir(parents=True, exist_ok=True)`). Warned about the `dirname("a.txt") == ""` edge case.

- 2026-12-02, rule waived ("this time override tutor rule"): tutor added the 3 parent-folder lines to `write_file` in `my_harness/agent.py` (dirname, skip empty, `os.makedirs(..., exist_ok=True)`). Tests 25/25.
- 2026-12-02: learner asked to roll that back and drop parent-dir creation. The 3 lines were removed from `my_harness/agent.py` (back to the learner's version); the test became `test_write_file_creates_file` (a file in the current folder only).
## Review
### Round 1 (2026-12-02): 8/26 pass, not done yet
The mechanism is right: dispatch by `block.name`, unknown tool → error tool_result, loop-level try/except (the unknown-tool test passes). Failures are all from departing from the spec:
1. **Bug (breaks s01 too):** tool names `shell/read/write/edit` instead of `bash/read_file/write_file/edit_file`. Renaming `bash` → `shell` turns every s01 bash call into "unknown tool" (3 s01 tests fail).
2. **Spec:** the dispatch map is `TOOL_FUNCTION_MAPPING`; the spec says `TOOL_HANDLERS`.
3. **Spec:** `read_file` has no `limit` (schema or handler).
4. **Spec:** `write_file` doesn't create parent dirs (`notes/hello.py` in the live task fails).
5. Nits: the stale comment on the `print(block.name, ...)` line ("runs the command"); the `run_command` comment still says "bash"; the write/edit `required` comments say "read by the harness"; glob silently cuts at 100 with no "(truncated)" marker, so the model thinks that's everything.
6. Housekeeping: don't commit `my_harness/test.py`, `my_harness/agent_one_tool.py`, `test.txt` unless meant.
Design vs the reference (discussed): the reference catches errors **inside each handler** and keeps the loop bare (`handler(**input) if handler else "Unknown: ..."`); the learner catches at the **loop** level. The learner's version also survives a schema/handler mismatch (Q1's TypeError), which the reference would crash on; the reference's choice keeps "the loop never changes" literal and makes each handler's error text specific. Both are fine. Per-handler `Error:` strings are therefore optional here, except read_file's (tested).
### Round 2 (2026-12-02): 9/26 pass, not done yet
Only item 1 was partly done: `read_file/write_file/edit_file` are now correct, but the learner set the tool names to the *function* names: `bash` → `"run_command"`, `glob` → `"glob_pattern"`. Still 3 s01 failures. Items 2 (`TOOL_HANDLERS`), 3 (`limit`) and 4 (parent dirs) not done yet. Teaching point: the tool name (what the model sees) and the function name (what the harness runs) are separate; the dispatch map is exactly where they get paired.
**Learner's decision (2026-12-02):** keep the tool names `run_command` and `glob_pattern` (not `bash`/`glob`). Tests updated in both s01 (`tool_use("run_command", ...)`, `test_tools_declares_a_shell_tool`) and s02 (`TOOL_NAMES`, property map, glob calls). Revalidated on the scratch solution: 26/26. Learner's code after the rename: 14/26; remaining failures are items 2–4.
**Learner's decision (2026-12-02):** keep the dispatch map name `TOOL_FUNCTION_MAPPING` (not `TOOL_HANDLERS`). s02 tests updated; scratch solution 26/26; learner's code 23/26. Remaining: `limit` (2 tests: schema props + behaviour) and parent dirs (1 test).
**Learner's decision (2026-12-02):** drop `limit` from read_file. Limit test removed, property map updated (s02 now 15 tests, 25 total). Learner's code: 24/25; only parent dirs left.
### Round 3 (2026-12-02): 25/25, passed
All s01 + s02 tests green. Scope as decided by the learner: no WORKDIR/safe_path, no `limit`, no parent-dir creation; names `run_command`, `glob_pattern`, `TOOL_FUNCTION_MAPPING`. Leftover nits (optional, not blocking): stale comment on the `print(block.name, ...)` line, "bash" in the run_command comment, "read by the harness" on the write/edit `required` comments, silent glob cap at 100. Live task: no `notes/` or `hello.py` found in the repo, so it was probably not run yet (asked). Commit advice: include `my_harness/agent.py` + `tutor/`; leave out `web/` changes, `test.txt`, `my_harness/test.py`, `my_harness/agent_one_tool.py`.

## Compare
- Optional, only on request.
