import re,os,sys,uuid,json,math,itertools,glob,collections,copy,shutil,subprocess
from pathlib import Path
def parse(s):
 stk=[[]]
 for t in re.findall(r'"(?:[^"\\]|\\.)*"|\(|\)|[^\s()"]+',s):
  if t=='(':
   l=[];stk[-1].append(l);stk.append(l)
  elif t==')':stk.pop()
  else:stk[-1].append(t)
 assert len(stk)==1 and len(stk[0])==1
 return stk[0][0]
def q(s):return json.dumps(str(s),ensure_ascii=False)
def uq(s):return json.loads(s) if isinstance(s,str) and s and s[0]=='"' else s
def ns(x):return str(round(x,6)) if isinstance(x,float) else str(x)
def dump(s,i=0):
 if not isinstance(s,list):return ns(s)
 a=[]
 for t in s:
  if a:a.append(('\n'+' '*i) if (i<2 and type(t)==list) else ' ')
  a.append(dump(t,i+1))
 return '('+''.join(a)+')'
def parts(s,k):return [i for i in s if isinstance(i,list) and i and i[0]==k]
def get(s,k,d=None):return next((i for i in s if isinstance(i,list) and i and i[0]==k),d)
def val(s,k,d=''):
 t=get(s,k)
 return uq(t[1]) if t else d
def prop(s,k):return next((i for i in parts(s,'property') if uq(i[1])==k),[])
def ref(s):return uq(prop(s,'Reference')[2])
def at(s):return tuple(map(float,get(s,'at',['at',0,0])[1:3]))
def xyz(s,key):return tuple(map(float,get(s,key)[1:3]))
def uid(t):return str(uuid.uuid5(uuid.NAMESPACE_URL,'EMC-passive-2026-12-13/'+t))
def rm(s,*keys):
 s[:]=[t for t in s if not(isinstance(t,list) and t[0] in keys)]
def setval(s,k,*v):
 t=get(s,k)
 if t:t[1:]=list(v)
 else:s.append([k,*v])
def read(f):return parse(Path(f).read_text())
def write(file,s):Path(file).write_text(dump(s)+'\n')
def dirs(b):
 f='lisn01/lisn_main' if b==1 else 'ethernet02/isn_t8/isn_t8'
 return 'orig/'+f,'out/'+f
def basic(b):
 bpath,opath=dirs(b)
 ps=read(bpath+'.kicad_pcb');sc=read(bpath+'.kicad_sch')
 return ps,sc
if __name__=='__main__':
 for b in [1,2]:
  P,S=basic(b)
  print('board',b,collections.Counter(t[0] for t in P[1:]))
  print('schem',collections.Counter(t[0] for t in S[1:]))
  for t in P[1:]:
   if t[0]=='gr_text':print('tx',uq(t[1])[:80],at(t),val(t,'layer'))
   if t[0]=='zone':print('zone',val(t,'name'),val(t,'net'),val(t,'layer'),dump(get(t,'polygon'))[:180],dump(get(t,'keepout'))[:120])
  print('net',collections.Counter(val(t,'net') for t in parts(P,'segment')))
  print(dump(parts(P,'footprint')[0])[:460])
  print('sym',[(uq(a[1]),val(a,'extends'))for a in parts(get(S,'lib_symbols'),'symbol')])
