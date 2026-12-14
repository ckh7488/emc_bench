from sx import *
def rot(x,y,deg):
 co=round(math.cos(math.radians(deg)),8);si=round(math.sin(math.radians(deg)),8)
 return (round(x*co+y*si,6),round(-x*si+y*co,6))
def globalpt(f,p):
 a=get(f,'at');ang=float(a[3]) if len(a)>3 else 0
 x,y=rot(*at(p),ang)
 return round(float(a[1])+x,6),round(float(a[2])+y,6)
