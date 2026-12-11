#!/usr/bin/env python3
r"""
Deterministic KiCad 10.0 Panel 2 (304 x 295 mm) Builder & CAM Exporter
for D:\emc_bench (R3-panel2).

Generates:
  - hw/panel2/panel2_304x295.kicad_pcb
  - hw/panel2/out/panel2/gerbers/  (Protel RS-274X Gerbers + Excellon PTH/NPTH Drills + Map)
  - hw/panel2/out/panel2/panel2_cpl_vendor_left_only.csv
  - hw/panel2/out/panel2/panel2_bom_vendor_left_only.csv
  - hw/panel2/out/panel2/panel2_fab_drawing.svg
  - hw/panel2/out/panel2/README_CAM.txt
  - hw/panel2/out/boards/<board>/  (Standalone Gerbers + Drills + CPL for all 9 models)
  - hw/panel2/out/emc_bench_panel2_<revision>_gerber.zip

Read-only with respect to hw/lisn, hw/isn, hw/ctrl, hw/fixtures, ai/bom_v2.csv.
"""

from __future__ import annotations

import argparse
import copy
import csv
import math
import os
import re
import shutil
import subprocess
import uuid
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

ROOT = Path(__file__).resolve().parents[1]
KICAD_CLI = Path(r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe")

PANEL_DIR = ROOT / "hw" / "panel2"
BOM_V2_PATH = ROOT / "ai" / "bom_v2.csv"
PACKAGE_STATUS = {
    "R3": "판넬 패키지 검토 대기",
    "R3-A": "A안 내부 보관본 · 제작 발송 보류",
    "R3-B": "B안 비교본 · 전기 검증 중 · 제작 발송 보류",
    "R3-final": "판넬 패키지 검토 대기",
}

PANEL_W = 304.0
PANEL_H = 295.0
RAIL_LR = 8.0
RAIL_TB = 5.0

# 9 unique board models (source files are strictly read-only)
BOARD_MODELS = {
    "lisn_main":   ("hw/lisn/lisn_main.kicad_pcb",                   "hw/lisn/lisn_main.net.xml"),
    "isn_t8":      ("hw/isn/isn_t8/isn_t8.kicad_pcb",                "hw/isn/isn_t8/isn_t8.net.xml"),
    "bms_isn":     ("hw/isn/bms_isn/bms_isn.kicad_pcb",              "hw/isn/bms_isn/bms_isn.net.xml"),
    "ctrl_common": ("hw/ctrl/ctrl_common/ctrl_common.kicad_pcb",     "hw/ctrl/ctrl_common/ctrl_common.net.xml"),
    "limiter2":    ("hw/fixtures/limiter2/limiter2.kicad_pcb",       "hw/fixtures/limiter2/limiter2.net.xml"),
    "lpad_150_50": ("hw/fixtures/lpad_150_50/lpad_150_50.kicad_pcb", "hw/fixtures/lpad_150_50/lpad_150_50.net.xml"),
    "iec100_term": ("hw/fixtures/iec100_term/iec100_term.kicad_pcb", "hw/fixtures/iec100_term/iec100_term.net.xml"),
    "osl_starjig": ("hw/fixtures/osl_starjig/osl_starjig.kicad_pcb", "hw/fixtures/osl_starjig/osl_starjig.net.xml"),
    "coil_jig":    ("hw/fixtures/coil_jig/coil_jig.kicad_pcb",       "hw/fixtures/coil_jig/coil_jig.net.xml"),
}

# Exact P3.md coordinates: (uid, unit_name, model_key, x, y, w_rot, h_rot, rot_cw_deg, zone)
UNITS = [
    ("U01", "LISN_MAIN",      "lisn_main",    11.0,   8.0, 175.0, 125.0,  0, "LEFT"),
    ("U02", "ISN_T8",         "isn_t8",       94.0, 136.0, 100.0, 145.0, 90, "LEFT"),
    ("U03", "BMS_ISN",        "bms_isn",      11.0, 136.0,  80.0,  55.0,  0, "LEFT"),
    ("U04", "CTRL_1",         "ctrl_common",  11.0, 194.0,  60.0,  45.0,  0, "LEFT"),
    ("U05", "CTRL_2",         "ctrl_common",  11.0, 242.0,  60.0,  45.0,  0, "LEFT"),
    ("U06", "Limiter2_1",     "limiter2",    197.0,   8.0,  38.0,  55.0,  0, "RIGHT"),
    ("U07", "Limiter2_2",     "limiter2",    238.0,   8.0,  55.0,  38.0, 90, "RIGHT"),
    ("U08", "150_50_LPad_x2", "lpad_150_50", 197.0,  66.0,  45.0,  60.0,  0, "RIGHT"),
    ("U09", "IEC100_Term",    "iec100_term", 197.0, 129.0,  65.0, 100.0,  0, "RIGHT"),
    ("U10", "OSL_StarJig",    "osl_starjig", 197.0, 232.0,  90.0,  55.0,  0, "RIGHT"),
    ("U11", "CoilJig",        "coil_jig",    245.0,  49.0,  40.0,  75.0, 90, "RIGHT"),
]

# Rail tooling holes (P3.md centers, Ø3.2 mm NPTH per R3 spec)
TOOLING_HOLES = [
    ("TH1",   4.0,  12.0, 3.2),
    ("TH2",   4.0, 283.0, 3.2),
    ("TH3", 300.0,  12.0, 3.2),
    ("TH4", 300.0, 283.0, 3.2),
]

# 3 asymmetric global fiducials (P3.md centers, Ø1.0 mm F.Cu + Ø2.0 mm F.Mask)
FIDUCIALS = [
    ("FID1",   4.0,  28.0),
    ("FID2",   4.0, 267.0),
    ("FID3", 300.0,  38.0),
]

# Solid FR-4 panel frame (rails + structural waste ribs/bridges)
SOLID_RAILS_AND_RIBS = [
    ("RAIL_L",   0.0,   0.0,   8.0, 295.0),
    ("RAIL_R", 296.0,   0.0, 304.0, 295.0),
    ("RAIL_T",   0.0,   0.0, 304.0,   5.0),
    ("RAIL_B",   0.0, 290.0, 304.0, 295.0),
    ("RIB_A",  189.0,   5.0, 194.0, 133.0),  # Central vertical spine (Top Rail -> y=133)
    ("RIB_B",   74.0, 194.0,  91.0, 290.0),  # Left-center vertical web (Bottom Rail -> y=194)
    ("RIB_RE", 288.0,  49.0, 296.0, 124.0),  # Right-rail inner extension alongside CoilJig
    ("HUB_C",  238.0,  49.0, 242.0,  63.0),  # 4-way waste coupon bridge between Lim1/Lim2/LPad/CoilJig
]

# Breakout tabs: (name, orient 'H'|'V', x1, y1, x2, y2, mb_edges)
# orient 'H': horizontal bridge spanning x1..x2 (3mm gap), tab width y2-y1; mb_edges subset of {'L','R'}
# orient 'V': vertical bridge spanning y1..y2 (3mm gap), tab width x2-x1; mb_edges subset of {'T','B'}
# mb_edges specifies which side(s) of the tab abut a PCB unit outline and receive a mousebite drill row.
TABS = [
    # U01 LISN_MAIN (X=11..186, Y=8..133) - Bottom SMA J5 forbidden
    ("LISN_T1",     "V",  37.2,   5.0,  42.8,   8.0, ("B",)),
    ("LISN_T2",     "V",  97.2,   5.0, 102.8,   8.0, ("B",)),
    ("LISN_T3",     "V", 157.2,   5.0, 162.8,   8.0, ("B",)),
    ("LISN_L1",     "H",   8.0,  37.2,  11.0,  42.8, ("R",)),
    ("LISN_L2",     "H",   8.0,  97.2,  11.0, 102.8, ("R",)),
    ("LISN_R1",     "H", 186.0,  37.2, 189.0,  42.8, ("L",)),
    ("LISN_R2",     "H", 186.0,  97.2, 189.0, 102.8, ("L",)),

    # U03 BMS_ISN (X=11..91, Y=136..191) - Bottom SMA J3 forbidden; Top faces LISN SMA
    ("BMS_L1",      "H",   8.0, 149.2,  11.0, 154.8, ("R",)),
    ("BMS_L2",      "H",   8.0, 173.2,  11.0, 178.8, ("R",)),
    ("BMS_ISN_1",   "H",  91.0, 149.2,  94.0, 154.8, ("L", "R")),
    ("BMS_ISN_2",   "H",  91.0, 173.2,  94.0, 178.8, ("L", "R")),

    # U02 ISN_T8 (X=94..194, Y=136..281) - Bottom SMA J10 forbidden; Right faces IEC100/OSL SMAs
    ("ISN_L3",      "H",  91.0, 212.2,  94.0, 217.8, ("R",)),
    ("ISN_L4",      "H",  91.0, 255.2,  94.0, 260.8, ("R",)),
    ("ISN_TR",      "V", 189.0, 133.0, 194.0, 136.0, ("B",)),

    # U04 CTRL_1 (X=11..71, Y=194..239) - Top faces BMS SMA; Left avoids USB-C center (y=211-222) & H1/H3
    ("CTRL1_L1",    "H",   8.0, 203.0,  11.0, 208.0, ("R",)),
    ("CTRL1_L2",    "H",   8.0, 225.0,  11.0, 230.0, ("R",)),
    ("CTRL1_R1",    "H",  71.0, 203.2,  74.0, 208.8, ("L",)),
    ("CTRL1_R2",    "H",  71.0, 224.2,  74.0, 229.8, ("L",)),
    ("CTRL12_1",    "V",  23.2, 239.0,  28.8, 242.0, ("T", "B")),
    ("CTRL12_2",    "V",  53.2, 239.0,  58.8, 242.0, ("T", "B")),

    # U05 CTRL_2 (X=11..71, Y=242..287) - Left avoids USB-C center (y=259-270) & H1/H3
    ("CTRL2_L1",    "H",   8.0, 251.0,  11.0, 256.0, ("R",)),
    ("CTRL2_L2",    "H",   8.0, 273.0,  11.0, 278.0, ("R",)),
    ("CTRL2_R1",    "H",  71.0, 251.2,  74.0, 256.8, ("L",)),
    ("CTRL2_R2",    "H",  71.0, 272.2,  74.0, 277.8, ("L",)),
    ("CTRL2_B1",    "V",  23.2, 287.0,  28.8, 290.0, ("T",)),
    ("CTRL2_B2",    "V",  53.2, 287.0,  58.8, 290.0, ("T",)),

    # U06 Limiter2_1 (X=197..235, Y=8..63) - Top/Bottom SMAs forbidden
    ("LIM1_L1",     "H", 194.0,  21.2, 197.0,  26.8, ("R",)),
    ("LIM1_L2",     "H", 194.0,  44.2, 197.0,  49.8, ("R",)),
    ("LIM1_RHUB",   "H", 235.0,  49.0, 238.0,  54.6, ("L",)),

    # U07 Limiter2_2 (X=238..293, Y=8..46) - Left/Right SMAs forbidden
    ("LIM2_T1",     "V", 251.2,   5.0, 256.8,   8.0, ("B",)),
    ("LIM2_T2",     "V", 274.2,   5.0, 279.8,   8.0, ("B",)),
    ("LIM2_BHUB",   "V", 238.0,  46.0, 242.0,  49.0, ("T",)),
    ("LIM2_BEXT",   "V", 288.0,  46.0, 293.0,  49.0, ("T",)),

    # U08 150_50_LPad_x2 (X=197..242, Y=66..126) - Left/Right SMAs forbidden
    ("LPAD_THUB",   "V", 238.0,  63.0, 242.0,  66.0, ("B",)),
    ("LPAD_IEC_1",  "V", 208.2, 126.0, 213.8, 129.0, ("T", "B")),
    ("LPAD_IEC_2",  "V", 226.2, 126.0, 231.8, 129.0, ("T", "B")),

    # U09 IEC100_Term (X=197..262, Y=129..229) <-> U10 OSL_StarJig (X=197..287, Y=232..287)
    # OSL_StarJig safe zones: Top x in [207, 237], Bottom x in [232, 258]
    ("IEC_OSL_1",   "V", 211.2, 229.0, 216.8, 232.0, ("T", "B")),
    ("IEC_OSL_2",   "V", 225.2, 229.0, 230.8, 232.0, ("T", "B")),
    ("OSL_B1",      "V", 233.2, 287.0, 238.8, 290.0, ("T",)),
    ("OSL_B2",      "V", 247.2, 287.0, 252.8, 290.0, ("T",)),

    # U11 CoilJig (X=245..285, Y=49..124) - Top/Bottom SMAs forbidden
    ("COIL_LHUB",   "H", 242.0,  57.4, 245.0,  63.0, ("R",)),
    ("COIL_R1",     "H", 285.0,  63.2, 288.0,  68.8, ("L",)),
    ("COIL_R2",     "H", 285.0, 104.2, 288.0, 109.8, ("L",)),
]

# Canonical MPN -> BOM_ID map for the 5 left-zone active boards (matching ai/bom_v2.csv + BOM-97)
MPN_TO_BOM = {
    "TT1-6-KK81+":          "BOM-01",
    "1462051-2":            "BOM-03",
    "G6K-2F-RF-DC5":        "BOM-04",
    "G2RL-1-E DC5":         "BOM-05",
    "SER2918H-153KL":       "BOM-06",
    "744272222":            "BOM-07",
    "ACT1210-101-2P-TL00":  "BOM-08",
    "STM32F072CBT6":        "BOM-14",
    "TBD62003AFWG-EL":      "BOM-15",
    "AP2112K-3.3TRG1":      "BOM-16",
    "USBLC6-2SC6":          "BOM-17",
    "USB4105-GF-A":         "BOM-18",
    "DLW31SN900SQ2L":       "BOM-19",
    "FBMH3216HM221NT":      "BOM-20",
    "LTC4359CMS8#PBF":      "BOM-30",
    "IRFR4615TRLPBF":       "BOM-31",
    "SMCJ60CA":             "BOM-32",
    "01110501Z":            "BOM-34",
    "BAV99-QR":             "BOM-37",
    "RG3216P-4020-B-T1":    "BOM-40",
    "CRM2512-FX-2000ELF":   "BOM-42",
    "CRM2512-FX-1R00ELF":   "BOM-43",
    "CRM2512-FX-4701ELF":   "BOM-44",
    "GRM31C5C2A104JA01L":   "BOM-53",
    "GRM31CR72A105MA01L":   "BOM-56",
    "YFF31AH2A105MT0Y0N":   "BOM-58",
    "885012214003":         "BOM-59",
    "142-0701-851":         "BOM-60",
    "RJHSE5380":            "BOM-61",
    "1984633":              "BOM-62",
    "1729128":              "BOM-63",
    "1581-02":              "BOM-64",
    "61300411121":          "BOM-68",
    "61300611121":          "BOM-68",
    "MMSZ5231B-7-F":        "BOM-69",
    "S1B-13-F":             "BOM-70",
    "INA241A3IDR":          "BOM-71",
    "WSL2512R0200FEA":      "BOM-72",
    "B57621C5103J062":      "BOM-73",
    "TNPW1206200KBEEN":     "BOM-74",
    "RT1206BRD0710KL":      "BOM-75",
    "PTS645SM43SMTR92 LFS": "BOM-79",
    "IM03GR":               "BOM-86",
    "61201621621":          "BOM-89",
    "BZG03C75-M3_A-08":     "BOM-90",
    "BZG03C75-M3-08":       "BOM-90",
    "C1206C473K2RACTU":     "BOM-91",
    "CRM2512-FX-2001ELF":   "BOM-92",
    "DDZ9699S-7":           "BOM-93",
    "SMAT70A-13-F":         "BOM-94",
    "SMCJ85A":              "BOM-95",
    "CC1206DRNPO9BN6R8":    "BOM-96",
    "AISC-1206-R12J-T":     "BOM-97",
    "AISC-1206-R15J-T":     "BOM-98",
    # BOM-67 (1206 LV MLCC + LEDs)
    "C1206C104K5RACTU":     "BOM-67",
    "C1206C105K3RACTU":     "BOM-67",
    "C1206C475K5RACAUTO":   "BOM-67",
    "CL31B106KBHNNNE":      "BOM-67",
    "LTST-C230KGKT":        "BOM-67",
    "LTST-C230KSKT":        "BOM-67",
}

CTRL_MPN_ALIAS = {
    "C1206C104": "C1206C104K5RACTU",
    "C1206C105": "C1206C105K3RACTU",
    "C1206C475": "C1206C475K5RACAUTO",
    "CC1210106": "CL31B106KBHNNNE",
}


# ---------------------------------------------------------------------------
# S-expression Parser & Writer (UTF-8 safe, lossless)
# ---------------------------------------------------------------------------

TOKEN_RE = re.compile(r'"(?:\\.|[^"\\])*"|\(|\)|[^\s()]+')


def parse_sexp(text: str):
    tokens = TOKEN_RE.findall(text)
    stack = [[]]
    for tok in tokens:
        if tok == "(":
            lst = []
            stack[-1].append(lst)
            stack.append(lst)
        elif tok == ")":
            stack.pop()
        else:
            stack[-1].append(tok)
    return stack[0][0]


def unquote(s: str) -> str:
    if isinstance(s, str) and len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        inner = s[1:-1]
        out = []
        i = 0
        n = len(inner)
        while i < n:
            ch = inner[i]
            if ch == "\\" and i + 1 < n:
                nxt = inner[i + 1]
                if nxt == "n":
                    out.append("\n")
                elif nxt == "t":
                    out.append("\t")
                elif nxt == "r":
                    out.append("\r")
                else:
                    out.append(nxt)
                i += 2
            else:
                out.append(ch)
                i += 1
        return "".join(out)
    return s


def quote(s: str) -> str:
    esc = s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\r", "").replace("\t", "\\t")
    return f'"{esc}"'


def fmt_num(v: float) -> str:
    if abs(v) < 1e-9:
        v = 0.0
    s = f"{v:.6f}".rstrip("0").rstrip(".")
    return "0" if s == "-0" else s


def det_uuid(key: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"emc_bench:panel2:r3:{key}"))


def find_child(node, key: str):
    for c in node[1:]:
        if isinstance(c, list) and c and c[0] == key:
            return c
    return None


def find_children(node, key: str):
    return [c for c in node[1:] if isinstance(c, list) and c and c[0] == key]


def serialize_sexp(node, indent: int = 0) -> str:
    if not isinstance(node, list):
        return str(node)
    if not node:
        return "()"
    # Keep simple flat lists (all atoms, short) on one line
    has_sublist = any(isinstance(c, list) for c in node[1:])
    if not has_sublist:
        return "(" + " ".join(str(x) for x in node) + ")"
    # Compact (pts (xy ...) ...) to keep file size reasonable and fast
    if node[0] == "pts":
        parts = ["(pts"]
        line_buf = []
        tab = "\t" * (indent + 1)
        for c in node[1:]:
            s = serialize_sexp(c, indent + 1)
            line_buf.append(s)
            if len(line_buf) >= 4:
                parts.append("\n" + tab + " ".join(line_buf))
                line_buf = []
        if line_buf:
            parts.append("\n" + tab + " ".join(line_buf))
        parts.append("\n" + ("\t" * indent) + ")")
        return "".join(parts)

    # Leading atoms stay on first line with tag
    tab = "\t" * indent
    ctab = "\t" * (indent + 1)
    head_atoms = [str(node[0])]
    idx = 1
    while idx < len(node) and not isinstance(node[idx], list):
        head_atoms.append(str(node[idx]))
        idx += 1
    lines = ["(" + " ".join(head_atoms)]
    for c in node[idx:]:
        if isinstance(c, list):
            lines.append(ctab + serialize_sexp(c, indent + 1))
        else:
            lines.append(ctab + str(c))
    return "\n".join(lines) + "\n" + tab + ")"


# ---------------------------------------------------------------------------
# Coordinate & AST Transformation Helpers
# ---------------------------------------------------------------------------

def get_edge_bbox(tree) -> tuple[float, float, float, float]:
    xs, ys = [], []
    for c in tree[1:]:
        if not isinstance(c, list) or not c:
            continue
        lay = find_child(c, "layer")
        if lay and unquote(lay[1]) == "Edge.Cuts":
            for k in ("start", "end", "mid", "center"):
                pt = find_child(c, k)
                if pt:
                    xs.append(float(pt[1]))
                    ys.append(float(pt[2]))
            pts = find_child(c, "pts")
            if pts:
                for p in pts[1:]:
                    if isinstance(p, list) and p[0] == "xy":
                        xs.append(float(p[1]))
                        ys.append(float(p[2]))
    return min(xs), min(ys), max(xs), max(ys)


def xform_xy(x: float, y: float, x0: float, y0: float, W: float, H: float, px: float, py: float, rot_cw: int) -> tuple[float, float]:
    lx = x - x0
    ly = y - y0
    if rot_cw == 0:
        return px + lx, py + ly
    if rot_cw == 90:
        return px + (H - ly), py + lx
    raise ValueError(f"Unsupported rotation: {rot_cw}")


def rot_angle_cw(old_angle: float, rot_cw: int) -> float:
    # KiCad angles are CCW positive in Y-down screen space; 90 deg CW subtracts 90 deg.
    a = (old_angle - float(rot_cw)) % 360.0
    if abs(a - 360.0) < 1e-6 or abs(a) < 1e-6:
        a = 0.0
    return a


def update_at_angle_only(at_node, rot_cw: int):
    if rot_cw == 0:
        return
    old_a = float(at_node[3]) if len(at_node) > 3 else 0.0
    new_a = rot_angle_cw(old_a, rot_cw)
    if len(at_node) > 3:
        at_node[3] = fmt_num(new_a)
    else:
        at_node.append(fmt_num(new_a))


def prefix_nets_and_uuids(node, uid: str, counter: list[int]):
    if not isinstance(node, list) or not node:
        return
    tag = node[0]
    if tag == "net" and len(node) == 2 and isinstance(node[1], str) and node[1].startswith('"'):
        name = unquote(node[1])
        if name:
            node[1] = quote(f"{uid}_{name}")
    elif tag == "uuid" and len(node) == 2:
        counter[0] += 1
        node[1] = quote(det_uuid(f"{uid}:uuid:{counter[0]}"))
    elif tag == "path" and len(node) == 2 and isinstance(node[1], str) and node[1].startswith('"'):
        p = unquote(node[1])
        node[1] = quote(f"/{uid}{p}" if p.startswith("/") else f"/{uid}/{p}")
    for c in node[1:]:
        if isinstance(c, list):
            prefix_nets_and_uuids(c, uid, counter)


def strip_paste_from_footprint(fp_node):
    new_children = [fp_node[0]]
    for c in fp_node[1:]:
        if isinstance(c, list) and c and c[0] == "pad":
            lay = find_child(c, "layers")
            if lay:
                kept = [x for x in lay[1:] if "Paste" not in unquote(x)]
                if not kept:
                    # Drop paste-only pad completely
                    continue
                lay[1:] = kept
        new_children.append(c)
    fp_node[:] = new_children


def transform_board_element(elem, uid: str, x0: float, y0: float, W: float, H: float,
                            px: float, py: float, rot_cw: int, strip_paste: bool, uuid_counter: list[int]):
    node = copy.deepcopy(elem)
    tag = node[0]

    # Skip source Edge.Cuts (panelizer emits unified milled Edge.Cuts)
    lay = find_child(node, "layer")
    if lay and unquote(lay[1]) == "Edge.Cuts":
        return None

    if tag == "footprint":
        at = find_child(node, "at")
        nx, ny = xform_xy(float(at[1]), float(at[2]), x0, y0, W, H, px, py, rot_cw)
        at[1], at[2] = fmt_num(nx), fmt_num(ny)
        update_at_angle_only(at, rot_cw)
        # Update board-absolute angles on pads, properties, fp_text
        for c in node[1:]:
            if isinstance(c, list) and c and c[0] in ("pad", "property", "fp_text"):
                cat = find_child(c, "at")
                if cat:
                    update_at_angle_only(cat, rot_cw)
        if strip_paste:
            strip_paste_from_footprint(node)

    elif tag in ("segment", "gr_line", "gr_rect"):
        for k in ("start", "end", "mid", "center"):
            pt = find_child(node, k)
            if pt:
                nx, ny = xform_xy(float(pt[1]), float(pt[2]), x0, y0, W, H, px, py, rot_cw)
                pt[1], pt[2] = fmt_num(nx), fmt_num(ny)

    elif tag == "via":
        at = find_child(node, "at")
        nx, ny = xform_xy(float(at[1]), float(at[2]), x0, y0, W, H, px, py, rot_cw)
        at[1], at[2] = fmt_num(nx), fmt_num(ny)

    elif tag == "gr_text":
        at = find_child(node, "at")
        nx, ny = xform_xy(float(at[1]), float(at[2]), x0, y0, W, H, px, py, rot_cw)
        at[1], at[2] = fmt_num(nx), fmt_num(ny)
        update_at_angle_only(at, rot_cw)

    elif tag == "zone":
        for poly_tag in ("polygon", "filled_polygon"):
            for pnode in find_children(node, poly_tag):
                pts = find_child(pnode, "pts")
                if pts:
                    for xy in pts[1:]:
                        if isinstance(xy, list) and xy[0] == "xy":
                            nx, ny = xform_xy(float(xy[1]), float(xy[2]), x0, y0, W, H, px, py, rot_cw)
                            xy[1], xy[2] = fmt_num(nx), fmt_num(ny)
    else:
        return None

    prefix_nets_and_uuids(node, uid, uuid_counter)
    return node


# ---------------------------------------------------------------------------
# Exact 2D Rectangle-Union Boundary Generator for Milled Edge.Cuts
# ---------------------------------------------------------------------------

def build_milled_edge_cuts(solid_rects: list[tuple[float, float, float, float]]) -> list[tuple[float, float, float, float]]:
    """
    Given a list of axis-aligned solid FR-4 rectangles (x1, y1, x2, y2),
    computes the exact minimal set of non-overlapping collinear-merged boundary
    segments separating SOLID FR-4 from milled slots/outside.
    """
    # Snap to 0.1 mm integer grid to eliminate floating-point drift
    scale = 10
    irects = [(round(x1 * scale), round(y1 * scale), round(x2 * scale), round(y2 * scale))
              for x1, y1, x2, y2 in solid_rects]
    xs = sorted({x for r in irects for x in (r[0], r[2])})
    ys = sorted({y for r in irects for y in (r[1], r[3])})
    nx, ny = len(xs) - 1, len(ys) - 1

    # Grid of solid cells
    solid = [[False] * ny for _ in range(nx)]
    for x1, y1, x2, y2 in irects:
        ix1 = xs.index(x1)
        ix2 = xs.index(x2)
        iy1 = ys.index(y1)
        iy2 = ys.index(y2)
        for ix in range(ix1, ix2):
            col = solid[ix]
            for iy in range(iy1, iy2):
                col[iy] = True

    # Collect horizontal and vertical boundary elementary edges
    h_edges = defaultdict(list)  # y -> list of (x1, x2)
    v_edges = defaultdict(list)  # x -> list of (y1, y2)

    for ix in range(nx):
        for iy in range(ny):
            if not solid[ix][iy]:
                continue
            # Top boundary
            if iy == 0 or not solid[ix][iy - 1]:
                h_edges[ys[iy]].append((xs[ix], xs[ix + 1]))
            # Bottom boundary
            if iy == ny - 1 or not solid[ix][iy + 1]:
                h_edges[ys[iy + 1]].append((xs[ix], xs[ix + 1]))
            # Left boundary
            if ix == 0 or not solid[ix - 1][iy]:
                v_edges[xs[ix]].append((ys[iy], ys[iy + 1]))
            # Right boundary
            if ix == nx - 1 or not solid[ix + 1][iy]:
                v_edges[xs[ix + 1]].append((ys[iy], ys[iy + 1]))

    def merge_intervals(iv_list):
        iv_list.sort()
        merged = []
        for a, b in iv_list:
            if merged and merged[-1][1] == a:
                merged[-1] = (merged[-1][0], b)
            else:
                merged.append((a, b))
        return merged

    segments = []
    for y, ivs in sorted(h_edges.items()):
        for x1, x2 in merge_intervals(ivs):
            segments.append((x1 / scale, y / scale, x2 / scale, y / scale))
    for x, ivs in sorted(v_edges.items()):
        for y1, y2 in merge_intervals(ivs):
            segments.append((x / scale, y1 / scale, x / scale, y2 / scale))
    return segments


# ---------------------------------------------------------------------------
# Mousebite Hole Positions & Panel Frame Primitives
# ---------------------------------------------------------------------------

def mousebite_holes_for_tab(tab) -> list[tuple[str, float, float, float]]:
    """
    Returns list of (tab_name, x, y, drill_mm) for Ø0.5 mm NPTH holes at 0.8 mm pitch
    along each PCB-edge end of the breakout tab.
    """
    name, orient, x1, y1, x2, y2, mb_edges = tab
    pitch = 0.8
    drill = 0.5
    holes = []
    if orient == "H":
        span = y2 - y1
        yc = 0.5 * (y1 + y2)
        n = 6 if span >= 5.4 else (5 if span >= 4.6 else 4)
        offs = [(i - (n - 1) / 2.0) * pitch for i in range(n)]
        for side in mb_edges:
            x = x1 if side == "L" else x2
            for dy in offs:
                holes.append((name, round(x, 3), round(yc + dy, 3), drill))
    else:
        span = x2 - x1
        xc = 0.5 * (x1 + x2)
        n = 6 if span >= 5.4 else (5 if span >= 4.6 else 4)
        offs = [(i - (n - 1) / 2.0) * pitch for i in range(n)]
        for side in mb_edges:
            y = y1 if side == "T" else y2
            for dx in offs:
                holes.append((name, round(xc + dx, 3), round(y, 3), drill))
    return holes


def make_gr_line(x1, y1, x2, y2, layer, width, uid_key, stroke_type="solid"):
    return [
        "gr_line",
        ["start", fmt_num(x1), fmt_num(y1)],
        ["end", fmt_num(x2), fmt_num(y2)],
        ["stroke", ["width", fmt_num(width)], ["type", stroke_type]],
        ["layer", quote(layer)],
        ["uuid", quote(det_uuid(uid_key))],
    ]


def make_gr_text(text, x, y, angle, layer, size, thickness, uid_key, justify=None):
    eff = ["effects", ["font", ["size", fmt_num(size), fmt_num(size)], ["thickness", fmt_num(thickness)]]]
    if justify:
        eff.append(["justify", justify])
    at = ["at", fmt_num(x), fmt_num(y)]
    if angle != 0:
        at.append(fmt_num(angle))
    return [
        "gr_text",
        quote(text),
        at,
        ["layer", quote(layer)],
        ["uuid", quote(det_uuid(uid_key))],
        eff,
    ]


def make_tooling_hole_fp(ref, x, y, drill):
    return [
        "footprint", quote("panel2:ToolingHole_3.2mm_NPTH"),
        ["layer", quote("F.Cu")],
        ["uuid", quote(det_uuid(f"fp:{ref}"))],
        ["at", fmt_num(x), fmt_num(y)],
        ["property", quote("Reference"), quote(ref),
         ["at", "0", "-2.8", "0"], ["layer", quote("F.Fab")], ["hide", "yes"],
         ["uuid", quote(det_uuid(f"prop:{ref}:ref"))],
         ["effects", ["font", ["size", "0.8", "0.8"], ["thickness", "0.15"]]]],
        ["property", quote("Value"), quote(f"NPTH_{drill}mm"),
         ["at", "0", "2.8", "0"], ["layer", quote("F.Fab")], ["hide", "yes"],
         ["uuid", quote(det_uuid(f"prop:{ref}:val"))],
         ["effects", ["font", ["size", "0.8", "0.8"], ["thickness", "0.15"]]]],
        ["attr", "exclude_from_pos_files", "exclude_from_bom"],
        ["pad", quote(""), "np_thru_hole", "circle",
         ["at", "0", "0"],
         ["size", fmt_num(drill), fmt_num(drill)],
         ["drill", fmt_num(drill)],
         ["layers", quote("*.Cu"), quote("*.Mask")],
         ["uuid", quote(det_uuid(f"pad:{ref}"))]],
    ]


def make_fiducial_fp(ref, x, y):
    return [
        "footprint", quote("panel2:Fiducial_1mm_Mask2mm"),
        ["layer", quote("F.Cu")],
        ["uuid", quote(det_uuid(f"fp:{ref}"))],
        ["at", fmt_num(x), fmt_num(y)],
        ["property", quote("Reference"), quote(ref),
         ["at", "0", "-2.0", "0"], ["layer", quote("F.Fab")], ["hide", "yes"],
         ["uuid", quote(det_uuid(f"prop:{ref}:ref"))],
         ["effects", ["font", ["size", "0.8", "0.8"], ["thickness", "0.15"]]]],
        ["property", quote("Value"), quote("FID_1.0mm"),
         ["at", "0", "2.0", "0"], ["layer", quote("F.Fab")], ["hide", "yes"],
         ["uuid", quote(det_uuid(f"prop:{ref}:val"))],
         ["effects", ["font", ["size", "0.8", "0.8"], ["thickness", "0.15"]]]],
        ["attr", "exclude_from_pos_files", "exclude_from_bom"],
        ["pad", quote(""), "smd", "circle",
         ["at", "0", "0"],
         ["size", "1", "1"],
         ["layers", quote("F.Cu"), quote("F.Mask")],
         ["solder_mask_margin", "0.5"],
         ["uuid", quote(det_uuid(f"pad:{ref}"))]],
    ]


def make_mousebites_fp(all_holes: list[tuple[str, float, float, float]]):
    fp = [
        "footprint", quote("panel2:Mousebites_NPTH_0.5mm"),
        ["layer", quote("F.Cu")],
        ["uuid", quote(det_uuid("fp:MOUSEBITES"))],
        ["at", "0", "0"],
        ["property", quote("Reference"), quote("MB_PANEL"),
         ["at", "0", "-3", "0"], ["layer", quote("F.Fab")], ["hide", "yes"],
         ["uuid", quote(det_uuid("prop:MB:ref"))],
         ["effects", ["font", ["size", "0.8", "0.8"], ["thickness", "0.15"]]]],
        ["property", quote("Value"), quote("MOUSEBITE_0.5mm_P0.8"),
         ["at", "0", "-5", "0"], ["layer", quote("F.Fab")], ["hide", "yes"],
         ["uuid", quote(det_uuid("prop:MB:val"))],
         ["effects", ["font", ["size", "0.8", "0.8"], ["thickness", "0.15"]]]],
        ["attr", "exclude_from_pos_files", "exclude_from_bom"],
    ]
    for idx, (tname, hx, hy, drill) in enumerate(all_holes):
        fp.append([
            "pad", quote(""), "np_thru_hole", "circle",
            ["at", fmt_num(hx), fmt_num(hy)],
            ["size", fmt_num(drill), fmt_num(drill)],
            ["drill", fmt_num(drill)],
            ["layers", quote("*.Cu"), quote("*.Mask")],
            ["uuid", quote(det_uuid(f"pad:MB:{idx}:{tname}:{hx}:{hy}"))],
        ])
    return fp


# ---------------------------------------------------------------------------
# XML & BOM / CPL Helpers
# ---------------------------------------------------------------------------

def parse_net_xml(xml_path: Path) -> dict:
    tree = ET.parse(xml_path)
    root = tree.getroot()
    comps = {}
    for comp in root.findall(".//comp"):
        ref = comp.attrib.get("ref", "")
        val = (comp.findtext("value") or "").strip()
        fp = (comp.findtext("footprint") or "").strip()
        fields = {f.attrib.get("name", ""): (f.text or "").strip() for f in comp.findall("./fields/field")}
        props = {p.attrib.get("name", ""): p.attrib.get("value", "").strip() for p in comp.findall("./property")}
        comps[ref] = {"val": val, "fp": fp, "fields": fields, "props": props}
    return comps


def load_bom_v2_descriptions(bom_path: Path) -> dict[str, dict]:
    info = {}
    with bom_path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            info[row["id"]] = row
    return info


def canonicalize_left_part(bname: str, ref: str, val: str, raw_mpn: str, raw_bom: str, fp_name: str, pad_types: set[str]):
    mpn = raw_mpn.strip()
    bom = raw_bom.strip()

    # Board-specific canonicalization matching ai/bom_v2.csv + R3 L5 BOM-97
    if bname == "lisn_main" and ref == "F1":
        mpn = "01110501Z"
        bom = "BOM-34"
        val = "5x20 Fuse Clip Pair (2x 01110501Z; fuse 0215005.MXP loose)"
    elif bname == "ctrl_common":
        if mpn in CTRL_MPN_ALIAS:
            mpn = CTRL_MPN_ALIAS[mpn]
        if ref == "SW1":
            mpn = "PTS645SM43SMTR92 LFS"
            bom = "BOM-79"
        elif ref == "J2":
            mpn = "61201621621"
            bom = "BOM-89"
    elif bname == "isn_t8":
        if ref == "L5":
            mpn = "AISC-1206-R12J-T"
            bom = "BOM-97"
        elif not mpn and ref.startswith("R"):
            if "49.9" in val:
                mpn = "RC1206FR-0749R9L"
                bom = "BOM-65"
            elif "0" in val:
                mpn = "RC1206JR-070RL"
                bom = "BOM-65"

    # Infer BOM_ID from canonical MPN if still empty
    if not bom:
        if mpn in MPN_TO_BOM:
            bom = MPN_TO_BOM[mpn]
        elif mpn.startswith(("RC1206FR-07", "RC1206JR-07")):
            bom = "BOM-65"

    # Mount type
    if "142-0701" in fp_name or "142-0701" in mpn or "SMA_Johnson" in fp_name:
        mtype = "THT-Edge"
    elif "USB4105" in fp_name or "USB4105" in mpn:
        mtype = "SMT+THT"
    elif "thru_hole" in pad_types:
        mtype = "THT"
    else:
        mtype = "SMT"

    return val, mpn, bom, mtype


def is_excluded_component(ref: str, val: str, mpn: str, bom: str, fp_name: str, attrs: set[str]) -> bool:
    if ref.startswith(("H", "TP", "NT", "MH", "FID")):
        return True
    if any(k in fp_name for k in ("MountingHole", "TestPoint", "NetTie")):
        return True
    if attrs & {"dnp", "exclude_from_pos_files", "exclude_from_bom"}:
        return True
    for s in (val, mpn, bom):
        su = s.upper()
        if "DNP" in su or "OWNER" in su:
            return True
    return False


# ---------------------------------------------------------------------------
# Fab Drawing SVG Generator (Standalone CAM Reference Drawing)
# ---------------------------------------------------------------------------

def write_fab_drawing_svg(path: Path, sma_markers: list[dict], all_mb_holes: list[tuple[str, float, float, float]],
                          units: list[tuple], revision: str, n_cpl: int, n_bom_parts: int, l6: str):
    # Scale: 4 px per mm -> 304*4 = 1216 px wide + margins -> 1520 x 1400 viewBox
    sc = 3.5
    ox, oy = 70.0, 95.0
    svg_w = 1480
    svg_h = 1260

    def tx(x): return ox + x * sc
    def ty(y): return oy + y * sc

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {svg_w} {svg_h}" width="{svg_w}" height="{svg_h}">',
        '<style>',
        '  text { font-family: "Malgun Gothic", "Segoe UI", Arial, sans-serif; }',
        '  .title { font-size: 18px; font-weight: 700; fill: #0f172a; }',
        '  .sub { font-size: 12px; fill: #334155; }',
        '  .dim { font-size: 12px; font-weight: 700; fill: #1d4ed8; }',
        '  .unit-name { font-size: 12px; font-weight: 700; fill: #0f172a; }',
        '  .unit-meta { font-size: 10px; fill: #334155; }',
        '  .note-h { font-size: 13px; font-weight: 700; fill: #0f172a; }',
        '  .note { font-size: 11px; fill: #1e293b; }',
        '  .warn { font-size: 11px; font-weight: 700; fill: #b91c1c; }',
        '</style>',
        f'<rect x="0" y="0" width="{svg_w}" height="{svg_h}" fill="#ffffff"/>',
        # Header
        f'<text x="40" y="34" class="title">EMC_BENCH PANEL 2 {revision} — CAM Fabrication &amp; Depaneling Drawing (304.00 × 295.00 mm)</text>',
        '<text x="40" y="54" class="sub">2-Layer FR-4 1.6 mm | 1 oz (35 µm) Cu | Green Mask / White Silk | V-CUT 금지 · Ø2.0 mm 밀링 + 마우스바이트(Ø0.5 mm, P0.8 mm) | 좌측 5보드(x&lt;194 mm)만 SMT/THT · 우측 6보드 베어(스텐실 개구 없음)</text>',
    ]

    # Outer panel frame fill (light green FR-4 tint)
    lines.append(f'<rect x="{tx(0):.1f}" y="{ty(0):.1f}" width="{PANEL_W*sc:.1f}" height="{PANEL_H*sc:.1f}" fill="#f1f5f9" stroke="#0f172a" stroke-width="2"/>')

    # Rails & Ribs
    for rname, x1, y1, x2, y2 in SOLID_RAILS_AND_RIBS:
        col = "#cbd5e1" if rname.startswith("RAIL") else "#e2e8f0"
        lines.append(f'<rect x="{tx(x1):.1f}" y="{ty(y1):.1f}" width="{(x2-x1)*sc:.1f}" height="{(y2-y1)*sc:.1f}" fill="{col}" stroke="#64748b" stroke-width="0.8"/>')

    # Left vs Right Paste Zone Shading Band & Split Line (x=194..197)
    lines.append(f'<rect x="{tx(194.0):.1f}" y="{ty(5.0):.1f}" width="{3.0*sc:.1f}" height="{285.0*sc:.1f}" fill="#fef08a" opacity="0.7"/>')
    lines.append(f'<line x1="{tx(195.5):.1f}" y1="{ty(0)-18:.1f}" x2="{tx(195.5):.1f}" y2="{ty(PANEL_H)+18:.1f}" stroke="#dc2626" stroke-width="1.8" stroke-dasharray="6,4"/>')
    lines.append(f'<text x="{tx(195.5):.1f}" y="{ty(0)-24:.1f}" text-anchor="middle" class="warn">PASTE SPLIT x=194–197 mm (LEFT: SMT/THT | RIGHT: NO PASTE)</text>')

    # 11 Boards
    for uid, uname, bname, px, py, pw, ph, rot, zone in units:
        fill = "#dbeafe" if zone == "LEFT" else "#dcfce7"
        stroke = "#1d4ed8" if zone == "LEFT" else "#15803d"
        lines.append(f'<rect x="{tx(px):.1f}" y="{ty(py):.1f}" width="{pw*sc:.1f}" height="{ph*sc:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="1.6"/>')
        cx, cy = tx(px + pw / 2.0), ty(py + ph / 2.0)
        lines.append(f'<text x="{cx:.1f}" y="{cy-8:.1f}" text-anchor="middle" class="unit-name">{uid}: {uname}</text>')
        lines.append(f'<text x="{cx:.1f}" y="{cy+6:.1f}" text-anchor="middle" class="unit-meta">({int(px)},{int(py)}) {int(pw)}×{int(ph)} rot={rot}°</text>')
        mode_lbl = "SMT+THT" if zone == "LEFT" else "BARE (NO PASTE)"
        lines.append(f'<text x="{cx:.1f}" y="{cy+19:.1f}" text-anchor="middle" class="unit-meta">{mode_lbl}</text>')

    # Tabs (orange bridges)
    for tname, orient, x1, y1, x2, y2, mb_edges in TABS:
        lines.append(f'<rect x="{tx(x1):.1f}" y="{ty(y1):.1f}" width="{(x2-x1)*sc:.1f}" height="{(y2-y1)*sc:.1f}" fill="#fb923c" stroke="#9a3412" stroke-width="0.8"/>')

    # Mousebite dots
    for tname, hx, hy, drill in all_mb_holes:
        lines.append(f'<circle cx="{tx(hx):.1f}" cy="{ty(hy):.1f}" r="1.4" fill="#1e293b"/>')

    # OSL_StarJig safe tab zone callout rectangles
    lines.append(f'<rect x="{tx(207):.1f}" y="{ty(228.5):.1f}" width="{30*sc:.1f}" height="{4.5*sc:.1f}" fill="none" stroke="#16a34a" stroke-width="1.6" stroke-dasharray="3,2"/>')
    lines.append(f'<rect x="{tx(232):.1f}" y="{ty(286.5):.1f}" width="{26*sc:.1f}" height="{4.5*sc:.1f}" fill="none" stroke="#16a34a" stroke-width="1.6" stroke-dasharray="3,2"/>')

    # Edge-mount SMA red triangles/markers
    for sm in sma_markers:
        sx, sy = tx(sm["gx"]), ty(sm["gy"])
        lines.append(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="4.2" fill="#dc2626" stroke="#ffffff" stroke-width="1"/>')

    # Tooling holes
    for ref, x, y, d in TOOLING_HOLES:
        lines.append(f'<circle cx="{tx(x):.1f}" cy="{ty(y):.1f}" r="{(d/2)*sc:.1f}" fill="#ffffff" stroke="#0f172a" stroke-width="1.5"/>')
        lines.append(f'<text x="{tx(x)+9:.1f}" y="{ty(y)+3:.1f}" class="unit-meta">{ref}</text>')

    # Fiducials
    for ref, x, y in FIDUCIALS:
        lines.append(f'<circle cx="{tx(x):.1f}" cy="{ty(y):.1f}" r="{1.0*sc:.1f}" fill="none" stroke="#b45309" stroke-width="1.2"/>')
        lines.append(f'<circle cx="{tx(x):.1f}" cy="{ty(y):.1f}" r="{0.5*sc:.1f}" fill="#d97706"/>')

    # Outer Dimension Lines
    # Width 304 mm
    dy = ty(PANEL_H) + 34
    lines.append(f'<line x1="{tx(0):.1f}" y1="{dy:.1f}" x2="{tx(PANEL_W):.1f}" y2="{dy:.1f}" stroke="#1d4ed8" stroke-width="1.4"/>')
    lines.append(f'<line x1="{tx(0):.1f}" y1="{ty(PANEL_H)+4:.1f}" x2="{tx(0):.1f}" y2="{dy+6:.1f}" stroke="#1d4ed8" stroke-width="1"/>')
    lines.append(f'<line x1="{tx(PANEL_W):.1f}" y1="{ty(PANEL_H)+4:.1f}" x2="{tx(PANEL_W):.1f}" y2="{dy+6:.1f}" stroke="#1d4ed8" stroke-width="1"/>')
    lines.append(f'<text x="{tx(PANEL_W/2):.1f}" y="{dy+16:.1f}" text-anchor="middle" class="dim">304.00 mm (L/R Rails 8.0 mm each)</text>')

    # Height 295 mm
    dx = tx(0) - 34
    lines.append(f'<line x1="{dx:.1f}" y1="{ty(0):.1f}" x2="{dx:.1f}" y2="{ty(PANEL_H):.1f}" stroke="#1d4ed8" stroke-width="1.4"/>')
    lines.append(f'<line x1="{tx(0)-4:.1f}" y1="{ty(0):.1f}" x2="{dx-6:.1f}" y2="{ty(0):.1f}" stroke="#1d4ed8" stroke-width="1"/>')
    lines.append(f'<line x1="{tx(0)-4:.1f}" y1="{ty(PANEL_H):.1f}" x2="{dx-6:.1f}" y2="{ty(PANEL_H):.1f}" stroke="#1d4ed8" stroke-width="1"/>')
    lines.append(f'<text x="{dx-10:.1f}" y="{ty(PANEL_H/2):.1f}" text-anchor="middle" transform="rotate(-90 {dx-10:.1f} {ty(PANEL_H/2):.1f})" class="dim">295.00 mm (T/B Rails 5.0 mm each)</text>')

    # Right Side Legend & CAM Notes Panel
    nx = tx(PANEL_W) + 28
    ny = ty(0) + 14
    notes = [
        (f"CAM 제작 사양 (PANEL 2 {revision})", True),
        (f"• {PACKAGE_STATUS[revision]}", False),
        ("• 외곽: 304.00 × 295.00 mm (좌우 8 mm, 상하 5 mm 레일)", False),
        ("• 기판: FR-4 1.6 mm, 양면(2L), 1 oz (35 µm), HASL/ENIG", False),
        ("• 툴링홀(NPTH Ø3.2 mm ×4):", False),
        ("   (4, 12), (4, 283), (300, 12), (300, 283) mm", False),
        ("• 글로벌 피듀셜(Ø1.0 Cu / Ø2.0 Mask ×3):", False),
        ("   (4, 28), (4, 267), (300, 38) mm [비대칭 L형]", False),
        ("", False),
        ("분리 가공 (V-CUT 절대 금지!)", True),
        ("• 전 구간 Ø2.0 mm 밀링 + 마우스바이트 탭(43개)", False),
        ("• 마우스바이트: NPTH Ø0.5 mm, 0.8 mm 피치 (4~6홀)", False),
        ("• 빨간 원 = 엣지 마운트 SMA(142-0701-851) 위치", False),
        ("• ISN_T8 J10 변 탭 0개 · SMA 이격 기준 5 mm", False),
        ("• OSL_StarJig 탭 허용 구간(녹색 점선):", False),
        ("   상변 x=207–237 mm (탭 214, 228 mm)", False),
        ("   하변 x=232–258 mm (탭 236, 250 mm)", False),
        ("", False),
        ("부분 실장 & 스텐실 규칙", True),
        ("• 좌측 파랑 (x < 194 mm, 5보드·4종):", False),
        ("   LISN_MAIN, ISN_T8, BMS_ISN, CTRL_1, CTRL_2", False),
        (f"   → 좌측 {n_cpl}개 자리 / {n_bom_parts}개 부품", False),
        ("   → F1(01110501Z 퓨즈클립×2), L5(AISC-1206-R12J-T)", False),
        (f"   → L6({l6})" if l6 else "", False),
        ("   → 엣지 SMA 3개는 분판 후 실장 또는 동봉", False),
        ("   → L7~L10 공심코일/DNP/기구홀 미실장", False),
        ("• 우측 초록 (x ≥ 197 mm, 6보드·5종):", False),
        ("   Limiter2×2, LPad, IEC100, OSL, CoilJig", False),
        ("   → 전량 베어! F_Paste.gtp 우측 개구 0개 확인", False),
        ("• 총 발주: 베어 판넬 4매 (1매 좌측 실장 + 3매 베어)", False),
        ("", False),
        ("범례 (Legend)", True),
    ]
    y_cur = ny
    for txt, is_h in notes:
        if txt:
            cls = "note-h" if is_h else "note"
            lines.append(f'<text x="{nx:.1f}" y="{y_cur:.1f}" class="{cls}">{xml_escape(txt)}</text>')
        y_cur += 19 if is_h else 16

    # Color swatches
    swatches = [
        ("#dbeafe", "#1d4ed8", "좌측 실장 보드 (SMT+THT, x < 194 mm)"),
        ("#dcfce7", "#15803d", "우측 베어 보드 (NO PASTE, x ≥ 197 mm)"),
        ("#fb923c", "#9a3412", "마우스바이트 탭 (Ø0.5 mm NPTH, P0.8 mm)"),
        ("#dc2626", "#991b1b", "엣지 SMA 커넥터 (탭 금지 변)"),
    ]
    for fc, sc_c, lbl in swatches:
        lines.append(f'<rect x="{nx:.1f}" y="{y_cur-10:.1f}" width="14" height="12" fill="{fc}" stroke="{sc_c}" stroke-width="1.2"/>')
        lines.append(f'<text x="{nx+20:.1f}" y="{y_cur:.1f}" class="note">{xml_escape(lbl)}</text>')
        y_cur += 20

    lines.append("</svg>")
    path.write_text("\n".join(lines), encoding="utf-8")


# ---------------------------------------------------------------------------
# Korean CAM README
# ---------------------------------------------------------------------------

def write_readme_cam(path: Path, n_cpl: int, n_bom_parts: int, n_tabs: int, n_mb_holes: int,
                     revision: str, unit_counts: dict[str, int], l6: str):
    package_status = PACKAGE_STATUS[revision]
    counts = " + ".join(f"{unit} {count}" for unit, count in unit_counts.items())
    l6_note = f"     * ISN_T8 L6      : BOM-98 {l6} 실장\n" if l6 else ""
    text = f"""================================================================================
EMC_BENCH PANEL 2 {revision} — PCB 제작 / 부분 SMT+THT 실장 CAM 안내서
상태: {package_status}
(대상 업체: KMT / 디바이스마트 / 아이씨뱅큐)
================================================================================

1. 판넬 기본 사양
   - 판넬 외곽 치수 : 304.00 × 295.00 mm (2L 양면, 11개 유닛 / 9종 모델)
   - 원판 / 동박    : FR-4 1.6 mm, 1 oz (35 µm) 확정 (2 oz 아님)
   - 표면처리/색상  : HASL (무연) 또는 ENIG, 녹색 솔더마스크, 백색 실크스크린
   - 이송 레일      : 좌우 8.0 mm (x=0–8, 296–304 mm), 상하 5.0 mm (y=0–5, 290–295 mm)
   - 툴링홀 (NPTH)  : Ø3.2 mm × 4개 — (4, 12), (4, 283), (300, 12), (300, 283) mm
   - 글로벌 피듀셜  : Ø1.0 mm 동박 / Ø2.0 mm 마스크 개구 × 3개 (비대칭 L형)
                      (4, 28), (4, 267), (300, 38) mm

2. ★ 중요 ★ 분리 가공 규칙 (V-CUT 절대 금지)
   - 전 구간 V-CUT 금지! Ø2.0 mm 라우터 밀링 + 마우스바이트 탭({n_tabs}개) 분리.
   - 마우스바이트 홀: NPTH Ø0.5 mm, 0.8 mm 피치, 총 {n_mb_holes}홀 (NPTH.drl 포함).
   - ISN_T8 엣지 마운트 SMA J10 변에는 탭 0개. 마우스바이트 홀 ↔ SMA 패드 이격 기준은 5.0 mm입니다.
   - OSL_StarJig (x=197–287, y=232–287 mm) 탭 허용 구간:
     * 상변(y=232): x=207–237 mm 내 탭 2개 (x=214, 228 mm) — IEC100_Term 하변 직결
     * 하변(y=287): x=232–258 mm 내 탭 2개 (x=236, 250 mm) — 하단 레일 직결
     * 좌변/우변 및 상·하변 우측 SMA(J7, J12, J13) ±5 mm 구간 탭 절대 금지.

3. ★ 중요 ★ 부분 실장 & 스텐실 규칙 (좌/우 직선 분리: x = 194–197 mm)
   - 총 제작 수량   : 베어 판넬 4매 제작
     * 1매          : 좌측 구역(x < 194 mm) 5보드만 SMT+THT 실장, 우측 6보드는 베어 유지
     * 나머지 3매   : 전체 11보드 베어 PCB 납품
   - 스텐실(F_Paste.gtp):
     * 좌측 5보드(LISN_MAIN, ISN_T8, BMS_ISN, CTRL_1, CTRL_2)만 페이스트 개구 존재.
     * 우측 6보드(x ≥ 197 mm: Limiter2×2, 150_50_LPad_x2, IEC100_Term, OSL_StarJig, CoilJig)는
       F_Paste.gtp 내 페이스트 개구 0건 (스텐실 완전 차폐).
   - 좌측 실장 부품 수량 (panel2_cpl_vendor_left_only.csv / panel2_bom_vendor_left_only.csv):
     * 실장 좌표(CPL) : {n_cpl}개 자리 ({counts})
     * 실장 부품(BOM) : {n_bom_parts}개 부품 (LISN_MAIN F1은 01110501Z 퓨즈클립 2개 1조 실장; 0215005.MXP 퓨즈 본체는 별도 동봉)
     * ISN_T8 L5      : BOM-97 AISC-1206-R12J-T (120 nH 1206 인덕터) 실장
{l6_note}     * 제외 항목(미실장): LISN_MAIN L7~L10 공심코일(DNP), ISN_T8 R25~R32/R41~R56(DNP),
       BMS_ISN R5~R8(DNP), 전 보드 M3 기구홀(H1~H4), TP1~TP2, NT1, 우측 6개 베어 보드 전체.
   - 주의 사항:
     * LISN_MAIN D3 : 현행 생산품 BZG03C75-M3_A-08 (Vishay 75 V Zener) 실장.
     * CTRL_1/2 C1/C4 : 1206 패드에 10 uF 50 V X7R (CL31B106KBHNNNE) 실장.
     * J_CTRL 2x8 박스헤더(61201621621): 실크 노치(키) 방향 확인 필수.
     * 분판 후 실장 대상은 LISN_MAIN J5, ISN_T8 J10, BMS_ISN J3입니다.
       엣지 SMA 142-0701-851 본체가 기판 변에서 9.27–9.78 mm 돌출해 각각 인접 기판,
       하부 레일, 인접 기판과 겹칩니다. 합판 내 자동·수동 실장 작업에서는 세 자리를 제외해 주세요.
       판넬 상태 납품 시 세 부품을 미실장 동봉하고, 업체가 실장할 경우 해당 보드 분판 이후 진행합니다.
       CPL의 AssemblyStep = post_depanel인 세 위치는 실장 참조용입니다.
       SMA 케이블 결합과 공구 접근 공간은 별도로 검토합니다.

4. 동봉 파일 구성
   - gerbers/                         : 판넬 2 통합 Gerber (Protel 확장자) + Excellon PTH/NPTH 드릴 + 드릴맵
     * F_Cu.gtl, B_Cu.gbl             : 상/하면 동박
     * F_Mask.gts, B_Mask.gbs         : 상/하면 솔더마스크
     * F_Silkscreen.gto, B_Silkscreen.gbo : 상/하면 실크스크린
     * F_Paste.gtp                    : 상면 메탈마스크(좌측 5보드 전용, 우측 0개구)
     * Edge_Cuts.gm1                  : 외곽 및 밀링 라우팅 경로 (304 × 295 mm)
     * User_Drawings.gbr              : CAM 가공 주기 및 실장 분리선
     * PTH.drl, NPTH.drl              : 도금/비도금 드릴 (툴링홀+마우스바이트 포함)
   - panel2_cpl_vendor_left_only.csv  : 좌측 5보드 전용 판넬 전역 Pick-and-Place 좌표
   - panel2_bom_vendor_left_only.csv  : 좌측 5보드 전용 실장 BOM (CPL 1:1 일치)
   - panel2_fab_drawing.svg           : CAM 가공 도면 (치수/탭/SMA/분리선 시각화)
   - boards/<model>/                  : 9종 개별 모델별 단독 Gerber + Drill + CPL (업체 검토/참고용)
================================================================================
"""
    path.write_text(text.strip() + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# kicad-cli Export Wrappers
# ---------------------------------------------------------------------------

def run_cli(args: list[str]):
    cmd = [str(KICAD_CLI)] + args
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        raise RuntimeError(f"kicad-cli failed ({res.returncode}): {' '.join(cmd)}\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}")
    return res


def export_gerbers_and_drills(pcb_path: Path, out_dir: Path, stem_prefix: str, include_user_drawings: bool = False):
    out_dir.mkdir(parents=True, exist_ok=True)
    # Clean directory first so no stale files remain
    for p in out_dir.iterdir():
        if p.is_file():
            p.unlink()

    layers = "F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,Edge.Cuts"
    if include_user_drawings:
        layers += ",User.Drawings"

    run_cli([
        "pcb", "export", "gerbers",
        "--output", str(out_dir) + os.sep,
        "--layers", layers,
        "--subtract-soldermask",
        "--precision", "6",
        str(pcb_path),
    ])

    run_cli([
        "pcb", "export", "drill",
        "--output", str(out_dir) + os.sep,
        "--format", "excellon",
        "--excellon-units", "mm",
        "--excellon-separate-th",
        "--generate-map",
        "--map-format", "svg",
        "--generate-report",
        "--report-path", str(out_dir / f"{stem_prefix}-drl_report.rpt"),
        str(pcb_path),
    ])

    # Normalize Protel Gerber & Drill filenames to clean standard names
    stem = pcb_path.stem
    rename_map = {
        f"{stem}-F_Cu.gtl":         "F_Cu.gtl",
        f"{stem}-B_Cu.gbl":         "B_Cu.gbl",
        f"{stem}-F_Mask.gts":       "F_Mask.gts",
        f"{stem}-B_Mask.gbs":       "B_Mask.gbs",
        f"{stem}-F_Silkscreen.gto": "F_Silkscreen.gto",
        f"{stem}-B_Silkscreen.gbo": "B_Silkscreen.gbo",
        f"{stem}-F_Paste.gtp":      "F_Paste.gtp",
        f"{stem}-Edge_Cuts.gm1":    "Edge_Cuts.gm1",
        f"{stem}-User_Drawings.gbr":"User_Drawings.gbr",
        f"{stem}-PTH.drl":          "PTH.drl",
        f"{stem}-NPTH.drl":         "NPTH.drl",
        f"{stem}-PTH-drl_map.svg":  f"{stem_prefix}-PTH-drl_map.svg",
        f"{stem}-NPTH-drl_map.svg": f"{stem_prefix}-NPTH-drl_map.svg",
    }
    for old_name, new_name in rename_map.items():
        src = out_dir / old_name
        dst = out_dir / new_name
        if src.exists() and src != dst:
            if dst.exists():
                dst.unlink()
            src.rename(dst)


def export_standalone_board(bname: str, src_pcb: Path, boards_out_dir: Path):
    b_dir = boards_out_dir / bname
    g_dir = b_dir / "gerbers"
    export_gerbers_and_drills(src_pcb, g_dir, bname, include_user_drawings=False)
    cpl_path = b_dir / f"{bname}_cpl.csv"
    run_cli([
        "pcb", "export", "pos",
        "--output", str(cpl_path),
        "--side", "both",
        "--format", "csv",
        "--units", "mm",
        "--exclude-dnp",
        str(src_pcb),
    ])


# ---------------------------------------------------------------------------
# Main Panel Build Pipeline
# ---------------------------------------------------------------------------

def build_panel2(revision: str = "R3", panel_dir: Path = PANEL_DIR, bom_csv: Path = BOM_V2_PATH,
                 isn_source_dir: Path | None = None):
    out_dir = panel_dir / "out"
    panel_out_dir = out_dir / "panel2"
    panel_gerber_dir = panel_out_dir / "gerbers"
    boards_out_dir = out_dir / "boards"
    panel_pcb_path = panel_dir / "panel2_304x295.kicad_pcb"
    zip_rev = revision.lower().replace("-", "_")
    zip_path = out_dir / f"emc_bench_panel2_{zip_rev}_gerber.zip"

    # Parse all 9 source PCBs & XMLs once
    sources = {name: (ROOT / pcb, ROOT / xml) for name, (pcb, xml) in BOARD_MODELS.items()}
    if isn_source_dir is not None:
        sources["isn_t8"] = (isn_source_dir / "isn_t8.kicad_pcb", isn_source_dir / "isn_t8.net.xml")
    parsed_pcbs = {}
    parsed_xmls = {}
    board_bboxes = {}
    for bname, (pcb_path, xml_path) in sources.items():
        pcb_text = pcb_path.read_text(encoding="utf-8")
        tree = parse_sexp(pcb_text)
        parsed_pcbs[bname] = tree
        parsed_xmls[bname] = parse_net_xml(xml_path)
        board_bboxes[bname] = get_edge_bbox(tree)

    # U02 can extend toward the bottom rail while retaining a 3 mm route gap.
    x0, _, x1, _ = board_bboxes["isn_t8"]
    isn_width = x1 - x0
    max_isn_width = 145.0 if revision in ("R3", "R3-A") else 151.0
    if not 145.0 <= isn_width <= max_isn_width:
        raise ValueError(f"ISN_T8 width {isn_width:g} mm outside {revision} panel bounds (145–{max_isn_width:g} mm)")
    units = [
        (uid, name, board, x, y, w, isn_width if board == "isn_t8" else h, rotation, zone)
        for uid, name, board, x, y, w, h, rotation, zone in UNITS
    ]
    bom_v2_info = load_bom_v2_descriptions(bom_csv)

    # Use lisn_main's KiCad 10.0 header/layers/setup as template
    tpl = parsed_pcbs["lisn_main"]
    panel_tree = [
        "kicad_pcb",
        copy.deepcopy(find_child(tpl, "version")),
        copy.deepcopy(find_child(tpl, "generator")),
        copy.deepcopy(find_child(tpl, "generator_version")),
        copy.deepcopy(find_child(tpl, "general")),
        ["paper", quote("A3")],
        [
            "title_block",
            ["title", quote("EMC_BENCH PANEL 2 Rev1 | 304x295mm | 2L 1oz FR-4 1.6mm")],
            ["rev", quote(revision)],
            ["comment", "1", quote("V-CUT FORBIDDEN | Milling(2mm) + Mousebites (0.5mm P0.8mm)")],
            ["comment", "2", quote("LEFT 5 BOARDS (x<194mm): SMT+THT | RIGHT 6 BOARDS (x>=197mm): BARE NO PASTE")],
        ],
        copy.deepcopy(find_child(tpl, "layers")),
        copy.deepcopy(find_child(tpl, "setup")),
    ]

    cpl_rows = []
    sma_markers = []

    # Place all 11 units
    for uid, uname, bname, px, py, pw, ph, rot_cw, zone in units:
        src_tree = parsed_pcbs[bname]
        xml_comps = parsed_xmls[bname]
        x0, y0, x1, y1 = board_bboxes[bname]
        W, H = x1 - x0, y1 - y0
        exp_w, exp_h = (W, H) if rot_cw == 0 else (H, W)
        if abs(exp_w - pw) > 1e-3 or abs(exp_h - ph) > 1e-3:
            raise ValueError(f"Size mismatch for {uname}: expected {pw}x{ph}, got {exp_w}x{exp_h}")

        strip_paste = (zone == "RIGHT")
        uuid_counter = [0]

        for elem in src_tree[1:]:
            if not isinstance(elem, list) or not elem:
                continue
            tag = elem[0]
            if tag not in ("footprint", "segment", "via", "zone", "gr_line", "gr_rect", "gr_text"):
                continue

            # Collect SMA markers & left-zone CPL rows before/during transform
            if tag == "footprint":
                props = {unquote(p[1]): unquote(p[2]) for p in find_children(elem, "property")}
                ref = props.get("Reference", "")
                val = props.get("Value", "")
                fp_name = unquote(elem[1])
                at = find_child(elem, "at")
                fx, fy = float(at[1]), float(at[2])
                frot = float(at[3]) if len(at) > 3 else 0.0
                gx, gy = xform_xy(fx, fy, x0, y0, W, H, px, py, rot_cw)
                grot = rot_angle_cw(frot, rot_cw)

                if ("142-0701" in fp_name) or ("142-0701" in val) or ("SMA_Johnson" in fp_name):
                    sma_markers.append({"uid": uid, "unit": uname, "ref": ref, "gx": gx, "gy": gy})

                if zone == "LEFT":
                    attr_node = find_child(elem, "attr")
                    attrs = set(attr_node[1:]) if attr_node else set()
                    xc = xml_comps.get(ref, {})
                    xf = xc.get("fields", {})
                    xp = xc.get("props", {})
                    raw_mpn = props.get("MPN") or xf.get("MPN") or xp.get("MPN") or ""
                    raw_bom = props.get("BOM_ID") or props.get("BOM") or xf.get("BOM_ID") or xf.get("BOM") or xp.get("BOM_ID") or ""
                    if not is_excluded_component(ref, val, raw_mpn, raw_bom, fp_name, attrs):
                        pad_types = {p[2] for p in find_children(elem, "pad")}
                        c_val, c_mpn, c_bom, mtype = canonicalize_left_part(
                            bname, ref, val, raw_mpn, raw_bom, fp_name, pad_types
                        )
                        lay_node = find_child(elem, "layer")
                        side = "Bottom" if (lay_node and unquote(lay_node[1]) == "B.Cu") else "Top"
                        cpl_rows.append({
                            "Unit": uname,
                            "RefDes": ref,
                            "Value": c_val,
                            "MPN": c_mpn,
                            "BOM_ID": c_bom,
                            "Footprint": fp_name,
                            "MountType": mtype,
                            "PosX_mm": f"{gx:.3f}",
                            "PosY_mm": f"{gy:.3f}",
                            "Rotation_deg": f"{grot:.1f}",
                            "Side": side,
                            "AssemblyStep": "post_depanel" if mtype == "THT-Edge" else "on_panel",
                        })

            xformed = transform_board_element(
                elem, uid, x0, y0, W, H, px, py, rot_cw, strip_paste, uuid_counter
            )
            if xformed is not None:
                panel_tree.append(xformed)

    # Build unified milled Edge.Cuts from exact union of all solid FR-4 regions
    solid_rects = []
    for _, x1, y1, x2, y2 in SOLID_RAILS_AND_RIBS:
        solid_rects.append((x1, y1, x2, y2))
    for _, _, _, px, py, pw, ph, _, _ in units:
        solid_rects.append((px, py, px + pw, py + ph))
    for _, _, x1, y1, x2, y2, _ in TABS:
        solid_rects.append((x1, y1, x2, y2))

    edge_segments = build_milled_edge_cuts(solid_rects)
    for idx, (ex1, ey1, ex2, ey2) in enumerate(edge_segments):
        panel_tree.append(make_gr_line(ex1, ey1, ex2, ey2, "Edge.Cuts", 0.15, f"edge:{idx}"))

    # Add 4x Tooling Holes & 3x Global Fiducials
    for ref, hx, hy, drill in TOOLING_HOLES:
        panel_tree.append(make_tooling_hole_fp(ref, hx, hy, drill))
    for ref, fx, fy in FIDUCIALS:
        panel_tree.append(make_fiducial_fp(ref, fx, fy))

    # Add all Mousebite NPTH drill rows
    all_mb_holes = []
    for tab in TABS:
        all_mb_holes.extend(mousebite_holes_for_tab(tab))
    panel_tree.append(make_mousebites_fp(all_mb_holes))

    # Rail Legend on F.SilkS (crisp ASCII for reliable Hershey stroke rendering) & User.Drawings (Korean + ASCII)
    top_silk = "EMC_BENCH PANEL 2 Rev1 | 304x295mm | 2L 1oz(35um) FR-4 1.6mm | NO V-CUT (MILL 2mm + MOUSEBITE)"
    bot_silk = "LEFT 5 BOARDS (x<194mm): SMT+THT ONLY | RIGHT 6 BOARDS (x>=197mm): BARE PCB - NO PASTE STENCIL"
    panel_tree.append(make_gr_text(top_silk, 152.0, 2.5, 0, "F.SilkS", 1.4, 0.22, "silk:top"))
    panel_tree.append(make_gr_text(bot_silk, 152.0, 292.5, 0, "F.SilkS", 1.4, 0.22, "silk:bot"))
    panel_tree.append(make_gr_text("LEFT RAIL 8mm | SMT ZONE", 4.0, 148.0, 90, "F.SilkS", 1.3, 0.2, "silk:left"))
    panel_tree.append(make_gr_text("RIGHT RAIL 8mm | BARE ZONE (NO PASTE)", 300.0, 148.0, 90, "F.SilkS", 1.3, 0.2, "silk:right"))

    # CAM annotations on Dwgs.User (User.Drawings)
    kr_note = "EMC_BENCH PANEL 2 Rev1 | 304x295mm | 2L 1oz(35um) FR-4 1.6mm | V-CUT 금지 · 밀링(2mm)+마우스바이트 | 좌측 5보드(x<194mm)만 SMT/THT 실장 · 우측 6보드 베어(스텐실 개구 없음)"
    panel_tree.append(make_gr_text(kr_note, 152.0, -4.0, 0, "Dwgs.User", 1.5, 0.2, "dwg:header"))
    panel_tree.append(make_gr_line(195.5, 0.0, 195.5, PANEL_H, "Dwgs.User", 0.3, "dwg:split", stroke_type="dash"))
    panel_tree.append(make_gr_text("PASTE SPLIT x=194-197mm | LEFT: SMT/THT | RIGHT: BARE NO PASTE", 195.5, -9.0, 0, "Dwgs.User", 1.5, 0.2, "dwg:split_lbl"))
    panel_tree.append(make_gr_text("OSL_StarJig SAFE TABS: TOP x=207-237mm (214,228) | BOT x=232-258mm (236,250)", 242.0, 299.0, 0, "Dwgs.User", 1.4, 0.2, "dwg:osl_note"))
    for uid, uname, _, px, py, pw, ph, rot, zone in units:
        panel_tree.append(make_gr_text(f"{uid}:{uname} ({zone})", px + pw / 2.0, py + ph / 2.0, 0, "Dwgs.User", 1.6, 0.22, f"dwg:u:{uid}"))

    panel_tree.append(["embedded_fonts", "no"])

    cpl_rows.sort(key=lambda r: (["LISN_MAIN", "ISN_T8", "BMS_ISN", "CTRL_1", "CTRL_2"].index(r["Unit"]), r["RefDes"]))
    l6_rows = [row for row in cpl_rows if row["Unit"] == "ISN_T8" and row["RefDes"] == "L6"]
    if revision == "R3":
        if l6_rows:
            raise ValueError("ISN_T8 L6 is present. Select a follow-up revision and its BOM.")
        l6 = ""
    else:
        if len(l6_rows) != 1 or l6_rows[0]["BOM_ID"] != "BOM-98" or (
            l6_rows[0]["MPN"] != bom_v2_info.get("BOM-98", {}).get("mpn")
        ):
            raise ValueError("ISN_T8 L6 must appear once and match BOM-98 before CAM export.")
        l6 = l6_rows[0]["MPN"]

    # Write Left-Only Vendor BOM CSV (aggregated by BOM_ID + MPN + MountType, matching CPL 1:1 with F1 = 2 clips)
    bom_agg = defaultdict(lambda: {"qty": 0, "cpl_sites": 0, "refs": [], "units": defaultdict(int), "value": "", "fp": "", "mtype": ""})
    for r in cpl_rows:
        key = (r["BOM_ID"], r["MPN"], r["MountType"])
        rec = bom_agg[key]
        part_mult = 2 if (r["Unit"] == "LISN_MAIN" and r["RefDes"] == "F1") else 1
        rec["qty"] += part_mult
        rec["cpl_sites"] += 1
        ref_tag = f"{r['Unit']}:{r['RefDes']}" + (" (x2 clips)" if part_mult == 2 else "")
        rec["refs"].append(ref_tag)
        rec["units"][r["Unit"]] += part_mult
        if not rec["value"]:
            rec["value"] = r["Value"]
            rec["fp"] = r["Footprint"]
            rec["mtype"] = r["MountType"]

    placed_by_id = Counter()
    for (bid, _, _), record in bom_agg.items():
        placed_by_id[bid] += record["qty"]
    expected_by_id = {bid: int(row["vendor_asm_qty"]) for bid, row in bom_v2_info.items()
                      if int(row["vendor_asm_qty"])}
    if placed_by_id != expected_by_id:
        differences = {bid: (placed_by_id[bid], expected_by_id.get(bid, 0))
                       for bid in sorted(placed_by_id.keys() | expected_by_id.keys())
                       if placed_by_id[bid] != expected_by_id.get(bid, 0)}
        raise ValueError(f"Panel 2 CPL vs BOM quantity mismatch (placed, expected): {differences}")

    panel_out_dir.mkdir(parents=True, exist_ok=True)
    panel_pcb_path.write_text(serialize_sexp(panel_tree) + "\n", encoding="utf-8")
    print(f"[OK] Wrote {panel_pcb_path} ({len(edge_segments)} Edge.Cuts segs, {len(all_mb_holes)} mousebite drills)")

    cpl_path = panel_out_dir / "panel2_cpl_vendor_left_only.csv"
    with cpl_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(cpl_rows[0]))
        writer.writeheader()
        writer.writerows(cpl_rows)
    print(f"[OK] Wrote {cpl_path} ({len(cpl_rows)} placements across 5 left-zone boards)")

    bom_path = panel_out_dir / "panel2_bom_vendor_left_only.csv"
    bom_fields = ["BOM_ID", "MPN", "Description", "Package_Footprint", "MountType", "Qty", "CPL_Sites", "Board_Breakdown", "Designators"]
    total_bom_qty = 0
    with open(bom_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=bom_fields)
        w.writeheader()
        for (bid, mpn, mtype), rec in sorted(bom_agg.items(), key=lambda kv: (int(kv[0][0].split("-")[1]) if kv[0][0].startswith("BOM-") else 999, kv[0][1])):
            total_bom_qty += rec["qty"]
            desc = bom_v2_info.get(bid, {}).get("description", rec["value"])
            breakdown = "; ".join(f"{u}:{c}" for u, c in rec["units"].items())
            w.writerow({
                "BOM_ID": bid,
                "MPN": mpn,
                "Description": desc,
                "Package_Footprint": rec["fp"],
                "MountType": mtype,
                "Qty": rec["qty"],
                "CPL_Sites": rec["cpl_sites"],
                "Board_Breakdown": breakdown,
                "Designators": ", ".join(rec["refs"]),
            })
    print(f"[OK] Wrote {bom_path} ({len(bom_agg)} line items, {total_bom_qty} total vendor-assembled parts)")

    # Write Fab Drawing SVG & Korean CAM README
    fab_svg_path = panel_out_dir / "panel2_fab_drawing.svg"
    write_fab_drawing_svg(fab_svg_path, sma_markers, all_mb_holes, units, revision,
                          len(cpl_rows), total_bom_qty, l6)
    print(f"[OK] Wrote {fab_svg_path}")

    readme_path = panel_out_dir / "README_CAM.txt"
    unit_counts = Counter(row["Unit"] for row in cpl_rows)
    write_readme_cam(readme_path, len(cpl_rows), total_bom_qty, len(TABS), len(all_mb_holes),
                     revision, unit_counts, l6)
    print(f"[OK] Wrote {readme_path}")

    # Export Panel 2 Gerbers + Excellon Drills via kicad-cli
    print("[RUN] Exporting Panel 2 Gerbers & Drills via kicad-cli...")
    export_gerbers_and_drills(panel_pcb_path, panel_gerber_dir, "panel2", include_user_drawings=True)
    print(f"[OK] Exported Panel 2 Gerbers/Drills to {panel_gerber_dir}")

    # Export all 9 standalone board models
    print("[RUN] Exporting 9 standalone board models (Gerbers + Drills + CPL)...")
    for bname, (pcb_path, _) in sources.items():
        export_standalone_board(bname, pcb_path, boards_out_dir)
        print(f"  [OK] {bname}")

    # Keep a previous complete package in place until the new ZIP is closed.
    zip_tmp = zip_path.with_suffix(".zip.tmp")
    with zipfile.ZipFile(zip_tmp, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for rel_file in (cpl_path, bom_path, fab_svg_path, readme_path):
            zf.write(rel_file, arcname=rel_file.name)
        for p in sorted(panel_gerber_dir.rglob("*")):
            if p.is_file():
                zf.write(p, arcname=f"gerbers/{p.relative_to(panel_gerber_dir).as_posix()}")
        for p in sorted(boards_out_dir.rglob("*")):
            if p.is_file():
                zf.write(p, arcname=f"boards/{p.relative_to(boards_out_dir).as_posix()}")
    zip_tmp.replace(zip_path)
    print(f"[OK] Built package ZIP: {zip_path} ({zip_path.stat().st_size / 1024:.1f} KB)")

    # Remove any KiCad lock files in hw/panel2/
    for lck in panel_dir.rglob("*.lck"):
        lck.unlink()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", choices=PACKAGE_STATUS, default="R3")
    parser.add_argument("--panel-dir", type=Path, default=PANEL_DIR,
                        help="Write the panel PCB and out/ tree here.")
    parser.add_argument("--bom-csv", type=Path, default=BOM_V2_PATH)
    parser.add_argument("--isn-source-dir", type=Path,
                        help="Use the ISN_T8 PCB and XML from an isolated candidate directory.")
    args = parser.parse_args()
    build_panel2(args.revision, args.panel_dir.resolve(), args.bom_csv.resolve(), args.isn_source_dir)
