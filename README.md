# scorer-drift-monitoring-kit

**A scorer can pass overall and be broken on one slice. This kit monitors it weekly, per slice, against fresh human gold labels — and quarantines only the broken slice.**

> Synthetic data only. The scorer, tickets, and human labels are all simulated deterministically so the drift scenarios can be scored exactly. This is a personal portfolio project; it makes no claim about any real production system.

## What it proves

About the builder: production AI quality is a *temporal* problem, not a one-off evaluation. Scorers degrade silently, overall metrics hide slice-level failure, and kappa moves for reasons that are not degradation. This kit builds the monitoring loop that handles all three: fresh gold labels every week, per-slice agreement with confidence intervals, and a quarantine gate that pulls only the failing slice — with planted controls proving it does not cry wolf.

The pattern is inspired by production AI-quality / evals roles (the kind that own scorer health, gold-label programs, and drift response for support-automation systems).

## Headline numbers (from the actual eval run)

From `eval_report.json` (`python3 run_evals.py`, 6 weekly batches × 4 slices × 120 items):

> **Planted billing drift (starting batch 4) detected at batch 4 — 1 batch to detection, 0 batches of delay. Billing kappa at detection: 0.1614 (CI upper 0.2894, floor 0.60) → QUARANTINED. Overall kappa at the same batch: 0.7058 → an overall-only gate misses the drift entirely.**
>
> **False-quarantine rate on controls: 0.0 (0 of 48 slice-batches).**

## How it works

1. **Fresh gold batches** — every week, a new batch of support-ticket-style items (slices: `account`, `billing`, `shipping`, `technical`; labels: `escalate`, `follow_up`, `resolve`) arrives with human gold labels and the production scorer's labels.
2. **Per-slice agreement** — for each slice and overall: raw agreement and Cohen's kappa, implemented from scratch (no sklearn), plus a seeded percentile-bootstrap confidence interval (200 resamples).
3. **Minimum-label rule** — a slice with fewer than 30 labels in a batch is `INSUFFICIENT_DATA`. It is never quarantined, however bad its kappa looks — small samples do not pull a scorer.
4. **Quarantine gate** — per slice: if the kappa CI *upper* bound falls below the pre-set floor (0.60), that slice alone is `QUARANTINED`. Using the CI upper bound means the gate fires only when even the optimistic estimate is below the floor.

## The three planted scenarios

- **Single-slice drift** — from batch 4, the scorer's billing accuracy silently drops from 0.92 to 0.40; every other slice is untouched. Billing is quarantined at batches 4, 5, and 6; no other slice is ever quarantined; the pooled overall kappa stays at 0.67–0.73, above the floor, in every drift batch. **The per-slice gate catches what the overall gate cannot see.**
- **No-drift control** — nothing changes for 6 batches. Never quarantined.
- **Label-mix-shift control** — from batch 4, the label mix shifts (60% `resolve` instead of a balanced mix) while per-class scorer accuracy is unchanged. Kappa does move — mean overall kappa 0.8703 before the shift vs 0.8628 after — because kappa is prevalence-sensitive. Honest result: the move is small, kappa stays well above the floor, and the CI/floor gate correctly does **not** quarantine. A gate keyed on raw kappa *change* rather than a CI-vs-floor test would have false-alarmed here; this one does not, and the report records the movement instead of hiding it.

## How this differs from llm-judge-calibration

`llm-judge-calibration` answers a one-time, static question: *does this judge agree with humans on a fixed set, right now?* This kit answers the ongoing question: *is the scorer still agreeing with humans this week, on every slice — and what do we pull when it stops?* Calibration is a snapshot; this is drift-over-time monitoring with a quarantine action attached.

## Deliberate cuts

No dashboard, no multiple judges, no live LLM calls, no calibration tutorial. One scorer, one gate, three scenarios — the monitoring logic is the whole point.

## Run it

```bash
python3 demo.py                  # full story + headline numbers, exit 0
python3 run_evals.py             # writes byte-stable eval_report.json
python3 check.py                 # invariant self-check, exit 0/1
python3 -m scorer_drift_monitoring_kit demo|check
python3 -m pytest tests/ -q      # or: python3 -m unittest discover -s tests
```

Stdlib only. No network, no API keys, no personal data. Deterministic: `eval_report.json` is byte-stable across runs (sorted keys, rounded floats, seeded bootstrap, no timestamps).

## Honest limits

- The scorer's errors are uniform-random over the wrong labels; real degradation is usually systematic (one confusion pair), which can move kappa differently.
- The bootstrap CI resamples items as independent; real weekly batches have correlated items (same customers, same incident), which widens true uncertainty.
- Quarantine here is a status in a report. A real system needs a routing fallback for the quarantined slice and a re-entry test — neither is modelled.
- The mix-shift control uses a moderate shift. An extreme prevalence shift can push kappa below a fixed floor with accuracy unchanged (the kappa paradox); the honest mitigation is reporting per-class accuracy alongside kappa, which a production version should add before trusting the gate alone.

## License

MIT — see `LICENSE`.
