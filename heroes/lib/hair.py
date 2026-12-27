import bpy,numpy as np,math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
rng=np.random.RandomState(7)
def smooth(a,b,x): t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def resample(P,n):
    P=np.asarray(P,float)
    # Catmull-Rom through the control points, then even spacing
    Q=np.r_[2*P[:1]-P[1:2],P,2*P[-1:]-P[-2:-1]];out=[]
    for i in range(len(P)-1):
        t=np.linspace(0,1,12,endpoint=False)[:,None];a,b,c,d=Q[i:i+4]
        out.append(.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t**2+(-a+3*b-3*c+d)*t**3))
    out=np.concatenate(out+[P[-1:]]);s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(out,axis=0),axis=1))];u=np.linspace(0,s[-1],n)
    return np.stack([np.interp(u,s,out[:,k]) for k in range(3)],1)
class Tubes:
    def __init__(s): s.v=[];s.f=[];s.c=[];s.uv=[];s.n=0
    def add(s,P,R,col,up=None,flat=1.,sides=6,tip=.12):
        """P path, R radius (scalar or per point), up: outward direction(s) the flattened side faces"""
        P=np.asarray(P);n=len(P);T=np.gradient(P,axis=0);T/=np.linalg.norm(T,axis=1)[:,None]+1e-12
        U=np.tile([0,-1.,.2],(n,1)) if up is None else np.broadcast_to(up,(n,3)).astype(float).copy()
        U=U-(U*T).sum(1)[:,None]*T;U/=np.linalg.norm(U,axis=1)[:,None]+1e-12;B=np.cross(T,U)
        R=np.broadcast_to(R,(n,)).astype(float);a=np.arange(sides)/sides*2*np.pi
        ring=P[:,None]+(np.cos(a)[None,:,None]*B[:,None]+np.sin(a)[None,:,None]*U[:,None]*flat)*R[:,None,None]
        s.v.append(ring.reshape(-1,3));i=np.arange(n-1)[:,None]*sides+np.arange(sides)[None]+s.n;j=np.arange(n-1)[:,None]*sides+(np.arange(sides)[None]+1)%sides+s.n
        s.f.append(np.stack([i,j,j+sides,i+sides],-1).reshape(-1,4));c=np.broadcast_to(col,(n,3));s.c.append(np.repeat(c,sides,0))
        s.uv.append(np.stack([np.tile(np.arange(sides)/sides,n),np.repeat(np.arange(n)/n,sides)],1));s.n+=n*sides
    def build(s,name,mat):
        v=np.concatenate(s.v);f=np.concatenate(s.f);c=np.concatenate(s.c)
        me=bpy.data.meshes.new(name);me.vertices.add(len(v));me.vertices.foreach_set('co',v.ravel());me.loops.add(f.size);me.loops.foreach_set('vertex_index',f.ravel().astype(np.int32))
        me.polygons.add(len(f));me.polygons.foreach_set('loop_start',np.arange(0,f.size,4,dtype=np.int32));me.update(calc_edges=True)
        at=me.color_attributes.new('Col','FLOAT_COLOR','POINT');at.data.foreach_set('color',np.c_[c,np.ones(len(c))].ravel().astype(np.float32));me.shade_smooth();me.materials.append(mat)
        ob=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(ob);print(name,len(f),'quads');return ob
DARK=np.array([.095,.030,.004]);MID=np.array([.40,.150,.018]);LIGHT=np.array([.88,.44,.080])
def colour(k): # 0 dark .. 1 light, linear
    k=np.clip(np.asarray(k,float),0,1)[...,None];return np.where(k<.5,DARK+(MID-DARK)*k*2,MID+(LIGHT-MID)*(k*2-1))
def material():
    m=bpy.data.materials.new('Hair');m.use_nodes=True;n=m.node_tree.nodes;L=m.node_tree.links;p=n['Principled BSDF'];a=n.new('ShaderNodeVertexColor');a.layer_name='Col'
    L.new(a.outputs[0],p.inputs['Base Color']);p.inputs['Roughness'].default_value=.52;p.inputs['Specular IOR Level'].default_value=.36;return m
class Head:
    def __init__(s,o,f,ez):
        q=[a for g,a,_ in f if g=='body'];s.bvh=BVHTree.FromPolygons([tuple(x) for x in o],q);v=o[:13380];h=v[(v[:,2]>ez-.02)&(np.abs(v[:,0])<.09)]
        s.C=np.array([0,(h[:,1].min()+h[:,1].max())/2+.004,ez+.022]);s.ez=ez;s.top=v[:,2].max();print('HEAD',s.C,h[:,1].min(),h[:,1].max(),s.top)
    def r(s,d): # surface radius along unit direction from the head centre
        hit=s.bvh.ray_cast(Vector(s.C+d*.3),Vector(-d));return np.linalg.norm(np.array(hit[0])-s.C) if hit[0] else .09
    def d(s,az,el): # az 0 = face, 90 = her left (+x); el up
        a,e=math.radians(az),math.radians(el);return np.array([math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)])
    def path(s,keys,lift,n=14):
        """keys: (az,el) stations; lift: metres above the skin per station"""
        D=resample([s.d(*k) for k in keys],n);D/=np.linalg.norm(D,axis=1)[:,None];l=np.interp(np.linspace(0,1,n),np.linspace(0,1,len(lift)),lift)
        r=np.array([s.r(d) for d in D]);r=np.convolve(np.pad(r,2,mode='edge'),[.1,.2,.4,.2,.1],'valid');return s.C+D*(r+l)[:,None],D
def lock(T,P,U,R,k,subs=5,fine=5,wave=.0,flat=.55,seed=0):
    """one lock: a few overlapping rounded clumps with fine strands on top"""
    n=len(P);t=np.linspace(0,1,n);prof=np.interp(t,[0,.12,.55,.85,1],[.55,.95,1,.62,.03]);Tn=np.gradient(P,axis=0);Tn/=np.linalg.norm(Tn,axis=1)[:,None]+1e-9;B=np.cross(Tn,U)
    ph=rng.rand()*6.28
    P=P+B*(np.sin(t*9+ph)*wave*np.minimum(1,t*1.6))[:,None]+U*(np.sin(t*8+ph*1.7)*wave*.55*np.minimum(1,t*1.6))[:,None]
    for i in range(subs):
        a=(i+.5)/subs*2-1;o=a*R*.85;h=(1-a*a)*R*.35;tw=np.sin(t*5+ph+i)*R*.12
        T.add(P+B*(o*prof+tw)[:,None]+U*(h*prof)[:,None],R*.36*prof*rng.uniform(.8,1.2),colour(k-.07+rng.normal(0,.11)+.16*np.sin(t*7+ph)-.24*(1-smooth(0,.18,t))-.22*np.abs((i+.5)/subs*2-1)),U,flat,6)
    for i in range(fine):
        a=rng.uniform(-1,1);o=a*R*1.05;h=(1-a*a)*R*.42+R*.22
        T.add(P+B*(o*prof+np.sin(t*rng.uniform(4,9)+rng.rand()*6)*R*.16)[:,None]+U*(h*prof)[:,None],.00030*np.interp(t,[0,.8,1],[1,1,.2]),colour(k+.03+rng.uniform(-.08,.38)+.20*np.sin(t*7+ph)),U,1,3)
def braid(T,path,out,A,R,turns,k0=.55):
    """three strands woven along a path; out: direction it faces"""
    n=int(turns*16);P=resample(path,n);Tn=np.gradient(P,axis=0);Tn/=np.linalg.norm(Tn,axis=1)[:,None];U=np.broadcast_to(np.asarray(out,float),(n,3));U=U-(U*Tn).sum(1)[:,None]*Tn;U/=np.linalg.norm(U,axis=1)[:,None];B=np.cross(Tn,U)
    t=np.linspace(0,1,n);w=np.interp(t,[0,.10,.8,1],[.35,1,.86,.62])
    for s in range(3):
        a=t*turns*2*np.pi/1.5+s*2*np.pi/3;C=P+B*(A*w*np.sin(a))[:,None]+U*(A*.52*w*np.sin(2*a))[:,None]
        X=np.gradient(C,axis=0);X/=np.linalg.norm(X,axis=1)[:,None];V=U-(U*X).sum(1)[:,None]*X;V/=np.linalg.norm(V,axis=1)[:,None];Q=np.cross(X,V)
        face=.5+.5*np.sin(2*a)
        T.add(C,R*w*.86,colour(k0-.20+.16*face),V,.72,8)
        for i in range(46):
            th=(i+.5)/46*np.pi*1.25-.125*np.pi;rr=R*w*.92;j=rng.normal(0,.045)
            T.add(C+Q*(np.cos(th)*rr)[:,None]+V*(np.sin(th)*rr*.76)[:,None],R*w*.055*rng.uniform(.8,1.25),colour(k0+1.5*j-.16+.46*face*np.sin(th).clip(0)+.08*np.sin(a*2+i)),V,.8,4)
def build(o,f,ez):
    H=Head(o,f,ez);T=Tubes();m=material()
    # scalp under-layer: closes every gap
    for side in(1,-1):
        for layer,(cnt,lf) in enumerate(((28,.002),(26,.007),(24,.012))):
            for i in range(cnt):
                u=(i+rng.uniform(.2,.8))/cnt          # 0 front hairline .. 1 crown back
                el0=np.interp(u,[0,.35,.7,1],[22,60,86,97]);  # along the parting, over the top
                root=(side*(.8 if u<.6 else 5),el0) if el0<=88 else (side*(180-4),180-el0)
                # sweep: out over the temple, above the ear, back down to the braid's root
                a1=np.interp(u,[0,.12,.4,1],[26,34,60,118]);e1=np.interp(u,[0,.12,.4,1],[17,24,46,56])
                a2=np.interp(u,[0,.12,.4,1],[47,58,88,136]);e2=np.interp(u,[0,.12,.4,1],[-1,4,16,20])
                a3=np.interp(u,[0,.12,.4,1],[84,91,108,136]);e3=np.interp(u,[0,.12,.4,1],[-20,-20,-20,-22])
                j=lambda s:rng.normal(0,s)
                P,D=H.path([root,(side*(a1+j(2.5)),e1+j(2)),(side*(a2+j(2.5)),e2+j(2.5)),(side*(a3+j(2)),e3+j(2)),(side*(106+j(1.5)),-36+j(1.5))],
                           [.002,lf+.008+.004*rng.rand(),lf+.010+.006*rng.rand(),lf+.007+.004*rng.rand(),.006],24)
                lock(T,P,D,rng.uniform(.0085,.0125),rng.uniform(.34,.84)-.14*(2-layer),6,26 if layer==2 else 9,.013)
        # loose hair at the back, falling between the shoulder blades
        for i in range(26):
            az=side*np.interp(i+rng.rand(),[0,26],[104,180]);z=rng.uniform(.17,.27);lf=.006+.010*(i%3)/2
            P,D=H.path([(az*.985,rng.uniform(48,72)),(az,30),(az,4),(az+j(2)*0,-22)],[.004,lf+.012,lf+.014,lf+.016],12)
            e=P[-1];x=e[0];tail=[e+np.array([x*.04,.004,-.05]),np.array([x*1.35+rng.normal(0,.010),.062+.018*(i%3)/2+.012,e[2]-.12]),np.array([x*1.62+rng.normal(0,.016),.088+.018*(i%3)/2,e[2]-z])]
            PP=resample(np.r_[P[::2],[*tail]],26);
            for _ in range(5): PP[1:-1]=.25*PP[:-2]+.5*PP[1:-1]+.25*PP[2:]
            U=PP-np.c_[np.zeros(26),np.full(26,-.03),np.minimum(PP[:,2],H.C[2])];U/=np.linalg.norm(U,axis=1)[:,None]
            lock(T,PP,U,rng.uniform(.011,.015),rng.uniform(.30,.58),7,24,.026)
        # wisps framing the face
        for i in range(5):
            P,D=H.path([(side*(3+i*2),27-i),(side*(24+2*i),25),(side*(46+2*i),12),(side*(58+2*i),-8),(side*(63+i*2),-30-3*i)],[.003,.012,.013,.009,.008+.002*i],18)
            for q in range(3): T.add(P+rng.normal(0,.0012,3)+D*(np.sin(np.linspace(0,5+q,18))*.0012)[:,None],np.interp(np.linspace(0,1,18),[0,.5,1],[.0011,.0016,.0002]),colour(.62+.1*q),D,.6,5)
        # long loose strands that wave down past the temples and cheeks
        for i in range(5):
            P,D=H.path([(side*(4+i*2),21-i*.6),(side*(24+1.6*i),16+j(1)),(side*(43+1.6*i),3+j(2)),(side*(62+2.2*i),-19+j(2)),(side*(78+2*i),-40-2*i)],[.004,.016,.024,.018,.013+.002*rng.rand()],26)
            t=np.linspace(0,1,26);P=P+D*(np.sin(t*11+i)*.0035*t)[:,None]+np.array([side,0,0])*(np.sin(t*9+i*2)*.004*t)[:,None]
            lock(T,P,D,rng.uniform(.003,.006),rng.uniform(.5,.75),4,3,.007)
        # soft new hair along the hairline
        for i in range(70):
            a=rng.uniform(1,30);e0=np.interp(a,[0,10,22,30],[21.5,20.5,15,8]);P,D=H.path([(side*a,e0),(side*(a+9),e0+5),(side*(a+20),e0+3)],[.0005,.004,.007],8);T.add(P,.00035*np.linspace(1,.3,8),colour(rng.uniform(.2,.6)),D,1,3)
    return H,T,m
def braid_paths(H,chest):
    """chest: list of (x,y,z) the left braid passes through in front of the armour"""
    out=[]
    for s in(1,-1):
        P,_=H.path([(s*106,-34),(s*106,-48)],[.006,.010],3);out.append(np.r_[P[:2],np.array(chest)*[s,1,1]])
    return out
def lashes(o,f,mat):
    T=Tubes()
    for s in('l','r'):
        for k,(L,cnt) in((1,(1.2,110)),(2,(.34,40))):
            ids=sorted({i for g,a,_ in f if g==f'helper-{s}-eyelashes-{k}' for i in a});e=np.array(o[[i for g,a,_ in f if g==f'helper-{s}-eye' for i in a]]).mean(0)
            if not ids or o[ids][:,2].mean()<e[2]: continue
            v=o[ids];r=np.linalg.norm(v-e,axis=1);med=np.median(r);a=v[r<med];b=v[r>=med];a=a[np.argsort(a[:,0])];b=b[np.argsort(b[:,0])]
            if k==1: print('LASH',s,len(a),len(b),np.round(np.linalg.norm(b.mean(0)-a.mean(0))*1000,2),'mm up',a[:,2].mean()-e[2])
            up_=a[:,2].mean()>e[2];sg=np.sign(e[0]);ln=resample(a,24);ln=[ln:=np.r_[ln[:1],.25*ln[:-2]+.5*ln[1:-1]+.25*ln[2:],ln[-1:]] for _ in range(8)][-1];w_=np.linspace(0,1,24) if sg>0 else np.linspace(1,0,24)
            if False: T.add(ln+np.array([0,-.0003,0]),(.00040 if up_ else .00006)*np.interp(w_,[0,.25,.85,1],[.35,.8,1.15,.5]),np.array([.022,.012,.008]),None,1,6)
            for q in np.linspace(.02,.98,cnt):
                A=np.array([np.interp(q,np.linspace(0,1,len(a)),a[:,i]) for i in range(3)]);Bp=np.array([np.interp(q,np.linspace(0,1,len(b)),b[:,i]) for i in range(3)])
                d=(Bp-A);up=a[:,2].mean()>e[2];mid=A+d*.5+np.array([0,-.0006,-.0006 if up else .0004]);T.add(resample([A,mid,A+d*L+np.array([(A[0]-e[0])*.10,0,0])+rng.normal(0,.0003,3)],6),np.array([.00030,.00028,.00023,.00017,.0001,.00002])*(.62 if up else .30),np.array([.02,.012,.008]),None,1,3)
    return T.build('Lashes',mat)
