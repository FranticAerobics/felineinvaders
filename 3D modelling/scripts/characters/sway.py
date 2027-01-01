# SPDX-License-Identifier: Apache-2.0
"""Gives the tail and the antenna of a finished .glb a swing in every move that leaves them stiff, and takes out "Stand" and "Walk", the two moves Bloodlathe works out by itself (they lifted one arm higher than the other).
Swings every chain of bones called tail_* or antenna_*; another name needs a line in STYLE.
    ../../tools/venv/bin/python sway.py IN.glb OUT.glb"""
import json,struct,sys,math
import numpy as np
src,dst=sys.argv[1:3]
b=open(src,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+n]); data=bytearray(b[20+n+8:20+n+8+struct.unpack('<I',b[20+n:24+n])[0]])
N=j['nodes']; up={c:i for i,x in enumerate(N) for c in x.get('children',[])}
def mul(a,b):
    x,y,z,w=a; X,Y,Z,W=b
    return np.array([w*X+x*W+y*Z-z*Y, w*Y-x*Z+y*W+z*X, w*Z+x*Y-y*X+z*W, w*W-x*X-y*Y-z*Z])
inv=lambda q: np.array([-q[0],-q[1],-q[2],q[3]])
turn=lambda q,v: mul(mul(q,np.append(v,0.)),inv(q))[:3]
own=lambda i: np.array(N[i].get('rotation',[0,0,0,1.]))
def world(i): return own(i) if i not in up else mul(world(up[i]),own(i))
def about(axis,a): return np.append(np.array(axis)*math.sin(a/2),math.cos(a/2))
def put(arr,kind,mm=False):
    while len(data)%4: data.append(0)
    v={'buffer':0,'byteOffset':len(data),'byteLength':arr.nbytes}; data.extend(arr.astype('<f4').tobytes()); j['bufferViews'].append(v)
    a={'bufferView':len(j['bufferViews'])-1,'componentType':5126,'count':len(arr),'type':kind}
    if mm: a['min']=[float(arr.min())]; a['max']=[float(arr.max())]
    j['accessors'].append(a); return len(j['accessors'])-1
def read(i):
    a=j['accessors'][i]; v=j['bufferViews'][a['bufferView']]; o=v.get('byteOffset',0)+a.get('byteOffset',0); w={'SCALAR':1,'VEC3':3,'VEC4':4}[a['type']]
    return np.frombuffer(bytes(data),'<f4',a['count']*w,o).reshape(-1,w)
j['animations']=[a for a in j['animations'] if a['name'] not in ('Stand','Walk')]      # the two it works out by itself lift one arm
STYLE={'tail':((0,1,0),7.0,.50,1),'antenna':((1,0,0),5.0,.55,2)}      # axis, degrees a bone, lag a bone, rounds a stride
chains={}
for i,x in enumerate(N):
    nm=x.get('name','')
    c=nm.rsplit('_',1)[0]
    if c in STYLE and c!=nm: chains.setdefault(c,[]).append(i)
for a in j['animations']:
    T=max(j['accessors'][s['input']]['max'][0] for s in a['samplers']); loops=a['name'].endswith('_Loop')
    walks=any(w in a['name'] for w in ('Walk','Jog','Sprint')); fast=1.5 if 'Jog' in a['name'] or 'Sprint' in a['name'] else 1.0
    for c,ids in chains.items():
        have=[ch for ch in a['channels'] if ch['target']['node'] in ids and ch['target']['path']=='rotation']
        if any(np.ptp(read(a['samplers'][ch['sampler']]['output']),0).max()>.01 for ch in have): continue       # swings already
        a['channels']=[ch for ch in a['channels'] if ch not in have]
        axis,deg,lag,rounds=STYLE[c]; k=rounds if walks else max(1,round(T/2.6)); t=np.linspace(0,T,max(9,int(T*24)+1)); ti=put(t,'SCALAR',True)
        for m,i in enumerate(sorted(ids,key=lambda i:N[i]['name'])):
            ax=turn(inv(world(up[i])),axis); amp=math.radians(deg)*fast*(1 if walks else .7)*(.5+.5*m/max(1,len(ids)-1))
            s=np.sin(2*math.pi*k*t/T-lag*m) if loops else np.sin(2*math.pi*t/T-lag*m)*np.sin(math.pi*t/T)
            q=np.array([mul(about(ax,amp*v),own(i)) for v in s]); a['samplers'].append({'input':ti,'output':put(q,'VEC4'),'interpolation':'LINEAR'}); a['channels'].append({'sampler':len(a['samplers'])-1,'target':{'node':i,'path':'rotation'}})
while len(data)%4: data.append(0)
j['buffers'][0]['byteLength']=len(data); h=json.dumps(j,separators=(',',':')).encode(); h+=b' '*(-len(h)%4)
open(dst,'wb').write(struct.pack('<4sII',b'glTF',2,28+len(h)+len(data))+struct.pack('<I4s',len(h),b'JSON')+h+struct.pack('<I4s',len(data),b'BIN\0')+bytes(data))
print(dst,round(len(data)/1e6,2),'MB')
