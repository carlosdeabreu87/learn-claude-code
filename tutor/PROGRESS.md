# Progress

**Current:** s02 Tool Use, **step 7 (Checkpoint)**: review passed 2026-12-02 (25/25). 2026-12-02: the learner tagged `s02-done` but **without committing**; the tag points at `3675c2d` (the warm-up commit) and the s02 code is still uncommitted. Asked them to commit and move the tag (`git tag -f s02-done`, and `git push -f origin s02-done` if it was already pushed).

**Resume here:** check that `git rev-parse s02-done` equals HEAD and `git status` shows `my_harness/agent.py` clean. If so, mark s02 done in the table below and start s03 Permission (step 1, Concept), offering nothing extra. Note for s03: Q3 of s02 (bash bypasses any file-tool guard) is the natural hook, and the learner dropped safe_path, so file tools are unguarded too.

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
| s01 | Agent Loop | done 2026-11-29 (tag `s01-done`) |
| s02 | Tool Use | in progress |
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
