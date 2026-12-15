import io
import json
import os
import re
import shutil
import zipfile
from pathlib import Path

import pcbnew as k

d = Path(os.environ["R5_RUN"])
h = Path("hw/bench_r5").resolve()
z = zipfile.ZipFile(h / "quote/archive/EMC_RFQ_13.zip")
a = {}
raw = {}
for entry in z.namelist():
    if not entry.endswith("PCB.zip"):
        continue
    code = entry.split("/")[1]
    assert re.fullmatch(r"[0-9]{2}_[A-Z0-9]+", code)
    dr = d / code
    dr.mkdir(exist_ok=True)
    pack = zipfile.ZipFile(io.BytesIO(z.read(entry)))
    for fn in pack.namelist():
        (dr / Path(fn).name).write_bytes(pack.read(fn))
    stem = next(x for x in pack.namelist() if x.endswith("-F_Cu.gbr"))[: -len("-F_Cu.gbr")]
    candidates = list(h.rglob(stem + ".kicad_pcb"))
    revision = json.loads(next(dr.glob("*.gbrjob")).read_bytes())["GeneralSpecs"]["ProjectId"][
        "Revision"
    ]
    if len(candidates) > 1:
        candidates = [
            x for x in candidates if '(rev "' + revision + '")' in x.read_text(encoding="utf8")
        ]
    assert len(candidates) == 1, (code, candidates, revision)
    src = candidates[0]
    for x in candidates:
        dest = dr / x.parent.name
        dest.mkdir(exist_ok=True)
        for file in x.parent.glob(x.stem + ".kicad_*"):
            if not file.name.endswith("prl"):
                shutil.copy2(file, dest / file.name)
    for pattern in [
        "fp-lib-table",
        "sym-lib-table",
        "*.kicad_sym",
        "*.pretty",
        "../*.pretty",
        "../*.kicad_sym",
    ]:
        for file in src.parent.glob(pattern):
            target = (dest / pattern).parent / file.name
            if file.is_file():
                shutil.copy2(file, target)
            else:
                shutil.copytree(file, target, dirs_exist_ok=True)
    b = k.LoadBoard(str(src))
    print(code, src.stem, b.GetCopperLayerCount(), b.GetDesignSettings().GetBoardThickness() / 1e6)
    raw[code] = {}
    for ft in b.GetFootprints():
        ref = ft.GetReference()
        r = {
            "v": ft.GetValue(),
            "x": ft.GetX() / 1e6,
            "y": -ft.GetY() / 1e6,
            "angle": ft.GetOrientationDegrees(),
            "pads": [],
            "attr": ft.GetAttributes(),
            "fp": ft.GetFPID().GetLibItemName(),
        }
        raw[code][ref] = r
        for p in ft.Pads():
            r["pads"].append(
                [
                    p.GetNumber(),
                    p.GetNetname(),
                    p.GetX() / 1e6,
                    -p.GetY() / 1e6,
                    p.GetSizeX() / 1e6,
                    p.GetSizeY() / 1e6,
                    p.GetOrientationDegrees(),
                    p.GetDrillSizeX() / 1e6,
                    p.GetDrillSizeY() / 1e6,
                    p.GetPinFunction(),
                    len(p.GetLayerSet().Seq()),
                    p.IsOnLayer(k.F_Cu),
                    p.IsOnLayer(k.B_Cu),
                ]
            )
    for ref in sorted(
        raw[code], key=lambda s: (re.sub(r"[0-9]+", "", s), int("0" + "".join(re.findall("[0-9]+", s))))
    ):
        r = raw[code][ref]
        a.setdefault(code, []).append(
            ref + " " + r["v"] + "  " + " ".join(str(p[0]) + ":" + p[1].lstrip("/") for p in r["pads"])
        )
    (dr / "net.txt").write_text("\n".join(a[code]), encoding="utf-8")
(d / "raw.json").write_text(json.dumps(raw, ensure_ascii=False, default=str), encoding="utf-8")
