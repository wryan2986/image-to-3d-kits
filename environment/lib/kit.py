# building kit: every stone, slate, plank and trim is real geometry with its own colour
import bpy,numpy as np,math
from mathutils import Vector
rng=np.random.default_rng(7)
def lin(h):
    c=np.array([int(h[i:i+2],16) for i in(1,3,5)])/255.;return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def norm(v): v=np.asarray(v,float);return v/(np.linalg.norm(v)+1e-12)
class Mesh:
    def __init__(s,name,mat,smooth=False): s.n,s.m,s.sm=name,mat,smooth;s.V=[];s.F=[];s.C=[];s.k=0
    def add(s,V,F,col):
        V=np.asarray(V,float);s.V.append(V);s.F+=[tuple(i+s.k for i in f) for f in F];s.C.append(np.tile(np.asarray(col,float),(len(V),1)) if np.ndim(col)==1 else col);s.k+=len(V)
    def make(s,mod=None):
        if not s.V: return None
        V=np.concatenate(s.V);C=np.concatenate(s.C);me=bpy.data.meshes.new(s.n);me.from_pydata(V.tolist(),[],s.F);a=me.color_attributes.new('Col','FLOAT_COLOR','POINT');a.data.foreach_set('color',np.c_[C,np.ones(len(C))].astype(np.float32).ravel())
        if s.sm: me.shade_smooth()
        me.materials.append(s.m);ob=bpy.data.objects.new(s.n,me);bpy.context.scene.collection.objects.link(ob);return ob
# --- a box with bevelled edges, in (u,v,w) between lo and hi
def _tpl():
    P=[];ix={}
    for x in(0,1):
        for y in(0,1):
            for z in(0,1):
                for a in range(3): ix[(x,y,z,a)]=len(P);P.append((x,y,z,a))
    F=[]
    for a in range(3):
        b,c=(a+1)%3,(a+2)%3
        for s in(0,1):
            q=[]
            for i,j in((0,0),(1,0),(1,1),(0,1)): k=[0]*3;k[a]=s;k[b]=i;k[c]=j;q.append(ix[(*k,a)])
            F.append(q if s else q[::-1])
        for i in(0,1):
            for j in(0,1):
                k0=[0]*3;k0[b]=i;k0[c]=j;k1=list(k0);k1[a]=1;q=[ix[(*k0,b)],ix[(*k1,b)],ix[(*k1,c)],ix[(*k0,c)]];F.append(q if (i+j)%2==0 else q[::-1])
    for x in(0,1):
        for y in(0,1):
            for z in(0,1): q=[ix[(x,y,z,a)] for a in range(3)];F.append(q if (x+y+z)%2 else q[::-1])
    return np.array(P),F
_P,_F=_tpl()
def box(lo,hi,b,jit=0.):
    lo,hi=np.asarray(lo,float),np.asarray(hi,float);b=min(b,.45*(hi-lo).min());c=_P[:,:3];V=np.where(c==0,lo,hi).astype(float);ins=np.where(c==0,b,-b)
    for a in range(3): m=_P[:,3]!=a;V[m,a]+=ins[m,a]
    if jit: J=rng.normal(size=(2,2,2,3))*jit;V+=J[c[:,0],c[:,1],c[:,2]]
    return V,_F
def frame(o,x,z):
    """rows: right, up, out"""
    x,z=norm(x),np.asarray(z,float);n=norm(np.cross(x,z));z=np.cross(n,x);o=np.asarray(o,float);return lambda p:o+p[:,[0]]*x+p[:,[1]]*z+p[:,[2]]*n
def wall(a,b):
    """vertical wall from plan point a to b, seen from outside with a on the left"""
    a,b=np.array([*a,0.]),np.array([*b,0.]);L=np.linalg.norm(b-a);x=(b-a)/L;n=np.array([x[1],-x[0],0]);return (lambda p:a+p[:,[0]]*x+p[:,[2]]*n+np.c_[np.zeros((len(p),2)),p[:,1]]),L
def cyl(c,rf,rr):
    """round tower: u runs along the ring at radius rr, v is height, w is out"""
    def f(p): t=p[:,0]/rr;r=rf(p[:,1])+p[:,2];return np.c_[c[0]+r*np.sin(t),c[1]-r*np.cos(t),p[:,1]]
    return f
def vary(c,r=.07,hue=.03): return np.clip(np.asarray(c)*(1+rng.normal()*r)*(1+rng.normal(size=3)*hue),0,1)
STONE=[lin(x) for x in('#D9C093','#D2B686','#DFC99F','#CBAE7C','#DABF92','#D5BA8A')]
SLATE=[lin(x) for x in('#45566C','#3C4E66','#4F6074','#485A6C','#586878','#3A4A5C')]
WOOD=[lin(x) for x in('#8A5428','#7A4620','#98612F','#6E3E1C')]
def pick(P): return vary(P[rng.integers(len(P))],.055,.02)
def masonry(M,f,L,z0,z1,h=.17,w=(.26,.44),closed=False,skip=None,out=.0,depth=.10,b=.009,gap=.006,clip=None):
    """courses of cut stone laid over a surface"""
    n=max(1,round((z1-z0)/h));h=(z1-z0)/n
    for j in range(n):
        us=[0.];off=rng.uniform(.3,.7)*w[0]
        while us[-1]<L: us.append(us[-1]+rng.uniform(*w)*(off if len(us)==1 and not closed else 1))
        us=np.array(us)*(L/us[-1]);a=z0+j*h
        for u0,u1 in zip(us[:-1],us[1:]):
            if u1-u0<.03: continue
            seg=[(u0,u1)]
            if clip:
                r=clip(u0,u1,a,a+h);seg=r if r is not None else seg
            for s0,s1 in seg:
                if s1-s0<.035 or(skip and skip((s0+s1)/2,a+h/2)): continue
                V,F=box((s0+gap/2,a+gap/2,-depth),(s1-gap/2,a+h-gap/2,out+rng.normal()*.0032),b,.0012);M.add(f(V),F,pick(STONE))
def slab(M,f,lo,hi,col,b=.02,jit=.002): V,F=box(lo,hi,b,jit);M.add(f(V),F,col)
ident=lambda p:p
def tube(M,P,r,col,sides=10,closed=False,flat=1.,up=(0,0,1)):
    P=np.asarray(P,float);n=len(P);r=np.broadcast_to(np.asarray(r,float),(n,));T=np.roll(P,-1,0)-np.roll(P,1,0) if closed else np.gradient(P,axis=0);T/=np.linalg.norm(T,axis=1)[:,None]+1e-12;U=np.tile(np.asarray(up,float),(n,1));A=np.cross(T,U);bad=np.linalg.norm(A,axis=1)<1e-3;A[bad]=np.cross(T[bad],[1.,.1,0]);A/=np.linalg.norm(A,axis=1)[:,None];B=np.cross(A,T);t=np.arange(sides)*2*math.pi/sides
    V=(P[:,None]+r[:,None,None]*(np.cos(t)[None,:,None]*A[:,None]+flat*np.sin(t)[None,:,None]*B[:,None])).reshape(-1,3);m=n if closed else n-1;F=[(i*sides+j,((i+1)%n)*sides+j,((i+1)%n)*sides+(j+1)%sides,i*sides+(j+1)%sides) for i in range(m) for j in range(sides)]
    if not closed: F+=[tuple(range(sides)),tuple(range((n-1)*sides,n*sides))[::-1]]
    M.add(V,F,col)
def lathe(M,o,prof,col,sides=28,f=None):
    n=len(prof);t=np.arange(sides)*2*math.pi/sides;V=np.array([[r*math.cos(a),r*math.sin(a),z] for r,z in prof for a in t]);V=(f(V) if f else V)+np.asarray(o,float);F=[(i*sides+j,i*sides+(j+1)%sides,(i+1)*sides+(j+1)%sides,(i+1)*sides+j) for i in range(n-1) for j in range(sides)]+[tuple(range(sides))[::-1],tuple(range((n-1)*sides,n*sides))];M.add(V,F,col)
def petal(M,f,P,W,d,col,k=9):
    """a puffed leaf along a centre line"""
    from numpy import interp
    P=np.asarray(P,float);s=np.linspace(0,1,len(P));u=np.linspace(0,1,26);Q=np.stack([catmull(P,u)[:,i] for i in(0,1)],1);w=np.interp(u,np.linspace(0,1,len(W)),W);T=np.gradient(Q,axis=0);T/=np.linalg.norm(T,axis=1)[:,None];N=np.c_[-T[:,1],T[:,0]];x=np.linspace(-1,1,k);V=[];F=[]
    for sd in(1,-1):
        for i in range(len(u)):
            for a in x: q=Q[i]+N[i]*w[i]*a;V.append((q[0],q[1],sd*d*math.sqrt(max(0,1-a*a))*min(1,w[i]/max(W)*1.6)))
    n=len(u)
    for sd in(0,1):
        o=sd*n*k
        for i in range(n-1):
            for j in range(k-1): q=(o+i*k+j,o+(i+1)*k+j,o+(i+1)*k+j+1,o+i*k+j+1);F.append(q if sd else q[::-1])
    M.add(f(np.array(V)),F,col)
def catmull(P,u):
    n=len(P);t=np.clip(u*(n-1),0,n-1-1e-9);i=t.astype(int);f=(t-i)[:,None];g=lambda k:P[np.clip(k,0,n-1)];a,b,c,d=g(i-1),g(i),g(i+1),g(i+2);return .5*((2*b)+(c-a)*f+(2*a-5*b+4*c-d)*f**2+(3*b-a-3*c+d)*f**3)
def fleur(M,f,s,col,d=.10):
    """fleur-de-lis, one unit tall about its middle, lying in the (right,up) plane"""
    g=lambda p:f(np.asarray(p)*s);petal(M,g,[(0,-.10),(0,.10),(0,.30),(0,.52)],[.05,.13,.12,.004],d,col)
    for q in(1,-1):
        petal(M,g,[(q*.05,-.10),(q*.13,.10),(q*.27,.24),(q*.41,.14),(q*.38,-.03),(q*.29,-.02)],[.05,.075,.095,.085,.055,.012],d*.8,col);petal(M,g,[(q*.04,-.10),(q*.07,-.24),(q*.17,-.36),(q*.24,-.30)],[.045,.05,.045,.008],d*.7,col)
    petal(M,g,[(0,-.10),(0,-.26),(0,-.46)],[.05,.07,.004],d*.8,col);petal(M,g,[(-.19,-.10),(0,-.10),(.19,-.10)],[.042,.048,.042],d*1.35,col)
def slates(M,f,U,V,w,h,inside=None,lift=.022,taper=None):
    """overlapping slates on a slope: u across, v down the slope"""
    n=int(math.ceil(V/h))
    for j in range(n):
        v=j*h;off=(j%2)*.5*w;m=int(U/w)+2
        for i in range(-1,m):
            u0=i*w+off+rng.normal()*.004;u1=(i+1)*w+off
            a,b=max(u0,0),min(u1,U)
            if b-a<.02: continue
            if inside and not inside((a+b)/2,v+h*.5): continue
            slate(M,f,a,b,v,h,lift)
def slate(M,f,a,b,v,h,lift):
    e=rng.uniform(.0,.018);V,F=box((a+.004,v-h*.25,-.012),(b-.004,v+h+e,.012),.006);t=np.clip((V[:,1]-v+h*.25)/(h*1.25),0,1);V[:,2]+=lift*t+rng.normal()*.0025;V[:,2]+=(V[:,0]-(a+b)/2)*rng.normal()*.03;M.add(f(V),F,pick(SLATE))
def cone(M,c,z0,z1,r,h=.125,w=.15,flare=.05):
    """round slated roof with a slight bell at the eaves"""
    L=math.hypot(z1-z0,r);n=int(round(L/h));h=L/n;R=lambda s:r*s+flare*np.clip((s-.75)/.25,0,1)**2
    for j in range(n):
        s=(j+1)/n;k=max(7,int(round(2*math.pi*R(s)/w)))
        for i in range(k):
            t=(i+.5*(j%2))*2*math.pi/k;dt=math.pi/k*.965;e=rng.uniform(0,.12)
            V,F=box((-1,j-.3,-.010),(1,j+1+e,.012),.006)
            jj=np.clip(V[:,1],0.02,n+.3);S=jj/n;rad=R(S);th=t+V[:,0]*dt;w_=V[:,2]+.024*np.clip(V[:,1]-j+.3,0,1.4);q=rad+w_*(z1-z0)/L;M.add(np.c_[c[0]+q*np.sin(th),c[1]-q*np.cos(th),z1-(z1-z0)*S+w_*r/L],F,pick(SLATE))
def ridge(M,a,b,r=.035,col=None,bead=.17):
    a,b=np.asarray(a,float),np.asarray(b,float);L=np.linalg.norm(b-a);n=max(2,int(L/bead))
    for i in range(n): p=a+(b-a)*(i+.04)/n;q=a+(b-a)*(i+.96)/n;tube(M,np.linspace(p,q,4),[r*.93,r,r,r*.93],col,10)
def finial(G,p,s,col):
    lathe(G,p,[(.10*s,-.03*s),(.125*s,.0),(.115*s,.05*s),(.07*s,.08*s),(.06*s,.12*s),(.10*s,.17*s),(.105*s,.21*s),(.06*s,.26*s),(.040*s,.33*s),(.055*s,.37*s),(.030*s,.41*s),(.002,.43*s)],col);q=np.array(p,float)+[0,0,.58*s]
    fleur(G,frame(q,(1,0,0),(0,0,1)),.40*s,col,.13)
def banner(C,G,f,w,h,blue,gold,tail=.22,fl=.42,fz=.52,wave=1.):
    """hanging cloth with a swallow tail, gold hem, pole and fleur. f: (right,up,out), top middle at 0"""
    nu,nv=22,46;U,W=np.meshgrid(np.linspace(-1,1,nu),np.linspace(0,1,nv));ph=rng.uniform(0,6)
    end=lambda a:h*(1-tail*(1-np.abs(np.abs(a)*1.0-1*0)))+0 # deepest at the outer corners
    z=lambda a,t:-t*(h-tail*h*(1-np.abs(a)))
    y=lambda a,t:.035+wave*(.045*np.sin(a*6.5+ph)*(.25+.75*t)+.012*np.sin(a*12+ph*2+t*2)*t**.6)+.03*t
    V=np.stack([U*w/2*(1-.03*W),z(U,W),y(U,W)],-1).reshape(-1,3);F=[(i*nu+j,(i+1)*nu+j,(i+1)*nu+j+1,i*nu+j+1) for i in range(nv-1) for j in range(nu-1)];C.add(f(V),F,blue)
    e=[(-1,t) for t in np.linspace(.0,1,24)]+[(a,1) for a in np.linspace(-1,1,25)[1:-1]]+[(1,t) for t in np.linspace(1,0,24)];e=np.array(e);P=np.stack([e[:,0]*w/2*(1-.03*e[:,1]),z(e[:,0],e[:,1]),y(e[:,0],e[:,1])],1);tube(G,f(P),.017,gold,8)
    fleur(G,(lambda p:f(p+np.array([0,-h*fz,float(y(0.,fz))+.036]))),w*fl*1.55,gold,.05);tube(G,f(np.array([[x,.02,.05] for x in np.linspace(-w*.62,w*.62,8)])),.026,gold,10)
    for x in(-w*.64,w*.64): ball(G,f(np.array([[x,.02,.05]]))[0],.048,gold)
def ball(M,c,r,col,n=14):
    k=n//2;lathe(M,c,[(max(.001,r*math.sin(math.pi*i/k)),-r*math.cos(math.pi*i/k)) for i in range(k+1)],col,n)
# --- materials
def nodes(name):
    m=bpy.data.materials.new(name);m.use_nodes=True;n=m.node_tree.nodes;return m,n,m.node_tree.links,n['Principled BSDF']
def surf(name,rough,metal=0,grain=18.,gstr=.25,bump=.25,moss=0.,dirt=.6,spec=.35,streak=None,sheen=0.,dist=.02,blots=1.):
    m,n,L,b=nodes(name);N=lambda t:n.new('ShaderNode'+t);co=N('TexCoord');at=N('Attribute');at.attribute_name='Col'
    def noise(sc,det=6,scale=None):
        q=N('TexNoise');q.inputs['Scale'].default_value=sc;q.inputs['Detail'].default_value=det;v=co.outputs['Object']
        if scale: mp=N('Mapping');mp.inputs['Scale'].default_value=scale;L.new(v,mp.inputs['Vector']);v=mp.outputs[0]
        L.new(v,q.inputs['Vector']);return q.outputs[0]
    def rng_(v,a,b_,c=0.,d=1.): q=N('MapRange');q.inputs[1].default_value=a;q.inputs[2].default_value=b_;q.inputs[3].default_value=c;q.inputs[4].default_value=d;L.new(v,q.inputs[0]);return q.outputs[0]
    def mix(f,a,c,mode='MIX'):
        q=N('Mix');q.data_type='RGBA';q.blend_type=mode
        if isinstance(f,(int,float)): q.inputs[0].default_value=f
        else: L.new(f,q.inputs[0])
        for i,v in((6,a),(7,c)):
            if isinstance(v,tuple): q.inputs[i].default_value=v
            else: L.new(v,q.inputs[i])
        return q.outputs[2]
    def math_(op,a,c):
        q=N('Math');q.operation=op
        for i,v in((0,a),(1,c)):
            if isinstance(v,(int,float)): q.inputs[i].default_value=v
            else: L.new(v,q.inputs[i])
        return q.outputs[0]
    g=noise(grain,8,streak);col=mix(gstr,at.outputs['Color'],rng_(g,.25,.75),'OVERLAY');blot=rng_(noise(2.3,4),.35,.7,1-.2*blots,1+.1*blots);cb=N('CombineColor');[L.new(blot,cb.inputs[i]) for i in range(3)];col=mix(1.,col,cb.outputs[0],'MULTIPLY')
    if dirt:
        ao=N('AmbientOcclusion');ao.inputs['Distance'].default_value=.10;ao.samples=6;col=mix(math_('MULTIPLY',rng_(ao.outputs['AO'],.25,.95,1,0),dirt),col,mix(.72,col,(.030,.016,.006,1)))
    if moss:
        sx=N('SeparateXYZ');L.new(co.outputs['Object'],sx.inputs[0]);low=rng_(sx.outputs[2],.0,1.6,.17,0.) if name.startswith('Stone') else rng_(noise(.9,2),.45,.62,-.10,.14)
        k=rng_(math_('ADD',noise(2.6,9),math_('MULTIPLY',low,moss)),.60,.72);mc=mix(noise(26,4),(.085,.095,.012,1),(.30,.26,.035,1));col=mix(math_('MULTIPLY',k,.80),col,mc)
    L.new(col,b.inputs['Base Color']);b.inputs['Metallic'].default_value=metal;b.inputs['Specular IOR Level'].default_value=spec;L.new(rng_(g,.3,.7,rough-.08,min(1,rough+.12)),b.inputs['Roughness'])
    if sheen: b.inputs['Sheen Weight'].default_value=sheen
    bu=N('Bump');bu.inputs['Strength'].default_value=bump;bu.inputs['Distance'].default_value=dist;L.new(g,bu.inputs['Height']);L.new(bu.outputs[0],b.inputs['Normal']);return m
