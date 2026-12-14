"""KiCad 10. Check nets, orientation and SMA lug zones against the original local design."""
from pathlib import Path
import pcbnew as k, csv,json,math
D=Path(__file__).resolve().parents[1]
b=k.LoadBoard(str((D/'kicad/Preamp_GALI74.kicad_pcb').resolve()))
def pt(v):return tuple(round(c*1e-6,6)for c in v)
def conn(r):return {p.GetNumber():p.GetNetname().lstrip('/')for p in b.FindFootprintByReference(r).Pads()}
checked=[]
def check(r,pins):
 h=conn(r)
 for pin,net in pins.items():
  actual=h[str(pin)]
  assert actual==net or (net=='NC' and actual.startswith('unconnected-')),(r,pin,actual,net)
  checked.append([r,pin,net,actual])
def pins(r,values):check(r,dict(enumerate(values.split(),1)))
pins('R1','CC1 GND');pins('R2','CC2 GND')
pins('D1','GND LED_A');pins('R7','STAT_LED LED_A');pins('D2','BOOST SW')
pins('R8','RLY_EN GND');pins('R9','RF_PWR GND');pins('R10','BOOST_CMD GND');pins('R11','BIAS_EN GND')
pins('FB1','VPROT V5')
pins('Q1','BOOST_G VSW BOOST_EN')
check('U1',{10:'ADC_9V',11:'ADC_POST',12:'ADC_BOOST',13:'ADC_VBUS',18:'RLY_EN',19:'RF_PWR',20:'STAT_LED',21:'BOOST_CMD',22:'BIAS_EN'})
pins('U2','RLY_EN BOOST_CMD GND GND GND GND GND GND V5 NC NC NC NC NC BOOST_G K_SINK')
pins('U3','DM_CON GND DP_CON DP_CON VBUS_RAW DM_CON')
pins('U4','V5 GND V5 NC V33')
pins('U5','V5 GND RF_PWR CT QOD VSW')
pins('U6','SW GND FB BOOST_EN VSW')
pins('U7','BIAS_EN VIN_LDO V9 ADJ GND GND GND GND')
pins('U8','RF_IN GND RF_DC GND')
pins('U9','VBUS_RAW GND VBUS_RAW NC VPROT')
pins('R15','BOOST FB');pins('R16','FB GND');pins('R17','PI_MID VIN_LDO')
pins('R18','V9 ADJ');pins('R19','ADJ ADJ_LO');pins('R20','ADJ_LO GND')
pins('R21','V9 ESR_OUT');pins('R30','V9 POST')
for idx,name in enumerate(('V9','POST','BOOST','V5')):
 adc=['ADC_9V','ADC_POST','ADC_BOOST','ADC_VBUS'][idx]
 pins('R'+str(22+idx*2),name+' '+adc);pins('R'+str(23+idx*2),adc+' GND')
for r,sig,active,sgn in [('K1','PROBE','AMP_IN',1),('K2','RECEIVER','RF_EQ',-1)]:
 check(r,{1:'V5',6:sig,11:'K_SINK',14:active,20:'BYPASS',**{p:'GND' for p in [2,5,7,10,12,13,15,17,19,21,22]}})
 f=b.FindFootprintByReference(r);x,y=pt(f.GetPosition())
 for pad in f.Pads():
  n=int(pad.GetNumber())
  px,py=pt(pad.GetPosition())
  row=1 if n>=12 else -1
  offset=3.75 if n in (1,11,12,22) else 4.
  ix=(17-n if row==1 else n-6)
  assert abs((px-x)*sgn-row*offset)<1e-6 and abs((py-y)*sgn-ix*1.27)<1e-6,(r,n,px,py)
for r in ('U2','U7'):
 f=b.FindFootprintByReference(r)
 gap=math.dist(pt(f.FindPadByNumber('1').GetPosition()),pt(f.FindPadByNumber('2').GetPosition()))
 assert abs(gap-1.27)<1e-6
for r in ('U3','U4','U5','U6','U9','Q1'):
 f=b.FindFootprintByReference(r)
 gap=math.dist(pt(f.FindPadByNumber('1').GetPosition()),pt(f.FindPadByNumber('2').GetPosition()))
 assert abs(gap-(1.90 if r=='Q1' else .95))<1e-6
def intersects(g,x1,y1,x2,y2):
 bb=g.GetBoundingBox()
 return bb.GetLeft()/1e6<=x2 and bb.GetRight()/1e6>=x1 and bb.GetTop()/1e6<=y2 and bb.GetBottom()/1e6>=y1
layers=(k.F_SilkS,k.B_SilkS)
silk=[g for g in b.GetDrawings() if g.GetLayer()in layers]
for fp in b.GetFootprints():
 silk+=[g for g in fp.GraphicalItems()if g.GetLayer()in layers]+[f for f in fp.GetFields()if f.IsVisible()and f.GetLayer() in layers]
vias=[t for t in b.GetTracks() if t.GetClass()=='PCB_VIA']
lug=0
for ref,sign in [('J2',1),('J3',-1)]:
 fp=b.FindFootprintByReference(ref);x,y=pt(fp.GetPosition())
 for yy in (-1,1):
  x1,x2=sorted([x,x+sign*5.005])
  y1,y2=sorted([y+yy*3.54,y+yy*4.83])
  assert not any(intersects(g,x1,y1,x2,y2)for g in silk+vias)
  for layer in (k.F_Cu,k.B_Cu):
   count=[a for a in fp.Pads() if a.IsOnLayer(layer) and a.GetNetname()=='/GND' and intersects(a,x1,y1,x2,y2)]
   assert len(count)==1
   bbox=count[0].GetBoundingBox()
   assert bbox.GetWidth()>=4459000 and bbox.GetHeight()>=1379000
   lug+=1
with (D/'verify/hardware_pins.csv').open('w',encoding='utf-8-sig',newline='')as out:
 w=csv.writer(out);w.writerow(['reference','pad','expected','found']);w.writerows(checked)
summary=dict(checked_pins=len(checked),sma_lug_surfaces=lug,silk_or_via_conflicts=0,relay_pitch_mm=1.27,led_current_est_mA=(3.3-2.0)/1.0,led_current_upper_bound_mA=3.6/.99,coil_pair_5V_mA=2*5000/178,min_coil_resistance_ohm=178*.9,max_driver_R_4V2_23C_ohm=(4.2/3.75-1)*178*.9/2)
print(summary)
(D/'verify/hardware.json').write_text(json.dumps(summary,indent=2)+'\n')
