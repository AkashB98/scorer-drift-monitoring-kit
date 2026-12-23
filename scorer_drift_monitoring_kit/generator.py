"""Deterministic synthetic data: a scorer labelling support-ticket-style items.

Slices are ticket queues; labels are routing outcomes. Three planted scenarios:
1. drift_single_slice  - scorer degrades on ONE slice (billing) from batch 4.
2. no_drift_control    - nothing changes, ever.
3. label_mix_shift_control - from batch 4 the label mix shifts (more 'resolve'),
   but per-class scorer accuracy is unchanged.
All data is synthetic. No real tickets, no personal data.
"""
import random

SLICES = ["account", "billing", "shipping", "technical"]
LABELS = ["escalate", "follow_up", "resolve"]
BASE_ACCURACY = 0.92
DEGRADED_ACCURACY = 0.40
DEGRADED_SLICE = "billing"
DRIFT_START_BATCH = 4
N_BATCHES = 6
ITEMS_PER_SLICE = 120
BALANCED_MIX = [1/3, 1/3, 1/3]
SHIFTED_MIX = [0.20, 0.20, 0.60]  # aligned to LABELS order: resolve jumps

def _pick(rng, weights):
    r = rng.random(); acc = 0.0
    for lab, wt in zip(LABELS, weights):
        acc += wt
        if r < acc:
            return lab
    return LABELS[-1]

def _scorer_label(rng, true_label, accuracy):
    if rng.random() < accuracy:
        return true_label
    others = [l for l in LABELS if l != true_label]
    return others[rng.randrange(len(others))]

def accuracy_for(scenario, slice_name, batch):
    if scenario == "drift_single_slice" and slice_name == DEGRADED_SLICE and batch >= DRIFT_START_BATCH:
        return DEGRADED_ACCURACY
    return BASE_ACCURACY

def mix_for(scenario, batch):
    if scenario == "label_mix_shift_control" and batch >= DRIFT_START_BATCH:
        return SHIFTED_MIX
    return BALANCED_MIX

def generate_batch(scenario, batch, seed=20261223):
    """One weekly batch: a list of {slice, human, scorer} dicts, deterministic."""
    items = []
    for si, slice_name in enumerate(SLICES):
        # Stable integer seed only (never hash(): str hashing is salted per process).
        rng = random.Random(seed * 1000003 + batch * 10007 + si * 101 + len(scenario))
        mix = mix_for(scenario, batch)
        acc = accuracy_for(scenario, slice_name, batch)
        for _ in range(ITEMS_PER_SLICE):
            true_label = _pick(rng, mix)
            items.append({"slice": slice_name, "human": true_label,
                          "scorer": _scorer_label(rng, true_label, acc)})
    return items

def generate_scenario(scenario, seed=20261223):
    return [generate_batch(scenario, b, seed=seed) for b in range(1, N_BATCHES + 1)]
