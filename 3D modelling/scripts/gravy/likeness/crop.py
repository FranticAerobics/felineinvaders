"""Seven of his pictures, cut down to the head, the nose always to the right."""
from paths import *
from PIL import Image, ImageDraw, ImageOps
import os, json
S=WORK; D=ORIGINALS
B=dict(cart=(0,0,.30,.55),laptop=(.40,0,.76,.56),crumbs=(.36,0,.72,.50),lettuce=(.0,0,.62,.44),crates=(.24,0,.66,.47),bath=(0,0,.42,.52),burger=(.09,0,.62,.42))
for n,b in B.items():
    im=Image.open(D+f"gravy-{n}.webp").convert("RGBA"); bg=Image.new("RGBA",im.size,(236,233,226,255)); bg.alpha_composite(im); w,h=im.size; c=bg.convert("RGB").crop([int(q*s) for q,s in zip(b,(w,h,w,h))]); a=im.split()[3].crop([int(q*s) for q,s in zip(b,(w,h,w,h))])
    if n!="crates": c=ImageOps.mirror(c); a=ImageOps.mirror(a)                       # every nose to the right, as on my renders
    k=1200/c.width; c=c.resize((1200,int(c.height*k)),Image.LANCZOS); a=a.resize(c.size); c.save(S+n+".png"); a.save(S+n+"-a.png"); print(n,c.size)
