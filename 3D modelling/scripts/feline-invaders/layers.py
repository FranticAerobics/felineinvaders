"""Step 2: the layers. The logo is one flat black shape; a thing that turns needs what is hidden: the disc goes on behind the letters, so do the beam and the shoulders, and each group carries its own black outline."""
import json, numpy as np, cv2
import place
from shapely.geometry import shape, Point, Polygon, MultiPolygon, box, LineString, mapping
from shapely.ops import unary_union
G={k:shape(g) for k,g in json.load(open("shapes.json")).items()}; O=G["outline"]; P=np.array(O.exterior.coords)
R=np.random.default_rng(3)
def circle(a,b,c):
    A=np.array([b-a,c-a])*2; y=np.array([b@b-a@a,c@c-a@a])
    if abs(np.linalg.det(A))<1e-6: return None
    m=np.linalg.solve(A,y); return m,np.linalg.norm(a-m)
Q=P[(P[:,1]>230)&(P[:,1]<700)]; best=(0,)
for _ in range(6000):
    q=circle(*Q[R.choice(len(Q),3,replace=False)])
    if q is None or not 380<q[1]<470: continue
    d=abs(np.linalg.norm(Q-q[0],axis=1)-q[1]); n=(d<1.2).sum()
    if n>best[0]: best=(n,*q,Q[d<1.2])
n,m,r,on=best; A=np.c_[2*on,np.ones(len(on))]; s=np.linalg.lstsq(A,(on**2).sum(1),rcond=None)[0]; m=s[:2]; r=float(np.sqrt(s[2]+m@m)); print("disc centre",m.round(1),"radius",round(r,1),"points",n,"of",len(Q),"miss",abs(np.linalg.norm(on-m,axis=1)-r).max().round(2))

FIG,LET=16.5,22.0; big=lambda g,d: g.buffer(d,quad_segs=48); close=lambda g,d: g.buffer(d,quad_segs=48).buffer(-d,quad_segs=48); full=lambda g: unary_union([Polygon(q.exterior) for q in (g.geoms if hasattr(g,"geoms") else [g])])
solid=lambda g: max(g.geoms,key=lambda q:q.area) if hasattr(g,"geoms") else g
L={}
FEL=["F","E","L","I","N","E2"]; INV=["i","n","v","a","d","e","r","s"]
let=unary_union([full(G[k]) for k in FEL+INV]); L["back_letters"]=full(close(big(let,LET),9))
# the disc of the file is not quite a circle: a calm closed curve through the arcs that show
near=lambda g,d: np.array([g.distance(Point(p))<d for p in P]); other=near(unary_union([full(G["lime_head"]),full(G["cyan"]),G["bow_l"],G["bow_r"],full(G["ufo_ring"]),G["ufo_dome"]]),27)|near(let,28); seen=~other&(P[:,1]<720)
q=P-m; rr=np.hypot(*q.T)[seen]-r; th=np.arctan2(q[:,1],q[:,0])[seen]; K=9
f=lambda a:np.stack([np.ones_like(a)]+[g(k*a) for k in range(1,K+1) for g in (np.cos,np.sin)],1); A=f(th); w=np.ones(len(th))
for _ in range(25):
    c=np.linalg.solve((A*w[:,None]).T@A+np.diag([0]+[k**4*2.5e-3 for k in range(1,K+1) for _ in "ab"])*len(th)*.02,(A*w[:,None]).T@rr); e=A@c-rr; w=1/np.maximum(abs(e),.4)
print("disc: from",seen.sum(),"points, misses by",abs(e).max().round(2),"at most, nine in ten under",np.percentile(abs(e),90).round(2),"bends",c.round(1))
a=np.linspace(-np.pi,np.pi,900,endpoint=False); R2=r+f(a)@c; L["disc"]=Polygon(np.c_[m[0]+R2*np.cos(a),m[1]+R2*np.sin(a)])
bow=unary_union([G[k] for k in ("bow_l","bow_knot","bow_r")])
L["back_bow"]=full(close(big(bow,8.4),4))
# the bodies and the beam go on behind the letters: a cat that hops shows some of what is behind them, so that part is drawn as carefully as the rest
from scipy.interpolate import CubicSpline, CubicHermiteSpline
def down(pts,lean): p=np.array(pts,float); c=CubicSpline(p[:,1],p[:,0],bc_type=((1,lean),"natural")); y=np.arange(p[0,1],p[-1,1]+.1,2.); return np.c_[c(y),y]
def body(g,left,right): return solid(unary_union([Polygon(g.exterior),Polygon(np.r_[[(left[0][0]+9,580)],left,right[::-1],[(right[0][0]-1.5,right[0][1]-4),(right[0][0]-16,582)]])]).buffer(1.5).buffer(-1.5))
# up: the edge is a height over x, or else a side over y; s: which end of the shape it is; lo, hi: only what lies between these two is looked at
def meet(g,up,s,a,b,lo=0,hi=2000):
    at=lambda t: g.intersection(LineString([(t,lo),(t,hi)] if up else [(lo,t),(hi,t)])).bounds[up+(2 if s>0 else 0)]
    t=np.linspace(a,b,40); c=CubicHermiteSpline([a,b],[at(a),at(b)],[(at(a)-at(a-6))/6,(at(b+6)-at(b))/6])(t); e=np.c_[t,c] if up else np.c_[c,t]; o=np.array([0,s*24.] if up else [s*24.,0]); return solid(g.union(Polygon(np.r_[e,(e-o)[::-1]])).difference(Polygon(np.r_[e,(e+o)[::-1]])))
chest=G["lime_chest"]; L["lime_chest_full"]=body(chest,down([(154.7,591),(143,612),(134.5,640),(131,675),(132,715),(138,760)],-.7),down([(479.1,614),(479,640),(474,680),(465,720),(452,760)],.1))
cy=G["cyan"]; L["cyan_full"]=body(cy,down([(526.1,591),(520,612),(517,640),(519,680),(526,720),(538,760)],-.38),down([(799.3,591),(809,612),(816,640),(818,675),(815,715),(806,760)],.6))
L["cyan_full"]=meet(L["cyan_full"],0,1,577,606)
b=np.array(G["beam"].exterior.coords); 
def line(sel):
    q=b[sel]; k=np.polyfit(q[:,1],q[:,0],1); print("beam edge",k.round(4),"miss",abs(np.polyval(k,q[:,1])-q[:,0]).max().round(2)); return k
kl=line((b[:,0]<487)&(b[:,1]>214)&(b[:,1]<280)); kr=line((b[:,0]>532)&(b[:,1]>214)&(b[:,1]<288)); top=b[:,1].min(); bot=700
# The edge of the light shows in two places, under the saucer and again at the necks, where it goes straight across from chin to shoulder. The black beyond it is the background: it stays where it is when a cat hops,
# so it must not be part of the cat. Between the two places the edge runs behind the heads
def edge(k,neck):
    y=np.arange(top,bot+.1,2.); c=CubicHermiteSpline([292,468],[np.polyval(k,292),np.polyval(neck,468)],[k[0],neck[0]]); return np.c_[np.where(y<292,np.polyval(k,y),np.where(y>468,np.polyval(neck,y),c(np.clip(y,292,468)))),y]
el=edge(kl,line((b[:,0]<461)&(b[:,1]>494)&(b[:,1]<523))); er=edge(kr,line((b[:,0]>542)&(b[:,0]<560)&(b[:,1]>494)&(b[:,1]<531))); L["beam_full"]=Polygon(np.r_[el,er[::-1]])
lime=unary_union([full(G["lime_head"]),L["lime_chest_full"]]); cyan=unary_union([L["cyan_full"],bow])
L["back_lime"]=full(close(big(lime,FIG),3)); L["back_cyan"]=full(close(unary_union([big(L["cyan_full"],FIG),big(bow,8.4),big(bow,FIG).intersection(big(L["cyan_full"],FIG+14))]),3))
for k,g,w in (("back_lime",lime,box(425,480,462,530)),("back_cyan",cyan,box(541,480,580,540))): L[k]=L[k].union(close(big(g,FIG),6).intersection(w))      # a softer corner at the neck
EVEN={k:full(solid(L[k])) for k in ("back_lime","back_cyan")}
# the saucer is whole, also where the beam comes out of it: two ellipses, the outside of the ring and the inside
def ellipse(q): c=q.mean(0); u=(q-c)/50; k=np.linalg.lstsq(np.c_[u[:,0]**2,u[:,0]*u[:,1],u[:,1]**2,u[:,0],u[:,1]],np.ones(len(u)),rcond=None)[0]; E=np.array([[k[0],k[1]/2],[k[1]/2,k[2]]]); m=-np.linalg.solve(2*E,k[3:]); v,w=np.linalg.eigh(E/(1+m@E@m)); a=np.linspace(0,2*np.pi,360,endpoint=False); g=Polygon((w@(np.c_[np.cos(a),np.sin(a)]/np.sqrt(v)).T).T*50+m*50+c); print("ellipse",np.round(g.bounds),"misses by",round(max(g.exterior.distance(Point(p)) for p in q),2)); return g
ring=G["ufo_ring"]; q=np.array(solid(ring).exterior.coords); far=np.array([solid(ring).convex_hull.exterior.distance(Point(p)) for p in q]); ell=ellipse(q[(far<.7)&(q[:,1]<206)]); L["ufo_belly"]=ellipse(q[(far>9)&(q[:,1]<197)]); ell=unary_union([ell,full(ring)]); L["back_ufo"]=full(close(big(unary_union([G["ufo_dome"],ell]),FIG),2))

# where the file shows an edge, that edge wins
B=G["beam"]; poly=lambda g,a=3: unary_union([q for q in (g.geoms if hasattr(g,"geoms") else [g]) if q.geom_type=="Polygon" and q.area>a])
seenparts=unary_union([full(G["lime_chest"]),G["cyan"],B])
L["back_letters"]=unary_union([L["back_letters"],Polygon([(455,616),(515,616),(520,720),(440,720)])]).difference(seenparts.intersection(box(0,575,2000,640)))
for x0,x1 in ((130,157),(842,797)):
    e=[max(q.bounds[1] for q in [L["back_letters"].intersection(LineString([(x,570),(x,640)]))]) for x in (x0,x1+(4 if x1>x0 else -4))]; L["back_letters"]=L["back_letters"].difference(Polygon([(x0,570),(x1,570),(x1,e[1]),(x0,e[0])]))
for k in ("back_letters","back_lime","back_cyan","back_ufo"): L[k]=L[k].intersection(unary_union([O,L["back_letters"].buffer(-6)])) if k!="back_letters" else L[k].intersection(O)
strip=poly(L["beam_full"].intersection(box(0,206,2000,617)).difference(B).difference(L["back_letters"])); x=lambda q:q.representative_point()
for q in (strip.geoms if hasattr(strip,"geoms") else [strip]): k="back_lime" if x(q).x<np.interp(x(q).y,[206,430,616],[510,500,500]) else "back_cyan"; L[k]=unary_union([L[k],q.buffer(.05)])
for k in ("back_lime","back_cyan"): L[k]=L[k].difference(B)
rest=O.difference(unary_union([L[k] for k in ("back_letters","back_lime","back_cyan","back_ufo","disc")])); rest=poly(rest,.5)
for q in (rest.geoms if hasattr(rest,"geoms") else [rest]):
    k=min(("back_letters","back_lime","back_cyan","back_ufo"),key=lambda k:(-q.buffer(.3).intersection(L[k]).area,L[k].distance(q))); L[k]=unary_union([L[k],q.buffer(.05)])
for k in ("back_letters","back_lime","back_cyan","back_ufo"): L[k]=full(solid(L[k].buffer(1.2,quad_segs=24).buffer(-2.4,quad_segs=24).buffer(1.2,quad_segs=24))); 
# where the file stops and the hidden part goes on there is no step. A cat's outline is the file's wherever the file shows it, and its own even band where it does not (behind the words, in front of the disc, at the necks);
# over a short way before the file stops, the one edge becomes the other
def own(g,E,far=16):
    r,e=g.exterior,E.exterior; n=int(r.length*2); p=np.array([r.interpolate(k*r.length/n).coords[0] for k in range(n)]); near=unary_union([O.boundary,B.boundary]).buffer(1.); seen=np.array([near.covers(Point(q)) for q in p])
    def runs(v,short):                                                              # bits shorter than this are a wobble, not a place where the file stops
        k=np.nonzero(v!=np.roll(v,1))[0]
        for a,b in zip(k,np.roll(k,-1)):
            if (b-a)%n<short*2: v[np.arange(a,a+(b-a)%n)%n]=~v[a]
        return v
    seen=runs(runs(seen,5),9)|(p[:,1]>560)&(abs(p[:,0]-500)<60); hid=np.nonzero(~seen)[0]; print("the outline is the file's for",seen.mean().round(2),"of its length; it leaves it at",[tuple(p[k].round().astype(int).tolist()) for k in np.nonzero(seen!=np.roll(seen,1))[0]])
    d=np.abs((np.arange(n)[:,None]-hid[None]+n//2)%n-n//2).min(1)/2/far; w=1-np.clip(d,0,1)**2*(3-2*np.clip(d,0,1)); q=np.array([e.interpolate(e.project(Point(a))).coords[0] for a in p]); return solid(Polygon(p+w[:,None]*(q-p)).buffer(.4,quad_segs=24).buffer(-.8,quad_segs=24).buffer(.4,quad_segs=24))
L["back_lime"]=meet(L["back_lime"],0,1,611,700); L["back_cyan"]=meet(L["back_cyan"],0,-1,611,700)                             # between the two cats, behind the words: a longer way
for k in EVEN: L[k]=own(L[k],EVEN[k])
L["back_letters"]=meet(L["back_letters"],1,-1,511,532)
# the disc never peeps out under the letters
L["disc"]=solid(L["disc"].intersection(unary_union([box(0,0,2000,700),L["back_letters"].buffer(-14)])).buffer(-10,quad_segs=48).buffer(10,quad_segs=48))
U=unary_union([L[k] for k in ("back_letters","back_bow","back_lime","back_cyan","back_ufo")]+[L["disc"]])
print("whole: missing",round(O.difference(U).area),"too much",round(U.difference(O).area),"of",round(O.area))
print("thickest missing",[ (round(q.area),[round(v) for v in q.bounds]) for q in getattr(O.difference(U).buffer(-1.2),"geoms",[]) if q.area>4])
print("thickest too much",[ (round(q.area),[round(v) for v in q.bounds]) for q in getattr(U.difference(O).buffer(-1.2),"geoms",[]) if q.area>4])
vb=L["beam_full"].difference(unary_union([L[k] for k in ("back_letters","back_lime","back_cyan")])); print("beam: seen",round(vb.area),"in the file",round(G["beam"].area),"differs",round(vb.symmetric_difference(G["beam"]).area))
# picture: my layers, and where they differ
Z=2; vis=np.full((1024*Z,915*Z,3),255,np.uint8)
def draw(g,c):
    for q in (g.geoms if hasattr(g,"geoms") else [g]):
        if q.is_empty or q.geom_type!="Polygon": continue
        cv2.fillPoly(vis,[np.round(np.array(x.coords)*Z*16).astype(np.int32) for x in [q.exterior,*q.interiors]],c,cv2.LINE_AA,4)
draw(L["disc"],(70,70,70)); draw(L["beam_full"],(255,255,255)); draw(L["back_lime"],(30,60,20)); draw(L["back_cyan"],(70,50,10)); draw(L["lime_chest_full"],(0,200,150)); draw(L["cyan_full"],(230,190,0)); draw(G["lime_head"],(0,255,187)); draw(L["back_bow"],(0,0,90)); draw(bow,(107,26,255)); draw(L["back_ufo"],(80,30,60)); draw(ell,(20,20,20)); draw(ring,(230,230,230)); draw(G["ufo_dome"],(230,230,230)); draw(L["back_letters"],(45,35,35)); draw(let,(107,26,255))
for q,c in ((O.difference(U),(0,0,255)),(U.difference(O),(255,0,0))): draw(q,c)
cv2.imwrite("layers.png",vis)
vis[:]=255; draw(L["disc"],(70,70,70)); draw(L["back_ufo"],(80,30,60)); draw(L["ufo_belly"],(20,20,20)); draw(ring,(230,230,230)); draw(L["beam_full"],(255,255,255)); draw(L["back_lime"],(30,60,20)); draw(L["back_cyan"],(70,50,10)); draw(L["lime_chest_full"],(0,200,150)); draw(L["cyan_full"],(230,190,0)); draw(G["lime_head"],(0,255,187)); draw(L["back_letters"].exterior.buffer(.6),(0,0,255)); cv2.imwrite("behind.png",vis)
json.dump(dict(shapes={k:mapping(g) for k,g in {**G,**L}.items()},disc=[*m,r],light=[el.tolist(),er.tolist()]),open("layers.json","w"))
