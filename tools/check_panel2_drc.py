#!/usr/bin/env python3
"""Compare native DRC reports for panel 2 using the same panel project rules."""

import argparse
from collections import Counter
import json
from pathlib import Path

from pcb_parasitics import parse_sexpr, sx_atom, sx_children


BREAKOUT_OVERLAP = {"npth_inside_courtyard", "silk_over_copper"}


def breakout_pad_ids(board):
    contents = parse_sexpr(board.read_text(encoding="utf-8"))
    return {
        sx_atom(pad, "uuid")
        for footprint in sx_children(contents, "footprint")
        if any(prop[1:3] == ["Reference", "MB_PANEL"]
               for prop in sx_children(footprint, "property"))
        for pad in sx_children(footprint, "pad")
        if pad[2] == "np_thru_hole"
    }


def signature(violation):
    return violation["type"], tuple(sorted(
        (item["description"], item["pos"]["x"], item["pos"]["y"])
        for item in violation["items"]
    ))


def count_types(signatures):
    counts = Counter()
    for (rule, _), count in signatures.items():
        counts[rule] += count
    return dict(sorted(counts.items()))


def read_result(board, report):
    tab_pads = breakout_pad_ids(board)
    if not tab_pads:
        raise ValueError(f"Missing MB_PANEL pads in {board}")
    data = json.loads(report.read_text(encoding="utf-8-sig"))
    active, tab_overlap = Counter(), Counter()
    for violation in data["violations"]:
        is_tab_overlap = violation["type"] in BREAKOUT_OVERLAP and any(
            item["uuid"] in tab_pads for item in violation["items"]
        )
        (tab_overlap if is_tab_overlap else active)[signature(violation)] += 1
    return active, tab_overlap, len(data["unconnected_items"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline_board", type=Path)
    parser.add_argument("baseline_report", type=Path)
    parser.add_argument("candidate_board", type=Path)
    parser.add_argument("candidate_report", type=Path)
    args = parser.parse_args()
    before, before_tabs, before_unconnected = read_result(args.baseline_board, args.baseline_report)
    after, after_tabs, unconnected = read_result(args.candidate_board, args.candidate_report)
    new = after - before
    print(json.dumps({
        "baseline": count_types(before),
        "baseline_tab_overlaps": count_types(before_tabs),
        "baseline_unconnected": before_unconnected,
        "candidate": count_types(after),
        "candidate_tab_overlaps": count_types(after_tabs),
        "candidate_unconnected": unconnected,
        "new_candidate_issues": count_types(new),
        "removed_candidate_issues": count_types(before - after),
    }, indent=2))
    return int(bool(new or unconnected))


if __name__ == "__main__":
    raise SystemExit(main())
