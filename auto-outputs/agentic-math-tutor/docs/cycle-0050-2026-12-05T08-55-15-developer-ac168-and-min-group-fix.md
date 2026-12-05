# Developer - AC-16.8 DOM test and D-G44-03-A (cycle 50)
- Added AC-16.8 DOM check (1280x720, he and en, free try) to `tests/e2e/slice1_chat_e2e.mjs`; passes against a local mock server.
- `config.py`: new `_min_group_size()`; non-integer env value raises `ConfigError` (fails closed); `check_locks` floor raised from 2 to 10. New unit tests in `test_aggregate.py`.
- `make check` OK (722 tests). Note: accumulator class still accepts >=2 (existing tests use 3); only the env path is floored at 10.
