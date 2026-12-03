# s03: Permission: "Set boundaries first, then grant freedom"

## Concept
Taught 2026-12-02.
- **Problem:** after s02 the model can run any shell command and (since the learner dropped `safe_path`) read or write any path. Q3 of s02 showed it: `run_command("cat /etc/passwd")`. Safety can't rest on trusting the model; it needs code that checks every call before it runs.
- **Mechanism:** a `check_permission(block)` gate, inserted right before the dispatch in the loop. Three gates in fixed order: 1. deny list (hard no, never asks), 2. rules (context-dependent: "this needs a human"), 3. ask the user (y/N). Nothing matched → run.
- **Diagram:**
```
tool_use ──► Gate 1: deny list? ──yes──► "Permission denied" ─┐
               │ no                                            │
               ▼                                               │
             Gate 2: rule matches? ──no──► run handler ────────┤
               │ yes                                           │
               ▼                                               │
             Gate 3: ask user [y/N] ──y──► run handler ────────┤
               │ n                                             │
               └──────────────────────► "Permission denied" ──┤
                                                               ▼
                                              tool_result (same id) → loop goes on
```
- **Invariants:**
  1. The check happens **before** execution. The loop otherwise stays the s02 loop (one inserted `if`).
  2. A blocked call still gets a `tool_result` (s02 Q2 again): the model learns it was refused and can choose another path. Default on the prompt is **deny** (`[y/N]`).
  3. Order is fixed: deny before ask. A hard-denied command must never reach the y/N prompt.
- Caveat (from the README): string matching is a teaching device, not real security (`rm -rf /` vs `rm -r -f /`, `$(echo sudo)`). Claude Code uses many rule sources, per-tool checks and a classifier; out of scope here.

## Check-in
Asked 2026-12-02 (answers pending):
- Q1: At the y/N prompt the user types `n`. What goes into `message_history` for that `tool_use`, and why not just `continue` without appending anything?
- Q2: The deny list contains `"rm -rf /"`. Write a command that does the same damage but passes a substring check. What does that tell you about gate 1?
- Q3: A command matches both the deny list and an ask rule. Why must the deny gate run first? What could go wrong if ask ran first?

## Spec
- (pending)

## Hints given

## Review

## Compare
- Optional, only on request.
