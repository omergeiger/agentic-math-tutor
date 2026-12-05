# Developer turn: free-try matcher and planner

- The matcher, planner, `free_input_routed` event and the routes/UI wiring were already committed in 4ecba37. The developer checked them against spec v0.1 and ran `make check` (OK).
- Changed: spec bumped to v0.2 with a note listing the eight extra string keys. `strings.meta.json` already marked them unverified.
- `test_freetry.py` has 46 tests covering spec rows 1-33. No real model calls. Nothing committed.
