"""The studio the logo stands in, as a rule: how bright it is in every direction (x right, y up, z towards the viewer). The page has the same rule in its shader."""
import numpy as np
unit=lambda v: np.asarray(v,float)/np.linalg.norm(v)
# centre, how wide and how tall (as the sine of half the angle), how soft its edge, how bright, colour, turned by (degrees)
BOXES=[((-.52,.62,.60),.30,.20,.05,3.4,(1,.985,.95),-14),     # the big lamp, top left
       ((.35,.93,.18),.75,.07,.04,3.0,(1,1,1),0),              # a strip along the top
       ((.93,.12,.34),.055,.62,.035,3.0,(1,1,1),-6),           # a tall strip on the right
       ((-.96,-.08,.22),.05,.55,.035,2.2,(.72,.95,1),5),       # a tall strip on the left, a little cold
       ((.12,-.90,.42),.62,.07,.05,1.5,(1,.62,.78),0)]         # a warm pink one from below
def smooth(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def studio(d,soft=0.):
    x,y,z=d[...,0],d[...,1],d[...,2]; front=smooth(.02-soft*.2,.95+soft*.05,z)**.8                       # a bright wall behind the viewer: what flat chrome looks at
    c=(.10+.10*smooth(-.6,.9,y)+(.86+.16*y)*front)[...,None]*np.ones(3)
    for m,w,h,e,p,col,turn in BOXES:
        m=unit(m); r=unit(np.cross((0,1,0) if abs(m[1])<.92 else (0,0,-1),m)); u=np.cross(m,r); a=np.radians(turn); r,u=r*np.cos(a)+u*np.sin(a),u*np.cos(a)-r*np.sin(a); s=e+soft*.5; k=1/(1+soft*2.2)
        c=c+(p*k*smooth(-s,s,w-abs(d@r))*smooth(-s,s,h-abs(d@u))*(d@m>0))[...,None]*np.array(col)
    return c
def tone(c):
    """bright colours stay that colour: they press against white slowly instead of turning into another one"""
    m=np.maximum(c.max(-1,keepdims=True),1e-6); k=np.where(m<.86,m,1-.14*np.exp(-(m-.86)/.14)); c=c*k/m; t=.8*smooth(1.05,4.2,m); c=c*(1-t)+k*t; return np.where(c<=.0031308,c*12.92,1.055*np.maximum(c,1e-9)**(1/2.4)-.055)
def sphere(w=1024):
    """the studio as a picture all round, the way Blender reads one"""
    h=w//2; u=(np.arange(w)+.5)/w; v=(np.arange(h)+.5)/h; phi=(.5-u)*2*np.pi; th=(1-v)*np.pi; P,T=np.meshgrid(phi,th); return studio(np.stack([np.sin(T)*np.cos(P),np.sin(T)*np.sin(P),np.cos(T)],-1))
