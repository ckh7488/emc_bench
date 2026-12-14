"""Recheck M2.3 CAD, purchase rows, assembly and stored offline results. Run without -O."""
import argparse
from collections import Counter
import hashlib
import json
from itertools import product
from pathlib import Path

from model import HERE, PARENT, OUT, BASE, EXPECTED, rows, save, cases, np
from check_assembly import parse, first, items, check_silk, CAD


def indexed(path, field):
    records=rows(path)
    index={r[field]:r for r in records}
    assert len(index)==len(records)
    return index


def parts(doc, kind):
    return {first(obj,"property")[2]:obj for obj in items(doc,kind)}


def props(obj):
    return {p[1]:p[2] for p in items(obj,"property")}


def copper(part):
    # Solder paste selection is the only permitted change to the pads.
    for pad in items(part,"pad"):
        layers=first(pad,"layers")
        if "F.Paste" in layers:
            layers.remove("F.Paste")
    return [first(part,k) for k in ("at","layer")] + items(part,"pad")


def assembly(pos=None):
    hashes=json.loads((PARENT/"checksums.json").read_text(encoding="utf8"))
    for path in [PARENT/f for f in ("replay.py","input.json","transient.inc")]+[
            PARENT.parent/"limiter/Checks"/f for f in ("RX4.lib","S.csv")]:
        assert hashlib.sha256(path.read_bytes()).hexdigest()==hashes[path.name],path
    previous=CAD/"lisn_main.kicad_pcb"
    assert hashlib.sha256(previous.read_bytes()).hexdigest()==BASE["provenance"]["sha256"]["hw/lisn/lisn_m22/lisn_main.kicad_pcb"]
    baseline,board=parse(previous),parse(HERE/previous.name)
    for k in ("segment","arc","via","zone","net","gr_line","gr_arc","gr_rect"):
        assert items(baseline,k)==items(board,k),k
    assert (CAD/"lisn_main.kicad_dru").read_bytes()==(HERE/"lisn_main.kicad_dru").read_bytes()
    before,fp=[parts(doc,"footprint") for doc in (baseline,board)]
    sch=parts(parse(HERE/"lisn_main.kicad_sch"),"symbol")
    bom=indexed(HERE/"BOM.csv","Ref")
    prev=indexed(CAD/"BOM.csv","Ref")
    build=indexed(HERE/"assembly.csv","ref")
    expected={r:v for keys,v in EXPECTED.items() for r in keys.split()}
    assert {r for r in prev if prev[r]!=bom[r]}==set(expected)
    assert len(fp)==len(items(board,"footprint"))==118
    assert before.keys()==fp.keys()==bom.keys()==build.keys()==prev.keys()
    assert {k for k in sch if not k.startswith("#")}==set(bom)
    smt={r:q["mpn"] for r,q in build.items() if q["method"]=="SMT"}
    coords=indexed(HERE/"SMT_POS.csv","Ref")
    assert set(coords)==set(smt)
    original_pos=indexed(pos,"Ref") if pos else None
    if pos:
        assert set(original_pos)==set(smt)
    manual=rows(PARENT/"hand_parts.csv")
    paste=Counter()
    for r,obj in fp.items():
        p,s,b=props(obj),props(sch[r]),bom[r]
        assert obj[1]==b["Footprint"]==s["Footprint"],r
        assert p["Value"]==s["Value"]==b["Value"],r
        assert p.get("MPN","")==s.get("MPN","")==b["MPN_if_specified"],r
        assert first(sch[r],"dnp")[1]==b["KiCad_DNP"],r
        assert ("dnp" in first(obj,"attr",[]))==(b["KiCad_DNP"]=="yes"),r
        if r in expected:
            assert (b["Value"],b["MPN_if_specified"])==expected[r]
            assert build[r]["method"]==("SMT" if expected[r][1] else "DNP")
        if r in smt:
            assert smt[r]==b["MPN_if_specified"]
            x,y,*ang=map(float,first(obj,"at")[1:])
            c=coords[r]
            assert c["MPN"]==smt[r] and c["Package"]==obj[1].split(":")[-1] and c["Side"]=="top",r
            assert (x,-y,(ang or [0])[0])==tuple(float(c[k]) for k in ("X_mm","Y_mm","Rotation_deg"))
            if pos:
                v=original_pos[r]
                assert v["Val"]==b["Value"] and v["Package"]==c["Package"] and v["Side"]=="top"
                assert (x,-y,(ang or [0])[0])==tuple(float(v[k]) for k in ("PosX","PosY","Rot")),r
        if build[r]["method"]=="HAND":
            assert any(r in q["refs"].split() and build[r]["mpn"]==q["mpn"] for q in manual)
        for pad in items(obj,"pad"):
            layers=first(pad,"layers")
            assert "B.Paste" not in layers
            if "F.Paste" in layers:
                paste[r]+=1
        assert copper(obj)==copper(before[r]),r
    assert set(paste)==set(smt) and sum(paste.values())==167
    assert Counter(a["method"] for a in build.values())==dict(SMT=69,HAND=25,DNP=9,MECH=15)
    for filename,mpn,qty,refs in (("smt_sources.csv","mpn","qty","refs"),
                                  ("SMT_BOM.csv","Manufacturer_Part_Number","Quantity","References")):
        src=indexed(HERE/filename,mpn)
        assert len(src)==len(set(smt.values()))==31
        assert all(len(a[refs].split())==int(a[qty]) for a in src.values())
        assert sum(int(a[qty]) for a in src.values())==len(smt)
        assert {r:k for k,a in src.items() for r in a[refs].split()}==smt
    print("Unchanged copper and pad holes. 118 locations, 69 SMT, 31 MPN, 167 front paste openings.")


def rf():
    ac=rows(OUT/"ac.csv")
    direct=[r for r in ac if r["mode"] in ("+","-")]
    diag=[r for r in ac if r["mode"] in ("CM","DM")]
    keys={name for name,*_ in cases()}
    terms=("J5_50R","05A","05A_5ns")
    required=set(product(keys,("5","50"),("J3","J4"),("+","-"),terms))
    for r in direct:
        k,u,j,m,t=[r[x] for x in ("case","uH","terminal","mode","end")]
        required.remove((k,u,j,m,t))
        assert int(r["points"])==(10786 if u=="5" else 2986)
        if t=="J5_50R":
            assert float(r["loss_to_30_dB"])<=1
            assert u=="50" or float(r["loss_above_30_dB"])<=2
        if u=="50":
            assert float(r["max_phase_deg"])<=11.5 and float(r["iso_dB"])>=40
        # Retain the failing sensitivity experiment. It cannot qualify a board.
        if k=="geometry1" and u=="5":
            assert r["status"]=="FAIL" and float(r["max_Z_pct"])>20
        else:
            assert r["status"]=="PASS" and float(r["max_Z_pct"])<=20
    assert not required and len(direct)+len(diag)==len(ac)
    assert len(diag)==48 and all(q["status"]=="DIAG" for q in diag)
    summary=[]
    for prefix in dict.fromkeys(k[:4] if k.startswith(("mix_","end_")) else k for k,*_ in cases()):
        for u in ("5","50"):
            group=[r for r in direct if r["uH"]==u and (r["case"]==prefix or
                   (prefix in ("mix_","end_") and r["case"].startswith(prefix)))]
            j5=[r for r in group if r["end"]=="J5_50R"]
            def extreme(field,sub=group,fun=max):
                return fun((float(q[field]) for q in sub if q[field]),default="")
            summary.append(dict(case=prefix,uH=u,paths=len(group),fail=sum(r["status"]=="FAIL" for r in group),
                J5_min_dB=extreme("loss_min_dB",j5,min),J5_to30_max_dB=extreme("loss_to_30_dB",j5),
                J5_above30_max_dB=extreme("loss_above_30_dB",j5),max_Z_pct=extreme("max_Z_pct"),
                max_phase_deg=extreme("max_phase_deg") if u=="50" else "",
                min_iso_dB=extreme("iso_dB",group,min)))
    save("summary.csv",summary)
    cross=rows(OUT/"spice_delta.csv")
    assert len(cross)==16
    for q in cross:
        assert all(0<=float(q[k])<.001 for k in ("loss_dB","Z_ohm","Z_pct","phase_deg","isolation_dB") if q[k])
    print(len(direct),"AC results, 12 untrimmed 5 uH geometry1 failures retained. 48 modal diagnostics.")


def transients():
    s,e,f=[rows(OUT/name) for name in ("sine.csv","events.csv","refined.csv")]
    assert len(s)==64 and len(e)==112 and f
    assert max(abs(float(r["delta_last_4_cycles_dB"])) for r in s)<.01
    assert all(np.isfinite(float(r["load_mVpk"])) for r in s+e+f)
    for r in f:
        assert int(r["step_ns"])==5
        for k,floor in (("DUT_max_V",.001),("load_mVpk",.01),("BAT_max_mApk",.01)):
            assert abs(float(r["delta_"+k]))<=floor+.01*float(r[k]),(r,k)
    invalid=[r for r in e if r["valid_load"]=="0"]
    assert len(invalid)==2 and all(float(r["DUT_min_V"])<0 for r in invalid)
    print(len(s),"tones,",len(e),"events including",len(invalid),"invalid load cases,",len(f),
          "step refinements. Physical protection NOT qualified.")


def location():
    cable=rows(OUT/"cable.csv")
    moved=rows(OUT/"moved_corners.csv")
    events=rows(OUT/"clamp_events.csv")
    assert len(cable)==11*3*8*22 and len(moved)==88*8*3
    assert len(events)==55 and len(rows(OUT/"clamp_ac.csv"))==30
    assert all(q["status"]=="PASS" for q in moved)
    failed=[r for r in cable if r["passed"]=="0"]
    assert failed and all(r["clamp"]=="J1" and r["uH"]=="5" and float(r["C14_C15_pF"])==0
                          and float(r["max_Z_pct"])>20 for r in failed)
    assert all(r["valid_load"]=="1" for r in events)
    for fine in (r for r in events if r["cable_sections"]=="16"):
        coarse,=[r for r in events if r["cable_sections"]=="8" and r["C14_C15_pF"]=="0"
                 and all(r[k]==fine[k] for k in ("clamp","V","A","kind","uH","edge_us","DUT_uF"))]
        for k in ("J5_mVpk","J1_mVpk","load_mVpk","BAT_max_mApk","DUT_max_V"):
            assert np.isclose(float(coarse[k]),float(fine[k]),rtol=.001,atol=.001)
    print(len(cable),"cable cases,",len(failed),"failures without retuning. With 6.8 pF:",
          len(moved),"corner results in limits. Model only.")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--pos",type=Path,help="KiCad front SMD-only position CSV, no DNP")
    parser.add_argument("--silk",type=Path,help="KiCad 10.0.8 board-area combined silk SVG")
    args=parser.parse_args()
    assembly(args.pos)
    if args.silk:
        check_silk(args.silk)
    rf()
    transients()
    location()
