#!/usr/bin/env python3
"""Write byte-stable eval_report.json (sorted keys, no timestamps)."""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from scorer_drift_monitoring_kit.core import run_all

def main():
    r = run_all()
    out = pathlib.Path(__file__).parent / "eval_report.json"
    out.write_text(json.dumps(r, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    h = r["headline"]
    print(f"Wrote {out}")
    print(f"detection_batch={h['drift_scenario']['detection_batch']} batches_to_detection={h['drift_scenario']['batches_to_detection']} false_quarantine_rate={h['controls']['false_quarantine_rate']} all_checks_passed={r['all_checks_passed']}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
