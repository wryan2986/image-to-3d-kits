# light, ground and cameras for a single building
import bpy,numpy as np,math,time,os
from mathutils import Vector
from kit import *
def meadow(r):
    n=90;xs=np.linspace(-r,r,n);X,Y=np.meshgrid(xs,xs);Z=-.02+.03*np.sin(X*1.3+1)*np.sin(Y*1.1)-.015*np.hypot(X,Y-2)*.2;V=np.stack([X,Y+2,np.minimum(Z,-.004)],-1).reshape(-1,3);m=surf('Meadow',.95,grain=5,gstr=.5,bump=.5,dirt=.5,spec=.1);M=Mesh('Ground',m,True);M.add(V,[(i*n+j,i*n+j+1,(i+1)*n+j+1,(i+1)*n+j) for i in range(n-1) for j in range(n-1)],lin('#5F6B3A'));return M.make()
def run(A,opt,R,name,tgt=(0,1.5,2.75),dist=15.6,w=1024):
    S=bpy.context.scene;S.render.engine='CYCLES';p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='METAL';p.get_devices();[setattr(d,'use',d.type=='METAL') for d in p.devices];S.cycles.device='GPU';S.cycles.samples=opt('spp',24);S.cycles.use_denoising=True;S.view_settings.view_transform='Khronos PBR Neutral'
    W=bpy.data.worlds.new('W');S.world=W;W.use_nodes=True;W.node_tree.nodes['Background'].inputs[0].default_value=(.78,.85,1,1);W.node_tree.nodes['Background'].inputs[1].default_value=.55
    def sun(az,el,e,c,ang): l=bpy.data.lights.new('s','SUN');l.energy=e;l.color=c;l.angle=math.radians(ang);o=bpy.data.objects.new('s',l);S.collection.objects.link(o);a,b=math.radians(az),math.radians(el);d=Vector((math.sin(a)*math.cos(b),-math.cos(a)*math.cos(b),math.sin(b)));o.rotation_euler=d.to_track_quat('Z','Y').to_euler()
    sun(-42,46,3.6,(1,.90,.74),4);sun(55,30,.7,(.88,.92,1),30)
    if 'noground' not in A: meadow(16)
    cam=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',cam);S.collection.objects.link(co);S.camera=co;z=opt('size',1.);os.makedirs(R+'out/'+name,exist_ok=True)
    def shot(nm,az,el,d,tg,lens,W_,H_):
        a,b=math.radians(az),math.radians(el);q=Vector((math.sin(a)*math.cos(b),-math.cos(a)*math.cos(b),math.sin(b)));co.location=Vector(tg)+q*d;co.rotation_euler=q.to_track_quat('Z','Y').to_euler();cam.lens=lens;cam.sensor_width=36;S.render.resolution_x=int(W_*z);S.render.resolution_y=int(H_*z);S.render.filepath=f'{R}out/{name}/{nm}.png';bpy.ops.render.render(write_still=True);print('SHOT',nm)
    V=dict(match=(0,38,dist,tgt,50,1024,1024),hero=(-28,20,dist*1.05,tgt,50,1300,1100),right=(38,26,dist*1.05,tgt,50,1300,1100),back=(155,30,dist*1.08,tgt,50,1300,1100),game=(0,51.7,dist*3,tgt,150,900,900),gate=(-14,12,6.6,(0,0,2.1),50,1100,1100),roof=(18,40,6.5,(.3,1.8,4.4),50,1100,1100),tower=(-20,16,5.2,(-2.6,0,4.2),50,1000,1100))
    for k in A:
        if k in V: shot(k,*V[k])
    if 'blend' in A: bpy.ops.wm.save_as_mainfile(filepath=f'{R}out/{name}/{name}.blend',compress=True)
