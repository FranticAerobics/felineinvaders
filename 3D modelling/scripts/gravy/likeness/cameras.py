"""Where the camera stood in each of the seven pictures, from points on his face that were read off by hand (P): corners of the eye, nostril, mouth, ear."""
from paths import *
import numpy as np, sys, json
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Rot
sys.argv=["x"]; import form
from scipy.ndimage import map_coordinates
z=np.load(form.OUT/"field-head.npz"); F=z["f"]; lo=z["lo"]; st=float(z["step"]); fx=lambda y,zz: (lambda s:s[np.argmax(map_coordinates(F,((np.c_[s,np.full(400,y),np.full(400,zz)]-lo)/st).T,order=1)<0)])(np.linspace(.75,.45,400))
e=np.array([.457,.0995,.938]); T=form.frame((.33,1.,.13)); ah=1 if T[0][0]>0 else -1
def lid(u): v=-.0045-.125*u-.003; return e+T.T@np.array([ah*u,v,np.sqrt(.0485**2-u*u-v*v)])
p=form.measures(); mid=p["mouth"][2]
MY=dict(a=lid(-.031),b=lid(.033),n=np.array([.7176,.064,.853]),m=np.array([fx(.075,mid+.007),.075,mid+.007]),g=np.array([fx(.0,mid+.012),0,mid+.008]),h=np.array([fx(.0,.812),0,.812]),t=np.array([.290,.142,1.053]),c=np.array([.300,.148,1.003]))
P=dict(cart=dict(a=(557,258),b=(695,322),n=(1070,519),m=(905,772),g=(1060,763),h=(1118,630),t=(350,12),c=(360,110),t_=(635,5)),
 laptop=dict(a=(655,248),b=(800,271),n=(1128,395),m=(975,655),g=(1045,648),t=(455,35),c=(465,130),t_=(525,8)),
 crumbs=dict(a=(408,327),b=(578,333),n=(1000,497),m=(815,812),g=(1010,798),h=(1085,630),t=(205,50),c=(225,165),t_=(650,5),n_=(1160,465)),
 lettuce=dict(a=(378,282),b=(500,320),n=(872,502),m=(672,778),g=(918,775),h=(965,640),t=(235,28),c=(235,130),t_=(700,5),n_=(1055,478)),
 crates=dict(a=(420,285),b=(540,340),n=(875,555),m=(775,870),g=(945,853),h=(985,690),t=(265,30),c=(275,135),t_=(785,5),n_=(1075,560)),
 bath=dict(a=(455,342),b=(640,365),n=(1095,524),m=(890,848),g=(1065,808),h=(1150,650),t=(235,80),c=(235,195),t_=(505,5)),
 burger=dict(a=(380,335),b=(545,340),n=(972,510),g=(1015,810),h=(1075,635),t=(175,45),c=(195,165),t_=(650,5),n_=(1155,480)))
K=list(MY); names=list(P); mean=np.mean([MY[k] for k in K],0)
def cam(q,X):       # near side is +y towards the lens; q: yaw, pitch, roll, log scale, tx, ty, 1/dist
    R=Rot.from_euler("zyx",[q[0],q[1],q[2]]).as_matrix(); Y=(X-mean)@R.T; s=1700*np.exp(q[3])/(1-Y[:,1]*q[6]); return np.c_[600+100*q[4]+s*Y[:,0],500+100*q[5]-s*Y[:,2]]
def unpack(v): X={k:v[3*i:3*i+3].copy() for i,k in enumerate(K)}; X["g"][1]=0; X["h"][1]=0; return X,v[3*len(K):].reshape(len(names),7)
def res(v,prior):
    X,Q=unpack(v); r=[]
    for j,nm in enumerate(names):
        ks=list(P[nm]); Z=np.array([X[k[0]]*((1,-1,1) if k.endswith("_") else (1,1,1)) for k in ks]); w=np.array([.35 if k[0] in "tc" else .6 if k[0]=="m" else 1. for k in ks]); r.append(((cam(Q[j],Z)-np.array([P[nm][k] for k in ks]))*w[:,None]).ravel()/8); r.append(np.array([Q[j,1]*.5,Q[j,2]*.5,(Q[j,6]-.28)*20]))
    r.append(prior*(v[:3*len(K)]-np.array([MY[k] for k in K]).ravel())/.01); return np.concatenate(r)
v0=np.r_[np.array([MY[k] for k in K]).ravel(),np.tile([.35,0,0,0,0,0,.28],len(names))]
s0=least_squares(lambda q:res(np.r_[v0[:3*len(K)],q],0),v0[3*len(K):],loss="soft_l1"); print("cost with my shape",round(s0.cost,1)); v1=np.r_[v0[:3*len(K)],s0.x]
for pr in (.12,):
    s=least_squares(res,v1,args=(pr,),loss="soft_l1"); X,Q=unpack(s.x); print("prior",pr,"cost",round(s.cost,1))
    A=np.array([MY[k] for k in K]); B=np.array([X[k] for k in K])
    def al(q): c,sn=np.cos(q[0]),np.sin(q[0]); C=B*np.exp(q[1]); return np.c_[C[:,0]*c-C[:,2]*sn+q[2],C[:,1],C[:,0]*sn+C[:,2]*c+q[3]]
    f=least_squares(lambda q:((al(q)-A)*np.array([1,1,1,1,1,1,.4,.4])[:,None]).ravel(),[0,0,0,0]).x; C=al(f)
    for k,x,y in zip(K,C,A): print("  ",k,"his",x.round(3),"mine",y.round(3),"diff",(x-y).round(3))
s2=least_squares(lambda q:res(np.r_[v0[:3*len(K)],q],0),s.x[3*len(K):],loss="soft_l1"); Qm=s2.x.reshape(len(names),7)
for n_,q in zip(names,Qm): print(n_,"yaw %.0f pitch %.0f roll %.0f"%tuple(np.degrees(q[:3])),"scale %.2f persp %.2f"%(np.exp(q[3]),q[6]))
np.savez(WORK+"cams0.npz",names=names,Q=Q,Qm=Qm,mean=mean,his=C,K=K)
