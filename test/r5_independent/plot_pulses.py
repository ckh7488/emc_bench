"""Plot sampled traces against their native time base. Peaks use the full SPICE data."""
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "hw/bench_r5/lisn/M24/results"


def read(name):
    with (DATA / name).open(encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))


def plot():
    colors = {"5": "#116f79", "50": "#ba442b"}
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 664" width="1080" height="664" role="img" aria-label="24 V 부하 급감 시 DUT 양단과 05A J2의 계산 파형">',
             '<style>text{font-family:Malgun Gothic,Noto Sans KR,sans-serif;fill:#1a3648} .grid{stroke:#d5dfe3;stroke-width:1}</style>',
             '<rect width="1080" height="664" fill="white"/>']

    def label(x, y, value, size=16, weight=500, anchor="start", color="#1a3648"):
        parts.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" style="fill:{color}">{value}</text>')

    label(36, 44, "부하가 급감할 때 두 단자에 나타나는 전압", 28, 700)
    label(36, 76, "01 M2.4  ·  24 V  ·  2.5 A에서 0 A까지 1 µs  ·  실효 0.1 µF  ·  +선  ·  05A M4.2 16 dB  ·  50 Ω 종단", 17)
    label(1042, 42, "모델 계산", 18, 700, "end", "#914327")
    peaks = {r["uH"]: r for r in read("pad_pulses.csv") if r["pad_dB"] == "16"}
    for i, (key, title, low, high, ticks) in enumerate([
            ("DUT_V", "센서 전원 단자  /  V", 0, 80, [0, 20, 40, 60, 80]),
            ("J2_V", "05A J2 시험 부하  /  mV", -300, 200, [-300, -200, -100, 0, 100, 200])]):
        top = 154 + 255*i
        label(36, top - 24, title, 20, 700)
        left, w, height = 102, 914, 164
        def x(t):
            return left + (t + 2) * w / 32

        def y(v):
            return top + (high - v) * height / (high - low)

        parts.append(f'<rect x="{x(0)}" y="{top}" width="{w/32}" height="{height}" fill="#f7ead3"/>')
        for value in ticks:
            v = y(value)
            parts.append(f'<path class="grid" d="M{left} {v}h{w}"/>')
            label(left-12, v+5, value, 14, anchor="end")
        for t in range(0, 31, 5):
            parts.append(f'<path class="grid" d="M{x(t)} {top}v{height}"/>')
            label(x(t), top+height+22, t, 14, anchor="middle")
        for j, (u, color) in enumerate(colors.items()):
            data = read(f"wave_16dB_{u}uH.csv")
            points = [(float(r["us"])-20, float(r[key])*(1000 if i else 1)) for r in data]
            shown = [f"{x(t):.2f},{y(v):.2f}" for t, v in points if -2 <= t <= 30]
            parts.append(f'<polyline points="{" ".join(shown)}" stroke="{color}" stroke-width="2.8" fill="none"/>')
            t, val = max(points, key=lambda q:abs(q[1]))
            peak = float(peaks[u]["out_Vpk" if i else "DUT_max_V"]) * (1000 if i else 1)
            assert abs(abs(val)-peak) < .01 and -2 < t < 30
            parts.append(f'<circle cx="{x(t)}" cy="{y(val)}" r="5" fill="{color}" stroke="white"/>')
            info = f"절댓값 최대 {peak:.1f} mV" if i else f"최고 {peak:.2f} V"
            label(448+299*j, top-24, f"{u} µH   {info}", 17, 700, color=color)
    label(36, 642, "가로축은 전류가 줄기 시작한 뒤의 시간(µs)입니다.  색 띠는 1 µs의 전류 변화 구간입니다.", 16)
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


if __name__ == "__main__":
    (HERE / "pulse_trace.svg").write_text(plot(), encoding="utf-8", newline="\n")
