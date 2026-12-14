from xml.etree import ElementTree as ET
from common import *
def test(b):
 ps=ET.parse('work/net.xml')
 net={a.get('ref')+'.'+a.get('pin'):n.get('name').lstrip('/') for n in ps.findall('nets/net')for a in n.findall('node')}
 values={a.get('ref'):a.findtext('value','') for a in ps.findall('components/comp')}
 def init():
  nonlocal group
  group={v:{v} for v in net.values()}
 def join(u,v):
  a=group[net[u]];b=group[net[v]]
  for j in a|b:group[j]=a|b
 def link(r,u=1,v=2):join(r+'.'+str(u),r+'.'+str(v))
 def mates(k):return group[net[k]]
 def LEDs():
  lit=[]
  for i in range(81,85):
   j='D'+str(i)
   assert net[j+'.2']==net['R'+str(i)+'.2']
   if 'IND_5V' in mates('R'+str(i)+'.1') and 'IND_0V' in mates(j+'.1'):lit.append(i)
  return set(lit)
 def valid():
  assert all(not (n.startswith('IND_') ^ k.startswith('IND_')) for k,g in group.items()for n in g)
  assert 'IND_0V' not in group['IND_5V']
  assert all('GND' not in group[n] for n in group if n!='GND')
 group={}
 assert net['J20.1']==net['D80.2']=='IND_IN' and net['J20.2']=='IND_0V'
 assert all(not k.startswith(('K','J_CTRL'))for k in values)
 assert all(not k.startswith('IND_') or v.split('.')[0] in ['J20']+['D'+str(j) for j in range(80,87)]+['R'+str(j)for j in range(81,87)]+(['SW6','SW7']if b==2 else ['JP'+str(j) for j in range(10,18)])for v,k in net.items())
 if b==2:
  assert all(net[t+'.1']==start and net[t+'.2']==end for t,start,end in [
   ('R60','DAMP3','GND'),('R61','DAMP4','GND'),('C12','CM_NODE_RF','GND'),('C14','CM_NODE_RF','TRIM_C'),('L29','TRIM_C','TRIM_L'),('R62','TRIM_L','GND'),
   ('C10','SH_PRE','SH_MID'),('C11','SH_MID','SH_AC'),('L11','SH_AC','SH_NODE'),('C13','SH_NODE','GND')])
  assert all(values[t].startswith(v)for t,v in dict(R60='220000 ',R61='220000 ',C13='4.7 pF',L11='47 nH').items())
  dnp={a.get('ref')for a in ps.findall('components/comp')if a.find("property[@name='dnp']")is not None}
  assert not {'C12','C14','R60','R61','C13'}&dnp
  assert dnp=={'R'+str(j)for j in [*range(25,33),*range(41,57),71,72]}
  assert len(values)==159
  fixed=dict(R1='348 Ω 0.1%',R2='402 Ω 0.1%',C12='2.2 pF ±0.25',C14='22 pF 1%',
             C21='15 pF 1%',L12='1300 nH 2%',L21='2200 nH 2%',L29='820 nH 2%',R62='6.8 Ω 1%')
  assert all(values[r]==v and r not in dnp for r,v in fixed.items())
  assert all(values['L'+str(i)]=='744272222' for i in (1,2,3,4,7,8,9,10))
  for bank in (1,2):
   j='R'+str(70+bank)
   assert net[j+'.1']=='LF_RET'+str(bank) and net[j+'.2']=='GND' and values[j]=='0 Ω'
  for w in range(8):
   r='R'+str(63+w);c='C'+str(31+w)
   assert net[r+'.1']==net['R'+str(33+w)+'.2']
   assert net[r+'.2']==net[c+'.1']=='LF_'+str(w+1)
   assert net[c+'.2']=='LF_RET'+str(1+w//4)
   assert values[r].startswith('1800 ') and values[c].startswith('10 nF')
   assert r not in dnp and c not in dnp
   tag='P'+str(1+w//2)+'+-'[w%2]
   k='L'+str(w//2+1);kk='L'+str(w//2+7)
   t1='.1' if w%2==0 else '.4';t2='.2' if w%2==0 else '.3'
   assert net['R'+str(17+w)+'.2']==net['C'+str(1+w)+'.1']==net[k+t1]==tag
   assert net['C'+str(1+w)+'.2']==net['R'+str(1+2*w)+'.1']=='AC_'+tag
   assert net[k+t2]==net[kk+t1]=='MID_'+tag
   assert net[kk+t2]==net['R'+str(33+w)+'.2']=='AE_'+tag
   assert all(('R'+str(w+c) in dnp)==(c in [25,41,49])for c in (17,25,33,41,49))
  print('8/8 default RJ45 conductors, two choke stages, taps, DNP, DC blocks and data inductors and shield network verified')
  assert net['J4.1']==net['J1.SH']=='SH_EUT'
  assert net['J4.2']==net['J8.1']==net['J8.2']==net['J5.SH']=='GND'
  for wire,pin in enumerate([1,2,3,6,4,5,7,8]):
   assert net['J1.'+str(pin)]==net['R'+str(17+wire)+'.1']
   assert net['J5.'+str(pin)]==net['R'+str(33+wire)+'.1']
  for pairs in (2,4):
   for src in ('DATA','SH'):
    init()
    for t in range(1,8):
     top=(pairs==2 if t in (1,2,3,4,6) else src=='DATA')
     for j in [1,4]:link('SW'+str(t),j+1,j if top else j+2)
    for j in range(1,9):
     a='R'+str(j*2-1);b1='R'+str(j*2)
     assert values[a]==values['R1'] and values[b1]==values['R2']
     assert net[a+'.2']==net[b1+'.1']
     tap='TAP'+str(1+(j-1)//2)
     assert (tap in mates(a+'.2'))==(pairs==2 and j<=4)
     lx,cx=f'L{20+j}',f'C{20+j}'
     assert net[b1+'.1']==net[cx+'.1'] and net[b1+'.2']==net[cx+'.2']==net[lx+'.1']
     assert net[lx+'.1']=='EQ_P'+str(1+(j-1)//2)+'+-'[(j-1)%2]
     assert net[lx+'.2']=='B_P'+str(1+(j-1)//2)+'+-'[(j-1)%2]
     assert (tap in mates(lx+'.2'))==(pairs==4)
     assert tap not in mates(lx+'.1')
     assert lx not in dnp and cx not in dnp
     assert values[lx]==values['L21'] and values[cx]==values['C21']
    for j in range(1,5):
     t='L'+str(11+j)
     assert values[t]==values['L12'] and net[t+'.2']=='CM_NODE_RF'
     assert net[t+'.1']=='TAP'+str(j)
     taps=mates(t+'.1') & {'TAP1','TAP2','TAP3','TAP4','DAMP3','DAMP4'}
     assert taps==(({'TAP1','TAP3','DAMP3'} if j in (1,3) else {'TAP2','TAP4','DAMP4'}) if pairs==2 else {'TAP'+str(j)})
    assert 'L16' not in values and 'P2_LINK' not in group
    if pairs==4: assert mates('R60.1')=={'DAMP3'} and mates('R61.1')=={'DAMP4'}
    assert mates('J10.1')=={'SMA_OUT','CM_NODE_RF' if src=='DATA' else 'SH_NODE'}
    assert ('SH_NODE' if src=='DATA' else 'CM_NODE_RF') in mates('R59.1') and net['R59.2']=='GND'
    assert not (mates('R59.1')&mates('J10.1'))
    assert values['R59'].startswith('49.9')
    assert LEDs()=={81 if pairs==2 else 82,83 if src=='DATA' else 84}
    valid()
    print('ISN',pairs,src,'load',sorted(mates('R59.1')),'LEDs',sorted(LEDs()))

  # A position witness is not an electrical interlock. Test mechanically inconsistent positions too.
  failed=0
  for positions in itertools.product((True,False),repeat=7):
   init()
   for t,top in enumerate(positions,1):
    for j in (1,4):link('SW'+str(t),j+1,j if top else j+2)
   valid()
   assert not (mates('R59.1')&mates('J10.1'))
   assert ('SH_NODE' in mates('J10.1')) != ('CM_NODE_RF' in mates('J10.1'))
   failed+=int(any(k!=positions[5] for k in positions[:4]) or positions[4]!=positions[6])
  assert failed==124
  print('128 detent combinations. 4 intended. 124 inconsistent combinations require the mechanical linkage or inspection.')
  # DC reachability of each wire under both stuffing options. Capacitors block DC.
  for terminal in (False,True):
   init()
   for j in range(8):
    for start in (17,33):link('R'+str(start+j+8*terminal))
   if not terminal:
    for r in range(63,71):link('R'+str(r))
   for k in (1,2,3,4,7,8,9,10):
    link('L'+str(k),1,2);link('L'+str(k),4,3)
   for j in range(8):
    pin='P'+str(1+j//2)+'+-'[j%2]
    side='TB_' if terminal else 'RJ_'
    expected={pin,'MID_'+pin,'AE_'+pin,'EUT_'+side+pin,'AE_'+side+pin}
    if not terminal:expected.add('LF_'+str(j+1))
    assert group[pin]==expected
    for k in [71,72]:
     assert net[f'R{k}.1'] not in group[pin]
   valid()
  for links in ((),(71,),(72,),(71,72)):
   init()
   for j in (17,33,63):
    for i in range(8):link('R'+str(j+i))
   for k in (1,2,3,4,7,8,9,10):
    link('L'+str(k),1,2);link('L'+str(k),4,3)
   for k in links:link('R'+str(k))
   for j in range(8):
    assert 'GND' not in mates('R'+str(63+j)+'.1')
    assert ('GND' in mates('C'+str(31+j)+'.2'))==(71+j//4 in links)
  print('Two-bank RC nodes, all 4 return states, conductor separation at DC verified')
  print('16/16 distinct galvanic paths across RJ and terminal populations. No DC continuation to RF or GND.')
 p=read('../../hw/isn/isn_t8_m9/isn_t8.kicad_pcb')
 for j in range(1,5):
  x=53+18*j
  def seg(z):
   def xy(t,k):
    u,v=xyz(t,k);return (round(abs(u-x),5),round(v,5))
   return sorted((sorted((xy(t,'start'),xy(t,'end'))),float(val(t,'width')),val(t,'layer'))for t in parts(p,'segment')if val(t,'net')=='/P'+str(j)+z and min(xyz(t,k)[1]for k in ('start','end'))>=61.299)
  assert seg('+')==seg('-') and len(seg('+'))>=6
  assert any(abs(a[0]-b[0])==2.6750000000000003 or abs(abs(a[0]-b[0])-2.675)<.00001 for (a,b),w,l in seg('+'))
  assert abs(sum(abs(a[1]-b[1])for (a,b),w,l in seg('+') if w==1.05)-24.6)<1e-5
 # Detect any per-level skew between the two halves of each switched tap.
 for i in range(4):
  a,b=2*i+1,2*i+2
  assert values[f'R{2*a-1}']==values[f'R{2*b-1}']
  assert values[f'R{2*a}']==values[f'R{2*b}']
 print('4/4 mirrored local main pairs, 2.675 mm branch centres, 24.6 mm straight section')
 assert not any(json.loads(Path('work/drc.json').read_text())[k]for k in ('violations','schematic_parity','unconnected_items'))
 assert not any(q['violations'] for q in json.loads(Path('work/erc.json').read_text())['sheets'])
 print('KiCad saved reports have no issues under project rules')
if __name__=='__main__':test(2)
