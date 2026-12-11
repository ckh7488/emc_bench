#!/usr/bin/env python3
"""Standalone connector pinmap extractor, V-check Item 7 verifier, and ATLAS data generator.

Extracts every J* connector from all 9 Panel 2 KiCad 10.0 boards (.kicad_pcb + .net.xml),
runs V-check Item 7 (inter-board J_CTRL 16-pin ribbon check, schematic-to-PCB parity,
and external connector sanity checks), and writes offline data to:
  doc/reports/emc-bench-pinmap/pinmap-data.js

Zero imports from temp/; uses only Python 3.12 stdlib and tools.pcb_parasitics.

CLI usage:
  python -B tools/gen_pinmap.py --check-item7
  python -B tools/gen_pinmap.py --check-item7 --out-js doc/reports/emc-bench-pinmap/pinmap-data.js
  python -B tools/gen_pinmap.py --check-item7 --boards lisn_main,ctrl_common --no-write-js
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import re
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path
from typing import Any, Sequence

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from tools import pcb_parasitics as pp

DEFAULT_BOARDS_JSON = Path(__file__).resolve().parent / "vcheck_boards.json"
DEFAULT_WIRING_YAML = Path(__file__).resolve().parent / "wiring.yaml"
DEFAULT_OUT_JS = _REPO_ROOT / "doc" / "reports" / "emc-bench-pinmap" / "pinmap-data.js"

# Canonical J_CTRL 16-pin IDC ribbon specification (61201621621, odd-pin -x key notch)
JCTRL_FOOTPRINT = "Connector_IDC:IDC-Header_2x08_P2.54mm_Vertical"
JCTRL_MPN = "61201621621"
JCTRL_KEY_NOTCH_EXPECTED = "left_odd_x_neg"
JCTRL_BOARD_REFS = {
    "ctrl_common": "J2",
    "lisn_main": "J_CTRL1",
    "isn_t8": "J9",
}

# (pin, category, ctrl_net, lisn_net, isn_net, ko_label, ko_desc)
JCTRL_SPEC: tuple[tuple[str, str, str, str, str, str, str], ...] = (
    ("1", "power", "+5V_VBUS", "+5V_VBUS", "+5V_VBUS", "5 V 릴레이 전원", "USB에서 필터링된 5 V 전원(최대 약 305 mA)을 릴레이 코일에 공급"),
    ("2", "gnd", "GND", "GND", "GND", "공통 접지(GND)", "전원·제어 신호의 기준 귀환선"),
    ("3", "power", "+3V3", "+3V3", "NC", "3.3 V 센서 전원", "전원선 측정기(LISN)의 전류·온도 센서용 3.3 V 전원 (이더넷 측정기는 미연결)"),
    ("4", "gnd", "GND", "GND", "GND", "공통 접지(GND)", "전원·제어 신호의 기준 귀환선"),
    ("5", "relay", "RLY_1", "RLY_1", "RLY_1", "릴레이 1 제어", "LISN K1·K2 5/50 µH 모드 / ISN K5 데이터·실드 전환 1"),
    ("6", "relay", "RLY_2", "RLY_2", "RLY_2", "릴레이 2 제어", "LISN K3 공통모드(CM) 선택 / ISN K6 데이터·실드 전환 2"),
    ("7", "relay", "RLY_3", "RLY_3", "RLY_3", "릴레이 3 제어", "LISN K4 차동모드(DM) 선택 / ISN K1~K4 2쌍·4쌍 전환"),
    ("8", "relay", "RLY_5", "RLY_5", "NC", "릴레이 5 제어", "LISN LINE_MODE (K_LINE1·K_OUT1, 하이브리드 ↔ 단독선)"),
    ("9", "relay", "RLY_6", "RLY_6", "NC", "릴레이 6 제어", "LISN PM_SEL (K_PM1, +선 ↔ −선 단독 선택)"),
    ("10", "gnd", "GND", "GND", "GND", "아날로그 경계 접지", "리본에서 릴레이 가닥과 아날로그 가닥 사이의 접지선"),
    ("11", "adc", "ADC_V", "ADC_V", "NC", "전압 측정 신호", "LISN 입력 전압(최대 60 V 분압)을 제어 보드로 전달 (이더넷 측정기는 미연결)"),
    ("12", "adc", "ADC_I", "ADC_I", "NC", "전류 측정 신호", "LISN 부하 전류(최대 2.5 A 증폭기 출력)를 제어 보드로 전달 (이더넷 측정기는 미연결)"),
    ("13", "adc", "ADC_T1", "ADC_T1", "NC", "온도 센서 1 신호", "LISN 발열 감시용 온도 센서 1번 출력 (이더넷 측정기는 미연결)"),
    ("14", "adc", "ADC_T2", "ADC_T2", "NC", "온도 센서 2 신호", "LISN 발열 감시용 온도 센서 2번 출력 (이더넷 측정기는 미연결)"),
    ("15", "gnd", "GND", "GND", "GND", "아날로그 경계 접지", "리본에서 아날로그 가닥과 예비 릴레이 가닥 사이의 접지선"),
    ("16", "relay", "RLY_4", "RLY_4", "NC", "릴레이 4 제어", "예비 릴레이 출력. 전원선 측정기의 TP1에서 확인"),
)

BOARD_META_KO: dict[str, dict[str, str]] = {
    "ctrl_common": {
        "ko_name": "공통 USB 제어 보드 (CTRL_COMMON)",
        "short_name": "USB 제어 보드",
        "group": "제어·주 측정 보드",
        "role": "PC의 USB 연결을 받아 릴레이 7채널을 켜고 끄며, 전원선 측정기(LISN)의 전압·전류·온도를 읽는 보드입니다. 같은 기판 2장을 각각 LISN용(CTRL_1)과 이더넷 측정기용(CTRL_2)으로 사용합니다.",
    },
    "lisn_main": {
        "ko_name": "전원선 잡음 측정기 (LISN_MAIN)",
        "short_name": "전원선 측정기(LISN)",
        "group": "제어·주 측정 보드",
        "role": "직류 60 V / 2.5 A 전원선에 흐르는 고주파 잡음을 표준 임피던스(5 µH / 50 µH)로 안정화해 측정기로 내보내는 주 측정 보드입니다.",
    },
    "isn_t8": {
        "ko_name": "통합 이더넷 잡음 측정기 (ISN_T8)",
        "short_name": "이더넷 측정기(ISN_T8)",
        "group": "제어·주 측정 보드",
        "role": "이더넷(100 Mbps 2쌍 / 1 Gbps 4쌍)과 차폐 피복(실드)의 공통모드 잡음을 통신을 끊지 않고 측정하는 보드입니다.",
    },
    "bms_isn": {
        "ko_name": "2선 통신 잡음 측정기 (BMS_ISN)",
        "short_name": "2선 통신 측정기(BMS)",
        "group": "제어·주 측정 보드",
        "role": "배터리 관리 장치(BMS)에 쓰이는 CAN·RS-485 2선 차동 통신선의 공통모드 잡음을 측정하는 수동 보드입니다.",
    },
    "limiter2": {
        "ko_name": "외장 고주파 보호기 (Limiter2)",
        "short_name": "고주파 보호기",
        "group": "보조 측정 지그 (5종)",
        "role": "큰 과전압·서지가 측정기(스펙트럼 분석기)로 들어가는 것을 막아 주는 9 dB 감쇠 겸용 클램프 보호 지그입니다.",
    },
    "iec100_term": {
        "ko_name": "감쇠기·종단기·직류차단 복합 지그 (IEC100_Term)",
        "short_name": "감쇠·종단 복합 지그",
        "group": "보조 측정 지그 (5종)",
        "role": "20 dB 2 W 감쇠기 2개, 50 Ω / 100 Ω 표준 종단 부하, 250 V 직류 차단기(DC-Block)를 한 기판에 모은 시험 지그입니다.",
    },
    "lpad_150_50": {
        "ko_name": "150 Ω ↔ 50 Ω 임피던스 변환 지그 (150_50_LPad_x2)",
        "short_name": "150↔50 Ω 변환 지그",
        "group": "보조 측정 지그 (5종)",
        "role": "통신선 표준 임피던스(150 Ω)와 측정기 포트(50 Ω)를 정확히 맞춰 주는 최소손실 L-패드 2채널 지그입니다.",
    },
    "osl_starjig": {
        "ko_name": "교정·분배 복합 지그 (OSL_StarJig)",
        "short_name": "교정·분배 지그",
        "group": "보조 측정 지그 (5종)",
        "role": "개방·단락·부하(OSL) 교정용 바나나/RJ45 어댑터와 3포트 17.4 Ω 스타 분배기를 한 기판에 모은 교정 지그입니다.",
    },
    "coil_jig": {
        "ko_name": "공심 코일·부품 측정 지그 (CoilJig)",
        "short_name": "코일 측정 지그",
        "group": "보조 측정 지그 (5종)",
        "role": "2.5 µH 공심 코일이나 인덕터·저항 같은 개별 부품의 주파수 특성을 VNA로 재기 위한 2포트 거치 지그입니다.",
    },
}

CONNECTOR_META_KO: dict[tuple[str, str], dict[str, str]] = {
    ("ctrl_common", "J1"): {
        "title": "PC 연결용 USB-C 단자",
        "category": "USB-C 통신·전원",
        "caution": "CC1(A5)과 CC2(B5)는 각각 독립 5.1 kΩ 저항으로 접지에 연결되어 USB-C 양면·C-to-C 케이블을 모두 정상 인식합니다.",
    },
    ("ctrl_common", "J2"): {
        "title": "측정 보드 연결용 16핀 리본 커넥터 (J_CTRL)",
        "category": "보드 간 16핀 리본",
        "caution": "왼쪽(홀수 핀 쪽) 키 홈과 빨간 1번 선을 맞춰 1:1 직결 리본 케이블로 LISN(J_CTRL1) 또는 이더넷 측정기(J9)에 꽂습니다.",
    },
    ("ctrl_common", "J3"): {
        "title": "펌웨어 쓰기용 디버그 핀헤더 (SWD)",
        "category": "디버그·예비 헤더",
        "caution": "평소 전자파 측정 중에는 케이블을 빼 두고, ST-Link로 펌웨어를 넣을 때만 1번(+3.3V 사각 패드)을 확인해 연결합니다.",
    },
    ("ctrl_common", "J4"): {
        "title": "예비 확장 신호 핀헤더 (SPARE GPIO)",
        "category": "디버그·예비 헤더",
        "caution": "향후 확장용 예비 핀(PA4~PA7)입니다. 1번(+3.3V)과 2번(GND)이 바로 옆에 있으므로 단락에 주의합니다.",
    },
    ("lisn_main", "J_CTRL1"): {
        "title": "제어 보드 연결용 16핀 리본 커넥터 (J_CTRL)",
        "category": "보드 간 16핀 리본",
        "caution": "CTRL_1 보드의 J2와 1:1 직결 리본 케이블로 연결합니다. 키 홈은 항상 홀수 핀(1·3·5·7·9·11·13·15) 쪽입니다.",
    },
    ("lisn_main", "J1"): {
        "title": "전원공급기 입력 바나나 단자 (PSU)",
        "category": "전원 바나나·나사 단자",
        "caution": "전원공급기(최대 60 V / 2.5 A)를 연결합니다. 1번(사각 패드, 왼쪽)=양극(+), 2번(오른쪽)=음극(−)입니다. J2 나사 단자와 병렬 연결되어 있습니다.",
    },
    ("lisn_main", "J2"): {
        "title": "전원공급기 입력 나사 단자대 (PSU)",
        "category": "전원 바나나·나사 단자",
        "caution": "바나나 플러그 대신 전선을 직접 물릴 때 사용합니다. 1번(사각 패드)=양극(+), 2번=음극(−)이며 J1과 병렬입니다.",
    },
    ("lisn_main", "J3"): {
        "title": "시험 대상 기기(EUT) 출력 바나나 단자",
        "category": "전원 바나나·나사 단자",
        "caution": "측정할 제품(EUT)의 전원 입력을 연결합니다. 1번(사각 패드, 왼쪽)=양극(+), 2번(오른쪽)=음극(−)입니다. J4 나사 단자와 병렬입니다.",
    },
    ("lisn_main", "J4"): {
        "title": "시험 대상 기기(EUT) 출력 나사 단자대",
        "category": "전원 바나나·나사 단자",
        "caution": "시험 대상 기기 전선을 직접 물릴 때 사용합니다. 1번(사각 패드)=양극(+), 2번=음극(−)이며 J3과 병렬입니다.",
    },
    ("lisn_main", "J5"): {
        "title": "50 Ω 고주파 측정 출력 (SMA)",
        "category": "고주파 SMA 단자",
        "caution": "스펙트럼 분석기(또는 보호기 Limiter2)와 50 Ω 동축 케이블로 연결합니다. 중심 핀(1번)=RF 신호, 외곽(2번)=접지입니다.",
    },
    ("isn_t8", "J9"): {
        "title": "제어 보드 연결용 16핀 리본 커넥터 (J_CTRL)",
        "category": "보드 간 16핀 리본",
        "caution": "CTRL_2 보드의 J2와 1:1 직결 리본 케이블로 연결합니다. 기판 위에 반시계 90° 회전 배치되어 있으므로 1번 삼각 표시와 키 홈을 보고 꽂습니다.",
    },
    ("isn_t8", "J1"): {
        "title": "시험 대상 기기(EUT) 측 이더넷 잭 (RJ45)",
        "category": "이더넷 RJ45·단자대·실드",
        "caution": "표준 이더넷(TIA-568) 쌍 배치(1-2, 3-6, 4-5, 7-8)를 따릅니다. 금속 실드(SH)는 접지와 분리된 실드 측정 노드에 연결되어 있습니다.",
    },
    ("isn_t8", "J5"): {
        "title": "보조 장비(AE) 측 이더넷 잭 (RJ45)",
        "category": "이더넷 RJ45·단자대·실드",
        "caution": "링크 상대 장비(스위치·노트북 등)를 꽂습니다. 금속 실드(SH)는 기준 접지(GND)에 연결됩니다.",
    },
    ("isn_t8", "J2"): {
        "title": "시험 대상 기기(EUT) 1·2쌍 전선 단자대",
        "category": "이더넷 RJ45·단자대·실드",
        "caution": "기판 위쪽 변에 180° 회전 배치되어 있어, 기판 위에서 왼쪽→오른쪽 순서는 P1+, P1−, P2+, P2− (핀 번호는 4→3→2→1 역순)입니다.",
    },
    ("isn_t8", "J3"): {
        "title": "시험 대상 기기(EUT) 3·4쌍 전선 단자대",
        "category": "이더넷 RJ45·단자대·실드",
        "caution": "기판 위쪽 변에 180° 회전 배치되어 있어, 기판 위에서 왼쪽→오른쪽 순서는 P3+, P3−, P4+, P4− (핀 번호는 4→3→2→1 역순)입니다.",
    },
    ("isn_t8", "J4"): {
        "title": "시험 대상 기기(EUT) 케이블 실드 단자대",
        "category": "이더넷 RJ45·단자대·실드",
        "caution": "1번(사각 패드)=EUT 실드 측정 노드, 2번=기준 접지(GND)입니다. 180° 회전 배치로 1번이 오른쪽에 옵니다.",
    },
    ("isn_t8", "J6"): {
        "title": "보조 장비(AE) 1·2쌍 전선 단자대",
        "category": "이더넷 RJ45·단자대·실드",
        "caution": "기판 아래쪽 변 정방향 배치로 왼쪽부터 1번(P1+), 2번(P1−), 3번(P2+), 4번(P2−) 순서입니다.",
    },
    ("isn_t8", "J7"): {
        "title": "보조 장비(AE) 3·4쌍 전선 단자대",
        "category": "이더넷 RJ45·단자대·실드",
        "caution": "기판 아래쪽 변 정방향 배치로 왼쪽부터 1번(P3+), 2번(P3−), 3번(P4+), 4번(P4−) 순서입니다.",
    },
    ("isn_t8", "J8"): {
        "title": "보조 장비(AE) 실드 접지 단자대",
        "category": "이더넷 RJ45·단자대·실드",
        "caution": "1번과 2번 모두 기준 접지(GND)에 연결되어 케이블 실드나 접지선을 물릴 수 있습니다.",
    },
    ("isn_t8", "J10"): {
        "title": "50 Ω 고주파 측정 출력 (SMA)",
        "category": "고주파 SMA 단자",
        "caution": "스펙트럼 분석기와 50 Ω 동축 케이블로 연결합니다. 중심 핀(1번)=RF 측정 출력, 외곽(2번)=접지입니다.",
    },
    ("bms_isn", "J1"): {
        "title": "시험 대상 기기(EUT) 2선 통신 단자대",
        "category": "2선 CAN/RS-485 단자대",
        "caution": "기판 왼쪽 변: 위쪽 1번(사각 패드)=CAN_H / A (+선), 아래쪽 2번=CAN_L / B (−선)입니다.",
    },
    ("bms_isn", "J2"): {
        "title": "보조 장비(AE) 2선 통신 단자대",
        "category": "2선 CAN/RS-485 단자대",
        "caution": "주의: 기판 오른쪽 변에 180° 회전 배치되어 있습니다! 기판 위쪽(2번)=CAN_H / A, 아래쪽(1번 사각 패드)=CAN_L / B로 J1과 위아래 높이가 일치합니다.",
    },
    ("bms_isn", "J3"): {
        "title": "50 Ω 고주파 측정 출력 (SMA)",
        "category": "고주파 SMA 단자",
        "caution": "스펙트럼 분석기와 50 Ω 동축 케이블로 연결합니다. 중심 핀(1번)=RF 출력, 외곽(2번)=접지입니다.",
    },
}


def normalize_net(name: str) -> str:
    """Normalize KiCad net name for cross-board and schematic-to-PCB comparisons."""
    if not name:
        return "NC"
    s = name.strip()
    if not s or s.lower().startswith("unconnected-"):
        return "NC"
    if pp.is_gnd_net(s):
        return "GND"
    return s.lstrip("/")


# ---------------------------------------------------------------------------
# Zero-dependency stdlib YAML 1.2 subset parser (for tools/wiring.yaml)
# ---------------------------------------------------------------------------

def _strip_yaml_comment(line: str) -> str:
    in_s = False
    in_d = False
    esc = False
    for i, ch in enumerate(line):
        if esc:
            esc = False
            continue
        if in_d and ch == "\\":
            esc = True
            continue
        if ch == "'" and not in_d:
            in_s = not in_s
        elif ch == '"' and not in_s:
            in_d = not in_d
        elif ch == "#" and not in_s and not in_d:
            if i == 0 or line[i - 1] in (" ", "\t"):
                return line[:i].rstrip()
    return line.rstrip()


def _split_yaml_top(text: str, sep: str = ",") -> list[str]:
    parts: list[str] = []
    buf: list[str] = []
    depth = 0
    in_s = False
    in_d = False
    esc = False
    for ch in text:
        if esc:
            buf.append(ch)
            esc = False
            continue
        if in_d and ch == "\\":
            buf.append(ch)
            esc = True
            continue
        if ch == "'" and not in_d:
            in_s = not in_s
            buf.append(ch)
        elif ch == '"' and not in_s:
            in_d = not in_d
            buf.append(ch)
        elif not in_s and not in_d:
            if ch in "[{":
                depth += 1
                buf.append(ch)
            elif ch in "]}":
                depth -= 1
                buf.append(ch)
            elif ch == sep and depth == 0:
                parts.append("".join(buf).strip())
                buf = []
            else:
                buf.append(ch)
        else:
            buf.append(ch)
    tail = "".join(buf).strip()
    if tail:
        parts.append(tail)
    return parts


def _find_yaml_colon(text: str) -> int:
    in_s = False
    in_d = False
    esc = False
    depth = 0
    for i, ch in enumerate(text):
        if esc:
            esc = False
            continue
        if in_d and ch == "\\":
            esc = True
            continue
        if ch == "'" and not in_d:
            in_s = not in_s
        elif ch == '"' and not in_s:
            in_d = not in_d
        elif not in_s and not in_d:
            if ch in "[{":
                depth += 1
            elif ch in "]}":
                depth -= 1
            elif ch == ":" and depth == 0:
                if i + 1 == len(text) or text[i + 1] in (" ", "\t"):
                    return i
    return -1


def _parse_yaml_scalar(raw: str) -> Any:
    s = raw.strip()
    if not s:
        return None
    if s.startswith('"') and s.endswith('"') and len(s) >= 2:
        return json.loads(s)
    if s.startswith("'") and s.endswith("'") and len(s) >= 2:
        return s[1:-1].replace("''", "'")
    if s.startswith("[") and s.endswith("]"):
        inner = s[1:-1].strip()
        if not inner:
            return []
        return [_parse_yaml_scalar(p) for p in _split_yaml_top(inner, ",")]
    if s.startswith("{") and s.endswith("}"):
        inner = s[1:-1].strip()
        if not inner:
            return {}
        out: dict[str, Any] = {}
        for item in _split_yaml_top(inner, ","):
            ci = _find_yaml_colon(item)
            if ci < 0:
                raise ValueError(f"Invalid flow mapping entry: {item!r}")
            k = str(_parse_yaml_scalar(item[:ci]))
            if k in out:
                raise ValueError(f"Duplicate YAML key: {k}")
            out[k] = _parse_yaml_scalar(item[ci + 1 :])
        return out
    low = s.lower()
    if low in ("null", "~"):
        return None
    if low == "true":
        return True
    if low == "false":
        return False
    if re.match(r"^[+-]?\d+$", s):
        return int(s)
    if re.match(r"^[+-]?(?:\d+\.\d*|\.\d+)(?:[eE][+-]?\d+)?$", s):
        return float(s)
    return s


def parse_yaml_text(text: str) -> Any:
    """Parse a clean YAML 1.2 document using Python stdlib only."""
    lines: list[tuple[int, str]] = []
    for raw in text.splitlines():
        cleaned = _strip_yaml_comment(raw)
        if not cleaned.strip():
            continue
        indent = len(cleaned) - len(cleaned.lstrip(" "))
        lines.append((indent, cleaned[indent:]))

    if not lines:
        return {}

    def parse_block(idx: int, min_indent: int) -> tuple[Any, int]:
        if idx >= len(lines):
            return None, idx
        cur_indent, cur_text = lines[idx]
        if cur_indent < min_indent:
            return None, idx
        if cur_text == "-" or cur_text.startswith("- "):
            return parse_seq(idx, cur_indent)
        return parse_map(idx, cur_indent)

    def parse_seq(idx: int, seq_indent: int) -> tuple[list[Any], int]:
        out: list[Any] = []
        n = len(lines)
        while idx < n:
            ind, txt = lines[idx]
            if ind < seq_indent:
                break
            if ind != seq_indent or not (txt == "-" or txt.startswith("- ")):
                break
            rest = txt[2:].lstrip(" ") if txt.startswith("- ") else ""
            item_indent = ind + 2
            if not rest:
                idx += 1
                if idx < n and lines[idx][0] > seq_indent:
                    val, idx = parse_block(idx, lines[idx][0])
                else:
                    val = None
                out.append(val)
                continue
            # Nested inline sequence marker: "- - ..."
            if rest == "-" or rest.startswith("- "):
                # Synthesize virtual sub-line at item_indent
                sub_ind = ind + (len(txt) - len(rest))
                lines[idx] = (sub_ind, rest)
                val, idx = parse_seq(idx, sub_ind)
                out.append(val)
                continue
            ci = _find_yaml_colon(rest)
            if ci >= 0 and not rest.startswith(("[", "{", '"', "'")):
                # Block mapping starting inline after "- "
                k = str(_parse_yaml_scalar(rest[:ci]))
                v_str = rest[ci + 1 :].strip()
                m: dict[str, Any] = {}
                idx += 1
                if v_str:
                    m[k] = _parse_yaml_scalar(v_str)
                else:
                    if idx < n and lines[idx][0] > item_indent:
                        m[k], idx = parse_block(idx, lines[idx][0])
                    else:
                        m[k] = None
                # Consume continuation keys at item_indent
                if idx < n and lines[idx][0] == item_indent and not (lines[idx][1] == "-" or lines[idx][1].startswith("- ")):
                    more, idx = parse_map(idx, item_indent)
                    if k in more:
                        raise ValueError(f"Duplicate YAML key: {k}")
                    m.update(more)
                out.append(m)
                continue
            out.append(_parse_yaml_scalar(rest))
            idx += 1
        return out, idx

    def parse_map(idx: int, map_indent: int) -> tuple[dict[str, Any], int]:
        out: dict[str, Any] = {}
        n = len(lines)
        while idx < n:
            ind, txt = lines[idx]
            if ind < map_indent:
                break
            if ind != map_indent:
                break
            if txt == "-" or txt.startswith("- "):
                break
            ci = _find_yaml_colon(txt)
            if ci < 0:
                raise ValueError(f"Expected 'key: value' at line: {txt!r}")
            k = str(_parse_yaml_scalar(txt[:ci]))
            if k in out:
                raise ValueError(f"Duplicate YAML key: {k}")
            v_str = txt[ci + 1 :].strip()
            idx += 1
            if v_str:
                out[k] = _parse_yaml_scalar(v_str)
            else:
                if idx < n and lines[idx][0] > map_indent:
                    out[k], idx = parse_block(idx, lines[idx][0])
                elif idx < n and lines[idx][0] == map_indent and (lines[idx][1] == "-" or lines[idx][1].startswith("- ")):
                    out[k], idx = parse_seq(idx, map_indent)
                else:
                    out[k] = None
        return out, idx

    val, end = parse_block(0, 0)
    if end != len(lines):
        raise ValueError(f"Unexpected YAML structure near {lines[end][1]!r}")
    return val


def load_wiring_yaml(path: Path | None = None) -> dict[str, Any]:
    """Load and parse tools/wiring.yaml with zero external dependencies."""
    p = Path(path) if path else DEFAULT_WIRING_YAML
    raw = p.read_text(encoding="utf-8-sig")
    data = parse_yaml_text(raw)
    if not isinstance(data, dict):
        raise ValueError(f"wiring.yaml root must be a mapping: {p}")
    cables = data.get("cables")
    if not isinstance(cables, list) or not cables:
        raise ValueError("wiring.yaml 'cables' must be a non-empty list")
    cable_ids: set[str] = set()
    checked_cables = 0
    for cable in cables:
        if not isinstance(cable, dict) or not isinstance(cable.get("id"), str) or not cable["id"]:
            raise ValueError("Each wiring.yaml cable needs a cable ID")
        cid = cable["id"]
        if cid in cable_ids:
            raise ValueError(f"Duplicate wiring.yaml cable ID: {cid}")
        cable_ids.add(cid)
        ends = [cable.get(side) for side in ("from", "to")]
        if any(not isinstance(end, dict) for end in ends):
            raise ValueError(f"{cid}: from and to must define cable endpoints")
        members = cable.get("members", [])
        if members:
            if not isinstance(members, list) or cable.get("pins") or cable.get("segments"):
                raise ValueError(f"{cid}: a cable set must refer to its member cables")
            continue
        legs = wiring_legs(cable)
        if not isinstance(legs, list) or not legs:
            raise ValueError(f"{cid}: segments must be a nonempty list")
        for leg in legs:
            pins = leg.get("pins", [])
            if not isinstance(pins, list):
                raise ValueError(f"{cid}: pins must be a list")
            if cable.get("status") == "ready" and not pins:
                raise ValueError(f"{cid}: assembly drawing has no pins")
            if pins:
                checked_cables += 1
            for side in ("from", "to"):
                endpoint = leg.get(side, cable[side])
                device = data["bench"]["devices"].get(endpoint.get("device"))
                if device is None or endpoint.get("board") != device.get("board_id"):
                    raise ValueError(f"{cid}: {side} connection and bench device do not name the same board")
    assemblies = {c["id"] for c in cables if not c.get("members")}
    for cable in cables:
        members = cable.get("members", [])
        if len(members) != len(set(members)) or not set(members) <= assemblies:
            raise ValueError(f"{cable['id']}: unknown or repeated member cable")
    if not checked_cables:
        raise ValueError("wiring.yaml has no cable pin definitions to verify")
    return data


def wiring_legs(cable: dict[str, Any]) -> list[dict[str, Any]]:
    """Return the physical lengths of cable in a drawing."""
    return cable.get("segments", [cable])


def _pin_sort_key(pin: str) -> tuple[int, int, str]:
    p = str(pin).strip()
    if p.isdigit():
        return (0, int(p), p)
    m = re.match(r"^([A-Za-z]+)(\d+)$", p)
    if m:
        return (1, int(m.group(2)), m.group(1))
    if p.upper() in ("SH", "SHIELD", "S", "MP"):
        return (3, 0, p)
    return (2, 0, p)


def _classify_signal(net_norm: str, pin: str = "") -> tuple[str, str, str]:
    """Return (category_key, ko_badge, symbol) for signal color+symbol+text coding."""
    u = net_norm.upper()
    if u == "NC":
        return ("nc", "미연결(NC)", "○")
    if u == "GND":
        return ("gnd", "접지(GND)", "⏚")
    if any(k in u for k in ("+5V", "+3V3", "VBUS", "SUP_POS", "SUP_NEG", "EUT_POS", "EUT_NEG")):
        return ("power", "전원", "⚡")
    if u.startswith("RLY_"):
        return ("relay", "릴레이 제어", "⇄")
    if u.startswith("ADC_"):
        return ("adc", "센서 측정", "∿")
    if "SHIELD" in u or u.startswith("SH_") or u.endswith("_SH") or pin.upper() == "SH":
        return ("shield", "실드(차폐)", "⛨")
    if "USB_" in u:
        return ("usb", "USB 통신", "⇅")
    if any(k in u for k in ("SWDIO", "SWCLK", "SPARE_")):
        return ("debug", "디버그·예비", "⌘")
    if any(k in u for k in ("_P1", "_P2", "_P3", "_P4", "RJ45_CM")):
        return ("eth", "이더넷 쌍", "═")
    if any(k in u for k in ("EUT_H", "EUT_L", "AE_H", "AE_L")):
        return ("bus", "2선 통신", "═")
    return ("rf", "고주파(RF)", "◈")


def _describe_pin_ko(board_id: str, ref: str, pin: str, net_norm: str, kind: str) -> str:
    """Plain Korean single-line description for a connector pin."""
    if net_norm == "NC":
        return "연결하지 않음 (빈 핀)"
    if net_norm == "GND":
        if kind == "sma":
            return "동축 커넥터 외곽 실드 접지 (기준 접지)"
        return "기준 접지 (GND)"
    if kind == "idc_2x8":
        for sp in JCTRL_SPEC:
            if sp[0] == pin:
                return sp[6]
    u = net_norm.upper()
    lookup = {
        "VBUS_RAW": "USB-C 5 V 전원 입력 (입구 필터 전단)",
        "USB_CC1": "USB-C 방향·전원 감지선 1 (독립 5.1 kΩ 풀다운)",
        "USB_CC2": "USB-C 방향·전원 감지선 2 (독립 5.1 kΩ 풀다운)",
        "USB_DP_CON": "USB 2.0 데이터 양극선 (D+)",
        "USB_DM_CON": "USB 2.0 데이터 음극선 (D−)",
        "USB_SHIELD": "USB-C 금속 쉘 차폐 (RC 필터 경유 접지)",
        "+3V3": "제어 보드 3.3 V 로직 전원",
        "SWDIO": "STM32 펌웨어 디버그 데이터선 (SWDIO)",
        "SWCLK": "STM32 펌웨어 디버그 클럭선 (SWCLK)",
        "SUP_POS": "전원공급기 양극 입력 (+, 최대 60 V / 2.5 A)",
        "SUP_NEG": "전원공급기 음극 입력 (−, 단일점 기준 접지 결합)",
        "EUT_POS": "시험 대상 기기(EUT) 양극 출력 (+, 측정 탭 포함)",
        "EUT_NEG": "시험 대상 기기(EUT) 음극 출력 (−, 측정 탭 포함)",
        "RF_OUT": "50 Ω 고주파 측정 출력 (스펙트럼 분석기 연결)",
        "RF_IN": "50 Ω 고주파 입력 (측정 대상 신호 진입)",
        "SMA_OUT": "50 Ω 공통모드·실드 측정 출력 (스펙트럼 분석기 연결)",
        "SH_EUT": "시험 대상 기기 측 케이블 실드 (접지와 분리된 실드 측정선)",
        "EUT_H": "시험 대상 기기 2선 통신 양극선 (CAN_H / RS-485 A)",
        "EUT_L": "시험 대상 기기 2선 통신 음극선 (CAN_L / RS-485 B)",
        "AE_H": "보조 장비 2선 통신 양극선 (CAN_H / RS-485 A)",
        "AE_L": "보조 장비 2선 통신 음극선 (CAN_L / RS-485 B)",
        "ATT1_IN": "20 dB 2 W 감쇠기 A채널 입력",
        "ATT1_OUT": "20 dB 2 W 감쇠기 A채널 출력",
        "ATT2_IN": "20 dB 2 W 감쇠기 B채널 입력",
        "ATT2_OUT": "20 dB 2 W 감쇠기 B채널 출력",
        "LOAD_50R": "50 Ω 4 W 표준 종단 부하 포트",
        "TERM_100R": "100 Ω 2 W 표준 종단 부하 포트 (IEC 통신선 기준)",
        "AUX_100R": "보조 100 Ω 점퍼 단자",
        "DCBLK_IN": "250 V 직류 차단기(DC-Block) 입력 포트",
        "DCBLK_OUT": "250 V 직류 차단기(DC-Block) 출력 포트",
        "A_150": "채널 A 150 Ω 측 포트 (통신선·지그 연결)",
        "A_50": "채널 A 50 Ω 측 포트 (측정기 연결)",
        "B_150": "채널 B 150 Ω 측 포트 (통신선·지그 연결)",
        "B_50": "채널 B 50 Ω 측 포트 (측정기 연결)",
        "BAN_SIG": "바나나 단자 교정 신호선 (개방·단락·50/150 Ω 선택)",
        "CAL_50_NODE": "50 Ω 교정 부하 연결 점퍼 노드",
        "CAL_150_NODE": "150 Ω 교정 부하 연결 점퍼 노드",
        "AUX_150_BUS": "보조 75 Ω (150 Ω×2 병렬) 교정 단자",
        "RJ45_CM": "RJ45 8선 일괄 단락 공통모드 교정 노드",
        "RJ45_SH": "RJ45 실드 핀 (점퍼로 접지 연결 가능)",
        "SMA_150_LOAD": "150 Ω 표준 종단 교정 포트",
        "STAR_P1": "3포트 스타 분배기 합산 포트 (포트 1)",
        "STAR_P2": "3포트 스타 분배기 분기 포트 A (포트 2)",
        "STAR_P3": "3포트 스타 분배기 분기 포트 B (포트 3)",
        "DUT_P1": "측정 대상 부품(코일 등) 포트 1 연결 패드",
        "DUT_P2": "측정 대상 부품(코일 등) 포트 2 연결 패드",
    }
    if u in lookup:
        return lookup[u]
    if u.startswith("SPARE_PA"):
        return f"예비 확장 핀 ({u.replace('SPARE_', '')})"
    m_eth = re.match(r"^(EUT|AE)_(RJ|TB)_P(\d)([+-])$", u)
    if m_eth:
        side = "시험 대상 기기(EUT)" if m_eth.group(1) == "EUT" else "보조 장비(AE)"
        conn = "RJ45 잭" if m_eth.group(2) == "RJ" else "전선 단자대"
        pair = m_eth.group(3)
        pol = "+" if m_eth.group(4) == "+" else "−"
        return f"{side} {conn} 이더넷 {pair}번 쌍 ({pol}선)"
    return f"회로 신호선 ({net_norm})"


def _classify_connector_kind(fp_name: str, value: str, mpn: str, pin_count: int) -> str:
    low = f"{fp_name} {value} {mpn}".lower()
    if "idc-header_2x08" in low or "61201621621" in low:
        return "idc_2x8"
    if "usb4105" in low or "usb_c" in low:
        return "usb_c"
    if "rjhse5380" in low or "rj45" in low:
        return "rj45"
    if "142-0701-851" in low or "sma" in low:
        return "sma"
    if "1581-02" in low or "banana" in low:
        return "banana_2p"
    if "1729128" in low or "1984633" in low or "tb_phoenix" in low or "terminal" in low:
        return "screw_tb"
    if "coiljig_dut_cradle" in low or "cradle" in low:
        return "coil_cradle"
    if "pinheader" in low or "61300" in low:
        return "pin_header"
    return f"generic_{pin_count}p"


def _detect_key_notch_side(fp_node: list[Any], kind: str) -> str:
    """Detect connector key-notch / polarization side directly from footprint geometry."""
    if kind == "idc_2x8":
        # Verify shroud notch in F.SilkS / F.Fab lines:
        # KiCad IDC-Header_2x08_P2.54mm_Vertical has odd pins at x=0, even pins at x=2.54,
        # outer wall at x=-3.29..+5.83, and key cutout on -x wall (segments bridging x=-3.29 to x=-1.98).
        neg_x_notch_segs = 0
        pos_x_notch_segs = 0
        pin1_tri_neg_x = False
        for ch in fp_node[1:]:
            if not (isinstance(ch, list) and ch and ch[0] == "fp_line"):
                continue
            lyr = pp.sx_atom(ch, "layer")
            if lyr not in ("F.SilkS", "F.Fab"):
                continue
            st = pp.sx_child(ch, "start")
            en = pp.sx_child(ch, "end")
            if not st or not en or len(st) < 3 or len(en) < 3:
                continue
            x1, y1 = float(st[1]), float(st[2])
            x2, y2 = float(en[1]), float(en[2])
            # Horizontal wall-cutout segments near mid-length (y between 4 and 14 mm)
            if abs(y1 - y2) < 0.05 and 4.0 <= y1 <= 14.0:
                if min(x1, x2) < -2.5 and max(x1, x2) < -1.0:
                    neg_x_notch_segs += 1
                elif min(x1, x2) > 3.5 and max(x1, x2) > 5.0:
                    pos_x_notch_segs += 1
            # Pin 1 triangle on -x side near y=0
            if lyr == "F.SilkS" and x1 < -3.4 and x2 < -3.4 and abs(y1) <= 1.0 and abs(y2) <= 1.0:
                pin1_tri_neg_x = True
        if neg_x_notch_segs >= 2 and pos_x_notch_segs == 0:
            return "left_odd_x_neg"
        if pos_x_notch_segs >= 2 and neg_x_notch_segs == 0:
            return "right_even_x_pos"
        if pin1_tri_neg_x:
            return "pin1_tri_only_no_shroud_notch"
        return "unknown"
    if kind == "usb_c":
        return "reversible_symmetric"
    if kind == "rj45":
        return "latch_top_tab"
    if kind == "sma":
        return "coax_center_pin1"
    if kind in ("screw_tb", "banana_2p", "pin_header"):
        return "pin1_square_pad"
    return "symmetric"


def _local_to_board_xy(px: float, py: float, fx: float, fy: float, frot_deg: float) -> tuple[float, float]:
    """Convert footprint-local (px, py) to KiCad board-frame (bx, by) (Y-down, CCW-positive)."""
    rad = math.radians(-frot_deg)
    c = math.cos(rad)
    s = math.sin(rad)
    bx = fx + px * c - py * s
    by = fy + px * s + py * c
    return round(bx, 3), round(by, 3)


def _describe_board_pos_ko(bx: float, by: float, bbox: tuple[float, float, float, float]) -> str:
    minx, miny, maxx, maxy = bbox
    w = max(maxx - minx, 1.0)
    h = max(maxy - miny, 1.0)
    rx = (bx - minx) / w
    ry = (by - miny) / h
    hx = "왼쪽" if rx < 0.33 else ("오른쪽" if rx > 0.67 else "가운데")
    vy = "위쪽" if ry < 0.33 else ("아래쪽" if ry > 0.67 else "중앙")
    if hx == "가운데" and vy == "중앙":
        return "기판 정중앙"
    return f"기판 {hx} {vy}"


def _default_connector_title_ko(board_id: str, ref: str, value: str, kind: str, pins: list[dict[str, Any]]) -> dict[str, str]:
    key = (board_id, ref)
    if key in CONNECTOR_META_KO:
        return CONNECTOR_META_KO[key]
    v_up = value.upper()
    if kind == "sma":
        sig = next((p["net_norm"] for p in pins if p["pin"] == "1"), "")
        return {
            "title": f"{value} 고주파 단자 (SMA)",
            "category": "고주파 SMA 단자",
            "caution": f"50 Ω 동축 단자입니다. 중심 핀(1번)={sig}, 외곽(2번)=기준 접지(GND)입니다.",
        }
    if kind == "rj45":
        return {
            "title": f"{value} 이더넷 교정 잭 (RJ45)",
            "category": "이더넷 RJ45·단자대·실드",
            "caution": "교정용으로 1~8번 핀이 모두 하나의 공통모드 노드에 묶여 있으며, 실드(SH)는 별도 점퍼(J5)로 접지 연결을 선택합니다.",
        }
    if kind == "banana_2p":
        return {
            "title": f"{value} 바나나 교정 단자",
            "category": "전원 바나나·나사 단자",
            "caution": "1번=신호(BAN_SIG), 2번=접지(GND)입니다. 점퍼(J8~J10)로 개방·단락·50 Ω·150 Ω 교정 상태를 바꿉니다.",
        }
    if kind == "coil_cradle":
        return {
            "title": "공심 코일·부품 거치 패드 (DUT Cradle)",
            "category": "부품 거치 단자",
            "caution": "1·3번은 포트 1(왼쪽), 2·4번은 포트 2(오른쪽), 5·6번은 접지(GND) 기준 패드입니다.",
        }
    if kind == "pin_header":
        return {
            "title": f"{value} 점퍼·보조 핀헤더",
            "category": "디버그·예비 헤더",
            "caution": f"2.54 mm 피치 핀헤더입니다. 1번 사각 패드 기준으로 방향을 확인합니다." + (" (교정 선택 점퍼)" if "JMP" in v_up else ""),
        }
    return {
        "title": f"{value or ref} 커넥터",
        "category": "기타 커넥터",
        "caution": "1번 패드 위치를 확인한 뒤 연결합니다.",
    }


def parse_net_xml_connectors(net_xml_path: Path) -> dict[str, dict[str, str]]:
    """Extract {ref: {pin: raw_net_name}} for all J* connectors from KiCad .net.xml."""
    root = ET.parse(net_xml_path).getroot()
    j_nets: dict[str, dict[str, str]] = {}
    for net in root.findall(".//nets/net"):
        nname = net.attrib.get("name", "")
        for node in net.findall("node"):
            ref = node.attrib.get("ref", "")
            pin = node.attrib.get("pin", "")
            if ref.startswith("J") and pin:
                j_nets.setdefault(ref, {})[pin] = nname
    return j_nets


def extract_board_connectors(
    pcb_path: Path,
    board_id: str,
    profile: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Extract all J* connectors, pad coordinates, key-notch side, and .net.xml parity from one board."""
    raw_bytes = pcb_path.read_bytes()
    sha256 = hashlib.sha256(raw_bytes).hexdigest()
    raw_text = raw_bytes.decode("utf-8-sig")
    tree = pp.parse_sexpr(raw_text)

    net_id_map: dict[str, str] = {}
    for item in tree[1:]:
        if isinstance(item, list) and item and item[0] == "net" and len(item) >= 3:
            net_id_map[str(item[1])] = str(item[2])

    bbox, _area = pp._extract_outline(tree)
    minx, miny, maxx, maxy = bbox
    width_mm = round(maxx - minx, 2)
    height_mm = round(maxy - miny, 2)

    connectors: list[dict[str, Any]] = []
    for item in tree[1:]:
        if not (isinstance(item, list) and item and item[0] == "footprint"):
            continue
        fp_name = str(item[1])
        ref = ""
        val = ""
        mpn = ""
        for prop in pp.sx_children(item, "property"):
            if len(prop) >= 3:
                k = str(prop[1])
                v = str(prop[2])
                if k == "Reference":
                    ref = v
                elif k == "Value":
                    val = v
                elif k in ("MPN", "mpn", "Part", "Mfr_PN") and v:
                    mpn = v
        if not ref.startswith("J"):
            continue

        at_node = pp.sx_child(item, "at")
        fx = float(at_node[1]) if at_node and len(at_node) >= 3 else 0.0
        fy = float(at_node[2]) if at_node and len(at_node) >= 3 else 0.0
        frot = float(at_node[3]) if at_node and len(at_node) >= 4 else 0.0
        layer = str(pp.sx_atom(item, "layer", "F.Cu"))

        raw_pads: list[dict[str, Any]] = []
        mounting_holes: list[dict[str, Any]] = []
        pin_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)

        for pd in pp.sx_children(item, "pad"):
            if len(pd) < 4:
                continue
            pnum = str(pd[1])
            ptech = str(pd[2])
            pshape = str(pd[3])
            pat = pp.sx_child(pd, "at")
            if not pat or len(pat) < 3:
                continue
            px, py = float(pat[1]), float(pat[2])
            bx, by = _local_to_board_xy(px, py, fx, fy, frot)
            size_node = pp.sx_child(pd, "size")
            sw = float(size_node[1]) if size_node and len(size_node) >= 3 else 1.0
            sh = float(size_node[2]) if size_node and len(size_node) >= 3 else 1.0
            drill_val = 0.0
            dn = pp.sx_child(pd, "drill")
            if dn and len(dn) >= 2:
                nums = []
                for tok in dn[1:]:
                    if isinstance(tok, str):
                        try:
                            nums.append(float(tok))
                        except ValueError:
                            pass
                if nums:
                    drill_val = max(nums)

            if ptech == "np_thru_hole" or not pnum:
                mounting_holes.append({
                    "local_xy": [round(px, 3), round(py, 3)],
                    "board_xy": [bx, by],
                    "drill": round(drill_val, 3),
                })
                continue

            net_raw = pp._resolve_net_name(pd, net_id_map)
            net_norm = normalize_net(net_raw)
            pad_entry = {
                "pin": pnum,
                "tech": ptech,
                "shape": pshape,
                "is_pin1_square": (pnum == "1" and pshape in ("rect", "roundrect")),
                "local_xy": [round(px, 3), round(py, 3)],
                "board_xy": [bx, by],
                "size": [round(sw, 3), round(sh, 3)],
                "drill": round(drill_val, 3),
                "net": net_raw,
                "net_norm": net_norm,
            }
            raw_pads.append(pad_entry)
            pin_groups[pnum].append(pad_entry)

        kind = _classify_connector_kind(fp_name, val, mpn, len(pin_groups))
        key_notch_side = _detect_key_notch_side(item, kind)

        pins_summary: list[dict[str, Any]] = []
        for pnum in sorted(pin_groups.keys(), key=_pin_sort_key):
            plist = pin_groups[pnum]
            # Verify all pads sharing the same pin number share the same normalized net
            nets_set = sorted({p["net_norm"] for p in plist})
            first = plist[0]
            avg_lx = round(sum(p["local_xy"][0] for p in plist) / len(plist), 3)
            avg_ly = round(sum(p["local_xy"][1] for p in plist) / len(plist), 3)
            avg_bx = round(sum(p["board_xy"][0] for p in plist) / len(plist), 3)
            avg_by = round(sum(p["board_xy"][1] for p in plist) / len(plist), 3)
            cat_key, cat_ko, cat_sym = _classify_signal(first["net_norm"], pnum)
            pins_summary.append({
                "pin": pnum,
                "net": first["net"],
                "net_norm": first["net_norm"],
                "net_conflict": len(nets_set) > 1,
                "shape": first["shape"],
                "is_pin1_square": first["is_pin1_square"],
                "tech": first["tech"],
                "local_xy": [avg_lx, avg_ly],
                "board_xy": [avg_bx, avg_by],
                "pad_count": len(plist),
                "signal_class": cat_key,
                "signal_label_ko": cat_ko,
                "signal_symbol": cat_sym,
                "desc_ko": _describe_pin_ko(board_id, ref, pnum, first["net_norm"], kind),
            })

        # Compute centroid of connector on board
        if raw_pads:
            cx = round(sum(p["board_xy"][0] for p in raw_pads) / len(raw_pads), 2)
            cy = round(sum(p["board_xy"][1] for p in raw_pads) / len(raw_pads), 2)
        else:
            cx, cy = round(fx, 2), round(fy, 2)

        cmeta = _default_connector_title_ko(board_id, ref, val, kind, pins_summary)
        connectors.append({
            "ref": ref,
            "value": val,
            "mpn": mpn or (val if re.match(r"^[0-9A-Z-]+$", val) else ""),
            "footprint": fp_name,
            "kind": kind,
            "layer": layer,
            "at": {"x": round(fx, 3), "y": round(fy, 3), "rot": round(frot, 2)},
            "centroid_board": [cx, cy],
            "board_pos_ko": _describe_board_pos_ko(cx, cy, bbox),
            "key_notch_side": key_notch_side,
            "title_ko": cmeta["title"],
            "category_ko": cmeta["category"],
            "caution_ko": cmeta["caution"],
            "pin_count": len(pins_summary),
            "pad_count": len(raw_pads),
            "pins": pins_summary,
            "pads": raw_pads,
            "mounting_holes": mounting_holes,
        })

    connectors.sort(key=lambda c: _pin_sort_key(c["ref"].lstrip("J_") or c["ref"]))

    # Schematic .net.xml parity check (when .net.xml exists)
    net_xml_path = pcb_path.with_suffix(".net.xml")
    parity: dict[str, Any] = {
        "board_id": board_id,
        "net_xml_exists": net_xml_path.exists(),
        "net_xml_path": str(net_xml_path.relative_to(_REPO_ROOT)).replace("\\", "/")
        if net_xml_path.exists() and net_xml_path.is_relative_to(_REPO_ROOT)
        else (str(net_xml_path) if net_xml_path.exists() else None),
        "connectors_checked": len(connectors),
        "pins_checked": sum(c["pin_count"] for c in connectors),
        "mismatches": [],
        "status": "PASS",
        "mode": "PARITY_VERIFIED" if net_xml_path.exists() else "PCB_ONLY",
    }

    # Check internal multi-pad pin conflicts even when .net.xml is absent
    for c in connectors:
        for p in c["pins"]:
            if p["net_conflict"]:
                parity["mismatches"].append(
                    f"{board_id} {c['ref']}.{p['pin']}: same pin has conflicting nets across pads"
                )

    if net_xml_path.exists():
        xml_j = parse_net_xml_connectors(net_xml_path)
        pcb_j = {c["ref"]: {p["pin"]: p["net"] for p in c["pins"]} for c in connectors}
        for ref in sorted(set(pcb_j) | set(xml_j)):
            if ref not in pcb_j:
                parity["mismatches"].append(f"{board_id} {ref}: present in .net.xml but missing in .kicad_pcb")
                continue
            if ref not in xml_j:
                parity["mismatches"].append(f"{board_id} {ref}: present in .kicad_pcb but missing in .net.xml")
                continue
            pmap = pcb_j[ref]
            xmap = xml_j[ref]
            for pin in sorted(set(pmap) | set(xmap), key=_pin_sort_key):
                p_raw = pmap.get(pin)
                x_raw = xmap.get(pin)
                if p_raw is None:
                    parity["mismatches"].append(f"{board_id} {ref}.{pin}: missing in .kicad_pcb (net.xml={x_raw!r})")
                elif x_raw is None:
                    parity["mismatches"].append(f"{board_id} {ref}.{pin}: missing in .net.xml (kicad_pcb={p_raw!r})")
                elif normalize_net(p_raw) != normalize_net(x_raw):
                    parity["mismatches"].append(
                        f"{board_id} {ref}.{pin}: PCB={p_raw!r} ({normalize_net(p_raw)}) != SCH={x_raw!r} ({normalize_net(x_raw)})"
                    )

    if parity["mismatches"]:
        parity["status"] = "FAIL"

    bmeta = BOARD_META_KO.get(board_id, {})
    rel_pcb = (
        str(pcb_path.relative_to(_REPO_ROOT)).replace("\\", "/")
        if pcb_path.is_relative_to(_REPO_ROOT)
        else str(pcb_path)
    )
    return {
        "board_id": board_id,
        "title": profile.get("title", board_id) if profile else board_id,
        "ko_name": bmeta.get("ko_name", board_id),
        "short_name": bmeta.get("short_name", board_id),
        "group_ko": bmeta.get("group", "기판"),
        "role_ko": bmeta.get("role", ""),
        "pcb_path": rel_pcb,
        "pcb_sha256": sha256[:12],
        "size_mm": [width_mm, height_mm],
        "bbox_mm": [round(minx, 2), round(miny, 2), round(maxx, 2), round(maxy, 2)],
        "connector_count": len(connectors),
        "pin_count": sum(c["pin_count"] for c in connectors),
        "connectors": connectors,
        "parity": parity,
    }


def _verify_jctrl_interboard(boards_by_id: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Verify 3-board J_CTRL 16-pin IDC ribbon connector alignment and 16/16 pin compatibility."""
    errors: list[str] = []
    conn_objs: dict[str, dict[str, Any] | None] = {}
    conn_meta: dict[str, dict[str, Any]] = {}
    adjacent_pairs: list[dict[str, Any]] = []

    for bid, ref in JCTRL_BOARD_REFS.items():
        bdata = boards_by_id.get(bid)
        if not bdata:
            errors.append(f"J_CTRL check missing board data: {bid}")
            conn_objs[bid] = None
            continue
        found = next((c for c in bdata["connectors"] if c["ref"] == ref), None)
        conn_objs[bid] = found
        if not found:
            errors.append(f"J_CTRL connector missing: {bid}:{ref}")
            continue

        fp_ok = found["footprint"] == JCTRL_FOOTPRINT
        mpn_ok = (found["mpn"] == JCTRL_MPN) or (found["value"] == JCTRL_MPN)
        notch_ok = found["key_notch_side"] == JCTRL_KEY_NOTCH_EXPECTED
        pin1_pad = next((p for p in found["pins"] if p["pin"] == "1"), None)
        pin2_pad = next((p for p in found["pins"] if p["pin"] == "2"), None)
        geom_ok = (
            pin1_pad is not None
            and pin2_pad is not None
            and abs(pin1_pad["local_xy"][0]) < 0.05
            and abs(pin1_pad["local_xy"][1]) < 0.05
            and abs(pin2_pad["local_xy"][0] - 2.54) < 0.05
            and abs(pin2_pad["local_xy"][1]) < 0.05
            and pin1_pad["is_pin1_square"]
        )

        if not fp_ok:
            errors.append(f"J_CTRL {bid}:{ref} footprint={found['footprint']!r} != {JCTRL_FOOTPRINT!r}")
        if not mpn_ok:
            errors.append(f"J_CTRL {bid}:{ref} MPN/Value={found['mpn']!r}/{found['value']!r} != {JCTRL_MPN!r}")
        if not notch_ok:
            errors.append(f"J_CTRL {bid}:{ref} key_notch_side={found['key_notch_side']!r} != {JCTRL_KEY_NOTCH_EXPECTED!r}")
        if not geom_ok:
            errors.append(f"J_CTRL {bid}:{ref} 2x8 Pin1/Pin2 geometry mismatch (expected Pin1=(0,0) square, Pin2=(2.54,0))")

        # Ribbon conductors are ordered by pin number, including across the two header rows.
        actual_pins = {p["pin"]: p["net_norm"] for p in found["pins"]}
        for left in range(1, 16):
            right = left + 1
            a, b = actual_pins.get(str(left), ""), actual_pins.get(str(right), "")
            if (a.startswith("ADC_") and b.startswith("RLY_")) or (a.startswith("RLY_") and b.startswith("ADC_")):
                adjacent_pairs.append({"board": bid, "ref": ref, "pins": [left, right], "nets": [a, b]})
                errors.append(f"J_CTRL {bid}:{ref} ribbon adjacent ADC/relay: {left} {a}, {right} {b}")

        conn_meta[bid] = {
            "board_id": bid,
            "ref": ref,
            "footprint": found["footprint"],
            "mpn": found["mpn"] or found["value"],
            "at": found["at"],
            "board_pos_ko": found["board_pos_ko"],
            "key_notch_side": found["key_notch_side"],
            "footprint_ok": fp_ok and mpn_ok,
            "notch_ok": notch_ok,
            "geom_ok": geom_ok,
        }

    rows: list[dict[str, Any]] = []
    matched_count = 0

    for pin, cat, exp_ctrl, exp_lisn, exp_isn, ko_label, ko_desc in JCTRL_SPEC:
        actual: dict[str, str] = {}
        actual_raw: dict[str, str] = {}
        for bid in ("ctrl_common", "lisn_main", "isn_t8"):
            c = conn_objs.get(bid)
            if not c:
                actual[bid] = "MISSING"
                actual_raw[bid] = ""
                continue
            pobj = next((p for p in c["pins"] if p["pin"] == pin), None)
            if pobj is None:
                actual[bid] = "MISSING"
                actual_raw[bid] = ""
            else:
                actual[bid] = pobj["net_norm"]
                actual_raw[bid] = pobj["net"]

        pin_errs: list[str] = []
        if actual["ctrl_common"] != exp_ctrl:
            pin_errs.append(f"CTRL J2.{pin}={actual['ctrl_common']!r} (expected {exp_ctrl!r})")
        if actual["lisn_main"] != exp_lisn:
            pin_errs.append(f"LISN J_CTRL1.{pin}={actual['lisn_main']!r} (expected {exp_lisn!r})")
        if actual["isn_t8"] != exp_isn:
            pin_errs.append(f"ISN_T8 J9.{pin}={actual['isn_t8']!r} (expected {exp_isn!r})")

        # Cross-board compatibility check independent of canonical table
        if actual["ctrl_common"] != actual["lisn_main"]:
            pin_errs.append(f"CTRL↔LISN mismatch on pin {pin}: {actual['ctrl_common']!r} != {actual['lisn_main']!r}")
        if actual["isn_t8"] != "NC" and actual["ctrl_common"] != actual["isn_t8"]:
            pin_errs.append(f"CTRL↔ISN_T8 mismatch on pin {pin}: {actual['ctrl_common']!r} != {actual['isn_t8']!r}")

        pin_ok = len(pin_errs) == 0
        if pin_ok:
            matched_count += 1
        else:
            errors.extend(pin_errs)

        cat_key, cat_ko, cat_sym = _classify_signal(exp_ctrl, pin)
        rows.append({
            "pin": pin,
            "side": "odd_left" if int(pin) % 2 == 1 else "even_right",
            "signal_class": cat,
            "signal_label_ko": cat_ko,
            "signal_symbol": cat_sym,
            "ctrl_net": actual["ctrl_common"],
            "lisn_net": actual["lisn_main"],
            "isn_net": actual["isn_t8"],
            "ctrl_raw": actual_raw["ctrl_common"],
            "lisn_raw": actual_raw["lisn_main"],
            "isn_raw": actual_raw["isn_t8"],
            "label_ko": ko_label,
            "desc_ko": ko_desc,
            "status": "PASS" if pin_ok else "FAIL",
            "errors": pin_errs,
        })

    return {
        "status": "PASS" if len(errors) == 0 else "FAIL",
        "footprint_expected": JCTRL_FOOTPRINT,
        "mpn_expected": JCTRL_MPN,
        "key_notch_expected": JCTRL_KEY_NOTCH_EXPECTED,
        "matched_pins": matched_count,
        "total_pins": len(JCTRL_SPEC),
        "adc_relay_adjacent_pairs": adjacent_pairs,
        "connectors": conn_meta,
        "pins": rows,
        "errors": errors,
    }


def _verify_external_connector_sanity(boards_by_id: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """Run external connector sanity checks across checked boards."""
    checks: list[dict[str, Any]] = []

    def add_check(cid: str, board_id: str, ref: str, name: str, ok: bool, detail: str) -> None:
        checks.append({
            "id": cid,
            "board_id": board_id,
            "ref": ref,
            "name": name,
            "status": "PASS" if ok else "FAIL",
            "detail": detail,
        })

    def get_pin_map(board_id: str, ref: str) -> dict[str, str] | None:
        b = boards_by_id.get(board_id)
        if not b:
            return None
        c = next((x for x in b["connectors"] if x["ref"] == ref), None)
        if not c:
            return None
        return {p["pin"]: p["net_norm"] for p in c["pins"]}

    # 1. CTRL_COMMON J1 USB-C (USB4105-GF-A)
    if "ctrl_common" in boards_by_id:
        pm = get_pin_map("ctrl_common", "J1")
        if pm is None:
            add_check("ext_usb_c", "ctrl_common", "J1", "USB-C VBUS/GND/D+/D−/독립 CC1·CC2", False, "J1 missing")
        else:
            errs: list[str] = []
            vbus_pins = [pm.get(p) for p in ("A4", "A9", "B4", "B9")]
            if len(set(vbus_pins)) != 1 or vbus_pins[0] in (None, "NC", "GND"):
                errs.append(f"VBUS pins invalid: {vbus_pins}")
            gnd_pins = [pm.get(p) for p in ("A1", "A12", "B1", "B12")]
            if any(g != "GND" for g in gnd_pins):
                errs.append(f"GND pins invalid: {gnd_pins}")
            dp = (pm.get("A6"), pm.get("B6"))
            dm = (pm.get("A7"), pm.get("B7"))
            if dp[0] != dp[1] or dp[0] in (None, "NC", "GND"):
                errs.append(f"D+ (A6/B6) invalid: {dp}")
            if dm[0] != dm[1] or dm[0] in (None, "NC", "GND") or dm[0] == dp[0]:
                errs.append(f"D- (A7/B7) invalid: {dm}")
            cc1, cc2 = pm.get("A5"), pm.get("B5")
            if cc1 in (None, "NC", "GND") or cc2 in (None, "NC", "GND") or cc1 == cc2:
                errs.append(f"CC1(A5)={cc1!r} & CC2(B5)={cc2!r} must be independent non-GND nets")
            if pm.get("SH") in (None, "NC"):
                errs.append(f"SH shield pin unconnected: {pm.get('SH')!r}")
            add_check(
                "ext_usb_c",
                "ctrl_common",
                "J1",
                "USB-C (USB4105-GF-A) VBUS/GND/D+/D−/독립 CC1·CC2",
                len(errs) == 0,
                f"VBUS={vbus_pins[0]}, D+={dp[0]}, D-={dm[0]}, CC1={cc1} != CC2={cc2}, SH={pm.get('SH')}"
                if not errs
                else "; ".join(errs),
            )

    # 2. ISN_T8 J1 & J5 RJ45 (RJHSE5380 TIA-568 pairs + shield)
    if "isn_t8" in boards_by_id:
        for ref, prefix, exp_sh in (("J1", "EUT_RJ", "SH_EUT"), ("J5", "AE_RJ", "GND")):
            pm = get_pin_map("isn_t8", ref)
            if pm is None:
                add_check(f"ext_rj45_{ref}", "isn_t8", ref, f"RJ45 ({ref}) TIA-568 4쌍+실드", False, f"{ref} missing")
                continue
            expected_tia = {
                "1": f"{prefix}_P1+",
                "2": f"{prefix}_P1-",
                "3": f"{prefix}_P2+",
                "6": f"{prefix}_P2-",
                "4": f"{prefix}_P3+",
                "5": f"{prefix}_P3-",
                "7": f"{prefix}_P4+",
                "8": f"{prefix}_P4-",
                "SH": exp_sh,
            }
            errs = [f"pin {k}={pm.get(k)!r} (expected {v!r})" for k, v in expected_tia.items() if pm.get(k) != v]
            add_check(
                f"ext_rj45_{ref}",
                "isn_t8",
                ref,
                f"RJ45 ({ref} RJHSE5380) TIA-568 쌍 1/2·3/6·4/5·7/8 + 실드",
                len(errs) == 0,
                f"TIA-568 4쌍 일치, SH={pm.get('SH')}" if not errs else "; ".join(errs),
            )

    # 3. LISN_MAIN J1-J4 power banana/screw polarity
    if "lisn_main" in boards_by_id:
        for ref, exp1, exp2, label in (
            ("J1", "SUP_POS", "SUP_NEG", "PSU 바나나"),
            ("J2", "SUP_POS", "SUP_NEG", "PSU 나사단자"),
            ("J3", "EUT_POS", "EUT_NEG", "EUT 바나나"),
            ("J4", "EUT_POS", "EUT_NEG", "EUT 나사단자"),
        ):
            pm = get_pin_map("lisn_main", ref)
            ok = pm is not None and pm.get("1") == exp1 and pm.get("2") == exp2
            detail = f"1={pm.get('1')}, 2={pm.get('2')}" if pm else f"{ref} missing"
            add_check(f"ext_lisn_{ref}", "lisn_main", ref, f"LISN {ref} ({label}) 극성", ok, detail)

    # 4. BMS_ISN J1-J2 2-wire CAN/RS-485 pair check
    if "bms_isn" in boards_by_id:
        pm1 = get_pin_map("bms_isn", "J1")
        pm2 = get_pin_map("bms_isn", "J2")
        ok1 = pm1 is not None and pm1.get("1") == "EUT_H" and pm1.get("2") == "EUT_L"
        ok2 = pm2 is not None and pm2.get("1") == "AE_L" and pm2.get("2") == "AE_H"
        add_check(
            "ext_bms_J1",
            "bms_isn",
            "J1",
            "BMS J1 (EUT 2선 단자대)",
            ok1,
            f"1={pm1.get('1')}, 2={pm1.get('2')}" if pm1 else "J1 missing",
        )
        add_check(
            "ext_bms_J2",
            "bms_isn",
            "J2",
            "BMS J2 (AE 2선 단자대, 180° 배치 H상단/L하단 정합)",
            ok2,
            f"1={pm2.get('1')}(하단), 2={pm2.get('2')}(상단)" if pm2 else "J2 missing",
        )

    # 5. ALL SMA connectors across all checked boards: pin 1 = RF signal (non-GND, non-NC), pin 2 = GND
    for bid, bdata in boards_by_id.items():
        for c in bdata["connectors"]:
            if c["kind"] != "sma":
                continue
            pm = {p["pin"]: p["net_norm"] for p in c["pins"]}
            p1 = pm.get("1")
            p2 = pm.get("2")
            ok = (p1 not in (None, "NC", "GND")) and (p2 == "GND")
            add_check(
                f"ext_sma_{bid}_{c['ref']}",
                bid,
                c["ref"],
                f"{bid} {c['ref']} SMA 중심신호·실드접지",
                ok,
                f"pin1={p1}, shield(pin2)={p2}",
            )

    return checks


def _verify_wiring_leg(
    label: str,
    from_cfg: dict[str, Any],
    to_cfg: dict[str, Any],
    entries: list[dict[str, Any]],
    extracted: dict[str, dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[str]]:
    errors: list[str] = []
    endpoints = {"from": from_cfg, "to": to_cfg}
    maps: dict[str, dict[str, str]] = {}
    seen = {side: set() for side in endpoints}
    for side, endpoint in endpoints.items():
        if "board" not in endpoint:
            continue
        board, ref = endpoint["board"], endpoint.get("connector")
        connectors = extracted.get(board, {}).get("connectors", [])
        connector = next((item for item in connectors if item["ref"] == ref), None)
        if connector is None:
            errors.append(f"{label}: {side} connector not found in PCB: {board}:{ref}")
        maps[side] = {p["pin"]: p["net_norm"] for p in connector["pins"]} if connector else {}

    straight_ribbon = all(
        JCTRL_BOARD_REFS.get(ep.get("board")) == ep["connector"]
        for ep in endpoints.values() if "connector" in ep
    ) and all("connector" in ep for ep in endpoints.values())
    rows = []
    seen_ids: set[str] = set()
    for entry in entries:
        start_errors = len(errors)
        if not isinstance(entry, dict) or any(not entry.get(k) for k in ("pin", "from_pin", "to_pin")):
            errors.append(f"{label}: invalid pin entry {entry!r}")
            continue
        wire = str(entry["pin"])
        if wire in seen_ids:
            errors.append(f"{label}: duplicate wire {wire}")
        seen_ids.add(wire)
        row = {"pin": entry["pin"], "leg": label, "color": entry.get("color", "—"),
               "awg": entry.get("awg", "—"), "desc": entry.get("desc", "")}
        for side, endpoint in endpoints.items():
            defined_pins = entry[f"{side}_pin"]
            pins = list(map(str, defined_pins)) if isinstance(defined_pins, list) else [str(defined_pins)]
            row[f"{side}_pin"] = "/".join(pins)
            row[f"{side}_label"] = endpoint["display"]
            row[f"net_{side}_pcb"] = ""
            if straight_ribbon and pins != [wire]:
                errors.append(f"{label}: keyed ribbon wire {wire} must connect straight through")
            if side not in maps:
                continue
            expected = entry.get(f"{side}_net", entry.get("net"))
            pcb_nets = []
            for pin in pins:
                actual = maps[side].get(pin)
                if pin in seen[side]:
                    errors.append(f"{label}: duplicate {side} pin {pin}")
                seen[side].add(pin)
                if not expected or actual != normalize_net(str(expected)):
                    errors.append(
                        f"{label} wire {wire}: {endpoint['board']}:{endpoint.get('connector')}.{pin} "
                        f"expected {expected!r}, PCB has {actual!r}"
                    )
                if actual is not None and actual not in pcb_nets:
                    pcb_nets.append(actual)
            row[f"net_{side}_pcb"] = "/".join(pcb_nets)
        row["matched"] = len(errors) == start_errors
        rows.append(row)
    for side, live in maps.items():
        missing = sorted(live.keys() - seen[side], key=_pin_sort_key)
        if missing:
            errors.append(f"{label}: missing {side} PCB pins {missing}")
    return rows, errors


def _verify_wiring_yaml(
    wiring_data: dict[str, Any],
    extracted: dict[str, dict[str, Any]],
    target_ids: Sequence[str],
    check_all: bool,
) -> dict[str, Any]:
    """Verify V-check Item 7d: wiring.yaml cable pin tables vs live .kicad_pcb nets on both ends."""
    errors: list[str] = []
    cable_results: list[dict[str, Any]] = []
    total_pins = 0
    matched_pins = 0
    target_set = set(target_ids)

    for cable in wiring_data["cables"]:
        for leg in wiring_legs(cable):
            pins = leg.get("pins", [])
            if not pins:
                continue
            label = leg.get("label", cable["id"]) if leg is not cable else cable["id"]
            start = leg.get("from", cable["from"])
            end = leg.get("to", cable["to"])
            from_board, to_board = start.get("board", ""), end.get("board", "")
            if not check_all and not target_set.intersection((from_board, to_board)):
                continue

            rows, leg_errors = _verify_wiring_leg(label, start, end, pins, extracted)
            matched = sum(row["matched"] for row in rows)
            total_pins += len(pins)
            matched_pins += matched
            errors.extend(leg_errors)
            cable_results.append({
                "id": label,
                "cable_id": cable["id"],
                "drawing_no": cable["drawing_no"],
                "from_board": from_board,
                "from_connector": start.get("connector", ""),
                "to_board": to_board,
                "to_connector": end.get("connector", ""),
                "matched_pins": matched,
                "total_pins": len(pins),
                "status": "FAIL" if leg_errors else "PASS",
                "errors": leg_errors,
                "rows": rows,
            })

    return {
        "status": "PASS" if not errors else "FAIL",
        "cables_checked": len(cable_results),
        "pins_matched": matched_pins,
        "pins_total": total_pins,
        "cables": cable_results,
        "errors": errors,
    }


def check_connector_pinmaps(
    board_ids: Sequence[str] | None = None,
    repo_root: Path | None = None,
    pcb_overrides: dict[str, Path] | None = None,
    config_path: Path | None = None,
    wiring_yaml_path: Path | None = None,
) -> dict[str, Any]:
    """Run V-check Item 7 connector pinmap verification across selected (or all 9) boards.

    Checks:
      7a: Inter-board J_CTRL 16-pin IDC ribbon 3-way check
      7b: Schematic (.net.xml) <-> PCB (.kicad_pcb) parity
      7c: External connector polarity/pair/shield sanity
      7d: tools/wiring.yaml cable pin tables <-> live .kicad_pcb nets on both ends
    """
    root = Path(repo_root) if repo_root else _REPO_ROOT
    cfg_p = Path(config_path) if config_path else (root / "tools" / "vcheck_boards.json")
    cfg = json.loads(cfg_p.read_text(encoding="utf-8"))
    boards_cfg: dict[str, Any] = cfg["boards"]
    overrides = {k: Path(v) for k, v in (pcb_overrides or {}).items()}

    if board_ids is None:
        target_ids = list(boards_cfg.keys())
    else:
        target_ids = []
        for bid in board_ids:
            if bid in boards_cfg and bid not in target_ids:
                target_ids.append(bid)

    # Resolve wiring.yaml for Check 7d
    w_explicit = wiring_yaml_path is not None
    w_path = Path(wiring_yaml_path) if w_explicit else (root / "tools" / "wiring.yaml")
    wiring_data: dict[str, Any] | None = None
    wiring_load_err: str | None = None
    if w_path.exists():
        try:
            wiring_data = load_wiring_yaml(w_path)
        except Exception as exc:
            wiring_load_err = f"Failed to parse wiring.yaml ({w_path}): {exc}"
    else:
        wiring_load_err = f"wiring.yaml not found: {w_path}"

    need_jctrl = (board_ids is None) or bool(set(target_ids) & set(JCTRL_BOARD_REFS))
    extract_ids = list(target_ids)
    if need_jctrl:
        for jbid in JCTRL_BOARD_REFS:
            if jbid in boards_cfg and jbid not in extract_ids:
                extract_ids.append(jbid)

    if wiring_data is not None:
        target_set = set(target_ids)
        for cable in wiring_data["cables"]:
            for leg in wiring_legs(cable):
                if not leg.get("pins"):
                    continue
                endpoints = [leg.get(side, cable[side]) for side in ("from", "to")]
                boards = [ep["board"] for ep in endpoints if "board" in ep]
                if not boards or any(bid not in boards_cfg for bid in boards):
                    wiring_load_err = f"{cable['id']}: unknown board endpoint {boards!r}"
                    continue
                if board_ids is None or target_set.intersection(boards):
                    extract_ids.extend(bid for bid in dict.fromkeys(boards) if bid not in extract_ids)

    extracted: dict[str, dict[str, Any]] = {}
    for bid in extract_ids:
        pcb_p = overrides.get(bid, root / boards_cfg[bid]["default_pcb"])
        if not pcb_p.exists():
            raise FileNotFoundError(f"PCB file not found for {bid}: {pcb_p}")
        extracted[bid] = extract_board_connectors(pcb_p, bid, boards_cfg[bid])

    checked_boards = {bid: extracted[bid] for bid in target_ids}

    j_ctrl_res: dict[str, Any] | None = None
    if need_jctrl:
        j_ctrl_res = _verify_jctrl_interboard(extracted)

    sanity_checks = _verify_external_connector_sanity(checked_boards)

    wiring_res: dict[str, Any] | None = None
    if wiring_load_err is not None:
        wiring_res = {
            "status": "FAIL",
            "cables_checked": 0,
            "pins_matched": 0,
            "pins_total": 0,
            "cables": [],
            "errors": [wiring_load_err],
        }
    elif wiring_data is not None:
        wiring_res = _verify_wiring_yaml(
            wiring_data=wiring_data,
            extracted=extracted,
            target_ids=target_ids,
            check_all=(board_ids is None),
        )

    all_errors: list[str] = []
    if j_ctrl_res and j_ctrl_res["status"] != "PASS":
        all_errors.extend([f"[7a J_CTRL] {e}" for e in j_ctrl_res["errors"]])

    parity_list: list[dict[str, Any]] = []
    parity_mismatches = 0
    parity_boards_verified = 0
    for bid in target_ids:
        par = checked_boards[bid]["parity"]
        parity_list.append(par)
        if par["net_xml_exists"]:
            parity_boards_verified += 1
        parity_mismatches += len(par["mismatches"])
        for m in par["mismatches"]:
            all_errors.append(f"[7b Parity] {m}")

    for sc in sanity_checks:
        if sc["status"] != "PASS":
            all_errors.append(f"[7c Sanity] {sc['board_id']} {sc['ref']} ({sc['name']}): {sc['detail']}")

    if wiring_res and wiring_res["status"] != "PASS":
        all_errors.extend([f"[7d Wiring] {e}" for e in wiring_res["errors"]])

    # Build per-board Item 7 breakdown for tools/vcheck.py
    per_board_item7: dict[str, dict[str, Any]] = {}
    for bid in target_ids:
        b = checked_boards[bid]
        b_checks: list[dict[str, Any]] = []
        # 7a
        if bid in JCTRL_BOARD_REFS and j_ctrl_res is not None:
            b_checks.append({
                "id": "7a",
                "name": "보드 간 16핀 리본(J_CTRL) 16/16 핀·키 홈 일치",
                "measured": f"{j_ctrl_res['matched_pins']}/{j_ctrl_res['total_pins']} 일치, 키 홈={j_ctrl_res['connectors'].get(bid, {}).get('key_notch_side', 'N/A')}",
                "limit": "16/16 일치 + 61201621621 홀수핀(-x) 키 홈",
                "status": j_ctrl_res["status"],
                "detail": "CTRL J2 ↔ LISN J_CTRL1 ↔ ISN_T8 J9 전 핀 정합 · 인접 아날로그/릴레이 0쌍"
                if j_ctrl_res["status"] == "PASS"
                else "; ".join(j_ctrl_res["errors"][:3]),
            })
        else:
            b_checks.append({
                "id": "7a",
                "name": "보드 간 16핀 리본(J_CTRL) 일치",
                "measured": "해당 없음 (독립 보드)",
                "limit": "J_CTRL 사용 보드만 적용",
                "status": "PASS",
                "detail": "수동/독립 보드로 보드 간 리본 커넥터 없음",
            })

        # 7b
        par = b["parity"]
        if par["net_xml_exists"]:
            meas_7b = f"커넥터 {par['connectors_checked']}종 / {par['pins_checked']}핀 대조, 불일치 {len(par['mismatches'])}건"
            det_7b = f"{par['net_xml_path']} ↔ {b['pcb_path']} 100% 일치" if par["status"] == "PASS" else "; ".join(par["mismatches"][:3])
        else:
            meas_7b = f"기판 단독 추출 (커넥터 {par['connectors_checked']}종 / {par['pins_checked']}핀, .net.xml 미생성)"
            det_7b = "동일 핀 다중패드 충돌 0건" if par["status"] == "PASS" else "; ".join(par["mismatches"][:3])
        b_checks.append({
            "id": "7b",
            "name": "회로도(.net.xml) ↔ 기판(.kicad_pcb) 커넥터 핀 일치",
            "measured": meas_7b,
            "limit": "불일치 0건",
            "status": par["status"],
            "detail": det_7b,
        })

        # 7c
        b_sanity = [s for s in sanity_checks if s["board_id"] == bid]
        b_s_fail = [s for s in b_sanity if s["status"] != "PASS"]
        b_checks.append({
            "id": "7c",
            "name": "외부 커넥터 극성·쌍·실드 무결성 (USB-C/RJ45/전원/SMA)",
            "measured": f"{len(b_sanity) - len(b_s_fail)}/{len(b_sanity)} 통과",
            "limit": "전 외부 커넥터 100% 통과",
            "status": "PASS" if not b_s_fail else "FAIL",
            "detail": ", ".join(f"{s['ref']}:PASS" for s in b_sanity) if not b_s_fail else "; ".join(
                f"{s['ref']}:{s['detail']}" for s in b_s_fail[:3]
            ),
        })

        # 7d
        if wiring_res is not None:
            b_cables = [
                c for c in wiring_res["cables"]
                if c["from_board"] == bid or c["to_board"] == bid
            ]
            if wiring_load_err is not None:
                b_checks.append({
                    "id": "7d",
                    "name": "배선 조립도(wiring.yaml) ↔ 기판(.kicad_pcb) 핀 일치",
                    "measured": "wiring.yaml 로드 실패",
                    "limit": "전 핀 100% 일치",
                    "status": "FAIL",
                    "detail": wiring_load_err,
                })
            elif b_cables:
                b_w_fail = [c for c in b_cables if c["status"] != "PASS"]
                m_sum = sum(c["matched_pins"] for c in b_cables)
                t_sum = sum(c["total_pins"] for c in b_cables)
                b_checks.append({
                    "id": "7d",
                    "name": "배선 조립도(wiring.yaml) ↔ 기판(.kicad_pcb) 핀 일치",
                    "measured": f"{len(b_cables)}종 / {m_sum}/{t_sum}핀 일치",
                    "limit": "전 핀 100% 일치 (누락·오배선 0건)",
                    "status": "PASS" if not b_w_fail else "FAIL",
                    "detail": ", ".join(f"{c['id']}({c['matched_pins']}/{c['total_pins']}):PASS" for c in b_cables)
                    if not b_w_fail
                    else "; ".join(e for c in b_w_fail for e in c["errors"][:2]),
                })
            else:
                b_checks.append({
                    "id": "7d",
                    "name": "배선 조립도(wiring.yaml) ↔ 기판(.kicad_pcb) 핀 일치",
                    "measured": "해당 없음 (핀 정의 대상 외)",
                    "limit": "배선 핀 정의 보드 적용",
                    "status": "PASS",
                    "detail": "현재 보드를 참조하는 wiring.yaml 핀 목록 없음",
                })

        b_overall = "PASS" if all(c["status"] == "PASS" for c in b_checks) else "FAIL"
        per_board_item7[bid] = {
            "board_id": bid,
            "overall": b_overall,
            "checks": b_checks,
            "connector_count": b["connector_count"],
            "pin_count": b["pin_count"],
        }

    overall = "PASS" if len(all_errors) == 0 else "FAIL"
    sanity_passed = sum(1 for s in sanity_checks if s["status"] == "PASS")

    return {
        "schema_version": "1.1",
        "generated_at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "passed": overall == "PASS",
        "overall": overall,
        "summary": {
            "boards_total": len(boards_cfg),
            "boards_checked": len(target_ids),
            "connectors_total": sum(checked_boards[bid]["connector_count"] for bid in target_ids),
            "pins_total": sum(checked_boards[bid]["pin_count"] for bid in target_ids),
            "jctrl_status": j_ctrl_res["status"] if j_ctrl_res else "N/A",
            "jctrl_matched_pins": j_ctrl_res["matched_pins"] if j_ctrl_res else 0,
            "jctrl_total_pins": j_ctrl_res["total_pins"] if j_ctrl_res else 16,
            "parity_boards_verified": parity_boards_verified,
            "parity_boards_pcb_only": len(target_ids) - parity_boards_verified,
            "parity_mismatches": parity_mismatches,
            "sanity_passed": sanity_passed,
            "sanity_total": len(sanity_checks),
            "wiring_status": wiring_res["status"] if wiring_res else "N/A",
            "wiring_cables_checked": wiring_res["cables_checked"] if wiring_res else 0,
            "wiring_pins_matched": wiring_res["pins_matched"] if wiring_res else 0,
            "wiring_pins_total": wiring_res["pins_total"] if wiring_res else 0,
            "failure_count": len(all_errors),
        },
        "j_ctrl": j_ctrl_res,
        "parity": parity_list,
        "sanity": sanity_checks,
        "wiring": wiring_res,
        "per_board_item7": per_board_item7,
        "boards": [checked_boards[bid] for bid in target_ids],
        "errors": all_errors,
    }


def write_pinmap_data_js(report: dict[str, Any], out_path: Path) -> None:
    """Write offline window.PINMAP_DATA JS payload (zero fetch() required)."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(report, ensure_ascii=False, indent=2)
    header = (
        "// Auto-generated by tools/gen_pinmap.py --check-item7 (offline ATLAS data)\n"
        "// Do not hand-edit; regenerate from KiCad .kicad_pcb + .net.xml sources.\n"
    )
    out_path.write_text(f"{header}window.PINMAP_DATA = {payload};\n", encoding="utf-8")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Extract Panel 2 connector pinmaps, run V-check Item 7, and generate pinmap-data.js."
    )
    parser.add_argument(
        "--check-item7",
        action="store_true",
        help="Run V-check Item 7 (7a J_CTRL, 7b .net.xml parity, 7c external sanity, 7d wiring.yaml)",
    )
    parser.add_argument(
        "--boards",
        help="Optional comma-separated board IDs (default: all 9 boards from tools/vcheck_boards.json)",
    )
    parser.add_argument(
        "--wiring-yaml",
        help=f"Optional wiring.yaml path for Item 7d (default: {DEFAULT_WIRING_YAML})",
    )
    parser.add_argument(
        "--out-js",
        default=str(DEFAULT_OUT_JS),
        help=f"Output JS path (default: {DEFAULT_OUT_JS})",
    )
    parser.add_argument(
        "--no-write-js",
        action="store_true",
        help="Do not write pinmap-data.js (verify only)",
    )
    parser.add_argument(
        "--out-json",
        help="Optional output JSON report path",
    )
    args = parser.parse_args(argv)

    board_ids = [x.strip() for x in args.boards.split(",") if x.strip()] if args.boards else None
    w_yaml = Path(args.wiring_yaml) if args.wiring_yaml else None
    report = check_connector_pinmaps(board_ids=board_ids, wiring_yaml_path=w_yaml)
    s = report["summary"]

    if not args.no_write_js:
        write_pinmap_data_js(report, Path(args.out_js))

    if args.out_json:
        oj = Path(args.out_json)
        oj.parent.mkdir(parents=True, exist_ok=True)
        oj.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print(
        f"[ITEM7 {report['overall']}] boards={s['boards_checked']}/{s['boards_total']} | "
        f"connectors={s['connectors_total']} | pins={s['pins_total']} | "
        f"J_CTRL={s['jctrl_matched_pins']}/{s['jctrl_total_pins']} ({s['jctrl_status']}) | "
        f"parity_verified={s['parity_boards_verified']}/{s['boards_checked']} (mismatches={s['parity_mismatches']}) | "
        f"sanity={s['sanity_passed']}/{s['sanity_total']} | "
        f"wiring7d={s['wiring_pins_matched']}/{s['wiring_pins_total']} ({s['wiring_status']})"
    )
    if not args.no_write_js:
        print(f"  wrote: {args.out_js}")
    for err in report["errors"]:
        print(f"  FAIL: {err}", file=sys.stderr)

    return 0 if report["overall"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
