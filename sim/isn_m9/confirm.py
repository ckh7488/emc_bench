"""Replay the chosen single/two-part options on a finer common grid.
Selection is made by trial ID, which is NOT known on a physical unit.
"""
from corners import *
def margin(a):
 return min(float(a['Zmin'])-130,170-float(a['Zmax']),20-float(a['phase_abs']),
            10*(float(a['loss_min'])-8.5),10*(10.5-float(a['loss_max'])))
def choose():
 pool={}
 for name in ['one_part','two_parts']:
  for row in csv.DictReader(open('out/'+name+'.csv')):
   if row['inside']!='1':continue
   c=row['C12_pF'];r=row.get('R62_ohm','factory')
   a=int(c!='factory')+int(r!='factory')
   pool.setdefault(row['trial'],[]).append((-a,margin(row),c,r))
 return {t:max(g)[2:]for t,g in pool.items()}
def cases(opts):
 for name,kw in opts.items():
  yield (name,'initial',0,0),kw
  if name not in chosen:continue
  c,r=chosen[name]
  if c==r=='factory':continue
  for x in ([0]if c=='factory'else[-1,0,1]):
   for y in ([0]if r=='factory'else[-1,0,1]):
    d=dict(kw);mods=dict(d.get('alter',{}))
    if c!='factory':
     v=float(c)
     mods['C12']=(v+x*(.25 if v<10 else v*.01))/2.2
    if r!='factory':mods['R62']=float(r)*(1+y*.01)/6.8
    d['alter']=mods
    yield (name,'adjusted',x,y),d
def test(arg):
 k,l,source=arg
 b=build(k,'RJ_1pF',l)
 ans=solve_many(b,f,ss[source],list(table.values()))
 rows=[]
 for (trial,state,x,y),v,a in zip(table,table.values(),ans):
  if trial in ('lot00','bank08','nominal','lot09')and x*y>=0:
   idx=[0,27,84,len(f)//2,len(f)-1]
   test=build(k,'RJ_1pF',l,**v).run(f[idx],ss[source][idx])
   assert abs(test-a[idx]).max()<1e-4
  for load,(z,h) in responses(a,f,k):
   if load=='RC'and l=='open':continue
   mn,mx,t10,t5=geometry(k)
   for gap,extra in [(5,t5),(10,t10)]:
    if state!='initial' and gap==10:continue
    lo,hi=limits(1/z,f,mn,mx+extra)
    p=max(abs(np.angle(1/z+2j*np.pi*f*1e-12*e,deg=True)).max()for e in (mn,mx+extra))
    loss=-db(h)
    rows.append(((trial,state,gap),(lo,hi,p,loss.min(),loss.max())))
 print(arg,'verified',flush=True)
 return rows
def run(src):
 global table,f,ss,chosen
 init(src)
 chosen=choose()
 opts={'nominal':{},**dict(trials())}
 table=dict(cases(opts))
 import testbench as tb1
 f=np.unique(np.r_[150000:501000:1000,525000:30000001:25000,grid(tb1.source[0])])
 f=f[f<=30e6];ss=loadsets(f)
 print('points',len(f),'cases',len(table),flush=True)
 out={}
 with Pool(4)as p:
  for rows in p.imap(test,itertools.product(('D2','D4'),('open','linked'),ss)):
   for idx,vals in rows:out.setdefault(idx,[]).append(vals)
 data=[]
 for (trial,state,gap),g in out.items():
  a,_,_,d,_=np.min(g,0);_,b,c,_,e=np.max(g,0)
  cap,r=chosen[trial] if state=='adjusted'else ('factory','factory')
  data.append(dict(trial=trial,stage=state,gap_mm=gap,C12_pF=cap,R62_ohm=r,samples=len(f),load_combinations=len(g),
    Zmin=a,Zmax=b,phase_abs=c,loss_min=d,loss_max=e,inside=int(a>=130 and b<=170 and c<=20 and d>=8.5 and e<=10.5)))
 save('confirmation.csv',data)
 for gap in (5,10):
  ok={r['trial']for r in data if r['inside']and r['gap_mm']==gap}
  print('gap',gap,'passed',len(ok),'unresolved',sorted(set(opts)-ok))
if __name__=='__main__':run(sys.argv[1])
