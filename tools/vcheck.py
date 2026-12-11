#!/usr/bin/env python3
"""Standalone automated 7-item PCB V-check & DFM/Pinmap commit gate for Panel 2 boards.

Implements all 7 mandatory automatic checks (worst-case [min, max] + 10 mm metal
reference plate & test cable environment):
  1. Key-node hidden L/C (> 10% impedance ratio at f_max -> "계산 대상")
  2. Hidden L-C resonance inside measurement band [f_min, f_max] -> "표시"
  3. RF / measurement trace opposite-layer GND discontinuity -> "표시"
  4. External entry line checks:
     (4a) Decoupling capacitor within <= 5.0 mm (pad edge) of connector entry
     (4b) Parallel run <= 1.0 mm for >= 5.0 mm (or broadside >= 1.0 mm^2) vs RF/meas
  5. Paired-line symmetry (|dL| > 2.0 mm or |dC| > 0.5 pF -> "표시")
  6. Manufacturing DFM hard gate (min track >= 0.15 mm, min same-layer diff-net
     clearance >= 0.15 mm, min non-zone copper to Edge.Cuts >= 0.25 mm,
     panel depaneling vs edge connector conflict -> HARD FAIL, commit forbidden)
  7. Connector pinmap parity & alignment hard gate (inter-board J_CTRL 16-pin
     ribbon 16/16 + key-notch match, .net.xml <-> .kicad_pcb parity, external
     connector polarity/pair/shield sanity -> HARD FAIL, commit forbidden)

Zero imports from temp/; uses only Python 3.12 stdlib, numpy, shapely,
tools.pcb_parasitics, tools.laplace_3d, and tools.gen_pinmap.

CLI usage:
  Run check (single board):
    python -B tools/vcheck.py <board.kicad_pcb> --board <board_id>
        --out <ai/work/<ID>_vcheck.md> [--out-json <out.json>]
        [--run-3d] [--signoff-json <notes.json>] [--append]

  Run check (multi-board using default_pcb paths from vcheck_boards.json):
    python -B tools/vcheck.py --boards limiter2,iec100_term,lpad_150_50,osl_starjig,coil_jig
        --out <ai/work/H3_vcheck.md> [--out-json <out.json>] [--run-3d]

  Verify commit gate:
    python -B tools/vcheck.py --check-signoff <ai/work/<ID>_vcheck.md>
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Sequence

from shapely import make_valid
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import polygonize, unary_union
from shapely.strtree import STRtree

# Ensure repo root is on sys.path when invoked as `python tools/vcheck.py`
_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from tools import gen_pinmap
from tools import laplace_3d as l3d
from tools import pcb_parasitics as pp

DEFAULT_BOARDS_JSON = Path(__file__).resolve().parent / "vcheck_boards.json"

# Hard DFM thresholds (Item 6)
DFM_MIN_TRACK_MM = 0.15
DFM_MIN_CLEARANCE_MM = 0.15
DFM_MIN_EDGE_CLEARANCE_MM = 0.25
DFM_TOL_MM = 1e-3
EDGE_CONN_DETECT_MM = 0.50
TAB_SMA_MIN_GAP_MM = 2.0

# Flagging thresholds (Items 1-5)
IMPEDANCE_RATIO_THRESH = 0.10
GND_FRAC_THRESH = 0.99
UNSHIELDED_MM_THRESH = 0.50
ENTRY_CAP_MAX_MM = 5.0
PARALLEL_MAX_GAP_MM = 1.0
PARALLEL_MIN_COS = 0.97
PARALLEL_MIN_LEN_MM = 5.0
BROADSIDE_MIN_AREA_MM2 = 1.0
PAIR_MAX_DL_MM = 2.0
PAIR_MAX_DC_PF = 0.5

FLAGGED_STATUSES = {"계산 대상", "표시", "FLAG", "FAIL"}
INVALID_SIGNOFF_EXACT = {"", "-", "--", "—", "n/a", "na", "none", "todo", "tbd", "미기재"}
INVALID_SIGNOFF_SUBSTR = ("todo", "tbd", "미기재")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _short_net(name: str) -> str:
    return name.split("/")[-1] if name else ""


def _resolve_net_key(nets_dict: dict[str, Any], name: str) -> str | None:
    if name in nets_dict:
        return name
    sn = _short_net(name)
    for k in nets_dict:
        if _short_net(k) == sn:
            return k
    return None


def _lookup_signoff(
    signoffs: dict[str, Any],
    board_id: str,
    item_tag: str,
    target: str,
) -> str | None:
    if not signoffs:
        return None
    # Check nested per-board dict first
    bdict = signoffs.get(board_id)
    if isinstance(bdict, dict):
        for key in (f"{item_tag}:{target}", target):
            if key in bdict and isinstance(bdict[key], str) and bdict[key].strip():
                return bdict[key].strip()
    # Check flat keys
    for key in (f"{board_id}:{item_tag}:{target}", f"{item_tag}:{target}", f"{board_id}:{target}", target):
        val = signoffs.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()
    return None


def _extract_edge_cuts_geometry(pcb_path: Path) -> tuple[Polygon, Any]:
    """Extract actual Edge.Cuts outline polygon and boundary linework from .kicad_pcb."""
    raw = pcb_path.read_text(encoding="utf-8-sig")
    board = pp.parse_sexpr(raw)
    lines: list[Any] = []
    polys: list[Polygon] = []

    for item in board[1:]:
        if not isinstance(item, list) or not item:
            continue
        tag = item[0]
        if tag not in ("gr_rect", "gr_line", "gr_poly", "gr_arc", "gr_circle"):
            continue
        if pp.sx_atom(item, "layer") != "Edge.Cuts":
            continue
        if tag == "gr_rect":
            x1, y1 = pp.sx_xy(item, "start")
            x2, y2 = pp.sx_xy(item, "end")
            polys.append(box(min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)))
        elif tag == "gr_line":
            lines.append(LineString([pp.sx_xy(item, "start"), pp.sx_xy(item, "end")]))
        elif tag == "gr_arc":
            lines.append(
                pp.arc_to_linestring(
                    pp.sx_xy(item, "start"),
                    pp.sx_xy(item, "mid"),
                    pp.sx_xy(item, "end"),
                )
            )
        elif tag == "gr_poly":
            p = pp.safe_polygon(pp.parse_pts(item))
            if not p.is_empty:
                polys.extend(list(pp.iter_polygons(p)))
        elif tag == "gr_circle":
            cx, cy = pp.sx_xy(item, "center")
            ex, ey = pp.sx_xy(item, "end")
            polys.append(Point(cx, cy).buffer(math.hypot(ex - cx, ey - cy), quad_segs=32))

    if lines:
        poly_from_lines = list(polygonize(unary_union(lines)))
        polys.extend(poly_from_lines)

    if not polys:
        b = pp.load_kicad_pcb(pcb_path)
        x0, y0, x1, y1 = b.outline_bbox
        p = box(x0, y0, x1, y1)
        return p, p.boundary

    # Outer polygon is the largest; any smaller polygons strictly inside are interior cutouts (slots)
    polys.sort(key=lambda g: g.area, reverse=True)
    outer = polys[0]
    for sub in polys[1:]:
        if outer.contains(sub.representative_point()) and sub.area < outer.area * 0.9:
            outer = outer.difference(sub)
        else:
            outer = unary_union([outer, sub])
    if not outer.is_valid:
        outer = make_valid(outer)
    return outer, outer.boundary


def _find_branch_length(net_info: dict[str, Any], pad_a: str, pad_b: str) -> float | None:
    """Find routed length between pad_a and pad_b from extracted MST branches."""
    branches = net_info.get("trace", {}).get("branches", [])
    # Direct match first
    for br in branches:
        if {br["from_pad"], br["to_pad"]} == {pad_a, pad_b}:
            return float(br["length_mm"])
    # BFS on MST graph if multi-hop
    adj: dict[str, list[tuple[str, float]]] = defaultdict(list)
    for br in branches:
        u, v, length = br["from_pad"], br["to_pad"], float(br["length_mm"])
        adj[u].append((v, length))
        adj[v].append((u, length))
    if pad_a not in adj or pad_b not in adj:
        return None
    visited = {pad_a}
    queue = [(pad_a, 0.0)]
    while queue:
        cur, dist = queue.pop(0)
        if cur == pad_b:
            return dist
        for nxt, w in adj[cur]:
            if nxt not in visited:
                visited.add(nxt)
                queue.append((nxt, dist + w))
    return None


def _merge_intervals(intervals: list[tuple[float, float]]) -> float:
    if not intervals:
        return 0.0
    srt = sorted(intervals)
    tot = 0.0
    cur_lo, cur_hi = srt[0]
    for lo, hi in srt[1:]:
        if lo <= cur_hi:
            cur_hi = max(cur_hi, hi)
        else:
            tot += cur_hi - cur_lo
            cur_lo, cur_hi = lo, hi
    tot += cur_hi - cur_lo
    return tot


# ---------------------------------------------------------------------------
# Individual Check Engines (Items 1-6)
# ---------------------------------------------------------------------------

def _run_item1_hidden_lc(
    profile: dict[str, Any],
    parasitics: dict[str, Any],
    c3d_map: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    nets = parasitics["nets"]
    f_default = float(profile["f_max_mhz"])

    for entry in profile.get("key_nets", []):
        net_req = entry["net"]
        nk = _resolve_net_key(nets, net_req)
        if nk is None:
            rows.append(
                {
                    "net": net_req,
                    "status": "계산 대상",
                    "z_local_ohm": float(entry["z_local_ohm"]),
                    "f_max_mhz": float(entry.get("f_max_mhz", f_default)),
                    "L_max_nH": None,
                    "C_max_pF": None,
                    "ratio_L_pct": None,
                    "ratio_C_pct": None,
                    "source": "MISSING_NET",
                    "detail": f"Net {net_req} not found in PCB",
                }
            )
            continue

        ninfo = nets[nk]
        z_local = float(entry["z_local_ohm"])
        f_mhz = float(entry.get("f_max_mhz", f_default))
        omega = 2.0 * math.pi * f_mhz * 1e6

        l_pcb = float(ninfo["trace"]["total_L_nH"])
        l_ext_max = float(entry.get("L_extra_max_nH", 0.0))
        l_max_nh = l_pcb + l_ext_max

        used_3d = nk in c3d_map or net_req in c3d_map
        if used_3d:
            c3_entry = c3d_map.get(nk, c3d_map.get(net_req))
            c_base = float(c3_entry["C_eff_pF"])
            c_ext_max = float(entry.get("C_extra_3d_max_pF", 0.0))
            src_label = f"3D-Laplace ({c_base:.2f} pF)"
        else:
            c_base = float(ninfo["capacitance"]["C_total_pF"])
            c_ext_max = float(entry.get("C_extra_max_pF", 0.0))
            src_label = f"PCB ({c_base:.2f})+{c_ext_max:.2f}" if c_ext_max > 0 else f"PCB ({c_base:.2f})"

        c_max_pf = c_base + c_ext_max

        ratio_l = (omega * l_max_nh * 1e-9) / z_local if z_local > 0 else 0.0
        ratio_c = omega * (c_max_pf * 1e-12) * z_local
        flagged = (ratio_l > IMPEDANCE_RATIO_THRESH) or (ratio_c > IMPEDANCE_RATIO_THRESH)

        rows.append(
            {
                "net": nk,
                "status": "계산 대상" if flagged else "통과",
                "z_local_ohm": z_local,
                "f_max_mhz": f_mhz,
                "L_pcb_nH": round(l_pcb, 3),
                "L_max_nH": round(l_max_nh, 3),
                "C_base_pF": round(c_base, 3),
                "C_max_pF": round(c_max_pf, 3),
                "ratio_L_pct": round(ratio_l * 100.0, 2),
                "ratio_C_pct": round(ratio_c * 100.0, 2),
                "source": src_label,
                "detail": entry.get("note", ""),
            }
        )
    return rows


def _run_item2_resonance(
    profile: dict[str, Any],
    parasitics: dict[str, Any],
    c3d_map: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    nets = parasitics["nets"]
    f_min_def = float(profile["f_min_mhz"])
    f_max_def = float(profile["f_max_mhz"])

    def eval_pair(
        name: str,
        l_min_nh: float,
        l_max_nh: float,
        c_min_pf: float,
        c_max_pf: float,
        f_min_mhz: float,
        f_max_mhz: float,
        kind: str,
    ) -> dict[str, Any]:
        if l_max_nh <= 0.0 or c_max_pf <= 0.0:
            return {
                "target": name,
                "kind": kind,
                "L_range_nH": [round(l_min_nh, 3), round(l_max_nh, 3)],
                "C_range_pF": [round(c_min_pf, 3), round(c_max_pf, 3)],
                "f_res_min_mhz": None,
                "f_res_max_mhz": None,
                "band_mhz": [f_min_mhz, f_max_mhz],
                "status": "통과",
            }
        l_lo = max(l_min_nh, 1e-6)
        l_hi = max(l_max_nh, l_lo)
        c_lo = max(c_min_pf, 1e-6)
        c_hi = max(c_max_pf, c_lo)
        f_res_min = 1.0 / (2.0 * math.pi * math.sqrt(l_hi * 1e-9 * c_hi * 1e-12)) / 1e6
        f_res_max = 1.0 / (2.0 * math.pi * math.sqrt(l_lo * 1e-9 * c_lo * 1e-12)) / 1e6
        overlaps = (f_res_min <= f_max_mhz) and (f_res_max >= f_min_mhz)
        return {
            "target": name,
            "kind": kind,
            "L_range_nH": [round(l_lo, 3), round(l_hi, 3)],
            "C_range_pF": [round(c_lo, 3), round(c_hi, 3)],
            "f_res_min_mhz": round(f_res_min, 3),
            "f_res_max_mhz": round(f_res_max, 3),
            "band_mhz": [f_min_mhz, f_max_mhz],
            "status": "표시" if overlaps else "통과",
        }

    # (a) Explicit configured component-L x node-C / component-C x trace-L pairs
    for pair in profile.get("lc_pairs", []):
        l_min = float(pair.get("L_min_nH", 0.0))
        l_max = float(pair.get("L_max_nH", l_min))
        if "L_net" in pair:
            nk = _resolve_net_key(nets, pair["L_net"])
            if nk:
                l_pcb = float(nets[nk]["trace"]["total_L_nH"])
                l_min += l_pcb * 0.9
                l_max += l_pcb * 1.1

        c_min = float(pair.get("C_min_pF", 0.0))
        c_max = float(pair.get("C_max_pF", c_min))
        if "C_net" in pair:
            c_req = pair["C_net"]
            nk = _resolve_net_key(nets, c_req)
            if nk in c3d_map or c_req in c3d_map:
                c3 = float(c3d_map.get(nk, c3d_map.get(c_req))["C_eff_pF"])
                c_min = c3 * 0.9 + float(pair.get("C_3d_extra_min_pF", 0.0))
                c_max = c3 * 1.1 + float(pair.get("C_3d_extra_max_pF", 0.0))
            elif nk:
                c_pcb = float(nets[nk]["capacitance"]["C_total_pF"])
                c_min += c_pcb * 0.9
                c_max += c_pcb * 1.1
        if "C_nets" in pair:
            c_sum = 0.0
            for cn in pair["C_nets"]:
                nk = _resolve_net_key(nets, cn)
                if nk:
                    c_sum += float(nets[nk]["capacitance"]["C_total_pF"])
            c_min += c_sum * 0.9
            c_max += c_sum * 1.1

        f_lo = float(pair.get("f_min_mhz", f_min_def))
        f_hi = float(pair.get("f_max_mhz", f_max_def))
        rows.append(eval_pair(pair["name"], l_min, l_max, c_min, c_max, f_lo, f_hi, "component_lc"))

    # (b) Node self-LC for each key net
    for entry in profile.get("key_nets", []):
        net_req = entry["net"]
        nk = _resolve_net_key(nets, net_req)
        if nk is None:
            continue
        ninfo = nets[nk]
        l_pcb = float(ninfo["trace"]["total_L_nH"])
        l_min = l_pcb * 0.9 + float(entry.get("L_extra_min_nH", 0.0))
        l_max = l_pcb * 1.1 + float(entry.get("L_extra_max_nH", 0.0))
        if nk in c3d_map or net_req in c3d_map:
            c3 = float(c3d_map.get(nk, c3d_map.get(net_req))["C_eff_pF"])
            c_min = c3 * 0.9
            c_max = c3 * 1.1 + float(entry.get("C_extra_3d_max_pF", 0.0))
        else:
            c_pcb = float(ninfo["capacitance"]["C_total_pF"])
            c_min = c_pcb * 0.9 + float(entry.get("C_extra_min_pF", 0.0))
            c_max = c_pcb * 1.1 + float(entry.get("C_extra_max_pF", 0.0))

        f_hi = float(entry.get("f_max_mhz", f_max_def))
        row = eval_pair(f"self-LC {nk}", l_min, l_max, c_min, c_max, f_min_def, f_hi, "node_self_lc")
        # Include all flagged self-LC rows; also keep summary visibility if none flagged
        if row["status"] == "표시":
            rows.append(row)

    if not rows:
        rows.append(
            {
                "target": "(전 주요 마디 self-LC)",
                "kind": "node_self_lc",
                "L_range_nH": [0.0, 0.0],
                "C_range_pF": [0.0, 0.0],
                "f_res_min_mhz": None,
                "f_res_max_mhz": None,
                "band_mhz": [f_min_def, f_max_def],
                "status": "통과",
            }
        )
    return rows


def _run_item3_gnd_continuity(
    profile: dict[str, Any],
    parasitics: dict[str, Any],
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    nets = parasitics["nets"]
    for net_req in profile.get("rf_meas_nets", []):
        nk = _resolve_net_key(nets, net_req)
        if nk is None:
            continue
        tr = nets[nk]["trace"]
        tot_len = float(tr["total_length_mm"])
        over_frac = float(tr["over_gnd_frac"])
        unshielded = tot_len * max(0.0, 1.0 - over_frac)
        flagged = (over_frac < GND_FRAC_THRESH) and (unshielded > UNSHIELDED_MM_THRESH)
        rows.append(
            {
                "net": nk,
                "total_length_mm": round(tot_len, 2),
                "over_gnd_frac_pct": round(over_frac * 100.0, 1),
                "unshielded_mm": round(unshielded, 2),
                "status": "표시" if flagged else "통과",
            }
        )
    return rows


def _run_item4_external_lines(
    profile: dict[str, Any],
    board: pp.BoardData,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    # --- (4a) Entry pin decoupling cap distance <= 5.0 mm (pad edge) ---
    cap_rows: list[dict[str, Any]] = []
    cap_pads = [p for p in board.pads if re.match(r"^C\d+", p.ref)]

    for entry in profile.get("external_entry_pins", []):
        ref = str(entry["ref"])
        pins_raw = entry["pin"]
        pins = [str(p) for p in pins_raw] if isinstance(pins_raw, list) else [str(pins_raw)]
        net_req = str(entry["net"])
        max_mm = float(entry.get("max_dist_mm", ENTRY_CAP_MAX_MM))
        pin_label = f"{ref}.{','.join(pins)}"

        conn_pads = [p for p in board.pads if p.ref == ref and p.pin in pins]
        if not conn_pads:
            cap_rows.append(
                {
                    "entry": f"{pin_label} ({net_req})",
                    "nearest_cap": "NOT_FOUND",
                    "edge_dist_mm": None,
                    "center_dist_mm": None,
                    "status": "표시",
                    "note": "Connector pad not found on PCB",
                }
            )
            continue

        same_net_caps = [
            cp for cp in cap_pads if cp.net == net_req or _short_net(cp.net) == _short_net(net_req)
        ]
        if not same_net_caps:
            cap_rows.append(
                {
                    "entry": f"{pin_label} ({net_req})",
                    "nearest_cap": "없음",
                    "edge_dist_mm": None,
                    "center_dist_mm": None,
                    "status": "표시",
                    "note": entry.get("note", "No capacitor on entry net"),
                }
            )
            continue

        best_edge = float("inf")
        best_center = float("inf")
        best_cap: pp.PadItem | None = None
        for cp in conn_pads:
            for cap in same_net_caps:
                de = float(cp.geom.distance(cap.geom))
                dc = math.hypot(cp.center[0] - cap.center[0], cp.center[1] - cap.center[1])
                if de < best_edge or (math.isclose(de, best_edge, abs_tol=1e-6) and dc < best_center):
                    best_edge = de
                    best_center = dc
                    best_cap = cap

        flagged = best_edge > max_mm + 1e-6
        cap_rows.append(
            {
                "entry": f"{pin_label} ({net_req})",
                "nearest_cap": best_cap.label if best_cap else "없음",
                "edge_dist_mm": round(best_edge, 2),
                "center_dist_mm": round(best_center, 2),
                "status": "표시" if flagged else "통과",
                "note": entry.get("note", ""),
            }
        )

    # --- (4b) Parallel runs (<= 1.0 mm, >= 5.0 mm) & broadside overlap (>= 1.0 mm^2) ---
    aggr_set = {_short_net(n) for n in profile.get("aggressor_nets", [])}
    for ep in profile.get("external_entry_pins", []):
        aggr_set.add(_short_net(ep["net"]))
    vict_set = {_short_net(n) for n in profile.get("rf_meas_nets", [])}

    # Decompose traces into straight sub-segments by layer
    aggr_segs: dict[str, list[tuple[str, tuple[float, float], tuple[float, float], float]]] = defaultdict(list)
    vict_segs: dict[str, list[tuple[str, tuple[float, float], tuple[float, float], float]]] = defaultdict(list)
    aggr_cu: dict[tuple[str, str], list[Any]] = defaultdict(list)
    vict_cu: dict[tuple[str, str], list[Any]] = defaultdict(list)

    for tr in board.traces:
        if not tr.net:
            continue
        sn = _short_net(tr.net)
        is_a = sn in aggr_set
        is_v = sn in vict_set
        if not (is_a or is_v):
            continue
        coords = list(tr.line.coords)
        buf = tr.line.buffer(tr.width * 0.5, quad_segs=6)
        if is_a:
            aggr_cu[(tr.layer, tr.net)].append(buf)
            for p1, p2 in zip(coords[:-1], coords[1:]):
                aggr_segs[tr.layer].append((tr.net, p1, p2, tr.width))
        if is_v:
            vict_cu[(tr.layer, tr.net)].append(buf)
            for p1, p2 in zip(coords[:-1], coords[1:]):
                vict_segs[tr.layer].append((tr.net, p1, p2, tr.width))

    # Same-layer parallel segments: accumulate merged overlap per victim segment per (layer, aggr, vict)
    par_results: dict[tuple[str, str, str], dict[str, Any]] = {}
    for lyr in ("F.Cu", "B.Cu"):
        asegs = aggr_segs[lyr]
        vsegs = vict_segs[lyr]
        if not asegs or not vsegs:
            continue
        a_lines = [LineString([a[1], a[2]]) for a in asegs]
        tree = STRtree([g.buffer(PARALLEL_MAX_GAP_MM + 2.0) for g in a_lines])

        # Group intervals per (aggr_net, vict_net, vict_seg_idx) so overlapping aggressor segs don't double count
        intervals_map: dict[tuple[str, str, int], list[tuple[float, float]]] = defaultdict(list)
        min_gap_map: dict[tuple[str, str], float] = defaultdict(lambda: float("inf"))

        for vi, (vnet, va, vb, vw) in enumerate(vsegs):
            vdx, vdy = vb[0] - va[0], vb[1] - va[1]
            vlen = math.hypot(vdx, vdy)
            if vlen < 0.2:
                continue
            ux, uy = vdx / vlen, vdy / vlen
            vline = LineString([va, vb])
            for ai in tree.query(vline):
                anet, aa, ab, aw = asegs[ai]
                if _short_net(anet) == _short_net(vnet):
                    continue
                adx, ady = ab[0] - aa[0], ab[1] - aa[1]
                alen = math.hypot(adx, ady)
                if alen < 0.2:
                    continue
                cos_val = abs(vdx * adx + vdy * ady) / (vlen * alen)
                if cos_val < PARALLEL_MIN_COS:
                    continue
                p_a = (aa[0] - va[0]) * ux + (aa[1] - va[1]) * uy
                p_b = (ab[0] - va[0]) * ux + (ab[1] - va[1]) * uy
                lo = max(0.0, min(p_a, p_b))
                hi = min(vlen, max(p_a, p_b))
                if hi - lo <= 1e-3:
                    continue
                # Perpendicular distance at midpoint of overlap
                mid_s = 0.5 * (lo + hi)
                # Evaluate point on aggressor corresponding to overlap midpoint
                # Approximate perpendicular distance from both endpoints of overlap
                perp1 = abs(-(aa[0] - va[0]) * uy + (aa[1] - va[1]) * ux)
                perp2 = abs(-(ab[0] - va[0]) * uy + (ab[1] - va[1]) * ux)
                t_a = (mid_s - p_a) / (p_b - p_a) if abs(p_b - p_a) > 1e-9 else 0.5
                t_a = min(max(t_a, 0.0), 1.0)
                mx_a = aa[0] + t_a * adx
                my_a = aa[1] + t_a * ady
                perp = abs(-(mx_a - va[0]) * uy + (my_a - va[1]) * ux)
                gap = max(0.0, min(perp, 0.5 * (perp1 + perp2)) - 0.5 * vw - 0.5 * aw)
                if gap <= PARALLEL_MAX_GAP_MM + 1e-6:
                    intervals_map[(anet, vnet, vi)].append((lo, hi))
                    min_gap_map[(anet, vnet)] = min(min_gap_map[(anet, vnet)], gap)

        pair_totals: dict[tuple[str, str], float] = defaultdict(float)
        for (anet, vnet, _vi), ivs in intervals_map.items():
            pair_totals[(anet, vnet)] += _merge_intervals(ivs)

        for (anet, vnet), tot_ov in pair_totals.items():
            if tot_ov >= PARALLEL_MIN_LEN_MM - 1e-6:
                par_results[(lyr, anet, vnet)] = {
                    "pair": f"{anet} || {vnet} ({lyr})",
                    "mode": "same_layer_parallel",
                    "overlap_mm": round(tot_ov, 2),
                    "min_gap_mm": round(min_gap_map[(anet, vnet)], 2),
                    "broadside_mm2": 0.0,
                    "status": "표시",
                }

    # Broadside F.Cu / B.Cu copper overlap >= 1.0 mm^2
    aggr_union: dict[tuple[str, str], Any] = {k: unary_union(v) for k, v in aggr_cu.items()}
    vict_union: dict[tuple[str, str], Any] = {k: unary_union(v) for k, v in vict_cu.items()}
    broadside_rows: list[dict[str, Any]] = []
    seen_bs: set[tuple[str, str]] = set()
    for (al, anet), ag in aggr_union.items():
        opp = "B.Cu" if al == "F.Cu" else "F.Cu"
        for (vl, vnet), vg in vict_union.items():
            if vl != opp or _short_net(anet) == _short_net(vnet):
                continue
            key = (anet, vnet)
            if key in seen_bs:
                continue
            if not ag.intersects(vg):
                continue
            area = float(ag.intersection(vg).area)
            # Also add opposite pairing if both layers exist
            ag_opp = aggr_union.get((opp, anet))
            vg_opp = vict_union.get((al, vnet))
            if ag_opp is not None and vg_opp is not None and ag_opp.intersects(vg_opp):
                area += float(ag_opp.intersection(vg_opp).area)
            seen_bs.add(key)
            if area >= BROADSIDE_MIN_AREA_MM2 - 1e-6:
                broadside_rows.append(
                    {
                        "pair": f"{anet} x {vnet} (F/B broadside)",
                        "mode": "broadside_overlap",
                        "overlap_mm": 0.0,
                        "min_gap_mm": None,
                        "broadside_mm2": round(area, 2),
                        "status": "표시",
                    }
                )

    coupling_rows = sorted(
        list(par_results.values()) + broadside_rows,
        key=lambda r: (r["overlap_mm"], r["broadside_mm2"]),
        reverse=True,
    )
    if not coupling_rows:
        coupling_rows.append(
            {
                "pair": "(외부 유입선 vs RF·측정선 병행/중첩 없음)",
                "mode": "none",
                "overlap_mm": 0.0,
                "min_gap_mm": None,
                "broadside_mm2": 0.0,
                "status": "통과",
            }
        )
    return cap_rows, coupling_rows


def _run_item5_paired_symmetry(
    profile: dict[str, Any],
    parasitics: dict[str, Any],
    c3d_map: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    nets = parasitics["nets"]

    for pair in profile.get("paired_nets", []):
        name = pair["name"]
        na = _resolve_net_key(nets, pair["net_a"])
        nb = _resolve_net_key(nets, pair["net_b"])
        max_dl = float(pair.get("max_dL_mm", PAIR_MAX_DL_MM))
        max_dc = float(pair.get("max_dC_pF", PAIR_MAX_DC_PF))

        if na is None or nb is None:
            rows.append(
                {
                    "pair": name,
                    "len_a_mm": None,
                    "len_b_mm": None,
                    "dL_mm": None,
                    "c_a_pF": None,
                    "c_b_pF": None,
                    "dC_pF": None,
                    "status": "표시",
                    "note": f"Missing net(s): {pair['net_a']} / {pair['net_b']}",
                }
            )
            continue

        info_a = nets[na]
        info_b = nets[nb]
        if "branch_a" in pair and "branch_b" in pair:
            la = _find_branch_length(info_a, pair["branch_a"][0], pair["branch_a"][1])
            lb = _find_branch_length(info_b, pair["branch_b"][0], pair["branch_b"][1])
            if la is None:
                la = float(info_a["trace"]["total_length_mm"])
            if lb is None:
                lb = float(info_b["trace"]["total_length_mm"])
        else:
            la = float(info_a["trace"]["total_length_mm"])
            lb = float(info_b["trace"]["total_length_mm"])

        if na in c3d_map and nb in c3d_map:
            ca = float(c3d_map[na]["C_eff_pF"])
            cb = float(c3d_map[nb]["C_eff_pF"])
        else:
            ca = float(info_a["capacitance"]["C_total_pF"])
            cb = float(info_b["capacitance"]["C_total_pF"])

        dl = abs(la - lb)
        dc = abs(ca - cb)
        # Note: for branch-only check (like EUT tap), still report node dC if full net check;
        # for explicit branch pairs where net totals differ intentionally (e.g., coil->banana routing),
        # check dL on the specified branch and only flag dC if pair didn't disable C check.
        check_c = pair.get("check_c", "branch_a" not in pair)
        flagged = (dl > max_dl + 1e-6) or (check_c and dc > max_dc + 1e-6)

        rows.append(
            {
                "pair": name,
                "len_a_mm": round(la, 2),
                "len_b_mm": round(lb, 2),
                "dL_mm": round(dl, 2),
                "c_a_pF": round(ca, 3),
                "c_b_pF": round(cb, 3),
                "dC_pF": round(dc, 3),
                "check_c": check_c,
                "status": "표시" if flagged else "통과",
            }
        )
    return rows


def _run_item6_dfm_hard_gate(
    profile: dict[str, Any],
    pcb_path: Path,
    board: pp.BoardData,
) -> dict[str, Any]:
    outline_poly, edge_geom = _extract_edge_cuts_geometry(pcb_path)
    x0, y0, x1, y1 = outline_poly.bounds

    # (6a) Min track width >= 0.15 mm
    widths = [t.width for t in board.traces]
    min_track = min(widths) if widths else None
    pass_track = (min_track is None) or (min_track >= DFM_MIN_TRACK_MM - DFM_TOL_MM)

    # Assemble all copper objects for clearance & edge checks
    objs: list[tuple[str, Any, str, str, str]] = []
    for t in board.traces:
        objs.append((t.layer, t.line.buffer(t.width * 0.5, quad_segs=8), t.net, "trk", f"trk({t.net})"))
    for v in board.vias:
        for lyr in v.layers:
            objs.append((lyr, v.geom, v.net, "via", f"via({v.net})"))
    for p in board.pads:
        for lyr in p.layers:
            objs.append((lyr, p.geom, p.net, "pad", f"{p.label}({p.net})"))
    for lyr in ("F.Cu", "B.Cu"):
        for poly in board.gnd_pours.get(lyr, []):
            objs.append((lyr, poly, "GND", "zone", "GND_zone"))
    for (net, lyr), polys in board.other_pours.items():
        for poly in polys:
            objs.append((lyr, poly, net, "zone", f"zone({net})"))

    # (6b) Min same-layer different-net copper clearance >= 0.15 mm
    min_clr = float("inf")
    min_clr_desc = "none"
    clr_violations: list[str] = []
    for lyr in ("F.Cu", "B.Cu"):
        lo = [(g, n, k, desc) for LL, g, n, k, desc in objs if LL == lyr]
        if not lo:
            continue
        tree = STRtree([o[0] for o in lo])
        for i, (g, n, k, desc) in enumerate(lo):
            n_norm = "GND" if pp.is_gnd_net(n) else n
            for j in tree.query(g.buffer(0.5)):
                if j <= i:
                    continue
                g2, n2, k2, desc2 = lo[j]
                n2_norm = "GND" if pp.is_gnd_net(n2) else n2
                if n_norm == n2_norm and n_norm != "":
                    continue
                d = float(g.distance(g2))
                if d < min_clr:
                    min_clr = d
                    min_clr_desc = f"{lyr} {desc} <-> {desc2}"
                if d < DFM_MIN_CLEARANCE_MM - DFM_TOL_MM:
                    clr_violations.append(f"{lyr} {desc} <-> {desc2}: {d:.3f} mm")
    pass_clr = (min_clr >= DFM_MIN_CLEARANCE_MM - DFM_TOL_MM) if min_clr < float("inf") else True

    # (6c) Min non-zone copper (pad/track/via) to Edge.Cuts clearance >= 0.25 mm
    min_edge = float("inf")
    min_edge_desc = "none"
    edge_violations: list[str] = []
    for lyr, g, n, k, desc in objs:
        if k == "zone":
            continue
        if outline_poly.contains(g):
            d = float(g.distance(edge_geom))
        else:
            d = 0.0
        if d < min_edge:
            min_edge = d
            min_edge_desc = f"{lyr} {desc}"
        if d < DFM_MIN_EDGE_CLEARANCE_MM - DFM_TOL_MM:
            edge_violations.append(f"{lyr} {desc}: {d:.3f} mm")
    pass_edge = (min_edge >= DFM_MIN_EDGE_CLEARANCE_MM - DFM_TOL_MM) if min_edge < float("inf") else True

    # (6d) Panel depaneling vs edge connector conflict
    depanel_mode = str(profile.get("panel_depanel_mode", "milling+mousebite")).lower()
    sma_edges_cfg = set(profile.get("sma_edges_local", []))
    tab_edges_cfg = set(profile.get("tab_edges_local", []))
    tab_intervals_cfg: dict[str, list[list[float]]] = profile.get("tab_intervals_local", {})

    # Detect all edge connectors (J* with copper pad within < 0.50 mm of a board edge)
    conn_pads_by_ref: dict[str, list[pp.PadItem]] = defaultdict(list)
    for p in board.pads:
        if p.ref.startswith("J"):
            conn_pads_by_ref[p.ref].append(p)

    detected_edge_conns: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for ref, plist in sorted(conn_pads_by_ref.items()):
        bx0 = min(p.geom.bounds[0] for p in plist)
        by0 = min(p.geom.bounds[1] for p in plist)
        bx1 = max(p.geom.bounds[2] for p in plist)
        by1 = max(p.geom.bounds[3] for p in plist)
        edges_dist = {
            "left": (bx0 - x0, [round(by0 - y0, 2), round(by1 - y0, 2)]),
            "right": (x1 - bx1, [round(by0 - y0, 2), round(by1 - y0, 2)]),
            "top": (by0 - y0, [round(bx0 - x0, 2), round(bx1 - x0, 2)]),
            "bottom": (y1 - by1, [round(bx0 - x0, 2), round(bx1 - x0, 2)]),
        }
        for ename, (dist, span) in edges_dist.items():
            if dist < EDGE_CONN_DETECT_MM - DFM_TOL_MM:
                detected_edge_conns[ename].append({"ref": ref, "dist_mm": round(dist, 3), "span_mm": span})

    panel_conflicts: list[str] = []
    # Check 1: V-cut forbidden whenever copper is < 0.5 mm from any edge
    if depanel_mode == "v-cut" and (min_edge < EDGE_CONN_DETECT_MM - DFM_TOL_MM or detected_edge_conns):
        panel_conflicts.append(
            f"V-cut conflicts with edge copper (min_edge={min_edge:.2f} mm < 0.50 mm, conns={list(detected_edge_conns.keys())})"
        )

    # Check 2: Every detected edge connector edge must not be a full tab edge
    for ename, clist in detected_edge_conns.items():
        if ename not in sma_edges_cfg:
            panel_conflicts.append(
                f"Detected edge connector(s) {[c['ref'] for c in clist]} on '{ename}' edge not declared in sma_edges_local"
            )
        if ename in tab_edges_cfg:
            panel_conflicts.append(
                f"Full tab edge '{ename}' overlaps edge connector(s) {[c['ref'] for c in clist]}"
            )
        if ename in tab_intervals_cfg:
            for iv in tab_intervals_cfg[ename]:
                t0, t1 = float(iv[0]), float(iv[1])
                for c in clist:
                    c0, c1 = float(c["span_mm"][0]), float(c["span_mm"][1])
                    # Gap between [t0, t1] and [c0, c1]
                    gap = max(0.0, max(c0 - t1, t0 - c1))
                    if gap < TAB_SMA_MIN_GAP_MM - DFM_TOL_MM:
                        panel_conflicts.append(
                            f"Tab interval {ename} [{t0:.1f},{t1:.1f}] within {gap:.2f} mm (< {TAB_SMA_MIN_GAP_MM} mm) of {c['ref']} [{c0:.1f},{c1:.1f}]"
                        )

    # Check 3: Ensure at least 2 support sides (either full tab edges or valid tab intervals)
    support_edges = set(tab_edges_cfg) | {k for k, v in tab_intervals_cfg.items() if v}
    if len(support_edges) < 2:
        panel_conflicts.append(f"Fewer than 2 tab support edges configured: {sorted(support_edges)}")

    pass_panel = len(panel_conflicts) == 0
    overall_pass = pass_track and pass_clr and pass_edge and pass_panel

    return {
        "overall": "PASS" if overall_pass else "FAIL",
        "checks": [
            {
                "id": "6a",
                "name": "최소 선폭 (>= 0.15 mm)",
                "measured": f"{min_track:.3f} mm" if min_track is not None else "트랙 없음",
                "limit": f">= {DFM_MIN_TRACK_MM:.2f} mm",
                "status": "PASS" if pass_track else "FAIL",
                "detail": "" if pass_track else f"min_track={min_track:.3f} mm < 0.15 mm",
            },
            {
                "id": "6b",
                "name": "동층 이종네트 최소 간격 (>= 0.15 mm)",
                "measured": f"{min_clr:.3f} mm" if min_clr < float("inf") else "해당 없음",
                "limit": f">= {DFM_MIN_CLEARANCE_MM:.2f} mm",
                "status": "PASS" if pass_clr else "FAIL",
                "detail": min_clr_desc if pass_clr else "; ".join(clr_violations[:3]),
            },
            {
                "id": "6c",
                "name": "비존 구리-외곽(Edge.Cuts) 최소 이격 (>= 0.25 mm)",
                "measured": f"{min_edge:.3f} mm" if min_edge < float("inf") else "해당 없음",
                "limit": f">= {DFM_MIN_EDGE_CLEARANCE_MM:.2f} mm",
                "status": "PASS" if pass_edge else "FAIL",
                "detail": min_edge_desc if pass_edge else "; ".join(edge_violations[:3]),
            },
            {
                "id": "6d",
                "name": "판넬 분리 방식 vs 엣지 커넥터 간섭",
                "measured": (
                    f"{depanel_mode} | 감지 엣지커넥터: "
                    + (", ".join(f"{e}:{[c['ref'] for c in v]}" for e, v in sorted(detected_edge_conns.items())) or "없음")
                ),
                "limit": "V-cut 금지(엣지<0.5mm), SMA 변 탭 금지",
                "status": "PASS" if pass_panel else "FAIL",
                "detail": (
                    f"탭 허용변: {sorted(tab_edges_cfg)}"
                    + (f", 조건부 구간: {tab_intervals_cfg}" if tab_intervals_cfg else "")
                    if pass_panel
                    else "; ".join(panel_conflicts)
                ),
            },
        ],
        "detected_edge_connectors": dict(detected_edge_conns),
        "conflicts": panel_conflicts,
    }


# ---------------------------------------------------------------------------
# Board evaluation & Markdown report rendering
# ---------------------------------------------------------------------------

def run_board_vcheck(
    pcb_path: Path,
    board_id: str,
    profile: dict[str, Any],
    plate_mm: float = 10.0,
    eps_r: float = 4.2,
    h_sub_mm: float = 1.5,
    t_cu_mm: float = 0.035,
    run_3d: bool = False,
    grid_mm: float = 1.0,
    signoffs: dict[str, Any] | None = None,
) -> dict[str, Any]:
    board = pp.load_kicad_pcb(pcb_path)
    parasitics = pp.extract_board_parasitics(
        pcb_path,
        plate_mm=plate_mm,
        eps_r=eps_r,
        h_sub_mm=h_sub_mm,
        t_cu_mm=t_cu_mm,
    )

    c3d_map: dict[str, dict[str, Any]] = {}
    if run_3d:
        for net_name, spec in profile.get("laplace_3d", {}).items():
            res_3d = l3d.solve_pcb_net_capacitance(
                pcb_path=pcb_path,
                net_name=net_name,
                plate_mm=plate_mm,
                grid_mm=grid_mm,
                eps_r=eps_r,
                h_sub_mm=h_sub_mm,
                coils=spec.get("coils", []),
                board_data=board,
            )
            c3d_map[net_name] = res_3d

    item1 = _run_item1_hidden_lc(profile, parasitics, c3d_map)
    item2 = _run_item2_resonance(profile, parasitics, c3d_map)
    item3 = _run_item3_gnd_continuity(profile, parasitics)
    item4a, item4b = _run_item4_external_lines(profile, board)
    item5 = _run_item5_paired_symmetry(profile, parasitics, c3d_map)
    item6 = _run_item6_dfm_hard_gate(profile, pcb_path, board)
    item7_report = gen_pinmap.check_connector_pinmaps(
        board_ids=[board_id],
        repo_root=_REPO_ROOT,
        pcb_overrides={board_id: pcb_path},
    )
    item7 = item7_report["per_board_item7"][board_id]

    so = signoffs or {}

    def attach_signoff(rows: list[dict[str, Any]], item_tag: str, key_field: str) -> None:
        for r in rows:
            if r["status"] in FLAGGED_STATUSES:
                note = _lookup_signoff(so, board_id, item_tag, str(r[key_field]))
                r["justification"] = note if note else "TODO"
            else:
                r["justification"] = "자동 통과"

    attach_signoff(item1, "1", "net")
    attach_signoff(item2, "2", "target")
    attach_signoff(item3, "3", "net")
    attach_signoff(item4a, "4a", "entry")
    attach_signoff(item4b, "4b", "pair")
    attach_signoff(item5, "5", "pair")

    flagged_counts = {
        "item1": sum(1 for r in item1 if r["status"] in FLAGGED_STATUSES),
        "item2": sum(1 for r in item2 if r["status"] in FLAGGED_STATUSES),
        "item3": sum(1 for r in item3 if r["status"] in FLAGGED_STATUSES),
        "item4a": sum(1 for r in item4a if r["status"] in FLAGGED_STATUSES),
        "item4b": sum(1 for r in item4b if r["status"] in FLAGGED_STATUSES),
        "item5": sum(1 for r in item5 if r["status"] in FLAGGED_STATUSES),
    }

    return {
        "board_id": board_id,
        "title": profile.get("title", board_id),
        "spec_ids": profile.get("spec_ids", []),
        "pcb": parasitics["board"],
        "parameters": {
            "plate_mm": plate_mm,
            "eps_r": eps_r,
            "h_sub_mm": h_sub_mm,
            "t_cu_mm": t_cu_mm,
            "f_min_mhz": profile["f_min_mhz"],
            "f_max_mhz": profile["f_max_mhz"],
            "run_3d": run_3d,
            "grid_mm": grid_mm if run_3d else None,
        },
        "laplace_3d": c3d_map,
        "item1_hidden_lc": item1,
        "item2_resonance": item2,
        "item3_gnd_continuity": item3,
        "item4a_entry_caps": item4a,
        "item4b_coupling": item4b,
        "item5_paired_symmetry": item5,
        "item6_dfm": item6,
        "item7_pinmap": item7,
        "summary": {
            "item6_verdict": item6["overall"],
            "item7_verdict": item7["overall"],
            "flagged_counts": flagged_counts,
            "total_flagged_1_to_5": sum(flagged_counts.values()),
        },
    }


def _md_esc(text: Any) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ").strip()


def format_board_markdown(res: dict[str, Any]) -> str:
    b = res["pcb"]
    p = res["parameters"]
    s = res["summary"]
    lines: list[str] = [
        f"## Board: `{res['board_id']}` — {res['title']}",
        "",
        f"- **PCB**: `{b['path']}` (`sha256: {b['sha256'][:12]}...`, `{b['width_mm']:.2f} x {b['height_mm']:.2f} mm`)",
        f"- **Spec IDs**: `{', '.join(res['spec_ids'])}` | **측정 대역**: `{p['f_min_mhz']}–{p['f_max_mhz']} MHz`",
        f"- **환경 모델**: `h_sub={p['h_sub_mm']} mm`, `t_cu={p['t_cu_mm']} mm`, `eps_r={p['eps_r']}`, `plate={p['plate_mm']} mm`, `3D Laplace={'ON (h=' + str(p['grid_mm']) + 'mm)' if p['run_3d'] else 'OFF'}`",
        f"- **항목 6 판정:** {s['item6_verdict']} (`HARD GATE — FAIL 시 커밋 금지`)",
        f"- **항목 7 판정:** {s['item7_verdict']} (`HARD GATE — 커넥터 핀맵 불일치 시 커밋 금지`)",
        f"- **항목 1–5 표시 건수:** `{s['total_flagged_1_to_5']}`건 (`1:{s['flagged_counts']['item1']}`, `2:{s['flagged_counts']['item2']}`, `3:{s['flagged_counts']['item3']}`, `4a:{s['flagged_counts']['item4a']}`, `4b:{s['flagged_counts']['item4b']}`, `5:{s['flagged_counts']['item5']}`)",
    ]

    if res["laplace_3d"]:
        lines.append("")
        lines.append("### 3D 정전 해석 결과 (`tools/laplace_3d.py`)")
        lines.append("")
        lines.append("| Net | C_eff (pF) | Grid (mm) | Unknowns | Iters | Rel Residual | Runtime (s) |")
        lines.append("|---|---:|---:|---:|---:|---:|---:|")
        for n, d3 in res["laplace_3d"].items():
            st = d3["solver"]
            lines.append(
                f"| `{n}` | **{d3['C_eff_pF']:.3f}** | {d3['parameters']['grid_mm']:.2f} | "
                f"{st['unknowns']:,} | {st['iterations']} | `{st['rel_residual']:.2e}` | {st['runtime_s']:.2f} |"
            )

    # Item 1
    lines.extend([
        "",
        "### 항목 1 — 주요 마디 숨은 L·C (`> 10%` 임피던스 기준 → `계산 대상`)",
        "",
        "| 대상 네트 | f_max (MHz) | Z_local (Ω) | L_max (nH) | C_max (pF) | ωL/Z (%) | ωCZ (%) | 출처 | 판정 | 판정 근거 (spec 대입 결과 또는 영향 없음 근거 1줄) |",
        "|---|---:|---:|---:|---:|---:|---:|---|---|---|",
    ])
    for r in res["item1_hidden_lc"]:
        rl = f"{r['ratio_L_pct']:.1f}%" if r["ratio_L_pct"] is not None else "—"
        rc = f"{r['ratio_C_pct']:.1f}%" if r["ratio_C_pct"] is not None else "—"
        lm = f"{r['L_max_nH']:.2f}" if r["L_max_nH"] is not None else "—"
        cm = f"{r['C_max_pF']:.2f}" if r["C_max_pF"] is not None else "—"
        lines.append(
            f"| `{_md_esc(r['net'])}` | {r['f_max_mhz']:.2f} | {r['z_local_ohm']:.1f} | {lm} | {cm} | "
            f"{rl} | {rc} | {_md_esc(r['source'])} | {r['status']} | {_md_esc(r['justification'])} |"
        )

    # Item 2
    lines.extend([
        "",
        "### 항목 2 — 숨은 L·C 공진 주파수가 측정 대역 안 (`[f_res_min, f_res_max]` ∩ `[f_min, f_max]`)",
        "",
        "| 대상 LC 쌍 | L 범위 (nH) | C 범위 (pF) | 공진 범위 (MHz) | 대역 (MHz) | 판정 | 판정 근거 (spec 대입 결과 또는 영향 없음 근거 1줄) |",
        "|---|---|---|---|---|---|---|",
    ])
    for r in res["item2_resonance"]:
        fr = f"{r['f_res_min_mhz']:.2f}–{r['f_res_max_mhz']:.2f}" if r["f_res_min_mhz"] is not None else "—"
        lr = f"{r['L_range_nH'][0]:.2f}–{r['L_range_nH'][1]:.2f}"
        cr = f"{r['C_range_pF'][0]:.2f}–{r['C_range_pF'][1]:.2f}"
        bd = f"{r['band_mhz'][0]:.2f}–{r['band_mhz'][1]:.2f}"
        lines.append(
            f"| {_md_esc(r['target'])} | {lr} | {cr} | {fr} | {bd} | {r['status']} | {_md_esc(r['justification'])} |"
        )

    # Item 3
    lines.extend([
        "",
        "### 항목 3 — RF·측정 선 아래 GND 면 끊김 (`over_gnd < 99%` & 비차폐 `> 0.5 mm`)",
        "",
        "| 네트 | 총 길이 (mm) | GND 피복 (%) | 비차폐 길이 (mm) | 판정 | 판정 근거 (spec 대입 결과 또는 영향 없음 근거 1줄) |",
        "|---|---:|---:|---:|---|---|",
    ])
    for r in res["item3_gnd_continuity"]:
        lines.append(
            f"| `{_md_esc(r['net'])}` | {r['total_length_mm']:.2f} | {r['over_gnd_frac_pct']:.1f}% | "
            f"{r['unshielded_mm']:.2f} | {r['status']} | {_md_esc(r['justification'])} |"
        )

    # Item 4a
    lines.extend([
        "",
        "### 항목 4a — 외부 유입선 커넥터 입구 5 mm 이내 커패시터 유무",
        "",
        "| 유입 핀 (네트) | 최근접 캡 | 패드 끝 거리 (mm) | 중심 거리 (mm) | 판정 | 판정 근거 (spec 대입 결과 또는 영향 없음 근거 1줄) |",
        "|---|---|---:|---:|---|---|",
    ])
    if res["item4a_entry_caps"]:
        for r in res["item4a_entry_caps"]:
            ed = f"{r['edge_dist_mm']:.2f}" if r["edge_dist_mm"] is not None else "—"
            cd = f"{r['center_dist_mm']:.2f}" if r["center_dist_mm"] is not None else "—"
            lines.append(
                f"| {_md_esc(r['entry'])} | `{_md_esc(r['nearest_cap'])}` | {ed} | {cd} | "
                f"{r['status']} | {_md_esc(r['justification'])} |"
            )
    else:
        lines.append("| (외부 전원·USB·리본 유입선 없음 — 수동 RF 지그) | — | — | — | 통과 | 자동 통과 |")

    # Item 4b
    lines.extend([
        "",
        "### 항목 4b — 외부 유입선 vs 측정 경로 병행 (`≤ 1 mm`, `≥ 5 mm`) / 면대면 중첩 (`≥ 1 mm²`)",
        "",
        "| 쌍 (유입선 vs 측정선) | 병행 길이 (mm) | 최소 간격 (mm) | 면대면 중첩 (mm²) | 판정 | 판정 근거 (spec 대입 결과 또는 영향 없음 근거 1줄) |",
        "|---|---:|---:|---:|---|---|",
    ])
    for r in res["item4b_coupling"]:
        mg = f"{r['min_gap_mm']:.2f}" if r["min_gap_mm"] is not None else "—"
        lines.append(
            f"| {_md_esc(r['pair'])} | {r['overlap_mm']:.2f} | {mg} | {r['broadside_mm2']:.2f} | "
            f"{r['status']} | {_md_esc(r['justification'])} |"
        )

    # Item 5
    lines.extend([
        "",
        "### 항목 5 — 짝 선 대칭 (`|ΔL| > 2.0 mm` 또는 `|ΔC| > 0.5 pF`)",
        "",
        "| 짝 선 | L_A / L_B (mm) | ΔL (mm) | C_A / C_B (pF) | ΔC (pF) | 판정 | 판정 근거 (spec 대입 결과 또는 영향 없음 근거 1줄) |",
        "|---|---|---:|---|---:|---|---|",
    ])
    if res["item5_paired_symmetry"]:
        for r in res["item5_paired_symmetry"]:
            ls = f"{r['len_a_mm']:.2f} / {r['len_b_mm']:.2f}" if r["len_a_mm"] is not None else "—"
            dl = f"{r['dL_mm']:.2f}" if r["dL_mm"] is not None else "—"
            cs = f"{r['c_a_pF']:.3f} / {r['c_b_pF']:.3f}" if r["c_a_pF"] is not None else "—"
            dc = f"{r['dC_pF']:.3f}" if r["dC_pF"] is not None else "—"
            lines.append(
                f"| {_md_esc(r['pair'])} | {ls} | {dl} | {cs} | {dc} | {r['status']} | {_md_esc(r['justification'])} |"
            )
    else:
        lines.append("| (대칭 짝 선 없음) | — | — | — | — | 통과 | 자동 통과 |")

    # Item 6
    lines.extend([
        "",
        f"### 항목 6 — 제작(DFM) 자동 실패 판정: **{res['item6_dfm']['overall']}**",
        "",
        "| ID | 검사 항목 | 실측치 | 기준 | 판정 | 상세 |",
        "|---|---|---|---|---|---|",
    ])
    for c in res["item6_dfm"]["checks"]:
        lines.append(
            f"| {c['id']} | {_md_esc(c['name'])} | {_md_esc(c['measured'])} | {_md_esc(c['limit'])} | "
            f"**{c['status']}** | {_md_esc(c['detail'])} |"
        )

    # Item 7
    item7 = res["item7_pinmap"]
    lines.extend([
        "",
        f"### 항목 7: 커넥터 핀맵 일치 검사 — **{item7['overall']}**",
        "",
        "| ID | 검사 항목 | 실측치 | 기준 | 판정 | 상세 |",
        "|---|---|---|---|---|---|",
    ])
    for c in item7["checks"]:
        lines.append(
            f"| {c['id']} | {_md_esc(c['name'])} | {_md_esc(c['measured'])} | {_md_esc(c['limit'])} | "
            f"**{c['status']}** | {_md_esc(c['detail'])} |"
        )

    lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Signoff & Commit Gate Checker (--check-signoff)
# ---------------------------------------------------------------------------

def _is_valid_justification(text: str) -> bool:
    cleaned = text.strip().strip("`*_ ")
    low = cleaned.lower()
    if low in INVALID_SIGNOFF_EXACT:
        return False
    for bad in INVALID_SIGNOFF_SUBSTR:
        if re.search(rf"(?<![a-z0-9]){re.escape(bad)}(?![a-z0-9])", low):
            return False
    return len(cleaned) >= 3


def _extract_board_id_from_header(board_header: str) -> str | None:
    """Extract canonical board_id from a '## Board: `lisn_main` — ...' header."""
    m = re.match(r"^`?([a-z0-9_]+)`?\b", board_header.strip(), re.IGNORECASE)
    return m.group(1) if m else None


def check_signoff_markdown(
    md_path: Path,
    repo_root: Path | None = None,
    pcb_overrides: dict[str, Path] | None = None,
) -> tuple[bool, list[str], dict[str, Any]]:
    """Verify commit gate on a vcheck markdown file (Items 1-6 + live Item 7 pinmap check).

    Returns (passed, error_messages, stats).
    """
    text = md_path.read_text(encoding="utf-8-sig")
    lines = text.splitlines()

    errors: list[str] = []
    boards_seen: list[str] = []
    board_ids_seen: list[str] = []
    item6_seen: dict[str, str] = {}
    item7_md_seen: dict[str, str] = {}
    current_board = "(unknown)"
    current_section = ""
    flagged_total = 0
    signed_total = 0

    in_table = False
    status_col = -1
    just_col = -1

    for lineno, raw_line in enumerate(lines, start=1):
        line = raw_line.strip()

        m_board = re.match(r"^##\s+(?:Board|보드)\s*:\s*(.+)$", line, re.IGNORECASE)
        if m_board:
            current_board = m_board.group(1).strip()
            boards_seen.append(current_board)
            bid = _extract_board_id_from_header(current_board)
            if bid and bid not in board_ids_seen:
                board_ids_seen.append(bid)
            current_section = ""
            in_table = False
            continue

        m_sec = re.match(r"^###\s+(.+)$", line)
        if m_sec:
            current_section = m_sec.group(1).strip()
            in_table = False
            status_col = -1
            just_col = -1
            m_i6_hdr = re.search(r"항목\s*6.*?(PASS|FAIL)", current_section)
            if m_i6_hdr:
                verdict = m_i6_hdr.group(1)
                if item6_seen.get(current_board) != "FAIL":
                    item6_seen[current_board] = verdict
                if verdict != "PASS":
                    errors.append(f"L{lineno} [{current_board}] Item 6 DFM HARD FAIL (커밋 금지)")
            m_i7_hdr = re.search(r"항목\s*7.*?(PASS|FAIL)", current_section)
            if m_i7_hdr:
                verdict = m_i7_hdr.group(1)
                if item7_md_seen.get(current_board) != "FAIL":
                    item7_md_seen[current_board] = verdict
                if verdict != "PASS":
                    errors.append(f"L{lineno} [{current_board}] Item 7 Pinmap HARD FAIL (커밋 금지)")
            continue

        m_i6_bullet = re.match(r"^-\s+\*\*항목\s*6\s*판정:\*\*\s*(PASS|FAIL)\b", line)
        if m_i6_bullet:
            verdict = m_i6_bullet.group(1)
            if item6_seen.get(current_board) != "FAIL":
                item6_seen[current_board] = verdict
            if verdict != "PASS":
                errors.append(f"L{lineno} [{current_board}] Item 6 DFM HARD FAIL (커밋 금지)")
            continue

        m_i7_bullet = re.match(r"^-\s+\*\*항목\s*7\s*판정:\*\*\s*(PASS|FAIL)\b", line)
        if m_i7_bullet:
            verdict = m_i7_bullet.group(1)
            if item7_md_seen.get(current_board) != "FAIL":
                item7_md_seen[current_board] = verdict
            if verdict != "PASS":
                errors.append(f"L{lineno} [{current_board}] Item 7 Pinmap HARD FAIL (커밋 금지)")
            continue

        if line.startswith("|") and line.endswith("|"):
            cells = [c.replace("\\|", "|").strip() for c in re.split(r"(?<!\\)\|", line[1:-1])]
            if not in_table:
                # Header row
                in_table = True
                status_col = -1
                just_col = -1
                for idx, h in enumerate(cells):
                    if h == "판정":
                        status_col = idx
                    elif "판정 근거" in h:
                        just_col = idx
                continue
            # Separator row (---)
            if all(re.match(r"^:?-{2,}:?$", c) for c in cells if c):
                continue

            # Check Item 6 sub-table rows as well
            if "항목 6" in current_section and status_col >= 0 and status_col < len(cells):
                st_clean = cells[status_col].strip("*` ")
                if st_clean == "FAIL":
                    errors.append(f"L{lineno} [{current_board}] Item 6 sub-check FAIL: {cells[0]} {cells[1]}")
                continue

            # Check Item 7 sub-table rows if present in markdown
            if "항목 7" in current_section and status_col >= 0 and status_col < len(cells):
                st_clean = cells[status_col].strip("*` ")
                if st_clean == "FAIL":
                    errors.append(f"L{lineno} [{current_board}] Item 7 sub-check FAIL: {cells[0]} {cells[1]}")
                continue

            # Check Items 1-5 flagged rows
            if status_col >= 0 and just_col >= 0 and max(status_col, just_col) < len(cells):
                st_clean = cells[status_col].strip("*` ")
                just_text = cells[just_col]
                if st_clean in FLAGGED_STATUSES:
                    flagged_total += 1
                    if _is_valid_justification(just_text):
                        signed_total += 1
                    else:
                        errors.append(
                            f"L{lineno} [{current_board}] {current_section} | '{cells[0]}' "
                            f"({st_clean}) missing valid signoff (got: {just_text!r})"
                        )
        else:
            in_table = False

    if not boards_seen:
        errors.append(f"No '## Board:' sections found in {md_path}")
    for b in boards_seen:
        if b not in item6_seen:
            errors.append(f"[{b}] Missing Item 6 DFM verdict")

    # Live Item 7 verification for all recognized boards in the markdown file
    # (includes inter-board J_CTRL 3-way check whenever lisn_main, isn_t8, or ctrl_common is present)
    item7_live_verdicts: dict[str, str] = {}
    if board_ids_seen:
        root = Path(repo_root) if repo_root else _REPO_ROOT
        live_i7 = gen_pinmap.check_connector_pinmaps(
            board_ids=board_ids_seen,
            repo_root=root,
            pcb_overrides=pcb_overrides,
        )
        for bid, b_res in live_i7["per_board_item7"].items():
            item7_live_verdicts[bid] = b_res["overall"]
        if live_i7["overall"] != "PASS":
            for e in live_i7["errors"]:
                errors.append(f"[Live Item 7 HARD FAIL] {e}")

    # Deduplicate errors preserving order
    dedup_errors = list(dict.fromkeys(errors))
    passed = len(dedup_errors) == 0
    stats = {
        "boards_checked": len(boards_seen),
        "item6_verdicts": item6_seen,
        "item7_verdicts": item7_live_verdicts,
        "item7_md_verdicts": item7_md_seen,
        "flagged_items_1_to_5": flagged_total,
        "signed_off": signed_total,
        "missing_signoffs": flagged_total - signed_total,
    }
    return passed, dedup_errors, stats


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Automated 7-item PCB V-check, DFM, and connector pinmap commit gate."
    )
    parser.add_argument("pcb", nargs="?", help="Path to KiCad .kicad_pcb file (single-board mode)")
    parser.add_argument("--board", help="Board profile ID from vcheck_boards.json (single-board mode)")
    parser.add_argument("--boards", help="Comma-separated board IDs for multi-board report (uses default_pcb)")
    parser.add_argument("--config", default=str(DEFAULT_BOARDS_JSON), help="Path to vcheck_boards.json")
    parser.add_argument("--out", help="Output markdown report path")
    parser.add_argument("--out-json", help="Optional output JSON path")
    parser.add_argument("--append", action="store_true", help="Append board section to existing --out markdown file")
    parser.add_argument("--run-3d", action="store_true", help="Run 3D Laplace solver for configured boards/nets")
    parser.add_argument("--grid-mm", type=float, default=1.0, help="3D Laplace grid step h [mm] (default: 1.0)")
    parser.add_argument("--plate-mm", type=float, default=10.0, help="Metal reference plate distance [mm] (default: 10.0)")
    parser.add_argument("--eps-r", type=float, default=4.2, help="FR-4 relative permittivity (default: 4.2)")
    parser.add_argument("--h-sub-mm", type=float, default=1.5, help="FR-4 dielectric thickness [mm] (default: 1.5)")
    parser.add_argument("--t-cu-mm", type=float, default=0.035, help="Copper thickness [mm] (default: 0.035)")
    parser.add_argument("--signoff-json", help="Optional JSON file with 1-line signoff justifications")
    parser.add_argument("--check-signoff", help="Verify commit gate on an existing vcheck markdown report (EXIT 0/1)")
    parser.add_argument(
        "--pcb-override",
        action="append",
        default=[],
        help="Optional board_id=path override for live Item 7 verification (repeatable)",
    )
    args = parser.parse_args(argv)

    pcb_overrides: dict[str, Path] = {}
    for item in args.pcb_override:
        if "=" not in item:
            parser.error(f"Invalid --pcb-override {item!r}; expected board_id=path")
        k, v = item.split("=", 1)
        pcb_overrides[k.strip()] = Path(v.strip())

    if args.check_signoff:
        md_path = Path(args.check_signoff)
        if not md_path.exists():
            print(f"[SIGNOFF FAIL] File not found: {md_path}", file=sys.stderr)
            return 1
        passed, errs, st = check_signoff_markdown(md_path, pcb_overrides=pcb_overrides or None)
        verdict = "PASS" if passed else "FAIL"
        print(
            f"[SIGNOFF {verdict}] {md_path}: boards={st['boards_checked']}, "
            f"flagged(1-5)={st['flagged_items_1_to_5']}, signed={st['signed_off']}, "
            f"item6={st['item6_verdicts']}, item7={st['item7_verdicts']}"
        )
        for e in errs:
            print(f"  - {e}", file=sys.stderr)
        return 0 if passed else 1

    cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
    boards_cfg = cfg["boards"]

    signoffs: dict[str, Any] = {}
    if args.signoff_json:
        signoffs = json.loads(Path(args.signoff_json).read_text(encoding="utf-8"))

    targets: list[tuple[str, Path]] = []
    if args.boards:
        for bid in [x.strip() for x in args.boards.split(",") if x.strip()]:
            if bid not in boards_cfg:
                parser.error(f"Unknown board ID {bid!r}. Available: {sorted(boards_cfg)}")
            pcb_p = _REPO_ROOT / boards_cfg[bid]["default_pcb"]
            targets.append((bid, pcb_p))
    elif args.board:
        if args.board not in boards_cfg:
            parser.error(f"Unknown board ID {args.board!r}. Available: {sorted(boards_cfg)}")
        pcb_p = Path(args.pcb) if args.pcb else (_REPO_ROOT / boards_cfg[args.board]["default_pcb"])
        targets.append((args.board, pcb_p))
    else:
        parser.error("Provide --board <id> [pcb] or --boards <id1,id2,...> or --check-signoff <file.md>")

    results: list[dict[str, Any]] = []
    md_sections: list[str] = []

    for bid, pcb_p in targets:
        res = run_board_vcheck(
            pcb_path=pcb_p,
            board_id=bid,
            profile=boards_cfg[bid],
            plate_mm=args.plate_mm,
            eps_r=args.eps_r,
            h_sub_mm=args.h_sub_mm,
            t_cu_mm=args.t_cu_mm,
            run_3d=args.run_3d,
            grid_mm=args.grid_mm,
            signoffs=signoffs,
        )
        results.append(res)
        md_sections.append(format_board_markdown(res))
        s = res["summary"]
        print(
            f"[VCHECK] {bid:12s} | Item6={s['item6_verdict']:4s} | Item7={s['item7_verdict']:4s} | "
            f"flagged(1-5)={s['total_flagged_1_to_5']:2d} "
            f"(1:{s['flagged_counts']['item1']}, 2:{s['flagged_counts']['item2']}, "
            f"3:{s['flagged_counts']['item3']}, 4a:{s['flagged_counts']['item4a']}, "
            f"4b:{s['flagged_counts']['item4b']}, 5:{s['flagged_counts']['item5']})"
        )

    if args.out:
        out_p = Path(args.out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        body = "\n---\n\n".join(md_sections)
        if args.append and out_p.exists():
            prev = out_p.read_text(encoding="utf-8")
            sep = "\n---\n\n" if prev.strip() else ""
            out_p.write_text(prev.rstrip() + sep + body, encoding="utf-8")
        else:
            header = (
                "# PCB 자동 V-Check 보고서 (7대 검증 항목)\n\n"
                "- 생성 도구: `tools/vcheck.py` (기준: `tools/vcheck_boards.json`, `tools/pcb_parasitics.py`, `tools/laplace_3d.py`, `tools/gen_pinmap.py`)\n"
                "- 커밋 게이트: `python -B tools/vcheck.py --check-signoff <this_file.md>` "
                "(항목 6·항목 7 전 보드 `PASS` 및 항목 1–5 모든 표시 행에 `TODO` 없는 1줄 근거 필수)\n\n"
                "---\n\n"
            )
            out_p.write_text(header + body, encoding="utf-8")

    if args.out_json:
        oj = Path(args.out_json)
        oj.parent.mkdir(parents=True, exist_ok=True)
        payload = results[0] if len(results) == 1 else {"boards": results}
        oj.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    # Return non-zero if any board failed Item 6 DFM or Item 7 pinmap hard gate
    any_hard_fail = any(
        (r["summary"]["item6_verdict"] != "PASS") or (r["summary"]["item7_verdict"] != "PASS")
        for r in results
    )
    return 1 if any_hard_fail else 0


if __name__ == "__main__":
    raise SystemExit(main())
