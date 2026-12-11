#!/usr/bin/env python3
"""Check per-net copper outside a localized PCB edit window."""
from __future__ import annotations

import argparse
from collections import defaultdict
import csv
import hashlib
from pathlib import Path

import shapely
from shapely.geometry import Polygon, box

import pcb_parasitics as pcb

GRID_MM = 0.000001  # KiCad internal unit


def board_copper(path: Path) -> dict[tuple[str, str], list]:
    board = pcb.load_kicad_pcb(path)
    shapes = defaultdict(list)
    for pad in board.pads:
        for layer in pad.layers:
            shapes[pad.net, layer].append(pad.geom)
    for trace in board.traces:
        shapes[trace.net, trace.layer].append(trace.line.buffer(trace.width / 2, quad_segs=pcb.CIRCLE_QUAD_SEGS))
    for via in board.vias:
        for layer in via.layers:
            shapes[via.net, layer].append(via.geom)

    # Preserve the actual net name even when the board has several ground/reference planes.
    source = pcb.parse_sexpr(path.read_text(encoding="utf-8"))
    net_names = {str(n[1]): str(n[2]) for n in pcb.sx_children(source, "net") if len(n) == 3}
    for zone in pcb.sx_children(source, "zone"):
        if pcb.sx_child(zone, "keepout") is not None:
            continue
        name = str(pcb.sx_atom(zone, "net", ""))
        name = net_names.get(name, name)
        for fill in pcb.sx_children(zone, "filled_polygon"):
            layer = str(pcb.sx_atom(fill, "layer", pcb.sx_atom(zone, "layer", "")))
            if layer in pcb.COPPER_LAYERS:
                shapes[name, layer].append(pcb.safe_polygon(pcb.parse_pts(fill)))
    return shapes


def fingerprint(geom) -> str:
    geom = shapely.set_precision(geom, GRID_MM).simplify(0)
    return hashlib.sha256(shapely.to_wkb(shapely.normalize(geom), byte_order=1)).hexdigest()


def polygon_union(shapes):
    polygons = [part for shape in shapes for part in pcb.iter_polygons(shape)]
    return shapely.union_all(polygons, grid_size=GRID_MM) if polygons else Polygon()


def compare(before: Path, after: Path, local) -> list[dict[str, object]]:
    earlier = board_copper(before)
    later = board_copper(after)
    results = []
    for net, layer in sorted(earlier.keys() | later.keys()):
        old_items = earlier.get((net, layer), [])
        new_items = later.get((net, layer), [])
        old = polygon_union(old_items)
        new = polygon_union(new_items)
        # Clip each item before union so an edited junction cannot affect noding
        # of unrelated points in an outside-window conductor.
        old_clipped = shapely.difference(old_items, local, grid_size=GRID_MM)
        new_clipped = shapely.difference(new_items, local, grid_size=GRID_MM)
        old_external = polygon_union(old_clipped)
        new_external = polygon_union(new_clipped)
        delta = shapely.symmetric_difference(old_external, new_external, grid_size=GRID_MM)
        results.append({
            "net": net, "layer": layer,
            "before_sha256": fingerprint(old_external),
            "after_sha256": fingerprint(new_external),
            "outside_delta_mm2": round(delta.area, 12),
            "whole_delta_mm2": round(shapely.symmetric_difference(old, new, grid_size=GRID_MM).area, 12),
        })
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("--local", type=float, nargs=4, required=True, metavar=("X_MIN", "Y_MIN", "X_MAX", "Y_MAX"))
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    if args.local[0] >= args.local[2] or args.local[1] >= args.local[3]:
        parser.error("Edit window must have positive width and height.")
    results = compare(args.before, args.after, box(*args.local))
    failures = [r for r in results if r["before_sha256"] != r["after_sha256"]]
    if args.csv:
        args.csv.parent.mkdir(parents=True, exist_ok=True)
        with args.csv.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(results[0]))
            writer.writeheader()
            writer.writerows(results)
    print(f"{args.after.stem} · outside {args.local} mm · {len(results) - len(failures)}/{len(results)} net/layer hashes match")
    for change in failures:
        print(f"{change['net']} {change['layer']} · outside symmetric difference {change['outside_delta_mm2']} mm²")
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
