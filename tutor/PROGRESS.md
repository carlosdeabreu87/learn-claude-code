# Progress

**Current:** s01 Agent Loop, **step 5 (Review)**: done 2026-11-28. The comment fixes were applied by the tutor (a one-time override, at the learner's request). Edge cases 1–3 (empty query, Ctrl-D/C, max_tokens) are still unfixed and optional. Compare is skipped (the learner's decision, 2026-11-29). Next: step 7 (Checkpoint), the learner tags `s01-done`.

**Resume here:** check whether the `s01-done` tag exists (`git tag -l s01-done`). If it does, mark s01 done in the table and start s02 at step 1 (Concept). The no-edit rule for `my_harness/` still holds; the override was one-time only.

Done so far in s01: concept taught (restarted twice at the learner's request), hands-on warm-up in a notebook (completed), and the check-in (Q1–Q3 all answered correctly; answers and corrections are recorded in the lesson file).

## Setup
- [x] Branch `learn/carlos`, `.venv` (Python 3.11) with requirements + pytest + ipykernel
- [x] `tutor/tests/fake_client.py`, `tutor/tests/conftest.py`
- [x] `.env` with `ANTHROPIC_API_KEY` and `MODEL_ID` (learner)
- [x] Folder split: `my_harness/` belongs only to the learner; `tutor/` holds the tutor's files

## Chapters
Status rule (learner's decision, 2026-11-29): a chapter is **done** after Review (step 5), a commit, and the `sNN-done` tag. Compare (step 6) is optional and runs only if the learner asks; they compare against the reference on their own during the build. `my_harness/NOTES.md` is **not** required; don't ask for it at the Checkpoint. The learner plans a separate repo for the my_harness assets, with one `ARTICLE.md` per chapter for social media.

| Ch | Topic | Status |
|---|---|---|
| s01 | Agent Loop | in progress |
| s02 | Tool Use | |
| s03 | Permission | |
| s04 | Hooks | |
| s05 | TodoWrite | |
| s06 | Subagent | |
| s08 | Context Compact | |
| s09 | Memory | |
| s10 | System Prompt | |
| s11 | Error Recovery | |
| s12 | Task System | |
| s13 | Background Tasks | |
| s14 | Cron Scheduler | |
| s15 | Agent Teams | |
| s16 | Team Protocols | |
| s17 | Autonomous Agents | |
| s18 | Worktree Isolation | |
| s07 | Skill Loading | |
| s19 | MCP Plugin | |
| s20 | Comprehensive | |

## Open items
- ~~Learner's pending task: add comments to `my_harness/agent.py`~~: done, uncommitted as of 2026-11-28 (10/10 still pass). Review the comments' accuracy in step 5.
- The learner's warm-up notebook is at `tutor/lessons/s01_python_REPL.ipynb`. They should move it to `my_harness/scratch/`.
- `git push` to origin (`carlosdeabreu87/learn-claude-code`) failed with `Permission denied (publickey)`. The learner needs to set up an SSH key or switch to HTTPS. Update 2026-11-27: the learner pushes from their own terminal (`e38fbfe` is on origin). Claude's shell has no SSH key loaded, so pushes from here fail; ask the learner to run `! git push`.
- ~~Uncommitted work~~: resolved, committed by 2026-11-26 (`e6d2517` onward).
