"""The model through his seven cameras with one lamp on at a time, so that clay.py can find out which lamps his pictures had. Blender -b --factory-startup --python lamps.py -- <out folder> <scale> <pictures…>"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import *
import sys, os, json, bpy, numpy as np
S=WORK; a=sys.argv[sys.argv.index("--")+1:]; out,scale=a[0],float(a[1]); sys.argv=["x","--","x"]
import actor as A; from mathutils import Vector, Matrix
bpy.ops.wm.read_factory_settings(use_empty=True); A.metal(48); A.build(); s=bpy.context.scene; to=(.45,0,.85); [setattr(o,"hide_render",True) for o in bpy.data.objects if o.type=="LIGHT"]
f=(bpy.ops.mesh.primitive_plane_add(size=30),bpy.context.object)[1]; g=bpy.data.materials.new("floor"); g.use_nodes=True; g.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.75,.72,.67,1); f.data.materials.append(g); f.is_shadow_catcher=True; s.render.film_transparent=True
w=bpy.data.worlds.new("w"); s.world=w; w.use_nodes=True; bg=w.node_tree.nodes["Background"]; bg.inputs[0].default_value=(1,1,1,1); bg.inputs[1].default_value=0
L=dict(top=((.35,.1,3.2),1.6),front=((3.0,.3,1.6),1.3),near=((.9,2.6,1.7),1.3),far=((.6,-2.6,1.8),1.3),back=((-1.9,.8,2.6),1.3),air=None)
O={k:A.light(q[0],to,100,q[1],(1,1,1)) for k,q in L.items() if q}; s.view_settings.view_transform="Standard"; s.render.image_settings.file_format="OPEN_EXR"; s.render.image_settings.color_mode="RGBA"; s.render.image_settings.color_depth="16"; s.render.image_settings.exr_codec="ZIP"
V=json.load(open(S+"views.json")); cam=bpy.data.objects.new("c",bpy.data.cameras.new("c")); s.collection.objects.link(cam); s.camera=cam; s.render.use_persistent_data=True
for n in a[2:]:
    q=V[n]; R=q["R"]; W,H=q["size"]; cam.matrix_world=Matrix(((R[0][0],R[2][0],R[1][0],q["at"][0]),(R[0][1],R[2][1],R[1][1],q["at"][1]),(R[0][2],R[2][2],R[1][2],q["at"][2]),(0,0,0,1))); cam.data.sensor_width=36; cam.data.sensor_fit="HORIZONTAL"; cam.data.lens=q["k"]*q["d"]*36/W; cam.data.shift_x=(W/2-q["cx"])/W; cam.data.shift_y=(q["cy"]-H/2)/W; s.render.resolution_x,s.render.resolution_y=int(W*scale),int(H*scale)
    for k in L:
        for j,o in O.items(): o.hide_render=j!=k
        bg.inputs[1].default_value=1. if k=="air" else 0.; s.render.filepath=f"{out}/{n}_{k}.exr"; bpy.ops.render.render(write_still=True)
    print("lit",n,flush=True)
import glob, OpenImageIO as o
for f in glob.glob(out+"/*.exr"): b=o.ImageBuf(f); np.save(f[:-4]+".npy",np.asarray(b.get_pixels(o.FLOAT),np.float32))
