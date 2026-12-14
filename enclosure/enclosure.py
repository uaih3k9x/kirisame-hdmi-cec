"""Kirisame CEC A5. All dimensions mm. XY from board's upper left in top view.
Local Z runs from the exterior print bed toward the seam in both parts."""
import math,struct,collections,zipfile,xml.etree.ElementTree as ET
from pathlib import Path
from itertools import product
H=11.2
W=48
D=34.4
screws=list(product((2.5,41.5),(-2.7,26.7)))
def model(top,window=False):
 boxes=[]
 def box(x,X,y,Y,z,Z,add=True):
  boxes.append((add,x,X,y,Y,z,Z))
 box(-2,46,-5.2,29.2,0,H)
 # clear chamber and 44.6 x 24.6 seat
 box(-.3,44.3,1.05,22.95,1.6,H,False)
 box(-.3,44.3,-.3,24.3,H-.94,H,False)
 # Keep solder mask clear of support rails in the XIAO zone
 box(11,34,-.3,24.3,1.6,H,False)
 # Connector openings for a plug shell up to 20 mm wide
 box(-2,1,1.5,22.5,1.6 if top else H-3,H,False)
 box(43,46,1.5,22.5,H-3 if top else 1.6,H,False)
 box(14.25,30.75,22,29.2,2.8 if top else H-2.4,H,False)
 # Machined flat-land for pilot starts. Bottom clearance is through.
 hole=.85 if top else 1.2
 for x,y in screws:box(x-hole,x+hole,y-hole,y+hole,4 if top else 0,H,False)
 if top and window:
  box(14.9,30.1,3.25,17.9,0,1.6,False)
 # Flush recessed grille accents. Three short grooves mark HOST, one marks TV.
 if top:
  for x in [3.3,5.1,6.9,40.7]:box(x,x+.85,8.5,15.5,0,.45,False)
 else:
  for i in range(4):box(14.5,29.5,7.8+i*2.5,8.9+i*2.5,0,.4,False)
 axes=[set() for i in range(3)]
 for _,*p in boxes:
  for n in range(3):axes[n].update(p[2*n:2*n+2])
 for a,b in screws:
  for i in range(-5,6):
   axes[0].add(round(a+hole*i/5,6));axes[1].add(round(b+hole*i/5,6))
 for a,b in product((.2,43.8),(-3,27)):
  for i in range(-8,9):
   axes[0].add(round(a+2.2*i/8,6));axes[1].add(round(b+2.2*i/8,6))
 # Grid is conformal. Map square boundary loops to circles on every layer.
 X,Y,Z=[sorted(set(round(v,6) for v in l)) for l in axes]
 X=[x for x in X if -2<=x<=46];Y=[y for y in Y if -5.2<=y<=29.2]
 def idx(v,x):return v.index(round(x,6))
 solids=set()
 for add,x,X1,y,Y1,z,Z1 in boxes:
  cells=product(range(idx(X,x),idx(X,X1)),range(idx(Y,y),idx(Y,Y1)),range(idx(Z,z),idx(Z,Z1)))
  (solids.update if add else solids.difference_update)(cells)
 verts=[];lookup={};tri=[]
 def vertex(v):
  if v in lookup:return lookup[v]
  i,j,k=v;x,y,z=X[i],Y[j],Z[k]
  for a,b in screws:
   dx,dy=x-a,y-b;r=max(abs(dx),abs(dy))
   if 0<r<=hole+.000001:
    t=r/math.hypot(dx,dy);x=a+t*dx;y=b+t*dy
  # Clip each 2.2 mm corner by radial mapping with smooth tangent to the sides.
  a=.2 if x<.2 else 43.8 if x>43.8 else x
  b=-3 if y<-3 else 27 if y>27 else y
  dx,dy=x-a,y-b
  if dx and dy:
   t=max(abs(dx),abs(dy))/math.hypot(dx,dy);x=a+t*dx;y=b+t*dy
  # Top flips around X when assembled. Bottom faces the print bed.
  p=tuple(round(n,6) for n in (x+2,y+5.2 if top else 29.2-y,z))
  lookup[v]=len(verts);verts.append(p);return len(verts)-1
 for q in sorted(solids):
  for d in range(3):
   for step in (-1,1):
    s=list(q);s[d]+=step
    if tuple(s) in solids:continue
    face=[]
    for u,v in [(0,0),(1,0),(1,1),(0,1)]:
     t=list(q);t[d]+=int(step>0);t[(d+1)%3]+=u;t[(d+2)%3]+=v;face.append(vertex(tuple(t)))
    if (step<0)==top:face.reverse()
    a,b,c,f=face;tri.extend([(a,b,c),(a,c,f)])
 return verts,tri
def normal(a,b,c):
 x,y,z=[v-u for u,v in zip(a,b)];i,j,k=[v-u for u,v in zip(a,c)]
 return (y*k-j*z,z*i-k*x,x*j-i*y)
def export(filename,m):
 verts,tri=m;edges=collections.Counter();vol=0
 with open(filename+'.stl','wb') as out:
  out.write(bytes(80)+struct.pack('<I',len(tri)))
  for i,j,k in tri:
   a,b,c=verts[i],verts[j],verts[k];n=normal(a,b,c);s=math.hypot(*n)
   assert s>1e-10
   out.write(struct.pack('<12fH',*[u/s for u in n],*a,*b,*c,0))
   edges.update([(i,j),(j,k),(k,i)]);vol+=sum(x*y for x,y in zip(n,a))/6
 assert all(n==1 and edges[j,i]==1 for (i,j),n in edges.items()) and vol>0
 print(filename,len(tri),'faces',round(vol/1000,2),'cm3, manifold')
def plate(path,objects):
 lines=['<?xml version="1.0" encoding="UTF-8"?>','<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><resources>']
 items=[]
 for n,(name,(v,f)) in enumerate(objects,1):
  lines.append(f'<object id="{n}" type="model" name="{name}"><mesh><vertices>')
  lines.extend(f'<vertex x="{x}" y="{y}" z="{z}"/>' for x,y,z in v)
  lines.append('</vertices><triangles>')
  lines.extend(f'<triangle v1="{x}" v2="{y}" v3="{z}"/>' for x,y,z in f)
  lines.append('</triangles></mesh></object>')
  items.append(f'<item objectid="{n}" transform="1 0 0 0 1 0 0 0 1 {68+(n-1)*55} 100 0"/>')
 lines+=['</resources><build>',*items,'</build></model>']
 with zipfile.ZipFile(path+'.3mf','w',zipfile.ZIP_DEFLATED) as z:
  z.writestr('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
  z.writestr('_rels/.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
  z.writestr('3D/3dmodel.model',''.join(lines))
if __name__=='__main__':
 base=model(False);lid=model(True);service=model(True,True)
 for name,m in [('Base',base),('Lid',lid),('Service',service)]:export(name,m)
 for name,m in [('Closed',lid),('Window',service)]:plate('A5-'+name,[('Base',base),(name,m)])
