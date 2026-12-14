# Model experiments: live runs and cost

One row per real-model run. Costs are the app's estimate (`~/.amt/spend_tally.json`, prices 2 / 10 USD per million tokens in / out); the Anthropic Console is the bill of record.

| Date | Who | Model | Run | Calls | Est. cost (USD) | Result |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-12-05 | human (via Claude Code) | claude-sonnet-5-5 | `live_eval.py --personas P01,P05 --max-turns 6` | 0 billed | 0.00 | Refused: old key invalid (HTTP 401). Tutor showed the fallback notice. |
| 2026-12-06 | human (via Claude Code) | claude-sonnet-5-5 | key check, one 10-token call | 1 | < 0.001 | HTTP 200 with the new key. |
| 2026-12-06 | human (via Claude Code) | claude-sonnet-5-5 | `live_eval.py --personas P01,P05 --max-turns 6` | 5 | 0.022 | Exit 0, no hard failures. P01 skipped (inline opening). |
| 2026-12-06 | human (via Claude Code) | claude-sonnet-5-5 | `live_eval.py --max-turns 6` (all bank personas) | 9 | 0.045 | Exit 0, no hard failures; no answer leak; SymPy agreement 5 of 5. Only P05, P08, P13 ran; 11 personas skipped (inline or non-bank opening). Hebrew replies fluent; one raw `<b>` tag in a P08 reply. |

Cumulative estimate after these runs: 0.067 USD of the 22 USD cap.
