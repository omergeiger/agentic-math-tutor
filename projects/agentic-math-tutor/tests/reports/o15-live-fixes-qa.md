# O15 QA: verification of the O14 live-mode fixes (cycle 67)

Verdict: **FAIL (conditional)** - one major defect (D-O15-01: the D-O14-02 fix does not enforce the total deadline). Everything else passes. Live mode is opt-in and gated by ADR-0010, so this does not block the mock demo build.

No real API call was made, no key or secrets file was read, no key was set in any run. Privacy (loop-plugin:minors-privacy): all probes are synthetic text; the only network use was a loopback socket; the new escape/guard code logs nothing; test fix below removes only clock/pid noise from a log scan, it does not weaken it.

## Fix-by-fix result

| Fix | Result | Evidence |
|---|---|---|
| D-O14-01 shared leak guard | PASS with gaps (D-O15-02, minor) | `leaks_answer` is defined once in llm/schema.py; live provider validator and tests/evals/live_eval.py import it (no second definition). Flags: "x is greater than 3", "bigger than", "must exceed", "at least", `\gt`, `\ge`, `&gt;`, `≥`, `3<x`, `3 \lt x`, `X > 3`, Hebrew "גדול מ-3", "מעל 3", "גבוה מ-3", "3 קטן מ-x", and `<`-side answers (`x<5`, `x<=-2`, "at most", `\le`, "קטן מ-"). No false positives on: "x is greater than 30?", "greater than 13", "greater than 3.5", "Is 3x greater than 9?", "Is x less than 3?" (wrong direction), "try x=4 and check 3x+2 is more than 11", Hebrew hint about subtracting 2. |
| D-O14-02 total deadline | FAIL (D-O15-01, major) | Reproduced with a loopback server dripping 1 byte per 0.4 s (Content-Length 40) and `UrllibClient().post(..., timeout_s=1.0)`: it ran 15.97 s (the full drip) and raised `AttributeError: 'NoneType' object has no attribute 'close'` from `http.client` instead of `HttpError("transport")`. The watchdog `resp.close()` from the timer thread does not interrupt the blocked read, and it races with the reader (fp set to None). The developer test passes only because its fake `read()` returns after the deadline and the post-read check fires, which is not the failure mode. Provider catches `Exception` (error_code `unexpected`) so no crash or leak, but the deadline is not bounded and the error code is wrong. |
| D-O14-03 Makefile forces mock | PASS | `AMT_PROVIDER=live make -n test` shows `AMT_PROVIDER=mock uv run pytest --cov`; `make -pn` shows MOCK_ENV applied to the test and qa-suites recipes. `make check` itself ran with mock and made zero live calls. |
| D-O14-04 student_message escaping | PASS | `_escape_tag("</student_message>& &lt; <b>")` -> `&lt;/student_message&gt;&amp; &amp;lt; &lt;b&gt;`; no raw `<` or `>` can survive, `&` is escaped first so entities cannot be forged. Full-width `＜＞` are left alone (not delimiters; informational only). |
| D-O14-05 spend.py comment | PASS | Comment now names `AMT_LIVE_PRICE_IN_PER_MTOK / AMT_LIVE_PRICE_OUT_PER_MTOK`, matching config. |

## make check (run once, no API key in env)

- ruff lint + format check: pass. Frontend lint, prettier, tsc: pass.
- Backend tests: 974 passed (2 warnings), 3m33s.
- Frontend tests: 23 files, 601 passed.
- qa-suites (evals, terminology, privacy): 1 failed, 768 passed. Failure `tests/evals/test_slice14_equation_balancer_qa.py::test_logs_carry_no_equations_operands_values_ids_or_hebrew`: **D-O15-03 (minor, test flake, unrelated to the fixes)**. The log scan stringified each LogRecord `__dict__`, including `created` (e.g. `...987634`), and the probe "9876" matched by chance. QA fixed the test by excluding `created, msecs, relativeCreated, process, thread` from the scanned dict (message text and all other fields are still scanned). Re-run of `make qa-suites`: **769 passed**.
- Net: make check overall = failed once on the flake, qa-suites green after the test-only fix; backend and frontend legs were green in the same run. Final total after fix: 974 + 601 + 769 = 2344 passed, 0 failed.

## Defects

- **D-O15-01 [major]** Total deadline not enforced (see above). Repro: `tests/evals/test_o15_live_fixes_qa.py::test_total_deadline_against_real_slow_drip_socket` (marked xfail until fixed). Expected: HttpError("transport") within about timeout_s plus a small margin. Suggested fix: do the read in chunks and check the monotonic deadline between chunks, set a socket-level timeout to the remaining time on each read, or run the whole request in a thread joined with a timeout; do not rely on closing a response from another thread. Also catch AttributeError defensively.
- **D-O15-02 [minor]** Leak guard misses: ASCII `x>=3` and `x >= 3` (the unicode `≥` and `\ge` are caught; only `>` followed by `=` is not), bidi marks (U+200F/U+200E) between symbol and number (`x‏>‏3`; realistic in Hebrew text), "x is 3 or more", spelled numbers ("greater than three"), "x גדול או שווה ל-3". Cheap fixes: allow `=` after the operator, strip U+200E/U+200F/U+202A-202E before matching. Tests: `test_gap_leak_forms` (xfail).
- **D-O15-03 [minor, fixed by QA, test only]** Flaky log-scan probe described above.

## Files

- Added tests/evals/test_o15_live_fixes_qa.py (13 pass, 6 xfail = the two gaps above).
- Edited tests/evals/test_slice14_equation_balancer_qa.py (noise exclusion, 2 lines).
- No app code, steering, .claude, src, loop.py, config.yaml or .github touched; nothing pushed.
