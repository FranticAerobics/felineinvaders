"""The app icon of the sheet (lime cat on black) as clean curves -> docs/icon.svg (stills.py makes the two PNG sizes from it)"""
import cv2, os, re, subprocess, sys, tempfile
import numpy as np
from place import SHEET, SITE
from svgpathtools import svg2paths, CubicBezier, Line
UP=8; X0,Y0,X1,Y1=925,200,1215,492
im=cv2.cvtColor(cv2.imread(SHEET),cv2.COLOR_BGR2RGB)[Y0:Y1,X0:X1]; OUT=SITE
dark=(im.max(2)<60).astype(np.uint8); n,l,s,_=cv2.connectedComponentsWithStats(dark); k=1+np.argmax(s[1:,4]); tx,ty,tw,th=s[k,:4]; black=np.median(im[l==k],0).astype(int); print("tile",tx,ty,tw,th,"black",black)
F=cv2.resize(im.max(2).astype(np.float32),None,fx=UP,fy=UP,interpolation=cv2.INTER_CUBIC); F=cv2.GaussianBlur(F,(0,0),.42*UP); light=(F>126).astype(np.uint8); n,lab=cv2.connectedComponents(light,connectivity=4)
def curves(m):
    with tempfile.TemporaryDirectory() as d:
        cv2.imwrite(d+"/a.pgm",((1-np.pad(m,8))*255).astype(np.uint8)); subprocess.run(["potrace","-s","-t","60","-a","0.95","-O","1.1","-o",d+"/a.svg",d+"/a.pgm"],check=True); t=open(d+"/a.svg").read()
        sx,sy=map(float,re.search(r"scale\(([-\d.]+),([-\d.]+)\)",t).groups()); px,py=map(float,re.search(r"translate\(([-\d.]+),([-\d.]+)\)",t).groups()); f=lambda z:((z.real*sx+px-8)/UP-tx,(z.imag*sy+py-8)/UP-ty); g=lambda z:"%.1f %.1f"%f(z); o=""
        for p in svg2paths(d+"/a.svg")[0]:
            for c in p.continuous_subpaths():
                o+="M"+g(c[0].start)
                for q in c: o+=("C"+" ".join(map(g,(q.control1,q.control2,q.end)))) if isinstance(q,CubicBezier) else "L"+g(q.end)
                o+="Z"
    return re.sub(r"\.0(?=\D)","",o).replace(" -","-")
at=lambda x,y:lab[int((y-8)/2*UP),int((x-6)/2*UP)]          # places read off the enlarged picture
P={}
for name,pts in dict(lime=[(330,480)],white=[(290,365),(415,350)],nose=[(375,424)]).items():
    ids={at(*p) for p in pts}; assert 0 not in ids,(name,ids); m=np.isin(lab,list(ids)).astype(np.uint8); c=np.median(im[cv2.erode(cv2.resize(m,im.shape[1::-1],interpolation=cv2.INTER_AREA),np.ones((3,3)))>0],0).astype(int); P[name]=curves(m); print(name,"colour in the file",c,"area",round(m.sum()/UP**2),"length",len(P[name]))
r=.232*tw
svg=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {tw} {tw}"><rect width="{tw}" height="{tw}" rx="{r:.0f}"/><g transform="translate(0 {(tw-th)/2:g})" fill-rule="evenodd"><path fill="#bf0" d="{P["lime"]}"/><path fill="#fff" d="{P["white"]}"/><path fill="#f6aac6" d="{P["nose"]}"/></g></svg>'
open(OUT+"/icon.svg","w").write(svg); print("icon.svg",len(svg))
