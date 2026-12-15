"""Tabulate existing small-signal models. No instrument access or design changes."""
import argparse
import csv
import hashlib
import io
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
HW = ROOT / "hw/bench_r5"
OUT = ROOT / "doc/data"
sys.path.insert(0, str(HW / "lisn/M23"))
import model as lisn
sys.path.insert(0, str(HW / "isn"))
import r1 as isn

F = np.array([150e3, 1e6, 1.5e6, 10e6, 30e6])


def receiver(f):
    data = np.genfromtxt(HW / "limiter/RX_M42/S.csv", delimiter=",", names=True)
    def interp(name):
        return np.interp(f, data["Hz"], data[name + "_re"] + 1j * data[name + "_im"])
    g, t = interp("S11"), interp("S21")
    return 50 * (1 + g) / (1 - g), t / (1 + g)


def results():
    rows = []
    def append(board, mode, f, h0, h1, zin, series):
        for hz, board_h, total_h, z in zip(f, h0, h1, zin):
            loss = -20 * math.log10(abs(total_h))
            vin = abs(2*math.sqrt(50*1e-7)*z/(50+series+z))
            rx = vin*abs(total_h)
            rows.append(dict(board=board, mode=mode, frequency_hz=int(hz),
                input_mVrms=1, board_50ohm_mVrms=round(abs(board_h), 6),
                receiver_mVrms=round(abs(total_h), 6),
                total_voltage_loss_dB=round(loss, 6),
                receiver_dBuV=round(60-loss, 6),
                receiver_dBm_50ohm=round(60-loss-10*math.log10(50e9), 6),
                source_series_ohm=series, source_available_dBm=-40,
                dut_mVrms_at_source_minus40=round(vin*1000, 6),
                rx_dBm_at_source_minus40=round(10*math.log10(rx*rx/50/1e-3), 6)))
    lisn.old.DATA = lisn.network(cp=2200, cn=2200, add_p=5.6, add_n=5.6)
    for path in lisn.old.DATA["paths"]:
        uh, terminal, mode = path["code"]
        if terminal != "J4" or mode not in ("+", "-"):
            continue
        f = np.r_[F, [50e6, 80e6, 108e6]] if uh == 5 else F
        zr, hr = receiver(f)
        y = lisn.old.reduce_lisn(path, f, 0, 10)
        h0 = -y[:, -1, 0] / (y[:, -1, -1] + 1/50)
        h1 = -y[:, -1, 0] / (y[:, -1, -1] + 1/zr) * hr
        zin = 1/(y[:, 0, 0]-y[:, 0, -1]*y[:, -1, 0]/(y[:, -1, -1]+1/zr))
        append("LISN", f"{uh}uH_{mode}", f, h0, h1, zin, 0)
    idx = np.searchsorted(isn.F, F)
    assert np.array_equal(isn.F[idx], F)
    zr, hr = receiver(F)
    for pairs in (2, 4):
        _, h0, _ = isn.calc(pairs, "WE4", idx=idx, ae=25, Rs=50)
        zin, h1, _ = isn.calc(pairs, "WE4", idx=idx, ae=25, Rs=zr)
        append("ISN", f"{pairs}P_DATA", F, h0, h1*hr, zin, 100)
    s = 2j*np.pi*F
    def shield(load):
        z = 1/(1/load+s*4e-12)
        return z/(z+100+1/(s*100e-9)+.1+s*30e-9)
    load = 1/(1/zr+s*4e-12)
    zin = 1/(1/(load+100+1/(s*100e-9)+.1+s*30e-9)+s*9e-12)
    append("ISN", "SHIELD_reference", F, shield(50), shield(zr)*hr, zin, 100)
    return rows


def artifacts():
    rows = results()
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    sources = ["hw/bench_r5/lisn/input.json", "hw/bench_r5/lisn/M23/model.py",
               "hw/bench_r5/lisn/replay.py", "hw/bench_r5/isn/r1.py",
               "hw/bench_r5/isn/r1_input.npz", "hw/bench_r5/limiter/RX_M42/S.csv",
               "hw/bench_r5/lisn/M24/assembly.csv",
               "hw/bench_r5/isn/ISN_2P/assembly.csv", "hw/bench_r5/isn/ISN_4P/assembly.csv"]
    receipt = dict(kind="model_prediction_not_measurement", input="1 mV RMS at DUT terminal, not source dial",
        output="50 ohm receiver after directly attached M4.2; external cable/fixture loss excluded",
        lisn="M2.4 zero-bias C10=C11=2.2uF, C6=10uF, C14=C15=5.6pF; J4, individual lines; supply ports AC-grounded. Inherited power-path/Q1 approximation is not an unpowered hardware measurement.",
        isn="R1.2 WE4, all active conductors driven in common mode, AE=25ohm, M4.2; shield uses existing R1 lumped approximation",
        limitations="Nominal comparison only; not a pass tolerance, not production calibration, no fixture parasitics or DC bias/load/traffic validation",
        sources={p: hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in sources})
    return {"known-signal-expected.csv": stream.getvalue(),
            "known-signal-models.json": json.dumps(receipt, ensure_ascii=False, indent=2)+"\n"}, rows


def table(rows):
    selected = [r for r in rows if r["frequency_hz"] in (1_000_000, 10_000_000)]
    modes = list(dict.fromkeys(r["mode"] for r in selected))
    body = []
    for mode in modes:
        q = [r for r in selected if r["mode"] == mode]
        cells = "".join(f'<td>{r["receiver_mVrms"]*1000:.1f} µV<br><small>{r["receiver_dBm_50ohm"]:.2f} dBm</small></td>' for r in q)
        body.append(f'<tr><th>{mode.replace("uH", " µH").replace("_", " ")}</th>{cells}<td>{q[0]["rx_dBm_at_source_minus40"]:.2f} dBm</td></tr>')
    return "\n".join(body)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    files, rows = artifacts()
    OUT.mkdir(exist_ok=True)
    for name, content in files.items():
        path = OUT/name
        if args.check:
            assert path.read_text(encoding="utf-8") == content, path
        else:
            path.write_text(content, encoding="utf-8")
    # A local file:// viewer cannot fetch the CSV in every browser.
    reference = {}
    for r in csv.DictReader(io.StringIO(files["known-signal-expected.csv"])):
        reference.setdefault(r["mode"], []).append([
            float(r["frequency_hz"])/1e6, round(float(r["receiver_mVrms"])*1000, 3),
            float(r["rx_dBm_at_source_minus40"]), float(r["dut_mVrms_at_source_minus40"])])
    asset = ROOT/"doc/assets/r5-verify.js"
    source = asset.read_text(encoding="utf-8")
    prefix, tail = source.split("const reference=")
    updated = prefix+"const reference="+json.dumps(reference)+";"+tail.split(";", 1)[1]
    if args.check:
        assert updated == source, "Refresh the offline MAP predictions"
    elif updated != source:
        asset.write_bytes(updated.encode("utf-8"))
    html = ROOT/"doc/known-signal-check.html"
    if html.exists():
        text = html.read_text(encoding="utf-8")
        start, end = "<!-- expected:start -->", "<!-- expected:end -->"
        updated = text.split(start)[0]+start+"\n"+table(rows)+"\n"+end+text.split(end)[1]
        if args.check:
            assert updated == text, "Refresh the HTML expected-value table"
        else:
            html.write_text(updated, encoding="utf-8")
    print(f'{len(rows)} nominal predictions; no measurements or instrument access')
