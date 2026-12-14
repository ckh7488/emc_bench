"""Read-only checks for the four KiCad near-field probe candidates.
Use --qr for a physical-layer preview decode (Pillow with resvg-py and zxing-cpp, or Inkscape and libzbar).
No claims about actual print quality or RF response.
"""
import argparse
from collections import Counter
import csv
import json
import math
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

BASE = Path(__file__).resolve().parent
PROBES = {"H20-1": (24, 20), "H10-1": (16, 10), "H05-1": (12, 5), "E-1": (11, 0)}
SHIELDS = {"F.Cu", "In2.Cu", "B.Cu"}
SIGNAL = "/PICKUP"


def read_board(src):
    stack = [[]]
    for tok in re.findall(r'"(?:\\.|[^"\\])*"|[^\s()"]+|[()]', src):
        if tok == "(":
            stack.append([])
        elif tok == ")":
            item = stack.pop()
            stack[-1].append(item)
        else:
            stack[-1].append(tok.strip('"'))
    assert len(stack) == 1 and len(stack[0]) == 1
    return stack[0][0]


def nodes(data, tag):
    return [a for a in data[1:] if isinstance(a, list) and a[0] == tag]


def child(data, tag):
    return next(iter(nodes(data, tag)))


def field(data, tag):
    return child(data, tag)[1]


def xy(data, tag="at"):
    return tuple(map(float, child(data, tag)[1:3]))


def vertices(obj):
    return [tuple(map(float, pt[1:])) for pt in nodes(child(obj, "pts"), "xy")]


def inside(poly, pt):
    x, y = pt
    count = 0
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > y) != (y2 > y):
            count += x < x1 + (x2 - x1) * (y - y1) / (y2 - y1)
    return count % 2 == 1


def check_shields(pcb, yc, diameter):
    zones = {field(z, "layer"): z for z in nodes(pcb, "zone")}
    assert zones.keys() == SHIELDS | {"In1.Cu"} and len(nodes(pcb, "zone")) == 4
    assert all(field(z, "net") == "GND" for z in zones.values())
    assert max(x for x, _ in vertices(child(zones["In1.Cu"], "polygon"))) == 3.17
    for layer in sorted(SHIELDS):
        zone = zones[layer]
        outlines = [vertices(f) for f in nodes(zone, "filled_polygon")]
        assert outlines
        def copper(x, y):
            return any(inside(poly, (x, y)) for poly in outlines)

        if not diameter:
            assert max(x for poly in outlines for x, _ in poly) <= 110.5 + 1e-5
            assert not copper(113.6, yc)
            continue

        r, cx = diameter / 2, 113.5 - diameter / 2
        # Both gap edges in the original pour must extend from the inner to the outer lip.
        plan = vertices(child(zone, "polygon"))
        for dy in [-0.5, 0.5]:
            for radius in [r - 0.96, r + 0.96]:
                x = cx + math.sqrt(radius**2 - dy**2)
                assert min(math.dist((x, yc + dy), v) for v in plan) < 2e-5
        # Trace the copper-filled shield around the ring and sample the aperture and nose slit.
        for deg in range(0, 360, 5):
            phi = math.radians(deg)
            assert not copper(cx + (r - 1.2) * math.cos(phi), yc + (r - 1.2) * math.sin(phi))
            if abs(r * math.sin(phi)) > 0.65 and abs(180 - deg) > 34:
                assert copper(cx + r * math.cos(phi), yc + r * math.sin(phi)), (layer, deg)
        for dy in [-0.48, -0.25, 0, 0.25, 0.48]:
            assert all(not copper(112.3 + a / 10, yc + dy) for a in range(27))
        for dy in [-0.6, 0.6]:
            assert copper(113.5, yc + dy)
        for via in nodes(pcb, "via"):
            x, y = xy(via)
            if x > cx:
                assert abs(y - yc) >= .5 + float(field(via, "size")) / 2


def check_copper(pcb, yc, diameter):
    fprints = {child(fp, "property")[2]: fp for fp in nodes(pcb, "footprint")}
    key = "NT1" if diameter else "TP1"
    assert set(fprints) == {"J1", key} and len(nodes(pcb, "footprint")) == 2
    j1, feature = fprints["J1"], fprints[key]
    assert xy(j1) == (0, yc)
    assert any(p[1:3] == ["MPN", "142-0701-851"] for p in nodes(j1, "property"))
    assert "exclude_from_bom" in child(feature, "attr")
    assert "exclude_from_bom" not in child(j1, "attr")
    pads = nodes(j1, "pad")
    assert len(pads) == 5
    assert Counter((p[1], field(p, "net")) for p in pads) == {("1", SIGNAL): 1, ("2", "GND"): 4}
    assert [xy(p) for p in pads if p[1] == "1"] == [(1.5, 0)]
    assert {xy(p) for p in pads if p[1] == "2"} == {(2.725, -4.1125), (2.725, 4.1125)}
    layers = [a for p in pads + nodes(feature, "pad") for a in child(p, "layers")[1:]]
    assert not any("Paste" in a for a in layers)
    assert layers.count("B.Mask") == 2 and layers.count("F.Mask") == (3 if diameter else 4)
    tenting = child(child(pcb, "setup"), "tenting")
    assert all(field(tenting, face) == "yes" for face in ("front", "back"))
    vias = nodes(pcb, "via")
    sig_vias = {xy(v) for v in vias if field(v, "net") == SIGNAL}
    assert sig_vias == ({(4, yc)} if diameter else {(4, yc), (111.7, yc)})
    assert all(xy(v)[0] <= (115 if diameter else 110.5) for v in vias if field(v, "net") == "GND")
    # Work in (layer, x, y) coordinates. Each edge is part of the single path from J1
    # to the first NT1 barrel or to the bare E electrode. No branches/stubs are allowed.
    connections = []
    arcs = nodes(pcb, "arc")
    for route in nodes(pcb, "segment") + arcs:
        layer = field(route, "layer")
        assert field(route, "net") == SIGNAL and layer in {"F.Cu", "In1.Cu"}
        if layer == "In1.Cu":
            assert float(field(route, "width")) == .267
        connections.append(((layer, *xy(route, "start")), (layer, *xy(route, "end"))))
    # Feed stitching stops before the sensing area. Exclude the QR and SMA ends.
    rows = [sorted(xy(v)[0] for v in vias if field(v, "net") == "GND"
                   and xy(v)[0] >= 26 and abs(xy(v)[1] - yc - offset) < 1e-5)
            for offset in (-1.87, 1.87)]
    assert rows[0] == rows[1] and rows[0][0] == 26
    assert rows[0][-1] == (108.5 - diameter if diameter else 108.7)
    assert all(0 < b-a <= 1.74 for a, b in zip(rows[0], rows[0][1:]))
    for point in sig_vias:
        connections.append((("F.Cu", *point), ("In1.Cu", *point)))
    pos = ("F.Cu", 1.5, yc)
    while connections:
        next_edges = [edge for edge in connections if pos in edge]
        assert len(next_edges) == 1, (pos, next_edges)
        a, b = next_edges[0]
        pos = a if b == pos else b
        connections.remove(next_edges[0])
    assert pos == ("In1.Cu" if diameter else "F.Cu", *xy(feature))
    if diameter:
        r, cx = diameter / 2, 113.5 - diameter / 2
        assert xy(feature) == (112.6 - diameter, yc + .84)
        assert len(arcs) == 2
        for arc in arcs:
            assert field(arc, "layer") == "In1.Cu"
            assert (113.5, yc) in (xy(arc, "start"), xy(arc, "end"))
            for k in ("start", "mid", "end"):
                assert abs(math.dist(xy(arc, k), (cx, yc)) - r) < 2e-5
        assert sorted(round(xy(a, "mid")[1] - yc, 3) > 0 for a in arcs) == [False, True]
        assert field(feature, "net_tie_pad_groups").replace(" ", "") == "1,2"
        assert [(a[1], a[2], xy(a), field(a, "net")) for a in nodes(feature, "pad")] == [
            ("1", "thru_hole", (0, 0), SIGNAL), ("2", "thru_hole", (1.2, 0), "GND")]
        links = nodes(feature, "fp_poly")
        assert {field(a, "layer") for a in links} == {"F.Cu", "B.Cu"}
        for link in links:
            assert field(link, "fill") == "yes"
            assert all(inside(vertices(link), (x / 10, 0)) for x in range(1, 12))
    else:
        assert not arcs and xy(feature) == (113.6, yc)
        pad = child(feature, "pad")
        assert field(pad, "net") == SIGNAL and xy(pad, "size") == (1.5, 1.5)
        assert set(child(pad, "layers")[1:]) == {"F.Cu", "F.Mask"}


def decode_qr(svg, yc):
    # Rasterise the exported copper + silk overlay in memory. Decode with an independent reader.
    import ctypes as c
    import ctypes.util
    from io import BytesIO
    import subprocess
    from PIL import Image
    try:
        import resvg_py
        import zxingcpp
    except ImportError:
        pass
    else:
        raw = resvg_py.svg_to_bytes(svg_path=str(svg), width=3450, dpi=96, background="white")
        bitmap = Image.open(BytesIO(raw)).convert("L")
        roi = bitmap.crop((370, int(yc * 30) - 130, 632, int(yc * 30) + 130))
        codes = zxingcpp.read_barcodes(roi.point(lambda v: 255 if v >= 155 else 0))
        assert len(codes) == 1, (svg, len(codes))
        return codes[0].text
    raw = subprocess.check_output(["inkscape", str(svg), "--export-width=3450", "--export-type=png", "--export-filename=-"])
    bitmap = Image.open(BytesIO(raw)).convert("L")
    roi = bitmap.crop((370, int(yc * 30) - 130, 632, int(yc * 30) + 130))
    data = roi.point(lambda x: 255 if x >= 155 else 0).tobytes()
    lib = c.CDLL(ctypes.util.find_library("zbar") or "libzbar.so.0")
    ptr = c.c_void_p
    def fn(name, result, *args):
        f = getattr(lib, "zbar_" + name)
        f.argtypes, f.restype = args, result
        return f
    scanner = fn("image_scanner_create", ptr)()
    img = fn("image_create", ptr)()
    assert img and scanner
    try:
        fn("image_set_size", None, ptr, c.c_uint, c.c_uint)(img, roi.width, roi.height)
        fn("image_set_format", None, ptr, c.c_ulong)(img, int.from_bytes(b"Y800", "little"))
        fn("image_set_data", None, ptr, c.c_char_p, c.c_ulong, ptr)(img, data, len(data), None)
        count = fn("scan_image", c.c_int, ptr, ptr)(scanner, img)
        assert count == 1, (svg, count)
        first = fn("image_first_symbol", ptr, ptr)(img)
        assert first
        return fn("symbol_get_data", c.c_char_p, ptr)(first).decode("ascii")
    finally:
        fn("image_destroy", None, ptr)(img)
        fn("image_scanner_destroy", None, ptr)(scanner)



def check_smasks(folder, name, yc, diameter):
    """Compare both KiCad mask exports with the five connector pads and optional E electrode."""
    patterns = {(.25, round(yc-5.05,4), 5.2, round(yc-3.175,4)),
                (.25, round(yc+3.175,4), 5.2, round(yc+5.05,4))}
    for side, end in [('front', '_mask.svg'), ('back','_mask_back.svg')]:
        svg = ET.parse(folder / (name + end))
        openings = []
        for line in svg.findall('.//{*}path'):
            if 'stroke:none' not in line.get('style', ''):
                continue
            nums = list(map(float, re.findall(r'-?\d+\.\d+', line.get('d',''))))
            assert len(nums) == 8
            openings.append((min(nums[::2]), min(nums[1::2]), max(nums[::2]), max(nums[1::2])))
        expected = set(patterns)
        if side == 'front':
            expected.add((.25,yc-.8,2.75,yc+.8))
        assert set(openings) == expected and len(openings) == len(expected)
        circles = [tuple(float(c.get(k)) for k in ('cx','cy','r')) for c in svg.findall('.//{*}circle')
                   if float(c.get('r')) > .15 + 1e-4]
        assert circles == ([(113.6,yc,.75)] if not diameter and side=='front' else [])


def check_fitting(pcb, yc):
    """All distances measured from the KiCad data. Alignment and material shrinkage are not modelled."""
    j1 = next(f for f in nodes(pcb, 'footprint') if child(f, 'property')[2]=='J1')
    assert not nodes(j1, 'fp_line')
    assert xy(child(j1,'property')) == (7.6,0)
    assert all(field(t,'layer') not in {'F.SilkS','B.SilkS'} for t in nodes(j1, 'fp_rect'))
    assert all(xy(g)[0] > 11 for g in nodes(pcb, 'gr_text'))
    assert all(xy(g,'start')[0] > 11 for g in nodes(pcb, 'gr_rect'))
    assert all(xy(g,'start')[0] > 11 for g in nodes(pcb,'gr_line') if 'SilkS' in field(g,'layer'))
    assert { (xy(a,'start'), xy(a,'end')) for a in nodes(j1, 'fp_rect') if field(a, 'layer') == 'F.Fab'} == {
        ((-9.525,-4.7625),(0,4.7625)), ((0,3.7465),(4.7498,4.7625)),
        ((0,-4.7625),(4.7498,-3.7465)), ((0,-.254),(1.905,.254))}
    vias=nodes(pcb,'via')
    assert all(float(field(v,'size'))==.6 and float(field(v,'drill'))==.3 for v in vias)
    tabs=nodes(j1,'pad')
    openings=[]
    for t in tabs:
        x,y=xy(t)
        w,h=xy(t,'size')
        assert (w,h) == ((2.5,1.6) if t[1]=='1' else (4.95,1.875))
        openings.append((x,y,w/2,h/2))
    assert sorted(tuple(child(t, 'layers')[1:]) for t in tabs) == [('B.Cu','B.Mask')]*2+[('F.Cu','F.Mask')]*3
    def gap(x,y,hx,hy,v):
        vx,vy=xy(v)
        return math.hypot(max(abs(x-vx)-hx,0), max(abs(y-vy+yc)-hy,0))-float(field(v,'size'))/2
    closest=min(gap(*op,v) for op in openings for v in vias)
    assert closest > .14999
    xg,yg,hx,hy=next(a for a in openings if a[1]>0)
    body_max=25.4*(.375+.005)/2
    leg_min=25.4*((.375-.005)/2-(.040+.005))
    toe=25.4*(.187+.010)
    x_c,y_c,hxc,hyc=next(a for a in openings if a[1]==0)
    margins=[yc-body_max, yc-(yg+hy), (yg+hy)-body_max, leg_min-(yg-hy), xg+hx-toe,
             x_c+hxc-25.4*(.075+.015), closest]
    assert min(margins)>0
    return [round(a,4) for a in margins]

def verify(name, width, diameter, decode):
    folder = BASE / name
    pcb = read_board((folder / f"{name}.kicad_pcb").read_text(encoding="utf-8"))
    erc = json.loads((folder / "erc.json").read_text(encoding="utf-8"))
    drc = json.loads((folder / "drc.json").read_text(encoding="utf-8"))
    assert all(not sh["violations"] for sh in erc["sheets"])
    assert all(not drc[k] for k in ["violations", "schematic_parity", "unconnected_items"])
    netlist = ET.parse(folder / f"{name}.net.xml")
    nets = {net.get("name"): {child.get("ref") + "." + child.get("pin") for child in net} for net in netlist.findall("nets/net")}
    assert nets == {SIGNAL: {"J1.1", "NT1.1" if diameter else "TP1.1"},
                    "GND": {"J1.2", "NT1.2"} if diameter else {"J1.2"}}
    assert float(field(child(pcb, "general"), "thickness")) == 1.6
    assert [float(field(ly, "thickness")) for ly in nodes(child(child(pcb, "setup"), "stackup"), "layer")
            if ly[1].endswith(".Cu") or ly[1].startswith("dielectric")] == [.035, .20, .018, 1.094, .018, .20, .035]
    edge = [g for g in nodes(pcb, "gr_line") if field(g, "layer") == "Edge.Cuts"]
    assert len(edge) == 4 and {xy(g, k) for g in edge for k in ("start","end")} == {(0,0),(0,width),(115,0),(115,width)}
    assert field(child(pcb,'title_block'),'rev') == 'R3'
    check_copper(pcb, width/2, diameter)
    check_smasks(folder, name, width / 2, diameter)
    clearances = check_fitting(pcb, width / 2)
    check_shields(pcb, width/2, diameter)
    assert {field(g, "layer") for g in nodes(pcb, "gr_text") if g[1] == name} == {"F.SilkS", "B.SilkS"}
    qr = decode_qr(folder / f"{name}.svg", width / 2) if decode else "skipped"
    assert not decode or qr == name
    return [name, 115, width, diameter, "short" if diameter else "open", 3 if diameter else 4, 2, qr, 0, 0, 0, 0] + clearances


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O so assertions are active")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--qr", action="store_true")
    opts = cli.parse_args()
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(["probe", "length_mm", "width_mm", "H_diam_mm", "DC_expected", "mask_F", "mask_B",
                  "QR_decoded", "ERC", "DRC", "unconnected", "parity", "body_edge_mm",
                  "ground_pad_edge_mm", "ground_outer_mm", "ground_inner_mm", "ground_toe_mm",
                  "contact_toe_mm", "via_land_to_mask_mm"])
    for probe, wh in PROBES.items():
        out.writerow(verify(probe, *wh, opts.qr))
