"""Lays the bare head over his outline in all seven pictures at once. Cameras, marks and a smooth lift over the skin are solved together; writes ../outline.npz, which form.py adds to the head."""
from paths import *
import sys, os, numpy as np, cv2
SOFT=float(os.environ.get('SOFT','.02')); YAW=float(os.environ.get('YAW','38')); YS=float(os.environ.get('YS','.004'))
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation as Rot
from skimage import measure
S=WORK
sys.argv=["form.py",".004","--head"]; import form
st=.004; c=form.Clay(st); p=form.measures(); base=form.bulk(c,p); v0,t,_,_=measure.marching_cubes(base,0,spacing=(st,)*3); v0=(v0+form.LO).astype(float)
def norms(v): a=v[t]; nn=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]); vn=np.zeros_like(v); [np.add.at(vn,t[:,i],nn) for i in range(3)]; vn/=np.linalg.norm(vn,axis=1)[:,None]+1e-12; return vn if np.mean(np.einsum("ij,ij->i",vn,v-v.mean(0)))>0 else -vn
z=np.load(S+"cams0.npz"); names=list(z["names"]); K=list(z["K"]); mean=z["mean"]; src=open(Path(__file__).with_name("cameras.py")).read(); P=eval(src[src.index("P=dict(")+2:src.index("K=list(MY)")])
# which stretches of the outline are the head itself: boxes x0,x1,y0,y1; and points read off by hand where a crate hides it
BOX=dict(cart=[(50,265,175,410),(645,790,830,950),(440,590,0,90),(705,1200,60,480),(1100,1200,480,740),(790,1040,790,860)],laptop=[(590,1200,20,560),(1090,1200,400,640),(830,1010,660,720)],crumbs=[(350,590,0,120),(700,1200,80,620),(890,1010,830,920)],
 lettuce=[(340,620,0,120),(735,1100,80,760)],crates=[(400,720,0,130),(830,1110,120,560)],bath=[(330,450,60,200),(590,1200,60,780)],burger=[(320,600,40,120),(710,1200,60,780)])
HAND=dict(crates=[(1101,593),(1097,690),(1089,787),(920,944),(975,925)])
FUR=dict(cart=900,laptop=1000,crumbs=870,lettuce=790,crates=820,bath=900,burger=820)       # left of this the outline is fur, a little proud of the skin
BACK=dict(crates=[(60,250,270,560)],lettuce=[(100,195,240,430)],burger=[(50,140,285,430)],crumbs=[(70,160,270,440)])      # behind the ear he sits or stands differently each time: counts less
OUT={}; W_={}
for n in names:
    a=cv2.GaussianBlur(cv2.imread(S+f"{n}-a.png",0),(0,0),4); m=(a>127).astype(np.uint8); cs,_=cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); cn=max(cs,key=cv2.contourArea)[:,0].astype(float); k=np.exp(-.5*(np.arange(-25,26)/8.)**2); k/=k.sum(); sm=np.stack([np.convolve(np.r_[cn[-25:,i],cn[:,i],cn[:25,i]],k,"valid") for i in (0,1)],1); d=np.roll(sm,-6,0)-np.roll(sm,6,0); d/=np.linalg.norm(d,axis=1)[:,None]+1e-9; nn=np.stack([d[:,1],-d[:,0]],1)
    A=cv2.contourArea(cn.astype(np.float32),True); nn*=1
    probe=sm+nn*12; inside=np.mean([m[int(np.clip(y,0,m.shape[0]-1)),int(np.clip(x,0,m.shape[1]-1))] for x,y in probe[::9]]); nn=-nn if inside>.5 else nn
    ok=np.zeros(len(sm),bool)
    for x0,x1,y0,y1 in BOX[n]: ok|=(sm[:,0]>x0)&(sm[:,0]<x1)&(sm[:,1]>y0)&(sm[:,1]<y1)
    bk=np.zeros(len(sm),bool)
    for x0,x1,y0,y1 in BACK.get(n,[]): bk|=(sm[:,0]>x0)&(sm[:,0]<x1)&(sm[:,1]>y0)&(sm[:,1]<y1)
    ok|=bk; ok&=(sm[:,0]>6)&(sm[:,0]<1194)&(sm[:,1]>4); q,w,ew=sm[ok][::7],nn[ok][::7],np.where(bk[ok][::7],.4,1.)
    if n in HAND: h=np.array(HAND[n],float); q=np.vstack([q,h]); w=np.vstack([w,[(1,0),(1,0),(1,0),(.2,.98),(.3,.95)]]); ew=np.r_[ew,np.ones(5)]
    furry=np.clip((FUR[n]-q[:,0])/80,0,1); q=q-w*(furry*7)[:,None]; OUT[n]=(q,w,ew)
rng=np.random.default_rng(0); half=v0[(v0[:,1]>-.002)&(v0[:,0]>.13)&(v0[:,2]>.59)]; idx=[0]; dist=np.linalg.norm(half-half[0],axis=1)
WIDE=.060
while dist.max()>.050: idx.append(int(dist.argmax())); dist=np.minimum(dist,np.linalg.norm(half-half[idx[-1]],axis=1))
at=half[idx]; at[:,1]=np.maximum(at[:,1],0); print("nodes",len(at),"skin points",len(v0))
EVEN=float(os.environ.get('EVEN','.006')); dd=np.linalg.norm(at[:,None]-at[None],axis=2)+9*np.eye(len(at)); NB=np.exp(-(dd/.06)**2); NB/=NB.sum(1)[:,None]
def phi(v): return np.stack([np.exp(-((v[:,0]-a[0])**2+(v[:,2]-a[2])**2)/(2*WIDE**2))*(np.exp(-(v[:,1]-a[1])**2/(2*WIDE**2))+np.exp(-(v[:,1]+a[1])**2/(2*WIDE**2))) for a in at],1)
def cam(q,X): R=Rot.from_euler("zyx",q[:3]).as_matrix(); Y=(X-mean)@R.T; s=1700*np.exp(q[3])/(1-Y[:,1]*q[6]); return np.c_[600+100*q[4]+s*Y[:,0],500+100*q[5]-s*Y[:,2]],Y
B=phi(v0); N0=norms(v0); Q=z["Q"].copy(); X=z["his"].copy(); his0=X.copy(); w=np.zeros(len(at)); nK=len(K); on={"n":.0,"g":.0,"h":.0,"m":.0,"a":.008,"b":.008}
for it in range(9):
    v=v0+N0*(B@w)[:,None]; vn=norms(v); rows=[]
    for j,n in enumerate(names):
        pr,Y=cam(Q[j],v); R=Rot.from_euler("zyx",Q[j][:3]).as_matrix(); m=vn@R.T; eye=np.array([0,1/Q[j][6],0]); look=eye-Y; look/=np.linalg.norm(look,axis=1)[:,None]; rim=np.flatnonzero(np.abs(np.einsum("ij,ij->i",m,look))<.10)
        q,o,ew=OUT[n]; n2=np.c_[m[rim][:,0],-m[rim][:,2]]; n2/=np.linalg.norm(n2,axis=1)[:,None]+1e-9; T=cKDTree(np.c_[pr[rim],n2*120]); d,i=T.query(np.c_[q,o*120]); keep=d<(260 if it<4 else 90); rows.append((j,rim[i[keep]],q[keep],o[keep],ew[keep]))
    T=cKDTree(v); near={k:T.query(X[K.index(k)])[1] for k in on}
    def un(s): return s[:7*len(names)].reshape(-1,7),s[7*len(names):7*len(names)+3*nK].reshape(nK,3)*np.array([[1,0,1] if k in "gh" else [1,1,1] for k in K]),s[7*len(names)+3*nK:]
    def res(s,full=False):
        q_,x_,w_=un(s); r=[]; sil=[]
        for j,i,q,o,ew in rows: pr=cam(q_[j],v0[i]+N0[i]*(B[i]@w_)[:,None])[0]; e=np.einsum("ij,ij->i",pr-q,o); sil.append(e); r.append(e*ew/7)
        for j,n in enumerate(names):
            ks=list(P[n]); Z=np.array([x_[K.index(k[0])]*((1,-1,1) if k.endswith("_") else (1,1,1)) for k in ks]); ww=np.array([.35 if k[0] in "tc" else .6 if k[0]=="m" else 1. for k in ks]); r.append(((cam(q_[j],Z)[0]-np.array([P[n][k] for k in ks]))*ww[:,None]).ravel()/6); r.append(np.array([q_[j,1]*.5,q_[j,2]*.5,(q_[j,6]-.28)*50]))
        for k,h in on.items(): i=near[k]; r.append(np.array([((x_[K.index(k)]-v0[i]-N0[i]*(B[i]@w_))@vn[i]-h)/(.02 if k in 'ab' else .005)]))
        r.append((np.array([(x_[0]+x_[1])[[0,2]]/2,x_[K.index('n')][[0,2]]])-np.array([[.473,.930],[.722,.8685]])).ravel()/.0008); r.append(w_/SOFT); r.append((w_-NB@w_)/EVEN); r.append(np.array([(np.mean(q_[:,0])-np.radians(YAW))*200*(YAW>0)])); r.append(((x_-his0)[:,1])/YS); r.append((np.array([x_[K.index(k)] for k in "tc"])-np.array([[.290,.142,1.053],[.300,.148,1.003]])).ravel()/.03)
        return (np.concatenate(r),sil) if full else np.concatenate(r)
    s=np.r_[Q.ravel(),X.ravel(),w]; rob=lambda r:np.sum(np.sqrt(1+(r/2)**2)-1)*4; step=np.r_[np.tile([1e-4,1e-4,1e-4,1e-4,1e-3,1e-3,1e-4],len(names)),np.full(3*nK+len(w),1e-5)]; lam=1e-3
    for _ in range(4):
        r=res(s); J=np.stack([(res(s+step*(np.arange(len(s))==k))-r)/step[k] for k in range(len(s))],1); ww=1/np.sqrt(1+(r/2)**2); H=J.T@(J*ww[:,None]); g=J.T@(r*ww); c0=rob(r)
        for _ in range(8):
            new=s-np.linalg.solve(H+lam*np.diag(np.diag(H)+1e-6),g)
            if rob(res(new))<c0: s=new; lam=max(lam/5,1e-6); break
            lam*=8
    Q,X,w=[q.copy() for q in un(s)]; r,sil=res(s,True); print(it,"cost %.0f"%rob(r),"marks %.1f outl %.1f"%(sum(rob(((cam(q_j,np.array([X[K.index(k[0])]*((1,-1,1) if k.endswith("_") else (1,1,1)) for k in P[n]]))[0]-np.array(list(P[n].values())))*np.array([.35 if k[0] in "tc" else .6 if k[0]=="m" else 1. for k in P[n]])[:,None]).ravel()/6) for n,q_j in zip(names,Q)),sum(rob(e/7) for e in sil)),"outline off by px:"," ".join(f"{n} {np.median(np.abs(e)):.1f}/{np.percentile(np.abs(e),90):.0f}" for n,e in zip(names,sil)),"lift %.3f..%.3f"%((B@w).min(),(B@w).max()),flush=True)
for k,x in zip(K,X): print(k,x.round(4))
for n,q in zip(names,Q): print(n,"yaw %.0f pitch %.0f roll %.0f scale %.2f persp %.2f"%(*np.degrees(q[:3]),np.exp(q[3]),q[6]))
np.savez(OUTLINE,at=at,by=w,wide=WIDE); np.savez(S+"cams.npz",names=names,Q=Q,Qm=z["Qm"],mean=mean,his=X,K=K)
