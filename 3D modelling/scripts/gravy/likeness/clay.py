"""His lamps in every picture and the colour of the clay at every spot of the head, solved together, pixel for pixel; then only rust, brown and slate are let through. Writes light.npz and the colours in ../coat.npz."""
from paths import *
import json, sys, numpy as np, cv2
from scipy.optimize import nnls
from scipy.spatial import cKDTree
S=WORK; B=sys.argv[1]; sys.argv=["x"]; import form
V=json.load(open(S+"views.json")); names=["cart","laptop","crates","burger","bath","crumbs","lettuce"]; KS=["top","front","near","far","back","air"]
TRUST=dict(cart=1.6,crates=1.3,burger=1.3,lettuce=1.,laptop=.5,bath=.35,crumbs=.35)       # in the last two his nose is charcoal, in the others brown
lin=lambda a:(np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4))
z=np.load(form.OUT/"form-head.npz"); v,p,n=z["v"].astype(float),z["even"].astype(float),z["n"].astype(float); n=-n if np.einsum("ij,ij->i",n,v-v.mean(0)).mean()<0 else n; q=p*[1,1,1]; q[:,1]=np.abs(p[:,1])
d=np.load(form.OUT/"form-head.npz"); spots=d["spots"]; eye=np.array(form.eyes(dict(eye=spots[0]))["at"]); T=form.eyes(dict(eye=spots[0]))["turn"][1]; m=form.measures()
u=(q-eye)@T.T; u[:,0]*=1 if T[0][0]>0 else -1; up,low=form.opening(u[:,0],1); slit=(np.abs(u[:,0])<.050)&(u[:,1]<up+.006)&(u[:,1]>low-.006)&(u[:,2]>0); hole=np.linalg.norm(q-spots[1],axis=1)<.020; line=(np.abs(q[:,2]-form.mouth_line(p[:,1],m))<.009)&(q[:,0]>.60); crease=(q[:,1]<.010)&(q[:,2]<.80)&(q[:,0]>.62); ear=z["proud"]>.004
skip=slit|hole|line|crease|ear
cell=np.unique((p/.005).round().astype(int),axis=0,return_index=True)[1]; cell=cell[~skip[cell]&(p[cell,0]>.17)&(p[cell,2]>.60)]
rows=[]
for nm in names:
    c=V[nm]; R=np.array(c["R"]); at=np.array(c["at"]); Y=(v-at)@R.T; dep=-Y[:,1]; f=c["k"]*c["d"]; W,H=c["size"]; x=c["cx"]+f*Y[:,0]/dep; w=c["cy"]-f*Y[:,2]/dep; ok=(x>=6)&(x<W-6)&(w>=6)&(w<H-6); o=np.flatnonzero(ok); o=o[np.argsort(-dep[o])]; zb=np.full((H,W),9.); zb[w[o].astype(int),x[o].astype(int)]=dep[o]; zb=cv2.erode(zb,np.ones((5,5)))
    lit=[np.load(f"{B}/{nm}_{k}.npy") for k in KS]; hw=lit[0].shape[:2]; mine=(lit[0][...,3]>.98).astype(np.float32); a=lin(cv2.imread(S+f"{nm}.png")[...,::-1]/255.); his=(cv2.imread(S+f"{nm}-a.png",0)>200).astype(np.float32); a=cv2.resize(a,hw[::-1],interpolation=cv2.INTER_AREA); his=cv2.resize(his,hw[::-1],interpolation=cv2.INTER_AREA)
    g=a.max(-1); green=(a[...,1]>a[...,0]*.95)&(a[...,1]>a[...,2]*1.25); bad=cv2.dilate(green.astype(np.uint8),np.ones((9,9)))>0; mask=cv2.erode(mine*(his>.98)*(~bad),np.ones((5,5))).astype(np.float64)
    bl=lambda e:cv2.GaussianBlur(e*mask[...,None],(0,0),4.)/np.maximum(cv2.GaussianBlur(mask,(0,0),4.),1e-4)[...,None]; A=bl(a); L=[bl(e[...,:3].astype(float)) for e in lit]
    i=cell[ok[cell]]; i=i[dep[i]<zb[w[i].astype(int),x[i].astype(int)]+.008]; look=at-v[i]; look/=np.linalg.norm(look,axis=1)[:,None]; face=np.einsum("ij,ij->i",n[i],look); i,face=i[face>.28],face[face>.28]; sx,sy=hw[1]/W,hw[0]/H; X,Z=(x[i]*sx).astype(int),(w[i]*sy).astype(int); good=mask[Z,X]>0; i,X,Z,face=i[good],X[good],Z[good],face[good]
    rows.append((i,A[Z,X],np.stack([l[Z,X] for l in L],1),face*TRUST[nm]))
# every spot shares its colour with its neighbours: nodes on the skin, the two sides as one
Q=q[cell]; keep=[0]; dist=np.linalg.norm(Q-Q[0],axis=1)
while dist.max()>.011: keep.append(int(dist.argmax())); dist=np.minimum(dist,np.linalg.norm(Q-Q[keep[-1]],axis=1))
node=Q[keep]; tree=cKDTree(node); print("nodes",len(node)); K=8
def bind(i): D,j=tree.query(q[i],k=K); g=np.exp(-(D/.010)**2)+1e-6; return j,g/g.sum(1)[:,None]
tie=[bind(r[0]) for r in rows]; F=np.zeros((len(node),3)); lamps={}; tint={nm:np.ones(3) for nm in names}; nb=tree.query(node,k=9)[1][:,1:]
def huge(e): return 1/np.sqrt(1+(e/.18)**2)
for it in range(40):
    for nm,(i,a,L,w),(j,g) in zip(names,rows,tie):
        f=np.exp((g[...,None]*F[j]).sum(1)); c=(L*f[:,None]*tint[nm]).transpose(0,2,1); wt=np.sqrt(w)[:,None]/(a.mean(1)[:,None]+.02)
        if nm in lamps: pr=np.einsum("pck,k->pc",c,lamps[nm]); wt=wt*np.sqrt(huge(np.log((a+.004)/(pr+.004))))
        M=(c*wt[...,None]).reshape(-1,6); y=(a*np.broadcast_to(wt,a.shape)).ravel(); reg=.10*np.sqrt((M**2).sum()/6)*np.eye(6)*np.array([.6,.6,1.6,1.6,.9,.6])[:,None]; lamps[nm]=nnls(np.vstack([M,reg]),np.r_[y,np.zeros(6)])[0]
        pr=np.einsum("pck,k->pc",(L*f[:,None]).transpose(0,2,1),lamps[nm]); e=np.log((a+.004)/(pr+.004)); q_=np.median(e,0); tint[nm]=np.exp((q_-q_.mean())*1.)
    tm=np.exp(np.average([np.log(tint[k]) for k in names],axis=0,weights=[TRUST[k] for k in names])); tint={k:x/tm for k,x in tint.items()}
    num=np.zeros_like(F); den=np.full((len(node),1),1e-6)
    for nm,(i,a,L,w),(j,g) in zip(names,rows,tie):
        pr=np.einsum("pkc,k->pc",L*tint[nm],lamps[nm]); e=np.log((a+.004)/(pr+.004)); cur=(g[...,None]*F[j]).sum(1); wt=w[:,None]*huge(e-cur).min(1)[:,None]
        for k in range(K): np.add.at(num,j[:,k],g[:,k:k+1]*wt*(e-cur+F[j[:,k]])); np.add.at(den,j[:,k],g[:,k:k+1]*wt)
    has=den[:,0]>.5; F2=np.where(has[:,None],num/den,F[nb].mean(1)); stiff=1.2; F=(den*F2+stiff*F[nb].mean(1))/(den+stiff); F-=np.median(F[:, :].mean(1))
left={nm:np.median(np.abs(np.log((a+.004)/(np.einsum("pkc,k->pc",L*tint[nm]*np.exp((g[...,None]*F[j]).sum(1))[:,None],lamps[nm])+.004)))) for nm,(i,a,L,w),(j,g) in zip(names,rows,tie)}
print("left over (1 = 1%%):",{k:round(100*float(x),1) for k,x in left.items()}); [print("%-8s"%k,dict(zip(KS,lamps[k].round(2))),"tint",tint[k].round(2)) for k in names]
def low(at):
    """What colour my clay had round a spot when the lamps were lit one by one."""
    k=np.load(form.OUT/"skin.npz"); a=k["even"].astype(float); o=(a[:,0]>.12)&(a[:,2]>.55)&(k["ear"]<.05); a,c=a[o],k["col"][o].astype(float); a[:,1]=np.abs(a[:,1]); T=cKDTree(a); D,j=T.query(at,k=400,distance_upper_bound=.022); g=np.where(np.isfinite(D),np.exp(-(np.minimum(D,1)/.009)**2),0)+1e-12; j=np.minimum(j,len(a)-1); return np.einsum("nk,nkc->nc",g,c[j])/g.sum(1)[:,None]
print("the clay changes by: 10%% %s 50%% %s 90%% %s"%tuple(np.exp(np.percentile(F,r,0)).round(2) for r in (10,50,90)))
np.savez(S+"light.npz",names=names+["full"],W=np.array([lamps[k] for k in names+["cart"]]),T=np.array([tint[k] for k in names+["cart"]])); np.savez(S+"tint.npz",at=node,by=F,sure=np.clip(den[:,0]/3,0,1),clay=np.exp(np.clip(F,-.6,.6))*low(node))
c=dict(np.load(COAT)); t=np.load(S+"tint.npz"); at,C,w=t["at"],np.log(t["clay"]),t["sure"]+.02; D,j=cKDTree(at).query(at,k=9); g=np.exp(-(D/.008)**2)*w[j]; C=np.exp((g[...,None]*C[j]).sum(1)/g.sum(1)[:,None]); r=(at[:,0]>.34)&(at[:,0]<.54)&(at[:,2]>.72)&(at[:,2]<.88); g_=(at[:,0]>.665)&(at[:,2]>.84); L=np.log(C); h=np.c_[L[:,0]-L[:,1],L[:,2]-L[:,1]]; A,B=np.median(h[r],0),np.median(h[g_],0); d=B-A; t_=np.clip((h-A)@d/(d@d),-.12,1.25); from helpers import places; from form import OUT; F=dict(np.load(OUT/'form.npz')); mz,_,_,ey,_=places(at.astype(float),F,np.full(len(at),-.05)); far=np.clip((mz+.115)/.05,0,1); far=np.maximum(far,np.clip((ey+.45)/.25,0,1)*.8); t_=t_*far+(1-far)*np.clip(t_,-.10,.25); on=A+t_[:,None]*d; h=on+(.50+.20*np.clip((t_-.5)/.4,0,1))[:,None]*np.clip(h-on,-.25,.25); lum=L@[.30,.55,.15]; G=lum-.30*h[:,0]-.15*h[:,1]; g2=np.exp(-(((at[:,None]-at[None])**2).sum(-1))/.030**2)*w; m2=(g2@G)/g2.sum(1); G=m2+.35*np.tanh((G-m2)/.35); h2=(g2@h)/g2.sum(1)[:,None]; h=h2+.6*(h-h2)*0+(h-h2)*.8; C=np.exp(np.c_[G+h[:,0],G,G+h[:,1]])      # only rust, brown and what lies between them: there is no pink clay on him
c.update(spot=at.astype(np.float32),clay=C.astype(np.float32)); c.pop("tint",None); np.savez_compressed(COAT,**c)
s=lambda a:(255*(1.055*a**(1/2.4)-.055)).round().astype(int); print("clay",len(at),[s(np.percentile(C,q,0)).tolist() for q in (10,50,90)])
