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
def check_isolation_layout(k,d,fps,folder,y0):
    # Only the rear copper can cross the data lanes. Both inner GND pours stay intact here.
    assert 'H1' not in fps and not set(fps).intersection({'MH19','MH20','MH21','MH22'})
    opts=read(folder/'options.csv')
    assert all(row['ref']!='H1' for row in opts)
    covers={row['ref']:(row['value'],row['qty']) for row in opts if row['ref'].startswith('SW1 ')}
    assert covers=={'SW1 washer':('pgb 009021N00006000185','1'),'SW1 cap':('Caplugs VC-687-16','1')}
    parts={r['mpn']:r for r in read(ROOT/'part_sources.csv')}
    for item in ('009021N00006000185','VC-687-16'):
        assert parts[item][f'qty_{k}P']=='1' and parts[item][f'refs_{k}P']=='SW1'
    y=y0+123.5
    fence=[v for v in allof(d,'via') if pt(v)[1]==y]
    assert len(fence)==(10 if k==2 else 12)
    assert all(get(v,'net')[1]=='/GND' and float(get(v,'drill')[1])==0.35 for v in fence)
    xs=sorted(pt(v)[0] for v in fence)
    spans=list(zip(xs,xs[1:]))
    assert all(0 < round(b-a,2) <= 14.8 for a,b in spans)
    def copper(layer):
        return sorted(tuple(sorted((pt(t,'start')[0],pt(t,'end')[0]))) for t in allof(d,'segment')
                      if get(t,'layer')[1]==layer and get(t,'net')[1]=='/GND' and
                      float(get(t,'width')[1])==1 and pt(t,'start')[1]==pt(t,'end')[1]==y)
    assert copper('B.Cu')==spans
    windows=[(a,b) for a,b in spans if round(b-a,2)==14.8]
    assert len(windows)==k and copper('F.Cu')==[ab for ab in spans if ab not in windows]
    lanes=sorted(pt(t,'start')[0] for t in allof(d,'segment') if get(t,'layer')[1]=='F.Cu'
                 and get(t,'net')[1].startswith('/M') and min(pt(t,'start')[1],pt(t,'end')[1])<y
                 and max(pt(t,'start')[1],pt(t,'end')[1])>y and pt(t,'start')[0]==pt(t,'end')[0])
    assert lanes==[x for a,b in windows for x in (round(a+4.9,2),round(b-4.9,2))]

def verify(k):
    board='ISN_'+str(k)+'P'; folder=ROOT/board
    pcb=folder/(board+'.kicad_pcb')
    sch=folder/(board+'.kicad_sch')
    d=sexp(pcb.read_text(encoding='utf8'))
    s=sexp(sch.read_text(encoding='utf8'))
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
    check_isolation_layout(k,d,fps,folder,y0)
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
    # A library refresh must not restore the old drill pattern.
    switch=sexp((ROOT/'Split.pretty/NKK_3PDT.kicad_mod').read_text(encoding='utf8'))
    for fp in [switch,fps['SW1']]:
        pads=padset(fp)
        assert len(allof(fp,'pad'))==9 and set(pads)==set('123456789')
        for i in range(9):
            p=pads[str(i+1)]
            assert p[2]=='thru_hole' and pt(p)==((i//3-1)*4.8,(i%3-1)*4.7)
            assert pt(p,'size')==(2.55,2.55) and float(get(p,'drill')[1])==1.9
    # The two shield blocks face opposite edges.
    for ref,dx,shield in [('J4',-5.08,'ES'),('J8',5.08,'GND')]:
        pads=padset(fps[ref])
        assert pt(pads['1'])==(0,0) and pt(pads['2'])==(dx,0)
        assert net(fps[ref],1)==shield and net(fps[ref],2).startswith('unconnected-')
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
