"""CLI: demo and check."""
import sys
from .core import run_all
from .generator import DEGRADED_SLICE, DRIFT_START_BATCH

def demo():
    r = run_all(); h = r["headline"]
    print("scorer-drift-monitoring-kit - demo (synthetic data only)")
    print(f"Scorer monitored weekly against fresh human gold labels, per slice.")
    print(f"Gate: slice QUARANTINED when its kappa CI upper bound < {r['config']['kappa_floor']}; "
          f"slices under {r['config']['min_labels']} labels = INSUFFICIENT_DATA.")
    print()
    print("Planted drift: billing scorer silently degrades from batch 4")
    for row in r["scenarios"]["drift_single_slice"]:
        s = row["slices"][DEGRADED_SLICE]
        print(f"  batch {row['batch']}: billing kappa={s['kappa']} CI=({s['kappa_ci_low']},{s['kappa_ci_high']}) "
              f"status={s['status']} | overall kappa={row['overall']['kappa']} overall_quarantined={row['overall_quarantined']}")
    d = h["drift_scenario"]
    print()
    print(f"HEADLINE: per-slice gate detected billing drift at batch {d['detection_batch']} "
          f"(batches_to_detection={d['batches_to_detection']}, delay={d['detection_delay_batches']})")
    print(f"HEADLINE: overall kappa at detection = {d['overall_kappa_at_detection']} - an overall-only gate MISSED it: {d['overall_only_gate_missed_drift']}")
    print(f"HEADLINE: false-quarantine rate on controls = {h['controls']['false_quarantine_rate']} "
          f"({h['controls']['false_quarantine_count']}/{h['controls']['slice_batch_opportunities']} slice-batches)")
    print(f"Label-mix shift: overall kappa {h['label_mix_shift']['mean_overall_kappa_pre_shift']} -> "
          f"{h['label_mix_shift']['mean_overall_kappa_post_shift']}, quarantined={h['label_mix_shift']['quarantined_any_batch']} (correctly not quarantined)")
    return 0

def check():
    r = run_all()
    for k, v in sorted(r["checks"].items()):
        print(f"{'PASS' if v else 'FAIL'}  {k}")
    print("ALL CHECKS PASSED" if r["all_checks_passed"] else "CHECKS FAILED")
    return 0 if r["all_checks_passed"] else 1

def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    cmd = argv[0] if argv else "demo"
    if cmd == "demo": return demo()
    if cmd == "check": return check()
    print(f"unknown command: {cmd}"); return 2
