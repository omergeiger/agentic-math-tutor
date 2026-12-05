#!/usr/bin/env bash
# Runs the 10 e2e scripts in tests/e2e/ (D-G44-11), each against a fresh mock-provider server on 127.0.0.1.
# Run from projects/agentic-math-tutor/ via `make e2e`. Needs `make setup` done and a built SPA (the make target builds it).
# Synthetic data only; screenshots and server logs go to a temp dir that is deleted on exit. No network, no API calls.
set -u
cd "$(dirname "$0")/../.."
export AMT_PROVIDER=mock
DIST=app/frontend/dist
TMP="$(mktemp -d)"
PID=""
cleanup() { [ -n "$PID" ] && kill "$PID" 2>/dev/null; rm -rf "$TMP"; }
trap cleanup EXIT INT TERM

# name | server launcher | port | client command (BASE is set per script)
SCRIPTS=(
  "slice1_chat_e2e|slice10_g8_server|8771|node tests/e2e/slice1_chat_e2e.mjs"
  "free_try_browser|slice10_g8_server|8772|node tests/e2e/free_try_browser.mjs"
  "slice10_g8_api|slice10_g8_server|8773|python3 tests/e2e/slice10_g8_api.py http://127.0.0.1:8773"
  "slice10_g8_browser|slice10_g8_server|8774|node tests/e2e/slice10_g8_browser.mjs"
  "slice11_teacher_view_browser|slice10_g8_server|8775|node tests/e2e/slice11_teacher_view_browser.mjs"
  "slice12_number_line_browser|slice10_g8_server|8776|node tests/e2e/slice12_number_line_browser.mjs"
  "slice13_function_grapher_browser|slice13_function_grapher_server|8777|node tests/e2e/slice13_function_grapher_browser.mjs"
  "slice14_equation_balancer_browser|slice14_equation_balancer_server|8778|node tests/e2e/slice14_equation_balancer_browser.mjs"
  "slice15_geometry_browser|slice15_geometry_server|8779|node tests/e2e/slice15_geometry_browser.mjs"
  "o13_autofill_browser|o13_autofill_server|8780|node tests/e2e/o13_autofill_browser.mjs"
)
[ -f "$DIST/index.html" ] || { echo "MISSING: $DIST (run make setup, then make e2e builds it)"; exit 2; }

failed=0
for row in "${SCRIPTS[@]}"; do
  IFS='|' read -r name server port cmd <<<"$row"
  uv run --project app/backend python "tests/e2e/$server.py" "$port" "$DIST" "$TMP/$name.log" >"$TMP/$name.server.out" 2>&1 &
  PID=$!
  up=0
  for _ in $(seq 1 60); do
    curl -sf -o /dev/null "http://127.0.0.1:$port/" && { up=1; break; }
    kill -0 "$PID" 2>/dev/null || break
    sleep 0.5
  done
  if [ "$up" -ne 1 ]; then
    echo "FAIL $name: server did not start (see below)"; tail -5 "$TMP/$name.server.out"; failed=$((failed+1))
  else
    BASE="http://127.0.0.1:$port" SHOTS="$TMP/shots_$name" bash -c "$cmd" >"$TMP/$name.out" 2>&1
    rc=$?
    tail -2 "$TMP/$name.out"
    if [ "$rc" -eq 0 ]; then echo "PASS $name"; else echo "FAIL $name (exit $rc, failed checks or error)"; grep -m5 -E "FAIL|Error" "$TMP/$name.out"; failed=$((failed+1)); fi
  fi
  kill "$PID" 2>/dev/null; wait "$PID" 2>/dev/null; PID=""
done
echo "e2e: $failed of ${#SCRIPTS[@]} scripts failed"
[ "$failed" -eq 0 ]
