import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy,numpy as np,math,ref,facefit,json
from mathutils import Vector
from base import mesh,read_obj
h=sys.argv[sys.argv.index('--')+1];z=np.load(f'{ref.ROOT}/out/{h}_body.npz');v,vt,f=read_obj();I={k:float(z[k]) for k in z.files if k!='o'}
o,C,T=facefit.fit(z['o'],f,h,I);np.savez(f'{ref.ROOT}/out/{h}_face.npz',o=o,cam=[C.cx,C.cy,C.f,C.ez,C.yf],**I)
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;b=mesh('Body',o,vt,f,['body'],2);e=mesh('Eyes',o,vt,f,['helper-l-eye','helper-r-eye'],2)
for ob,c_,r in((b,(.55,.42,.35),.5),(e,(.75,.75,.75),.15)): m=bpy.data.materials.new('c');m.use_nodes=True;p=m.node_tree.nodes['Principled BSDF'];p.inputs['Base Color'].default_value=(*c_,1);p.inputs['Roughness'].default_value=r;ob.data.materials.append(m)
for l,en,sz in(((-.9,-1.6,.8),40,.7),((1.4,-1,.0),12,1),((.6,1.5,.9),40,.6),((0,-2,-.6),8,1)):
    q=bpy.data.lights.new('l','AREA');q.energy=en;q.size=sz;ob=bpy.data.objects.new('l',q);ob.location=Vector(l)+Vector((0,0,C.ez));ob.rotation_euler=(Vector((0,0,C.ez-.04))-ob.location).to_track_quat('-Z','Y').to_euler();sc.collection.objects.link(ob)
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.22,.24,.27,1);sc.render.engine='BLENDER_EEVEE'
c=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',c);sc.collection.objects.link(co);sc.camera=co;c.sensor_fit='VERTICAL';c.sensor_height=36;c.lens=36*C.f/1024
def shot(a,n):
    t=Vector((0,C.yf+(.0 if a==0 else .07 if a>-60 else .045),C.ez-(512-(C.cy-200))/C.f*C.D*1.0));r=math.radians(a);d=C.D+(0 if a==0 else -.07);co.location=t+Vector((math.sin(r)*d,-math.cos(r)*d,0));c.lens=36*C.f/1024*(1 if a==0 else .78);co.rotation_euler=(t-co.location).to_track_quat('-Z','Y').to_euler();sc.render.resolution_x=900;sc.render.resolution_y=1024;sc.render.filepath=f'{ref.ROOT}/out/tf_{h}_{n}.png';bpy.ops.render.render(write_still=True)
shot(0,'f');shot(-42,'q');shot(-90,'s')
