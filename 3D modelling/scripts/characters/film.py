# SPDX-License-Identifier: Apache-2.0
"""Photographs and films a walking .glb in Blender, for the art director and for a first look.
    Blender -b --factory-startup -P film.py -- character.glb FOLDER still     three pictures: standing, walking, from behind
    Blender -b --factory-startup -P film.py -- character.glb FOLDER close     face, hand, feet, neck, and the tail if there is one
    Blender -b --factory-startup -P film.py -- character.glb FOLDER           240 pictures for ten seconds: idle, walk, jog, idle
Then: ffmpeg -framerate 24 -i FOLDER/f%04d.png -c:v libx264 -pix_fmt yuv420p -crf 17 walk.mp4
It also prints how fast the ground has to pass under each move, so that the feet do not slide. Any height; the moves are the ones Bloodlathe puts in."""
import bpy,sys,math,mathutils
glb,out=sys.argv[sys.argv.index('--')+1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=glb); sc=bpy.context.scene; sc.render.fps=24
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]; meshes=[o for o in bpy.data.objects if o.type=='MESH' and len(o.data.vertices)>300]
for o in bpy.data.objects:
    if o.type=='MESH' and o not in meshes: o.hide_render=True
K=max((o.matrix_world@v.co).z for o in meshes for v in o.data.vertices)/1.19      # the distances below were set for a figure of 1.19 m
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.10,.09,.20,1); w.node_tree.nodes['Background'].inputs[1].default_value=1.0
def light(kind,loc,e,col,size):
    l=bpy.data.lights.new('l',kind); l.energy=e*K*K; l.color=col; l.size=size*K; o=bpy.data.objects.new('l',l); sc.collection.objects.link(o); o.location=mathutils.Vector(loc)*K; return o
rig=bpy.data.objects.new('rig',None); sc.collection.objects.link(rig)
for loc,e,col,size in (((-2.2,-2.6,3.0),170,(1,.96,.90),1.6),((2.8,-1.0,1.6),45,(.62,.60,1),2.0),((1.6,2.6,2.6),190,(.60,.45,1),1.2),((-2.4,2.0,1.2),70,(.35,.9,1),1.0)):
    o=light('AREA',loc,e,col,size); o.parent=rig; o.rotation_euler=(mathutils.Vector((0,0,.6*K))-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.mesh.primitive_plane_add(size=80); g=bpy.context.object; m=bpy.data.materials.new('g'); m.use_nodes=True; nt=m.node_tree; p=nt.nodes['Principled BSDF']; p.inputs['Roughness'].default_value=.55
tc=nt.nodes.new('ShaderNodeTexCoord'); ch=nt.nodes.new('ShaderNodeTexChecker'); ch.inputs['Scale'].default_value=2.0/K; ch.inputs['Color1'].default_value=(.060,.052,.13,1); ch.inputs['Color2'].default_value=(.075,.066,.16,1); nt.links.new(tc.outputs['Object'],ch.inputs['Vector']); nt.links.new(ch.outputs['Color'],p.inputs['Base Color']); g.data.materials.append(m)
cd=bpy.data.cameras.new('c'); cd.lens=62; cam=bpy.data.objects.new('c',cd); sc.collection.objects.link(cam); sc.camera=cam
ids=[e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]; sc.render.engine='BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in ids else 'BLENDER_EEVEE'
sc.eevee.taa_render_samples=32; sc.view_settings.view_transform='Standard'
for t in arm.animation_data.nla_tracks: t.mute=True
def act(n):
    a=bpy.data.actions[n]; arm.animation_data.action=a
    if a.slots: arm.animation_data.action_slot=a.slots[0]
    return a
def speed(n):                                  # how fast the standing foot runs back under it
    a=act(n); s,e=a.frame_range; v=[]
    pos={}
    for k in range(49):
        f=s+(e-s)*k/48; sc.frame_set(int(f),subframe=f-int(f)); pos[k]=[arm.matrix_world@arm.pose.bones[b].matrix.translation for b in ('ball_l','ball_r')]
    for k in range(48):
        for i in (0,1):
            if max(pos[k][i].z,pos[k+1][i].z)<min(pos[q][i].z for q in pos)+.008*K: v.append((pos[k+1][i].y-pos[k][i].y)/((e-s)/48/24))
    v.sort(); print('SPEED',n,round(v[len(v)//2],3),'m/s, spread',round(v[len(v)//5],2),round(v[-len(v)//5],2)); return v[len(v)//2]
def look(x,y,deg,dist,h=.60,upz=.28):
    h*=K; upz*=K; dist*=K; r=math.radians(deg); t=mathutils.Vector((x,y,h)); cam.location=t+mathutils.Vector((dist*math.sin(r),-dist*math.cos(r),upz)); cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler()
def shot(path): sc.render.filepath=path; bpy.ops.render.render(write_still=True)
plan=[('Idle_Loop',48,0,20),('Walk_Loop',96,20,75),('Jog_Fwd_Loop',60,75,40),('Idle_Loop',36,40,-20)]
sp={n:(speed(n) if 'Idle' not in n else 0) for n in ('Idle_Loop','Walk_Loop','Jog_Fwd_Loop')}
sc.render.resolution_x=1080; sc.render.resolution_y=1350
if 'still' in sys.argv:
    a=act('Idle_Loop'); sc.frame_set(int(a.frame_range[0])+6); look(0,0,24,2.6,h=.60); shot(out+'/still.png'); look(0,0,-150,2.6,h=.60); shot(out+'/still_back.png')
    a=act('Walk_Loop'); s,e=a.frame_range; sc.frame_set(int(s+(e-s)*.17)); look(0,0,42,2.6,h=.60); shot(out+'/still_walk.png')
elif 'close' in sys.argv:
    sc.render.resolution_x=900; sc.render.resolution_y=900
    act('Idle_Loop'); sc.frame_set(int(bpy.data.actions['Idle_Loop'].frame_range[0])+6); bpy.context.view_layer.update()
    at=lambda b:arm.matrix_world@arm.pose.bones[b].matrix.translation
    def near(p,deg,dist,path,up=.1):
        dist*=K; up*=K; r=math.radians(deg); cam.location=p+mathutils.Vector((dist*math.sin(r),-dist*math.cos(r),up)); cam.rotation_euler=(p-cam.location).to_track_quat('-Z','Y').to_euler(); shot(path)
    V=lambda v: mathutils.Vector(v)*K
    near(at('Head')+V((0,0,.16)),22,1.35,out+'/close_face.png'); near(at('hand_l')+V((.02,-.04,-.06)),60,.75,out+'/close_hand.png')
    near(at('ball_l')+V((-.10,0,.05)),15,1.0,out+'/close_feet.png',.35); near(at('neck_01'),35,.9,out+'/close_neck.png',.12)
    if 'tail_01' in arm.pose.bones: near(at('tail_01')+V((0,.06,.02)),150,1.1,out+'/close_tail.png',.2)
else:
    sc.render.resolution_x=720; sc.render.resolution_y=900; y=0.; n=0
    for name,many,d0,d1 in plan:
        a=act(name); s,e=a.frame_range
        for k in range(many):
            f=s+(k%(e-s)); sc.frame_set(int(f),subframe=f-int(f)); arm.location.y=y; rig.location.y=y
            q=k/many; q=q*q*(3-2*q); look(0,y,d0+(d1-d0)*q,2.75,h=.60); shot(f'{out}/f{n:04d}.png'); n+=1; y-=sp[name]/24
