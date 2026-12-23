"""Agreement metrics from scratch: raw agreement, Cohen's kappa, bootstrap CI."""
import random

def raw_agreement(human, scorer):
    if len(human) != len(scorer):
        raise ValueError("length mismatch")
    if not human:
        raise ValueError("empty")
    return sum(1 for a, b in zip(human, scorer) if a == b) / len(human)

def cohens_kappa(human, scorer):
    """Cohen's kappa implemented from scratch (no sklearn)."""
    if len(human) != len(scorer):
        raise ValueError("length mismatch")
    n = len(human)
    if n == 0:
        raise ValueError("empty")
    labels = sorted(set(human) | set(scorer))
    po = sum(1 for a, b in zip(human, scorer) if a == b) / n
    pe = 0.0
    for lab in labels:
        pe += (sum(1 for a in human if a == lab) / n) * (sum(1 for b in scorer if b == lab) / n)
    if pe >= 1.0:
        return 1.0 if po >= 1.0 else 0.0
    return (po - pe) / (1.0 - pe)

def kappa_ci(human, scorer, seed=0, n_boot=200, alpha=0.05):
    """Seeded percentile bootstrap CI for kappa. Deterministic for a given seed."""
    n = len(human)
    if n == 0:
        raise ValueError("empty")
    rng = random.Random(seed)
    vals = []
    pairs = list(zip(human, scorer))
    for _ in range(n_boot):
        idx = [rng.randrange(n) for _ in range(n)]
        h = [pairs[i][0] for i in idx]; s = [pairs[i][1] for i in idx]
        # Degenerate resample (single marginal class) -> kappa defined as 1/0 above; keep it.
        vals.append(cohens_kappa(h, s))
    vals.sort()
    lo_i = int((alpha / 2) * n_boot)
    hi_i = min(n_boot - 1, int((1 - alpha / 2) * n_boot) - 1)
    return (round(vals[lo_i], 4), round(vals[hi_i], 4))
