#!/usr/bin/env python3
"""Generate EMC Bench harness assembly drawings and offline 3D wiring data.

Pulls live board connector pin<->net mappings from KiCad .kicad_pcb via tools/gen_pinmap.py
and harness specifications from tools/wiring.yaml. Refuses to generate outputs if V-check Item 7
(including 7d wiring.yaml <-> .kicad_pcb verification) fails!

Drawings use the A4 landscape frame, title block and tables established by W3.
"""

from __future__ import annotations

import argparse
import html
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Sequence

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from tools import gen_pinmap

CHROME_EXE = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
DEFAULT_WIRING_YAML = _REPO_ROOT / "tools" / "wiring.yaml"
DEFAULT_OUT_DIR = _REPO_ROOT / "doc" / "reports" / "emc-bench-wiring"
DEFAULT_PREVIEW_PNG = _REPO_ROOT / "temp" / "D5-wiring" / "w3_pdf_preview.png"

FONT_STACK = "'Malgun Gothic', 'Nanum Gothic', 'Noto Sans KR', 'Apple SD Gothic Neo', sans-serif"
FONT_MONO = "'Consolas', 'Malgun Gothic', monospace"


def esc(text: Any) -> str:
    return html.escape(str(text), quote=True)


def _visual_width_em(s: str) -> float:
    w = 0.0
    for ch in s:
        o = ord(ch)
        if (0xAC00 <= o <= 0xD7A3) or (0x3130 <= o <= 0x318F) or (0x4E00 <= o <= 0x9FFF) or (0x3000 <= o <= 0x303F):
            w += 1.0
        elif ch in "WM@%":
            w += 0.78
        elif ch in "il1I.,:;!'|`()[] ":
            w += 0.38
        else:
            w += 0.56
    return w


def wrap_text_mm(text: str, max_mm: float, font_mm: float) -> list[str]:
    """Word/character-aware Korean+ASCII line wrapper for SVG text in mm units."""
    max_em = max(4.0, max_mm / max(font_mm, 0.5))
    lines: list[str] = []
    cur = ""
    tokens = text.split(" ")
    for tok in tokens:
        cand = tok if not cur else f"{cur} {tok}"
        if _visual_width_em(cand) <= max_em:
            cur = cand
        else:
            if cur:
                lines.append(cur)
                cur = ""
            # If single token exceeds max_em, split by character
            if _visual_width_em(tok) > max_em:
                buf = ""
                for ch in tok:
                    if buf and _visual_width_em(buf + ch) > max_em:
                        lines.append(buf)
                        buf = ch
                    else:
                        buf += ch
                cur = buf
            else:
                cur = tok
    if cur:
        lines.append(cur)
    return lines or [""]


def _connector_front_side_svg(
    ox: float,
    oy: float,
    title: str,
    subtitle: str,
    side_tag: str,
) -> str:
    """Render a 2x8 IDC female socket looking into the mating face and from the side."""
    parts: list[str] = []
    # Title
    parts.append(
        f'<text x="{ox:.2f}" y="{oy + 3.2:.2f}" font-size="2.35" font-weight="700" fill="#000">{esc(title)}</text>'
    )
    parts.append(
        f'<text x="{ox:.2f}" y="{oy + 6.0:.2f}" font-size="1.95" fill="#000">{esc(subtitle)}</text>'
    )

    # --- Front mating view (looking into female socket cavities) ---
    # Horizontal 2 rows x 8 cols so it fits compactly in height (~16 mm)
    # Odd pins (1,3,5,7,9,11,13,15) on TOP row with key bump protruding UP at center!
    # Even pins (2,4,6,8,10,12,14,16) on BOTTOM row.
    fx = ox + 5.0
    fy = oy + 11.2
    fw = 36.0
    fh = 9.2
    # Key bump on top center (odd-pin wall)
    kx = fx + fw * 0.5 - 3.2
    parts.append(
        f'<path d="M {fx:.2f} {fy:.2f} H {kx:.2f} V {fy - 2.0:.2f} H {kx + 6.4:.2f} V {fy:.2f} '
        f'H {fx + fw:.2f} V {fy + fh:.2f} H {fx:.2f} Z" fill="#fff" stroke="#000" stroke-width="0.38"/>'
    )
    # Inner shroud frame
    parts.append(
        f'<rect x="{fx + 1.4:.2f}" y="{fy + 1.1:.2f}" width="{fw - 2.8:.2f}" height="{fh - 2.2:.2f}" '
        f'fill="none" stroke="#000" stroke-width="0.22"/>'
    )
    # Key bump label
    parts.append(
        f'<text x="{fx + fw * 0.5:.2f}" y="{fy - 2.6:.2f}" text-anchor="middle" font-size="1.75" font-weight="700" fill="#000">키 돌기 (홀수열)</text>'
    )
    # Pin-1 triangle marker at top-left
    tx = fx + 4.0
    ty = fy - 0.5
    parts.append(
        f'<polygon points="{tx:.2f},{ty:.2f} {tx - 1.2:.2f},{ty - 1.9:.2f} {tx + 1.2:.2f},{ty - 1.9:.2f}" fill="#000"/>'
    )
    parts.append(
        f'<text x="{tx - 2.2:.2f}" y="{ty - 0.6:.2f}" text-anchor="end" font-size="1.9" font-weight="700" fill="#000">1</text>'
    )

    # 8 columns x 2 rows cavities
    col_pitch = 4.0
    x0 = fx + 4.0
    y_odd = fy + 3.0
    y_even = fy + 6.2
    for c in range(8):
        p_odd = 2 * c + 1
        p_even = 2 * c + 2
        cx = x0 + c * col_pitch
        # Pin 1 square cavity slightly bolder
        sw = 0.34 if p_odd == 1 else 0.22
        parts.append(
            f'<rect x="{cx - 0.95:.2f}" y="{y_odd - 0.95:.2f}" width="1.9" height="1.9" '
            f'fill="{"#000" if p_odd == 1 else "#fff"}" stroke="#000" stroke-width="{sw}"/>'
        )
        if p_odd == 1:
            parts.append(
                f'<rect x="{cx - 0.45:.2f}" y="{y_odd - 0.45:.2f}" width="0.9" height="0.9" fill="#fff"/>'
            )
        parts.append(
            f'<rect x="{cx - 0.95:.2f}" y="{y_even - 0.95:.2f}" width="1.9" height="1.9" '
            f'fill="#fff" stroke="#000" stroke-width="0.22"/>'
        )
        # Pin numbers (1,3,...,15 above/inside edge, 2,4,...,16 below)
        parts.append(
            f'<text x="{cx:.2f}" y="{fy + fh + 2.4:.2f}" text-anchor="middle" font-size="1.65" fill="#000">{p_even}</text>'
        )
    # Compact odd-row range caption on left/right so zero clash with key bump
    parts.append(
        f'<text x="{fx - 0.8:.2f}" y="{y_odd + 0.6:.2f}" text-anchor="end" font-size="1.6" fill="#000">홀</text>'
    )
    parts.append(
        f'<text x="{fx - 0.8:.2f}" y="{y_even + 0.6:.2f}" text-anchor="end" font-size="1.6" fill="#000">짝</text>'
    )
    parts.append(
        f'<text x="{fx + fw + 0.8:.2f}" y="{y_odd + 0.6:.2f}" font-size="1.6" fill="#000">15</text>'
    )
    parts.append(
        f'<text x="{fx + fw + 0.8:.2f}" y="{y_even + 0.6:.2f}" font-size="1.6" fill="#000">16</text>'
    )
    parts.append(
        f'<text x="{fx + fw * 0.5:.2f}" y="{fy + fh + 5.2:.2f}" text-anchor="middle" font-size="1.8" fill="#000">정면도 (암소켓 결합면 · 짝수열 2~16)</text>'
    )

    # --- Side profile view (to the right of front view) ---
    sx = ox + 52.0
    sy = oy + 11.2
    # Main IDC housing body
    parts.append(f'<rect x="{sx:.2f}" y="{sy:.2f}" width="9.5" height="9.2" fill="#fff" stroke="#000" stroke-width="0.38"/>')
    # Strain relief bar on back
    parts.append(f'<rect x="{sx + 9.5:.2f}" y="{sy + 0.8:.2f}" width="3.0" height="7.6" fill="#f0f0f0" stroke="#000" stroke-width="0.30"/>')
    # Key bump protruding on top-front
    parts.append(f'<rect x="{sx + 1.5:.2f}" y="{sy - 1.8:.2f}" width="5.2" height="1.8" fill="#fff" stroke="#000" stroke-width="0.32"/>')
    # Ribbon cable exiting right (with fold into strain relief)
    parts.append(f'<line x1="{sx + 12.5:.2f}" y1="{sy + 4.0:.2f}" x2="{sx + 21.5:.2f}" y2="{sy + 4.0:.2f}" stroke="#000" stroke-width="0.55"/>')
    parts.append(f'<line x1="{sx + 12.5:.2f}" y1="{sy + 5.0:.2f}" x2="{sx + 21.5:.2f}" y2="{sy + 5.0:.2f}" stroke="#000" stroke-width="0.25"/>')
    # Mating face arrow on left
    parts.append(f'<line x1="{sx - 4.2:.2f}" y1="{sy + 4.6:.2f}" x2="{sx - 0.6:.2f}" y2="{sy + 4.6:.2f}" stroke="#000" stroke-width="0.25" marker-end="url(#arr)"/>')
    parts.append(f'<text x="{sx + 4.8:.2f}" y="{sy - 2.6:.2f}" text-anchor="middle" font-size="1.7" fill="#000">키 돌기</text>')
    parts.append(f'<text x="{sx + 17.2:.2f}" y="{sy + 2.8:.2f}" text-anchor="middle" font-size="1.65" fill="#000">리본</text>')
    parts.append(f'<text x="{sx + 6.5:.2f}" y="{sy + fh + 2.4:.2f}" text-anchor="middle" font-size="1.65" fill="#000">릴리프</text>')
    parts.append(
        f'<text x="{sx + 8.5:.2f}" y="{sy + fh + 5.2:.2f}" text-anchor="middle" font-size="1.8" fill="#000">측면도 ({esc(side_tag)})</text>'
    )
    return "\n".join(parts)


def _ribbon_outline(cable: dict[str, Any], id_table: list[dict[str, str]]) -> list[str]:
    s: list[str] = []
    # 4. Top-Center Outline Drawing (외형도) x=14..186, y=21..76
    s.append('  <g id="outline-drawing">')
    s.append('    <text x="16.0" y="25.0" font-size="2.8" font-weight="700" fill="#000">외형도 (OUTLINE DRAWING)</text>')
    s.append('    <line x1="16.0" y1="26.2" x2="62.0" y2="26.2" stroke="#000" stroke-width="0.35"/>')

    # Connector A (x=34..43, y=45..61), Connector B (x=159..168, y=45..61), Ribbon (x=43..159, y=46.6..59.4)
    ax0, ax1 = 34.0, 43.0
    bx0, bx1 = 159.0, 168.0
    cy_top, cy_bot = 45.0, 61.0
    ry_top, ry_bot = 46.6, 59.4
    dim_y = 33.5

    # Overall length, including the connectors
    s.append(f'    <line x1="{ax0:.1f}" y1="{dim_y - 1.5:.1f}" x2="{ax0:.1f}" y2="{cy_top - 0.8:.1f}" stroke="#000" stroke-width="0.20"/>')
    s.append(f'    <line x1="{bx1:.1f}" y1="{dim_y - 1.5:.1f}" x2="{bx1:.1f}" y2="{cy_top - 0.8:.1f}" stroke="#000" stroke-width="0.20"/>')
    s.append(f'    <line x1="{ax0 + 0.5:.1f}" y1="{dim_y:.1f}" x2="{bx1 - 0.5:.1f}" y2="{dim_y:.1f}" stroke="#000" stroke-width="0.28" marker-start="url(#arr-rev)" marker-end="url(#arr)"/>')
    s.append(f'    <rect x="{(ax0 + bx1) / 2 - 11.5:.1f}" y="{dim_y - 4.4:.1f}" width="23.0" height="3.8" fill="#fff"/>')
    s.append(f'    <text x="{(ax0 + bx1) / 2:.1f}" y="{dim_y - 1.4:.1f}" text-anchor="middle" font-size="3.1" font-weight="700" fill="#000">{esc(cable["length_label"])}</text>')

    # Ribbon cable body (16 parallel strands)
    s.append(f'    <rect x="{ax1:.1f}" y="{ry_top:.2f}" width="{bx0 - ax1:.1f}" height="{ry_bot - ry_top:.2f}" fill="#ffffff" stroke="#000" stroke-width="0.35"/>')
    # Strand #1 (topmost, red stripe represented in CAD monochrome by hatched dark band)
    strand_h = (ry_bot - ry_top) / 16.0
    s.append(f'    <rect x="{ax1:.1f}" y="{ry_top:.2f}" width="{bx0 - ax1:.1f}" height="{strand_h * 1.15:.2f}" fill="url(#red-hatch)" stroke="#000" stroke-width="0.25"/>')
    for k in range(1, 16):
        sy = ry_top + k * strand_h
        s.append(f'    <line x1="{ax1:.1f}" y1="{sy:.2f}" x2="{bx0:.1f}" y2="{sy:.2f}" stroke="#000" stroke-width="0.14"/>')

    # Left Connector A (IDC 2x8 female socket + strain relief + key bump)
    s.append(f'    <rect x="{ax0:.1f}" y="{cy_top:.1f}" width="6.8" height="{cy_bot - cy_top:.1f}" fill="#fff" stroke="#000" stroke-width="0.42"/>')
    s.append(f'    <rect x="{ax0 + 6.8:.1f}" y="{cy_top + 0.8:.1f}" width="2.2" height="{cy_bot - cy_top - 1.6:.1f}" fill="#e6e6e6" stroke="#000" stroke-width="0.30"/>')
    # Pin 1 triangle on top edge of Connector A
    s.append(f'    <polygon points="{ax0 + 2.2:.1f},{cy_top + 0.5:.1f} {ax0 + 1.2:.1f},{cy_top + 2.3:.1f} {ax0 + 3.2:.1f},{cy_top + 2.3:.1f}" fill="#000"/>')
    s.append(f'    <text x="{ax0 + 4.5:.1f}" y="{cy_top - 2.2:.1f}" text-anchor="middle" font-size="3.2" font-weight="700" fill="#000">A</text>')
    s.append(f'    <text x="{ax0 + 5.5:.1f}" y="{cy_bot + 4.0:.1f}" text-anchor="end" font-size="2.0" fill="#000">{esc(cable["from"]["display"])}</text>')

    # Right Connector B (IDC 2x8 female socket + strain relief + key bump)
    s.append(f'    <rect x="{bx0 + 2.2:.1f}" y="{cy_top:.1f}" width="6.8" height="{cy_bot - cy_top:.1f}" fill="#fff" stroke="#000" stroke-width="0.42"/>')
    s.append(f'    <rect x="{bx0:.1f}" y="{cy_top + 0.8:.1f}" width="2.2" height="{cy_bot - cy_top - 1.6:.1f}" fill="#e6e6e6" stroke="#000" stroke-width="0.30"/>')
    s.append(f'    <polygon points="{bx0 + 6.8:.1f},{cy_top + 0.5:.1f} {bx0 + 5.8:.1f},{cy_top + 2.3:.1f} {bx0 + 7.8:.1f},{cy_top + 2.3:.1f}" fill="#000"/>')
    s.append(f'    <text x="{bx0 + 4.5:.1f}" y="{cy_top - 2.2:.1f}" text-anchor="middle" font-size="3.2" font-weight="700" fill="#000">B</text>')
    s.append(f'    <text x="{bx0 + 4.5:.1f}" y="{cy_bot + 4.0:.1f}" font-size="2.0" fill="#000">{esc(cable["to"]["display"])}</text>')

    # 2 Cable Ties (Item 3) at x=66 and x=136
    for tx in (66.0, 136.0):
        s.append(f'    <rect x="{tx - 1.0:.1f}" y="{ry_top - 0.7:.1f}" width="2.0" height="{ry_bot - ry_top + 1.4:.1f}" fill="#d0d0d0" stroke="#000" stroke-width="0.30"/>')
        s.append(f'    <rect x="{tx - 1.5:.1f}" y="{ry_bot + 0.4:.1f}" width="3.0" height="1.6" fill="#000" stroke="#000" stroke-width="0.20"/>')

    # 2 Flag Identification Labels (Item 4) at x=53 (A) and x=149 (B)
    for lx, label in zip((53.0, 149.0), id_table):
        # Wrap band around ribbon
        s.append(f'    <rect x="{lx - 1.1:.1f}" y="{ry_top - 0.3:.1f}" width="2.2" height="{ry_bot - ry_top + 0.6:.1f}" fill="#fff" stroke="#000" stroke-width="0.28"/>')
        # Flag hanging down
        s.append(f'    <line x1="{lx:.1f}" y1="{ry_bot + 0.3:.1f}" x2="{lx:.1f}" y2="{ry_bot + 2.5:.1f}" stroke="#000" stroke-width="0.25"/>')
        s.append(f'    <rect x="{lx - 10.0:.1f}" y="{ry_bot + 2.5:.1f}" width="20.0" height="5.2" fill="#fff" stroke="#000" stroke-width="0.28"/>')
        s.append(f'    <text x="{lx:.1f}" y="{ry_bot + 5.9:.1f}" text-anchor="middle" font-size="1.95" font-weight="700" fill="#000">{esc(label["code"])}</text>')

    # Pin 1 red-stripe callout
    s.append('    <polyline points="82.0,46.9 86.0,40.8 112.0,40.8" fill="none" stroke="#000" stroke-width="0.24" marker-start="url(#dot)"/>')
    s.append('    <text x="99.0" y="39.8" text-anchor="middle" font-size="2.0" font-weight="700" fill="#000">1번선 (적색 띠)</text>')

    # Label position note (20~30 mm)
    s.append('    <text x="101.0" y="72.8" text-anchor="middle" font-size="1.95" fill="#000">④ 라벨 위치 · 양쪽 소켓의 케이블 출구에서 각각 20~30 mm</text>')

    # BOM Callout Balloons ① ② ③ ④
    balloons = [
        (1, 22.0, 50.0, 35.5, 50.0),    # ① Connector A
        (2, 123.0, 40.5, 118.0, 52.0),  # ② Ribbon cable
        (3, 76.0, 67.5, 67.0, 60.5),    # ③ Cable tie
        (4, 127.0, 66.5, 139.0, 64.5),  # ④ ID label
    ]
    for bno, bx, by, tx, ty in balloons:
        s.append(f'    <line x1="{bx:.1f}" y1="{by:.1f}" x2="{tx:.1f}" y2="{ty:.1f}" stroke="#000" stroke-width="0.25" marker-end="url(#dot)"/>')
        s.append(f'    <circle cx="{bx:.1f}" cy="{by:.1f}" r="2.7" fill="#fff" stroke="#000" stroke-width="0.32"/>')
        s.append(f'    <text x="{bx:.1f}" y="{by + 0.95:.1f}" text-anchor="middle" font-size="2.4" font-weight="700" fill="#000">{bno}</text>')

    # Subtle separator under outline drawing
    s.append('    <line x1="14.0" y1="75.8" x2="186.0" y2="75.8" stroke="#000" stroke-width="0.20" stroke-dasharray="2.0 1.2"/>')
    s.append('  </g>')

    # 5. Center Connector Front & Side Views (x=14..186, y=77.5..107.5)
    s.append('  <g id="connector-views">')
    endpoint_a = cable["from"]
    endpoint_b = cable["to"]
    s.append(_connector_front_side_svg(16.0, 77.5, f'커넥터 A 정면도·측면도 ({endpoint_a["display"]})', f'{endpoint_a["connector_mpn"]} · {endpoint_a["connector_desc"]}', "A"))
    s.append('    <line x1="101.0" y1="78.0" x2="101.0" y2="106.5" stroke="#000" stroke-width="0.20" stroke-dasharray="1.5 1.2"/>')
    s.append(_connector_front_side_svg(105.0, 77.5, f'커넥터 B 정면도·측면도 ({endpoint_b["display"]})', f'{endpoint_b["connector_mpn"]} · {endpoint_b["connector_desc"]}', "B"))
    s.append('    <line x1="14.0" y1="108.5" x2="186.0" y2="108.5" stroke="#000" stroke-width="0.20" stroke-dasharray="2.0 1.2"/>')
    s.append('  </g>')

    return s


def _ribbon_pin_diagram(cable: dict[str, Any], live_pins: list[dict[str, Any]]) -> list[str]:
    s: list[str] = []
    endpoint_a, endpoint_b = cable["from"], cable["to"]
    # 7. Bottom-Left Wiring Diagram (배선도) x=14..138, y=111..196
    s.append('  <g id="wiring-diagram">')
    s.append('    <text x="16.0" y="114.2" font-size="2.8" font-weight="700" fill="#000">배선도 (WIRING DIAGRAM · 1:1 직결)</text>')
    s.append('    <line x1="16.0" y1="115.4" x2="77.0" y2="115.4" stroke="#000" stroke-width="0.35"/>')

    lx_box, rx_box = 35.0, 108.0
    bw = 8.0
    y_box_top = 122.0
    pitch = 4.05
    y_box_h = 16 * pitch + 2.4  # 67.2 mm -> bottom at 189.2

    # Housing headers
    s.append(f'    <text x="{lx_box:.1f}" y="{y_box_top - 1.6:.1f}" font-size="2.25" font-weight="700" fill="#000">A · {esc(endpoint_a["display"])}</text>')
    s.append(f'    <text x="{rx_box + bw:.1f}" y="{y_box_top - 1.6:.1f}" text-anchor="end" font-size="2.25" font-weight="700" fill="#000">B · {esc(endpoint_b["display"])}</text>')
    s.append(f'    <text x="{lx_box - 2.5:.1f}" y="{y_box_top - 1.6:.1f}" text-anchor="end" font-size="1.85" fill="#000">기판 신호</text>')
    s.append(f'    <text x="{rx_box + bw + 2.5:.1f}" y="{y_box_top - 1.6:.1f}" font-size="1.85" fill="#000">기판 신호</text>')

    # Rounded connector housings A & B
    s.append(f'    <rect x="{lx_box:.1f}" y="{y_box_top:.1f}" width="{bw:.1f}" height="{y_box_h:.1f}" rx="2.0" fill="#fff" stroke="#000" stroke-width="0.42"/>')
    s.append(f'    <rect x="{rx_box:.1f}" y="{y_box_top:.1f}" width="{bw:.1f}" height="{y_box_h:.1f}" rx="2.0" fill="#fff" stroke="#000" stroke-width="0.42"/>')

    for idx, (p, live) in enumerate(zip(cable["pins"], live_pins, strict=True)):
        pnum = str(p["pin"])
        fp = str(p.get("from_pin", pnum))
        tp = str(p.get("to_pin", pnum))
        yc = y_box_top + 1.2 + (idx + 0.5) * pitch
        # Cell divider lines inside housings
        if idx > 0:
            y_div = y_box_top + 1.2 + idx * pitch
            s.append(f'    <line x1="{lx_box:.1f}" y1="{y_div:.2f}" x2="{lx_box + bw:.1f}" y2="{y_div:.2f}" stroke="#000" stroke-width="0.18"/>')
            s.append(f'    <line x1="{rx_box:.1f}" y1="{y_div:.2f}" x2="{rx_box + bw:.1f}" y2="{y_div:.2f}" stroke="#000" stroke-width="0.18"/>')

        # Pin numbers
        s.append(f'    <text x="{lx_box + bw / 2:.1f}" y="{yc + 0.75:.2f}" text-anchor="middle" font-size="2.05" font-weight="700" fill="#000">{esc(fp)}</text>')
        s.append(f'    <text x="{rx_box + bw / 2:.1f}" y="{yc + 0.75:.2f}" text-anchor="middle" font-size="2.05" font-weight="700" fill="#000">{esc(tp)}</text>')

        # Auto-extracted live .kicad_pcb signal nets at BOTH ends
        net_from = live["net_from_pcb"]
        net_to = live["net_to_pcb"]
        s.append(f'    <text x="{lx_box - 1.5:.1f}" y="{yc + 0.75:.2f}" text-anchor="end" font-size="1.95" font-family="{FONT_MONO}" fill="#000">{esc(net_from)}</text>')
        s.append(f'    <text x="{rx_box + bw + 1.5:.1f}" y="{yc + 0.75:.2f}" font-size="1.95" font-family="{FONT_MONO}" fill="#000">{esc(net_to)}</text>')

        # Horizontal wire line
        is_p1 = (pnum == "1")
        lw = 0.42 if is_p1 else 0.22
        s.append(f'    <line x1="{lx_box + bw:.1f}" y1="{yc:.2f}" x2="{rx_box:.1f}" y2="{yc:.2f}" stroke="#000" stroke-width="{lw:.2f}"/>')

        # Wire spec text centered above wire line
        spec_txt = f'품번 {p["bom_item"]}, {p["awg"]}, {p["color"]}'
        if is_p1:
            spec_txt += " (1번선)"
        s.append(
            f'    <text x="{(lx_box + bw + rx_box) / 2:.1f}" y="{yc - 0.65:.2f}" text-anchor="middle" '
            f'font-size="1.82" font-weight="{"700" if is_p1 else "400"}" fill="#000">{esc(spec_txt)}</text>'
        )

    # Connector MPN captions below housings
    s.append(f'    <text x="{lx_box + bw / 2:.1f}" y="{y_box_top + y_box_h + 3.4:.1f}" text-anchor="middle" font-size="1.95" font-weight="700" fill="#000">{esc(cable["from"]["connector_mpn"])}</text>')
    s.append(f'    <text x="{lx_box + bw / 2:.1f}" y="{y_box_top + y_box_h + 6.0:.1f}" text-anchor="middle" font-size="1.75" fill="#000">(Würth 2×8 IDC)</text>')
    s.append(f'    <text x="{rx_box + bw / 2:.1f}" y="{y_box_top + y_box_h + 3.4:.1f}" text-anchor="middle" font-size="1.95" font-weight="700" fill="#000">{esc(cable["to"]["connector_mpn"])}</text>')
    s.append(f'    <text x="{rx_box + bw / 2:.1f}" y="{y_box_top + y_box_h + 6.0:.1f}" text-anchor="middle" font-size="1.75" fill="#000">(Würth 2×8 IDC)</text>')
    s.append('  </g>')

    return s


def _plug_face(style: str, x: float, y: float) -> str:
    """Schematic view of a mating face, centered at the cable end."""
    if style == "sma":
        return (
            f'<circle cx="{x}" cy="{y}" r="3.5" fill="white" stroke="black" stroke-width=".35"/>'
            f'<circle cx="{x}" cy="{y}" r=".75" fill="black"/>'
        )
    if style == "usb_c":
        return (
            f'<rect x="{x-5}" y="{y-2.3}" width="10" height="4.6" rx="2.3" fill="white" stroke="black" stroke-width=".35"/>'
            f'<line x1="{x-3}" y1="{y}" x2="{x+3}" y2="{y}" stroke="black" stroke-width=".4"/>'
        )
    if style == "rj45":
        return (
            f'<path d="M{x-7} {y-3} H{x+7} V{y+2} H{x+2} V{y+3.5} H{x-2} V{y+2} H{x-7} Z" '
            'fill="white" stroke="black" stroke-width=".33"/>'
            + "".join(
                f'<line x1="{x-5.25+i*1.5}" y1="{y-2.1}" x2="{x-5.25+i*1.5}" y2="{y+.4}" stroke="black" stroke-width=".3"/>'
                for i in range(8)
            )
        )
    return (
        f'<rect x="{x-6}" y="{y-3}" width="12" height="6" rx="1" fill="white" stroke="black" stroke-width=".35"/>'
        f'<circle cx="{x-2.7}" cy="{y}" r="1.1" fill="white" stroke="black" stroke-width=".3"/>'
        f'<circle cx="{x+2.7}" cy="{y}" r="1.1" fill="black"/>'
    )


def _harness_outline(cable: dict[str, Any], legs: list[dict[str, Any]]) -> list[str]:
    s = [
        '<g id="outline-drawing">',
        '<text x="16" y="25" font-size="2.8" font-weight="700">외형도 (OUTLINE DRAWING)</text>',
        '<path d="M16 26.2 H62" stroke="black" stroke-width=".35"/>',
        f'<text x="16" y="32" font-size="2.25">{esc(cable["outline"])}</text>',
    ]
    for i, leg in enumerate(legs):
        y = 45 + i * 21
        start, end = leg["from"], leg["to"]
        s.extend([
            f'<path d="M38 {y} H163" stroke="black" stroke-width=".62"/>',
            f'<path d="M38 {y-7} H163" stroke="black" stroke-width=".22" marker-start="url(#arr-rev)" marker-end="url(#arr)"/>',
            f'<text x="100.5" y="{y-8.6}" text-anchor="middle" font-size="2.55" font-weight="700">{esc(leg["label"])} · {esc(leg["length_label"])} mm</text>',
            _plug_face(start["connector_style"], 38, y),
            _plug_face(end["connector_style"], 163, y),
            f'<text x="17" y="{y+6.6}" font-size="2.15">A · {esc(start["display"])}</text>',
            f'<text x="184" y="{y+6.6}" text-anchor="end" font-size="2.15">B · {esc(end["display"])}</text>',
        ])
    s.extend([
        '<text x="17" y="103" font-size="2.05">커넥터 결합면 개략 · 길이 *는 가정값</text>',
        '<path d="M13 108.5 H186" stroke="black" stroke-width=".22"/>',
        '</g>',
    ])
    return s


def _harness_pin_table(legs: list[dict[str, Any]], rows: list[dict[str, Any]]) -> list[str]:
    s = [
        '<g id="wiring-diagram">',
        '<text x="16" y="114.2" font-size="2.8" font-weight="700">배선도 (WIRING DIAGRAM)</text>',
        '<path d="M16 115.4 H72" stroke="black" stroke-width=".35"/>',
    ]
    if not rows:
        for i, leg in enumerate(legs):
            y = 124 + i * 15
            s.extend([
                f'<text x="16" y="{y}" font-size="2.5" font-weight="700">EMCB-{esc(leg["label"])} 상세도</text>',
                f'<text x="16" y="{y+5}" font-size="2.1">{esc(leg["from"]["display"])} ↔ {esc(leg["to"]["display"])}</text>',
            ])
    y = 120.0
    for leg in legs:
        contacts = [row for row in rows if row["leg"] == leg["label"]]
        if not contacts:
            continue
        cols = (16, 62, 95)
        for x, label in zip(cols, (f"A · {leg['label']} 단자 / 신호", "도체", "B 단자 / 기판 신호"), strict=True):
            s.append(f'<text x="{x}" y="{y}" font-size="2.15" font-weight="700">{label}</text>')
        for row in contacts:
            y += 4.65
            wire = row["desc"]
            if row["color"] != "—":
                wire += f' · {row["color"]}'
            left = " · ".join(v for v in (row["from_pin"], row["net_from_pcb"]) if v)
            right = " · ".join(v for v in (row["to_pin"], row["net_to_pcb"]) if v)
            s.append(f'<path d="M16 {y+1.15} H135" stroke="#b6b6b6" stroke-width=".16"/>')
            for x, value in zip(cols, (left, wire, right), strict=True):
                s.append(f'<text x="{x}" y="{y}" font-size="1.94">{esc(value)}</text>')
        y += 5.2
    s.append('</g>')
    return s


def build_drawing_svg(
    cable: dict[str, Any], legs: list[dict[str, Any]], live_pins: list[dict[str, Any]], date: str,
) -> str:
    """Generate the shared A4 engineering drawing with the appropriate connector views."""
    tb = cable.get("title_block") or {
        "title_ko": cable["name"], "title_en": "", "drawing_no": cable["drawing_no"],
        "designed": "AI", "checked": "-", "approved": "-", "scale": "NS", "unit": "mm",
        "projection": "제3각법", "sheet_size": "A4", "sheet_no": "1/1",
    }
    revs = cable.get("revisions") or [
        {"rev": "0", "desc": "초도 작성 · 벤치 길이 가정", "date": date, "by": "AI", "approved": "-"},
    ]
    bom = cable["bom"]
    if len(legs) == 1 and not cable.get("members"):
        default_ids = [
            {"kind": "커넥터", "mark": side, "code": f"{cable['drawing_no']} / {side}"}
            for side in ("A", "B")
        ] + [{"kind": "케이블", "mark": cable["id"], "code": cable["drawing_no"]}]
    else:
        default_ids = [
            {"kind": "케이블", "mark": leg["label"], "code": f"EMCB-{leg['label']}"}
            for leg in legs
        ]
    id_table = cable.get("id_table") or default_ids
    notes = cable["notes"]
    dno = tb["drawing_no"]

    W, H = 297.0, 210.0
    OX0, OY0, OX1, OY1 = 5.0, 5.0, 292.0, 205.0
    IX0, IY0, IX1, IY1 = 11.0, 11.0, 286.0, 199.0
    IW, IH = IX1 - IX0, IY1 - IY0  # 275 x 188 mm

    s: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="297mm" height="210mm" viewBox="0 0 {W:.1f} {H:.1f}" '
        f'role="img" aria-label="{esc(dno)} {esc(tb["title_ko"])} 배선 조립도">',
        f'  <title>{esc(dno)} — {esc(tb["title_ko"])}</title>',
        '  <defs>',
        '    <marker id="arr" viewBox="0 0 10 6" refX="9" refY="3" markerWidth="6" markerHeight="3.6" orient="auto">',
        '      <path d="M0,0.5 L10,3 L0,5.5 Z" fill="#000"/>',
        '    </marker>',
        '    <marker id="arr-rev" viewBox="0 0 10 6" refX="1" refY="3" markerWidth="6" markerHeight="3.6" orient="auto">',
        '      <path d="M10,0.5 L0,3 L10,5.5 Z" fill="#000"/>',
        '    </marker>',
        '    <marker id="dot" viewBox="0 0 6 6" refX="3" refY="3" markerWidth="3.2" markerHeight="3.2">',
        '      <circle cx="3" cy="3" r="2.2" fill="#000"/>',
        '    </marker>',
        '    <pattern id="red-hatch" width="1.4" height="1.4" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">',
        '      <rect width="1.4" height="1.4" fill="#d8d8d8"/>',
        '      <line x1="0" y1="0" x2="0" y2="1.4" stroke="#000" stroke-width="0.7"/>',
        '    </pattern>',
        '  </defs>',
        f'  <style>text {{ font-family: {FONT_STACK}; }}</style>',
        f'  <rect x="0" y="0" width="{W:.1f}" height="{H:.1f}" fill="#ffffff"/>',
    ]

    # 1. Outer & Inner CAD Borders + Zones (1-8, A-F) + 4 Centering Marks
    s.append('  <g id="frame" stroke="#000" fill="none">')
    s.append(f'    <rect x="{OX0:.1f}" y="{OY0:.1f}" width="{OX1 - OX0:.1f}" height="{OY1 - OY0:.1f}" stroke-width="0.30"/>')
    s.append(f'    <rect x="{IX0:.1f}" y="{IY0:.1f}" width="{IW:.1f}" height="{IH:.1f}" stroke-width="0.55"/>')

    # Horizontal zones 1..8 (top & bottom)
    col_w = IW / 8.0
    for i in range(1, 8):
        zx = IX0 + i * col_w
        s.append(f'    <line x1="{zx:.3f}" y1="{OY0:.1f}" x2="{zx:.3f}" y2="{IY0:.1f}" stroke-width="0.25"/>')
        s.append(f'    <line x1="{zx:.3f}" y1="{IY1:.1f}" x2="{zx:.3f}" y2="{OY1:.1f}" stroke-width="0.25"/>')
    for i in range(8):
        cx = IX0 + (i + 0.5) * col_w
        s.append(f'    <text x="{cx:.2f}" y="{OY0 + 4.1:.2f}" text-anchor="middle" font-size="2.5" fill="#000" stroke="none">{i + 1}</text>')
        s.append(f'    <text x="{cx:.2f}" y="{IY1 + 4.2:.2f}" text-anchor="middle" font-size="2.5" fill="#000" stroke="none">{i + 1}</text>')

    # Vertical zones A..F (left & right)
    row_h = IH / 6.0
    for j in range(1, 6):
        zy = IY0 + j * row_h
        s.append(f'    <line x1="{OX0:.1f}" y1="{zy:.3f}" x2="{IX0:.1f}" y2="{zy:.3f}" stroke-width="0.25"/>')
        s.append(f'    <line x1="{IX1:.1f}" y1="{zy:.3f}" x2="{OX1:.1f}" y2="{zy:.3f}" stroke-width="0.25"/>')
    for j, ch in enumerate("ABCDEF"):
        cy = IY0 + (j + 0.5) * row_h + 0.9
        s.append(f'    <text x="{OX0 + 3.0:.2f}" y="{cy:.2f}" text-anchor="middle" font-size="2.5" fill="#000" stroke="none">{ch}</text>')
        s.append(f'    <text x="{IX1 + 3.0:.2f}" y="{cy:.2f}" text-anchor="middle" font-size="2.5" fill="#000" stroke="none">{ch}</text>')

    # 4 Centering Marks (midpoints of all 4 sides)
    mx, my = (IX0 + IX1) / 2.0, (IY0 + IY1) / 2.0
    s.append(f'    <line x1="{mx:.2f}" y1="{OY0:.1f}" x2="{mx:.2f}" y2="{IY0 + 3.0:.1f}" stroke-width="0.45"/>')
    s.append(f'    <polygon points="{mx:.2f},{IY0 + 0.3:.2f} {mx - 1.2:.2f},{IY0 - 2.2:.2f} {mx + 1.2:.2f},{IY0 - 2.2:.2f}" fill="#000" stroke="none"/>')
    s.append(f'    <line x1="{mx:.2f}" y1="{OY1:.1f}" x2="{mx:.2f}" y2="{IY1 - 3.0:.1f}" stroke-width="0.45"/>')
    s.append(f'    <polygon points="{mx:.2f},{IY1 - 0.3:.2f} {mx - 1.2:.2f},{IY1 + 2.2:.2f} {mx + 1.2:.2f},{IY1 + 2.2:.2f}" fill="#000" stroke="none"/>')
    s.append(f'    <line x1="{OX0:.1f}" y1="{my:.2f}" x2="{IX0 + 3.0:.1f}" y2="{my:.2f}" stroke-width="0.45"/>')
    s.append(f'    <polygon points="{IX0 + 0.3:.2f},{my:.2f} {IX0 - 2.2:.2f},{my - 1.2:.2f} {IX0 - 2.2:.2f},{my + 1.2:.2f}" fill="#000" stroke="none"/>')
    s.append(f'    <line x1="{OX1:.1f}" y1="{my:.2f}" x2="{IX1 - 3.0:.1f}" y2="{my:.2f}" stroke-width="0.45"/>')
    s.append(f'    <polygon points="{IX1 - 0.3:.2f},{my:.2f} {IX1 + 2.2:.2f},{my - 1.2:.2f} {IX1 + 2.2:.2f},{my + 1.2:.2f}" fill="#000" stroke="none"/>')
    s.append('  </g>')

    # 2. Top-Left Inverted Drawing Number Box (180 deg)
    s.append('  <g id="inverted-dno">')
    s.append(f'    <rect x="{IX0:.1f}" y="{IY0:.1f}" width="32.0" height="8.0" fill="#fff" stroke="#000" stroke-width="0.35"/>')
    s.append(f'    <text x="{IX0 + 16.0:.1f}" y="{IY0 + 5.2:.1f}" text-anchor="middle" font-size="3.6" font-weight="700" fill="#000" transform="rotate(180 {IX0 + 16.0:.1f} {IY0 + 4.0:.1f})">{esc(dno)}</text>')
    s.append('  </g>')

    # 3. Top-Right Revision Table (수정 내용) x=190..286 (width 96), y=11..27
    rx0, ry0, rw = 190.0, 11.0, 96.0
    rcols = [9.0, 46.0, 18.0, 11.5, 11.5]  # sum=96
    s.append('  <g id="revision-table">')
    s.append(f'    <rect x="{rx0:.1f}" y="{ry0:.1f}" width="{rw:.1f}" height="16.0" fill="#fff" stroke="#000" stroke-width="0.35"/>')
    s.append(f'    <rect x="{rx0:.1f}" y="{ry0:.1f}" width="{rw:.1f}" height="4.0" fill="#f2f2f2" stroke="#000" stroke-width="0.30"/>')
    s.append(f'    <text x="{rx0 + rw / 2:.1f}" y="{ry0 + 2.9:.1f}" text-anchor="middle" font-size="2.3" font-weight="700" fill="#000">수정 내용</text>')
    # Horizontal lines for header + 2 rows
    for ry in (ry0 + 8.0, ry0 + 12.0):
        s.append(f'    <line x1="{rx0:.1f}" y1="{ry:.1f}" x2="{rx0 + rw:.1f}" y2="{ry:.1f}" stroke="#000" stroke-width="0.25"/>')
    # Vertical column dividers
    cx = rx0
    rheaders = ["번호", "내용", "날짜", "작성", "승인"]
    for i, cw in enumerate(rcols):
        if i > 0:
            s.append(f'    <line x1="{cx:.1f}" y1="{ry0 + 4.0:.1f}" x2="{cx:.1f}" y2="{ry0 + 16.0:.1f}" stroke="#000" stroke-width="0.25"/>')
        s.append(f'    <text x="{cx + cw / 2:.1f}" y="{ry0 + 6.8:.1f}" text-anchor="middle" font-size="2.1" font-weight="700" fill="#000">{rheaders[i]}</text>')
        cx += cw
    for ri, rv in enumerate(revs[:2]):
        y_txt = ry0 + 10.8 + ri * 4.0
        vals = [rv["rev"], rv["desc"], rv["date"], rv["by"], rv["approved"]]
        cx = rx0
        for i, cw in enumerate(rcols):
            if i == 1:
                s.append(f'    <text x="{cx + 1.5:.1f}" y="{y_txt:.1f}" font-size="2.0" fill="#000">{esc(vals[i])}</text>')
            else:
                s.append(f'    <text x="{cx + cw / 2:.1f}" y="{y_txt:.1f}" text-anchor="middle" font-size="2.0" fill="#000">{esc(vals[i])}</text>')
            cx += cw
    s.append('  </g>')

    ribbon = cable["cable_type"] == "ribbon_16"
    s.extend(_ribbon_outline(cable, id_table) if ribbon else _harness_outline(cable, legs))

    # 6. Right-Middle Notes (주기) x=190..286, y=29..112
    nx0, ny0, nw = 190.0, 29.0, 96.0
    s.append('  <g id="notes">')
    s.append(f'    <line x1="{nx0 - 2.0:.1f}" y1="27.0" x2="{nx0 - 2.0:.1f}" y2="{IY1:.1f}" stroke="#000" stroke-width="0.25"/>')
    s.append(f'    <text x="{nx0 + 1.0:.1f}" y="{ny0 + 3.4:.1f}" font-size="2.8" font-weight="700" fill="#000">주기 (NOTES)</text>')
    s.append(f'    <line x1="{nx0 + 1.0:.1f}" y1="{ny0 + 4.6:.1f}" x2="{nx0 + 32.0:.1f}" y2="{ny0 + 4.6:.1f}" stroke="#000" stroke-width="0.30"/>')
    s.append(f'    <text x="{nx0 + 1.0:.1f}" y="{ny0 + 8.6:.1f}" font-size="2.35" font-weight="700" fill="#000">1. 일반사항</text>')

    cur_y = ny0 + 12.4
    note_font = 2.08
    line_step = 3.18
    for note in notes:
        prefix = note[:2]  # e.g., "가."
        body = note[2:].strip()
        wrapped = wrap_text_mm(body, nw - 7.5, note_font)
        for wi, wline in enumerate(wrapped):
            if wi == 0:
                s.append(f'    <text x="{nx0 + 1.2:.1f}" y="{cur_y:.2f}" font-size="{note_font:.2f}" font-weight="700" fill="#000">{esc(prefix)}</text>')
            s.append(f'    <text x="{nx0 + 5.6:.1f}" y="{cur_y:.2f}" font-size="{note_font:.2f}" fill="#000">{esc(wline)}</text>')
            cur_y += line_step
        cur_y += 0.75
    s.append('  </g>')

    if ribbon:
        s.extend(_ribbon_pin_diagram(cable, live_pins))
    else:
        s.extend(_harness_pin_table(legs, live_pins))

    # 8. Bottom-Center Identification Table (표 1. 식별부호) x=138..186 (width 48 mm), y=164..195
    ix0, iy0, iw = 138.0, 165.0, 48.0
    icols = [13.0, 8.0, 27.0]  # sum=48
    s.append('  <g id="id-table">')
    s.append(f'    <text x="{ix0:.1f}" y="{iy0 - 1.6:.1f}" font-size="2.35" font-weight="700" fill="#000">표 1. 식별부호</text>')
    row_cnt = 1 + len(id_table)
    ih = 4.5 + len(id_table) * 6.2
    s.append(f'    <rect x="{ix0:.1f}" y="{iy0:.1f}" width="{iw:.1f}" height="{ih:.1f}" fill="#fff" stroke="#000" stroke-width="0.35"/>')
    s.append(f'    <rect x="{ix0:.1f}" y="{iy0:.1f}" width="{iw:.1f}" height="4.5" fill="#f2f2f2" stroke="#000" stroke-width="0.28"/>')
    cx = ix0
    for i, (cw, hd) in enumerate(zip(icols, ["구분", "표시", "식별 부호"])):
        if i > 0:
            s.append(f'    <line x1="{cx:.1f}" y1="{iy0:.1f}" x2="{cx:.1f}" y2="{iy0 + ih:.1f}" stroke="#000" stroke-width="0.24"/>')
        s.append(f'    <text x="{cx + cw / 2:.1f}" y="{iy0 + 3.1:.1f}" text-anchor="middle" font-size="2.0" font-weight="700" fill="#000">{hd}</text>')
        cx += cw
    for ri, row in enumerate(id_table):
        ry = iy0 + 4.5 + ri * 6.2
        if ri > 0:
            s.append(f'    <line x1="{ix0:.1f}" y1="{ry:.1f}" x2="{ix0 + iw:.1f}" y2="{ry:.1f}" stroke="#000" stroke-width="0.22"/>')
        vals = [row["kind"], row["mark"], row["code"]]
        cx = ix0
        for i, cw in enumerate(icols):
            if i == 2:
                wrapped = wrap_text_mm(vals[i], cw - 2.0, 1.85)
                if row.get("destination"):
                    wrapped = [row["code"], row["destination"]]
                if len(wrapped) == 1:
                    s.append(f'    <text x="{cx + 1.2:.1f}" y="{ry + 3.9:.1f}" font-size="1.85" fill="#000">{esc(wrapped[0])}</text>')
                else:
                    s.append(f'    <text x="{cx + 1.2:.1f}" y="{ry + 2.6:.1f}" font-size="1.78" fill="#000">{esc(wrapped[0])}</text>')
                    s.append(f'    <text x="{cx + 1.2:.1f}" y="{ry + 5.0:.1f}" font-size="1.78" fill="#000">{esc(wrapped[1])}</text>')
            else:
                fw = "700" if i == 1 else "400"
                s.append(f'    <text x="{cx + cw / 2:.1f}" y="{ry + 3.9:.1f}" text-anchor="middle" font-size="1.95" font-weight="{fw}" fill="#000">{esc(vals[i])}</text>')
            cx += cw

    # Compact verification stamp above Table 1 (x=138..186, y=126..155)
    vx0, vy0, vw, vh = 138.0, 126.0, 48.0, 29.0
    s.append(f'    <rect x="{vx0:.1f}" y="{vy0:.1f}" width="{vw:.1f}" height="{vh:.1f}" fill="#fff" stroke="#000" stroke-width="0.28" stroke-dasharray="1.6 1.0"/>')
    s.append(f'    <text x="{vx0 + vw / 2:.1f}" y="{vy0 + 4.2:.1f}" text-anchor="middle" font-size="2.1" font-weight="700" fill="#000">자동 핀맵 검증 요약</text>')
    s.append(f'    <line x1="{vx0 + 2.0:.1f}" y1="{vy0 + 5.6:.1f}" x2="{vx0 + vw - 2.0:.1f}" y2="{vy0 + 5.6:.1f}" stroke="#000" stroke-width="0.20"/>')
    v_lines = [
        f"기판 신호 대조 {sum(row['matched'] for row in live_pins)}/{len(live_pins)}행 일치",
        "기판 신호 이름은 CAD 자동 추출",
        "벤치 배치 후 가정 길이 확인",
    ] if live_pins else ["W8A·W8B 상세도의 핀 대조 참조", "벤치 배치 후 가정 길이 확인"]
    if cable["id"] == "W4":
        v_lines.insert(2, "이더넷 기판의 NC는 미연결 핀")
    for vi, vl in enumerate(v_lines):
        s.append(f'    <text x="{vx0 + 2.2:.1f}" y="{vy0 + 9.0 + vi * 3.0:.1f}" font-size="1.78" fill="#000">{esc(vl)}</text>')
    s.append('  </g>')

    # 9. Bottom-Right BOM Table (부품 목록) x=188..286 (width 98 mm), y=117..159
    bx0, by0, bwidth = 188.0, 117.0, 98.0
    bcols = [7.5, 20.5, 36.0, 15.5, 18.5]  # sum=98.0
    brow_h = 8.2
    bh_tot = 4.2 + 4.5 + len(bom) * brow_h  # 41.5 -> 117 + 41.5 = 158.5
    s.append('  <g id="bom-table">')
    s.append(f'    <rect x="{bx0:.1f}" y="{by0:.1f}" width="{bwidth:.1f}" height="{bh_tot:.1f}" fill="#fff" stroke="#000" stroke-width="0.38"/>')
    s.append(f'    <rect x="{bx0:.1f}" y="{by0:.1f}" width="{bwidth:.1f}" height="4.2" fill="#f2f2f2" stroke="#000" stroke-width="0.28"/>')
    s.append(f'    <text x="{bx0 + bwidth / 2:.1f}" y="{by0 + 3.0:.1f}" text-anchor="middle" font-size="2.35" font-weight="700" fill="#000">부품 목록 (BILL OF MATERIALS)</text>')
    s.append(f'    <line x1="{bx0:.1f}" y1="{by0 + 8.7:.1f}" x2="{bx0 + bwidth:.1f}" y2="{by0 + 8.7:.1f}" stroke="#000" stroke-width="0.30"/>')
    cx = bx0
    for i, (cw, hd) in enumerate(zip(bcols, ["품번", "품명", "규격", "수량", "제조사"])):
        if i > 0:
            s.append(f'    <line x1="{cx:.1f}" y1="{by0 + 4.2:.1f}" x2="{cx:.1f}" y2="{by0 + bh_tot:.1f}" stroke="#000" stroke-width="0.24"/>')
        s.append(f'    <text x="{cx + cw / 2:.1f}" y="{by0 + 7.3:.1f}" text-anchor="middle" font-size="2.05" font-weight="700" fill="#000">{hd}</text>')
        cx += cw
    for ri, item in enumerate(bom):
        ry = by0 + 8.7 + ri * brow_h
        if ri > 0:
            s.append(f'    <line x1="{bx0:.1f}" y1="{ry:.1f}" x2="{bx0 + bwidth:.1f}" y2="{ry:.1f}" stroke="#000" stroke-width="0.22"/>')
        vals = [str(item["item"]), item["name"], item["spec"], item["qty"], item["mfr"]]
        cx = bx0
        for i, cw in enumerate(bcols):
            if i in (1, 2, 4):
                fsize = 1.82 if i == 2 else 1.88
                wrapped = wrap_text_mm(vals[i], cw - 2.0, fsize)
                if len(wrapped) == 1:
                    s.append(f'    <text x="{cx + 1.2:.1f}" y="{ry + 4.8:.1f}" font-size="{fsize:.2f}" fill="#000">{esc(wrapped[0])}</text>')
                else:
                    s.append(f'    <text x="{cx + 1.2:.1f}" y="{ry + 3.3:.1f}" font-size="{fsize:.2f}" fill="#000">{esc(wrapped[0])}</text>')
                    s.append(f'    <text x="{cx + 1.2:.1f}" y="{ry + 6.2:.1f}" font-size="{fsize:.2f}" fill="#000">{esc(wrapped[1])}</text>')
            elif i == 3:
                quantity, separator, purchase = vals[i].partition(" (")
                y = ry + (3.3 if separator else 4.8)
                s.append(f'    <text x="{cx + cw / 2:.1f}" y="{y:.1f}" text-anchor="middle" font-size="1.9" fill="#000">{esc(quantity)}</text>')
                if separator:
                    s.append(f'    <text x="{cx + cw / 2:.1f}" y="{ry + 6.2:.1f}" text-anchor="middle" font-size="1.75" fill="#000">{esc("(" + purchase)}</text>')
            else:
                fw = "700" if i == 0 else "400"
                s.append(f'    <text x="{cx + cw / 2:.1f}" y="{ry + 4.8:.1f}" text-anchor="middle" font-size="2.0" font-weight="{fw}" fill="#000">{esc(vals[i])}</text>')
            cx += cw
    s.append('  </g>')

    # 10. Bottom-Right Title Block (표제란) x=188..286 (width 98 mm), y=159..199 (height 40 mm)
    tx0, ty0, tw, th = 188.0, 159.0, 98.0, 40.0
    tmid = tx0 + 48.0  # 236.0
    s.append('  <g id="title-block">')
    s.append(f'    <rect x="{tx0:.1f}" y="{ty0:.1f}" width="{tw:.1f}" height="{th:.1f}" fill="#fff" stroke="#000" stroke-width="0.50"/>')
    # Vertical split between left metadata (48 mm) and right title/drawing_no (50 mm)
    s.append(f'    <line x1="{tmid:.1f}" y1="{ty0:.1f}" x2="{tmid:.1f}" y2="{ty0 + th:.1f}" stroke="#000" stroke-width="0.40"/>')

    # Left half rows:
    # 159..163.5: 설계 | 검도 | 승인 (header)
    # 163.5..172.0: 민서 | - | - (values)
    # 172.0..181.0: 척도/단위/투상법
    # 181.0..190.0: 용지/매수/작성일
    # 190.0..199.0: 프로젝트
    s.append(f'    <rect x="{tx0:.1f}" y="{ty0:.1f}" width="48.0" height="4.5" fill="#f2f2f2" stroke="#000" stroke-width="0.25"/>')
    for yline in (163.5, 172.0, 181.0, 190.0):
        s.append(f'    <line x1="{tx0:.1f}" y1="{yline:.1f}" x2="{tmid:.1f}" y2="{yline:.1f}" stroke="#000" stroke-width="0.25"/>')
    # 3 equal cols (16 mm each) for rows 1..4
    for xcol in (tx0 + 16.0, tx0 + 32.0):
        s.append(f'    <line x1="{xcol:.1f}" y1="{ty0:.1f}" x2="{xcol:.1f}" y2="190.0" stroke="#000" stroke-width="0.25"/>')

    # Row 1-2: 설계 / 검도 / 승인
    for ci, (lbl, val) in enumerate((("설계", tb["designed"]), ("검도", tb["checked"]), ("승인", tb["approved"]))):
        cx = tx0 + ci * 16.0 + 8.0
        s.append(f'    <text x="{cx:.1f}" y="162.1" text-anchor="middle" font-size="2.0" font-weight="700" fill="#000">{lbl}</text>')
        s.append(f'    <text x="{cx:.1f}" y="169.0" text-anchor="middle" font-size="2.35" fill="#000">{esc(val)}</text>')

    # Row 3: 척도 / 단위 / 투상법
    for ci, (lbl, val) in enumerate((("척도", tb["scale"]), ("단위", tb["unit"]), ("투상법", tb["projection"]))):
        cx = tx0 + ci * 16.0 + 8.0
        s.append(f'    <text x="{cx:.1f}" y="174.8" text-anchor="middle" font-size="1.75" fill="#000">{lbl}</text>')
        s.append(f'    <text x="{cx:.1f}" y="179.3" text-anchor="middle" font-size="2.25" font-weight="700" fill="#000">{esc(val)}</text>')

    # Row 4: 용지 / 매수 / 작성일
    date_str = revs[0]["date"] if revs else "2026-12-11"
    for ci, (lbl, val) in enumerate((("용지", tb["sheet_size"]), ("매수", tb["sheet_no"]), ("작성일", date_str))):
        cx = tx0 + ci * 16.0 + 8.0
        s.append(f'    <text x="{cx:.1f}" y="183.8" text-anchor="middle" font-size="1.75" fill="#000">{lbl}</text>')
        fsize = 1.95 if ci == 2 else 2.25
        s.append(f'    <text x="{cx:.1f}" y="188.2" text-anchor="middle" font-size="{fsize:.2f}" font-weight="700" fill="#000">{esc(val)}</text>')

    # Row 5: 프로젝트 + 3rd-angle projection symbol
    s.append(f'    <text x="{tx0 + 2.0:.1f}" y="193.0" font-size="1.75" fill="#000">프로젝트</text>')
    s.append(f'    <text x="{tx0 + 2.0:.1f}" y="197.2" font-size="2.2" font-weight="700" fill="#000">EMC 벤치 (EMCB)</text>')
    # Mini ISO 3rd-angle symbol on right of Row 5
    px, py = tx0 + 34.5, 194.5
    s.append(f'    <circle cx="{px:.1f}" cy="{py:.1f}" r="1.2" fill="none" stroke="#000" stroke-width="0.22"/>')
    s.append(f'    <circle cx="{px:.1f}" cy="{py:.1f}" r="2.3" fill="none" stroke="#000" stroke-width="0.22"/>')
    s.append(f'    <polygon points="{px + 4.2:.1f},{py - 1.2:.1f} {px + 9.2:.1f},{py - 2.3:.1f} {px + 9.2:.1f},{py + 2.3:.1f} {px + 4.2:.1f},{py + 1.2:.1f}" fill="none" stroke="#000" stroke-width="0.22"/>')

    # Right half: 도명 (y=159..179) and 도번 (y=179..199)
    s.append(f'    <line x1="{tmid:.1f}" y1="179.0" x2="{tx0 + tw:.1f}" y2="179.0" stroke="#000" stroke-width="0.35"/>')
    s.append(f'    <text x="{tmid + 2.0:.1f}" y="162.3" font-size="1.85" font-weight="700" fill="#000">도명 (TITLE)</text>')
    title_lines = wrap_text_mm(tb["title_ko"], 44, 2.65)
    for index, line in enumerate(title_lines):
        y = (168.8 if len(title_lines) == 1 else 167.3) + 4.0 * index
        s.append(f'    <text x="{tmid + 25.0:.1f}" y="{y:.1f}" text-anchor="middle" font-size="2.65" font-weight="700" fill="#000">{esc(line)}</text>')
    if tb["title_en"]:
        s.append(f'    <text x="{tmid + 25.0:.1f}" y="176.1" text-anchor="middle" font-size="1.85" fill="#000">{esc(tb["title_en"])}</text>')

    s.append(f'    <text x="{tmid + 2.0:.1f}" y="182.6" font-size="1.85" font-weight="700" fill="#000">도번 (DWG NO.)</text>')
    s.append(f'    <text x="{tmid + 25.0:.1f}" y="193.2" text-anchor="middle" font-size="5.6" font-weight="700" fill="#000">{esc(dno)}</text>')
    s.append('  </g>')

    s.append('</svg>')
    return "\n".join(s)


def render_svg_to_a4_pdf(svg_path: Path, pdf_path: Path, *, chrome_no_sandbox: bool = False) -> dict[str, Any]:
    """Render SVG to A4 Landscape PDF via headless Chrome and verify page dimensions with PyMuPDF."""
    if not CHROME_EXE.exists():
        raise FileNotFoundError(f"Chrome executable not found: {CHROME_EXE}")

    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    svg_text = svg_path.read_text(encoding="utf-8")

    html_doc = (
        "<!doctype html>\n"
        "<html lang='ko'><head><meta charset='utf-8'>\n"
        "<style>\n"
        "  @page { size: A4 landscape; margin: 0; }\n"
        "  html, body { margin: 0; padding: 0; width: 297mm; height: 210mm; overflow: hidden; background: #fff; }\n"
        "  svg { display: block; width: 297mm; height: 210mm; }\n"
        "</style>\n"
        "</head><body>\n"
        f"{svg_text}\n"
        "</body></html>\n"
    )

    with tempfile.TemporaryDirectory(prefix="emcb_wiring_pdf_") as td:
        tmp_html = Path(td) / "emcb_wiring.html"
        tmp_html.write_text(html_doc, encoding="utf-8")
        cmd = [
            str(CHROME_EXE),
            "--headless=new",
            "--disable-gpu",
            "--disable-background-networking",
            "--no-first-run",
            f"--user-data-dir={Path(td) / 'profile'}",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_path}",
            tmp_html.as_uri(),
        ]
        if chrome_no_sandbox:
            cmd.insert(1, "--no-sandbox")
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if proc.returncode != 0 or not pdf_path.exists():
            raise RuntimeError(f"Chrome print-to-pdf failed (rc={proc.returncode}): {proc.stderr}")

    import fitz  # PyMuPDF

    doc = fitz.open(str(pdf_path))
    try:
        page_count = len(doc)
        rect = doc[0].rect
        w_pt, h_pt = float(rect.width), float(rect.height)
    finally:
        doc.close()

    if page_count != 1:
        raise RuntimeError(f"Expected 1 PDF page, got {page_count}")
    if not (830.0 <= w_pt <= 855.0 and 585.0 <= h_pt <= 605.0):
        raise RuntimeError(f"Expected A4 landscape (~842x595 pt), got {w_pt:.1f}x{h_pt:.1f} pt")

    return {
        "pages": page_count,
        "width_pt": round(w_pt, 2),
        "height_pt": round(h_pt, 2),
        "bytes": pdf_path.stat().st_size,
    }


def render_pdf_preview_png(pdf_path: Path, png_path: Path, target_width_px: int = 2400) -> dict[str, Any]:
    """Render first page of PDF to high-res PNG for visual inspection."""
    import fitz

    png_path.parent.mkdir(parents=True, exist_ok=True)
    doc = fitz.open(str(pdf_path))
    try:
        page = doc[0]
        zoom = target_width_px / float(page.rect.width)
        mat = fitz.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=mat, alpha=False)
        pix.save(str(png_path))
        return {"png_path": str(png_path), "width_px": pix.width, "height_px": pix.height}
    finally:
        doc.close()


def rotate_xz(x: float, z: float, angle_deg: float) -> tuple[float, float]:
    angle = math.radians(angle_deg)
    return math.cos(angle) * x + math.sin(angle) * z, math.cos(angle) * z - math.sin(angle) * x


def resolve_port(bench: dict[str, Any], boards: dict[str, Any], endpoint: dict[str, Any]) -> dict[str, Any]:
    """Seat a plug on the current PCB or on an instrument port in the bench layout."""
    device = bench["devices"][endpoint["device"]]
    device_yaw = device["rot_y_deg"]
    if "board_id" in device:
        board_id, ref = device["board_id"], endpoint["connector"]
        board = boards[board_id]
        mount = bench["pcb_ports"][board_id][ref]
        connector = next(c for c in board["connectors"] if c["ref"] == ref)
        at = connector["at"]
        x, z = connector["centroid_board"] if mount["origin"] == "centroid" else (at["x"], at["y"])
        dx, dz = rotate_xz(*mount["offset_mm"], at["rot"])
        x_min, z_min, x_max, z_max = board["bbox_mm"]
        x += dx - (x_min + x_max) / 2
        z += dz - (z_min + z_max) / 2
        y = bench["standoff_mm"] + bench["pcb_thickness_mm"] + mount["height_mm"]
        heading = at["rot"] + mount["heading_deg"]
    else:
        x, y, z, heading = device["anchors_local_mm"][endpoint["anchor"]]

    x, z = rotate_xz(x, z, device_yaw)
    ox, oy, oz = device["pos_mm"]
    return {
        "point_mm": [round(x + ox, 3), round(y + oy, 3), round(z + oz, 3)],
        "heading_deg": (heading + device_yaw) % 360,
        "style": endpoint["connector_style"],
    }


def populate_3d_routes(wiring: dict[str, Any], boards: dict[str, Any]) -> None:
    """Resolve routes from authored waypoints and live board connector placements."""
    bench = wiring["bench"]
    for device in bench["devices"].values():
        if "board_id" in device:
            xmin, zmin, xmax, zmax = boards[device["board_id"]]["bbox_mm"]
            device["size_mm"] = [round(xmax - xmin, 3), device["size_mm"][1], round(zmax - zmin, 3)]

    for cable in wiring["cables"]:
        segments = []
        for segment in ([] if cable.get("members") else gen_pinmap.wiring_legs(cable)):
            start = resolve_port(bench, boards, segment.get("from", cable["from"]))
            end = resolve_port(bench, boards, segment.get("to", cable["to"]))
            segments.append({"start": start, "end": end, "waypoints_mm": segment.get("waypoints_mm", [])})
        cable["render_segments"] = segments


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate A4 harness drawings, PDFs, and offline wiring-data.js."
    )
    parser.add_argument("--wiring-yaml", default=str(DEFAULT_WIRING_YAML))
    parser.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR))
    parser.add_argument("--preview-png", default=str(DEFAULT_PREVIEW_PNG))
    parser.add_argument("--no-preview", action="store_true")
    parser.add_argument(
        "--chrome-no-sandbox", action="store_true",
        help="Allow rendering the generated local drawing in a Windows sandbox that blocks Chrome child processes",
    )
    args = parser.parse_args(argv)

    w_yaml = Path(args.wiring_yaml)
    out_dir = Path(args.out_dir).resolve()

    # 1. Run V-check Item 7 (7a-7d) — refuse to generate on failure!
    item7 = gen_pinmap.check_connector_pinmaps(wiring_yaml_path=w_yaml)
    if not item7["passed"]:
        print("[GEN_WIRING ABORT] V-check Item 7 FAILED:", file=sys.stderr)
        for err in item7["errors"]:
            print(f"  - {err}", file=sys.stderr)
        return 1

    wiring = gen_pinmap.load_wiring_yaml(w_yaml)
    boards_by_id = {b["board_id"]: b for b in item7["boards"]}
    populate_3d_routes(wiring, boards_by_id)

    cables = wiring["cables"]
    cable_by_id = {cable["id"]: cable for cable in cables}
    rows_by_cable = {cable["id"]: [] for cable in cables}
    for result in item7["wiring"]["cables"]:
        rows_by_cable[result["cable_id"]].extend(result["rows"])

    drawings = {}
    for cable in cables:
        if cable["status"] != "ready":
            continue
        cid, number = cable["id"], cable["drawing_no"]
        source = [cable_by_id[key] for key in cable.get("members", [])] or [cable]
        legs = []
        for item in source:
            for leg in gen_pinmap.wiring_legs(item):
                legs.append({
                    "label": item["id"] if leg is item else leg["label"],
                    "from": leg.get("from", item["from"]),
                    "to": leg.get("to", item["to"]),
                    "length_label": leg["length_label"],
                })
        pin_rows = rows_by_cable[cid]
        svg_path = out_dir / "svg" / f"{number}.svg"
        pdf_path = out_dir / "pdf" / f"{number}.pdf"
        svg_path.parent.mkdir(parents=True, exist_ok=True)
        svg_path.write_text(build_drawing_svg(cable, legs, pin_rows, wiring["meta"]["created"]), encoding="utf-8")
        pdf_info = render_svg_to_a4_pdf(svg_path, pdf_path, chrome_no_sandbox=args.chrome_no_sandbox)
        drawings[cid] = {
            "drawing_no": number,
            "svg_rel": f"svg/{number}.svg",
            "pdf_rel": f"pdf/{number}.pdf",
            "pdf_info": pdf_info,
            "live_pins": pin_rows,
        }
        print(f"[DRAWING] {number} · {len(pin_rows)} rows · A4 SVG/PDF")
        if cid == "W3" and not args.no_preview and args.preview_png:
            render_pdf_preview_png(pdf_path, Path(args.preview_png))

    payload_obj = {
        "schema_version": "1.1",
        "meta": wiring["meta"],
        "bench": wiring["bench"],
        "cables": cables,
        "drawings": drawings,
        "item7": {
            "overall": item7["overall"],
            "passed": item7["passed"],
            "summary": item7["summary"],
            "wiring": item7["wiring"],
        },
    }

    js_path = out_dir / "wiring-data.js"
    js_header = (
        "// Auto-generated by tools/gen_wiring.py (offline ATLAS D5 wiring data)\n"
        "// Source of truth: tools/wiring.yaml + live KiCad .kicad_pcb via tools/gen_pinmap.py\n"
    )
    js_path.write_text(
        f"{js_header}window.WIRING_DATA = {json.dumps(payload_obj, ensure_ascii=False, indent=2)};\n",
        encoding="utf-8",
    )

    print(f"[GEN_WIRING PASS] Item 7={item7['overall']} (wiring7d={item7['summary']['wiring_pins_matched']}/{item7['summary']['wiring_pins_total']})")
    print(f"  Drawings: {len(drawings)} SVG/PDF pairs")
    print(f"  JS : {js_path} ({js_path.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
