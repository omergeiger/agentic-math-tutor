# Learning-designer: curriculum v0.7

- Created curriculum v0.7 (copy of v0.6) with new engine-derived trigger id `check_wrong_first_answer` (3 to 1 exit on a wrong first check answer). Closes D-S3-03 at data level.
- Ruling: a `help_request` or `negative_reply` on the check before any answer leaves state 3 with that signal id.
- Ladder doc v0.5, personas note, CHANGELOG entry. Glossary unchanged (177 terms, 0 verified).
- Follow-up for developer: pin bumps (config.py, gen-terms.mjs, terms.generated.ts) and emit the id in agent.py.
