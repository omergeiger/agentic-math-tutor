# Architect - D-S10-04 ruling (cycle 28)

ADR-0007 Amendment 3 (README note added). Q-C limits the teacher-view display only, not the in-memory session event.
- Event: `artifact_event {template_id, kind, result, attempt_n, step_index, mc_id}`; no answer or option content; in memory only, discarded at session end.
- Teacher row: template name plus one result label (correct, wrong, partial, reset, failed to render).
- `min_rung_free_response` confirmed (optional 1-4, >= `min_rung`, only multiple_choice, value 2).
- D4 exception: keyword-only `worked_example: bool = False` in `check_mode_for_rung` and `build()`, set only server-side by the Orchestrator.
- Request to learning-designer: update ladder-config `artifact_interaction` detail to `[template_id, result_label]`.
