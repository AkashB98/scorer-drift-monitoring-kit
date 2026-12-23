"""Run all planted scenarios and build the byte-stable eval report."""
from .generator import (generate_scenario, SLICES, DEGRADED_SLICE, DRIFT_START_BATCH, N_BATCHES)
from .monitor import evaluate_batch, KAPPA_FLOOR, MIN_LABELS

SCENARIOS = ["drift_single_slice", "no_drift_control", "label_mix_shift_control"]
SEED = 20261223

def run_scenario(name):
    batches = []
    for b, items in enumerate(generate_scenario(name, seed=SEED), start=1):
        ev = evaluate_batch(items, seed=SEED + b * 1000 + len(name))
        batches.append({"batch": b, "slices": ev["slices"], "overall": ev["overall"],
                        "quarantined_slices": ev["quarantined_slices"],
                        "overall_quarantined": ev["overall_quarantined"]})
    return batches

def run_all():
    out = {"config": {"kappa_floor": KAPPA_FLOOR, "min_labels": MIN_LABELS,
                      "items_per_slice_per_batch": 120, "n_batches": N_BATCHES,
                      "degraded_slice": DEGRADED_SLICE, "drift_start_batch": DRIFT_START_BATCH,
                      "seed": SEED},
           "scenarios": {}}
    for name in SCENARIOS:
        out["scenarios"][name] = run_scenario(name)
    drift = out["scenarios"]["drift_single_slice"]
    detection_batch = None
    for row in drift:
        if DEGRADED_SLICE in row["quarantined_slices"]:
            detection_batch = row["batch"]; break
    overall_missed = all(not r["overall_quarantined"] for r in drift)
    # False quarantines across both controls (slice-batch opportunities).
    fq = 0; opp = 0
    for name in ["no_drift_control", "label_mix_shift_control"]:
        for row in out["scenarios"][name]:
            opp += len(row["slices"])
            fq += len(row["quarantined_slices"])
    mix = out["scenarios"]["label_mix_shift_control"]
    pre = [r["overall"]["kappa"] for r in mix if r["batch"] < DRIFT_START_BATCH]
    post = [r["overall"]["kappa"] for r in mix if r["batch"] >= DRIFT_START_BATCH]
    headline = {
        "drift_scenario": {
            "degraded_slice": DEGRADED_SLICE,
            "drift_start_batch": DRIFT_START_BATCH,
            "detection_batch": detection_batch,
            "batches_to_detection": (detection_batch - DRIFT_START_BATCH + 1) if detection_batch else None,
            "detection_delay_batches": (detection_batch - DRIFT_START_BATCH) if detection_batch else None,
            "overall_only_gate_missed_drift": overall_missed,
            "overall_kappa_at_detection": drift[detection_batch - 1]["overall"]["kappa"] if detection_batch else None,
            "degraded_slice_kappa_at_detection": drift[detection_batch - 1]["slices"][DEGRADED_SLICE]["kappa"] if detection_batch else None,
        },
        "controls": {
            "false_quarantine_count": fq,
            "slice_batch_opportunities": opp,
            "false_quarantine_rate": round(fq / opp, 4) if opp else 0.0,
        },
        "label_mix_shift": {
            "mean_overall_kappa_pre_shift": round(sum(pre) / len(pre), 4),
            "mean_overall_kappa_post_shift": round(sum(post) / len(post), 4),
            "quarantined_any_batch": any(r["quarantined_slices"] for r in mix),
            "note": "Kappa moves when the label mix shifts even with per-class accuracy unchanged; here the shift is moderate, kappa stays well above the floor, and the CI/floor gate correctly does not quarantine.",
        },
    }
    out["headline"] = headline
    out["checks"] = {
        "drift_detected": detection_batch is not None,
        "drift_detected_at_first_drift_batch": detection_batch == DRIFT_START_BATCH,
        "overall_only_gate_missed": overall_missed,
        "no_false_quarantines_on_controls": fq == 0,
        "mix_shift_not_quarantined": not headline["label_mix_shift"]["quarantined_any_batch"],
        "only_degraded_slice_quarantined_in_drift": all(
            set(r["quarantined_slices"]) <= {DEGRADED_SLICE} for r in drift),
        "no_quarantine_before_drift": all(not r["quarantined_slices"] for r in drift if r["batch"] < DRIFT_START_BATCH),
    }
    out["all_checks_passed"] = all(out["checks"].values())
    return out
