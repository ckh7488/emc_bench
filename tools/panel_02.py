"""Panelize the R5 2P and 4P ISNs, leaving both single-board layouts unchanged."""
import argparse
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from itertools import product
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

ISN = QUOTE.parent / "isn"
SOURCES = {p: ISN/f"ISN_{p}P"/f"ISN_{p}P.kicad_pcb" for p in ("2", "4")}
OUTPUT = QUOTE/"02_ISN/panel"
PCB = "02_ISN_PCB.zip"
STENCIL = "02_ISN_SMT_F_Paste.gbr"
TOP = "02_ISN_top.png"
NAME = "ISN_2P_4P"
TABS = (20, 60, 106.5, 153, 193)
require = bom.require


def inputs():
    files = []
    for p, board in SOURCES.items():
        files.extend([board, board.with_suffix(".kicad_pro")])
        files.extend(QUOTE/f"02_ISN{p}"/f for f in ("SMT_BOM.csv", "SMT_POS.csv", "assembly.csv"))
    return {f.relative_to(QUOTE.parent).as_posix(): sha256(f.read_bytes()).hexdigest() for f in files}


def placement_data():
    groups, positions = {}, []
    for p in SOURCES:
        unit = QUOTE/f"02_ISN{p}"
        for row in bom.rows(unit/"SMT_BOM.csv"):
            refs = row["References"].split()
            require(len(refs) == int(row["Quantity"]), p, row)
            mpn = row["Manufacturer_Part_Number"]
            dst = groups.setdefault(mpn, dict(row, References="", Quantity=0))
            require(all(dst[k] == row[k] for k in ("Manufacturer","Description","Package")), mpn)
            dst["Quantity"] += len(refs)
            dst["References"] = " ".join([dst["References"], *(f"P{p}_{r}" for r in refs)]).strip()
        for row in bom.rows(unit/"SMT_POS.csv"):
            # The supplied CPL uses +Y up, unlike native board coordinates.
            x, y, angle = (float(row[k]) for k in ("X_mm","Y_mm","Rotation_deg"))
            if p == "2":
                x, y, angle = 123-x, -238-y, (angle+180) % 360
            else:
                x, y = x+95, y+25
            row.update(Ref=f'P{p}_{row["Ref"]}', X_mm=f"{x:.6f}", Y_mm=f"{y:.6f}", Rotation_deg=f"{angle:.6f}")
            positions.append(row)
    require(len(groups)==21 and len(positions)==82, "02 panel SMT")
    return list(groups.values()), positions


def csv_files():
    groups, positions = placement_data()
    return {"SMT_BOM.csv":csv_bytes(groups), "SMT_POS.csv":csv_bytes(positions)}


def tags(parent, key):
    return [q for q in parent if isinstance(q,list) and str(q[0]) == key]


def uid(key):
    return str(uuid5(NAMESPACE_URL, "emc-r5/02/panel/"+key))


def profile():
    # R1 slot ends leave a 3 mm web at the centre of each 5 mm tab.
    edges = [(0,0,108,0), (110,0,236,0), (236,0,236,213), (236,213,110,213),
             (108,213,0,213), (0,213,0,0)]
    for a,b in zip([0]+[t+2.5 for t in TABS], [t-2.5 for t in TABS]+[213]):
        edges.extend([(108,a,108,b), (110,b,110,a)])
        if a:
            edges.append((108,a,109,a-1,110,a))
        if b != 213:
            edges.append((110,b,109,b+1,108,b))
    return edges


def make_board():
    import sexpdata as sx

    def decorate(item, p):
        key = str(item[0])
        if key == "uuid":
            item[1] = uid(p+"/"+item[1])
        elif key == "net" and item[1]:
            item[1] = f"/P{p}/"+item[1].lstrip("/")
        for child in item:
            if isinstance(child,list):
                decorate(child,p)

    def turn(at):
        at[3:] = [((at[3] if len(at)>3 else 0) + 180) % 360]

    keep = {"version","generator","generator_version","general","paper","title_block","layers","setup"}
    out = []
    refs = {r["Ref"]:r for r in placement_data()[1]}
    for p, board in SOURCES.items():
        source = sx.loads(board.read_text(encoding="utf8"),nil=None,true=None)
        if not out:
            out = [source[0]]+[deepcopy(q) for q in source[1:] if str(q[0]) in keep]
            tags(tags(out,"title_block")[0],"title")[0][1] = "02 ISN / 2P left 180 deg, 4P right / 2 mm route"
        for field in ("general","layers","setup"):
            require(tags(source,field)==tags(out,field), "ISN stack or setup",field)
        rect, = tags(source,"gr_rect")
        require(tags(rect,"layer")[0][1]=="Edge.Cuts" and tags(rect,"start")[0][1:]==[15,25] and
                tags(rect,"end")[0][1:]==[123 if p=="2" else 141,238], "outline",p)
        for q in source[1:]:
            kind = str(q[0])
            if kind in keep or kind in ("gr_rect","embedded_fonts"):
                continue
            require(kind in ("footprint","gr_text","gr_line","gr_circle","segment","via","zone"),kind)
            decorate(q,p)
            points = [v for k in ("at","start","end","center") for v in tags(q,k)]
            for poly in tags(q,"polygon")+tags(q,"filled_polygon"):
                points.extend(tags(tags(poly,"pts")[0],"xy"))
            require(points, "missing coordinates", kind)
            for point in points:
                x,y = point[1:3]
                x,y = (123-x,238-y) if p=="2" else (x+95,y-25)
                point[1:3] = [round(x,6),round(y,6)]
            if p=="2" and kind in ("footprint","gr_text"):
                turn(tags(q,"at")[0])
            if kind=="footprint":
                # Local pad centres stay fixed. KiCad stores their orientations in board axes.
                prop = next(t for t in tags(q,"property") if t[1]=="Reference")
                require(tags(prop,"hide"),"silk references must remain local",prop[2])
                ref = prop[2] = f"P{p}_"+prop[2]
                q[:] = [v for v in q if not (isinstance(v,list) and str(v[0])=="path")]
                if p=="2":
                    for elem in tags(q,"property")+tags(q,"pad"):
                        turn(tags(elem,"at")[0])
                if ref in refs:
                    pos = refs.pop(ref)
                    x,y,angle = (tags(q,"at")[0][1:]+[0])[:3]
                    require(abs(x-float(pos["X_mm"]))<1e-6 and abs(y+float(pos["Y_mm"]))<1e-6 and
                            (angle-float(pos["Rotation_deg"]))%360==0 and tags(q,"layer")[0][1]=="F.Cu",
                            ref,"panel placement")
                if ref.endswith("_J10"):
                    require(points[0][1:3]==([0,172.65] if p=="2" else [236,40.35]),ref,"SMA edge")
            out.append(q)
    require(not refs, "CPL unmatched",refs)
    require([len(tags(out,k)) for k in ("footprint","via","segment","zone")]==[150,200,422,28],"CAD counts")
    for i,coords in enumerate(profile()):
        x1,y1,*mid,x2,y2 = coords
        middle = f"(mid {mid[0]} {mid[1]})" if mid else ""
        shape = "gr_arc" if mid else "gr_line"
        out.append(sx.loads(f'({shape} (start {x1} {y1}) {middle} (end {x2} {y2}) (stroke (width 0.05) '
                            f'(type default)) (layer "Edge.Cuts") (uuid "{uid(str(i))}"))'))
    return out


def build(work,cli):
    import sexpdata as sx
    folder = work/"board"
    folder.mkdir(parents=True,exist_ok=True)
    target = folder/(NAME+".kicad_pcb")
    board = make_board()
    target.write_text(sx.dumps(board),encoding="utf8")
    unit = SOURCES["2"]
    shutil.copyfile(unit.with_suffix(".kicad_pro"),target.with_suffix(".kicad_pro"))
    shutil.copyfile(unit.parent/"fp-lib-table",folder/"fp-lib-table")
    shutil.copytree(ISN/"Split.pretty",work/"Split.pretty",dirs_exist_ok=True)

    def kicad(*args,source=target):
        subprocess.run([cli,"pcb",*args,source], check=True,stdout=subprocess.DEVNULL)

    for mode, extra in (("saved",[]),("refill",["--refill-zones"])):
        report = work/(mode+".json")
        kicad("drc","--all-track-errors",*extra,"--format","json","-o",report)
        drc = json.loads(report.read_text(encoding="utf8"))
        require(not drc["violations"] and not drc["unconnected_items"], "panel DRC", mode,
                Counter(r["type"] for r in drc["violations"]),len(drc["unconnected_items"]))
    with TemporaryDirectory(dir=work) as sub:
        base = Path(sub)
        # Preserve the library pads for DRC. Suppress DNP paste only in the stencil plot.
        stencil = deepcopy(board)
        mounted = {r["Ref"] for r in placement_data()[1]}
        for fp in tags(stencil,"footprint"):
            if tags(fp,"property")[0][2] not in mounted:
                for pad in tags(fp,"pad"):
                    layers = tags(pad,"layers")[0]
                    if "F.Paste" in layers:
                        layers.remove("F.Paste")
        paste_src = base/target.name
        paste_src.write_text(sx.dumps(stencil),encoding="utf8")
        layers = "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts"
        for path,layer,source in [(base/"fab",layers,target),(base/"paste","F.Paste",paste_src)]:
            path.mkdir()
            kicad("export","gerbers","--subtract-soldermask","--no-protel-ext","--layers",layer,"-o",path,source=source)
        kicad("export","drill","--excellon-separate-th","-o",base/"fab")
        files = {f.name:f.read_bytes() for f in (base/"fab").iterdir()}
        job = NAME+"-job.gbrjob"
        spec = json.loads(files[job])
        # Gerber job size uses the profile centreline rather than the plotting pen.
        spec["GeneralSpecs"]["Size"] = {"X":236.0, "Y":213.0}
        files[job] = (json.dumps(spec,indent=2)+"\n").encode()
        binary = io.BytesIO()
        with ZipFile(binary,"w") as bundle:
            for name,raw in sorted(files.items()):
                bundle.writestr(ZipInfo(name),raw,compress_type=ZIP_DEFLATED)
        data = {PCB:binary.getvalue(),STENCIL:next((base/"paste").glob("*.gbr")).read_bytes(),**csv_files()}
    return board,data


def render(work,cli,board):
    import sexpdata as sx
    from PIL import Image
    from map_assembly import fit
    # Add visual models only to a temporary copy, showing exactly the parts to mount.
    parts = {f'P{p}_'+r["Ref"]:r for p in SOURCES for r in bom.rows(QUOTE/f"02_ISN{p}"/"assembly.csv")
             if r["Method"]=="SMT"}
    for fp in tags(board,"footprint"):
        ref = tags(fp,"property")[0][2]
        if ref in parts:
            fit(fp,"isn"+ref[1],ref[3:],parts.pop(ref),work)
    require(not parts, "missing preview parts", parts)
    preview = work/"SMT.kicad_pcb"
    preview.write_text(sx.dumps(board),encoding="utf8")
    path = work/TOP
    subprocess.run([cli,"pcb","render","--width","2100","--height","1900","--side","top","--quality","high",
                    "--background","transparent","--zoom","1.0","-o",path,preview],
                   check=True,stdout=subprocess.DEVNULL)
    with Image.open(path) as image:
        x,y,right,bottom = image.getbbox()
        require(min(x,y,image.width-right,image.height-bottom)>0, "clipped preview")
    return path.read_bytes()


def to_panel(x,y,p):
    # Independent transform of source CAM in nm. The lower-right corner of 2P becomes (0,0).
    if p=="2":
        return 123000000-x,-238000000-y
    if p=="4":
        return x+95000000,y+25000000
    return x,y


def geometry(raw,p=None):
    """Read the X2 features used in these files, preserving aperture and polarity."""
    text = raw.decode()
    require("%FSLAX46Y46*%" in text and "%MOMM*%" in text,"CAM units")
    apertures = {}
    for code,shape in re.findall(r"%ADD(\d+)([^*]+)\*%",text):
        if shape.startswith("RoundRect,"):
            r,*corners,last = shape.split(",")[1].split("X")
            require(last=="0" and len(corners)==8,"roundrect parameters")
            sign = -1 if p=="2" else 1
            shape = (r,tuple(sorted((sign*float(x),sign*float(y)) for x,y in zip(corners[::2],corners[1::2]))))
        else:
            require(shape.split(",")[0] in ("C","O","R"),"aperture",shape)
        apertures[code] = shape
    features = Counter()
    fill = clear = clockwise = False
    prev = aperture = None
    for row in text.split("G04 APERTURE END LIST*")[1].splitlines():
        if row in ("G36*","G37*"):
            fill = row=="G36*"
        elif row in ("%LPC*%","%LPD*%"):
            clear = row=="%LPC*%"
        elif row in ("G01*","G02*"):
            clockwise = row=="G02*"
        elif row.startswith("D"):
            aperture = apertures[row[1:-1]]
        elif row.startswith("X"):
            x,y,i,j,op = re.fullmatch(r"X(-?\d+)Y(-?\d+)(?:I(-?\d+)J(-?\d+))?D0([123])\*",row).groups()
            point = to_panel(int(x),int(y),p)
            if op=="3":
                features[clear,"flash",aperture,point]+=1
            elif op=="1":
                if i is not None:
                    sign = -1 if p=="2" else 1
                    center = prev[0]+sign*int(i),prev[1]+sign*int(j)
                    require(clockwise, "arc direction")
                    features[clear,"arc",aperture,prev,center,point]+=1
                else:
                    require(not clockwise, "missing arc centre")
                    features[clear,"fill" if fill else aperture,prev,point]+=1
            prev = point
        else:
            require(row in ("","G75*","M02*") or row.startswith(("%TO.","%TD","%TA.")), "CAM mode",row)
    return features


def holes(raw,p=None):
    text = raw.decode()
    require("METRIC" in text and "G90" in text and "G85" not in text,"drill mode")
    specs = dict(re.findall(r"^(T\d+)C([\d.]+)",text,re.M))
    result = Counter()
    for line in text.splitlines():
        if line in specs:
            tool = specs[line]
        elif line.startswith("X"):
            x,y = (round(float(s)*1e6) for s in line[1:].split("Y"))
            result[tool,to_panel(x,y,p)]+=1
    return result


def check_silk(actual, expected):
    # Rotated vector text can round to the adjacent Gerber grid point (1 nm).
    extra = actual-expected
    for feature in (expected-actual).elements():
        clear,pen,a,b = feature
        require(not clear and pen.startswith("C,"),"unexpected silk feature",feature)
        for dx,dy,ex,ey in product((-1,0,1),repeat=4):
            candidate = (clear,pen,(a[0]+dx,a[1]+dy),(b[0]+ex,b[1]+ey))
            if extra[candidate]:
                extra[candidate]-=1
                break
        else:
            raise ValueError(("missing silk stroke",feature))
    require(not sum(extra.values()),"extra silk strokes")


def inspect_cam(data):
    layers = ("F_Cu.gbr","In1_Cu.gbr","In2_Cu.gbr","B_Cu.gbr","F_Mask.gbr","B_Mask.gbr",
              "F_Silkscreen.gbr","B_Silkscreen.gbr","PTH.drl","NPTH.drl","paste")
    expected = {layer:Counter() for layer in layers}
    with ZipFile(QUOTE/"EMC_RFQ_8.zip") as source:
        for p in SOURCES:
            prefix = f"EMC_RFQ_8/02_ISN{p}/02_ISN{p}_"
            with ZipFile(io.BytesIO(source.read(prefix+"PCB.zip"))) as unit:
                for layer in layers:
                    parse = holes if layer.endswith(".drl") else geometry
                    raw = source.read(prefix+"SMT_F_Paste.gbr") if layer=="paste" else unit.read(f"ISN_{p}P-"+layer)
                    expected[layer].update(parse(raw,p))
    with ZipFile(io.BytesIO(data[PCB])) as panel:
        require(panel.testzip() is None and len(panel.namelist())==12,"02 archive")
        prefix = NAME+"-"
        specs = json.loads(panel.read(prefix+"job.gbrjob"))["GeneralSpecs"]
        require(specs["Size"]=={"X":236,"Y":213} and specs["LayerNumber"]==4 and specs["BoardThickness"]==1.6,"02 job")
        edges = Counter()
        for x,y,*mid,x2,y2 in profile():
            a,b = (x*1000000,-y*1000000),(x2*1000000,-y2*1000000)
            if mid:
                edges[False,"arc","C,0.050000",a,(109000000,a[1]),b]+=1
            else:
                edges[False,"C,0.050000",a,b]+=1
        require(geometry(panel.read(prefix+"Edge_Cuts.gbr"))==edges,"panel profile and tabs")
        for layer in layers:
            parse = holes if layer.endswith(".drl") else geometry
            actual = parse(data[STENCIL] if layer=="paste" else panel.read(prefix+layer))
            if layer=="F_Silkscreen.gbr":
                check_silk(actual,expected[layer])
                continue
            diff = (actual-expected[layer])+(expected[layer]-actual)
            require(not diff,layer,"CAM differences",sum(diff.values()),list(diff)[:2])
    require(all(data[name]==raw for name,raw in csv_files().items()), "02 SMT BOM and CPL")
    labels = {r["Ref"] for r in placement_data()[1]}
    require(set(re.findall(r"%TO\.C,([^,*%]+)",data[STENCIL].decode()))==labels and
            sum(expected["paste"].values())==176,"02 paste")
    return {layer:sum(features.values()) for layer,features in expected.items()}


def delivery():
    receipt = json.loads((OUTPUT/"checks.json").read_text(encoding="utf8"))
    require(receipt["source"]==inputs(), "regenerate ISN panel with tools/panel_02.py")
    data = {name:(OUTPUT/name).read_bytes() for name in [PCB, STENCIL, "SMT_BOM.csv","SMT_POS.csv",TOP]}
    require(receipt["files"]=={n:sha256(b).hexdigest() for n,b in data.items()}, "02 export hashes")
    require(inspect_cam(data)==receipt["features"],"02 CAM receipt")
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli",default=shutil.which("kicad-cli") or r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe")
    args = parser.parse_args()
    bom.check()
    work = ROOT/"temp/r5-panel02"
    board,data = build(work,args.cli)
    features = inspect_cam(data)
    data[TOP] = render(work,args.cli,board)
    receipt = {"source":inputs(), "files":{name:sha256(raw).hexdigest() for name,raw in data.items()},
               "panel_mm":[236,213], "left_2P_mm":[108,213], "right_4P_mm":[126,213],
               "slot_mm":2, "tabs_y_down_mm":TABS, "left_rotation_deg":180, "right_rotation_deg":0,
               "DRC_violations":0,"unconnected_items":0,"SMT":82,"features":features}
    OUTPUT.mkdir(parents=True,exist_ok=True)
    for name,raw in data.items():
        (OUTPUT/name).write_bytes(raw)
    (OUTPUT/"checks.json").write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf8")
    delivery()
    print("02 verified: 236 x 213 mm, 5 tabs, 82 SMT. All copper, mask, silk, drills and stencil match 2P + 4P.")


if __name__=="__main__":
    main()
