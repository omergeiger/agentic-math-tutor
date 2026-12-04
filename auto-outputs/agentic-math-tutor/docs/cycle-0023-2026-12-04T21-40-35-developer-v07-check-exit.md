# Developer turn - app moved to curriculum v0.7

- Pin moved to v0.7 (config.py, gen-terms.mjs, terms.generated.ts, 177 terms).
- agent.py: new `_exit_trigger`; first match wins: help_request / negative_reply keep own id, wrong first check answer logs `check_wrong_first_answer`, else `unaided_correct_step`. `check_pending` no longer raises IndexError on empty steps.
- New tests: app/backend/tests/test_check_exit.py (6). Mechanical pin edits in QA suites.
- `make check` green. No real model calls.
- Gap: mock scenarios have no scripted wrong-first check answer.
