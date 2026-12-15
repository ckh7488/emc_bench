"""Build the R5 M4.2 pair with KiCad. The original single board stays untouched."""
import argparse
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
from uuid import uuid5, NAMESPACE_URL
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from package_r5 import QUOTE, ROOT, bom, csv_bytes

SOURCE = QUOTE.parent / "limiter/RX_M42/RX_M4.kicad_pcb"
SINGLE = QUOTE / "05_RX"
OUTPUT = SINGLE / "panel"
PCB = "05_RX_PCB.zip"
STENCIL = "05_RX_SMT_F_Paste.gbr"
WIDTH = 38
PITCH = 40
require = bom.require


def inputs():
    return {p.name: sha256(p.read_bytes()).hexdigest() for p in
            [SOURCE, SOURCE.with_suffix(".kicad_pro"), SINGLE/"SMT_BOM.csv", SINGLE/"SMT_POS.csv"]}


def placement_data():
    groups = bom.rows(SINGLE/"SMT_BOM.csv")
    positions = []
    for row in groups:
        refs = row["References"].split()
        row["References"] = " ".join(side+"_"+ref for side in "AB" for ref in refs)
        row["Quantity"] = str(int(row["Quantity"])*2)
    for side, offset in (("A",0),("B",PITCH)):
        for row in bom.rows(SINGLE/"SMT_POS.csv"):
            row["Ref"] = side+"_"+row["Ref"]
            row["X_mm"] = f'{float(row["X_mm"])+offset:.6f}'
            positions.append(row)
    require(len(groups)==6 and len(positions)==24,"05 panel SMT scope")
    return {"SMT_BOM.csv":csv_bytes(groups), "SMT_POS.csv":csv_bytes(positions)}


def make_board():
    import sexpdata as sx
    def items(el,key):
        return [q for q in el if isinstance(q,list) and str(q[0])==key]

    def uid(name):
        return str(uuid5(NAMESPACE_URL, "emc-r5/05/panel/"+name))

    def decorate(el, side):
        if str(el[0])=="uuid":
            el[1] = uid(side+el[1])
        if str(el[0])=="net" and el[1]:
            el[1] = side+"_"+el[1]
        for q in el:
            if isinstance(q,list):
                decorate(q,side)

    src = sx.loads(SOURCE.read_text(encoding="utf8"),nil=None,true=None)
    keep = {"version","generator","generator_version","general","paper","title_block","layers","setup"}
    out = [src[0]]+[deepcopy(q) for q in src[1:] if str(q[0]) in keep]
    items(items(out,"title_block")[0],"title")[0][1] = "05 RX 2-up / A left, B right / 2 mm route, two tabs"
    edges = items(src,"gr_line")
    require(len(edges)==4 and all(items(q,"layer")[0][1]=="Edge.Cuts" for q in edges),"profile changed")
    require({tuple(items(q,"start")[0][1:]) for q in edges}=={(0,0),(0,38),(38,0),(38,38)},"outline")
    smt_refs = {r["Ref"] for r in bom.rows(SINGLE/"SMT_POS.csv")}
    for side,offset in (("A",0),("B",PITCH)):
        for elem in src[1:]:
            key = str(elem[0])
            if key in keep or key in ("gr_line","embedded_fonts"):
                continue
            require(key in ("footprint","gr_text","zone","segment","via"),"unhandled item",key)
            q = deepcopy(elem)
            decorate(q, side)
            # Footprint internals are local coordinates. Only move the anchor.
            for name in ("at","start","end"):
                for point in items(q,name):
                    point[1] = round(point[1]+offset,6)
            if key=="footprint":
                prop = next(p for p in items(q,"property") if p[1]=="Reference")
                ref = prop[2]
                if not items(prop,"hide"):
                    # Keep the individual schematic reference readable after separation.
                    label = [sx.Symbol("fp_text"),sx.Symbol("user"),ref]+deepcopy(prop[3:])
                    items(label,"uuid")[0][1] = uid(side+"/label/"+ref)
                    prop.insert(-1,[sx.Symbol("hide"),sx.Symbol("yes")])
                    q.append(label)
                prop[2] = side+"_"+ref
                q[:] = [v for v in q if not(isinstance(v,list) and str(v[0]) in ("path","sheetname","sheetfile"))]
                for pad in items(q,"pad"):
                    layers = items(pad,"layers")[0]
                    if ref not in smt_refs and "F.Paste" in layers:
                        layers.remove("F.Paste")
            elif key=="gr_text":
                if q[1]=="05 RX":
                    q[1] = "05"+side+" RX"
                if q[1]=="A [   ]     B [   ]":
                    q[1] = "A [ X ]     B [   ]" if side=="A" else "A [   ]     B [ X ]"
            elif key=="zone":
                # Retain the exact single-board fills and separate ground nets.
                for polygon in items(q,"polygon")+items(q,"filled_polygon"):
                    for point in items(items(polygon,"pts")[0],"xy"):
                        point[1] = round(point[1]+offset,6)
            out.append(q)
    # Two 3 mm minimum webs at y=11..14 and 24..27 keep one panel through reflow.
    # The fabricator removes the webs with a supported router after assembly.
    lines = [(0,0,38,0),(38,0,38,10),(40,10,40,0),(40,0,78,0),(78,0,78,38),
             (78,38,40,38),(40,38,40,28),(38,28,38,38),(38,38,0,38),(0,38,0,0),
             (38,15,38,23),(40,23,40,15)]
    arcs = [(38,10,39,11,40,10),(40,28,39,27,38,28),
            (38,15,39,14,40,15),(40,23,39,24,38,23)]
    for i,coords in enumerate(lines+arcs):
        x1,y1,*mid,x2,y2=coords
        middle = f"(mid {mid[0]} {mid[1]})" if mid else ""
        shape = "gr_arc" if mid else "gr_line"
        out.append(sx.loads(f'({shape} (start {x1} {y1}) {middle} (end {x2} {y2}) (stroke (width 0.1) '
                            f'(type default)) (layer "Edge.Cuts") (uuid "{uid(str(i))}"))'))
    return sx.dumps(out)


def build(directory, cli):
    import sexpdata as sx
    directory.mkdir(parents=True,exist_ok=True)
    target = directory/"RX_M42_2UP.kicad_pcb"
    target.write_text(make_board(),encoding="utf8")
    shutil.copyfile(SOURCE.with_suffix(".kicad_pro"),target.with_suffix(".kicad_pro"))
    shutil.copyfile(SOURCE.parent/"fp-lib-table",directory/"fp-lib-table")
    shutil.copytree(SOURCE.parent/"fixtures_local.pretty",directory/"fixtures_local.pretty",dirs_exist_ok=True)
    def kicad(*args):
        subprocess.run([cli,"pcb",*args,target],check=True,stdout=subprocess.DEVNULL)

    report = directory/"drc.json"
    for extra in ([],["--refill-zones"]):
        kicad("drc","--all-track-errors",*extra,"--format","json","-o",report)
        drc = json.loads(report.read_text(encoding="utf8"))
        require(not drc["violations"] and not drc["unconnected_items"],"panel DRC",str(drc["violations"][:2])[:780],
                len(drc["unconnected_items"]))
    final = sx.loads(target.read_text(encoding="utf8"),nil=None,true=None)
    def tags(parent,name):
        return [el for el in parent if isinstance(el,list) and str(el[0])==name]
    require([len(tags(final,k)) for k in ("footprint","via","segment","zone")]==[36,132,50,4],"CAD counts")
    for zone in tags(final,"zone"):
        xs = [x[1] for poly in tags(zone,"filled_polygon") for pts in tags(poly,"pts") for x in tags(pts,"xy")]
        origin = 0 if tags(zone,"net")[0][1]=="A_GND" else PITCH
        require((min(xs),max(xs))==(origin+.35,origin+37.65),"pour limits",min(xs),max(xs))
    for pos in bom.rows(SINGLE/"SMT_POS.csv"):
        for side,offset in (("A",0),("B",PITCH)):
            ref = side+"_"+pos["Ref"]
            fp = next(f for f in tags(final,"footprint") if tags(f,"property")[0][2]==ref)
            x,y,deg = (tags(fp,"at")[0][1:]+[0])[:3]
            require(abs(x-offset-float(pos["X_mm"]))<1e-6 and abs(y+float(pos["Y_mm"]))<1e-6 and
                    deg==float(pos["Rotation_deg"]) and tags(fp,"layer")[0][1]=="F.Cu",ref,"CPL")
    with TemporaryDirectory(dir=directory) as sub:
        base = Path(sub)
        layers = "F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts"
        for path,layer in [(base/"fab",layers),(base/"paste","F.Paste")]:
            path.mkdir()
            kicad("export","gerbers","--subtract-soldermask","--no-protel-ext",
                  "--layers",layer,"-o",path)
        kicad("export","drill","--excellon-separate-th","-o",base/"fab")
        files = {f.name:f.read_bytes() for f in (base/"fab").iterdir()}
        job = next(n for n in files if n.endswith("gbrjob"))
        # KiCad's default job size includes the 0.10 mm profile pen. Use the cut centreline.
        job_spec = json.loads(files[job])
        job_spec["GeneralSpecs"]["Size"] = {"X":78.0, "Y":38.0}
        files[job] = (json.dumps(job_spec,indent=2)+"\n").encode()
        binary = io.BytesIO()
        with ZipFile(binary,"w") as bundle:
            for name,raw in sorted(files.items()):
                bundle.writestr(ZipInfo(name),raw,compress_type=ZIP_DEFLATED)
        data = {PCB:binary.getvalue(),STENCIL:next((base/"paste").glob("*.gbr")).read_bytes(),**placement_data()}
    return data


def geometry(raw, paired):
    """Compare physical KiCad strokes, polygon boundaries and flashes, regardless of D-code assignment."""
    text = raw.decode("utf8")
    require("%FSLAX46Y46*%" in text and "%MOMM*%" in text, "unexpected CAM units")
    apertures = dict(re.findall(r"%ADD(\d+)([^\*]+)\*%",text))
    rows = text.split("G04 APERTURE END LIST*")[1].splitlines()
    planes = [Counter() for _ in range(2 if paired else 1)]
    previous = aperture = None
    fill = False
    for row in rows:
        if row=="G36*":
            fill = True
        elif row=="G37*":
            fill = False
        elif row.startswith("D"):
            aperture = apertures[row[1:-1]]
        elif row.startswith("X"):
            x,y,op = map(int,re.fullmatch(r"X(-?\d+)Y(-?\d+)D0([123])\*",row).groups())
            side = int(x>39_000_000)
            coord = (side,x-side*40_000_000,y)
            require(0<=coord[1]<=38_000_000 and -38_000_000<=y<=0,"gap intrusion",row)
            if op==3:
                planes[side][("pad",aperture,coord[1:])] += 1
            elif op==1:
                require(previous and previous[0]==side,"cross-panel trace",row)
                planes[side][("fill" if fill else aperture,previous[1:],coord[1:])] += 1
            previous = coord
        else:
            require(row in ("","G01*","M02*") or row.startswith(("%TO.","%TD","%TA.")), "CAM mode",row)
    return planes


def hole_map(raw, paired):
    specs = dict(re.findall(r"^(T\d+)C([\d.]+)",raw.decode(),re.M))
    count = [Counter() for _ in range(2 if paired else 1)]
    for line in raw.decode().splitlines():
        if line in specs:
            tool = specs[line]
        elif line.startswith("X"):
            x,y = (round(float(s)*1e6) for s in line[1:].split("Y"))
            side = int(x>39_000_000)
            count[side][tool,x-side*40_000_000,y]+=1
    return count


def inspect_cam(data):
    with ZipFile(QUOTE/"EMC_RFQ_8.zip") as master, ZipFile(io.BytesIO(data[PCB])) as panel:
        base = "EMC_RFQ_8/05_RX/"
        require(panel.testzip() is None and len(panel.namelist())==10,"panel archive")
        prefix = "RX_M42_2UP-"
        profile = panel.read(prefix+"Edge_Cuts.gbr").decode()
        require(profile.count("D01*")==16 and profile.count("G02*")==4 and
                "X78000000Y-38000000D01*" in profile,"panel outline")
        arcs = re.findall(r"X(3[8]000000|40000000)Y-(\d+)I-?1000000J0D01\*",profile)
        require(sorted(int(y) for x,y in arcs)==[10000000,15000000,23000000,28000000],"tab locations")
        require(json.loads(panel.read(prefix+"job.gbrjob"))["GeneralSpecs"]["Size"]=={"X":78,"Y":38},"job size")
        with ZipFile(io.BytesIO(master.read(base+PCB))) as unit:
            for layer in ("F_Cu.gbr","B_Cu.gbr","F_Mask.gbr","B_Mask.gbr","PTH.drl","NPTH.drl"):
                parse = hole_map if layer.endswith(".drl") else geometry
                expected = parse(unit.read("RX_M4-"+layer),False)[0]
                actual = parse(panel.read(prefix+layer),True)
                require(actual==[expected,expected],layer,"original vs A/B mismatch")
        paste = geometry(master.read(base+STENCIL),False)[0]
        require(geometry(data[STENCIL],True)==[paste,paste] and sum(paste.values())==30,"paste openings")
    require(all(data[name]==raw for name,raw in placement_data().items()), "BOM and CPL per 2-up panel")
    refs = {side+"_"+r["Ref"] for side in "AB" for r in bom.rows(SINGLE/"SMT_POS.csv")}
    require(set(re.findall(r"%TO\.C,([^,*%]+)",data[STENCIL].decode()))==refs,"stencil references")


def delivery():
    receipt = json.loads((OUTPUT/"checks.json").read_text(encoding="utf8"))
    require(receipt["source"]==inputs(), "regenerate 05 panel with tools/panel_05.py")
    data = {name:(OUTPUT/name).read_bytes() for name in [PCB,STENCIL,"SMT_BOM.csv","SMT_POS.csv","05_RX_top.png"]}
    require(receipt["files"]=={n:sha256(b).hexdigest() for n,b in data.items()}, "panel export hashes")
    inspect_cam(data)
    return data


def save(data):
    inspect_cam(data)
    OUTPUT.mkdir(exist_ok=True)
    receipt = {"source":inputs(), "files":{name:sha256(raw).hexdigest() for name,raw in data.items()},
               "panel_mm":[78,38], "piece_mm":[38,38], "pitch_mm":40, "drill_hits":204,
               "DRC_violations":0, "unconnected_items":0,"SMT":24,"paste_pads":60}
    for name,raw in data.items():
        (OUTPUT/name).write_bytes(raw)
    (OUTPUT/"checks.json").write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf8")
    delivery()
    print("05 2-up verified: 78 x 38, two routing tabs, A/B copper, mask, drills and paste match the single.")



if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--cli",default=shutil.which("kicad-cli") or r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe")
    args = parser.parse_args()
    bom.check()
    work = ROOT/"temp/r5-panel05"
    data = build(work,args.cli)
    image = work/"05_RX_top.png"
    subprocess.run([args.cli,"pcb","render","--width","1500","--height","810","--side","top","--quality","high",
                    "--background","transparent","--zoom","1.52","-o",image,work/"RX_M42_2UP.kicad_pcb"],
                   check=True,stdout=subprocess.DEVNULL)
    data[image.name] = image.read_bytes()
    save(data)
