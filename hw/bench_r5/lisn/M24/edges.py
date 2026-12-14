"""Sweep source ramps and load release separately. No receiver or instrument control."""
from concurrent.futures import ThreadPoolExecutor
from itertools import product

from pulses import model, run


if __name__ == "__main__":
    # Each result is for the resistive source equivalent in protection.event().
    # This does not simulate the ideal-diode controller switching or PSU current limit.
    jobs = [(16, u, side, 10, 24, .32, event, slope, 20)
            for u, side, event, slope in product([5, 50], "+-", ["on", "off"], [100, 500, 2000])]
    jobs += [(16, u, side, cap, 24, amps, "fall", slope, 20)
             for u, side, cap, amps, slope in product([5, 50], "+-", [.1, 10], [.32, 2.5], [1, 100, 500])]
    with ThreadPoolExecutor(4) as pool:
        rows = list(pool.map(run, jobs))
    assert len(rows) == 72
    model.save("edges.csv", rows)
    for event in ("on", "off", "fall"):
        times = sorted({r["edge_us"] for r in rows if r["event"] == event})
        for slope in times:
            group = [r for r in rows if r["edge_us"] == slope and r["event"] == event]
            print(event, slope, min(r["DUT_min_V"] for r in group),
                  max(r["DUT_max_V"] for r in group), max(r["out_Vpk"] for r in group))
