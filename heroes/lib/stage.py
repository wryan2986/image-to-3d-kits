# lights, hall, cameras, colour matching, spins
import bpy,numpy as np,math,random,time,os
from mathutils import Vector
import ref,skin2,facefit
from skin2 import fblur,sample,smooth
def m_(name,base,rough,metal=0,scale=4,dark=.5,bump=.3):
    m=bpy.data.materials.new(name);m.use_nodes=True;n=m.node_tree.nodes;L=m.node_tree.links;p=n['Principled BSDF'];t=n.new('ShaderNodeTexCoord');a=n.new('ShaderNodeTexNoise');a.inputs['Scale'].default_value=scale;a.inputs['Detail'].default_value=9;a.inputs['Roughness'].default_value=.68;L.new(t.outputs['Object'],a.inputs['Vector']);r=n.new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=.36;r.color_ramp.elements[0].color=(*[c*dark for c in base],1);r.color_ramp.elements[1].position=.62;r.color_ramp.elements[1].color=(*base,1);L.new(a.outputs[0],r.inputs[0]);L.new(r.outputs[0],p.inputs['Base Color']);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal;b=n.new('ShaderNodeBump');b.inputs['Strength'].default_value=bump;b.inputs['Distance'].default_value=.01;L.new(a.outputs[0],b.inputs['Height']);L.new(b.outputs[0],p.inputs['Normal']);return m
def setup(G):
    sc=G['sc'];fl=G.get('FLOOR',0.);w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.030,.036,.046,1)
    def box(n,l,s,m,bev=.015):
        me=bpy.data.meshes.new(n);x,y,z=[q/2 for q in s];me.from_pydata([(a*x,b*y,c*z) for a in(-1,1) for b in(-1,1) for c in(-1,1)],[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]);ob=bpy.data.objects.new(n,me);ob.location=l;sc.collection.objects.link(ob);me.materials.append(m);q=ob.modifiers.new('b','BEVEL');q.width=bev;q.segments=2;return ob
    st=m_('Stone',(.10,.095,.09),.8);cl=m_('Banner',(.02,.045,.15),.8,0,8);gd=m_('BrassH',(.70,.44,.17),.34,1,60);random.seed(2)
    import people
    kit=G.get('h') in people.P
    if kit: # any style: an empty studio
        gy=m_('Studio',(.30,.32,.35),.9,0,3,.97,.02);box('Floor',(0,2,-.055-fl),(14,12,.1),gy);box('Wall',(0,6.4,3),(16,.3,8),gy)
    for i in(range(-6,7) if not kit else()):
        for k in range(-5,6): box('Floor',(i*.62,k*.62+.6,-.055-fl+random.uniform(-.004,.004)),(.612,.612,.1),st)
    for x in((-2.1,2.1) if not kit else()): box('Pillar',(x,2.3,1.9),(.46,.46,3.9),st,.04);box('PBase',(x,2.3,.13),(.64,.64,.28),st,.03)
    if not kit: box('Wall',(0,3.4,2),(9,.3,4.4),st)
    for x in((-1.05,1.05) if not kit else()):
        box('BannerCloth',(x,3.2,1.75),(.62,.02,2.1),cl,.004);box('BannerRod',(x,3.18,2.82),(.74,.035,.035),gd,.01)
        for d in(-.29,.29): box('BannerTrim',(x+d,3.185,1.75),(.018,.012,2.1),gd,.002)
    def al(loc,en,size,col,t):
        l=bpy.data.lights.new('l','AREA');l.energy=en;l.size=size;l.color=col;q=bpy.data.objects.new('Lamp',l);sc.collection.objects.link(q);q.location=loc;q.rotation_euler=(Vector(t)-q.location).to_track_quat('-Z','Y').to_euler()
    k=G['H']/1.67
    for a in(((-1.15,-3.1,2.45),100,1.5,(1,.93,.84),(0,0,1.35)),((2.2,-2.6,1.7),44,2.2,(.86,.90,1),(0,0,1.0)),((1.7,1.7,2.5),130,.7,(1,.74,.48),(0,0,1.3)),((-1.8,1.6,2.2),50,.8,(.70,.80,1),(0,0,1.2)),((-.5,-3.4,.8),34,2.2,(1,.93,.85),(0,0,.7)),((-.25,-3.3,1.75),42,1.6,(1,.94,.88),(0,0,1.6)),((0,2.2,3.4),55,1.5,(1,.70,.42),(0,3.4,1.4))): al((a[0][0]*k,a[0][1]*k,a[0][2]*k),a[1]*k*k,a[2],a[3],(a[4][0],a[4][1]*k,a[4][2]*k))
    c=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',c);sc.collection.objects.link(co);sc.camera=co;c.dof.use_dof=True;G['cam'],G['camo']=c,co
    sc.view_settings.view_transform='Khronos PBR Neutral';sc.view_settings.look='None';sc.view_settings.exposure=float(G['rel'].get('expo',-.35))
    sc.render.engine='CYCLES';cp=bpy.context.preferences.addons['cycles'].preferences;cp.compute_device_type='METAL';cp.get_devices()
    for d in cp.devices: d.use=d.type=='METAL'
    sc.cycles.device='GPU';sc.cycles.use_denoising=True;sc.cycles.max_bounces=7;sc.render.use_persistent_data=False
def pivot(G):
    if 'PIV' not in G:
        sc=G['sc'];p=bpy.data.objects.new('Turn',None);sc.collection.objects.link(p);skip={'Floor','Pillar','PBase','Wall','BannerCloth','BannerRod','BannerTrim','Lamp','c'}
        for ob in list(sc.objects):
            if ob is not p and ob.parent is None and ob.name.split('.')[0] not in skip: ob.parent=p
        G['PIV']=p
    return G['PIV']
def shot(G,name,ang,zz,span,x,y,tx=0,lens=85,spp=48,f=5.6):
    """zz: height looked at (share of body height); span: picture height likewise"""
    p=pivot(G)  # past a three-quarter view the hero turns, not the camera, so the light and the hall stay put
    p.rotation_euler=(0,0,-math.radians(ang) if abs(ang)>60 else p.rotation_euler[2] if name.startswith('turn/') else 0);ang=0 if abs(ang)>60 else ang;bpy.context.view_layer.update()
    sc,c,co,H=G['sc'],G['cam'],G['camo'],G['TOP'] if 'TOP' in G else G['ez']/.93;a=math.radians(ang);t=Vector((tx*math.cos(a),tx*math.sin(a),H*zz));c.sensor_fit='VERTICAL';c.sensor_height=36;c.shift_y=0;c.lens=lens;d=span*H*lens/36;co.location=t+Vector((math.sin(a)*d,-math.cos(a)*d,0));co.rotation_euler=(t-co.location).to_track_quat('-Z','Y').to_euler();c.dof.focus_distance=(t-co.location).length-.08;c.dof.aperture_fstop=f;sc.cycles.samples=spp;sc.render.resolution_x=x;sc.render.resolution_y=y;sc.render.filepath=G['OUT']+name+'.png';bpy.ops.render.render(write_still=True);print('SHOT',name,round(time.time()-G['T0']))
def paintcam(G,name,spp=40,W=900,Hp=1024):
    """the very camera of the face painting: result lines up with it pixel for pixel"""
    pivot(G).rotation_euler=(0,0,0);sc,c,co,C=G['sc'],G['cam'],G['camo'],G['C'];k=1.;off=200 if G['h']!='ysolde' else 0;c.sensor_fit='VERTICAL';c.sensor_height=36;c.lens=36*C.f/Hp;c.shift_y=((C.cy-off)-Hp/2)/Hp;c.shift_x=0;co.location=(0,C.yf-C.D,C.ez);co.rotation_euler=(math.pi/2,0,0);c.dof.focus_distance=C.D;c.dof.aperture_fstop=22;sc.cycles.samples=spp;sc.render.resolution_x=W;sc.render.resolution_y=Hp;sc.render.filepath=G['OUT']+name+'.png';bpy.ops.render.render(write_still=True);return C.cx-W/2,off
VIEWS=dict(nape=(180,.880,.36,1100,1100,0,110),front=(0,.925,.24,1100,1100,0,200),q=(-38,.925,.24,1100,1100,0,110),side=(-88,.925,.24,1100,1100,0,110),q2=(38,.925,.24,1100,1100,0,110),port=(-14,.87,.38,1500,1500,0,100),back=(180,.60,.95,1200,1500,0,85),bust=(18,.80,.52,1500,1500,0,100),full=(-8,.505,1.13,1500,1900,0,85),threeq=(32,.505,1.13,1500,1900,0,85),rear=(200,.505,1.13,1500,1900,0,85),sidef=(90,.505,1.13,1300,1900,0,85),a_front=(0,.505,1.12,1300,1500,0,300),a_side=(90,.505,1.12,900,1500,0,300),a_back=(180,.505,1.12,1300,1500,0,300),a_side2=(-90,.505,1.12,900,1500,0,300),a_corner=(35,.505,1.12,1300,1500,0,300),legs=(-15,.24,.50,1300,1300,0,85),legsb=(195,.20,.44,1300,1300,0,85),hipb=(160,.52,.40,1300,1300,0,85),arms=(-60,.70,.50,1300,1300,0,85),waist=(-12,.58,.40,1300,1300,0,85))
def run(G,A):
    h=G['h'];spp=int(A[A.index('spp')+1]) if 'spp' in A else 32;sz=float(A[A.index('size')+1]) if 'size' in A else 1.
    if 'match' in A: match(G,int(A[A.index('match')+1]))
    if 'paint' in A: paintcam(G,'paint',spp)
    for k in A[1:]:
        if k in VIEWS:
            v=list(VIEWS[k])
            if k in('a_side','a_side2') and G['h'] in __import__('people').P and G['I'].get('sgn',1)<0: v[0]=-v[0] # the same way round as the painting
            sp=G.get('SPAN',1.)
            if k in('full','threeq','rear','sidef'): v[1]+=(sp-1)*.47*v[2];v[2]*=sp
            if G.get('SHOW'): k=G['SHOW']+'pose_'+k[2:];v[3]=v[3] if 'side' in k else 1750 # room for the arms
            shot(G,k,v[0],v[1],v[2],int(v[3]*sz),int(v[4]*sz),v[5],v[6],spp,11 if k in('front','q','side','q2') or k[:2]=='a_' or 'pose_' in k else 5.6)
    if 'blend' in A: bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=G['OUT']+h+'.blend')
    if 'turn' in A:
        i=A.index('turn');lo,hi,N=int(A[i+1]),int(A[i+2]),72;piv=pivot(G);os.makedirs(G['OUT']+'turn',exist_ok=True)
        sp=G.get('SPAN',1.);vh=1.16*sp;vm=.505+(sp-1)*.47*1.16
        for fr in range(lo,hi): piv.rotation_euler=(0,0,-2*math.pi*fr/N);bpy.context.view_layer.update();shot(G,f'turn/{fr:03d}',0,vm,vh,int(860*sz),int(1080*sz),0,85,spp)
def lin(c): c=np.asarray(c,np.float32);return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def match(G,n):
    """render, compare with the painting, correct the skin's colour; repeat"""
    h,C,A=G['h'],G['C'],G['A'];hob=G['hairob'];from eyes import E as EYE;import json
    if h=='ysolde': F=ref.load(skin2.R+'refs/ysolde_v3/face.png');k=1100/860;F=sample(F,*np.meshgrid(82+np.arange(1100)/k,40+np.arange(1100)/k));Z=json.load(open(skin2.R+'refs/ysolde_v3/eyes.json'));ct=np.array(json.load(open(skin2.R+'lib/anchors.json'))['lm']['contour'])
    else: F=ref.sheet(h,1);Z=EYE[h];ct=np.array(ref.lm(h,1)['faces'][0]['contour'])
    fh,fw=F.shape[:2];yy,xx=np.mgrid[0:fh,0:fw].astype(np.float32);hh=Z['ri'][0]-Z['li'][0];ey=(Z['li'][1]+Z['ri'][1])/2;P0=lin(F)
    mid=C.cx;c2=ct[np.argsort(ct[:,1])];ys=np.linspace(ey-.72*hh,ct[:,1].max(),50);w=[]
    for y in ys: a=np.abs(ct[np.abs(ct[:,1]-y)<.16*hh][:,0]-mid);w.append(a.mean() if len(a) else np.nan)
    w=np.array(w);g=~np.isnan(w);w=np.interp(ys,ys[g],w[g]);lim=np.interp(yy[:,0],ys,w,left=0,right=0)[:,None];M=((np.abs(xx-mid)<lim*np.interp(yy[:,0],[ey-.72*hh,ey-.3*hh],[.62,.90])[:,None])&(yy>ey-.70*hh)&(yy<ct[:,1].max()-.05*hh)).astype(np.float32)
    if h in facefit.BEARD: M*=(yy<ey+.80*hh)
    Em=np.zeros_like(M)
    for a,b in(('lu','ll'),('ru','rl')): U,B=np.array(Z[a]),np.array(Z[b]);Em=np.maximum(Em,((yy>np.interp(xx,U[:,0],U[:,1],left=9e3,right=9e3)+2)&(yy<np.interp(xx,B[:,0],B[:,1],left=0,right=0)-1)).astype(np.float32))
    M*=1-Em;rel=G['rel'];hide=[x for x in G['gear'] if x is not None]
    for k in range(n+1):
        if hob: hob.visible_camera=False
        ox,oy=paintcam(G,'match',20)
        if hob: hob.visible_camera=True
        Rr=ref.load(G['OUT']+'match.png');Rr=lin(sample(Rr,xx-ox,yy-oy));d=np.abs(P0**(1/2.2)-np.clip(Rr,0,1)**(1/2.2)).mean(2);print('MATCH',h,k,'skin error',round(float((d*M).sum()/M.sum())*255,1),'eyes',round(float((d*Em).sum()/Em.sum())*255,1),'of 255, t',round(time.time()-G['T0']))
        if k==n: break
        sg=(.10 if k==0 else .06)*hh;m3=M[...,None];wt=fblur(M,sg)[...,None];r=np.where(wt>.05,fblur(P0*m3,sg)/np.maximum(fblur(Rr*m3,sg),1e-4),1);r=np.clip(r,.5,1.9);okm=(wt>.05).astype(np.float32);far=fblur(r*okm,.35*hh)/np.maximum(fblur(okm,.35*hh),1e-3);t=(P0*m3).sum((0,1))/np.maximum((Rr*m3).sum((0,1)),1e-3);fw_=np.clip(fblur(okm[...,0],.35*hh)*2.2,0,1)[...,None];b_=np.clip(wt*1.6-.08,0,1);b_=b_*b_*(3-2*b_);r=r*b_+(1-b_)*(far*fw_+t*(1-fw_));lw=np.array([.3,.59,.11]);rn=r/t;lu=(rn@lw)[...,None];r=t*lu*(rn/lu)**.22
        if k<3: # brightness belongs to the exposure, only hue and unevenness to the skin
            lw=np.array([.3,.59,.11]);e_=float(np.clip((t@lw)/max(float(np.median((G['rel']['tone'])@lw))**-.0,.1),.4,2.5));ev=math.log2(e_)*(1. if k==0 else .7);sv=G['sc'].view_settings;sv.exposure+=ev;rel['expo']=np.array(sv.exposure);r=r/2**ev;t=t/2**ev;print('EXPOSURE',round(sv.exposure,2))
        print('TONE wanted x',np.round(t,2),'so far',np.round(rel['tone'],2));old=G['relmap']()['rel'];new=np.clip(old*r**.45,.40,1.9);Y,X=np.meshgrid(np.linspace(0,fh-1.01,384),np.linspace(0,fw-1.01,256),indexing='ij');rel['rel']=sample(new,X,Y).astype(np.float32);rel['tone']=np.clip(rel['tone']*t**.45,.4,1.9);rel['eye']=np.array(float(np.clip(float(rel['eye'])*(((P0*Em[...,None]).sum()/max((Rr*Em[...,None]).sum(),1e-3))**.45),.6,1.6)))
        np.savez(G['relp'],**rel);G['bake'](2048 if k<n-1 or 'N' not in A else int(A[A.index('N')+1]));skin2.eyetex(h,C,float(rel['eye']))
        for i in bpy.data.images:
            if i.source=='FILE' and any(q in i.filepath for q in('_skin','_eye','_height')): i.reload()
