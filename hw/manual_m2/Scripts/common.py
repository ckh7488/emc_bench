from sx import *
def eff(sz=1.06,h=False,th=None,just=''):
 return ['effects',['font',['size',sz,sz]]+([['thickness',th]] if th else [])]+([['justify',just]] if just else [])+([['hide','yes']] if h else [])
def strokew(z):return ['stroke',['width',z],['type','default']]
def symprop(name,value,x,y,h=False):return ['property',q(name),q(value),['at',x,y,0],eff(1.08,h)]
def symline(points,w=.19):return ['polyline',['pts']+[['xy',*a]for a in points],strokew(w),['fill',['type','none']]]
def gen_sym(id,kind,names):
 s=['symbol',q(id),['pin_names',['offset','.65']],['exclude_from_sim','no'],['in_bom','yes'],['on_board','yes']]
 hide=kind in ['led','r','diode','hole','switch']
 if hide:s[2].append(['hide','yes'])
 if kind in ['led','r','diode','hole']:s.append(['pin_numbers',['hide','yes']])
 # pins specified in symbol-local Y-up coordinates
 paints=[];pins=[];n=len(names)
 if kind=='switch':
  for i in range(2):
   cy=(1-i*2)*5.08
   side=1 if i else -1
   for num,y in [(i*3+1,cy+2.54),(i*3+2,cy),(i*3+3,cy-2.54)]:
    st=side*(-1 if num%3==2 else 1)
    pins.append((num,st*10.16,y,180 if st==1 else 0))
    paints.append(['circle',['center',st*4.58,y],['radius',.5],strokew(.19),['fill',['type','none']]])
   paints.append(symline([(-side*4.08,cy),(side*4.08,cy+2.4)],.28))
  paints.append(['polyline',['pts',['xy',0,6.1],['xy',0,-3.8]],['stroke',['width',.13],['type','dash']],['fill',['type','none']]])
  t=12.7
 elif kind in ['led','r','diode']:
  pins=[(1,-5.08,0,0),(2,5.08,0,180)]
  if kind=='r':paints.append(symline([(-2.54,0),(-2.54,1),(2.54,1),(2.54,-1),(-2.54,-1),(-2.54,0)]))
  else:
   paints.extend([symline([(-2.54,0),(2.54,0)]),symline([(-1.35,0),(1.35,1.35),(1.35,-1.35),(-1.35,0)]),symline([(-1.35,1.35),(-1.35,-1.35)])])
   if kind=='led':
    for h in [0,1.45]:paints.append(symline([(h-.8,-1.25),(h-2.45,-2.9),(h-2.35,-2.15),(h-2.45,-2.9),(h-1.7,-2.8)],.17))
  t=5.15
 elif kind=='hole':
  paints=[['circle',['center',0,0],['radius',2.2],strokew(.25),['fill',['type','none']]],['circle',['center',0,0],['radius',1.2],strokew(.25),['fill',['type','none']]]]; t=5.9
 else:
  dy=5.08 if n<7 else 2.54; hh=(n-1)*dy/2
  for i in range(n):pins.append((i+1,-10.16,hh-i*dy,0))
  paints.append(['rectangle',['start',-7.62,hh+1.9],['end',7.62,-hh-1.9],strokew(.2),['fill',['type','background']]])
  t=hh+5.7
 for key,v,y,h in [('Reference','SW' if kind=='switch' else ('R' if kind=='r' else ('D' if kind in ['led','diode'] else ('H' if kind=='hole' else 'J'))),t,0),('Value',id,t-1.95,0),('Footprint','',0,1),('Datasheet','',0,1),('Description',id,0,1)]:s.append(symprop(key,v,0,y,h))
 s.append(['symbol',q(id+'_0_1')]+paints)
 g=['symbol',q(id+'_1_1')]
 for num,x,y,orient in pins:
  g.append(['pin','passive','line',['at',x,y,orient],['length',5.08 if kind=='switch' else 2.54],['name',q(names[num-1]),eff(.94)],['number',q(num),eff(.94)]])
 s.append(g)
 return s,pins,t
def gfxrect(x,y,w,h,layer='F.Fab',lw=.1):
 return ['fp_rect',['start',x-w/2,y-h/2],['end',x+w/2,y+h/2],['stroke',['width',lw],['type','solid']],['fill','none'],['layer',q(layer)]]
def moddef(name,pads,court,art,descr,smd=False):
 f=['footprint',q(name),['version','20260206'],['generator',q('pcbnew')],['layer',q('F.Cu')],['descr',q(descr)],['attr','smd' if smd else 'through_hole']]
 for key,text,y,layer in [('Reference','REF**',-3,'F.SilkS'),('Value',name,4,'F.Fab')]:
  f.append(['property',q(key),q(text),['at',0,y,0],['layer',q(layer)],['hide','yes'],eff(.9,False,.14)])
 if court:f.append(gfxrect(*court,'F.CrtYd',.05))
 for rect in art:f.append(gfxrect(*rect))
 for n,x,y,w,h,d in pads:
  p=['pad',q(n),('np_thru_hole' if n=='' else 'thru_hole') if d else 'smd',('circle' if d else 'rect'),['at',x,y],['size',w,h]]
  if d:p.append(['drill',d])
  p.append(['layers',q('*.Cu'),q('*.Mask')] if d else ['layers',q('F.Cu'),q('F.Paste'),q('F.Mask')])
  f.append(p)
 return f
def std(name):
 lib,fp=name.split(':')
 return read('/usr/share/kicad/footprints/'+lib+'.pretty/'+fp+'.kicad_mod')
def rot(x,y,deg):
 co=round(math.cos(math.radians(deg)),8);si=round(math.sin(math.radians(deg)),8)
 return (round(x*co+y*si,6),round(-x*si+y*co,6))
def move(f,x,y,deg=0):
 t=get(f,'at');old=float(t[3]) if t and len(t)>3 else 0
 if not t:f.insert(3,['at',x,y,deg])
 else:t[1:]=[x,y,deg]
 for pp in parts(f,'pad')+parts(f,'property'):
  a=get(pp,'at')
  if not a:continue
  ang=((float(a[3]) if len(a)>3 else 0)+deg-old)%360
  a[3:]=[ang] if ang or pp[0]=='property' else []
def globalpt(f,p):
 a=get(f,'at');ang=float(a[3]) if len(a)>3 else 0
 x,y=rot(*at(p),ang)
 return round(float(a[1])+x,6),round(float(a[2])+y,6)
class Design:
 def __init__(self,b):
  self.b=b;self.src,self.dest=dirs(b)
  self.p,self.s=basic(b);self.folder=Path(self.dest).parent;self.folder.mkdir(parents=True,exist_ok=True)
  self.proj=Path(self.dest).name
  self.lib='Manual%02d'%b
  self.path=val(self.s,'uuid')
  self.schlib={};self.modlib={};self.newids=0
  self.F={ref(t):t for t in parts(self.p,'footprint')}
  self.initial=copy.deepcopy(self.F)
  self.oldS={ref(t):t for t in parts(self.s,'symbol')}
  self.status_nets=set()

  for z in parts(self.p,'zone'):rm(z,'filled_polygon')
  for ext in ['.kicad_pro','.kicad_dru']:
   if os.path.isfile(self.src+ext):shutil.copyfile(self.src+ext,self.dest+ext)
 def attr(self):
  self.newids+=1
  return ['uuid',q(uid(str(self.b)+'-gen-'+str(self.newids)))]
 def txt(self,x,y,st,sz=1.27):
  self.s.append(['text',q(st),['at',x,y,0],eff(sz,just='left'),self.attr()])
 def silk(self,x,y,st,sz=1,deg=0,ly='F.SilkS',th=None):
  e=eff(sz,False,th or max(.13,sz*.16))
  if ly=='B.SilkS':e.append(['justify','mirror'])
  self.p.append(['gr_text',q(st),['at',x,y,deg],['layer',q(ly)],self.attr(),e])
 def draw(self,start,end,ly='F.SilkS',w=.14):
  self.p.append(['gr_line',['start',*start],['end',*end],['stroke',['width',w],['type','solid']],['layer',q(ly)],self.attr()])
 def delete(self,names):
  for r in names:
   if r in self.F:self.p.remove(self.F.pop(r))
   if r in self.oldS:self.s.remove(self.oldS[r])
 def place(self,r,x,y,deg=0):
  move(self.F[r],x,y,deg)
 def pad(self,r,n):
  return next(t for t in parts(self.F[r],'pad') if uq(t[1])==str(n))
 def pt(self,r,n):
  return globalpt(self.F[r],self.pad(r,n))
 def net(self,r,n):
  return val(self.pad(r,n),'net')
 def change(self,r,n,net):
  setval(self.pad(r,n),'net',q('/'+net))
 def trace(self,n,points,w=.3,l='F'):
  for p0,p1 in zip(points,points[1:]):
   if math.dist(p0,p1)<.00001:continue
   self.p.append(['segment',['start',*p0],['end',*p1],['width',w],['layer',q(l+'.Cu')],['net',q('/'+n.lstrip('/'))], self.attr()])
 def via(self,n,x,y,d=.64,h=.3):
  self.p.append(['via',['at',x,y],['size',d],['drill',h],['layers',q('F.Cu'),q('B.Cu')],['net',q('/'+n.lstrip('/'))],self.attr()])
 def symonly(self,r,v,id,kind,names,nets,loc,mpn,fpn,url='',note='',nobom=False):
  sx,sy=[round(x/1.27)*1.27 for x in loc];sym,pins,top=gen_sym(id,kind,names)
  full=self.lib+':'+id
  if id not in self.schlib:
   self.schlib[id]=sym
   t=copy.deepcopy(sym);t[1]=q(full);get(self.s,'lib_symbols').append(t)
  u=uid(self.proj+'/'+r)
  s=['symbol',['lib_id',q(full)],['at',sx,sy,0],['unit',1],['in_bom','no' if nobom else 'yes'],['on_board','yes'],['dnp','no'],['uuid',q(u)]]
  for i,(key,value) in enumerate([('Reference',r),('Value',v),('Footprint',fpn),('Datasheet',url),('Description',note or id),('MPN',mpn)]):
   s.append(symprop(key,value,sx,sy-top+i*1.95 if i<2 else sy,i>=2))
  for n,x,y,orient in pins:
   s.append(['pin',q(n),self.attr()])
   p1=(round(sx+x,5),round(sy-y,5));net=nets[n-1]
   if net is None:self.s.append(['no_connect',['at',*p1],self.attr()]);continue
   dr=1 if x>0 else -1
   p2=(round(p1[0]+dr*5.08,5),p1[1])
   self.s.append(['wire',['pts',['xy',*p1],['xy',*p2]],strokew(.1524),self.attr()])
   self.s.append(['label',q(net),['at',*p2,0 if dr>0 else 180],eff(.98,just=('left' if dr>0 else 'right')+' bottom') if False else ['effects',['font',['size',.98,.98]],['justify','left' if dr>0 else 'right','bottom']],self.attr()])
  s.append(['instances',['project',q(self.proj),['path',q('/'+self.path),['reference',q(r)],['unit',1]]]])
  self.s.append(s)
  return u
 def add(self,r,v,model,kind,names,nets,loc,pos,mpn,foot,url='',note='',nobom=False):
  if isinstance(foot,str):
   fpn=foot;f=std(foot)
  else:
   name=uq(foot[1]);self.modlib[name]=foot;fpn=self.lib+':'+name;f=copy.deepcopy(foot)
  u=self.symonly(r,v,model,kind,names,nets,loc,mpn,fpn,url,note,nobom)
  f[1]=q(fpn);rm(f,'version','generator','generator_version','uuid','path','sheetname','sheetfile')
  f.insert(3,self.attr());f.append(['path',q('/'+self.path+'/'+u)])
  for a in f[2:]:
   if a[0] in ('property','fp_line','fp_poly','fp_arc','fp_circle','fp_rect','fp_text','pad'):
    rm(a,'uuid');a.append(self.attr())
   if a[0]=='property':setval(a,'hide','yes')
   if a[0]=='fp_text':setval(a,'hide','yes')
  for a in parts(f,'pad'):
   if not uq(a[1]):continue
   n=int(uq(a[1]));nn=nets[n-1]
   setval(a,'net',q('/'+nn if nn else 'unconnected-('+r+'-'+names[n-1]+'-Pad'+str(n)+')'))
  prop(f,'Reference')[2]=q(r);prop(f,'Value')[2]=q(v)
  f.append(['property',q('MPN'),q(mpn),['at',0,0,0],['layer',q('F.Fab')],['hide','yes'],self.attr(),eff(1,th=.15)])
  for key,vv in [('Description',note or model),('Datasheet',url)]:
   pr=prop(f,key)
   if pr:pr[2]=q(vv)
   else:f.append(['property',q(key),q(vv),['at',0,0,0],['layer',q('F.Fab')],['hide','yes'],self.attr(),eff(1,th=.15)])
  self.F[r]=f;self.p.append(f)
  move(f,*pos)
  if nobom:get(f,'attr').append('exclude_from_bom')
 def save(self):
  for f in ['sym','fp']:
   libname=self.lib
   base=Path(self.src).parent
   libfile=read(base/(f+'-lib-table'))
   for l in list(parts(libfile,'lib')):
    if val(l,'name')=='latch':libfile.remove(l);continue
    inp=Path(val(l,'uri').replace('${KIPRJMOD}',str(base)))
    out=self.folder/inp.name
    if inp.is_file():shutil.copyfile(inp,out)
    else:shutil.copytree(inp,out,dirs_exist_ok=True)
    setval(l,'uri',q('${KIPRJMOD}/'+inp.name))
   sub=libname+('.pretty' if f=='fp' else '.kicad_sym')
   libfile.append(['lib',['name',q(libname)],['type',q('KiCad')],['uri',q('${KIPRJMOD}/'+sub)],['options',q('')],['descr',q('EMC manual selectors')]])
   write(self.folder/(f+'-lib-table'),libfile)
   if f=='fp':
    (self.folder/sub).mkdir(exist_ok=True)
    for k,v in self.modlib.items():write(self.folder/sub/(k+'.kicad_mod'),v)
   else:write(self.folder/sub,['kicad_symbol_lib',['version',20250114],['generator',q('eeschema')]]+list(self.schlib.values()))
  lib=get(self.s,'lib_symbols');used={val(a,'lib_id')for a in parts(self.s,'symbol')}
  lib[1:]=[i for i in lib[1:] if uq(i[1]) in used]
  for s in (self.p,self.s):
   if not get(s,'title_block'):s.insert(4,['title_block'])
   t=get(s,'title_block');setval(t,'title',q(('LISN  /  5 & 50 uH   /   60 V DC   2.5 A' if self.b==1 else 'ISN T8  /  2 or 4 pairs   |   non-PoE')))
   setval(t,'rev',q('M2.0'));setval(t,'date',q('2026-12-13'));rm(t,'comment')
   t.append(['comment',1,q('MANUAL  /  engineering prototype  /  verify before powering')])
  write(self.dest+'.kicad_pcb',self.p);write(self.dest+'.kicad_sch',self.s)
def prune(d,pred):
 for item in d.s[1:].copy():
  k=item[0]
  if k in ['label','no_connect','junction','text','wire']:
   x,y=at(item) if k!='wire' else xyz(get(item,'pts'),'xy')
   if pred(x,y,k,item):d.s.remove(item)
def guard(d,r,x,y,sx,sy):
 f=moddef('Guard_M2_5',[('',0,0,2.7,2.7,2.7)],(0,0,5.6,5.6),[],'Non-plated M2.5 fixing for insulating selector guard')
 f.append(['fp_circle',['center',0,0],['end',2.45,0],['stroke',['width',.14],['type','solid']],['fill','none'],['layer',q('F.SilkS')]])
 d.add('H'+str(r),'GUARD M2.5','Guard','hole',[],[],(sx,sy),(x,y),'',f,note='Fit nonconductive M2.5 standoff and selector guard',nobom=True)
def ledpower(d,xy,dd,loc,ref='J20'):
 j='Connector_JST:JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical'
 d.add(ref,'LED ONLY 5V','LED_bias','pins',['+5V','0V'],['IND_IN','IND_0V'],loc,xy,'B2B-PH-K-S(LF)(SN)',j,note='Floating 5 V DC. No control or measurement return.')
 d.add('D80','BAT54WS','LED_block','diode',['K','A'],['IND_5V','IND_IN'],(loc[0]+42,loc[1]),dd,'BAT54WS-7-F','Diode_SMD:D_SOD-323',note='Reverse isolated indicator supply')
def led(d,i,tag,p,n,xy,rr,sc):
 idx=str(80+i)
 z='IND_A'+idx
 d.add('R'+idx,'1k50','LED_series','r',['A','B'],[p,z],sc,rr,'RC0805FR-071K5L','Resistor_SMD:R_0805_2012Metric')
 d.add('D'+idx,tag+' GREEN','LED_mode','led',['K','A'],[n,z],(sc[0]+42,sc[1]),xy,'LTST-C170KGKT','LED_SMD:LED_0805_2012Metric',note='Green indicator. Pad 1 cathode. Position only.')
def sw(d,i,ns,xy,sch,doc):
 # top view rotated 90 degrees clockwise: 1/2/3 are on the left.
 f=moddef('CL-SB-22B-02T',[(i+1,(-2.2 if i<3 else 2.2),(i%3-1)*2.5,1.4,1.2,0) for i in range(6)],(0,0,6.3,9),[(0,0,3.5,8.5),(0,0,1.5,3.5)],'Nidec CL-SB-22B-02T. DPDT 2 mm. Top actuation. Land span 5.80. Inside 3.00. Pad rows 4.40. Terminal pitch 2.50.',True)
 for x1,y1,x2,y2 in [(-1.85,-3.2,-1.85,-4.35),(-1.85,-4.35,1.85,-4.35),(1.85,-4.35,1.85,-3.2),(-1.85,3.2,-1.85,4.35),(-1.85,4.35,1.85,4.35),(1.85,4.35,1.85,3.2),(-2.1,-3.57,-2.9,-3.57)]:
  f.append(['fp_line',['start',x1,y1],['end',x2,y2],['stroke',['width',.14],['type','solid']],['layer',q('F.SilkS')]])
 d.add('SW'+str(i),'CL-SB-22B-02T','CL_SB_22B','switch',['A1','AC','A2','B1','BC','B2'],ns,sch,xy,'CL-SB-22B-02T',f,'https://www.nidec-components.com/e/catalog/switch/cl-sb.pdf',doc)
def prune_copper(d,fn):
 d.p[1:]=[e for e in d.p[1:] if e[0] not in ('segment','via') or not fn(val(e,'net').lstrip('/'),e[0],xyz(e,'start') if e[0]=='segment' else at(e),xyz(e,'end') if e[0]=='segment' else at(e),val(e,'layer'))]
def strip_silks(d,fn):
 d.p[1:]=[e for e in d.p[1:] if e[0]!='gr_text' or not fn(uq(e[1]))]
