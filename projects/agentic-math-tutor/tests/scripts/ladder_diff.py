"""Ladder-config diff vs the previous curriculum version (shared by problem_bank_check.py and tests/evals/test_ladder_diff.py).

Pure function, no sympy. Released keys never change; only the declared additions below are allowed.
"""
from __future__ import annotations

# Deliberate additive field changes per event (v0.6, D-S2-13): an existing event may gain exactly these fields and lose none.
ALLOWED_EVENT_FIELD_ADDITIONS: dict[str, set[str]] = {'problem_closed': {'role'}}
# Deliberate additive ids per transition_reasons group (v0.7, D-S3-03): a group may gain exactly these ids and lose or change none.
ALLOWED_TRANSITION_REASON_ADDITIONS: dict[str, set[str]] = {'engine_derived': {'check_wrong_first_answer'}}

# v0.9 (cycle 45, free-try matcher, spec section 9): logging.events may gain exactly this event with exactly these fields (in this order).
# Any other added event, or this one with other fields, is an undeclared change. Coded fields only: no text, span, cue or statement.
# v0.4 (historical, in place): the three artifact events, so the v0.4 vs v0.3 pair keeps passing.
ALLOWED_EVENT_ADDITIONS: dict[str, list[str]] = {
    'artifact_event': ['template_id', 'kind', 'result', 'attempt_n', 'step_index', 'mc_id'],
    'artifact_failed': ['template_id', 'reason_code'],
    'artifact_shown': ['template_id', 'skill_id', 'problem_seq', 'source'],
    'free_input_routed': ['route', 'reason_code', 'match_kind', 'skill_id', 'topic_group', 'score', 'tie_break_used', 'help_cue_present', 'track_relaxed', 'offer_size'],
}

# v0.8 (ADR-0007 Amendment 3), declared and exact; nothing else under these two keys may change:
# artifact_events.rung_policy gains the key worked_example_flag only.
ALLOWED_RUNG_POLICY_ADDITIONS: set[str] = {'worked_example_flag'}
# teacher_view_row_types: only the artifact_interaction row changes. Its detail changes from the old list to the new one,
# it gains result_label_map, and its never_show gains these items (and loses none).
ARTIFACT_ROW_TYPE = 'artifact_interaction'
ARTIFACT_ROW_OLD_DETAIL = ['template_id', 'kind', 'result', 'attempt_n']
ARTIFACT_ROW_NEW_DETAIL = ['template_id', 'result_label']
ARTIFACT_ROW_ALLOWED_KEY_ADDITIONS: set[str] = {'result_label_map'}
ARTIFACT_ROW_NEVER_SHOW_ADDITIONS: set[str] = {'kind', 'attempt_n', 'step_index', 'mc_id'}


def _diff_rung_policy(new: object, old: object) -> list[str]:
    if new == old:
        return []
    if not isinstance(new, dict) or not isinstance(old, dict):
        return ['ladder: artifact_events.rung_policy changed vs previous version']
    errs = [f'ladder: artifact_events.rung_policy.{k} changed or removed vs previous version' for k in old if new.get(k) != old[k]]
    undeclared = set(new) - set(old) - ALLOWED_RUNG_POLICY_ADDITIONS
    if undeclared: errs.append(f'ladder: artifact_events.rung_policy gained undeclared keys {sorted(undeclared)} vs previous version')
    return errs


def _diff_artifact_events(new: object, old: object) -> list[str]:
    if new == old:
        return []
    if not isinstance(new, dict) or not isinstance(old, dict):
        return ['ladder: artifact_events changed vs previous version']
    errs: list[str] = []
    for k in old:
        if k == 'rung_policy':
            errs += _diff_rung_policy(new.get(k), old[k])
        elif new.get(k) != old[k]:
            errs.append(f'ladder: artifact_events.{k} changed or removed vs previous version')
    for k in set(new) - set(old):
        errs.append(f'ladder: artifact_events gained undeclared key {k} vs previous version')
    return errs


def _diff_artifact_row(new: dict, old: dict) -> list[str]:
    errs: list[str] = []
    for k, ov in old.items():
        nv = new.get(k)
        if nv == ov:
            continue
        if k == 'detail':
            if ov != ARTIFACT_ROW_OLD_DETAIL or nv != ARTIFACT_ROW_NEW_DETAIL:
                errs.append(f'ladder: teacher_view_row_types.{ARTIFACT_ROW_TYPE}.detail must change {ARTIFACT_ROW_OLD_DETAIL} -> {ARTIFACT_ROW_NEW_DETAIL}, got {ov} -> {nv}')
        elif k == 'never_show':
            if not isinstance(nv, list) or not isinstance(ov, list):
                errs.append(f'ladder: teacher_view_row_types.{ARTIFACT_ROW_TYPE}.never_show is not a list'); continue
            lost, undeclared = set(ov) - set(nv), set(nv) - set(ov) - ARTIFACT_ROW_NEVER_SHOW_ADDITIONS
            if lost: errs.append(f'ladder: teacher_view_row_types.{ARTIFACT_ROW_TYPE}.never_show lost {sorted(lost)} vs previous version')
            if undeclared: errs.append(f'ladder: teacher_view_row_types.{ARTIFACT_ROW_TYPE}.never_show gained undeclared items {sorted(undeclared)} vs previous version')
            missing = ARTIFACT_ROW_NEVER_SHOW_ADDITIONS - set(nv)
            if missing: errs.append(f'ladder: teacher_view_row_types.{ARTIFACT_ROW_TYPE}.never_show must gain {sorted(missing)} (declared v0.8 change)')
        else:
            errs.append(f'ladder: teacher_view_row_types.{ARTIFACT_ROW_TYPE}.{k} changed or removed vs previous version')
    undeclared_keys = set(new) - set(old) - ARTIFACT_ROW_ALLOWED_KEY_ADDITIONS
    if undeclared_keys: errs.append(f'ladder: teacher_view_row_types.{ARTIFACT_ROW_TYPE} gained undeclared keys {sorted(undeclared_keys)} vs previous version')
    return errs


def _diff_row_types(new: object, old: object) -> list[str]:
    if new == old:
        return []
    if not isinstance(new, dict) or not isinstance(old, dict):
        return ['ladder: teacher_view_row_types changed vs previous version']
    errs: list[str] = []
    for k in old:
        if k != 'rows' and new.get(k) != old[k]:
            errs.append(f'ladder: teacher_view_row_types.{k} changed or removed vs previous version')
    for k in set(new) - set(old):
        errs.append(f'ladder: teacher_view_row_types gained undeclared key {k} vs previous version')
    nr, orows = new.get('rows'), old.get('rows')
    if not isinstance(nr, list) or not isinstance(orows, list) or len(nr) != len(orows):
        return errs + ['ladder: teacher_view_row_types.rows added, removed or reordered vs previous version']
    for a, b in zip(nr, orows):
        if a == b:
            continue
        if not (isinstance(a, dict) and isinstance(b, dict)) or a.get('type') != b.get('type'):
            errs.append('ladder: teacher_view_row_types.rows reordered or retyped vs previous version')
        elif b.get('type') == ARTIFACT_ROW_TYPE:
            errs += _diff_artifact_row(a, b)
        else:
            errs.append(f"ladder: teacher_view_row_types.rows[{b.get('type')}] changed vs previous version")
    return errs


def diff_ladder(lad: dict, lad2: dict | None) -> list[str]:
    errs: list[str] = []
    if not lad2:
        return errs
    for k in lad2:
        if k in ('ladder_config_version', 'bound_curriculum_version'):
            continue
        if k == 'logging':
            for ek, ev in lad2['logging'].items():
                if ek == 'events':
                    for en, ef in ev.items():
                        new = lad['logging']['events'].get(en)
                        if new == ef:
                            continue
                        if not isinstance(new, list) or not isinstance(ef, list):
                            errs.append(f'ladder: logging.events.{en} changed vs previous version'); continue
                        lost, gained = set(ef) - set(new), set(new) - set(ef)
                        undeclared = gained - ALLOWED_EVENT_FIELD_ADDITIONS.get(en, set())
                        if lost: errs.append(f'ladder: logging.events.{en} lost fields {sorted(lost)} vs previous version')
                        if undeclared: errs.append(f'ladder: logging.events.{en} gained undeclared fields {sorted(undeclared)} vs previous version')
                    added = set(lad['logging']['events']) - set(ev)
                    for en in sorted(added):
                        if en not in ALLOWED_EVENT_ADDITIONS: errs.append(f'ladder: logging.events gained undeclared event {en} vs previous version')
                        elif lad['logging']['events'][en] != ALLOWED_EVENT_ADDITIONS[en]: errs.append(f'ladder: logging.events.{en} fields differ from the declared list {ALLOWED_EVENT_ADDITIONS[en]}')
                elif lad['logging'].get(ek) != ev:
                    errs.append(f'ladder: logging.{ek} changed vs previous version')
        elif k == 'transition_reasons':
            new_tr = lad.get(k)
            if not isinstance(new_tr, dict):
                errs.append('ladder: transition_reasons removed or not a mapping'); continue
            for gk, gv in lad2[k].items():
                ng = new_tr.get(gk)
                if ng == gv:
                    continue
                if not isinstance(gv, dict) or not isinstance(ng, dict):
                    errs.append(f'ladder: transition_reasons.{gk} changed vs previous version'); continue
                for rid, rv in gv.items():
                    if ng.get(rid) != rv:
                        errs.append(f'ladder: transition_reasons.{gk}.{rid} changed or removed vs previous version')
                gained = set(ng) - set(gv)
                undeclared = gained - ALLOWED_TRANSITION_REASON_ADDITIONS.get(gk, set())
                if undeclared: errs.append(f'ladder: transition_reasons.{gk} gained undeclared ids {sorted(undeclared)} vs previous version')
            for gk in set(new_tr) - set(lad2[k]):
                errs.append(f'ladder: transition_reasons gained undeclared group {gk} vs previous version')
        elif k == 'artifact_events':
            errs += _diff_artifact_events(lad.get(k), lad2[k])
        elif k == 'teacher_view_row_types':
            errs += _diff_row_types(lad.get(k), lad2[k])
        elif lad.get(k) != lad2[k]:
            errs.append(f'ladder differs from previous version on existing key {k}')
    return errs
