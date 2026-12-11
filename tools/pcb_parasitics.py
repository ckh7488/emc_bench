#!/usr/bin/env python3
"""Standalone KiCad 10.0 PCB parasitic extractor (C_to_GND + trace L/R).

Zero external workspace dependencies (uses only Python 3.12 stdlib, numpy, shapely).

CLI usage:
    python -B tools/pcb_parasitics.py <board.kicad_pcb> --out-json <out.json>
        [--out-md <out.md>] [--plate-mm 10.0] [--eps-r 4.2]
        [--h-sub-mm 1.50] [--t-cu-mm 0.035]
"""

from __future__ import annotations

import argparse
import hashlib
import heapq
import itertools
import json
import math
import re
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterator, Sequence

import numpy as np
from shapely import make_valid
from shapely.affinity import rotate, translate
from shapely.geometry import LineString, MultiLineString, Point, Polygon, box
from shapely.ops import split as shapely_split, unary_union
from shapely.strtree import STRtree


# Physical constants
EPS0_F_M = 8.8541878188e-12
EPS0_PF_MM = EPS0_F_M * 1e9  # 8.8541878188e-3 pF/mm
MU0_H_M = 4.0 * math.pi * 1e-7
MU0_NH_MM = MU0_H_M * 1e6  # 0.4 * pi nH/mm
C0_M_S = 299792458.0
ETA0_OHM = MU0_H_M * C0_M_S  # 376.730313668 Ohm
RHO_CU_OHM_M = 1.72e-8

COPPER_LAYERS = ("F.Cu", "B.Cu")
GND_BASENAMES = {"gnd", "agnd", "dgnd", "pgnd"}
COPLANAR_MAX_GAP_MM = 3.0
CIRCLE_QUAD_SEGS = 24
ARC_STEPS = 32
PLATE_REF_15_MM = 15.0


# ---------------------------------------------------------------------------
# S-expression parser
# ---------------------------------------------------------------------------

_SEXPR_TOKEN_RE = re.compile(r'"(?:[^"\\]|\\.)*"|[()]|[^\s()]+')


def parse_sexpr(text: str) -> list[Any]:
    """Parse a KiCad S-expression document into nested Python lists."""
    root: list[Any] = []
    stack: list[list[Any]] = [root]
    for tok in _SEXPR_TOKEN_RE.findall(text):
        if tok == "(":
            node: list[Any] = []
            stack.append(node)
        elif tok == ")":
            if len(stack) <= 1:
                raise ValueError("Unbalanced ')' in S-expression")
            finished = stack.pop()
            stack[-1].append(finished)
        elif tok.startswith('"'):
            stack[-1].append(json.loads(tok))
        else:
            stack[-1].append(tok)
    if len(stack) != 1 or not root:
        raise ValueError("Unbalanced '(' or empty S-expression")
    return root[0]


def sx_children(form: Sequence[Any], tag: str) -> list[list[Any]]:
    return [item for item in form[1:] if isinstance(item, list) and item and item[0] == tag]


def sx_child(form: Sequence[Any], tag: str) -> list[Any] | None:
    for item in form[1:]:
        if isinstance(item, list) and item and item[0] == tag:
            return item
    return None


def sx_atom(form: Sequence[Any], tag: str, default: Any = None) -> Any:
    c = sx_child(form, tag)
    return c[1] if c and len(c) > 1 else default


def sx_xy(form: Sequence[Any], tag: str) -> tuple[float, float]:
    c = sx_child(form, tag)
    if not c or len(c) < 3:
        raise ValueError(f"Missing ({tag} x y) in form {form[0]!r}")
    return float(c[1]), float(c[2])


def is_gnd_net(name: str) -> bool:
    if not name:
        return False
    base = name.lstrip("/").strip().lower()
    return base in GND_BASENAMES


# ---------------------------------------------------------------------------
# Geometry helpers
# ---------------------------------------------------------------------------

def iter_polygons(geom: Any) -> Iterator[Polygon]:
    if geom is None or geom.is_empty:
        return
    gtype = geom.geom_type
    if gtype == "Polygon":
        if geom.area > 0:
            yield geom
    elif gtype in ("MultiPolygon", "GeometryCollection"):
        for sub in geom.geoms:
            yield from iter_polygons(sub)


def iter_lines(geom: Any) -> Iterator[LineString]:
    if geom is None or geom.is_empty:
        return
    gtype = geom.geom_type
    if gtype == "LineString":
        if geom.length > 0:
            yield geom
    elif gtype in ("MultiLineString", "GeometryCollection"):
        for sub in geom.geoms:
            yield from iter_lines(sub)


def safe_polygon(pts: Sequence[tuple[float, float]]) -> Any:
    if len(pts) < 3:
        return Polygon()
    poly = Polygon(pts)
    if not poly.is_valid:
        poly = make_valid(poly)
    polys = list(iter_polygons(poly))
    return unary_union(polys) if polys else Polygon()


def parse_pts(form: Sequence[Any]) -> list[tuple[float, float]]:
    pts_node = sx_child(form, "pts")
    if not pts_node:
        return []
    coords: list[tuple[float, float]] = []
    for item in pts_node[1:]:
        if isinstance(item, list) and item and item[0] == "xy" and len(item) >= 3:
            coords.append((float(item[1]), float(item[2])))
    return coords


def arc_to_linestring(
    start: tuple[float, float],
    mid: tuple[float, float],
    end: tuple[float, float],
    steps: int = ARC_STEPS,
) -> LineString:
    """Discretize a 3-point KiCad circular arc into a LineString."""
    x1, y1 = start
    x2, y2 = mid
    x3, y3 = end
    d = 2.0 * (x1 * (y2 - y3) + x2 * (y3 - y1) + x3 * (y1 - y2))
    if abs(d) < 1e-9:
        return LineString([start, mid, end])
    ux = (
        (x1 * x1 + y1 * y1) * (y2 - y3)
        + (x2 * x2 + y2 * y2) * (y3 - y1)
        + (x3 * x3 + y3 * y3) * (y1 - y2)
    ) / d
    uy = (
        (x1 * x1 + y1 * y1) * (x3 - x2)
        + (x2 * x2 + y2 * y2) * (x1 - x3)
        + (x3 * x3 + y3 * y3) * (x2 - x1)
    ) / d
    r = math.hypot(x1 - ux, y1 - uy)
    a1 = math.atan2(y1 - uy, x1 - ux)
    a2 = math.atan2(y2 - uy, x2 - ux)
    a3 = math.atan2(y3 - uy, x3 - ux)

    # Determine CCW vs CW direction passing through a2
    def norm_ccw(a: float, base: float) -> float:
        return (a - base) % (2.0 * math.pi)

    d2 = norm_ccw(a2, a1)
    d3 = norm_ccw(a3, a1)
    if d2 <= d3:
        sweep = d3
    else:
        sweep = d3 - 2.0 * math.pi

    pts = [
        (ux + r * math.cos(a1 + sweep * i / steps), uy + r * math.sin(a1 + sweep * i / steps))
        for i in range(steps + 1)
    ]
    pts[0] = start
    pts[-1] = end
    return LineString(pts)


def local_to_board(geom: Any, fp_x: float, fp_y: float, fp_rot_deg: float) -> Any:
    """Transform footprint-local geometry to board coordinates (KiCad Y-down sign convention)."""
    if fp_rot_deg != 0.0:
        geom = rotate(geom, -fp_rot_deg, origin=(0.0, 0.0))
    return translate(geom, fp_x, fp_y)


def _pad_core(hx: float, hy: float) -> Any:
    if hx > 0.0 and hy > 0.0:
        return box(-hx, -hy, hx, hy)
    if hx > 0.0 or hy > 0.0:
        return LineString([(-hx, -hy), (hx, hy)])
    return Point(0.0, 0.0)


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass
class PadItem:
    label: str
    ref: str
    pin: str
    net: str
    tech: str  # smd, thru_hole, connect
    shape_kind: str
    layers: tuple[str, ...]
    center: tuple[float, float]
    geom: Any
    size: tuple[float, float]
    drill: float = 0.0


@dataclass
class TraceItem:
    net: str
    layer: str
    width: float
    line: LineString
    is_arc: bool = False


@dataclass
class ViaItem:
    net: str
    center: tuple[float, float]
    size: float
    drill: float
    layers: tuple[str, ...]
    geom: Any


@dataclass
class BoardData:
    path: Path
    sha256: str
    generator_version: str
    outline_bbox: tuple[float, float, float, float]
    outline_area_mm2: float
    board_stackup: dict[str, Any]
    pads: list[PadItem] = field(default_factory=list)
    traces: list[TraceItem] = field(default_factory=list)
    vias: list[ViaItem] = field(default_factory=list)
    gnd_pours: dict[str, list[Polygon]] = field(default_factory=lambda: {"F.Cu": [], "B.Cu": []})
    other_pours: dict[tuple[str, str], list[Polygon]] = field(default_factory=lambda: defaultdict(list))
    all_nets: set[str] = field(default_factory=set)
    footprint_count: int = 0
    arc_count: int = 0
    segment_count: int = 0


# ---------------------------------------------------------------------------
# KiCad PCB loader
# ---------------------------------------------------------------------------

def _resolve_net_name(form: Sequence[Any], net_id_map: dict[str, str]) -> str:
    net_name = sx_atom(form, "net_name")
    if isinstance(net_name, str) and net_name:
        return net_name
    net_node = sx_child(form, "net")
    if not net_node or len(net_node) < 2:
        return ""
    if len(net_node) >= 3 and isinstance(net_node[2], str):
        return net_node[2]
    val = str(net_node[1])
    if val in net_id_map:
        return net_id_map[val]
    # KiCad 10 stores net name directly as (net "/GND")
    if val == "0" and "0" in net_id_map:
        return ""
    return val


def _expand_copper_layers(layer_tokens: Sequence[str]) -> tuple[str, ...]:
    out: list[str] = []
    for tok in layer_tokens:
        if tok == "*.Cu":
            for lyr in COPPER_LAYERS:
                if lyr not in out:
                    out.append(lyr)
        elif tok in COPPER_LAYERS and tok not in out:
            out.append(tok)
    return tuple(out)


def _parse_pad(
    pad_form: list[Any],
    ref: str,
    fp_x: float,
    fp_y: float,
    fp_rot: float,
    net_id_map: dict[str, str],
) -> PadItem | None:
    if len(pad_form) < 4:
        return None
    pin = str(pad_form[1])
    tech = str(pad_form[2])
    shape_kind = str(pad_form[3])
    if tech == "np_thru_hole":
        return None

    layers_node = sx_child(pad_form, "layers")
    layers = _expand_copper_layers(layers_node[1:] if layers_node else [])
    if not layers:
        return None

    net = _resolve_net_name(pad_form, net_id_map)
    w, h = sx_xy(pad_form, "size")
    at_node = sx_child(pad_form, "at")
    if not at_node or len(at_node) < 3:
        return None
    px, py = float(at_node[1]), float(at_node[2])
    # In KiCad PCB files, pad angle is absolute while (px, py) is footprint-local
    pad_rot = float(at_node[3]) if len(at_node) >= 4 else 0.0

    drill = 0.0
    drill_node = sx_child(pad_form, "drill")
    if drill_node and len(drill_node) >= 2:
        nums = []
        for tok in drill_node[1:]:
            if isinstance(tok, str):
                try:
                    nums.append(float(tok))
                except ValueError:
                    pass
        if nums:
            drill = max(nums)

    if shape_kind == "circle":
        geom = Point(0.0, 0.0).buffer(max(w, h) / 2.0, quad_segs=CIRCLE_QUAD_SEGS)
    elif shape_kind == "rect":
        geom = box(-w / 2.0, -h / 2.0, w / 2.0, h / 2.0)
    elif shape_kind in ("roundrect", "oval"):
        rratio = float(sx_atom(pad_form, "roundrect_rratio", 0.25)) if shape_kind == "roundrect" else 0.5
        radius = min(w, h) * min(max(rratio, 0.0), 0.5)
        hx = max(0.0, w / 2.0 - radius)
        hy = max(0.0, h / 2.0 - radius)
        geom = _pad_core(hx, hy).buffer(radius, quad_segs=CIRCLE_QUAD_SEGS) if radius > 0 else box(-w / 2.0, -h / 2.0, w / 2.0, h / 2.0)
    elif shape_kind == "custom":
        parts = [box(-w / 2.0, -h / 2.0, w / 2.0, h / 2.0)] if (w > 0 and h > 0) else []
        prim_node = sx_child(pad_form, "primitives")
        if prim_node:
            for pitem in prim_node[1:]:
                if not isinstance(pitem, list) or not pitem:
                    continue
                ptag = pitem[0]
                if ptag == "gr_poly":
                    parts.append(safe_polygon(parse_pts(pitem)))
                elif ptag == "gr_rect":
                    x1, y1 = sx_xy(pitem, "start")
                    x2, y2 = sx_xy(pitem, "end")
                    parts.append(box(min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)))
                elif ptag == "gr_circle":
                    cx, cy = sx_xy(pitem, "center")
                    ex, ey = sx_xy(pitem, "end")
                    parts.append(Point(cx, cy).buffer(math.hypot(ex - cx, ey - cy), quad_segs=CIRCLE_QUAD_SEGS))
                elif ptag == "gr_line":
                    p1 = sx_xy(pitem, "start")
                    p2 = sx_xy(pitem, "end")
                    sw = float(sx_atom(pitem, "width", 0.1))
                    parts.append(LineString([p1, p2]).buffer(sw / 2.0, quad_segs=8))
        geom = unary_union([g for g in parts if not g.is_empty]) if parts else box(-w / 2.0, -h / 2.0, w / 2.0, h / 2.0)
    else:
        # Trapezoid or fallback
        geom = box(-w / 2.0, -h / 2.0, w / 2.0, h / 2.0)

    center_pt = local_to_board(Point(px, py), fp_x, fp_y, fp_rot)
    cx, cy = float(center_pt.x), float(center_pt.y)
    geom_board = translate(rotate(geom, -pad_rot, origin=(0.0, 0.0)), cx, cy)
    if not geom_board.is_valid:
        geom_board = make_valid(geom_board)

    return PadItem(
        label=f"{ref}.{pin}",
        ref=ref,
        pin=pin,
        net=net,
        tech=tech,
        shape_kind=shape_kind,
        layers=layers,
        center=(cx, cy),
        geom=geom_board,
        size=(w, h),
        drill=drill,
    )


def _extract_outline(board: list[Any]) -> tuple[tuple[float, float, float, float], float]:
    geoms = []
    for item in board[1:]:
        if not isinstance(item, list) or not item:
            continue
        tag = item[0]
        if tag not in ("gr_rect", "gr_line", "gr_poly", "gr_arc", "gr_circle"):
            continue
        if sx_atom(item, "layer") != "Edge.Cuts":
            continue
        if tag == "gr_rect":
            x1, y1 = sx_xy(item, "start")
            x2, y2 = sx_xy(item, "end")
            geoms.append(box(min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)))
        elif tag == "gr_line":
            geoms.append(LineString([sx_xy(item, "start"), sx_xy(item, "end")]))
        elif tag == "gr_arc":
            geoms.append(arc_to_linestring(sx_xy(item, "start"), sx_xy(item, "mid"), sx_xy(item, "end")))
        elif tag == "gr_poly":
            geoms.append(safe_polygon(parse_pts(item)))
        elif tag == "gr_circle":
            cx, cy = sx_xy(item, "center")
            ex, ey = sx_xy(item, "end")
            geoms.append(Point(cx, cy).buffer(math.hypot(ex - cx, ey - cy), quad_segs=32))
    if not geoms:
        return (0.0, 0.0, 0.0, 0.0), 0.0
    u = unary_union(geoms)
    minx, miny, maxx, maxy = u.bounds
    area = u.area if u.area > 0 else (maxx - minx) * (maxy - miny)
    return (float(minx), float(miny), float(maxx), float(maxy)), float(area)


def _extract_stackup_meta(board: list[Any]) -> dict[str, Any]:
    meta: dict[str, Any] = {}
    gen = sx_child(board, "general")
    if gen:
        th = sx_atom(gen, "thickness")
        if th is not None:
            meta["board_thickness_mm"] = float(th)
    setup = sx_child(board, "setup")
    stackup = sx_child(setup, "stackup") if setup else None
    if stackup:
        layers_info: dict[str, Any] = {}
        for lyr in sx_children(stackup, "layer"):
            name = str(lyr[1])
            entry: dict[str, Any] = {}
            for key in ("type", "material"):
                v = sx_atom(lyr, key)
                if v is not None:
                    entry[key] = v
            for key in ("thickness", "epsilon_r", "loss_tangent"):
                v = sx_atom(lyr, key)
                if v is not None:
                    entry[key] = float(v)
            layers_info[name] = entry
        meta["layers"] = layers_info
    return meta


def load_kicad_pcb(pcb_path: Path) -> BoardData:
    raw_bytes = pcb_path.read_bytes()
    sha256 = hashlib.sha256(raw_bytes).hexdigest()
    board = parse_sexpr(raw_bytes.decode("utf-8-sig"))
    if not board or board[0] != "kicad_pcb":
        raise ValueError(f"Not a valid KiCad PCB file: {pcb_path}")

    gen_ver = str(sx_atom(board, "generator_version", "unknown"))
    outline_bbox, outline_area = _extract_outline(board)
    stackup_meta = _extract_stackup_meta(board)

    # Top-level (net id "name") table (KiCad 7/8/9 compatibility)
    net_id_map: dict[str, str] = {}
    all_nets: set[str] = set()
    for net_node in sx_children(board, "net"):
        if len(net_node) >= 3:
            nid, nname = str(net_node[1]), str(net_node[2])
            net_id_map[nid] = nname
            if nname:
                all_nets.add(nname)

    data = BoardData(
        path=pcb_path,
        sha256=sha256,
        generator_version=gen_ver,
        outline_bbox=outline_bbox,
        outline_area_mm2=outline_area,
        board_stackup=stackup_meta,
        all_nets=all_nets,
    )

    # Footprints & pads
    for idx, fp in enumerate(sx_children(board, "footprint")):
        data.footprint_count += 1
        ref = ""
        for prop in sx_children(fp, "property"):
            if len(prop) >= 3 and prop[1] == "Reference":
                ref = str(prop[2])
                break
        if not ref:
            # Legacy KiCad 7 fp_text reference fallback
            for ft in sx_children(fp, "fp_text"):
                if len(ft) >= 3 and ft[1] == "reference":
                    ref = str(ft[2])
                    break
        if not ref:
            ref = f"FP{idx}"

        at_node = sx_child(fp, "at")
        if not at_node or len(at_node) < 3:
            continue
        fp_x, fp_y = float(at_node[1]), float(at_node[2])
        fp_rot = float(at_node[3]) if len(at_node) >= 4 else 0.0

        for pad_form in sx_children(fp, "pad"):
            pad = _parse_pad(pad_form, ref, fp_x, fp_y, fp_rot, net_id_map)
            if pad is not None:
                data.pads.append(pad)
                if pad.net:
                    data.all_nets.add(pad.net)

    # Copper segments
    for seg in sx_children(board, "segment"):
        layer = str(sx_atom(seg, "layer", ""))
        if layer not in COPPER_LAYERS:
            continue
        p1 = sx_xy(seg, "start")
        p2 = sx_xy(seg, "end")
        if p1 == p2:
            continue
        width = float(sx_atom(seg, "width", 0.25))
        net = _resolve_net_name(seg, net_id_map)
        data.traces.append(TraceItem(net=net, layer=layer, width=width, line=LineString([p1, p2]), is_arc=False))
        data.segment_count += 1
        if net:
            data.all_nets.add(net)

    # Copper arcs
    for arc in sx_children(board, "arc"):
        layer = str(sx_atom(arc, "layer", ""))
        if layer not in COPPER_LAYERS:
            continue
        p1 = sx_xy(arc, "start")
        pm = sx_xy(arc, "mid")
        p2 = sx_xy(arc, "end")
        width = float(sx_atom(arc, "width", 0.25))
        net = _resolve_net_name(arc, net_id_map)
        line = arc_to_linestring(p1, pm, p2)
        if line.length > 0:
            data.traces.append(TraceItem(net=net, layer=layer, width=width, line=line, is_arc=True))
            data.arc_count += 1
            if net:
                data.all_nets.add(net)

    # Vias
    for via in sx_children(board, "via"):
        at = sx_xy(via, "at")
        size = float(sx_atom(via, "size", 0.6))
        drill = float(sx_atom(via, "drill", 0.3))
        layers_node = sx_child(via, "layers")
        layers = _expand_copper_layers(layers_node[1:] if layers_node else COPPER_LAYERS)
        if not layers:
            layers = COPPER_LAYERS
        net = _resolve_net_name(via, net_id_map)
        geom = Point(at).buffer(size / 2.0, quad_segs=CIRCLE_QUAD_SEGS)
        data.vias.append(ViaItem(net=net, center=at, size=size, drill=drill, layers=layers, geom=geom))
        if net:
            data.all_nets.add(net)

    # Zones (filled polygons)
    for zone in sx_children(board, "zone"):
        if sx_child(zone, "keepout") is not None:
            continue
        net = _resolve_net_name(zone, net_id_map)
        if net:
            data.all_nets.add(net)
        default_layer = str(sx_atom(zone, "layer", ""))
        for fill in sx_children(zone, "filled_polygon"):
            flayer = str(sx_atom(fill, "layer", default_layer))
            if flayer not in COPPER_LAYERS:
                continue
            poly = safe_polygon(parse_pts(fill))
            for reg in iter_polygons(poly):
                if is_gnd_net(net):
                    data.gnd_pours[flayer].append(reg)
                elif net:
                    data.other_pours[(net, flayer)].append(reg)

    return data


# ---------------------------------------------------------------------------
# Electromagnetic formulas
# ---------------------------------------------------------------------------

def microstrip_params(w_mm: float, h_mm: float, eps_r: float, t_mm: float) -> tuple[float, float, float, float]:
    """Hammerstad-Jensen microstrip parameters with finite thickness correction.

    Returns: (Z0_ohm, eps_eff, C_prime_pF_per_mm, L_prime_nH_per_mm)
    """
    w = max(w_mm, 0.01)
    h = max(h_mm, 0.05)
    t = max(t_mm, 0.0)
    u = w / h

    if t > 0.0:
        th = t / h
        coth_term = 1.0 / math.tanh(math.sqrt(6.517 * u))
        du1 = (th / math.pi) * math.log(1.0 + (4.0 * math.e) / (th * coth_term * coth_term))
        dur = 0.5 * du1 * (1.0 + 1.0 / math.cosh(math.sqrt(max(eps_r - 1.0, 0.0))))
    else:
        dur = 0.0

    ur = u + dur
    a = (
        1.0
        + (1.0 / 49.0) * math.log((ur**4 + (ur / 52.0) ** 2) / (ur**4 + 0.432))
        + (1.0 / 18.7) * math.log(1.0 + (ur / 18.1) ** 3)
    )
    b = 0.564 * ((eps_r - 0.9) / (eps_r + 3.0)) ** 0.053
    eps_eff = (eps_r + 1.0) / 2.0 + ((eps_r - 1.0) / 2.0) * (1.0 + 10.0 / ur) ** (-a * b)

    fu = 6.0 + (2.0 * math.pi - 6.0) * math.exp(-((30.666 / ur) ** 0.7528))
    z0_air = (ETA0_OHM / (2.0 * math.pi)) * math.log(fu / ur + math.sqrt(1.0 + (2.0 / ur) ** 2))
    z0_ms = z0_air / math.sqrt(eps_eff)

    c_prime_pf_mm = (math.sqrt(eps_eff) / (C0_M_S * z0_ms)) * 1e9
    l_prime_nh_mm = (z0_ms * math.sqrt(eps_eff) / C0_M_S) * 1e6
    return z0_ms, eps_eff, c_prime_pf_mm, l_prime_nh_mm


def agm_k_ratio(k: float) -> float:
    """Compute K(k) / K(k') via the arithmetic-geometric mean."""
    k = max(min(k, 1.0 - 1e-12), 1e-12)
    if k < 1e-7:
        return math.pi / (2.0 * math.log(4.0 / k))

    def _agm(a: float, b: float) -> float:
        while abs(a - b) > 1e-14:
            a, b = 0.5 * (a + b), math.sqrt(a * b)
        return a

    kp = math.sqrt(1.0 - k * k)
    return _agm(1.0, k) / _agm(1.0, kp)


def cpwg_excess_pf_mm(w_mm: float, s_mm: float, h_mm: float, eps_r: float, t_mm: float) -> float:
    """Both-sides coplanar excess capacitance (C'_cpwg - C'_ms) over microstrip [pF/mm]."""
    w = max(w_mm, 0.05)
    s = max(s_mm, 0.05)
    k0 = w / (w + 2.0 * s)
    arg1 = math.pi * w / (4.0 * h_mm)
    arg2 = math.pi * (w + 2.0 * s) / (4.0 * h_mm)
    k3 = math.tanh(arg1) / math.tanh(arg2) if arg2 < 20.0 else math.tanh(arg1)
    c_cpwg = 2.0 * EPS0_PF_MM * (agm_k_ratio(k0) + eps_r * agm_k_ratio(k3)) + 2.0 * EPS0_PF_MM * (t_mm / s)
    _, _, c_ms, _ = microstrip_params(w, h_mm, eps_r, t_mm)
    return max(0.0, c_cpwg - c_ms)


def cpw_unbacked_pf_mm(w_mm: float, s_mm: float, h_mm: float, eps_r: float, t_mm: float) -> float:
    """Both-sides unbacked finite-substrate CPW capacitance [pF/mm] (Ghione & Naldi)."""
    w = max(w_mm, 0.05)
    s = max(s_mm, 0.05)
    k0 = w / (w + 2.0 * s)
    arg1 = math.pi * w / (4.0 * h_mm)
    arg2 = math.pi * (w + 2.0 * s) / (4.0 * h_mm)
    if arg2 > 300.0:
        k1 = math.exp(arg1 - arg2)
    else:
        k1 = math.sinh(arg1) / math.sinh(arg2)
    return (
        EPS0_PF_MM * (4.0 * agm_k_ratio(k0) + 2.0 * (eps_r - 1.0) * agm_k_ratio(k1))
        + 2.0 * EPS0_PF_MM * (t_mm / s)
    )


def pad_opp_cap_pf(area_mm2: float, perim_mm: float, h_mm: float, eps_r: float, t_mm: float) -> float:
    """Parallel-plate + microstrip-edge perimeter fringing capacitance of a pad over opposite GND."""
    if area_mm2 <= 1e-9:
        return 0.0
    c_pp = EPS0_PF_MM * eps_r * area_mm2 / h_mm
    w_eq = max(2.0 * math.sqrt(area_mm2 / math.pi), 0.1)
    _, _, c_ms_eq, _ = microstrip_params(w_eq, h_mm, eps_r, t_mm)
    c_edge_per_mm = max(0.0, 0.5 * (c_ms_eq - EPS0_PF_MM * eps_r * w_eq / h_mm))
    return c_pp + perim_mm * c_edge_per_mm


def air_trace_cap_pf_mm(w_mm: float, d_eff_mm: float) -> float:
    """Microstrip-in-air capacitance per mm over a distant conducting plane at d_eff."""
    w = max(w_mm, 0.02)
    d = max(d_eff_mm, 0.1)
    arg = 8.0 * d / w + w / (4.0 * d)
    return 2.0 * math.pi * EPS0_PF_MM / math.log(max(arg, 1.05))


def air_trace_ind_nh_mm(w_mm: float, d_ret_mm: float) -> float:
    """Trace inductance per mm over an air return plane at d_ret."""
    w = max(w_mm, 0.02)
    d = max(d_ret_mm, 0.1)
    arg = 8.0 * d / w + w / (4.0 * d)
    return (MU0_NH_MM / (2.0 * math.pi)) * math.log(max(arg, 1.05))


def disk_over_plate_cap_pf(area_mm2: float, d_eff_mm: float) -> float:
    """Capacitance of a flat conductive island of area A at height d_eff above an infinite plane.

    Uses exact method-of-images Maxwell disk formula for r_eq < 2.5*d_eff:
        C = 8 * eps0 * r_eq / (1 - (2/pi) * atan(r_eq / (2*d_eff)))
    and Kirchhoff circular-disk-over-plane asymptotic formula for r_eq >= 2.5*d_eff:
        C = eps0 * pi * r_eq^2 / d_eff + 2 * eps0 * r_eq * (ln(8*pi*r_eq / d_eff) - 1)
    """
    if area_mm2 <= 1e-9:
        return 0.0
    r_eq = math.sqrt(area_mm2 / math.pi)
    d = max(d_eff_mm, 0.1)
    if r_eq < 2.5 * d:
        denom = max(1.0 - (2.0 / math.pi) * math.atan(r_eq / (2.0 * d)), 0.05)
        return 8.0 * EPS0_PF_MM * r_eq / denom
    c_kirch = EPS0_PF_MM * math.pi * r_eq * r_eq / d + 2.0 * EPS0_PF_MM * r_eq * (
        math.log(8.0 * math.pi * r_eq / d) - 1.0
    )
    return max(c_kirch, 8.0 * EPS0_PF_MM * r_eq)


def via_inductance_nh(h_sub_mm: float, d_drill_mm: float) -> float:
    """Standard plated-through via inductance [nH]."""
    d = max(d_drill_mm, 0.15)
    return 0.2 * h_sub_mm * (math.log(4.0 * h_sub_mm / d) + 1.0)


def via_barrel_cap_pf(h_sub_mm: float, eps_r: float, r_barrel_mm: float, r_antipad_mm: float) -> float:
    """Coaxial barrel-to-antipad capacitance through opposite/surrounding GND pour [pF]."""
    rb = max(r_barrel_mm, 0.075)
    ra = max(r_antipad_mm, rb * 1.15)
    return 2.0 * math.pi * EPS0_PF_MM * eps_r * h_sub_mm / math.log(ra / rb)


# ---------------------------------------------------------------------------
# Same-layer coplanar capacitance helper
# ---------------------------------------------------------------------------

def _coplanar_trace_cap_pf(
    line: LineString,
    width: float,
    gnd_same: Any,
    gnd_opp: Any,
    h_sub: float,
    eps_r: float,
    t_cu: float,
    max_gap: float = COPLANAR_MAX_GAP_MM,
) -> float:
    """Integrate left and right coplanar capacitance to same-layer GND within max_gap."""
    if gnd_same is None or gnd_same.is_empty or line.is_empty:
        return 0.0
    if line.distance(gnd_same) > max_gap + width / 2.0:
        return 0.0

    # Clip gnd_same locally to speed up per-sample queries
    local_box = box(*line.bounds).buffer(max_gap + width + 0.5)
    local_gnd = gnd_same.intersection(local_box)
    if local_gnd.is_empty:
        return 0.0

    c_total = 0.0
    coords = list(line.coords)
    for p1, p2 in itertools.pairwise(coords):
        dx, dy = p2[0] - p1[0], p2[1] - p1[1]
        seg_len = math.hypot(dx, dy)
        if seg_len < 1e-6:
            continue
        n_steps = max(1, int(math.ceil(seg_len / 1.0)))
        dl = seg_len / n_steps
        tx, ty = dx / seg_len, dy / seg_len
        nx, ny = -ty, tx  # unit left normal

        for k in range(n_steps):
            frac = (k + 0.5) / n_steps
            mx = p1[0] + dx * frac
            my = p1[1] + dy * frac
            mid_pt = Point(mx, my)
            backed = (gnd_opp is not None) and (not gnd_opp.is_empty) and gnd_opp.contains(mid_pt)

            for sign in (1.0, -1.0):
                ex = mx + sign * (width * 0.5) * nx
                ey = my + sign * (width * 0.5) * ny
                far_x = mx + sign * (width * 0.5 + max_gap) * nx
                far_y = my + sign * (width * 0.5 + max_gap) * ny
                ray = LineString([(ex, ey), (far_x, far_y)])
                hit = local_gnd.intersection(ray)
                if hit.is_empty:
                    continue
                gap = Point(ex, ey).distance(hit)
                if gap <= max_gap:
                    s_eff = max(gap, 0.05)
                    if backed:
                        c_per_mm = 0.5 * cpwg_excess_pf_mm(width, s_eff, h_sub, eps_r, t_cu)
                    else:
                        c_per_mm = 0.5 * cpw_unbacked_pf_mm(width, s_eff, h_sub, eps_r, t_cu)
                    c_total += dl * c_per_mm
    return c_total


def _coplanar_pad_cap_pf(
    pad_poly: Polygon,
    exclude_geom: Any,
    gnd_same: Any,
    gnd_opp: Any,
    h_sub: float,
    eps_r: float,
    t_cu: float,
    max_gap: float = COPLANAR_MAX_GAP_MM,
) -> float:
    """Integrate coplanar edge capacitance around exposed perimeter of a pad polygon."""
    if gnd_same is None or gnd_same.is_empty or pad_poly.is_empty:
        return 0.0
    if pad_poly.distance(gnd_same) > max_gap:
        return 0.0

    local_box = box(*pad_poly.bounds).buffer(max_gap + 0.5)
    local_gnd = gnd_same.intersection(local_box)
    if local_gnd.is_empty:
        return 0.0

    w_eq = max(2.0 * math.sqrt(pad_poly.area / math.pi), 0.2)
    ring = pad_poly.exterior
    perim = ring.length
    if perim < 1e-6:
        return 0.0

    n_samples = max(8, min(64, int(math.ceil(perim / 0.5))))
    ds = perim / n_samples
    c_total = 0.0

    for k in range(n_samples):
        d0 = k * ds
        d1 = (k + 1) * ds
        p0 = ring.interpolate(d0)
        p1 = ring.interpolate(d1)
        pm = ring.interpolate(0.5 * (d0 + d1))
        if exclude_geom is not None and not exclude_geom.is_empty and exclude_geom.contains(pm):
            continue

        # Outward normal along exterior ring (check sign by stepping slightly)
        tx, ty = p1.x - p0.x, p1.y - p0.y
        tlen = math.hypot(tx, ty)
        if tlen < 1e-9:
            continue
        nx, ny = -ty / tlen, tx / tlen
        test_pt = Point(pm.x + 0.02 * nx, pm.y + 0.02 * ny)
        if pad_poly.contains(test_pt):
            nx, ny = -nx, -ny

        ray = LineString([(pm.x, pm.y), (pm.x + max_gap * nx, pm.y + max_gap * ny)])
        hit = local_gnd.intersection(ray)
        if hit.is_empty:
            continue
        gap = pm.distance(hit)
        if gap <= max_gap:
            s_eff = max(gap, 0.05)
            backed = (gnd_opp is not None) and (not gnd_opp.is_empty) and gnd_opp.contains(pm)
            if backed:
                c_per_mm = 0.5 * cpwg_excess_pf_mm(w_eq, s_eff, h_sub, eps_r, t_cu)
            else:
                c_per_mm = 0.5 * cpw_unbacked_pf_mm(w_eq, s_eff, h_sub, eps_r, t_cu)
            c_total += ds * c_per_mm

    return c_total


# ---------------------------------------------------------------------------
# Trace connectivity graph & branch extraction
# ---------------------------------------------------------------------------

def _round_pt(pt: tuple[float, float], ndigits: int = 4) -> tuple[float, float]:
    return (round(pt[0], ndigits), round(pt[1], ndigits))


def _segment_electrical(
    line: LineString,
    layer: str,
    width: float,
    gnd_opp: Any,
    h_sub: float,
    eps_r: float,
    t_cu: float,
    plate_mm: float,
) -> tuple[float, float, float, float]:
    """Return (length_mm, over_gnd_mm, L_nH, R_dc_ohm) for a trace piece."""
    length = float(line.length)
    if length <= 1e-9:
        return 0.0, 0.0, 0.0, 0.0
    over_gnd = float(line.intersection(gnd_opp).length) if (gnd_opp is not None and not gnd_opp.is_empty) else 0.0
    over_gnd = min(over_gnd, length)
    unshielded = max(0.0, length - over_gnd)

    _, _, _, l_ms = microstrip_params(width, h_sub, eps_r, t_cu)
    d_ret = plate_mm if layer == "B.Cu" else (plate_mm + h_sub)
    l_air = air_trace_ind_nh_mm(width, d_ret)

    l_nh = over_gnd * l_ms + unshielded * l_air
    r_ohm = RHO_CU_OHM_M * (length * 1e-3) / (max(width, 0.01) * 1e-3 * max(t_cu, 1e-4) * 1e-3)
    return length, over_gnd, l_nh, r_ohm


@dataclass
class _GraphEdge:
    length_mm: float
    over_gnd_mm: float
    width_len_mm2: float
    l_nh: float
    r_ohm: float
    via_count: int


def _extract_net_branches(
    pads: Sequence[PadItem],
    traces: Sequence[TraceItem],
    vias: Sequence[ViaItem],
    gnd_all: dict[str, Any],
    h_sub: float,
    eps_r: float,
    t_cu: float,
    plate_mm: float,
) -> dict[str, Any]:
    """Build per-net connectivity graph and extract routed totals + pin-to-pin branches."""
    # Per-layer split points: trace endpoints, via centers, pad centers
    split_pts_by_layer: dict[str, list[Point]] = {lyr: [] for lyr in COPPER_LAYERS}
    for tr in traces:
        coords = list(tr.line.coords)
        split_pts_by_layer[tr.layer].append(Point(coords[0]))
        split_pts_by_layer[tr.layer].append(Point(coords[-1]))
    for via in vias:
        for lyr in via.layers:
            split_pts_by_layer[lyr].append(Point(via.center))
    for pad in pads:
        for lyr in pad.layers:
            split_pts_by_layer[lyr].append(Point(pad.center))

    # Build adjacency graph: node = (layer, (rx, ry)) or ("PAD", label)
    adj: dict[Any, list[tuple[Any, _GraphEdge]]] = defaultdict(list)

    def add_edge(u: Any, v: Any, edge: _GraphEdge) -> None:
        if u == v:
            return
        adj[u].append((v, edge))
        adj[v].append((u, edge))

    # Deduplicate overlapping segments while preserving per-segment widths & totals
    total_length = 0.0
    total_over_gnd = 0.0
    total_width_len = 0.0
    total_l_nh = 0.0
    total_r_ohm = 0.0
    min_width = float("inf")

    seen_lines_by_layer: dict[str, Any] = {lyr: None for lyr in COPPER_LAYERS}
    layer_vertices: dict[str, set[tuple[float, float]]] = {lyr: set() for lyr in COPPER_LAYERS}

    for tr in traces:
        lyr = tr.layer
        opp = "B.Cu" if lyr == "F.Cu" else "F.Cu"
        gnd_opp = gnd_all[opp]
        min_width = min(min_width, tr.width)

        # Avoid counting exact overlapping duplicate trace segments twice in totals
        unique_geom = tr.line if seen_lines_by_layer[lyr] is None else tr.line.difference(seen_lines_by_layer[lyr])
        seen_lines_by_layer[lyr] = tr.line if seen_lines_by_layer[lyr] is None else unary_union([seen_lines_by_layer[lyr], tr.line])
        for uline in iter_lines(unique_geom):
            ulen, uov, ul, ur = _segment_electrical(uline, lyr, tr.width, gnd_opp, h_sub, eps_r, t_cu, plate_mm)
            total_length += ulen
            total_over_gnd += uov
            total_width_len += ulen * tr.width
            total_l_nh += ul
            total_r_ohm += ur

        # Find interior points on tr.line to split at T-junctions / vias / pads
        line = tr.line
        cut_dists: list[float] = [0.0, line.length]
        for pt in split_pts_by_layer[lyr]:
            if line.distance(pt) < 1e-3:
                d = line.project(pt)
                if 1e-4 < d < line.length - 1e-4:
                    cut_dists.append(d)
        cut_dists = sorted(set(round(d, 5) for d in cut_dists))

        # Slice line along cut_dists
        for d0, d1 in itertools.pairwise(cut_dists):
            if d1 - d0 < 1e-6:
                continue
            p_start = line.interpolate(d0)
            p_end = line.interpolate(d1)
            if not tr.is_arc:
                sub_line = LineString([(p_start.x, p_start.y), (p_end.x, p_end.y)])
            else:
                # Sample intermediate points along arc slice
                n_s = max(2, int(math.ceil((d1 - d0) / 0.5)))
                sub_pts = [line.interpolate(d0 + (d1 - d0) * i / n_s) for i in range(n_s + 1)]
                sub_line = LineString([(p.x, p.y) for p in sub_pts])

            slen, sov, sl, sr = _segment_electrical(sub_line, lyr, tr.width, gnd_opp, h_sub, eps_r, t_cu, plate_mm)
            u_pt = _round_pt((p_start.x, p_start.y))
            v_pt = _round_pt((p_end.x, p_end.y))
            layer_vertices[lyr].add(u_pt)
            layer_vertices[lyr].add(v_pt)
            add_edge(
                (lyr, u_pt),
                (lyr, v_pt),
                _GraphEdge(
                    length_mm=slen,
                    over_gnd_mm=sov,
                    width_len_mm2=slen * tr.width,
                    l_nh=sl,
                    r_ohm=sr,
                    via_count=0,
                ),
            )

    # Connect vias across layers
    for via in vias:
        l_via = via_inductance_nh(h_sub, via.drill)
        total_l_nh += l_via
        if "F.Cu" in via.layers and "B.Cu" in via.layers:
            vp = _round_pt(via.center)
            layer_vertices["F.Cu"].add(vp)
            layer_vertices["B.Cu"].add(vp)
            add_edge(
                ("F.Cu", vp),
                ("B.Cu", vp),
                _GraphEdge(length_mm=0.0, over_gnd_mm=0.0, width_len_mm2=0.0, l_nh=l_via, r_ohm=0.0, via_count=1),
            )
            # Also snap to any vertex inside via pad
            v_buf = via.geom.buffer(0.02)
            for lyr in COPPER_LAYERS:
                for pt in list(layer_vertices[lyr]):
                    if pt != vp and v_buf.contains(Point(pt)):
                        add_edge(
                            (lyr, vp),
                            (lyr, pt),
                            _GraphEdge(0.0, 0.0, 0.0, 0.0, 0.0, 0),
                        )

    # Connect pads to graph vertices: prefer exact pad center so branch lengths are pad-center-to-pad-center
    pad_nodes: list[str] = []
    for pad in pads:
        pnode = ("PAD", pad.label)
        pad_nodes.append(pad.label)
        p_buf = pad.geom.buffer(0.02)
        cx, cy = pad.center
        for lyr in pad.layers:
            center_hits = [
                pt for pt in layer_vertices[lyr] if math.hypot(pt[0] - cx, pt[1] - cy) <= 0.02
            ]
            if center_hits:
                best_pt = min(center_hits, key=lambda pt: math.hypot(pt[0] - cx, pt[1] - cy))
                add_edge(pnode, (lyr, best_pt), _GraphEdge(0.0, 0.0, 0.0, 0.0, 0.0, 0))
            else:
                inside = [pt for pt in layer_vertices[lyr] if p_buf.contains(Point(pt))]
                if inside:
                    best_pt = min(inside, key=lambda pt: math.hypot(pt[0] - cx, pt[1] - cy))
                    add_edge(pnode, (lyr, best_pt), _GraphEdge(0.0, 0.0, 0.0, 0.0, 0.0, 0))

    # Shortest-path helper between two pad nodes
    def shortest_pad_path(src_label: str, dst_label: str) -> dict[str, Any] | None:
        src = ("PAD", src_label)
        dst = ("PAD", dst_label)
        if src not in adj or dst not in adj:
            return None
        # Dijkstra on length_mm (tie-break on l_nh)
        pq: list[tuple[float, float, int, Any]] = [(0.0, 0.0, 0, src)]
        best: dict[Any, tuple[float, float]] = {src: (0.0, 0.0)}
        parent: dict[Any, tuple[Any, _GraphEdge]] = {}
        counter = itertools.count(1)

        while pq:
            dist, l_acc, _, u = heapq.heappop(pq)
            if u == dst:
                break
            if (dist, l_acc) > best.get(u, (float("inf"), float("inf"))):
                continue
            for v, edge in adj[u]:
                # Do not route *through* an unrelated intermediate PAD when computing direct branch?
                # Wait: allow routing through pads only if needed; we pick MST branches below!
                nd = dist + edge.length_mm
                nl = l_acc + edge.l_nh
                if (nd, nl) < best.get(v, (float("inf"), float("inf"))):
                    best[v] = (nd, nl)
                    parent[v] = (u, edge)
                    heapq.heappush(pq, (nd, nl, next(counter), v))

        if dst not in parent:
            return None

        # Reconstruct path stats
        cur = dst
        plen = 0.0
        pov = 0.0
        pwl = 0.0
        pl = 0.0
        pr = 0.0
        pvias = 0
        while cur != src:
            prev, edge = parent[cur]
            plen += edge.length_mm
            pov += edge.over_gnd_mm
            pwl += edge.width_len_mm2
            pl += edge.l_nh
            pr += edge.r_ohm
            pvias += edge.via_count
            cur = prev

        return {
            "from_pad": src_label,
            "to_pad": dst_label,
            "length_mm": round(plen, 4),
            "mean_width_mm": round(pwl / plen, 4) if plen > 1e-9 else 0.0,
            "over_gnd_frac": round(pov / plen, 4) if plen > 1e-9 else 0.0,
            "via_count": pvias,
            "L_nH": round(pl, 4),
            "R_dc_ohm": round(pr, 5),
            "over_10mm": plen > 10.0,
        }

    # Extract non-redundant pin-to-pin branches via Kruskal MST over pad-pair shortest paths
    branches: list[dict[str, Any]] = []
    unique_pads = sorted(set(pad_nodes))
    if len(unique_pads) == 2:
        br = shortest_pad_path(unique_pads[0], unique_pads[1])
        if br is not None and br["length_mm"] > 0:
            branches.append(br)
    elif len(unique_pads) >= 3:
        # Run multi-source Dijkstra from each pad stopping once other pads are found (bounded)
        cand_edges: list[tuple[float, str, str, dict[str, Any]]] = []
        # For large nets (e.g. power rails with 25 pads), limit pair evaluation via nearest-pad Dijkstra
        for p_src in unique_pads:
            src = ("PAD", p_src)
            if src not in adj:
                continue
            pq: list[tuple[float, float, int, Any]] = [(0.0, 0.0, 0, src)]
            best: dict[Any, tuple[float, float]] = {src: (0.0, 0.0)}
            parent: dict[Any, tuple[Any, _GraphEdge]] = {}
            counter = itertools.count(1)
            found_targets = 0
            while pq:
                dist, l_acc, _, u = heapq.heappop(pq)
                if (dist, l_acc) > best.get(u, (float("inf"), float("inf"))):
                    continue
                if u != src and isinstance(u, tuple) and u[0] == "PAD":
                    p_dst = u[1]
                    if p_src < p_dst:
                        cur = u
                        plen = pov = pwl = pl = pr = 0.0
                        pvias = 0
                        while cur != src:
                            prev, edge = parent[cur]
                            plen += edge.length_mm
                            pov += edge.over_gnd_mm
                            pwl += edge.width_len_mm2
                            pl += edge.l_nh
                            pr += edge.r_ohm
                            pvias += edge.via_count
                            cur = prev
                        br_info = {
                            "from_pad": p_src,
                            "to_pad": p_dst,
                            "length_mm": round(plen, 4),
                            "mean_width_mm": round(pwl / plen, 4) if plen > 1e-9 else 0.0,
                            "over_gnd_frac": round(pov / plen, 4) if plen > 1e-9 else 0.0,
                            "via_count": pvias,
                            "L_nH": round(pl, 4),
                            "R_dc_ohm": round(pr, 5),
                            "over_10mm": plen > 10.0,
                        }
                        cand_edges.append((plen, p_src, p_dst, br_info))
                    found_targets += 1
                    # Do not continue traversing *through* another pad: direct neighbors suffice for MST!
                    continue
                for v, edge in adj[u]:
                    nd = dist + edge.length_mm
                    nl = l_acc + edge.l_nh
                    if (nd, nl) < best.get(v, (float("inf"), float("inf"))):
                        best[v] = (nd, nl)
                        parent[v] = (u, edge)
                        heapq.heappush(pq, (nd, nl, next(counter), v))

        # Kruskal MST on cand_edges
        dsu = {p: p for p in unique_pads}

        def find(x: str) -> str:
            while dsu[x] != x:
                dsu[x] = dsu[dsu[x]]
                x = dsu[x]
            return x

        cand_edges.sort(key=lambda item: (item[0], item[1], item[2]))
        for _, a, b, br_info in cand_edges:
            ra, rb = find(a), find(b)
            if ra != rb:
                dsu[ra] = rb
                if br_info["length_mm"] > 0:
                    branches.append(br_info)

    mean_width = (total_width_len / total_length) if total_length > 1e-9 else 0.0
    over_gnd_frac = (total_over_gnd / total_length) if total_length > 1e-9 else 0.0
    over_10 = (total_length > 10.0) or any(b["over_10mm"] for b in branches)

    return {
        "total_length_mm": round(total_length, 4),
        "mean_width_mm": round(mean_width, 4),
        "min_width_mm": round(min_width, 4) if min_width < float("inf") else 0.0,
        "over_gnd_frac": round(over_gnd_frac, 4),
        "via_count": len(vias),
        "total_L_nH": round(total_l_nh, 4),
        "total_R_dc_ohm": round(total_r_ohm, 5),
        "over_10mm": over_10,
        "branches": branches,
    }


# ---------------------------------------------------------------------------
# Main parasitic extraction engine
# ---------------------------------------------------------------------------

def extract_board_parasitics(
    pcb_path: str | Path,
    plate_mm: float = 10.0,
    eps_r: float = 4.2,
    h_sub_mm: float = 1.50,
    t_cu_mm: float = 0.035,
) -> dict[str, Any]:
    """Parse a KiCad PCB and extract C_to_GND (4 components) + trace L/R for every non-GND net."""
    path = Path(pcb_path)
    board = load_kicad_pcb(path)

    # Build GND reference geometries per layer
    gnd_pour_union: dict[str, Any] = {}
    gnd_all_union: dict[str, Any] = {}
    for lyr in COPPER_LAYERS:
        pours = board.gnd_pours[lyr]
        gnd_pour_union[lyr] = unary_union(pours) if pours else Polygon()

        extra = list(pours)
        for pad in board.pads:
            if is_gnd_net(pad.net) and lyr in pad.layers:
                extra.append(pad.geom)
        for tr in board.traces:
            if is_gnd_net(tr.net) and tr.layer == lyr:
                extra.append(tr.line.buffer(tr.width / 2.0, quad_segs=8))
        for via in board.vias:
            if is_gnd_net(via.net) and lyr in via.layers:
                extra.append(via.geom)
        gnd_all_union[lyr] = unary_union(extra) if extra else Polygon()

    gnd_any_union = unary_union([g for g in gnd_all_union.values() if not g.is_empty]) if any(
        not g.is_empty for g in gnd_all_union.values()
    ) else Polygon()

    # Group items by net
    pads_by_net: dict[str, list[PadItem]] = defaultdict(list)
    traces_by_net: dict[str, list[TraceItem]] = defaultdict(list)
    vias_by_net: dict[str, list[ViaItem]] = defaultdict(list)

    for pad in board.pads:
        if pad.net:
            pads_by_net[pad.net].append(pad)
    for tr in board.traces:
        if tr.net:
            traces_by_net[tr.net].append(tr)
    for via in board.vias:
        if via.net:
            vias_by_net[via.net].append(via)

    gnd_nets = sorted(n for n in board.all_nets if is_gnd_net(n))
    non_gnd_nets = sorted(n for n in board.all_nets if n and not is_gnd_net(n))

    nets_out: dict[str, Any] = {}

    def compute_plate_cap(
        h_plate: float,
        pad_union_by_lyr: dict[str, Any],
        trimmed_traces_by_lyr: dict[str, list[tuple[LineString, float]]],
    ) -> float:
        """Compute capacitance to metal plate at h_plate below B.Cu without double-counting THT."""
        d_b = h_plate
        d_f = h_plate + h_sub_mm / eps_r
        c_plate = 0.0

        # 1. B.Cu unshielded pads (always face plate at d_b)
        b_pad_u = pad_union_by_lyr["B.Cu"]
        b_trace_caps = [
            ln.buffer(w / 2.0, quad_segs=6) for ln, w in trimmed_traces_by_lyr["B.Cu"] if not ln.is_empty
        ]
        b_all_net_cu = unary_union(
            [g for g in [b_pad_u, *b_trace_caps] if g is not None and not g.is_empty]
        ) if (not b_pad_u.is_empty or b_trace_caps) else Polygon()

        for poly in iter_polygons(b_pad_u):
            c_plate += disk_over_plate_cap_pf(poly.area, d_b)

        # 2. B.Cu unshielded traces (outside B.Cu pads)
        for ln, w in trimmed_traces_by_lyr["B.Cu"]:
            if ln.length > 1e-9:
                c_plate += ln.length * air_trace_cap_pf_mm(w, d_b)

        # 3. F.Cu pads NOT shielded by B.Cu GND and NOT directly above same-net B.Cu copper
        f_pad_u = pad_union_by_lyr["F.Cu"]
        shield_for_f = unary_union(
            [g for g in (gnd_all_union["B.Cu"], b_all_net_cu) if g is not None and not g.is_empty]
        )
        f_pad_unshielded = f_pad_u.difference(shield_for_f) if (not f_pad_u.is_empty and not shield_for_f.is_empty) else f_pad_u
        for poly in iter_polygons(f_pad_unshielded):
            c_plate += disk_over_plate_cap_pf(poly.area, d_f)

        # 4. F.Cu traces NOT shielded by B.Cu GND and NOT above same-net B.Cu copper
        for ln, w in trimmed_traces_by_lyr["F.Cu"]:
            if ln.length <= 1e-9:
                continue
            unsh = ln.difference(shield_for_f) if not shield_for_f.is_empty else ln
            if unsh.length > 1e-9:
                c_plate += unsh.length * air_trace_cap_pf_mm(w, d_f)

        return c_plate

    for net in non_gnd_nets:
        npads = pads_by_net[net]
        ntraces = traces_by_net[net]
        nvias = vias_by_net[net]

        # Build per-layer pad/pour unions and trimmed trace lists (deduplicated & outside pads)
        pad_union_by_lyr: dict[str, Any] = {}
        trace_caps_by_lyr: dict[str, Any] = {}
        trimmed_traces_by_lyr: dict[str, list[tuple[LineString, float]]] = {"F.Cu": [], "B.Cu": []}
        copper_area_by_lyr: dict[str, float] = {}
        net_layers: set[str] = set()
        all_net_geoms: list[Any] = []

        layer_all_by_lyr: dict[str, Any] = {}
        for lyr in COPPER_LAYERS:
            pad_geoms = [p.geom for p in npads if lyr in p.layers]
            pour_geoms = board.other_pours.get((net, lyr), [])
            # Include via pads only where they extend outside pads/traces
            via_geoms = [v.geom for v in nvias if lyr in v.layers]
            pad_parts = pad_geoms + pour_geoms
            pad_u = unary_union(pad_parts) if pad_parts else Polygon()
            pad_union_by_lyr[lyr] = pad_u

            # Deduplicate traces on this layer and trim portions lying inside pads
            seen_tr: Any = None
            tr_caps: list[Any] = []
            for tr in ntraces:
                if tr.layer != lyr:
                    continue
                net_layers.add(lyr)
                tr_caps.append(tr.line.buffer(tr.width / 2.0, quad_segs=8))
                piece = tr.line
                if not pad_u.is_empty:
                    piece = piece.difference(pad_u)
                if seen_tr is not None and not piece.is_empty:
                    piece = piece.difference(seen_tr)
                seen_tr = tr.line if seen_tr is None else unary_union([seen_tr, tr.line])
                for ln in iter_lines(piece):
                    trimmed_traces_by_lyr[lyr].append((ln, tr.width))

            if pad_parts or via_geoms:
                net_layers.add(lyr)
            trace_caps_by_lyr[lyr] = unary_union(tr_caps) if tr_caps else Polygon()
            layer_all = unary_union(
                [g for g in (pad_u, trace_caps_by_lyr[lyr], *via_geoms) if g is not None and not g.is_empty]
            ) if (not pad_u.is_empty or tr_caps or via_geoms) else Polygon()
            layer_all_by_lyr[lyr] = layer_all
            copper_area_by_lyr[lyr] = float(layer_all.area)
            if not layer_all.is_empty:
                all_net_geoms.append(layer_all)

        net_any = unary_union(all_net_geoms) if all_net_geoms else Polygon()
        min_xy_gnd_gap = float(net_any.distance(gnd_any_union)) if (not net_any.is_empty and not gnd_any_union.is_empty) else None
        same_gaps = [
            float(layer_all_by_lyr[lyr].distance(gnd_all_union[lyr]))
            for lyr in COPPER_LAYERS
            if not layer_all_by_lyr[lyr].is_empty and not gnd_all_union[lyr].is_empty
        ]
        min_same_gnd_gap = min(same_gaps) if same_gaps else None

        # 1. C_opp_pF: opposite-layer GND overlap (traces via Hammerstad-Jensen, pads via PP + MS fringing)
        c_opp = 0.0
        for lyr in COPPER_LAYERS:
            opp = "B.Cu" if lyr == "F.Cu" else "F.Cu"
            gnd_opp = gnd_all_union[opp]
            if gnd_opp.is_empty:
                continue
            # Trimmed traces
            for ln, w in trimmed_traces_by_lyr[lyr]:
                over_len = float(ln.intersection(gnd_opp).length)
                if over_len > 1e-9:
                    _, _, c_ms, _ = microstrip_params(w, h_sub_mm, eps_r, t_cu_mm)
                    c_opp += over_len * c_ms
            # Pads & non-GND pours
            pad_u = pad_union_by_lyr[lyr]
            if not pad_u.is_empty:
                ov = pad_u.intersection(gnd_opp)
                for poly in iter_polygons(ov):
                    c_opp += pad_opp_cap_pf(poly.area, poly.exterior.length, h_sub_mm, eps_r, t_cu_mm)

        # 2. C_same_pF: same-layer coplanar GND within <= 3.0 mm
        c_same = 0.0
        for lyr in COPPER_LAYERS:
            opp = "B.Cu" if lyr == "F.Cu" else "F.Cu"
            gnd_same = gnd_all_union[lyr]
            gnd_opp = gnd_all_union[opp]
            if gnd_same.is_empty:
                continue
            for ln, w in trimmed_traces_by_lyr[lyr]:
                c_same += _coplanar_trace_cap_pf(ln, w, gnd_same, gnd_opp, h_sub_mm, eps_r, t_cu_mm)
            pad_u = pad_union_by_lyr[lyr]
            if not pad_u.is_empty:
                excl = trace_caps_by_lyr[lyr]
                for poly in iter_polygons(pad_u):
                    c_same += _coplanar_pad_cap_pf(poly, excl, gnd_same, gnd_opp, h_sub_mm, eps_r, t_cu_mm)

        # 3. C_plate_pF at configured plate_mm (default 10.0 mm), plus 10.0 mm & 15.0 mm references
        c_plate_cfg = compute_plate_cap(plate_mm, pad_union_by_lyr, trimmed_traces_by_lyr)
        c_plate10 = c_plate_cfg if math.isclose(plate_mm, 10.0, abs_tol=1e-9) else compute_plate_cap(10.0, pad_union_by_lyr, trimmed_traces_by_lyr)
        c_plate15 = c_plate_cfg if math.isclose(plate_mm, PLATE_REF_15_MM, abs_tol=1e-9) else compute_plate_cap(PLATE_REF_15_MM, pad_union_by_lyr, trimmed_traces_by_lyr)

        # 4. C_via_tht_pF: plated through-hole / via barrel-to-antipad capacitance through GND pours
        c_via_tht = 0.0
        barrels: list[tuple[tuple[float, float], float, float]] = []
        for via in nvias:
            barrels.append((via.center, via.drill / 2.0, via.size / 2.0))
        for pad in npads:
            if pad.tech == "thru_hole" and pad.drill > 0.0:
                barrels.append((pad.center, pad.drill / 2.0, max(pad.size) / 2.0))

        for center, r_barrel, r_pad in barrels:
            pt = Point(center)
            antipad_candidates: list[float] = []
            max_search = max(r_pad + 1.0, 2.5)
            for lyr in COPPER_LAYERS:
                gp = gnd_pour_union[lyr]
                if gp.is_empty:
                    continue
                d_to_pour = float(pt.distance(gp))
                if d_to_pour <= max_search:
                    antipad_candidates.append(max(d_to_pour, r_pad + 0.15, r_barrel * 1.2))
            if antipad_candidates:
                # Count barrel once across the full FR-4 thickness using tightest antipad
                r_antipad = min(antipad_candidates)
                c_via_tht += via_barrel_cap_pf(h_sub_mm, eps_r, r_barrel, r_antipad)

        c_total = c_opp + c_same + c_plate_cfg + c_via_tht

        # 5. Series trace inductance, resistance, and routed branches
        trace_info = _extract_net_branches(
            npads, ntraces, nvias, gnd_all_union, h_sub_mm, eps_r, t_cu_mm, plate_mm
        )

        nets_out[net] = {
            "pads": sorted(p.label for p in npads),
            "pad_count": len(npads),
            "segment_count": len(ntraces),
            "via_count": len(nvias),
            "layers": sorted(net_layers),
            "copper_area_mm2": {
                "F.Cu": round(copper_area_by_lyr["F.Cu"], 4),
                "B.Cu": round(copper_area_by_lyr["B.Cu"], 4),
                "total": round(copper_area_by_lyr["F.Cu"] + copper_area_by_lyr["B.Cu"], 4),
            },
            "min_same_layer_gnd_gap_mm": round(min_same_gnd_gap, 4) if min_same_gnd_gap is not None else None,
            "min_xy_gnd_gap_mm": round(min_xy_gnd_gap, 4) if min_xy_gnd_gap is not None else None,
            "capacitance": {
                "C_opp_pF": round(c_opp, 5),
                "C_same_pF": round(c_same, 5),
                "C_plate10_pF": round(c_plate10, 5),
                "C_plate15_pF": round(c_plate15, 5),
                "C_plate_used_pF": round(c_plate_cfg, 5),
                "C_via_tht_pF": round(c_via_tht, 5),
                "C_total_pF": round(c_total, 5),
            },
            "trace": trace_info,
        }

    minx, miny, maxx, maxy = board.outline_bbox
    nets_over_10 = [n for n, info in nets_out.items() if info["trace"]["over_10mm"]]

    return {
        "board": {
            "path": str(path),
            "name": path.stem,
            "sha256": board.sha256,
            "generator_version": board.generator_version,
            "outline_bbox_mm": [round(minx, 3), round(miny, 3), round(maxx, 3), round(maxy, 3)],
            "width_mm": round(maxx - minx, 3),
            "height_mm": round(maxy - miny, 3),
            "area_mm2": round(board.outline_area_mm2, 2),
            "board_stackup": board.board_stackup,
        },
        "parameters": {
            "h_sub_mm": h_sub_mm,
            "t_cu_mm": t_cu_mm,
            "eps_r": eps_r,
            "plate_mm": plate_mm,
            "plate_ref_mm": PLATE_REF_15_MM,
            "coplanar_max_gap_mm": COPLANAR_MAX_GAP_MM,
            "rho_cu_ohm_m": RHO_CU_OHM_M,
        },
        "summary": {
            "total_named_nets": len(board.all_nets),
            "gnd_nets": gnd_nets,
            "non_gnd_net_count": len(non_gnd_nets),
            "nets_over_10mm_count": len(nets_over_10),
            "nets_over_10mm": nets_over_10,
            "gnd_pour_area_mm2": {
                "F.Cu": round(float(gnd_pour_union["F.Cu"].area), 2),
                "B.Cu": round(float(gnd_pour_union["B.Cu"].area), 2),
            },
            "footprint_count": board.footprint_count,
            "segment_count": board.segment_count,
            "arc_count": board.arc_count,
            "via_count": len(board.vias),
        },
        "nets": nets_out,
    }


# ---------------------------------------------------------------------------
# Markdown report formatter
# ---------------------------------------------------------------------------

def format_markdown_report(result: dict[str, Any]) -> str:
    b = result["board"]
    p = result["parameters"]
    s = result["summary"]
    nets = result["nets"]

    lines: list[str] = [
        f"# PCB Parasitics Report: `{b['name']}`",
        "",
        f"- **File**: `{b['path']}` (`sha256: {b['sha256'][:12]}...`)",
        f"- **Outline**: `{b['width_mm']:.2f} × {b['height_mm']:.2f} mm` (`{b['area_mm2']:.1f} mm²`), KiCad `{b['generator_version']}`",
        f"- **Stackup Model**: `h_sub = {p['h_sub_mm']} mm`, `t_cu = {p['t_cu_mm']} mm`, `eps_r = {p['eps_r']}`, `h_plate = {p['plate_mm']} mm` (ref `15.0 mm`)",
        f"- **GND Pours**: `F.Cu = {s['gnd_pour_area_mm2']['F.Cu']:.1f} mm²`, `B.Cu = {s['gnd_pour_area_mm2']['B.Cu']:.1f} mm²` (GND nets: `{', '.join(s['gnd_nets']) or 'none'}`)",
        f"- **Counts**: `{s['non_gnd_net_count']}` non-GND nets, `{s['nets_over_10mm_count']}` nets > 10 mm, `{s['footprint_count']}` footprints, `{s['segment_count']}` segments, `{s['via_count']}` vias",
        "",
        "## Traces > 10 mm (Series L & R)",
        "",
        "| Net | Total Len (mm) | Mean W (mm) | Over GND | Vias | Total L (nH) | Total R_dc (Ω) | C_total (pF) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]

    long_nets = [
        (name, info) for name, info in nets.items() if info["trace"]["over_10mm"]
    ]
    long_nets.sort(key=lambda kv: kv[1]["trace"]["total_length_mm"], reverse=True)
    for name, info in long_nets:
        tr = info["trace"]
        cap = info["capacitance"]
        lines.append(
            f"| `{name}` | {tr['total_length_mm']:.2f} | {tr['mean_width_mm']:.2f} | "
            f"{tr['over_gnd_frac']*100:.0f}% | {tr['via_count']} | {tr['total_L_nH']:.2f} | "
            f"{tr['total_R_dc_ohm']:.4f} | {cap['C_total_pF']:.3f} |"
        )

    lines.extend(
        [
            "",
            "## All Non-GND Nets (Capacitance & Trace Summary)",
            "",
            "| Net | Pads | Len (mm) | C_opp (pF) | C_same (pF) | C_plate10 (pF) | C_via/THT (pF) | **C_total (pF)** | C_plate15 (pF) | L_tot (nH) |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )

    for name, info in sorted(nets.items(), key=lambda kv: kv[1]["capacitance"]["C_total_pF"], reverse=True):
        c = info["capacitance"]
        tr = info["trace"]
        lines.append(
            f"| `{name}` | {info['pad_count']} | {tr['total_length_mm']:.2f} | "
            f"{c['C_opp_pF']:.3f} | {c['C_same_pF']:.3f} | {c['C_plate10_pF']:.3f} | "
            f"{c['C_via_tht_pF']:.3f} | **{c['C_total_pF']:.3f}** | {c['C_plate15_pF']:.3f} | {tr['total_L_nH']:.2f} |"
        )

    lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Extract per-net PCB parasitic capacitance to GND and trace inductance from a KiCad 10.0 .kicad_pcb file."
    )
    parser.add_argument("pcb_file", type=Path, help="Input KiCad .kicad_pcb file")
    parser.add_argument("--out-json", type=Path, required=True, help="Output JSON file path")
    parser.add_argument("--out-md", type=Path, default=None, help="Optional Markdown summary report path")
    parser.add_argument("--plate-mm", type=float, default=10.0, help="Metal reference plate distance below B.Cu [mm] (default: 10.0)")
    parser.add_argument("--eps-r", type=float, default=4.2, help="Substrate relative permittivity (default: 4.2)")
    parser.add_argument("--h-sub-mm", type=float, default=1.50, help="Substrate dielectric thickness [mm] (default: 1.50)")
    parser.add_argument("--t-cu-mm", type=float, default=0.035, help="Copper thickness [mm] (default: 0.035 = 1 oz)")
    args = parser.parse_args(argv)

    if not args.pcb_file.is_file():
        print(f"ERROR: PCB file not found: {args.pcb_file}", file=sys.stderr)
        return 1

    try:
        result = extract_board_parasitics(
            args.pcb_file,
            plate_mm=args.plate_mm,
            eps_r=args.eps_r,
            h_sub_mm=args.h_sub_mm,
            t_cu_mm=args.t_cu_mm,
        )
    except Exception as exc:
        print(f"ERROR extracting parasitics from {args.pcb_file}: {exc}", file=sys.stderr)
        return 1

    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if args.out_md is not None:
        args.out_md.parent.mkdir(parents=True, exist_ok=True)
        args.out_md.write_text(format_markdown_report(result), encoding="utf-8")

    s = result["summary"]
    print(
        f"OK: {args.pcb_file} | non_gnd_nets={s['non_gnd_net_count']} | "
        f"over_10mm={s['nets_over_10mm_count']} | json={args.out_json}"
        + (f" | md={args.out_md}" if args.out_md else "")
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
