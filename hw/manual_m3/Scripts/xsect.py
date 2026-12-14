"""Quasi-static 2D strip pair above finite unbacked FR4 slab. Half-plane odd mode."""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
def geom(a,b,dx=.01,stretch=1.18):
 if b<=a:return []
 l=0;x=[a];d=dx
 while 1:
  if x[-1]+1.48*d>=b:break
  x.append(x[-1]+d);d*=stretch
 return [*x,b]
def calc(w,g,er=4.2,mask=3.5,t=1.50,tm=.015,th=.035,dx=.01):
 h=g/2;u=w+h
 x=np.unique([*geom(0,h,dx,1.),*geom(h,h+.5*w,dx,1.12),*[u-(p-h) for p in geom(h,h+.5*w,dx,1.12)],*geom(u,50,dx,1.15),u+tm])
 x=np.unique(np.round(x,7));y=np.unique(np.round([*[-p for p in geom(0,t,dx,1.13)],*[-p for p in geom(t,48,.18,1.17)],0,tm,th,th+tm,*geom(th+tm,48,dx,1.16)],7))
 X,Y=np.meshgrid(x,y);active=(X>=h-1e-7)&(X<=u+1e-7)&(Y>=0)&(Y<=th)
 fixed=(X==0)|active
 xc,yc=np.meshgrid((x[1:]+x[:-1])/2,(y[1:]+y[:-1])/2)
 ep=np.where(yc<0,np.where(yc>-t,er,1),np.where((yc<tm)|((xc>=h-tm)&(xc<u+tm)&(yc<th+tm)),mask,1))
 def cap(e):
  i=np.arange(X.size).reshape(X.shape)
  r=np.r_[i[:,:-1].ravel(),i[:-1,:].ravel()];s=np.r_[i[:,1:].ravel(),i[1:,:].ravel()]
  d=e*np.diff(y)[:,None]/np.diff(x)[None,:];m=e*np.diff(x)[None,:]/np.diff(y)[:,None]
  q=np.r_[(np.pad(d,[(1,0),(0,0)])+np.pad(d,[(0,1),(0,0)])).ravel(),(np.pad(m,[(0,0),(1,0)])+np.pad(m,[(0,0),(0,1)])).ravel()]/2
  mat=coo_matrix((np.r_[q,q,-q,-q],(np.r_[r,s,r,s],np.r_[r,s,s,r])),shape=(X.size,)*2).tocsr()
  v=active.astype(float).ravel()*.5;z=~fixed.ravel()
  v[z]=spsolve(mat[z,:][:,z],-(mat@v)[z])
  return (mat@v)[active.ravel()].sum()*8.8541878128e-12
 c=cap(ep);c0=cap(ep*0+1)
 return 1/(299792458*np.sqrt(c*c0)),c/c0,c*1e12
if __name__=='__main__':
 for w,g in [(1.2,.55),(.90,.45),(.9,.25),(.92,.26),(.96,.27),(1,.28),(1.02,.30),(1.04,.3),(1.05,.30),(1.06,.32),(1.08,.33),(1.08,.34),(1.10,.35),(1.10,.36),(1.12,.35)]:
  print(w,g,*[round(x,3)for x in calc(w,g)],flush=True)
