"""Identification models for KiCad map renders only. Dimensions are illustrative.
Local coordinates follow the footprint (mm, +y down, +z above the front)."""
from math import cos, sin, pi, tau
from pathlib import Path
import numpy as np

steel, tin, gold, bronze = 'abb5bf', 'dfe2e1', 'ecad39', 'ae5b22'
black, rubber, grey, red = '191e22', '2c3235', '50565b', 'd72717'


class Model:
    def __init__(self):
        self.lines = ['#VRML V2.0 utf8']

    def mesh(self, sections, color, closed=True, smooth=False):
        # KiCad reads VRML at 0.1 inch/unit. A reflected Y axis reverses face order.
        pts = np.array(sections).reshape(-1, 3) / [2.54, -2.54, 2.54]
        coords = ','.join('%.5f %.5f %.5f' % tuple(p) for p in pts)
        n = len(sections[0])
        faces = []
        for k in range(len(sections)-1):
            for i in range(n):
                a, b = k*n+i, k*n+(i+1)%n
                faces.append([a, a+n, b+n, b])
        if closed:
            faces.extend([list(range(n)), list(range(len(pts)-1, len(pts)-1-n, -1))])
        idx = ','.join(' '.join(map(str, f))+' -1' for f in faces)
        rgb = ' '.join('%.4f' % (i/255) for i in bytes.fromhex(color))
        shine = '.65 .58 .48' if color in (gold, bronze, tin, steel) else '.18 .18 .18'
        self.lines.append(f'Shape {{ appearance Appearance {{ material Material {{ diffuseColor {rgb} specularColor {shine} shininess 0.48 }} }} geometry IndexedFaceSet {{ solid FALSE creaseAngle {1 if smooth else 0} coord Coordinate {{ point [ {coords} ] }} coordIndex [ {idx} ] }} }}')

    def box(self, x, y, z, w, d, h, color, bevel=0):
        a, b, c = w/2, d/2, bevel
        ring = [(-a,-b),(a,-b),(a,b),(-a,b)] if not c else [
            (-a+c,-b),(a-c,-b),(a,-b+c),(a,b-c),(a-c,b),(-a+c,b),(-a,b-c),(-a,-b+c)]
        self.mesh([[(x+i,y+j,k) for i,j in ring] for k in (z,z+h)],color)

    def turn(self, x, y, profile, color, n=36, sideways=False, z=0):
        def circle(r, height):
            return [(x-height,y+r*cos(a),z-r*sin(a)) if sideways else
                    (x+r*cos(a),y+r*sin(a),height) for a in (tau*i/n for i in range(n))]
        rings = [circle(*p) for p in profile]
        hollow = profile[0] == profile[-1]
        self.mesh(rings,color,not hollow,n>10)

    def tube(self, points, radius, color, n=8):
        path = np.asarray(points)
        tangent = np.gradient(path, axis=0)
        tangent /= np.linalg.norm(tangent,axis=1)[:,None]
        u = np.eye(3)[np.argmin(np.abs(tangent[0]))]
        rings = []
        for t,pt in zip(tangent,path):
            u = u - t*np.dot(t,u)
            u /= np.linalg.norm(u)
            v = np.cross(t,u)
            rings.append([pt+radius*(u*cos(a)+v*sin(a)) for a in (tau*i/n for i in range(n))])
        self.mesh(rings,color,smooth=True)

    def save(self,path):
        path.write_text('\n'.join(self.lines)+'\n',encoding='ascii')
        return path


def model(name):
    m=Model()
    box,turn=m.box,m.turn
    if name=='sma':
        for y in [-3.98,3.98]:
            for z in [-2.55,.02]:
                box(2,y,z,5.5,1.15,.93,gold)
        box(1.3,0,.04,3.9,1,.51,gold)
        box(-1,0,-4.02,1.84,9,6.44,gold,.33)
        profile=[(3.2,1.8),(3.2,2.8),(2.77,3.2)]
        for i in range(7):
            t=3.35+.70*i
            profile.extend([(2.83,t),(3.16,t+.31),(3.15,t+.42)])
        profile.extend([(2.76,8.2),(2.76,9),(2.25,9),(2.25,1.8),(3.2,1.8)])
        turn(0,0,profile,gold,sideways=True,z=-.8)
        turn(0,0,[(2.26,2),(2.26,7.6)],'f4e9ce',sideways=True,z=-.8)
        turn(0,0,[(.67,7.6),(.67,7.68)],black,sideways=True,z=-.8)
    elif name=='banana':
        for x,c in [(-10,red),(10,black)]:
            turn(x,0,[(6.4,0),(6.4,1.1),(5.3,1.5),(5.3,6),(4.9,6.6),(3,6.6),(2.46,6.05),(2.46,0),(6.4,0)],c)
            turn(x,0,[(2.49,0),(2.49,6.1),(2.05,6.1),(2.05,0),(2.49,0)],tin)
            turn(x,0,[(2.08,-1.4),(2.08,.02)],'0b0d10')
    elif name.startswith('rj'):
        # Local mouth faces -Y. The EUT and AE land patterns are opposed.
        box(0,-.5,.08,15.9,19.8,13.3,steel,.34)
        box(0,-10.43,2.35,12.45,.21,8.72,black)
        box(0,-10.46,10.2,6.3,.2,2.35,black)
        box(0,-10.57,2.9,11.9,.15,7.7,'0f1417')
        for i in range(8):
            box((i-3.5)*1.02,-10.69,3.4,.45,.14,2,gold)
        for x in (-5.7,5.7):
            box(x,-.75,13.41,2,10,.14,grey)
            box(x,-1.28,13.57,1.76,8.7,.25,tin)
            box(x,-10.14,13.38,3,.58,.27,tin)
        box(0,4,13.4,4,1.5,.2,rubber)
        box(0,-6.15,13.4,4.6,3,.17,tin)
    elif name=='ser':
        for x in (-5.075,5.075):
            box(x,12.4,0,3.8,6.5,.8,tin)
            box(x,10.9,.5,3.4,1.4,6.1,bronze)
        box(0,0,.6,27.5,24.1,3.25,rubber,2.1)
        for i in range(6):
            turn(0,0,[(11.6,3.8+2*i),(12.2,4.13+2*i),(12.2,5.45+2*i),(11.6,5.7+2*i)],bronze)
        box(0,0,15.6,27.5,23.2,2.8,'363b3e',2.1)
        box(0,0,18.41,25.95,21.65,.12,'424648',1.9)
        turn(-9.4,7.2,[(1,18.55),(1,18.61)],tin)
        for i,digit in enumerate(['bc','afgcd','abgcd']):
            x=(i-1)*4.4
            for j,k in enumerate('agd'):
                if k in digit: box(x,3*j-3,18.58,2.7,.48,.05,tin,.15)
            for k,dx,dy in [('b',1,-1),('c',1,1),('e',-1,1),('f',-1,-1)]:
                if k in digit: box(x+1.42*dx,1.5*dy,18.58,.48,2.55,.05,tin,.14)
    elif name=='coil':
        pts=[(-13.325,9.35,-1),(-13.325,9.35,5.6),(-13.325,8,6.3)]
        pts.extend([(-13.325+26.65*t,5.5*cos(51*pi*t),6.5+5.5*sin(51*pi*t)) for t in np.linspace(0,1,613)])
        m.tube(pts+[(13.325,-8,6.3),(13.325,-9.35,5.6),(13.325,-9.35,-1)],.45,'cc6c22')
    elif name.startswith('core'):
        stack=2 if 'sense' in name else 1
        h=17.5*stack+2.1
        for k in range(stack):
            z=2.1+17.5*k
            turn(0,0,[(15.9,z),(16.15,z+.4),(16.15,z+17.1),(15.9,z+17.5),
                      (11.35,z+17.5),(11.35,z),(15.9,z)],'274457',64)
        # Wire bundles indicate occupied space, not a winding pattern.
        pairs=int(name[-1])
        turns=7 if stack==2 else 10
        for j in range(pairs):
            for i in range(turns):
                a=tau*(j+(i+.9)/(turns+1))/pairs
                for sign,c in [(-1,'eee4d0'),(1,['257abe','d86a1c','29845c','805136'][j])]:
                    path=[(17.25,3),(17.25,h-.2),(17,h+.65),(16.1,h+1.1),(11.55,h+1.1),
                          (10.55,h+.7),(10.25,h),(10.25,2.3),(10.65,1.45),(11.55,1.1),
                          (16.05,1.1),(17,1.65),(17.25,3)]
                    m.tube([(r*cos(a)-sign*.38*sin(a),r*sin(a)+sign*.38*cos(a),z) for r,z in path],.39,c)
    elif name=='toggle':
        box(0,0,.6,14.4,13,10.4,'823b23',.7)
        box(0,0,10.9,14.55,13.1,1.2,steel,.6)
        turn(0,0,[(4.3,12),(4.3,14)],tin,6)
        turn(0,0,[(3.1,14),(3.1,17),(2.68,17.4)],steel)
        turn(0,0,[(1.7,17.4),(1.6,24),(2.1,27),(1.45,27.6)],tin)
    elif name=='fuse':
        turn(0,0,[(2.4,-10),(2.4,10)],'ede5cf',sideways=True,z=4)
        for x in [-10,5]:
            turn(0,0,[(2.55,x),(2.55,x+5)],tin,sideways=True,z=4)
            for y in (-2.5,2.5):box(x+2.5,y,.2,4,.62,5.6,steel)
    elif name=='socket':
        turn(0,0,[(1.75,0),(1.75,1.4),(1.08,1.4),(1.08,0),(1.75,0)],gold)
    elif name=='transformer':
        for y in (-6,6):
            for x in (-2.54,0,2.54):box(x,y,.1,1.18,2.5,.7,tin)
        box(0,0,.4,8.7,10.6,5.3,rubber,.42)
        turn(-3,-4,[(.4,5.7),(.4,5.78)],tin)
    elif name=='sl5':
        for x in (-3.1,3.1):
            for y in (-3.8,3.8):box(x,y,.05,1.3,2.2,.62,tin)
        box(0,0,.54,8.6,7,4.2,rubber,.6)
        box(0,0,4.75,6.1,4.9,.22,grey,.45)
    elif name=='tvs':
        box(0,0,.1,2.8,1.6,.9,rubber,.14)
    else: raise KeyError(name)
    return m
