"""Which way the strokes run on his head, read out of the pictures and laid on the skin; into ../coat.npz."""
from paths import *
import json,sys,numpy as np,cv2
S=WORK; sys.argv=["x"]; import form
from scipy.spatial import cKDTree
V=json.load(open(S+"views.json")); z=np.load(form.OUT/"form-head.npz"); v,p,n,t=z["v"].astype(float),z["even"].astype(float),z["n"].astype(float),z["t"]
n=-n if np.einsum("ij,ij->i",n,v-v.mean(0)).mean()<0 else n
cell=np.unique((p/.006).round().astype(int),axis=0,return_index=True)[1]
def see(name):
    q=V[name]; R=np.array(q["R"]); at=np.array(q["at"]); Y=(v-at)@R.T; dep=-Y[:,1]; f=q["k"]*q["d"]; W,H=q["size"]; u=q["cx"]+f*Y[:,0]/dep; w=q["cy"]-f*Y[:,2]/dep; ok=(u>=8)&(u<W-8)&(w>=8)&(w<H-8); o=np.flatnonzero(ok); o=o[np.argsort(-dep[o])]; zb=np.full((H,W),9.); zb[w[o].astype(int),u[o].astype(int)]=dep[o]; zb=cv2.erode(zb,np.ones((5,5)))
    i=cell[ok[cell]]; i=i[dep[i]<zb[w[i].astype(int),u[i].astype(int)]+.010]; look=at-v[i]; look/=np.linalg.norm(look,axis=1)[:,None]; face=np.einsum("ij,ij->i",n[i],look); i=i[face>.30]; return i,u[i],w[i],face[face>.30],R,f,dep[i],Y[i]
def grain(im,mask):
    g=cv2.GaussianBlur(im,(0,0),1.6); g=g-cv2.GaussianBlur(im,(0,0),14); gx,gy=cv2.Sobel(g,cv2.CV_64F,1,0,ksize=3),cv2.Sobel(g,cv2.CV_64F,0,1,ksize=3); m=cv2.erode(mask,np.ones((21,21))).astype(float); b=lambda a:cv2.GaussianBlur(a*m,(0,0),13)/(cv2.GaussianBlur(m,(0,0),13)+1e-3); xx,yy,xy=b(gx*gx),b(gy*gy),b(gx*gy); lo=b(im); e=(xx+yy)/(lo*lo+1e-6); co=np.sqrt((xx-yy)**2+4*xy**2)/(xx+yy+1e-9); a=.5*np.arctan2(2*xy,xx-yy)+np.pi/2; return a,co,e*(m>0)
def read(path):
    A=np.zeros((len(v),3,3)); E=np.zeros(len(v)); C=np.zeros(len(v))
    for name in V:
        im=cv2.imread(path(name),-1); 
        if im is None: continue
        im=im.astype(float)/(65535. if im.dtype==np.uint16 else 255.); g=im[...,:3]@np.array([.07,.72,.21]); mask=(cv2.imread(S+f"{name}-a.png",0)>200).astype(np.uint8); a,co,e=grain(g,mask); i,u,w,face,R,f,dep,Y=see(name); U,WW=u.astype(int),w.astype(int); an,c,en=a[WW,U],co[WW,U],e[WW,U]
        d=np.c_[np.cos(an),np.sin(an)]                      # in the picture: right, down
        # two directions on the skin, and where they go in the picture
        nn=n[i]; s=np.cross(nn,[0,0,1.]); s/=np.linalg.norm(s,axis=1)[:,None]+1e-9; r=np.cross(nn,s)
        def J(q): Q=q@R.T; return np.c_[f*(Q[:,0]/dep+Y[:,0]*Q[:,1]/dep**2),-f*(Q[:,2]/dep+Y[:,2]*Q[:,1]/dep**2)]
        a1,a2=J(s),J(r); det=a1[:,0]*a2[:,1]-a1[:,1]*a2[:,0]; k1=(d[:,0]*a2[:,1]-d[:,1]*a2[:,0])/det; k2=(a1[:,0]*d[:,1]-a1[:,1]*d[:,0])/det; T=k1[:,None]*s+k2[:,None]*r; T/=np.linalg.norm(T,axis=1)[:,None]; wt=face*c**2*np.minimum(en/.02,1); wt=np.nan_to_num(wt)
        np.add.at(A,i,wt[:,None,None]*T[:,:,None]*T[:,None,:]); np.add.at(E,i,face*en); np.add.at(C,i,face)
    return A,E/np.maximum(C,1e-6),C
def settle(A,C,size=.022):
    """Over the skin, and both sides as one (what he shows on one side holds for the other)."""
    i=np.flatnonzero(C>0); q=p[i].copy(); B=A[i].copy(); M=np.diag([1,-1,1.]); q2=q*[1,-1,1]; B2=M@B@M; Q=np.r_[q,q2]; BB=np.r_[B,B2]; T=cKDTree(Q); want=cell[(p[cell,1]>=0)]; dd,j=T.query(p[want],k=60); g=np.exp(-(dd/size)**2); S_=(g[...,None,None]*BB[j]).sum(1); far=dd[:,0]; w,e=np.linalg.eigh(S_); tr=np.trace(S_,axis1=1,axis2=2); return want,e[:,:,2],(w[:,2]-w[:,1])/(tr+1e-9),tr/(g.sum(1)+1e-6)*(far<.015)
if __name__=="__main__":
    A,E,C=read(lambda k:S+f"{k}.png"); i,d,sure,much=settle(A,C); from helpers import flow; now=flow(p[i],n[i]); d=d*np.sign(np.einsum("ij,ij->i",d,now))[:,None]; ang=np.degrees(np.arccos(np.clip(np.einsum("ij,ij->i",d,now),-1,1))); good=(sure>.3)&(much>.02); print("spots",good.sum(),"plan against his: middle %.0f°, 90%% %.0f°"%(np.median(ang[good]),np.percentile(ang[good],90)))
    np.savez(S+"ways.npz",at=p[i],way=d,sure=sure,much=much,n=n[i])
    side=np.cross(n[i],now); turn=np.degrees(np.arctan2(np.einsum("ij,ij->i",d,side),np.einsum("ij,ij->i",d,now)))
    for x0 in np.arange(.2,.66,.05): print("x %.2f"%x0,"  ".join("z%.2f %s"%(h,("%+4.0f"%np.median(turn[k]) if (k:=good&(abs(p[i,0]-x0)<.025)&(abs(p[i,2]-h)<.025)).sum()>6 else "   .")) for h in np.arange(.70,1.04,.05)))
    z=np.load(S+"ways.npz"); w=np.clip((z["sure"]-.2)/.4,0,1)*np.clip(z["much"]/.05,0,1); at,d,n=z["at"],z["way"],z["n"]; i=np.unique((at/.011).round().astype(int),axis=0,return_index=True)[1]; T=cKDTree(at); D,j=T.query(at[i],k=50); g=np.exp(-(D/.016)**2)*w[j]; f=(g[...,None]*d[j]).sum(1); L=np.linalg.norm(f,axis=1); W=L/(np.exp(-(D/.016)**2).sum(1)); f/=L[:,None]+1e-9; k=W>.12; print(k.sum(),"nodes"); c=dict(np.load(COAT)); c.update(at=at[i][k].astype(np.float32),way=f[k].astype(np.float32),sure=np.clip(W[k]/.6,0,1).astype(np.float32)); np.savez_compressed(COAT,**c)
