"""The seven cameras in Blender's words, and an eighth: the whole of him in the cart picture."""
from paths import *
import numpy as np, json
from scipy.spatial.transform import Rotation as Rot
S=WORK
z=np.load(S+"cams.npz"); out={}
import cv2
for n,q in zip(z["names"],z["Q"]):
    R=Rot.from_euler("zyx",q[:3]).as_matrix(); d=1/q[6]; at=z["mean"]+R.T@np.array([0,d,0]); h=cv2.imread(S+f"{n}.png").shape[0]; k=1700*np.exp(q[3]); out[str(n)]=dict(at=at.tolist(),R=R.tolist(),d=d,k=k,cx=600+100*q[4],cy=500+100*q[5],size=[1200,h])
json.dump(out,open(S+"views.json","w"))
# the whole of him in the cart picture, through the same camera
from PIL import Image, ImageOps
import os
D=ORIGINALS; im=Image.open(D+"gravy-cart.webp").convert("RGBA"); W,H=im.size; X=1488; k=1200/int(.30*W); s=.55; bg=Image.new("RGBA",im.size,(236,233,226,255)); bg.alpha_composite(im); size=(round(X*k*s),round(H*k*s))
ImageOps.mirror(bg.convert("RGB").crop((0,0,X,H))).resize(size,Image.LANCZOS).save(S+"full.png"); ImageOps.mirror(im.split()[3].crop((0,0,X,H))).resize(size,Image.LANCZOS).save(S+"full-a.png")
c=dict(out["cart"]); off=(X-int(.30*W))*k; c.update(cx=(c["cx"]+off)*s,cy=c["cy"]*s,k=c["k"]*s,size=list(size)); out["full"]=c; json.dump(out,open(S+"views.json","w"))
