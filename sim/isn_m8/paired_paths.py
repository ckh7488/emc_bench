"""Additional comparisons. The alternate terminations here are deliberately absent from the actual BOM."""
from model_check import *
def pathcheck(k):
 f0,s0,_=load_file(SFILE)
 f,ss=np.load('work/lt.npz').values()
 order=[0,1,3,2];ss=ss[:,order][:,:,order]
 inputs={'S4P':interp(f0,s0,f),'rev22a':ss}
 rows=[];summary=[];baseline=[]
 extra=''.join(f'Rcheck{i} a{i} trial{i} 1800\nCcheck{i} trial{i} 0 10n\n'for i in range(8))
 for typ in ['cm','dm']:
  path=Path('net')/(typ+'_'+k+'.cir')
  for name,insert in [('M8',''),('hypothesis',extra)]:
   tmp=Path('work')/('pathcheck_'+typ+'_'+k+'.cir')
   tmp.write_text(path.read_text().replace('.control',insert+'.control'))
   b=Board(tmp)
   for label,S in inputs.items():
    a=b.run(f,S)
    if typ=='cm':
     for load,value in [('25ohm',25.),('RC',75/int(k[1])+1/(2j*np.pi*f*1e-9))]:
      z,h=change_ae(a,f,value)
      summary.append(dict(mode=k,model=label,design=name,ae=load,**dec(k,f,z,h)))
    else:
     through,reflection,sma=dm(a)
     for i in range(int(k[1])):
      near=2*(a[:,1:9:2,i]-a[:,2:9:2,i])
      far=2*(a[:,9:17:2,i]-a[:,10:17:2,i])
      for top in (30,80,100):
       p=f<=top*1e6
       rows.append(dict(mode=k,model=label,design=name,driven_pair=i+1,top_MHz=top,min_through_dB=db(through[p,i]).min(),max_reflection_dB=db(reflection[p,i]).max(),max_NEXT_dB=db(np.delete(near[p],i,axis=1)).max(),max_FEXT_dB=db(np.delete(far[p],i,axis=1)).max(),max_SMA_dB=db(sma[p,i]).max()))
    print(k,typ,name,label,flush=True)
 # The previous model decks are optional for this historical control.
 old=Path('../isn_m7/net')/('cm_'+k+'.cir')
 if old.is_file():
  vendor=vendor_deck(VFILE)[2]
  tx=net_direct(k,vendor,old)
  ff,zz,hh=direct(tx,'previous'+k)
  one=next(r for r in csv.DictReader(open('../isn_m7/out/secondary_model.csv')) if r['order']=='1243' and r['mode']==k and r['setup']=='RJ')
  for edge in [30,80]:
   assert abs(abs(zz[ff==edge*1e6][0])-float(one['Z'+str(edge)]))<1e-4
  for j,fr in enumerate(ff):
   baseline.append(dict(mode=k,net_sha256=hashlib.sha256(old.read_bytes()).hexdigest(),model='rev22a',MHz=fr/1e6,ohm=abs(zz[j]),deg=np.angle(zz[j],deg=True),loss_dB=-db(hh[j])))
 return rows,summary,baseline
if __name__=='__main__':
 SFILE,VFILE=sys.argv[1:3]
 assert load_file(SFILE)[2]==EXPECTED
 assert vendor_deck(VFILE)[1]==json.loads((out/'secondary_source.json').read_text())['lf_sha256']
 with Pool(2)as pool:results=pool.map(pathcheck,['D4','D2'])
 for title,blocks in zip(['paired_differential','paired_termination','previous_direct'],zip(*results)):
  batch=[row for rows in blocks for row in rows]
  if batch:save(title+'.csv',batch)
