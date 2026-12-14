from xml.etree import ElementTree as ET
from common import *
def test(b):
 ps=ET.parse('Checks/net%d.xml'%b)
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
  for i in (range(81,87) if b==1 else range(81,85)):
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
   ('L6','CM_NODE','CM_NODE_COMP'),('L5','CM_NODE_COMP','CM_NODE_RF'),('C12','CM_NODE_RF','GND'),
   ('C10','SH_PRE','SH_MID'),('C11','SH_MID','SH_AC'),('L11','SH_AC','SH_NODE'),('C13','SH_NODE','GND')])
  assert all(values[t].startswith(v)for t,v in dict(L6='47 nH',L5='390 nH',C12='82 pF',C13='39 pF',L11='270 nH').items())
  dnp={a.get('ref')for a in ps.findall('components/comp')if a.find("property[@name='dnp']")is not None}
  for w in range(8):
   tag='P'+str(1+w//2)+'+-'[w%2]
   k='L'+str(w//2+1);kk='L'+str(w//2+7)
   t1='.1' if w%2==0 else '.4';t2='.2' if w%2==0 else '.3'
   assert net['R'+str(17+w)+'.2']==net['C'+str(1+w)+'.1']==net[k+t1]==tag
   assert net['C'+str(1+w)+'.2']==net['R'+str(1+2*w)+'.1']=='AC_'+tag
   assert net[k+t2]==net[kk+t1]=='MID_'+tag
   assert net[kk+t2]==net['R'+str(33+w)+'.2']=='AE_'+tag
   assert all(('R'+str(w+c) in dnp)==(c in [25,41,49])for c in (17,25,33,41,49))
  print('8/8 default RJ45 conductors, two choke stages, taps, DNP, DC blocks and both L-C networks verified')
  assert net['J4.1']==net['J1.SH']=='SH_EUT'
  assert net['J4.2']==net['J8.1']==net['J8.2']==net['J5.SH']=='GND'
  for wire,pin in enumerate([1,2,3,6,4,5,7,8]):
   assert net['J1.'+str(pin)]==net['R'+str(17+wire)+'.1']
   assert net['J5.'+str(pin)] in [net['R'+str(33+wire)+'.'+x] for x in ('1','2')]
  for pairs in (2,4):
   for src in ('DATA','SH'):
    init()
    for t in range(1,8):
     top=(pairs==2 if t in (1,2,3,4,6) else src=='DATA')
     for j in [1,4]:link('SW'+str(t),j+1,j if top else j+2)
    for j in range(1,9):
     a='R'+str(j*2-1);b1='R'+str(j*2)
     assert values[a].startswith('402 ') and values[b1].startswith('402 ')
     assert net[a+'.2']==net[b1+'.1']
     assert ('CM_NODE' in mates(a+'.2'))==(pairs==2 and j<=4)
     assert ('CM_NODE' in mates(b1+'.2'))==(pairs==4)
    assert ('CM_NODE' in group['CM_NODE_COMP'])==(pairs==2)
    assert mates('J10.1')=={'SMA_OUT','CM_NODE_RF' if src=='DATA' else 'SH_NODE'}
    assert ('SH_NODE' if src=='DATA' else 'CM_NODE_RF') in mates('R59.1') and net['R59.2']=='GND'
    assert not (mates('R59.1')&mates('J10.1'))
    assert values['R59'].startswith('49.9')
    assert LEDs()=={81 if pairs==2 else 82,83 if src=='DATA' else 84}
    valid()
    print('ISN',pairs,src,'load',mates('R59.1'),'LEDs',LEDs())

 p=read('KiCad/ethernet02/isn_t8/isn_t8.kicad_pcb')
 for j in range(1,5):
  x=53+18*j
  def seg(z):
   def xy(t,k):
    u,v=xyz(t,k);return (round(abs(u-x),5),v)
   return sorted((sorted((xy(t,'start'),xy(t,'end'))),float(val(t,'width')),val(t,'layer'))for t in parts(p,'segment')if val(t,'net')=='/P'+str(j)+z and min(xyz(t,k)[1]for k in ('start','end'))>=61.299)
  assert seg('+')==seg('-') and len(seg('+'))>=6
  assert any(abs(a[0]-b[0])==2.6750000000000003 or abs(abs(a[0]-b[0])-2.675)<.00001 for (a,b),w,l in seg('+'))
  assert abs(sum(abs(a[1]-b[1])for (a,b),w,l in seg('+') if w==1.05)-32.6)<1e-5
 print('4/4 mirrored local main pairs, 2.675 mm branch centres, 32.6 mm straight section')
 assert not any(json.loads(Path('Checks/DRC.json').read_text())[k]for k in ('violations','schematic_parity','unconnected_items'))
 assert not any(q['violations'] for q in json.loads(Path('Checks/ERC.json').read_text())['sheets'])
 print('KiCad saved reports have no issues under project rules')
if __name__=='__main__':test(2)
