"""Independent synthetic aggregation challenge for Q16-M07/M08."""
from fractions import Fraction
from itertools import product
import json
from random import Random
from statistics import median

# Fixed fixture contract. Each scenario has seven days and a known synthetic truth.
# Magnitudes are in abstract units. No setting or eligibility cutoff is exported.
SCENARIOS = ("balanced", "dense_shift", "sparse_shift", "shared_shift")
SEED = 164209
REPEATS = 128


def fixture(rng, scenario):
    truth = Fraction(rng.randint(20, 80))
    shift = Fraction(rng.choice((-1, 1)) * rng.randint(4, 9))
    days = []
    for day in range(7):
        displaced = day >= 5 or scenario == "shared_shift"
        count = 5
        if displaced and scenario == "dense_shift":
            count = 21
        if displaced and scenario == "sparse_shift":
            count = 2
        center = truth + (shift if displaced and scenario != "balanced" else 0)
        days.append([center + rng.randint(-2, 2) for _ in range(count)])
    return truth, days


def aggregate(days):
    return {
        "per_event": median([value for day in days for value in day]),
        "per_day": median([median(day) for day in days]),
    }


def metrics(errors):
    ordered = sorted(errors)
    return {
        "mean_absolute_error": float(sum(ordered) / len(ordered)),
        "median_absolute_error": float(median(ordered)),
        "max_absolute_error": float(ordered[-1]),
    }


def main():
    assert aggregate([[0], [0], [10, 10, 10]]) == {"per_event": 10, "per_day": 0}
    rng = Random(SEED)
    errors = {name: {days: {"per_event": [], "per_day": []} for days in (3, 4, 7)}
              for name in SCENARIOS}
    paired = {"same": 0, "per_event_better": 0, "per_day_better": 0}
    for scenario in SCENARIOS:
        for _ in range(REPEATS):
            truth, values = fixture(rng, scenario)
            for days in (3, 4, 7):
                selected = values[-days:]
                forward = aggregate(selected)
                assert aggregate(list(reversed(selected))) == forward
                for method, value in forward.items():
                    errors[scenario][days][method].append(abs(value - truth))
                if days == 7:
                    a = abs(forward["per_event"] - truth)
                    b = abs(forward["per_day"] - truth)
                    paired["same" if a == b else "per_event_better" if a < b else "per_day_better"] += 1

    # Mathematical interval overlap alone does not prove agreement or adequacy.
    intervals = [(-2, -1), (-1, 0), (0, 1), (2, 3)]
    touching = disjoint = overlapping = 0
    for a, b in product(intervals, repeat=2):
        low, high = max(a[0], b[0]), min(a[1], b[1])
        if low == high:
            touching += 1
        elif low > high:
            disjoint += 1
        else:
            overlapping += 1
    assert (touching, disjoint, overlapping) == (4, 8, 4)
    print(json.dumps({
        "seed": SEED, "fixtures": len(SCENARIOS) * REPEATS,
        "evaluations": len(SCENARIOS) * REPEATS * 3 * 2,
        "aggregate_order_invariance_checks": len(SCENARIOS) * REPEATS * 3,
        "errors": {scenario: {days: {method: metrics(values) for method, values in by_method.items()}
                              for days, by_method in phase.items()}
                   for scenario, phase in errors.items()},
        "seven_day_paired": paired,
        "geometric_interval_pairs": {"touching": touching, "disjoint": disjoint, "overlapping": overlapping},
    }, indent=2))


if __name__ == "__main__":
    main()
