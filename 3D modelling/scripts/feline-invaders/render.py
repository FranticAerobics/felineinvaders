# SPDX-License-Identifier: Apache-2.0 OR GPL-3.0-or-later
"""Step 4: light it and photograph it.  Blender -b --factory-startup --python render.py -- <out.png> [--turn nod,turn] [--size 1400] [--samples 64] [--bg r,g,b]"""
import bpy, sys, math, json, glob, os, argparse
import numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import place, light
a=argparse.ArgumentParser(); a.add_argument("out"); a.add_argument("--turn",default="0,0"); a.add_argument("--size",type=int,default=1400); a.add_argument("--samples",type=int,default=64); a.add_argument("--cam",type=float,default=2800); a.add_argument("--clear",action="store_true"); a.add_argument("--zoom",type=float,default=1); a.add_argument("--at",default="0,0"); a.add_argument("--from",dest="src",default="parts"); a=a.parse_args(sys.argv[sys.argv.index("--")+1:])
K=1/450; CX,CY,CAM=466,488,a.cam; lin=lambda h:tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 if int(h[i:i+2],16)>10 else int(h[i:i+2],16)/255/12.92 for i in (1,3,5))
sc=bpy.context.scene
for o in list(sc.objects): bpy.data.objects.remove(o)
INK=dict(lime="#bbff00",cyan="#00d9ff",pink="#ff1a6b",silver="#efefef",bow="#ff1a6b")
def mat(name,col,rough=.5,metal=0,coat=0,coat_r=.05,sheen=0,glow=None,power=0,sss=0,spec=.5):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes["Principled BSDF"]; i=b.inputs; i["Base Color"].default_value=(*col,1); i["Roughness"].default_value=rough; i["Metallic"].default_value=metal; i["Coat Weight"].default_value=coat; i["Coat Roughness"].default_value=coat_r; i["Specular IOR Level"].default_value=spec
    if sheen: i["Sheen Weight"].default_value=sheen; i["Sheen Roughness"].default_value=.45
    if glow: i["Emission Color"].default_value=(*glow,1); i["Emission Strength"].default_value=power
    if sss: i["Subsurface Weight"].default_value=sss; i["Subsurface Radius"].default_value=(.12,.12,.12); i["Subsurface Scale"].default_value=.35
    return m
M=dict(black=mat("black",(.0012,.0012,.0015),.4,spec=.09),gloss=mat("gloss",(.001,.001,.0015),.07,spec=.22),lime=mat("lime",lin(INK["lime"]),.5,coat=.6,coat_r=.09,spec=.0),cyan=mat("cyan",lin(INK["cyan"]),.5,coat=.6,coat_r=.09,spec=.0),
 pink=mat("pink",lin(INK["pink"]),.2,metal=1),silver=mat("silver",(.95,.95,.96),.16,metal=1),bow=mat("bow",lin(INK["bow"]),.4,coat=.8,coat_r=.06,spec=0),lamp=mat("lamp",lin(INK["pink"]),.4,coat=.8,spec=0,glow=lin(INK["pink"]),power=.55),lamp0=mat("lamp0",lin(INK["pink"]),.45,coat=.5,spec=0),
 beam=mat("beam",(1,1,1),.6,glow=(1,1,1),power=.75),white=mat("white",(.95,.95,.95),.4,coat=.8,spec=0,glow=(1,1,1),power=.22),nose=mat("nose",lin("#f6aac6"),.45,coat=.5,spec=0),tongue=mat("tongue",lin("#fbe5ea"),.45,coat=.5,spec=0),star=mat("star",lin(INK["pink"]),.4,coat=.8,spec=0,glow=lin(INK["pink"]),power=.12))
for m in M.values(): m.node_tree.nodes["Principled BSDF"].inputs["Coat IOR"].default_value=1.38
root=bpy.data.objects.new("logo",None); sc.collection.objects.link(root)
for f in sorted(glob.glob(a.src+"/*.npz")):
    d=np.load(f); n=os.path.basename(f)[:-4]; p,t=d["p"].astype(np.float64),d["f"]; w=(CAM-p[:,2])/CAM
    q=np.c_[(p[:,0]-CX)*w,-(p[:,1]-CY)*w,p[:,2]]*K; nn=d["n"].astype(np.float64)*[1,-1,1]; t=t[:,::-1]                       # y up: the triangles turn over
    me=bpy.data.meshes.new(n); me.vertices.add(len(q)); me.vertices.foreach_set("co",q.astype(np.float32).ravel()); me.loops.add(t.size); me.loops.foreach_set("vertex_index",t.ravel().astype(np.int32)); me.polygons.add(len(t)); me.polygons.foreach_set("loop_start",np.arange(0,t.size,3,dtype=np.int32)); me.polygons.foreach_set("loop_total",np.full(len(t),3,np.int32)); me.polygons.foreach_set("use_smooth",np.ones(len(t),bool)); me.update(calc_edges=True); me.validate()
    me.normals_split_custom_set_from_vertices(nn.tolist()); me.materials.append(M["star" if n.startswith("star") else str(d["mat"])]); o=bpy.data.objects.new(n,me); sc.collection.objects.link(o); o.parent=root
nod,turn=[math.radians(float(x)) for x in a.turn.split(",")]; root.rotation_euler=(nod,turn,0)
w=bpy.data.worlds.new("w"); sc.world=w; w.use_nodes=True; nt=w.node_tree; pic=light.sphere(); im=bpy.data.images.new("studio",pic.shape[1],pic.shape[0],float_buffer=True); im.colorspace_settings.name="Non-Color"; im.pixels.foreach_set(np.concatenate([pic,np.ones((*pic.shape[:2],1))],-1).astype(np.float32).ravel()); env=nt.nodes.new("ShaderNodeTexEnvironment"); env.image=im; nt.links.new(env.outputs[0],nt.nodes["Background"].inputs[0]); nt.nodes["Background"].inputs[1].default_value=1
c=bpy.data.cameras.new("c"); cam=bpy.data.objects.new("c",c); sc.collection.objects.link(cam); sc.camera=cam; ax,ay=[float(x) for x in a.at.split(",")]; cam.location=(ax,ay,CAM*K); c.sensor_width=36; c.lens=36*(CAM*K)/(2.16/a.zoom)
sc.render.engine="CYCLES"; pr=bpy.context.preferences.addons["cycles"].preferences
for kind in ("OPTIX","METAL","CUDA"):
    try:
        pr.compute_device_type=kind; pr.get_devices()
        if any(d.type==kind for d in pr.devices):
            for d in pr.devices: d.use=d.type==kind
            sc.cycles.device="GPU"; break
    except Exception: pass
sc.cycles.samples=a.samples; sc.cycles.use_denoising=True; sc.render.film_transparent=True; sc.render.resolution_x=sc.render.resolution_y=a.size; sc.view_settings.view_transform="Standard"; sc.render.image_settings.file_format="OPEN_EXR"; sc.render.image_settings.color_depth="16"; tmp=os.path.abspath(a.out)+".exr"; sc.render.filepath=tmp; bpy.ops.render.render(write_still=True)
i=bpy.data.images.load(tmp); i.colorspace_settings.name="Non-Color"; x=np.array(i.pixels[:],np.float32).reshape(a.size,a.size,4)[::-1]; al=x[...,3:]; x=light.tone(x[...,:3]/np.maximum(al,1e-4)); np.save(os.path.abspath(a.out)+".npy",np.concatenate([x,al],-1).astype(np.float32)); os.remove(tmp); print("DONE",a.out)
