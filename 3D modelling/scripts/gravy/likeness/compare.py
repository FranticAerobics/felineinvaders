"""compare.py <folder> <pictures,with,commas> : the same patches of him in his pictures and on the model, through the same cameras: how far apart the colours are."""
from paths import *
import sys, json, numpy as np, cv2, warnings; warnings.filterwarnings('ignore')
S=WORK; D=sys.argv[1]; names=sys.argv[2].split(",") if len(sys.argv)>2 else ["cart","laptop","crates","burger","bath","crumbs","lettuce"]
argv=sys.argv; sys.argv=["x"]; import form
z=np.load(form.OUT/"skin.npz"); v=z["v"].astype(float); p=z["even"].astype(float); d=np.load(form.OUT/"form.npz"); V=json.load(open(S+"views.json")); x,y,h=p.T; ay=np.abs(y); e=np.linalg.norm(p-d["eye"]*np.c_[np.ones(len(p)),np.sign(y),np.ones(len(p))],axis=1); ear=z["ear"]; hide=z["hide"]; ez=d["eye"][2]
P=dict(cheek=(x>.36)&(x<.54)&(h>.74)&(h<.87)&(e>.10),brow=(h>.985)&(x>.36)&(x<.50)&(ear<.05)&(e>.09),neck=(x>.18)&(x<.32)&(h>.66)&(h<.86)&(ear<.05),lid=(e<.068)&((h>ez+.012)&(h<ez+.034)),bag=(e<.066)&(h<ez-.016)&(h>ez-.030),nose=(x>.665)&(h>.83)&(ay<.085)|((x>.60)&(h>.90)&(ay<.05)),lip=(x>.66)&(h>.730)&(h<.775)&(ay>.025)&(ay<.085),chin=(x>.60)&(h>.665)&(h<.690)&(ay<.07),ear=(ear>.9)&(h>.985))
lab=np.zeros(len(p),int)
for i,k in enumerate(P): lab[P[k]]=i+1
def region(n):
    q=V[n]; R=np.array(q["R"]); Y=(v-np.array(q["at"]))@R.T; dep=-Y[:,1]; f=q["k"]*q["d"]; W,H=q["size"]; u=np.round(q["cx"]+f*Y[:,0]/dep).astype(int); w=np.round(q["cy"]-f*Y[:,2]/dep).astype(int); ok=(u>=0)&(u<W)&(w>=0)&(w<H)&(dep>0); o=np.flatnonzero(ok); o=o[np.argsort(-dep[o])]; zb=np.full((H,W),9.); L=np.zeros((H,W),int); zb[w[o],u[o]]=dep[o]; L[w[o],u[o]]=lab[o]
    near=cv2.erode(zb,np.ones((7,7))); L[(zb>near+.012)]=0; return L
lin=lambda a:(np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)); T={}
for n in names:
    L=region(n); a=cv2.imread(S+f"{n}.png")[...,::-1]/255.; b=cv2.imread(D+f"/r_{n}.png",-1)/1.; b=b/(65535. if b.max()>255 else 255.); al=b[...,3] if b.shape[2]==4 else np.ones(b.shape[:2]); b=b[...,2::-1]
    for i,k in enumerate(P):
        m=cv2.morphologyEx((L==i+1).astype(np.uint8),cv2.MORPH_CLOSE,np.ones((7,7))); m=(cv2.erode(m,np.ones((9,9)))>0)&(al>.98)
        if m.sum()<400: continue
        A,B=lin(a[m]),lin(b[m]); lu=lambda q:q@np.array([.2126,.7152,.0722]); T.setdefault(k,[]).append((n,A.mean(0),B.mean(0),np.percentile(lu(A),[10,50,90]),np.percentile(lu(B),[10,50,90])))
srgb=lambda a:np.round(255*np.where(a<=.0031308,12.92*a,1.055*np.clip(a,0,None)**(1/2.4)-.055)).astype(int)
ref={n:np.mean([np.log(A[1]/B[1]) for k in ("cheek","nose","lid") for m,A,B,_,_ in T.get(k,[]) if m==n]) for n in names}      # how bright that picture is as a whole
print("part   | his mean colour, mine, mine after evening out the light of each picture | his p10/p50/p90 over the middle, mine")
lab_=lambda c:cv2.cvtColor(np.float32(np.where(c<=.0031308,12.92*c,1.055*np.clip(c,0,None)**(1/2.4)-.055))[None,None],cv2.COLOR_RGB2LAB)[0,0]; far=[]
out={}
for k,r in T.items():
    A=np.mean([q[1]*np.exp(-ref[q[0]]) for q in r],0); B=np.mean([q[2] for q in r],0); g=np.mean([q[1] for q in r],0); sa=np.mean([q[3]/q[3][1] for q in r],0); sb=np.mean([q[4]/q[4][1] for q in r],0); de=np.linalg.norm(lab_(A*np.exp(np.mean([ref[q[0]] for q in r])))-lab_(B*np.exp(np.mean([ref[q[0]] for q in r])))); far.append(de); out[k]=(A/B).round(3).tolist(); print(f"{k:6s} his {srgb(g)} mine {srgb(B)}  should be x {(A/B).round(2)}  off by {de:.1f}  spread his {sa.round(2)} mine {sb.round(2)}")
print("colour distance, middle of all parts: %.1f (2 is what an eye can just see)"%np.median(far)); print("light of each picture, his over mine:",{n:round(float(np.exp(q)),2) for n,q in ref.items()}); json.dump(out,open(D+"/parts.json","w"))
