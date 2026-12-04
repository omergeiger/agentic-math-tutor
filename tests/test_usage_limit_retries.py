"""Tests for usage/rate-limit retries in loop.main().

The loop is driven end to end in a temporary repo root with a scripted
run_cycle, so the retry counter, the circuit breaker and --cycles are tested
together, the way an unattended run meets them.
"""

import json
import logging
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import loop

# The CLI's JSON result when a plan limit was hit (real shape, 2026-11-28 run;
# the timezone is replaced). Its text matched none of the original patterns.
LIMIT_RESULT = {
    "type": "result",
    "subtype": "success",
    "is_error": True,
    "terminal_reason": "api_error",
    "api_error_status": 429,
    "api_error": "usage_limit_reached",
    "result": "You've hit your monthly spend limit · raise it in your account settings"
              " · your weekly limit resets Jan 1 at 12am (UTC)",
}
OTHER_FAILURE = {"type": "result", "subtype": "error_during_execution", "is_error": True, "result": "Tool crashed"}

CONSENSUS = """## Last Updated
{stamp}

## Current Phase
Build

## What We Did This Cycle
- step {stamp}

## Key Decisions
- none

## Next Action
- next

## Team State
- ok

## Open Questions
- none
"""


class LimitDetectionTest(unittest.TestCase):
    def test_real_plan_limit_result_is_detected(self):
        self.assertTrue(loop.is_rate_limited(json.dumps(LIMIT_RESULT), 1, LIMIT_RESULT))

    def test_status_429_alone_is_detected(self):
        result = {"type": "result", "is_error": True, "api_error_status": 429, "result": "Request failed"}
        self.assertTrue(loop.is_rate_limited(json.dumps(result), 1, result))

    def test_status_as_string_is_detected(self):
        result = {"type": "result", "is_error": True, "api_error_status": "429", "result": "Request failed"}
        self.assertTrue(loop.is_rate_limited(json.dumps(result), 1, result))

    def test_api_error_code_alone_is_detected(self):
        result = {"type": "result", "is_error": True, "api_error": "usage_limit_reached", "result": ""}
        self.assertTrue(loop.is_rate_limited(json.dumps(result), 1, result))

    def test_spend_limit_text_alone_is_detected(self):
        result = {"type": "result", "is_error": True, "result": "You've hit your monthly spend limit"}
        self.assertTrue(loop.is_rate_limited(json.dumps(result), 1, result))

    def test_clean_exit_with_stale_status_is_not_a_limit(self):
        result = {"type": "result", "is_error": False, "api_error_status": 429, "result": "done"}
        self.assertFalse(loop.is_rate_limited(json.dumps(result), 0, result))

    def test_other_server_error_is_not_a_limit(self):
        # The status is authoritative: limit-like words in the text don't override a 500.
        result = {"type": "result", "is_error": True, "api_error_status": 500,
                  "result": "Internal server error while saving the session limit setting (quota service)"}
        self.assertFalse(loop.is_rate_limited(json.dumps(result), 1, result))

    def test_text_is_the_fallback_without_a_status(self):
        result = {"type": "result", "is_error": True, "result": "Internal server error (quota service)"}
        self.assertTrue(loop.is_rate_limited(json.dumps(result), 1, result))

    def test_unparseable_status_falls_back_to_text(self):
        result = {"type": "result", "is_error": True, "api_error_status": "n/a",
                  "result": "You've hit your monthly spend limit"}
        self.assertTrue(loop.is_rate_limited(json.dumps(result), 1, result))


class LoopRetryTest(unittest.TestCase):
    """Drive loop.main() with a scripted sequence of cycle outcomes."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.steering = self.root / "steering" / "t"
        self.steering.mkdir(parents=True)
        self.consensus = self.steering / "consensus.md"
        self.consensus.write_text(CONSENSUS.format(stamp=0), encoding="utf-8")
        self.state_file = self.root / "auto-outputs" / "t" / "logs" / "loop_state.json"
        self.waits = []
        self.calls = 0

    def tearDown(self):
        self._tmp.cleanup()

    def _run(self, script, cycles, max_retries=12, wait=3600):
        """script: list of 'ok' | 'limit' | 'fail', one per cycle attempt."""
        config = {
            "active_project": "t", "squad": [], "git_sync": False, "single_cycle": False,
            "loop_interval_seconds": 0, "max_cycle_logs": 50,
            "rate_limit_wait_seconds": wait, "rate_limit_max_retries": max_retries,
        }

        def fake_run_cycle(*_args, **_kwargs):
            outcome = script[self.calls]
            self.calls += 1
            if outcome == "ok":
                self.consensus.write_text(CONSENSUS.format(stamp=self.calls), encoding="utf-8")
                return 0, json.dumps({"type": "result", "is_error": False, "total_cost_usd": 0}), [], False
            if outcome == "limit":
                return 1, json.dumps(LIMIT_RESULT), [], False
            return 1, json.dumps(OTHER_FAILURE), [], False

        def fake_wait(timeout=None):
            self.waits.append(timeout)
            return False  # no stop signal

        with mock.patch.object(loop, "REPO_ROOT", self.root), \
             mock.patch.object(loop, "load_config", return_value=config), \
             mock.patch.object(loop.plugin_check, "check_plugin", return_value=[]), \
             mock.patch.object(loop, "find_claude_bin", return_value="claude"), \
             mock.patch.object(loop, "setup_logging", return_value=self._quiet_logger()), \
             mock.patch.object(loop, "acquire_singleton_lock", return_value=None), \
             mock.patch.object(loop, "build_prompt", return_value="prompt"), \
             mock.patch.object(loop, "run_cycle", side_effect=fake_run_cycle), \
             mock.patch.object(loop._stop_event, "wait", side_effect=fake_wait), \
             mock.patch.object(loop.signal, "signal"), \
             mock.patch.object(sys, "argv", ["loop.py", "--cycles", str(cycles)]):
            loop.main()

    @staticmethod
    def _quiet_logger():
        log = logging.getLogger("test_usage_limit_retries")
        log.handlers = [logging.NullHandler()]
        log.propagate = False
        return log

    def _state(self):
        return json.loads(self.state_file.read_text())["status"]

    def test_twelve_limits_then_success_completes(self):
        self._run(["limit"] * 12 + ["ok"], cycles=1)
        self.assertEqual(self.calls, 13)
        self.assertEqual(self._state(), "idle")
        self.assertEqual(self.waits.count(3600), 12)

    def test_more_limits_than_breaker_threshold_do_not_trip_it(self):
        self._run(["limit"] * (loop.MAX_CONSECUTIVE_ERRORS + 1) + ["ok"], cycles=1)
        self.assertEqual(self._state(), "idle")

    def test_retries_exhausted_exits(self):
        with self.assertRaises(SystemExit) as cm:
            self._run(["limit"] * 13, cycles=1)
        self.assertEqual(cm.exception.code, 1)
        self.assertEqual(self.calls, 13)
        self.assertEqual(self._state(), "rate_limit_exhausted")

    def test_retry_counter_resets_after_success(self):
        self._run(["limit"] * 12 + ["ok"] + ["limit"] * 12 + ["ok"], cycles=2)
        self.assertEqual(self.calls, 26)
        self.assertEqual(self._state(), "idle")

    def test_limit_retries_do_not_use_up_cycles(self):
        self._run(["limit", "ok", "limit", "ok"], cycles=2)
        self.assertEqual(self.calls, 4)

    def test_configured_wait_is_used(self):
        self._run(["limit", "ok"], cycles=1, wait=120)
        self.assertIn(120, self.waits)
        self.assertNotIn(3600, self.waits)

    def test_other_failures_still_trip_the_breaker(self):
        with self.assertRaises(SystemExit):
            self._run(["fail"] * loop.MAX_CONSECUTIVE_ERRORS, cycles=1)
        self.assertEqual(self.calls, loop.MAX_CONSECUTIVE_ERRORS)
        self.assertEqual(self._state(), "circuit_broken")

    def test_limits_do_not_reset_the_breaker_count(self):
        # Limits are neutral for the breaker: 4 failures, a limit, 1 more failure trips it.
        script = ["fail"] * (loop.MAX_CONSECUTIVE_ERRORS - 1) + ["limit", "fail"]
        with self.assertRaises(SystemExit):
            self._run(script, cycles=1)
        self.assertEqual(self._state(), "circuit_broken")


if __name__ == "__main__":
    unittest.main()
