#!/usr/bin/env python3
"""
Generate the animation for synthetic calendars at several densities.

Active days are placed uniformly at random across the year, so these show
how the design scales with activity, independent of any clustering.
These are stress tests, not predictions.
"""

import random
import sys
import tour

DENSITIES = [0.20, 0.40, 0.50, 0.60, 0.80]
WEEKS, DAYS = 53, 7
SLOTS = WEEKS * DAYS


def synth(density, seed):
    """A calendar with `density` of its days active, uniformly spread."""
    rng = random.Random(seed)
    k = round(density * SLOTS)
    active = set(rng.sample(range(SLOTS), k))
    weeks, total = [], 0
    for wi in range(WEEKS):
        days = []
        for di in range(DAYS):
            s = wi * DAYS + di
            # counts skewed low, as real calendars are
            c = rng.choices([1, 2, 3, 5, 8, 13], [6, 4, 3, 2, 1, 1])[0] \
                if s in active else 0
            total += c
            days.append(dict(contributionCount=c, weekday=di,
                             date=f"2027-{1+wi//5:02d}-{1+di:02d}"))
        weeks.append(dict(contributionDays=days))
    return dict(totalContributions=total, weeks=weeks)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    print("density | active | route px | lap")
    print("-" * 38)
    for d in DENSITIES:
        pct = int(d * 100)
        cal = synth(d, seed=2027 + pct)
        svg, st = tour.build(cal, "dark")
        with open(f"{out}/tsim-{pct}.svg", "w") as f:
            f.write(svg)
        print(f"{pct:>6}% | {st['days']:>6} | {st['length']:>8.0f} | {st['dur']:>2.0f}s")
