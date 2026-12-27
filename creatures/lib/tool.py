import bpy,sys,os,json,time,math,traceback
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, shape as S, look as K, rig as R
from shape import A,nrm
from mathutils import Matrix
HERE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));WORK=HERE+'/work';OUT=HERE+'/out'
def say(*a): print('>>',*a,flush=True)
def mesh(name,v,f,uv=None,col=None,nor=None,smooth=True):
    f=np.asarray(f);tri=f.shape[1]==4 and (f[:,2]==f[:,3])
    m=bpy.data.meshes.new(name)
    if f.shape[1]==4 and tri.any(): m.from_pydata(np.asarray(v).tolist(),[],[list(x[:3]) if t else list(x) for x,t in zip(f.tolist(),tri)])
    else:
        k=f.shape[1];m.vertices.add(len(v));m.vertices.foreach_set('co',np.asarray(v,np.float32).ravel());m.loops.add(f.size);m.loops.foreach_set('vertex_index',f.ravel().astype(np.int32));m.polygons.add(len(f));m.polygons.foreach_set('loop_start',np.arange(len(f),dtype=np.int32)*k);m.update(calc_edges=True)
    li=np.empty(len(m.loops),np.int32);m.loops.foreach_get('vertex_index',li)
    if uv is not None: u=m.uv_layers.new(name='UV');u.data.foreach_set('uv',np.asarray(uv,np.float32)[li].ravel())
    if col is not None: c=m.color_attributes.new('Col','FLOAT_COLOR','POINT');c.data.foreach_set('color',np.c_[col,np.ones(len(col))].astype(np.float32).ravel());m.color_attributes.active_color=c
    m.polygons.foreach_set('use_smooth',np.full(len(m.polygons),smooth))
    if nor is not None: m.normals_split_custom_set_from_vertices(np.asarray(nor).tolist())
    o=bpy.data.objects.new(name,m);bpy.context.scene.collection.objects.link(o);return o
def bind(o,arm,k,w,B):
    G=[None]*len(B)
    for b in np.unique(k[w>.004]): G[b]=o.vertex_groups.new(name=B[b].name)
    for c in range(k.shape[1]):
        for b in np.unique(k[:,c]):
            i=np.where((k[:,c]==b)&(w[:,c]>.004))[0]
            if len(i)==0: continue
            q=np.round(w[i,c],2)
            for x in np.unique(q): G[b].add(i[q==x].tolist(),float(x),'ADD')
    o.parent=arm;m=o.modifiers.new('Skeleton','ARMATURE');m.object=arm
def rigid(o,arm,b,B): n=len(o.data.vertices);bind(o,arm,np.full((n,1),b.id),np.ones((n,1)),B)
def nearest_bone(L,p,on=None):
    best=None
    for l in L:
        if on and l.name!=on and l.d['name']!=on: continue
        d,u=l.dist(p[None]);k=int(np.clip(np.searchsorted(l.jarc,u[0],'right')-1,0,len(l.bones)-1))
        if best is None or d[0]<best[0]: best=(d[0],l.bones[k],l,u[0])
    if best is None: raise ValueError(f'nothing is called "{on}"')
    return best
def extras(J,L,M,arm,B,size,field):
    """eyes, horns, claws, teeth, spikes, wing skins, feathers"""
    O=[];MT={}
    def hard(name,c,**k):
        if c not in MT: MT[c]=K.plain('Hard '+c.lstrip('#'),c,k.get('rough',.34),tip=True,clear=.25)
        return MT[c]
    def put(name,P,colour,on=None,tip=None,ridge=0,bone=None):
        v,f,u=S.tube(P,ridge=ridge);c0,c1=K.hexc(colour),K.hexc(tip or colour);C=c0+(c1-c0)*S.A(K.step(.25,1.,u))[:,None];C=C*(.62+.38*K.step(0,.25,u))[:,None];o=mesh(name,v,f,col=C);o.data.materials.append(hard(name,colour));b=bone or nearest_bone(L,A(P[0][:3],float),on)[1];rigid(o,arm,b,B);O.append(o)
    for d in J.get('hard',[]):
        for q in ((1,-1) if d.get('mirror') else (1,)):
            P=[[p[0]*q,*p[1:]] for p in d['points']] if 'points' in d else None;n=d['name']+('' if not d.get('mirror') else ' L' if q>0 else ' R');on=d.get('on')
            if on and d.get('mirror'): on={l.name for l in L} & {on+(' L' if q>0 else ' R')} and on+(' L' if q>0 else ' R') or on
            if d['type']=='horn': put(n,P,d.get('colour','#3a332c'),on,d.get('tip'),d.get('ridge',0))
            elif d['type']=='eye':
                r=d['size'];c=A(d['at'],float)*[q,1,1];look=nrm(A(d.get('look',[0,-1,0]),float)*[q,1,1]);a=np.linspace(0,math.pi,33);h=np.linspace(0,2*math.pi,49)[:-1];up=nrm(np.cross(np.cross(look,[0,0,1]),look));sd=np.cross(look,up);v=(np.cos(a)[:,None,None]*look+np.sin(a)[:,None,None]*(np.cos(h)[None,:,None]*sd+np.sin(h)[None,:,None]*up));bulge=1+.05*np.exp(-(a/.55)**4);uv=np.stack([.5+.5*(np.minimum(a/1.25,1.35)[:,None]*np.cos(h)[None])/1.0*.9,.5+.5*(np.minimum(a/1.25,1.35)[:,None]*np.sin(h)[None])*.9],-1);v=c+r*v*bulge[:,None,None];f=[[i*48+j,i*48+(j+1)%48,(i+1)*48+(j+1)%48,(i+1)*48+j] for i in range(32) for j in range(48)];key='eye'+json.dumps([d.get(x) for x in('colour','pupil','white','glow')])
                if key not in MT: MT[key]=K.eyemat('Eye '+d['name'],d.get('colour','#b07a1c'),d.get('pupil','round'),d.get('white','#e9e2d4'),d.get('glow',0.))
                o=mesh(n,v.reshape(-1,3),f,uv=np.clip(uv.reshape(-1,2),.01,.99));o.data.materials.append(MT[key]);rigid(o,arm,nearest_bone(L,c,on)[1],B);O.append(o)
            elif d['type']=='row': # teeth or claws in a row along a line
                C,U=S.spline([p[:3]+[1] for p in P],24);arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C[:,:3],axis=0),axis=1))];k=d['count'];rng=np.random.default_rng(4)
                for i in range(k):
                    t=(i+.5)/k*arc[-1];p=A([np.interp(t,arc,C[:,x]) for x in range(3)]);dr=nrm(A(d.get('to',[0,0,-1]),float)*[q,1,1]+rng.normal(0,.05,3));z=d['size']*rng.uniform(.8,1.1)*(1 if i not in d.get('big',[]) else d.get('bigger',2.));w=d.get('wide',.26)*z;cu=A(d.get('curve',[0,.18,0]),float)*[q,1,1]*z;put(f'{n} {i+1}',[[*(p-dr*z*.35),w],[*(p+dr*z*.3),w*.92],[*(p+dr*z*.7+cu*.4),w*.55],[*(p+dr*z+cu),w*.10]],d.get('colour','#e6dcc3'),on,d.get('tip'))
            elif d['type']=='spikes': # along the back of a chain
                l=next((x for x in L if x.name==on or x.d['name']==d['on']),None)
                if l is None: raise ValueError(f'spikes "{n}": no limb is called "{d["on"]}"')
                k=d['count'];a0,a1=d.get('from',0),d.get('to',1);up=nrm(A(d.get('up',[0,0,1]),float)*[q,1,1])
                for i in range(k):
                    u=(a0+(a1-a0)*(i+.5)/k)*l.len;p=A([np.interp(u,l.arc,l.C[:,x]) for x in range(5)]);T=nrm(A([np.interp(u,l.arc,l.T[:,x]) for x in range(3)]));n_=nrm(up-(up@T)*T);s=0.;
                    for _ in range(24): s+=max(1e-4,-float(field((p[:3]+n_*s)[None])[0]))*.9
                    z=d['size']*(.45+.55*math.sin(math.pi*(i+.7)/(k+.4)));back=T*(1 if d.get('lean','far')=='far' else -1)*z*d.get('leaning',.45);b0=p[:3]+n_*(s-.12*z);w=d.get('wide',.24)*z;fl=d.get('flat',1.)
                    v=[[*b0,w*fl,w],[*(b0+n_*z*.45+back*.2),w*.72*fl,w*.8],[*(b0+n_*z*.8+back*.6),w*.36*fl,w*.42],[*(b0+n_*z*1.05+back),w*.05,w*.06]];put(f'{n} {i+1}',v,d.get('colour','#4a4038'),None,d.get('tip'),bone=nearest_bone([l],p[:3])[1])
            elif d['type']=='membrane': # wing skin between chains, in the order given
                N=[next((x for x in L if x.name==y+(' L' if q>0 else ' R') or x.name==y),None) for y in d['between']]
                if None in N: raise ValueError(f'membrane "{n}": not all of {d["between"]} exist')
                nu,nw=26,12;V=[];kk=[];ww=[];F=[];uv=[]
                fr=[x if isinstance(x,list) else [x,1] for x in d.get('parts',[[0,1]]*len(N))]
                lead=next((x for x in L if x.name==str(d.get('lead'))+(' L' if q>0 else ' R')),None) # the arm that carries the skin: its front edge follows this limb
                def at(l,u):
                    u=u*l.len;p=A([np.interp(u,l.arc,l.C[:,x]) for x in range(5)]);b=nearest_bone([l],p[:3])[1].id
                    return p[:3]+(A([q*p[3]*.80,0,p[4]*.42]) if l.type=='spine' else 0),b
                for a in range(len(N)-1):
                    o0=len(V)
                    for i in range(nu+1):
                        s=i/nu;p0,b0=at(N[a],fr[a][0]+(fr[a][1]-fr[a][0])*s);p1,b1=at(N[a+1],fr[a+1][0]+(fr[a+1][1]-fr[a+1][0])*s)
                        for j in range(nw+1):
                            t=j/nw;m_=4*t*(1-t);sc=1-d.get('scallop',.16)*m_*s**2;q0,b0_=at(N[a],fr[a][0]+(fr[a][1]-fr[a][0])*s*sc);q1,b1_=at(N[a+1],fr[a+1][0]+(fr[a+1][1]-fr[a+1][0])*s*sc);x=q0*(1-t)+q1*t-A([0,0,1])*d.get('sag',.03)*m_*s*np.linalg.norm(q1-q0);k_,w_=[b0_,b1_,b0_],[1-t,t,0.]
                            if lead and N[a+1].type=='spine':
                                le,lb=at(lead,1-t);h=(1-s)**2;x=x+(le-(p0*(1-t)+p1*t))*h;k_,w_=[b0_,b1_,lb],[(1-t)*(1-h),t*(1-h),h]
                            V.append(x);kk.append(k_);ww.append(w_);uv.append([s*sc,(a+t)/(len(N)-1)])
                    F+=[[o0+i*(nw+1)+j,o0+i*(nw+1)+j+1,o0+(i+1)*(nw+1)+j+1,o0+(i+1)*(nw+1)+j] for i in range(nu) for j in range(nw)]
                V,uv=A(V),A(uv);v_=1+.18*S.noise(V,.05*size,3)+.1*S.noise(V,.015*size,5);edge=np.abs((uv[:,1]*(len(N)-1))%1-.5)*2;C=K.hexc(d.get('colour','#5a2b22'))*(v_*(.72+.4*(1-edge**3)))[:,None];ki=A(kk);wi=A(ww)
                o=mesh(n,V,F,uv=uv,col=np.clip(C,0,1));m=K.plain('Membrane',d.get('colour','#5a2b22'),.55,tip=True);bs=m.node_tree.nodes['Principled BSDF'];bs.inputs['Subsurface Weight'].default_value=.15;o.data.materials.append(m);bind(o,arm,ki,wi,B);O.append(o)
            else: raise ValueError(f'"{n}": there is no type "{d["type"]}". Use horn, eye, row, spikes or membrane')
    return O
def build(J,quality='final',tex=4096):
    t0=time.time();bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.world=bpy.data.worlds.new('w')
    L=S.limbs(J);M=S.mirrored(J.get('lumps',[]),S.Lump);B=R.skeleton(L);fine=300 if quality=='final' else 170;jl={l for l in L if l.type=='jaw'} # a jaw is a piece of its own, or the mouth could not open
    for l in L:
        if l.on in jl: jl.add(l)
    jn={l.name for l in jl}|{l.d['name'] for l in jl};Lb=[l for l in L if l not in jl];Mb=[m for m in M if m.on not in jn];v,q,h,loose=S.skin(J,Lb,Mb,fine);v=S.relax(v,q,4)
    if jl:
        v2,q2,_,_=S.skin(dict(J,finer=1),sorted(jl,key=lambda l:L.index(l)),[m for m in M if m.on in jn],70 if quality=='final' else 50);v2=S.relax(v2,q2,4);q=np.vstack([q,q2+len(v)]);v=np.vstack([v,v2])
    nv=S.normals(v,q);size=float(np.ptp(v,axis=0).max());F=lambda p:S.field(L,M,p)
    if loose>1: say(f'WARNING: the body is in {loose} separate pieces. A limb does not touch the limb it is on')
    thick=5.2*float(np.median(sorted([max(l.C[:,3:].max(1)) for l in L if l.type in('spine','head','neck','leg','arm','limb','tail')])[-3:]));thick=min(size,thick);C,info=K.paint(J,v,nv,L,thick);ad=bpy.data.armatures.new('Skeleton');arm=bpy.data.objects.new(J['name'],ad);bpy.context.scene.collection.objects.link(arm);bpy.context.view_layer.objects.active=arm;bpy.ops.object.mode_set(mode='EDIT')
    for b in B:
        e=ad.edit_bones.new(b.name);e.head=b.a;e.tail=b.b if np.linalg.norm(b.b-b.a)>1e-4 else b.a+[0,0,.01]
        if b.parent: e.parent=ad.edit_bones[b.parent.name]
    bpy.ops.object.mode_set(mode='OBJECT');o=mesh('Body',v,q,col=C);E=np.unique(np.sort(np.vstack([q[:,[0,1]],q[:,[1,2]],q[:,[2,3]],q[:,[3,0]]]),1),axis=0);W=R.weights(L,B,v)
    if jl: ids=[b.id for l in jl for b in l.bones];nj=len(v2);W[:-nj,ids]=0;W[-nj:,[i for i in range(len(B)) if i not in ids]]=0;W/=np.maximum(W.sum(1,keepdims=True),1e-9)
    W=R.smooth(W,E,6);k,w=R.top4(W);sk=J['skin'];mat=K.skinmat(sk.get('like','hide'),thick,sk.get('grain',1.),sk.get('shine'),sk.get('dirt',.35))
    bpy.context.view_layer.objects.active=o;o.select_set(True)
    if quality=='final':
        bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(angle_limit=math.radians(62),island_margin=.0015);bpy.ops.object.mode_set(mode='OBJECT');say(f'skin: {len(q)} faces, unwrapped after {time.time()-t0:.0f} s');K.bake(o,mat,tex);say(f'surface baked after {time.time()-t0:.0f} s')
    else: o.data.materials.append(mat)
    o.data.attributes  ;bind(o,arm,k,w,B);O=[o]+extras(J,L,M,arm,B,size,F)
    if J.get('fur'):
        fv,ff,uv,fc,fn,src=K.fur(v,q,nv,C,L,J['fur'] if quality=='final' else dict(J['fur'],tufts=int(J['fur'].get('tufts',42000)*.6)),info,thick);fo=mesh('Hair',fv,ff,uv=uv,col=fc,nor=fn);fo.data.materials.append(K.furmat());bind(fo,arm,k[src],w[src],B);O.append(fo)
    say(f'{J["name"]}: {len(B)-1} bones, {sum(len(x.data.polygons) for x in O)} faces, {size:.2f} m, {time.time()-t0:.0f} s');return L,M,B,arm,O,size
def animate(L,B,arm,want=None):
    rg=R.Rig(L,B);C=R.clips(rg,want);arm.animation_data_create();rest={b.name:arm.data.bones[b.name].matrix_local.copy() for b in B};info=[]
    for fr,inf in C:
        a=bpy.data.actions.new(inf['name']);a.use_fake_user=True;arm.animation_data.action=a;last={}
        fr_=fr+([fr[0]] if inf['loop'] else [])
        for f,(Rm,p) in enumerate(fr_):
            pose={}
            for b in B:
                T=Matrix.Translation(p[b.id].tolist())@Matrix(np.asarray(Rm[b.id]).tolist()).to_4x4()@Matrix.Translation((-b.a).tolist());pose[b.name]=T@rest[b.name]
            for b in B:
                pb=arm.pose.bones[b.name];pb.rotation_mode='QUATERNION';par=b.parent
                bm=(rest[par.name].inverted()@rest[b.name]).inverted()@(pose[par.name].inverted()@pose[b.name]) if par else rest[b.name].inverted()@pose[b.name];loc,qu,_=bm.decompose()
                if b.name in last and qu.dot(last[b.name])<0: qu.negate()
                last[b.name]=qu.copy();pb.rotation_quaternion=qu;pb.keyframe_insert('rotation_quaternion',frame=f)
                if b.parent is None or b.parent.parent is None: pb.location=loc;pb.keyframe_insert('location',frame=f)
        info.append(dict(inf,frames=len(fr_)-1))
    return info,rg
def play(arm,name):
    a=bpy.data.actions[name];arm.animation_data.action=a
    if hasattr(arm.animation_data,'action_slot') and a.slots: arm.animation_data.action_slot=a.slots[0]
# ---- pictures
def studio(size,centre):
    sc=bpy.context.scene;w=sc.world;w.use_nodes=True;n=w.node_tree;bg=n.nodes.get('Background') or n.nodes.new('ShaderNodeBackground');ow=n.nodes.get('World Output') or n.nodes.new('ShaderNodeOutputWorld');n.links.new(bg.outputs[0],ow.inputs[0]);t=n.nodes.new('ShaderNodeMix');t.data_type='RGBA';lp=n.nodes.new('ShaderNodeLightPath');n.links.new(lp.outputs[0],t.inputs[0]);t.inputs[6].default_value=(.23,.26,.30,1);t.inputs[7].default_value=(.085,.083,.082,1);n.links.new(t.outputs[2],bg.inputs[0]);bg.inputs[1].default_value=1.
    def area(p,e,s,c):
        l=bpy.data.lights.new('l','AREA');l.energy=e*size*size;l.size=s*size;l.color=c;o=bpy.data.objects.new('l',l);o.location=A(centre)+A(p)*size;o.rotation_euler=(-A(p)).tolist() and __import__('mathutils').Vector((-A(p)).tolist()).to_track_quat('-Z','Y').to_euler();sc.collection.objects.link(o)
    area([-1.1,-1.5,1.5],62,.7,(1,.95,.88));area([1.6,-.9,.7],20,1.2,(.82,.9,1));area([.9,1.6,1.3],58,.6,(1,.9,.78));area([-1.4,1.2,.9],30,.6,(.8,.9,1))
    v=A([[-9,-9,0],[9,-9,0],[9,9,0],[-9,9,0]],float)*size;f=mesh('Floor',v,A([[0,1,2,3]]));m=K.plain('floor','#6b655e',.9);n=K.N(m);r=n.math('DIVIDE',n('VectorMath',operation='LENGTH',i={0:n('TexCoord').outputs['Object']}).outputs['Value'],float(size));n.l.new(n.ramp(r,1.1,4.,1.,0.),n.n['Principled BSDF'].inputs['Alpha']);f.data.materials.append(m);return f
def frame(O): lo,hi=box(O);e=hi-lo;return max(float(max(e[0],e[1])),float(e[2])*1.36)
def camera(size,centre,az,el=8,dist=2.7,lens=70,aim=None):
    sc=bpy.context.scene;c=sc.camera
    if c is None: c=bpy.data.objects.new('cam',bpy.data.cameras.new('cam'));sc.collection.objects.link(c);sc.camera=c
    a,e=math.radians(az),math.radians(el);t=A(aim if aim is not None else centre,float);d=A([math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)])*dist*size;c.location=t+d;c.data.lens=lens;c.data.clip_start=.002*size;c.data.clip_end=60*size;c.rotation_euler=__import__('mathutils').Vector((-d).tolist()).to_track_quat('-Z','Y').to_euler();return c
def engine(samples,w,h,fast=False):
    sc=bpy.context.scene;sc.render.resolution_x,sc.render.resolution_y=w,h;sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.render.image_settings.file_format='JPEG';sc.render.image_settings.quality=92
    sc.render.engine='CYCLES';sc.cycles.samples=samples;sc.cycles.use_denoising=True;sc.cycles.transparent_max_bounces=24;p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='METAL';p.get_devices();[setattr(d,'use',d.type=='METAL') for d in p.devices];sc.cycles.device='GPU'
def shot(path): bpy.context.scene.render.filepath=path;bpy.ops.render.render(write_still=True)
def box(O):
    P=[]
    for o in O: x=np.empty(len(o.data.vertices)*3,np.float32);o.data.vertices.foreach_get('co',x);P.append(x.reshape(-1,3))
    P=np.vstack(P);return P.min(0),P.max(0)
def load(n):
    p=f'{WORK}/{n}/creature.json'
    try: return json.load(open(p))
    except json.JSONDecodeError as e: raise ValueError(f'{p} is not valid JSON: line {e.lineno}, {e.msg}')
def cmd_build(n,q='draft'):
    J=load(n);J['name']=n;d=f'{WORK}/{n}/shots';os.makedirs(d,exist_ok=True);L,M,B,arm,O,size=build(J,q);lo,hi=box(O);c=(lo+hi)/2;fl=studio(size,c);fl.location.z=min(lo[2],0);engine(48,900,700)
    head=next((l for l in L if l.type=='head'),None)
    V={'side':(90,5),'front':(0,6),'quarter':(38,14),'back':(205,16)}
    for k,(a,e) in V.items(): camera(frame(O),c,a,e,2.35);shot(f'{d}/{k}.jpg')
    if head: hc=head.C[:,:3].mean(0);r=max(head.len,.16*size);camera(r,hc,42,8,4.2);shot(f'{d}/face.jpg')
    os.system(f'cd "{d}" && magick montage side.jpg front.jpg quarter.jpg back.jpg {"face.jpg" if head else ""} -tile 3x -geometry 800x622+4+4 -background "#222" sheet.jpg');bpy.ops.wm.save_as_mainfile(filepath=f'{WORK}/{n}/{n}.blend',compress=True);say(f'pictures: creatures/work/{n}/shots/sheet.jpg')
def cmd_moves(n,*want):
    """a strip of pictures of each movement, quickly"""
    J=load(n);J['name']=n;d=f'{WORK}/{n}/moves';os.makedirs(d,exist_ok=True);L,M,B,arm,O,size=build(J,'draft');inf,rg=animate(L,B,arm,want or None);lo,hi=box(O);c=(lo+hi)/2;fl=studio(size,c);fl.location.z=rg.ground;engine(12,460,360);rows=[]
    for i in inf:
        play(arm,i['name'])
        for k in range(8): bpy.context.scene.frame_set(int(round(i['frames']*k/(8 if i['loop'] else 7))));camera(frame(O),c,62,9,2.9);shot(f'{d}/{i["name"]}{k}.jpg')
        os.system(f'cd "{d}" && magick montage {" ".join(i["name"]+str(k)+".jpg" for k in range(8))} -tile 4x -geometry +3+3 -background "#222" {i["name"]}.jpg && rm {i["name"]}[0-9].jpg');say(f'{i["name"]}: {i["seconds"]} s, {i["speed"]} m/s -> creatures/work/{n}/moves/{i["name"]}.jpg')
def cmd_final(n,tex='4096'):
    J=load(n);J['name']=n;L,M,B,arm,O,size=build(J,'final',int(tex));inf,rg=animate(L,B,arm);d=f'{OUT}/{n}';os.makedirs(d,exist_ok=True);bpy.ops.object.select_all(action='DESELECT');[o.select_set(True) for o in O+[arm]];bpy.context.scene.render.fps=30
    bpy.ops.export_scene.gltf(filepath=f'{d}/{n}.glb',export_format='GLB',use_selection=True,export_animations=True,export_animation_mode='ACTIONS',export_force_sampling=True,export_image_format='WEBP' if False else 'JPEG',export_jpeg_quality=88,export_vertex_color='MATERIAL',export_yup=True,export_def_bones=False,export_optimize_animation_size=True)
    json.dump(dict(name=J.get('title',n),size=size,ground=float(rg.ground),clips=inf,bones=len(B)-1),open(f'{d}/info.json','w'));play(arm,'idle');bpy.context.scene.frame_set(0);lo,hi=box(O);c=(lo+hi)/2;fl=studio(size,c);fl.location.z=rg.ground;engine(96,1500,1100);camera(frame(O),c,38,10,2.35);shot(f'{d}/{n}.jpg');bpy.ops.wm.save_as_mainfile(filepath=f'{d}/{n}.blend',compress=True);say(f'done: creatures/out/{n}/{n}.glb, {os.path.getsize(f"{d}/{n}.glb")/1e6:.1f} MB, moves: '+', '.join(i['name'] for i in inf))
if __name__=='__main__':
    a=sys.argv[sys.argv.index('--')+1:]
    try: globals()['cmd_'+a[0]](*a[1:])
    except Exception as e: traceback.print_exc();say('STOP:',e)
