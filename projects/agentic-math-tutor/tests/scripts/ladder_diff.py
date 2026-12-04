"""Ladder-config diff vs the previous curriculum version (shared by problem_bank_check.py and tests/evals/test_ladder_diff.py).

Pure function, no sympy. Released keys never change; only the declared additions below are allowed.
"""
from __future__ import annotations

# Deliberate additive field changes per event (v0.6, D-S2-13): an existing event may gain exactly these fields and lose none.
ALLOWED_EVENT_FIELD_ADDITIONS: dict[str, set[str]] = {'problem_closed': {'role'}}
# Deliberate additive ids per transition_reasons group (v0.7, D-S3-03): a group may gain exactly these ids and lose or change none.
ALLOWED_TRANSITION_REASON_ADDITIONS: dict[str, set[str]] = {'engine_derived': {'check_wrong_first_answer'}}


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
        elif lad.get(k) != lad2[k]:
            errs.append(f'ladder differs from previous version on existing key {k}')
    return errs
