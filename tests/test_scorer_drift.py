import sys, pathlib, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from scorer_drift_monitoring_kit.metrics import raw_agreement, cohens_kappa, kappa_ci
from scorer_drift_monitoring_kit.monitor import evaluate_pairs, evaluate_batch
from scorer_drift_monitoring_kit.generator import generate_batch, generate_scenario, SLICES
from scorer_drift_monitoring_kit.core import run_all

class TestScorerDrift(unittest.TestCase):
    def test_raw_agreement(self):
        assert raw_agreement(["a","b","c"], ["a","x","c"]) == 2/3


    def test_kappa_perfect(self):
        x = ["a","b","c","a"]; assert cohens_kappa(x, x) == 1.0


    def test_kappa_known_value(self):
        # Hand-computed: po=0.75, marginals give pe=0.5 -> kappa=0.5
        h = ["a","a","b","b"]; s = ["a","b","b","b"]
        assert abs(cohens_kappa(h, s) - 0.5) < 1e-9


    def test_kappa_chance_level_near_zero(self):
        h = ["a"]*50 + ["b"]*50; s = ["a","b"]*50
        assert abs(cohens_kappa(h, s)) < 0.05


    def test_kappa_length_mismatch(self):
        try:
            cohens_kappa(["a"], ["a","b"]); assert False
        except ValueError: pass


    def test_kappa_ci_deterministic_and_ordered(self):
        h = ["a","b","c"]*40; s = ["a","b","x"]*40
        lo1, hi1 = kappa_ci(h, s, seed=7); lo2, hi2 = kappa_ci(h, s, seed=7)
        assert (lo1, hi1) == (lo2, hi2) and lo1 <= hi1


    def test_kappa_ci_brackets_point_estimate_roughly(self):
        h = ["a","b"]*60; s = ["a","b"]*55 + ["b","a"]*5
        lo, hi = kappa_ci(h, s, seed=3)
        assert lo < cohens_kappa(h, s) + 0.05 and hi > 0.5


    def test_insufficient_data_never_quarantined(self):
        # Terrible agreement but below the minimum-label floor.
        pairs = [("a","b")]*10
        r = evaluate_pairs(pairs, min_labels=30)
        assert r["status"] == "INSUFFICIENT_DATA" and r["n"] == 10


    def test_quarantine_when_ci_upper_below_floor(self):
        pairs = [("a","a")]*20 + [("a","b")]*40 + [("b","b")]*20 + [("b","a")]*40
        r = evaluate_pairs(pairs, seed=1)
        assert r["status"] == "QUARANTINED" and r["kappa_ci_high"] < 0.60


    def test_ok_when_agreement_high(self):
        pairs = [("a","a")]*55 + [("b","b")]*55 + [("a","b")]*5 + [("b","a")]*5
        r = evaluate_pairs(pairs, seed=1)
        assert r["status"] == "OK"


    def test_generator_deterministic(self):
        a = generate_batch("no_drift_control", 1); b = generate_batch("no_drift_control", 1)
        assert a == b


    def test_generator_shape(self):
        items = generate_batch("no_drift_control", 1)
        assert len(items) == 120 * len(SLICES)
        assert {i["slice"] for i in items} == set(SLICES)


    def test_scenario_batch_count(self):
        assert len(generate_scenario("drift_single_slice")) == 6


    def test_drift_detected_at_first_drift_batch(self):
        r = run_all(); d = r["headline"]["drift_scenario"]
        assert d["detection_batch"] == 4 and d["batches_to_detection"] == 1


    def test_overall_gate_misses_drift(self):
        r = run_all()
        assert r["headline"]["drift_scenario"]["overall_only_gate_missed_drift"] is True
        assert r["headline"]["drift_scenario"]["overall_kappa_at_detection"] > 0.60


    def test_only_billing_quarantined_in_drift(self):
        r = run_all()
        for row in r["scenarios"]["drift_single_slice"]:
            assert set(row["quarantined_slices"]) <= {"billing"}
            if row["batch"] < 4: assert row["quarantined_slices"] == []
            if row["batch"] >= 4: assert row["quarantined_slices"] == ["billing"]


    def test_no_drift_control_never_quarantined(self):
        r = run_all()
        assert all(not row["quarantined_slices"] for row in r["scenarios"]["no_drift_control"])


    def test_mix_shift_not_quarantined_and_kappa_moves(self):
        r = run_all(); m = r["headline"]["label_mix_shift"]
        assert m["quarantined_any_batch"] is False
        assert m["mean_overall_kappa_post_shift"] != m["mean_overall_kappa_pre_shift"]


    def test_false_quarantine_rate_zero(self):
        r = run_all()
        assert r["headline"]["controls"]["false_quarantine_rate"] == 0.0


    def test_all_checks_pass(self):
        assert run_all()["all_checks_passed"] is True


    def test_evaluate_batch_structure(self):
        ev = evaluate_batch(generate_batch("no_drift_control", 2), seed=5)
        assert set(ev["slices"]) == set(SLICES) and "overall" in ev

if __name__ == '__main__':
    unittest.main()
