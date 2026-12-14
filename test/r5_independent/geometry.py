"""Compare seven reported spacings against the actual front copper, and locate USB slots."""

import csv
from collections import defaultdict

from metal import Point, copper, d, gb, item, sh

targets = {
    ("U1", "3"): ["/GATE_DRV", "/FUSED"],
    ("U1", "8"): ["/ISO_VSS", "unconnected-(U1-NC-Pad7)"],
    ("U1", "6"): ["/FUSED"],
    ("C7", "2"): ["/FIL_POS", "/PROT_POS"],
}
by_net = defaultdict(list)
by_pad = {}
file = next((d / "01_LISN").glob("*F_Cu.gbr"))
for obj in gb.GerberFile.open(file).objects:
    if not isinstance(obj.attrs, dict) or ".N" not in obj.attrs:
        continue
    name = obj.attrs[".N"][0]
    pad = tuple(obj.attrs.get(".P", ())[:2])
    if not any(name in nets for nets in targets.values()) and pad not in targets:
        continue
    geom = sh.union_all([item(a) for a in obj.to_primitives(gb.MM)])
    if pad in targets:
        by_pad[pad] = geom
    by_net[name].append(geom)
with (d / "gaps.csv").open("w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(["board", "pad_or_hole", "target", "planar_distance_mm"])
    for key, nets in targets.items():
        for net in nets:
            distance = min(by_pad[key].distance(shape) for shape in by_net[net])
            w.writerow(["01_LISN", ".".join(key), net, round(distance, 5)])
    usb = d / "16_AMP"
    file = next(usb.glob("*F_Cu.gbr"))
    front = copper(file)
    holes = [
        p
        for o in gb.ExcellonFile.open(next(usb.glob("*-NPTH.drl"))).objects
        for p in o.to_primitives(gb.MM)
        if abs(p.r - 0.325) < 1e-5
    ]
    pins = {}
    for obj in gb.GerberFile.open(file).objects:
        if not isinstance(obj.attrs, dict) or obj.attrs.get(".P", ("",))[0] != "J1":
            continue
        pins[obj.attrs[".P"][1]] = sh.union_all([item(g) for g in obj.to_primitives(gb.MM)])
    assert len(holes) == 2
    for hole in holes:
        point = Point(hole.x, hole.y)
        name = f"NPTH {hole.x} {hole.y}"
        w.writerow(["16_AMP", name, "F.Cu", round(front.distance(point) - hole.r, 5)])
        for pin, g in pins.items():
            if g.distance(point) - hole.r < 0.25:
                w.writerow(["16_AMP", name, "J1." + pin, round(g.distance(point) - hole.r, 5)])
