"""Confirm reference methods, exact assembly MPNs, static pad geometry and dimensional worksheet."""
import collections,csv,hashlib,math,re
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def sexp(text):
    stack=[[]]
    for token in re.findall(r'"(?:\\.|[^"\\])*"|[^\s()"]+|[()]',text):
        if token=='(':
            child=[];stack[-1].append(child);stack.append(child)
        elif token==')':stack.pop()
        else:stack[-1].append(token.strip('"'))
    assert len(stack)==1 and len(stack[0])==1
    return stack[0][0]
def allof(e,key):return [x for x in e if isinstance(x,list) and x[0]==key]
def get(e,key):return next(iter(allof(e,key)),[])
def pt(e,key='at'):return tuple(map(float,get(e,key)[1:3]))
def props(e):return {p[1]:p[2] for p in allof(e,'property')}
def read(file):return list(csv.DictReader(file.open(encoding='utf-8-sig')))
def padset(fp):return {x[1]:x for x in allof(fp,'pad')}
def net(fp,pin):return get(padset(fp)[str(pin)],'net')[1].lstrip('/')
def verify(k):
    board='ISN_'+str(k)+'P'; folder=ROOT/board
    pcb=folder/(board+'.kicad_pcb')
    sch=folder/(board+'.kicad_sch')
    d=sexp(pcb.read_text())
    s=sexp(sch.read_text())
    parts={props(e)['Reference']:e for e in allof(s,'symbol')}
    fps={props(e)['Reference']:e for e in allof(d,'footprint')}
    included={r for r,f in fps.items() if 'exclude_from_bom' not in get(f,'attr')}
    rows=read(folder/'assembly.csv')
    spec={r['ref']:r for r in rows}
    bom={r['ref']:r for r in read(folder/'BOM.csv')}
    wound=read(folder/'winding.csv')
    assert len(rows)==len(spec) and set(spec)==included==set(bom)==set(parts)
    count=collections.Counter(r['method'] for r in rows)
    frame=allof(d,'gr_rect')[0]
    x0,y0=pt(frame,'start');x1,y1=pt(frame,'end')
    assert (x1-x0,y1-y0)==(108 if k==2 else 126,213)
    vias=allof(d,'via')
    gaps=[];mech=[];paste=0;skipped=0;ann=[];j10gap=[]
    for r,f in fps.items():
        x,y=pt(f);assert len(get(f,'at'))==3
        if r not in included:
            assert r.startswith('MH')
        else:
            code=spec[r]['mpn'];method=spec[r]['method']
            if method in ('SMT','HAND'):
                assert code and code==props(parts[r])['MPN']==props(f)['MPN']==bom[r]['candidate_or_spec'],r
            assert (method=='DNP')==('dnp' in get(f,'attr'))==(bom[r]['fitted_RJ']=='0'),r
            assert (method=='SMT')==('smd' in get(f,'attr') and r not in ('C55','J10'))
            assert abs(x-x0-float(bom[r]['x_mm']))<1e-5 and abs(y-y0-float(bom[r]['y_mm']))<1e-5
        for p in allof(f,'pad'):
            dx,dy=pt(p);u,v=x+dx,y+dy
            w,h=pt(p,'size')
            if p[2]=='smd':
                if any(a.endswith('.Paste') for a in get(p,'layers')):
                    if method=='SMT':paste+=1
                    else:assert r=='C55';skipped+=1
                else:assert r=='J10'
                for via in vias:
                    cx,cy=pt(via)
                    distance=math.hypot(max(abs(cx-u)-w/2,0),max(abs(cy-v)-h/2,0))
                    gaps.append((distance-float(get(via,'drill')[1])/2,r))
                    if r=='J10':j10gap.append(distance-float(get(via,'size')[1])/2)
            else:
                drill=float(get(p,'drill')[1])
                if p[2]=='thru_hole':ann.append((min(w,h)-drill)/2)
                if y-y0<=79.8 and v-y0<=80:
                    mech.append((r,p[1],round(u-x0,4),round(v-y0,4),drill))
    assert len(wound)==2*k and len(set(r['line'] for r in wound))==2*k
    for r in wound:
        n=r['line']
        assert net(fps['J1'],n)==net(fps['T1'],'J'+n)
        assert net(fps['J5'],n)==net(fps['T3'],'J'+n)
        assert r['T1 start RJ / TB']=='J'+n+' / B'+n and r['T1 finish']=='P'+n
        assert net(fps['T1'],'P'+n)==net(fps['T2'],'I'+n)
        for key,xf,prefix in [('CMC in','T2','O'),('CMC out','T3','P')]:
            label,pin=r[key].split('.')
            assert net(fps[xf],prefix+n)==net(fps[label],pin)
    assert [net(fps['SW1'],str(i)) for i in range(1,10)]==['SH','RF','DAT','DAT','DUMMY','SH','SLED','IND5','DLED']
    assert [net(fps['D'+str(i)],'1') for i in range(80,84)]==['IND5','IND0','IND0','IND0']
    assert [net(fps[f],'SH') for f in ['J1','J5']]==['ES','GND']
    expected=[(r['ref'],r['pin'],float(r['x_mm']),float(r['y_mm']),float(r['drill_mm']))for r in read(ROOT/'results/t1_geometry.csv')if int(r['pairs'])==k]
    assert sorted(mech)==sorted(expected)
    assert skipped==2 and min(j10gap)>0
    assert min(gaps)[0]>0, min(gaps)
    return dict(board=board,pcb_sha256=hashlib.sha256(pcb.read_bytes()).hexdigest(),
        sch_sha256=hashlib.sha256(sch.read_bytes()).hexdigest(),assembly_sha256=hashlib.sha256((folder/'assembly.csv').read_bytes()).hexdigest(),
        x_mm=x1-x0,y_mm=y1-y0,refs=len(rows),**{key:count[key] for key in ['SMT','HAND','DNP','MECH']},
        paste_pads_smt=paste,exclude_C55=skipped,worksheet_holes=len(mech),vias=len(vias),
        min_track_mm=min(float(get(x,'width')[1]) for x in allof(d,'segment')),min_PTH_radial_ring_mm=round(min(ann),4),
        min_via_drill_to_SMD_rect_mm=round(min(gaps)[0],4),J10_via_copper_to_pad_mm=round(min(j10gap),4))
if __name__=='__main__':
    report=[verify(2),verify(4)]
    with (ROOT/'results/assembly_checks.csv').open('w',newline='')as out:
        w=csv.DictWriter(out,fieldnames=report[0],lineterminator='\n')
        w.writeheader();w.writerows(report)
    for r in report:print(r['board'],r['refs'],'references OK')
