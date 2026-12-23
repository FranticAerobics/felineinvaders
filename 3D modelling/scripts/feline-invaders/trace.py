"""Step 1: the sheet -> every colour island of the main logo as a smooth outline (shapes.json, in pixels of the sheet, y down) and a check of the outline the pieces make together."""
import cv2, json, subprocess, sys, tempfile, os
from place import SHEET
import numpy as np
from svgpathtools import svg2paths
from shapely.geometry import Polygon, MultiPolygon, Point, LineString, box, mapping, shape
from shapely.ops import unary_union
from shapely import affinity
UP=6; CUT=915
im=cv2.cvtColor(cv2.imread(SHEET),cv2.COLOR_BGR2RGB)[:, :CUT]; H,W=im.shape[:2]
F=cv2.resize(im.max(2).astype(np.float32),None,fx=UP,fy=UP,interpolation=cv2.INTER_CUBIC); F=cv2.GaussianBlur(F,(0,0),.55*UP)          # half a pixel of calm: the file has a faint ripple along its edges
light=(F>126).astype(np.uint8)
def trace(mask,alpha=1.05,opt=.35):
    with tempfile.TemporaryDirectory() as d:
        cv2.imwrite(d+"/a.pgm",((1-np.pad(mask,8))*255).astype(np.uint8)); subprocess.run(["potrace","-s","-t","60","-a",str(alpha),"-O",str(opt),"-o",d+"/a.svg",d+"/a.pgm"],check=True)
        t=open(d+"/a.svg").read(); h=mask.shape[0]+16; loops=[]
        import re; sx,sy=map(float,re.search(r"scale\(([-\d.]+),([-\d.]+)\)",t).groups()); tx,ty=map(float,re.search(r"translate\(([-\d.]+),([-\d.]+)\)",t).groups())
        for p in svg2paths(d+"/a.svg")[0]:
            for c in p.continuous_subpaths():
                q=[]
                for s in c:
                    L=s.length()*abs(sx)/UP; n=max(1,int(np.ceil(L/ .5))) if type(s).__name__!="Line" else max(1,int(np.ceil(L/1.5)))
                    q+=[s.point(k/n) for k in range(n)]
                q=np.array([(z.real*sx+tx,z.imag*sy+ty) for z in q])/1.0; loops.append((q-8)/UP)
    # potrace writes points; its svg is in pt, one unit per pixel of the mask
    P=[Polygon(q).buffer(0) for q in loops if len(q)>3]; P.sort(key=lambda p:-p.area); out=[]
    for p in P:
        for k,o in enumerate(out):
            if o.contains(p.representative_point()) and o.buffer(.01).contains(p): out[k]=o.difference(p); break
        else: out.append(p)
    return unary_union(out)
n,lab=cv2.connectedComponents(light,connectivity=4)
SEED=dict(ufo_dome=(510,85),ufo_ring=(362,170),lamp_l=(436,170),lamp_c=(511,167),lamp_r=(586,170),lime_head=(281,132),lime_chest=(250,560),cyan=(745,187),beam=(505,400),bow_l=(742,320),bow_knot=(776,346),bow_r=(811,367),
 lime_eye_l=(290,400),lime_eye_r=(404,380),cyan_eye_l=(610,392),cyan_eye_r=(717,421),lime_nose=(373,446),cyan_nose=(641,453),tongue=(641,487),star_l=(121,532),star_r=(839,542),
 F=(100,745),E=(265,745),L=(405,745),I=(500,745),N=(565,745),E2=(745,745),i=(75,870),n=(130,870),v=(290,850),a=(425,800),d=(480,880),e=(590,890),r=(690,880),s=(800,895))
G={}
for k,(x,y) in SEED.items():
    l=lab[int(y*UP),int(x*UP)]
    if not l: print("nothing at",k); continue
    m=(lab==l).astype(np.uint8); ys,xs=np.nonzero(m); y0,y1,x0,x1=max(ys.min()-4,0),ys.max()+5,max(xs.min()-4,0),xs.max()+5
    G[k]=affinity.translate(trace(m[y0:y1,x0:x1]),x0/UP,y0/UP)
# the mouth holds two colours: the pink inside and the pale tongue
T=cv2.resize(im.astype(np.float32),None,fx=UP,fy=UP,interpolation=cv2.INTER_CUBIC); l=lab[int(487*UP),int(641*UP)]; inner=(lab==l)&(T[...,1]<140); m=inner.astype(np.uint8); m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((UP,UP),np.uint8)); n_,l_,s_,_=cv2.connectedComponentsWithStats(m); m=(l_==1+np.argmax(s_[1:,4])).astype(np.uint8)
G["tongue_in"]=trace(m); G["tongue"]=G["tongue"].difference(G["tongue_in"].buffer(.3)).buffer(-.5).buffer(.5)
bg=lab==lab[5,5]; m=np.zeros_like(light); m[~bg]=1; cs,_=cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); m=cv2.drawContours(np.zeros_like(m),[max(cs,key=cv2.contourArea)],-1,1,cv2.FILLED)
# the thin line of the sheet touches the letters: anything thinner than 4 pixels goes
k=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(4*UP+1,)*2); m=cv2.morphologyEx(m,cv2.MORPH_OPEN,k); G["outline"]=trace(m)
json.dump({k:mapping(g) for k,g in G.items()},open("shapes.json","w"))
for k,g in G.items(): print(f"{k:12} {g.geom_type:12} area {g.area:9.0f}  holes {sum(len(p.interiors) for p in (g.geoms if hasattr(g,'geoms') else [g]))}  box {[round(v) for v in g.bounds]}")
# check: draw the traced shapes over the file
vis=cv2.resize(im,None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC)
for k,g in G.items():
    for p in (g.geoms if hasattr(g,"geoms") else [g]):
        for r in [p.exterior,*p.interiors]: cv2.polylines(vis,[np.round((np.array(r.coords)+0)*2*16).astype(np.int32)],True,(255,120,0) if k!="outline" else (120,0,255),2,cv2.LINE_AA,4)
cv2.imwrite("trace.png",cv2.cvtColor(vis,cv2.COLOR_RGB2BGR))
