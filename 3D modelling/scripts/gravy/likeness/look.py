"""The model through his own cameras, in his own light. Blender -b --factory-startup --python look.py -- <out folder> <pictures…>"""
import json, os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import *
import bpy, numpy as np, actor as A
from mathutils import Matrix

a=sys.argv[sys.argv.index("--")+1:]; out=a[0]; os.makedirs(out,exist_ok=True); bpy.ops.wm.read_factory_settings(use_empty=True); A.build(); A.studio(True); A.metal(96); s=bpy.context.scene; V=json.load(open(WORK+"views.json")); cam=bpy.data.objects.new("c",bpy.data.cameras.new("c")); s.collection.objects.link(cam); s.camera=cam
for k in a[1:]:
    q=V[k]; R=q["R"]; W,H=q["size"]; cam.matrix_world=Matrix(((R[0][0],R[2][0],R[1][0],q["at"][0]),(R[0][1],R[2][1],R[1][1],q["at"][1]),(R[0][2],R[2][2],R[1][2],q["at"][2]),(0,0,0,1))); cam.data.sensor_width=36; cam.data.sensor_fit="HORIZONTAL"; cam.data.lens=q["k"]*q["d"]*36/W; cam.data.shift_x=(W/2-q["cx"])/W; cam.data.shift_y=(q["cy"]-H/2)/W; s.render.resolution_x,s.render.resolution_y=W,H; s.render.filepath=f"{out}/r_{k}.png"
    Z=np.load(WORK+"light.npz"); i=list(Z["names"]).index(k); C=Z["W"][i][:,None]*Z["T"][i]; spots=[((.35,.1,3.2),1.6),((3.0,.3,1.6),1.3),((.9,2.6,1.7),1.3),((.6,-2.6,1.8),1.3),((-1.9,.8,2.6),1.3)]
    if not bpy.data.objects.get("rk0"):
        [setattr(o,"hide_render",True) for o in bpy.data.objects if o.type=="LIGHT" and "glint" not in o.name]; [setattr(A.light(q,(.45,0,.85),100,z,(1,1,1)),"name","rk%d"%j) for j,(q,z) in enumerate(spots)]
    for j in range(5): l=bpy.data.objects["rk%d"%j]; m=max(C[j].max(),1e-6); l.data.energy=100*float(m); l.data.color=[float(x/m) for x in C[j]]
    g=s.world.node_tree.nodes["Background"]; g.inputs[0].default_value=(*[float(x) for x in Z["T"][i]],1); g.inputs[1].default_value=float(Z["W"][i][5]); s.view_settings.view_transform="Standard"; s.view_settings.look="None"
    bpy.ops.render.render(write_still=True); print("shot",k,flush=True)
