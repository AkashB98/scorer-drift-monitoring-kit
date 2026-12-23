"""Per-slice quarantine gate.

Rule per slice per batch:
- n < min_labels            -> INSUFFICIENT_DATA (never quarantined)
- kappa CI upper < floor    -> QUARANTINED (scorer pulled for that slice only)
- otherwise                 -> OK
The same rule applied to the pooled batch is the 'overall-only gate' baseline.
"""
from .metrics import raw_agreement, cohens_kappa, kappa_ci

KAPPA_FLOOR = 0.60
MIN_LABELS = 30

def evaluate_pairs(pairs, floor=KAPPA_FLOOR, min_labels=MIN_LABELS, seed=0):
    n = len(pairs)
    if n == 0:
        return {"n": 0, "status": "INSUFFICIENT_DATA"}
    human = [p[0] for p in pairs]; scorer = [p[1] for p in pairs]
    k = cohens_kappa(human, scorer)
    lo, hi = kappa_ci(human, scorer, seed=seed)
    if n < min_labels:
        status = "INSUFFICIENT_DATA"
    elif hi < floor:
        status = "QUARANTINED"
    else:
        status = "OK"
    return {"n": n, "raw_agreement": round(raw_agreement(human, scorer), 4),
            "kappa": round(k, 4), "kappa_ci_low": lo, "kappa_ci_high": hi,
            "status": status}

def evaluate_batch(items, floor=KAPPA_FLOOR, min_labels=MIN_LABELS, seed=0):
    slices = {}
    for si, slice_name in enumerate(sorted({i["slice"] for i in items})):
        pairs = [(i["human"], i["scorer"]) for i in items if i["slice"] == slice_name]
        slices[slice_name] = evaluate_pairs(pairs, floor=floor, min_labels=min_labels, seed=seed + si)
    overall_pairs = [(i["human"], i["scorer"]) for i in items]
    overall = evaluate_pairs(overall_pairs, floor=floor, min_labels=min_labels, seed=seed + 999)
    return {"slices": slices, "overall": overall,
            "quarantined_slices": sorted(s for s, v in slices.items() if v["status"] == "QUARANTINED"),
            "overall_quarantined": overall["status"] == "QUARANTINED"}
