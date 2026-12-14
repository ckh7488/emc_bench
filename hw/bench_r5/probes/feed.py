"""2D quasi-static uniform-dielectric asymmetric stripline estimate.
Finite-volume electrostatics on a conforming non-uniform rectangular grid, PEC boundaries.
Units for width, foil, gaps are mm. Not an estimate of the shielded sensing loop or SMA.
"""
import math, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
def Z(w=.267,h1=.20,h2=1.094,t=.018,er=4.2,side=1.9,n=3):
    def steps(lo,hi,s):
        q=np.linspace(0,1,1+int(math.ceil(n*s)))
        return lo+(hi-lo)*.5*(1-np.cos(q*np.pi))
    # Symmetry on x=0. Horizontal coordinate steps are denser near the foil edge.
    x=np.r_[steps(0,w/2,7),steps(w/2,side,23)[1:]]
    y=np.r_[steps(-h1,0,11),steps(0,t,4)[1:],steps(t,t+h2,20)[1:]]
    ix,iy=np.meshgrid(x,y)
    metal=(ix<=w/2+1e-12)&(iy>=-1e-12)&(iy<t+1e-12)
    boundary=metal|(ix==x[-1])|(iy==y[0])|(iy==y[-1])
    v=metal.ravel().astype(float)
    k=np.arange(ix.size).reshape(ix.shape)
    dx=np.diff(x);dy=np.diff(y)
    ax=np.diff(np.r_[x[0],(x[1:]+x[:-1])/2,x[-1]])
    ay=np.diff(np.r_[y[0],(y[1:]+y[:-1])/2,y[-1]])
    i=np.r_[k[:,:-1].ravel(),k[:-1,:].ravel()]
    j=np.r_[k[:,1:].ravel(),k[1:,:].ravel()]
    c=np.r_[(ay[:,None]/dx[None,:]).ravel(),(ax[None,:]/dy[:,None]).ravel()]
    M=coo_matrix((np.r_[c,c,-c,-c],(np.r_[i,j,i,j],np.r_[i,j,j,i])),shape=(ix.size,ix.size)).tocsr()
    f=~boundary.ravel();v[f]=spsolve(M[f,:][:,f],-(M@v)[f])
    C=2*(c*(v[i]-v[j])**2).sum()*8.8541878128e-12*er
    return math.sqrt(er)/(299792458*C)

if __name__ == "__main__":
    for dense in [3,4,5]:
        print(f"N={dense}  Z0≈{Z(n=dense):.3f} ohm")
    # One combined change at a time, illustrative limits, no material spread implied.
    for w, h, er in [(.247,.220,4.0),(.287,.180,4.4)]:
        print(f"w={w}, h1={h}, er={er}  Z0≈{Z(w=w,h1=h,er=er,n=4):.3f} ohm")
