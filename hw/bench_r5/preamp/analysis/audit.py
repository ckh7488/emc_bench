"""KiCad 10 pcbnew + CLI. Run against the review files. No in-place update of design sources."""
import xml.etree.ElementTree as ET
import shutil,subprocess,tempfile,sys,csv,json,math,collections
from pathlib import Path
import pcbnew as k
R=Path(__file__).resolve().parents[1]; V=R/'verify';V.mkdir(exist_ok=True)
p=R/'kicad'/'Preamp_GALI74';pcb=p.with_suffix('.kicad_pcb');sch=p.with_suffix('.kicad_sch')
def run(args):
 subprocess.run(['kicad-cli',*map(str,args)],cwd=R,check=True)
def out(name,cols,rows):
 with (V/name).open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f); w.writerow(cols.split());w.writerows(rows)
with tempfile.TemporaryDirectory() as tmp:
 t=Path(tmp)/'net.xml'
 run(['sch','export','netlist','--format','kicadxml','-o',t,sch])
 e=ET.parse(t)
 run(['sch','erc','--severity-all','--exit-code-violations','-o','verify/erc.rpt',sch])
 run(['pcb','drc','--refill-zones','--all-track-errors','--schematic-parity','--severity-all','--exit-code-violations','-o','verify/drc.rpt',pcb])
 # Isolated, stricter hole-to-copper check. This does not edit the delivered project rules.
 alt=Path(tmp)/'diag';shutil.copytree(p.parent,alt)
 q=alt/p.with_suffix('.kicad_pro').name
 settings=json.loads(q.read_text())
 assert settings['board']['design_settings']['rules']['min_hole_clearance']==.2
 settings['board']['design_settings']['rules']['min_hole_clearance']=.25
 q.write_text(json.dumps(settings))
 run(['pcb','drc','--refill-zones','--all-track-errors','--severity-all','-o','verify/diagnostic_025.rpt',alt/pcb.name])
b=k.LoadBoard(str(pcb))
# Use Edge.Cuts center lines. KiCad graphic bbox includes the 50 um plotting stroke.
ends=[tuple(c) for obj in b.GetDrawings() if obj.GetLayer()==k.Edge_Cuts for c in (obj.GetStart(),obj.GetEnd())]
assert len(ends)==14
dims=[round((max(ax)-min(ax))/1e6,4) for ax in zip(*ends)]
assert dims==[110,110],dims
def pt(a):return tuple(round(x/1e6,6) for x in a)
def mm(xy):return k.VECTOR2I(*(round(x*1e6) for x in xy))
def ref(t):return t.GetNetname().lstrip('/')
schmap={(j.get('ref'),j.get('pin')):n.get('name').lstrip('/') for n in e.findall('.//net') for j in n}
comps={c.get('ref'):c for c in e.findall('./components/comp')}
bom={r['ref']:r for r in csv.DictReader((R/'BOM.csv').open(encoding='utf-8-sig'))}
tp={'TP'+str(i) for i in range(1,7)}
assert set(comps)==set(bom)|tp
fp={f.GetReference():f for f in b.GetFootprints()}; assert set(fp)-set(comps)=={'H1','H2','H3','H4'}
conn={};coords=[];foot=[]
for r in sorted(comps):
 f=fp[r];q=comps[r]
 m=q.findtext('fields/field[@name="MPN_candidate"]')
 if r in tp:assert f.IsExcludedFromBOM() and f.GetFPIDAsString()=='P16:DC_Test_2mm'
 else:assert m==f.GetFieldText('MPN_candidate')==bom[r]['mpn_candidate'],(r,m,f.GetFieldText('MPN_candidate'),bom[r]['mpn_candidate'])
 assert q.findtext('footprint')==f.GetFPIDAsString() and q.findtext('value')==f.GetValue(),r
 assert f.GetPath().AsString().endswith('/'+q.findtext('tstamps')),r
 assert not f.IsDNP() and (r in tp or bom[r]['fit']=='FIT')
 coords.append([r,f.GetValue(),m,f.GetFPIDAsString(),*pt(f.GetPosition()),f.GetOrientationDegrees(),f.GetLayerName()])
 for a in f.Pads():
  if not a.GetNumber():continue
  key=(r,a.GetNumber()); n=ref(a); assert schmap[key]==n,(key,schmap[key],n)
  conn[key]=n
  foot.append([r,key[1],n,*pt(a.GetPosition()),*pt(a.GetSize()),a.GetOrientationDegrees()])
assert schmap==conn
expected={'U9':{'1':'VBUS_RAW','2':'GND','3':'VBUS_RAW','4':'unconnected-(U9-NC-Pad4)','5':'VPROT'},'U8':{'1':'RF_IN','2':'GND','3':'RF_DC','4':'GND'},'K1':{'6':'PROBE','20':'BYPASS','14':'AMP_IN'},'K2':{'6':'RECEIVER','20':'BYPASS','14':'AO4'},'C29':{'1':'RF_DC','2':'AMP_OUT'},'L8':{'1':'AMP_OUT','2':'RF_MATCH'},'L7':{'1':'RF_MATCH','2':'EQ'},'R34':{'1':'EQ','2':'GND'},'C30':{'1':'VBUS_RAW','2':'GND'},'C31':{'1':'VPROT','2':'GND'},'FB1':{'1':'VPROT','2':'V5'}}
expected.update({'L9':{'1':'AMP_IN','2':'IN_MATCH'},'R33':{'1':'IN_MATCH','2':'GND'},'C28':{'1':'IN_MATCH','2':'RF_IN'}})
assert {(r,pin) for (r,pin),n in conn.items() if n=='AMP_IN'}=={('K1','14'),('L9','1')}
assert {(r,pin) for (r,pin),n in conn.items() if n=='IN_MATCH'}=={('L9','2'),('R33','1'),('C28','1')}
for r,n in zip(sorted(tp),'GND V9 POST BOOST V5 GND'.split()):expected[r]={'1':n}
for r in ('R35','C32'):expected[r]={'1':'RF_MATCH','2':'RF_EQ'}
assert {r for (r,pin),n in conn.items() if n=='RF_EQ'}=={'D3','D4','R35','C32','R36','R37'}
assert {r for (r,pin),n in conn.items() if n=='AO4'}=={'R39','R38','K2'}
assert {(r,pin) for (r,pin),n in conn.items() if n=='RS'}=={('R37','2'),('R39','1')}
expected.update({'D3':{'1':'GND','2':'GND','3':'RF_EQ'},'D4':{'1':'GND','2':'GND','3':'RF_EQ'},'R36':{'1':'RF_EQ','2':'GND'},'R37':{'1':'RF_EQ','2':'RS'},'R39':{'1':'RS','2':'AO4'},'R38':{'1':'AO4','2':'GND'}})
expected.update({'D1':{'1':'GND','2':'LED_A'},'R7':{'1':'STAT_LED','2':'LED_A'},'U1':{'20':'STAT_LED','18':'RLY_EN','19':'RF_PWR','21':'BOOST_CMD','22':'BIAS_EN'}})
assert bom['D1']['mpn_candidate']=='LTST-C150KRKT' and bom['R7']['mpn_candidate']=='RC1206FR-071KL'
assert bom['R37']['mpn_candidate']==bom['R39']['mpn_candidate']=='RC0805FR-0723R7L'
for r,ps in expected.items():
 for pin,n in ps.items():assert conn[r,pin]==n
assert {r for (r,pin),n in conn.items() if n=='VBUS_RAW'}=={'J1','C1','C30','U3','U9'}
assert {r for (r,pin),n in conn.items() if n=='VPROT'}=={'U9','C31','FB1'}
assert {(r,pin) for (r,pin),n in conn.items() if n=='BYPASS'}=={('K1','20'),('K2','20')}
assert all(conn[j,pin]=='GND' for j in ['J2','J3'] for pin in '2345')
assert all(conn['J1',pin]=='GND' for pin in ['A1','A12','B1','B12'])
out('positions.csv','ref value mpn fp x_mm y_mm rotation_deg layer',coords)
out('pads.csv','ref pin net x_mm y_mm local_w_mm local_h_mm rot_deg',foot)
out('connector_pins.csv','ref pin net',[[r,pin,n] for (r,pin),n in sorted(conn.items()) if r.startswith('J')])
vias=[t for t in b.GetTracks() if t.GetClass()=='PCB_VIA'];cnt=collections.Counter(ref(t) for t in vias)
out('vias.csv','net x_mm y_mm diameter_mm drill_mm',[[ref(t),*pt(t.GetStart()),t.GetWidth(k.F_Cu)/1e6,t.GetDrillValue()/1e6] for t in vias])
layers={k.F_Cu:k.In1_Cu,k.B_Cu:k.In2_Cu}
rf=['RS','AO4','IN_MATCH','RF_MATCH','RF_EQ','EQ','BYPASS','PROBE','RECEIVER','RF_IN','RF_DC','AMP_IN','AMP_OUT']
traces=[];checked=0;exc=0;gaps=[];widths=set()
for t in b.GetTracks():
 if t.GetClass()=='PCB_VIA':continue
 x,y=pt(t.GetStart());u,v=pt(t.GetEnd())
 traces.append([ref(t),t.GetLayerName(),x,y,u,v,t.GetWidth()/1e6,t.GetLength()/1e6])
 if ref(t) not in rf:continue
 widths.add(t.GetWidth()/1e6)
 lay=layers[t.GetLayer()];zone=next(z for z in b.Zones() if z.IsOnLayer(lay) and ref(z)=='GND')
 steps=math.ceil(t.GetLength()/50000)
 for j in range(steps+1):
  xy=x+(u-x)*j/steps,y+(v-y)*j/steps
  if any(math.dist(xy,pt(l.GetStart()))<0.54 for l in vias if ref(t)==ref(l)):
   exc+=1;continue
  checked+=1
  if not zone.HitTestFilledArea(lay,mm(xy)):gaps.append((ref(t),xy))
assert widths=={.29} and not gaps,(widths,gaps[:10])
out('routes.csv','net layer x1 y1 x2 y2 width_mm length_mm',traces)
over=[]
for t in vias:
 a,c=pt(t.GetStart());dr=t.GetDrillValue()/2e6
 for r,pin,n,x,y,w,h,d in foot:
  if d%180:w,h=h,w
  g=math.hypot(max(abs(x-a)-w/2,0),max(abs(y-c)-h/2,0))-dr
  if g<0:over.append((r,pin,g))
assert not over,over
# Axis-aligned edge spacing of exposed pad rectangles between DIFFERENT parts.
def padsize(w,h,d):
 assert d%90==0
 return (h,w) if d%180 else (w,h)
mins=[]
for r in ['L9','L7','R34','C32','R35','R30','L8','R33','R36','R37','R38','R39','D3','D4','R31','R32','C28','C29','L6','L5','L4','R15','R19',*sorted(tp)]:
 candidates=[]
 for a,pin,net,x,y,w,h,d in foot:
  if a!=r:continue
  w,h=padsize(w,h,d)
  for z,other,net2,xx,yy,u,l,deg in foot:
   if z==r:continue
   u,l=padsize(u,l,deg)
   candidates.append((math.hypot(max(abs(x-xx)-(w+u)/2,0),max(abs(y-yy)-(h+l)/2,0)),pin,z,other))
 dist,pin,z,other=min(candidates)
 mins.append([r,pin,z,other,round(dist,5)])
out('hand_clearance.csv','ref pin nearest_ref other_pin min_pad_gap_mm',mins)
assert all(row[-1]>=2.0 for row in mins[:14]),mins[:14]
assert not any('0603' in c[3] for c in coords if c[0][0] in 'RCL')
summary=dict(dc_pads=len(tp),KiCad=k.Version(),components=len(bom),logical_pins=len(conn),connector_pins=sum(r.startswith('J') for r,pin in conn),physical_pads=len(foot),ground_vias=cnt['GND'],vias=len(vias),rf_width_mm=sorted(widths),rf_plane_samples=checked,rf_via_excluded=exc,rf_unexpected_gaps=len(gaps),via_drill_pad_overlaps=len(over),board_mm=dims,layers=b.GetCopperLayerCount(),board_thickness_mm=b.GetDesignSettings().GetBoardThickness()/1e6)
print(summary)
(V/'audit.json').write_text(json.dumps(summary,indent=2)+'\n')
