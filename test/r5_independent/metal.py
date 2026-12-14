"""Test Gerber connectivity with X2 net names ignored. Coordinates in mm."""

import collections
import csv
import json
import os
import warnings
from pathlib import Path

d = Path(os.environ["R5_RUN"])

import gerbonara as gb
import networkx as nx
import shapely as sh
from gerbonara import graphic_primitives as gp
from shapely import LineString, Point, Polygon, box
from shapely.affinity import rotate

warnings.filterwarnings("ignore", message=".*G90 header statement.*")


def item(a):
    if isinstance(a, gp.Line):
        return LineString([(a.x1, a.y1), (a.x2, a.y2)]).buffer(a.width / 2, quad_segs=24)
    if isinstance(a, gp.Circle):
        return Point(a.x, a.y).buffer(a.r, quad_segs=24)
    if isinstance(a, gp.Rectangle):
        return rotate(
            box(a.x - a.w / 2, a.y - a.h / 2, a.x + a.w / 2, a.y + a.h / 2),
            -a.rotation,
            use_radians=True,
        )
    if isinstance(a, gp.Arc):
        a = a.to_arc_poly()
    if isinstance(a, gp.ArcPoly):
        poly = a.approximate_arcs(max_error=0.0005) if any(a.arc_centers) else a
        return Polygon(poly.outline).buffer(0)
    raise RuntimeError(str(a))


def copper(p):
    f = gb.GerberFile.open(p)
    prim = [g for o in f.objects for g in o.to_primitives(gb.MM)]
    assert all(x.polarity_dark for x in prim)
    return sh.union_all([item(a) for a in prim], grid_size=0.000001)


def srcmap(code):
    return next(p for p in (d / code).glob("*/new"))


def proc(code, parts):
    folder = d / code
    drs = list(folder.glob("*.drl"))
    holes = []
    plated = []
    for drill in drs:
        for o in gb.ExcellonFile.open(drill).objects:
            shape = sh.union_all([item(a) for a in o.to_primitives(gb.MM)])
            holes.append(shape)
            if drill.name.endswith("-PTH.drl"):
                plated.append(shape)
    drillcut = sh.union_all(holes)
    graph = nx.Graph()
    islands = {}
    indices = {}
    delta = {}
    for file in sorted(folder.glob("*_Cu.gbr")):
        label = file.stem.rsplit("-", 1)[1].split("_")[0]
        metal = copper(file)
        new = srcmap(code) / file.name

        def clean(f):
            return [
                s
                for s in f.read_text(encoding="utf-8").splitlines()
                if s and "GenerationSoftware" not in s and "CreationDate" not in s and "date " not in s
            ]

        if clean(file) != clean(new):
            more = copper(new)
            delta[label] = [
                round(metal.symmetric_difference(more).area, 6),
                round(sh.hausdorff_distance(metal, more), 5),
            ]
        islands[label] = list(sh.get_parts(metal.difference(drillcut)))
        indices[label] = sh.STRtree(islands[label])
        graph.add_nodes_from((label, i) for i in range(len(islands[label])))
    missed = []
    for i, hole in enumerate(plated):
        keys = []
        for layer, tree in indices.items():
            keys.extend(
                (layer, int(num)) for num in tree.query(hole.buffer(0.002), predicate="intersects")
            )
        if not {"B", "F"}.issubset([l for l, n in keys]):
            missed.append(tuple(hole.centroid.coords[0]))
        for k in keys:
            graph.add_edge(("pth", i), k)
    labels = {k: i for i, con in enumerate(nx.connected_components(graph)) for k in con}
    padcount = 0
    lookup = collections.defaultdict(set)
    reverse = collections.defaultdict(set)
    paths = []
    bad = []
    for ref, fp in parts.items():
        for num, net, x, y, w, h, rot, dx, dy, pin, _, front, back in fp["pads"]:
            if not net:
                continue
            padcount += 1
            loc = Point(x, y)
            if dx:
                q = [
                    labels["pth", idx]
                    for idx, a in enumerate(plated)
                    if a.covers(loc) and ("pth", idx) in labels
                ]
            else:
                q = [
                    labels[layer, int(i)]
                    for layer, used in [("F", front), ("B", back)]
                    if used
                    for i in indices[layer].query(loc, predicate="intersects")
                ]
            if len(set(q)) != 1:
                bad.append((ref, num, net))
                continue
            group = q[0]
            lookup[net].add(group)
            reverse[group].add(net)
            paths.append([code, group, ref, num, net, x, y])
    bridges = [sorted(ns) for ns in reverse.values() if len(ns) > 1]
    opens = [n for n, g in lookup.items() if len(g) > 1]
    print(
        code,
        "nets",
        len(lookup),
        "pads",
        padcount,
        "drills",
        len(holes),
        len(plated),
        "bad",
        bad[:8],
        "opens",
        opens,
        "bridged",
        bridges,
        "missing-ring",
        len(missed),
        "zones delta",
        delta,
        flush=True,
    )
    intended = {
        "01_LISN": [["/GND", "/SUP_NEG"]],
        **{k: [["/PICKUP", "GND"]] for k in ("12_H20", "13_H10", "14_H05")},
    }
    assert not (bad or opens or missed) and bridges == intended.get(code, []), (
        code,
        bad,
        opens,
        missed,
        bridges,
    )
    return paths


if __name__ == "__main__":
    with (d / "metal.csv").open("w", encoding="utf8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["code", "island", "ref", "pin", "net", "x", "y"])
        for code, parts in json.loads((d / "raw.json").read_text(encoding="utf-8")).items():
            w.writerows(proc(code, parts))
