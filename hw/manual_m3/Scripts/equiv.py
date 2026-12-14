from pathlib import Path
import xml.etree.ElementTree as ET,numpy as np,hashlib,re,json
from shapely.geometry import Polygon
from shapely.ops import unary_union
from shapely import intersects_xy
def key(doc):
 a=doc.find('ContinuousStructure')
 b=a.find('RectilinearGrid')
 x,y=[np.fromstring(b.find(t+'Lines').text,sep=',')for t in 'XY']
 shapes={};other=[]
 for prop in a.find('Properties'):
  if re.fullmatch(r'v\d+',prop.get('Name','')):prop.set('Name','via')
  if prop.find('Primitives/Polygon') is None:
   other.append(ET.tostring(prop));continue
  for poly in prop.find('Primitives'):
   k=(prop.tag,poly.get('Elevation'),poly.get('Priority'))
   shapes.setdefault(k,[]).append(Polygon([(float(t.get('X1')),float(t.get('X2')))for t in poly]))
 return ET.tostring(b),ET.tostring(doc.find('FDTD')),sorted(other),{k:unary_union(v)for k,v in shapes.items()},x,y
def compare(file1,file2):
 a,b=[key(ET.parse(p))for p in (file1,file2)]
 assert a[:3]==b[:3] and a[3].keys()==b[3].keys()
 print(file1,file2,'mesh, excitation, boundaries, ports, R, solids identical')
 for name,P in a[3].items():
  Q=b[3][name];x,y=a[4:];tot=0
  for u,v in ((x,y),((x[1:]+x[:-1])*.5,y),(x,(y[1:]+y[:-1])*.5)):
   tot+=int(np.count_nonzero(intersects_xy(P,u[:,None],v)!=intersects_xy(Q,u[:,None],v)))
  print(name,'difference_mm2',P.symmetric_difference(Q).area,'vertex + edge samples changed',tot)
  assert tot==0
if __name__=='__main__':
 for t in ['EM','Pulse']:
  for j in ('I2','I4'):
   loc=Path(t)/('M3_'+j+'_250')/'model.xml'
   compare(loc,Path('Regenerated')/loc)
