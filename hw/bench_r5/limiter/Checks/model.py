"""Re-run with Python 3 + numpy and ngspice in PATH. Inputs: exported KiCad XML and frozen geometry extract. No hardware communication."""
import re,json,math,os,hashlib,csv,itertools,tempfile,subprocess,concurrent.futures as futures
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from spice_batch import run_spice
import xml.etree.ElementTree as et
import numpy as np
from collections import defaultdict
checks=Path(__file__).resolve().parent
pad16=os.getenv("R5_M42")=="1"
os.chdir(checks.parent/'RX_M42' if pad16 else checks)
def table(name,head,rows):
 with open(name,'w',newline='',encoding='utf-8-sig')as f:
  w=csv.writer(f,lineterminator='\n');w.writerow(head.split());w.writerows(rows)
def kicad(name,geo):
 root=Path('.') if pad16 else Path('..')/name
 board=root/(name+'.kicad_pcb')
 info=json.load(open(geo+'.json',encoding='utf8'))
 assert hashlib.sha256(board.read_bytes()).hexdigest()==info['board']['sha256']
 assert not any(s['violations']for s in json.load(open(root/'erc.json',encoding='utf8'))['sheets'])
 dr=json.load(open(root/'drc.json',encoding='utf8'))
 assert all(not dr[k] for k in ('violations','unconnected_items','schematic_parity'))
 xml=et.parse(root/(name+'.net.xml'))
 m={z.get('ref'):z.findtext('fields/field[@name="MPN"]')for z in xml.findall('components/comp')}
 ns={i.get('ref')+'.'+i.get('pin'):z.get('name') for z in xml.findall('nets/net')for i in z}
 check={i:k for k,v in info['nets'].items()if k.startswith('/') for i in v['pads']}
 assert {i:k for i,k in ns.items() if k.startswith('/')}==check
 return board,info,xml,m,ns
board,info,xml,m,ns=kicad('RX_M4','pcb')
def parse(txt):
 st=[[]]
 for tok in re.findall(r'"(?:\\.|[^"\\])*"|[^\s()"]+|[()]',txt):
  if tok=='(':st.append([])
  elif tok==')':a=st.pop();st[-1].append(a)
  else:st[-1].append(tok.strip('"'))
 return st[0][0]
def sub(x,k):return [e for e in x if type(e)==list and e[0]==k]
def get(x,k):return sub(x,k)[0]
def xy(x,k):return [float(t) for t in get(x,k)[1:3]]
def pos(x,y):return (round(x,5),round(y,5))
def nodes():
 pcb=parse(board.read_text(encoding='utf8'));refs={};pts=defaultdict(dict);tr=defaultdict(list)
 for e in sub(pcb,'footprint'):
  x,y=xy(e,'at');ref=get(e,'property')[2];ang=-math.radians(float((get(e,'at')+['0'])[3]))
  for p in sub(e,'pad'):
   net=get(p,'net')[1]
   if not net.startswith('/'):continue
   a,b=xy(p,'at');pt=pos(x+a*math.cos(ang)-b*math.sin(ang),y+a*math.sin(ang)+b*math.cos(ang))
   pts[net][pt]=ref+'.'+p[1]
 for seg in sub(pcb,'segment'):
  k=get(seg,'net')[1]
  if not k.startswith('/'):continue
  assert get(seg,'layer')[1]=='F.Cu'
  a=pos(*xy(seg,'start'));b=pos(*xy(seg,'end'));w=float(get(seg,'width')[1])
  pts[k].setdefault(a,None);pts[k].setdefault(b,None);tr[k].append((a,b,w))
 edges=[];cap=[];idx=0
 for k,p in sorted(pts.items()):
  names={}
  for pt,label in p.items():
   idx+=1;names[pt]='n%d'%idx
   if label:refs[label]=names[pt]
  pairs=[]
  for a,b,w in tr[k]:
   line=sorted((math.dist(a,t),t)for t in p if abs(math.dist(a,t)+math.dist(t,b)-math.dist(a,b))<1e-7)
   for (l,u),(r,v)in zip(line,line[1:]):pairs.append((u,v,r-l,w))
  assert {q for edge in pairs for q in edge[:2]}==set(p)
  data=info['nets'][k];rt=data['trace']
  assert abs(sum(i[2]for i in pairs)-rt['total_length_mm'])<.003
  for u,v,h,w in pairs:
   edges.append((names[u],names[v],rt['total_L_nH']*h/rt['total_length_mm'],rt['total_R_dc_ohm']*(h/w)/sum(z/wid for _,_,z,wid in pairs)))
  for pt in p:
   if p[pt]:cap.append((names[pt],data['capacitance']['C_total_pF']/len(data['pads'])))
 return refs,edges,cap
refs,edges,caps=nodes()
assert ns['J1.1']==ns['C1.1']==ns['C3.1']==ns['R1.1']=='/IN_SMA'
if pad16:
 assert ns['J2.1']==ns['R4.2']==ns['R5.1']==ns['R2.1']=='/RF_OUT'
 assert ns['C2.2']==ns['C4.2']==ns['R3.1']==ns['R4.1']=='/PAD_IN'
 assert ns['R3.2']==ns['R5.2']=='GND'
 assert [m[r] for r in ('R3','R4','R5')]==['RC1206FR-0768R1L','RC1206FR-07154RL','RC1206FR-0768R1L']
else:
 assert ns['J2.1']==ns['C2.2']==ns['C4.2']==ns['R2.1']=='/RF_OUT' 
assert ns['C1.2']==ns['C3.2']==ns['C2.1']==ns['C4.1']==ns['D1.3']==ns['D2.3']==ns['D3.1']=='/RF_CLAMP'
assert all(ns[ref]=='GND' for ref in 'J1.2 J2.2 D1.1 D1.2 D2.1 D2.2 D3.2 R1.2 R2.2'.split())
def model(corner='typ',rfscale=1,fault='',split=False):
    # Empirical fit at 25C using two forward-voltage anchors, RS assumed. No TVS avalanche or thermal model.
    d=['* RX4 50-ohm ports. No internal terminations. Shared node 0.', '.subckt RX4 IN OUT']
    if pad16:
        for j in (3,4,5):
            a=refs[f'R{j}.1'];b=refs['R4.2'] if j==4 else '0'
            d+=[f'R{j} {a} p{j} {154 if j==4 else 68.1}',f'Lp{j} p{j} {b} 1n',f'Cp{j} {a} {b} .15p']
    hi=corner=='high';lo=corner=='low'
    for k,(u,v,l,r)in enumerate(edges):
        d += [f'Lt{k} {u} t{k} {l*rfscale:.7f}n',f'Rt{k} t{k} {v} {r:.8f}']
    for k,(a,c)in enumerate(caps):d.append(f'Ct{k} {a} 0 {c/rfscale:.7f}p')
    for j,p in enumerate(('IN','OUT'),1):
        a=refs[f'J{j}.1'];b=refs[f'R{j}.1']
        d+=[f'Lj{j} {p} {a} {0.75*rfscale}n',f'Cj{j} {a} 0 {0.35/rfscale}p',f'R{j} {b} 0 1Meg',f'Cr{j} {b} 0 0.15p']
    for j in range(1,5):
        a,b=[refs[f'C{j}.{i}'] for i in (1,2)]
        if fault==f'C{j}short':d+=[f'Rsc{j} {a} {b} .001']
        elif fault!=f'C{j}open':
            d+=[f'C{j} {a} c{j} {95 if hi else 105 if lo else 100}n',f'Rc{j} c{j} cc{j} .02',f'Lc{j} cc{j} {b} {rfscale}n']
    d+=[f'Ctv {refs["D3.1"]} 0 {1.0 if hi else .8}p']
    for j in [1,2]:
        a=refs[f'D{j}.3']
        if fault==f'D{j}open':continue
        if fault==f'D{j}short':
            d+=[f'Rsd{j} {a} 0 .001'];continue
        v1,v2=(.16,.25)if lo or (split and j==1) else (.32,.41)if hi or split else (.25,.35)
        r=4 if v1==.25 else 3.3
        vt=(v2-v1-.009*r)/math.log(10);Is=.001/math.expm1((v1-.001*r)/vt)
        d+=[f'Ld{j} {a} dl{j} {1.75*rfscale}n',f'Vs{j} dl{j} dd{j} 0',
            f'.model RXBAT{j} D(IS={Is:.10g} RS={r} N={vt/.02569258:.10g} CJO={.35 if hi else .30}p VJ=.5 M=.33 BV=4 IBV=100u TNOM=25)',
            f'D{j}a dd{j} 0 RXBAT{j}',f'D{j}b 0 dd{j} RXBAT{j}']
    return '\n'.join(d+['.ends RX4',''])
def spice(deck):
    with tempfile.TemporaryDirectory()as t:
        p=Path(t);(p/'run.cir').write_text(deck)
        r=run_spice('-b','run.cir',cwd=t,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
        if r.returncode or 'aborted' in r.stdout or not (p/'output.dat').is_file():raise RuntimeError(r.stdout[-1200:])
        return np.loadtxt(p/'output.dat',ndmin=2)
def ac(m,rev=False,sw='lin 10786 150k 108Meg'):
    k='out in'if rev else'in out'
    return spice(f"""M4 small signal
{m}
.temp 25
Vsrc gen 0 AC 2
Rsrc gen in 50
Rout out 0 50
Xrx {k} RX4
.control
set wr_singlescale
set numdgt=13
ac {sw}
let refl = v(in)-1
wrdata output.dat real(refl) imag(refl) real(v(out)) imag(v(out))
quit
.endc
.end
""")
def stats(s):
    fr=s[:,0];g=s[:,1]+1j*s[:,2];t=s[:,3]+1j*s[:,4];z=50*(1+g)/(1-g)
    loss=-20*np.log10(abs(t));rl=-20*np.log10(abs(g))
    return fr,loss,rl,z
if __name__=='__main__':
    a=model();s=ac(a);r=ac(a,True);assert abs(s[0,3])>(0.14 if pad16 else 0.8) and np.max(abs(s[:,3:5]-r[:,3:5]))<1e-7
    f,l,b,z=stats(s)
    print('Loss',min(l),max(l),'RL',min(b),'Z30',z[np.argmin(abs(f-30e6))])
    Path('RX4.lib').write_text(a)
    np.savetxt('S.csv',np.column_stack((s,r[:,1:3])),fmt=['%.0f']+['%.12g']*6,delimiter=',',comments='',header='Hz,S11_re,S11_im,S21_re,S21_im,S22_re,S22_im')

def export_variants(folder):
    folder=Path(folder).resolve()
    folder.mkdir(parents=True,exist_ok=True)
    for co,scale,fn in [('typ',.8,'typ08'),('typ',1.25,'typ125'),('low',1,'low10'),('high',1,'high10')]:
        a=model(co,scale);s=ac(a);r=ac(a,True)
        assert np.max(abs(s[:,3:5]-r[:,3:5]))<1e-7
        np.savetxt(folder/(fn+'.csv'),np.column_stack((s,r[:,1:3])),fmt=['%.0f']+['%.12g']*6,delimiter=',',comments='',header='Hz,S11_re,S11_im,S21_re,S21_im,S22_re,S22_im')
