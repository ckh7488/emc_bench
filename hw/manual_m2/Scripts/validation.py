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
 if b==1:
  for plus,minus in [(5,5),(50,50),(5,50),(50,5)]:
   for mode in ['POS','NEG','CM','DM']:
    init()
    for i,ind in enumerate([plus,minus]):
     if ind==5:link('JP'+str(i+1))
     link('JP'+str(10+2*i+int(ind==50)))
     rail=['POS','NEG'][i]
     assert (rail+'_45U' in group['FIL_'+rail]) == (ind==5)
     assert net['L'+str(7+i*2)+'.1']==rail+'_45U'
     assert net['L'+str(7+i*2)+'.2']==net['L'+str(8+i*2)+'.1']==rail+'_2U5'
     assert net['L'+str(8+i*2)+'.2']==net['J3.'+str(1+i)]==net['J4.'+str(1+i)]=='EUT_'+rail
     assert net['L'+str(1+3*i)+'.1']=='FIL_'+rail
     assert net['L'+str(3+3*i)+'.2']==rail+'_45U'
    direct=mode in ('POS','NEG');s=2 if mode in ('POS','CM')else 1
    row='JP5'if direct else 'JP6'
    link(row,s,s+1);link(row,s+2,s+3);link('JP16' if direct else 'JP17',s,s+1)
    link('JP14' if direct else 'JP15')
    if not direct:
     join('JP4.1','JP5.2');join('JP4.2','JP5.4')
    sig,dummy,term,led={'POS':('RF_LINE_P','RF_LINE_N','R31',83),'NEG':('RF_LINE_N','RF_LINE_P','R30',84),'CM':('RF_CM','RF_DM','R24',85),'DM':('RF_DM','RF_CM','R21',86)}[mode]
    assert mates('R25.1')=={'RF_BUS',sig}
    assert dummy in mates(term+'.1') and values[term]=='49R9' and net[term+'.2']=='GND'
    assert ('HYB_A' in group['RF_LINE_N'])==('HYB_B' in group['RF_LINE_P'])==(not direct)
    assert 'RF_LINE_N' not in group['RF_LINE_P']
    want={led}|({81 if plus==5 else 82} if plus==minus else set())
    assert LEDs()==want,(LEDs(),want)
    valid()
    if plus==minus: print('LISN',plus,mode,'selected',sig,'load',term,'LEDs',LEDs())
  print('8 mismatched range tests: both range LEDs stay off')
 else:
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
    assert ('SH_NODE' if src=='DATA' else 'CM_NODE') in mates('R59.1') and net['R59.2']=='GND'
    assert values['R59'].startswith('49.9')
    assert LEDs()=={81 if pairs==2 else 82,83 if src=='DATA' else 84}
    valid()
    print('ISN',pairs,src,'load',mates('R59.1'),'LEDs',LEDs())
 p=read(Path('KiCad')/Path(dirs(b)[1]+'.kicad_pcb').relative_to('out'));old=read('Checks/base_signal_segments.txt')
 def sig(T,n):
  return sorted((val(t,'net'),val(t,'layer'),xyz(t,'start'),xyz(t,'end'),float(val(t,'width')))for t in parts(T,'segment')if val(t,'net').lstrip('/').startswith(n))
 if b==2:
  ptn=('EUT_','AE_','MID_','P1','P2','P3','P4','AC_')
  from collections import Counter
  removed=Counter(sig(old,ptn))-Counter(sig(p,ptn))
  added=Counter(sig(p,ptn))-Counter(sig(old,ptn))
  assert sum(removed.values())==8 and sum(added.values())==48
  assert all(k[0][1:] in {'P'+str(i)+a for i in range(1,5)for a in '+-'} and {k[2][1],k[3][1]}=={64,94.8} for k in removed)
  assert all(k[4] in [.9,1.2] and k[1]=='F.Cu' and all(64<=v[1]<=94.8 for v in k[2:4])for k in added)
  for j in range(1,5):
   x=53+18*j
   seg=lambda z: sorted((tuple(sorted(((round(abs(a[0]-x),5),round(a[1],5)),(round(abs(c[0]-x),5),round(c[1],5))))),w,l)for n,l,a,c,w in sig(p,'P'+str(j)+z))
   assert seg('+')==seg('-'),j
  print('Four symmetric P1..P4 routes. Only eight original segments split to clear SW1..4')
  for t in parts(p,'footprint'):
   if not ref(t).startswith('SW'):continue
   for pad in parts(t,'pad'):
    k=int(uq(pad[1]))-1
    assert at(pad)==((-2.2 if k<3 else 2.2),(k%3-1)*2.50)
    assert xyz(pad,'size')==(1.4,1.2)
  print('CL-SB-22B land audit, 42 pads')
 else:
  for r in ('TAP_', 'RF_LINE_', 'HYB_'):
   def stats(ss):return sum(math.dist(t[2],t[3]) for t in ss)
   lengths=[stats(sig(p,r+k)) for k in ('PN'if r!='HYB_'else 'AB')]
   print(r,'routed copper incl branches (mm)',lengths)
   assert abs(lengths[0]-lengths[1])<1e-5
  for nl in ['RF_CM','RF_DM']:
   print(nl,round(sum(math.dist(t[2],t[3])for t in sig(p,nl)if t[0]=='/'+nl),4))
 print('NETLIST CHECKS PASS',b)
for b in (1,2):test(b)
