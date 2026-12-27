import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy,numpy as np,time;t0=time.time()
import bodyfit,ref
from base import mesh
h=sys.argv[sys.argv.index('--')+1];o,vt,f,I=bodyfit.fit(h);np.savez(f'{ref.ROOT}/out/{h}_body.npz',o=o,**I);print('TIME',round(time.time()-t0))
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;b=mesh('Body',o,vt,f,['body'],1);e=mesh('Eyes',o,vt,f,['helper-l-eye','helper-r-eye'],1)
m=bpy.data.materials.new('c');m.use_nodes=True;p=m.node_tree.nodes['Principled BSDF'];p.inputs['Base Color'].default_value=(.55,.42,.35,1);p.inputs['Roughness'].default_value=.5;b.data.materials.append(m)
import math
from mathutils import Vector
for l,en,sz in(((-1.6,-2.6,2.9),160,1),((2.6,-1.8,1.6),40,2),((1,2.8,2.6),150,1),((-2.5,1.5,2),50,1)):
    q=bpy.data.lights.new('l','AREA');q.energy=en;q.size=sz;ob=bpy.data.objects.new('l',q);ob.location=l;ob.rotation_euler=(Vector((0,0,1.1))-ob.location).to_track_quat('-Z','Y').to_euler();sc.collection.objects.link(ob)
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.25,.27,.30,1)
c=bpy.data.cameras.new('c');c.type='ORTHO';co=bpy.data.objects.new('c',c);sc.collection.objects.link(co);sc.camera=co;sc.render.engine='BLENDER_EEVEE';B=ref.body(h);s=I['s'];P=[]
sc.render.resolution_y=1024
for v,ang in(('front',0),('side',90*(1 if I['sgn']>0 else -1)),('back',180)):
    W=B[v].shape[1];sc.render.resolution_x=W;c.ortho_scale=max(W,1024)*s;gx=I['mx'] if v=='front' else I['c'] if v=='side' else np.where(B['back_m'][600:].any(0))[0].mean();a=math.radians(ang);gy=I['gy'] if v!='side' else I['sy'];R=np.array([math.cos(a),math.sin(a),0]);t=R*((W/2-gx)*s)+np.array([0,0,(gy-512)*s]);d=np.array([math.sin(a),-math.cos(a),0]);co.location=t+d*5;co.rotation_euler=(-Vector(d)).to_track_quat('-Z','Y').to_euler();sc.render.filepath=f'{ref.ROOT}/out/tb_{h}_{v}.png';bpy.ops.render.render(write_still=True)
    I_=ref.load(sc.render.filepath)[...,:3].copy();A=B[v].copy();p,_=ref.outline(B[v+'_m'] if v!='side' or h not in bodyfit.people.P else bodyfit.behind(h,B,float(B['eye_y'])+I['sy']-I['gy'],I['sy'],I['sgn']<0)[0]);q=np.round(p).astype(int);I_[np.clip(q[:,1],0,1023),np.clip(q[:,0],0,W-1)]=(1,0,0);P+=[A,I_]
import OpenImageIO as oiio
O=np.concatenate(P,1);b_=oiio.ImageBuf(oiio.ImageSpec(O.shape[1],O.shape[0],3,'uint8'));b_.set_pixels(oiio.ROI(),np.ascontiguousarray(O));b_.write(f'{ref.ROOT}/out/tb_{h}.png')
