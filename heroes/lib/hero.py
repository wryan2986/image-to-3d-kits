# assembles one hero.  blender -b --python hero.py -- <hero> [bake] [N 4096] [match] shots...
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy,numpy as np,math,json,time;T0=time.time()
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import ref,facefit,skin2,styles,strands,hair
from base import mesh,read_obj
from skin2 import R,smooth
A=sys.argv[sys.argv.index('--')+1:];h=A[0];OUT=f'{R}out/{h}/';os.makedirs(OUT,exist_ok=True)
opt=lambda k,d:type(d)(A[A.index(k)+1]) if k in A else d
z=np.load(f'{R}out/{h}_face.npz');_,vt,f=read_obj();o=z['o'];I={k:float(z[k]) for k in z.files if k not in('o','cam')};C=facefit.Cam(0,0,1,0,0);C.cx,C.cy,C.f,C.ez,C.yf=[float(x) for x in z['cam']];ez,H,s=I['ez'],I['H'],I['s'];MAN=h in facefit.MEN;import people;LK=people.like(h)
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
bodyv=np.array(sorted({i for g,a,_ in f if g=='body' for i in a}))
if LK=='ansel': # no hair to cover them: ease the dent at the temples
    e_=np.array(sorted({(a[k],a[(k+1)%len(a)]) for g,a,_ in f if g=='body' for k in range(len(a))}|{(a[(k+1)%len(a)],a[k]) for g,a,_ in f if g=='body' for k in range(len(a))}));ct_=np.maximum(np.bincount(e_[:,0],minlength=len(o)),1)[:,None]
    w_=(smooth(.050,.062,np.abs(o[:,0]))*smooth(ez-.040,ez-.015,o[:,2])*smooth(ez+.085,ez+.060,o[:,2])*smooth(C.yf+.105,C.yf+.085,o[:,1]))[:,None];w_[np.setdiff1d(np.arange(len(o)),bodyv)]=0;print('TEMPLE',int((w_>.1).sum()))
    for _ in range(25): o=o+.6*w_*(np.stack([np.bincount(e_[:,0],weights=o[e_[:,1],c],minlength=len(o)) for c in range(3)],1)/ct_-o)
TREE=BVHTree.FromPolygons([tuple(x) for x in o],[a for g,a,_ in f if g=='body'])
def frontal(x,zz,back=False):
    r=TREE.ray_cast(Vector((x,1.5 if back else -1.5,zz)),Vector((0,-1 if back else 1,0)));return r[0].y if r[0] else 0.
def image(p,nc=False):
    i=bpy.data.images.load(p,check_existing=False)
    if nc: i.colorspace_settings.name='Non-Color'
    return i
relp=f'{R}out/{h}_rel.npz';rel=dict(np.load(relp)) if os.path.exists(relp) and 'fresh' not in A else dict(rel=np.tile(np.array([1.,.93,.85],np.float32),(384,256,1)),tone=np.array([1.,.93,.85]),eye=np.array(1.))
def relmap():
    F=ref.sheet(h,1) if h!='ysolde' else np.zeros((1100,1100,3));yy,xx=np.meshgrid(np.linspace(0,383,F.shape[0]),np.linspace(0,255,F.shape[1]),indexing='ij');return dict(rel=skin2.sample(rel['rel'],xx,yy).astype(np.float32),tone=rel['tone'])
SK,HT,EY=f'{R}out/{h}_skin.png',f'{R}out/{h}_height.exr',f'{R}out/{h}_eye.png'
def bake(N): skin2.bake(h,o,vt,f,C,I,N,rel=relmap());print('BAKE',N,round(time.time()-T0))
if 'bake' in A or not os.path.exists(SK): bake(opt('N',2048))
_,rect=skin2.eyetex(h,C,float(rel['eye']))
def skinmat():
    m=bpy.data.materials.new('Skin');m.use_nodes=True;n=m.node_tree.nodes;L=m.node_tree.links;b=n['Principled BSDF'];i=n.new('ShaderNodeTexImage');i.image=image(SK);L.new(i.outputs[0],b.inputs['Base Color']);b.inputs['Roughness'].default_value=.50;b.inputs['Specular IOR Level'].default_value=.42;b.inputs['Roughness'].default_value=.72 if LK=='ansel' else .50;b.inputs['Specular IOR Level'].default_value=.12 if LK=='ansel' else .42;b.inputs['Subsurface Weight'].default_value=.16;b.inputs['Subsurface Radius'].default_value=(1,.35,.2);b.inputs['Subsurface Scale'].default_value=.006
    k=n.new('ShaderNodeTexImage');k.image=image(HT,True);u=n.new('ShaderNodeBump');u.inputs['Distance'].default_value=.010;u.inputs['Strength'].default_value=.8;L.new(k.outputs[0],u.inputs['Height']);L.new(u.outputs[0],b.inputs['Normal'])
    # broken-up sheen: drier cheeks, oilier nose and brow
    q=n.new('ShaderNodeTexNoise');q.inputs['Scale'].default_value=38;q.inputs['Detail'].default_value=6;g=n.new('ShaderNodeTexCoord');L.new(g.outputs['Object'],q.inputs['Vector']);e=n.new('ShaderNodeMapRange');e.inputs[1].default_value=.35;e.inputs[2].default_value=.65;e.inputs[3].default_value=.42;e.inputs[4].default_value=.60;
    if LK=='ansel': e.inputs[3].default_value=.74;e.inputs[4].default_value=.88
    L.new(q.outputs[0],e.inputs[0]);L.new(e.outputs[0],b.inputs['Roughness']);return m
def eyemat():
    m=bpy.data.materials.new('Eye');m.use_nodes=True;n=m.node_tree.nodes;L=m.node_tree.links;b=n['Principled BSDF'];i=n.new('ShaderNodeTexImage');i.image=image(EY);i.extension='EXTEND';L.new(i.outputs[0],b.inputs['Base Color']);b.inputs['Roughness'].default_value=.25;b.inputs['Specular IOR Level'].default_value=0;b.inputs['Coat Weight'].default_value=.35;b.inputs['Coat Roughness'].default_value=.02;return m
import importlib,outfit
WANT=outfit.POSE.get(h) if 'rest' not in A else None;SHOW=opt('pose','')
if SHOW: import garments;WANT=garments.SHOW[SHOW]
from bodyfit import joints;PJ0=joints(o,f);FLOOR=0.
if WANT: import pose2;op,PJ,MOVE=pose2.pose(o,f,WANT)
else: op,PJ,MOVE=o,None,None
body=mesh('Body',op,vt,f,['body'],2);body.data.materials.append(skinmat());eyes=mesh('Eyes',op,vt,f,['helper-l-eye','helper-r-eye'],2);eyes.data.materials.append(eyemat())
uv=eyes.data.uv_layers[0].data;at=np.empty(len(eyes.data.vertices),np.int32);eyes.data.attributes['src'].data.foreach_get('value',at);Q=C.to(o[at])
for l in eyes.data.loops: x_,y_=Q[l.vertex_index];uv[l.index].uv=((x_-rect[0])/(rect[2]-rect[0]),1-(y_-rect[1])/(rect[3]-rect[1]))
# hair
strands.rng.seed(11);hm=styles.material(.38 if not MAN else .42)
if 'bald' not in A:
    if LK!='ansel':
        Hd,SS,inf=styles.men(h,o,f,ez,C) if MAN else styles.women(h,o,f,ez)
        for sd,a,b in inf.get('braids',[]):
            P,_=Hd.path([(sd*a[0],a[1]),(sd*b[0],b[1])],[.010,.014] if LK=='ysolde' else [.002,.010],3);zs=PJ_z=o[bodyv][:,2]
            if LK=='ysolde': xs=[(.086,1.0),(.100,.0),(.104,.0),(.104,.0),(.100,0)];tops=[.02,-.05,-.10,-.17,-.25]
            zc=I['ez']-.225*H/1.67 if False else None
            sh=[o[bodyv][(np.abs(o[bodyv][:,0]-sd*.085)<.012)][:,2].max()];x1=sd*(.088 if LK!='ysolde' else .092);zt=sh[0];K_=[];ln=dict(maud=.30,kestrel=.17,ysolde=.36)[LK]
            K_.append([x1*.98,frontal(x1,zt-.012)+.035,zt+.022])
            for d in(.03,.075,.125,.18,.24,.30,.36):
                if d<=ln+.001: xx=x1*(1+.9*min(d,.12));K_.append([xx,min(frontal(xx+q,zt-d)for q in(-.012,0,.012))-.018-outfit.THICK.get(h,.006),zt-d])
            if LK=='ysolde': strands.braid(SS,np.r_[P[:2],K_],(0,-1,.1),.0125,.0125,6.4)
            else: strands.braid(SS,np.r_[P[:2],K_],(sd*.25,-1,.1),*((.019,.0185,4.7) if LK=='maud' else (.0165,.0165,3.6)),k0=.52,m=900)
            if LK!='ysolde': # the loose tail below the tie
                e_=np.array(K_[-1]);d_=e_-np.array(K_[-2]);d_/=np.linalg.norm(d_)
                for q in range(9): v_=np.array([strands.rng.normal(0,.009),-abs(strands.rng.normal(0,.004)),0]);PP=np.array([e_-d_*.03,e_+d_*.012,e_+d_*.05+v_,e_+d_*.095+v_*1.3,e_+d_*(.125+.02*strands.rng.rand())+v_*.6]);strands.lock(SS,hair.resample(PP,30),np.array([0,-1,.1]),.0075,130,.5+strands.rng.normal(0,.1),.004,1.6,.8,.08,.0011,rootw=.8,short=.4)
                TIE=(e_-d_*.004,d_)
            BR=np.array(K_[-1]);outfit.BRAID=(sd,np.array(K_),P)
        for sd in inf.get('over',[]): # thick braids from behind the ears, over the shoulders to the front
            g=styles.GATHER;P,_=Hd.path([(sd*g[0],g[1]+9),(sd*(g[0]-3),g[1]-3)],[.012,.013],3);thk=.016+outfit.THICK.get(h,.006)+outfit.TOP.get(h,0.);up=lambda x,y:(lambda r:r[0].z if r[0] else 0.)(TREE.ray_cast(Vector((x,y,P[-1][2]+.03)),Vector((0,0,-1))))
            yb,yf_=P[-1][1],None;x0=abs(P[-1][0]);W=[]
            ys=np.linspace(yb-.006,frontal(sd*.092,up(sd*.092,yb-.05)-.02),7)
            for k,y in enumerate(ys): x=np.interp(k,[0,2,6],[x0,.082,.092]);W.append([sd*x,y,up(sd*x,y)+thk])
            zt=W[-1][2]-thk;W=np.array(W);W[0,2]=max(W[0,2],P[-1][2]-.045)
            for d in(.035,.08,.13,.19,.25,.31): x=.092*(1+.9*min(d,.10));W=np.r_[W,[[sd*x,min(frontal(sd*x+q,zt-d) for q in(-.014,0,.014))-thk,zt-d]]]
            W=np.r_[P[:2],W];Q=hair.resample(W,60)
            for _ in range(10): Q[1:-1]=.25*Q[:-2]+.5*Q[1:-1]+.25*Q[2:]
            tn=np.gradient(Q,axis=0);out=np.array([sd*.35,-.75,.45]);strands.braid(SS,Q,out,.0155,.0155,7.2,m=900)
    else: styles.palette(h);SS=strands.Strands()
    styles.painted(h,o,f,C,I,SS)
    if MAN: styles.palette(h)
    hairob=SS.build('Hair',hm);hair.lashes(o,f,hair.material()) if not MAN else None
else: hairob=None
sc['hero']=h;gear=[]
from bodyfit import wsum as _w,ARM as _A;armv=_w(len(o),_A)
if 'TIE' in globals():
    tm=stage_m=None
    import stage;tm=stage.m_('Tie',(.060,.030,.017),.6,0,120,.6,.3);t_=np.linspace(0,2*np.pi*4,90);d_=TIE[1];a_=np.cross(d_,[0,-1,0]);a_/=np.linalg.norm(a_);b_=np.cross(d_,a_);import bpy as _b
    cu=_b.data.curves.new('Tie','CURVE');cu.dimensions='3D';cu.bevel_depth=.0024;sp=cu.splines.new('POLY');sp.points.add(89)
    for i_,q in enumerate(t_): p_=TIE[0]+d_*(-.009+.018*i_/89)+.0135*(a_*np.cos(q)+b_*np.sin(q));sp.points[i_].co=(*p_,1)
    cu.materials.append(tm);ob_=_b.data.objects.new('Tie',cu);sc.collection.objects.link(ob_)
if 'bare' in A: # head checks: always with a plain top
    import stage;V_=o.copy();B_=set(int(i) for i in bodyv);from bodyfit import wsum,ARM
    aw_=wsum(len(o),ARM);k_=(o[:,2]>.44*H)&(o[:,2]<ez-(.24 if not MAN else .22)*H/1.7)&(aw_<.45);fc=[a for g,a,_ in f if g=='body' and all(k_[i] for i in a)];N_=np.zeros_like(o)
    for a in fc:
        n_=np.cross(o[a[2]]-o[a[0]],o[a[-1]]-o[a[1]]);
        for i in a: N_[i]+=n_
    N_/=np.linalg.norm(N_,axis=1)[:,None]+1e-12;V_=o+N_*.007;u_=sorted({i for a in fc for i in a});m_={i:n for n,i in enumerate(u_)};me_=bpy.data.meshes.new('Top');me_.from_pydata([tuple(V_[i]) for i in u_],[],[tuple(m_[i] for i in a) for a in fc]);me_.shade_smooth();me_.materials.append(stage.m_('TopM',(.30,.26,.21),.8,0,200,.8,.2));ob_=bpy.data.objects.new('Top',me_);sc.collection.objects.link(ob_);q_=ob_.modifiers.new('t','SOLIDIFY');q_.thickness=.003;ob_.modifiers.new('s','SUBSURF').render_levels=1
if 'bare' not in A: gear=outfit.build(globals())
if globals().get('HIDDEN'):
    import bmesh
    k_=np.zeros(len(o),bool)
    for q_ in HIDDEN: k_|=q_(o)
    bm=bmesh.new();bm.from_mesh(body.data);bm.verts.ensure_lookup_table();a_=np.empty(len(body.data.vertices),np.int32);body.data.attributes['src'].data.foreach_get('value',a_);kv=k_[a_];dl=[q for q in bm.faces if all(kv[v.index] for v in q.verts)];bmesh.ops.delete(bm,geom=dl,context='FACES');bm.to_mesh(body.data);bm.free();print('SKIN HIDDEN',len(dl))
print('BUILT',h,round(time.time()-T0))
import stage;stage.setup(globals());stage.run(globals(),A)
print('DONE',h,round(time.time()-T0))
