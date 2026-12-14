import json
import os
from pathlib import Path

d = Path(os.environ["R5_RUN"])

import gmsh as g

g.initialize()
g.option.setNumber("General.Terminal", 0)
oc = g.model.occ
folder = Path("hw/bench_r5/lisn/Mechanical")
parts = json.loads((d / "raw.json").read_text(encoding="utf-8"))["01_LISN"]
g.model.add("test")
files = {p.stem[3:]: oc.importShapes(str(p)) for p in folder.glob("*.step")}
oc.synchronize()
for s in ("Range_guard", "RF_guard"):
    holes = []
    for e in g.model.getBoundary(files[s], oriented=False):
        if g.model.getType(*e) != "Cylinder":
            continue
        x, y, z, u, v, w = oc.getBoundingBox(*e)
        if u - x < 3.2:
            holes.append([round((x + u) / 2, 5), round((y + v) / 2, 5)])
    for h in holes:
        assert any(h == [parts["H" + str(i)]["x"], parts["H" + str(i)]["y"]] for i in range(5, 13))
    print(s, "matched", len(holes))


def at(name, x, y, z=0):
    a = oc.copy(files[name])
    oc.translate(a, x, y, z)
    return a


def volume(a, b):
    q, _ = oc.intersect(oc.copy(a), oc.copy(b))
    result = sum(oc.getMass(*e) for e in q if e[0] == 3)
    if q:
        oc.remove(q, True)
    return round(result, 5)


for value, y in [(5, -39), (50, -46.62)]:
    s = at("Range_bridge", 0, y)
    print(value, "uH vs guard", volume(s, files["Range_guard"]))
for mode, x, y, xg in [
    ("+", 133.27, -154, 92),
    ("-", 130.73, -154, 92),
    ("CM", 133.27, -164.16, 132),
    ("DM", 130.73, -164.16, 132),
]:
    s = at("RF_red", x, y)
    grey = at("RF_grey", xg, -152.73)
    print(
        mode,
        "vs guard and each other",
        volume(s, files["RF_guard"]),
        volume(grey, files["RF_guard"]),
        volume(s, grey),
    )
    pin = []
    for ref, r in parts.items():
        if ref.startswith("JP") and int(ref[2:]) >= 3:
            for n, _, u, v, *xtra in r["pads"]:
                pin.append((3, oc.addBox(u - 0.32, v - 0.32, 0, 0.64, 0.64, 8.54)))
    print("  nominal pins vs red / grey", volume(s, pin), volume(grey, pin))
g.finalize()
