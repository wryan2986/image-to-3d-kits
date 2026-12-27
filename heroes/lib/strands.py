# real hair: tens of thousands of fine strands as Blender hair curves (Cycles)
import bpy,numpy as np,math
from hair import resample,Head,smooth
rng=np.random.RandomState(11)
DARK=np.array([.085,.018,.005]);MID=np.array([.42,.084,.010]);LIGHT=np.array([.82,.212,.036])
def colour(k):
    k=np.clip(np.asarray(k,float),0,1)[...,None];return np.where(k<.5,DARK+(MID-DARK)*k*2,MID+(LIGHT-MID)*(k*2-1))
class Strands:
    def __init__(s): s.p=[];s.r=[];s.c=[];s.n=[]
    def add(s,P,R,K,rgb=None):
        m,n,_=P.shape;s.p.append(P.reshape(-1,3));s.r.append(np.broadcast_to(R,(m,n)).ravel());s.c.append(colour(np.broadcast_to(K,(m,n)).ravel()) if rgb is None else rgb.reshape(-1,3));s.n+=[n]*m
    def build(s,name,mat):
        cu=bpy.data.hair_curves.new(name);cu.add_curves(s.n);p=np.concatenate(s.p).astype(np.float32)
        cu.attributes['position'].data.foreach_set('vector',p.ravel())
        a=cu.attributes.get('radius') or cu.attributes.new('radius','FLOAT','POINT');a.data.foreach_set('value',np.concatenate(s.r).astype(np.float32))
        c=np.concatenate(s.c);a=cu.attributes.new('Col','FLOAT_COLOR','POINT');a.data.foreach_set('color',np.c_[c,np.ones(len(c))].astype(np.float32).ravel())
        cu.materials.append(mat);ob=bpy.data.objects.new(name,cu);bpy.context.scene.collection.objects.link(ob);print(name,len(s.n),'strands',len(p),'points');return ob
def material():
    m=bpy.data.materials.new('HairStrand');m.use_nodes=True;t=m.node_tree;t.nodes.clear();o=t.nodes.new('ShaderNodeOutputMaterial');h=t.nodes.new('ShaderNodeBsdfHairPrincipled');h.model='CHIANG';h.parametrization='COLOR'
    a=t.nodes.new('ShaderNodeAttribute');a.attribute_name='Col';t.links.new(a.outputs['Color'],h.inputs['Color']);h.inputs['Roughness'].default_value=.34;h.inputs['Radial Roughness'].default_value=.42;h.inputs['Random Roughness'].default_value=.2
    t.links.new(h.outputs[0],o.inputs[0]);return m
def frame(P,U):
    T=np.gradient(P,axis=0);T/=np.linalg.norm(T,axis=1)[:,None]+1e-9;U=np.broadcast_to(U,P.shape);U=U-(U*T).sum(1)[:,None]*T;U=U/(np.linalg.norm(U,axis=1)[:,None]+1e-9);return T,U,np.cross(T,U)
def lock(S,P,U,R,m,k=.5,wave=.004,freq=1.6,flat=.45,tip=.25,frizz=.0009,r=.00013,ph=None,rootw=.7,sub=5,dark=.25,curl=0.,short=.18,gs=(.05,.45),rj=.05,ry=.16):
    n=len(P);t=np.linspace(0,1,n);T,U,B=frame(P,U);L=np.linalg.norm(np.diff(P,axis=0),axis=1).sum();ph=rng.rand()*6.28 if ph is None else ph
    g=smooth(gs[0],gs[1],t);w1=np.sin(t*freq*6.28+ph)*wave*g;w2=np.sin(t*freq*6.28+ph+1.4)*wave*.6*g
    C=P+B*w1[:,None]+U*(w2+wave*.4*g)[:,None]
    prof=np.interp(t,[0,.25,.65,1],[rootw,1,.9,tip])
    a=rng.uniform(0,6.28,m);q=np.sqrt(rng.rand(m));x=np.cos(a)*q;y=np.sin(a)*q
    cx=rng.uniform(-.75,.75,sub);cy=rng.uniform(-.5,.5,sub);i=np.argmin((x[:,None]-cx)**2+(y[:,None]-cy)**2,1);pull=np.interp(t,[0,.3,1],[.05,.60,.88])
    X=x[:,None]*(1-pull)+cx[i][:,None]*pull;Y=y[:,None]*(1-pull)+cy[i][:,None]*pull
    if curl: an=curl*t;X,Y=X*np.cos(an)-Y*np.sin(an),X*np.sin(an)+Y*np.cos(an)
    fr=rng.uniform(1.2,4,(m,1))*6.28;f1=np.sin(t*fr+rng.rand(m,1)*6.28)*frizz*rng.exponential(1,(m,1))*g;f2=np.sin(t*fr*1.2+rng.rand(m,1)*6.28)*frizz*rng.exponential(1,(m,1))*g
    Q=C[None]+B[None]*(X*R*prof+f1)[...,None]+U[None]*(Y*R*flat*prof*np.interp(t,[0,ry,1],[.06,1,1])+f2)[...,None]
    # uneven ends
    e=1-short*rng.rand(m)**2;u=(rj*rng.rand(m,1)**1.5*(1-t[None])+t[None])*e[:,None]*(n-1);j=np.minimum(u.astype(int),n-2);w=(u-j)[...,None];M=np.arange(m)[:,None];Q=Q[M,j]*(1-w)+Q[M,j+1]*w
    K=k+rng.normal(0,.10,(m,1))+rng.normal(0,.15,sub)[i][:,None]+.10*Y-dark*(1-smooth(0,.22,t))+.05*np.sin(t*freq*6.28+ph)
    S.add(Q,r*rng.uniform(.75,1.2,(m,1))*np.interp(t,[0,.75,1],[1,1,.25]),K)
def braid(S,path,out,A,R,turns,k0=.55,m=620):
    n=int(turns*22);P=resample(path,n);_,U,B=frame(P,np.asarray(out,float));t=np.linspace(0,1,n);w=np.interp(t,[0,.10,.75,1],[.45,1,.88,.62])
    for s in range(3):
        a=t*turns*2*np.pi/1.5+s*2*np.pi/3;C=P+B*(A*w*np.sin(a))[:,None]+U*(A*.55*w*np.sin(2*a))[:,None];_,V,Q=frame(C,U)
        th=rng.uniform(0,6.28,m);rr=np.sqrt(rng.uniform(.25,1,m));rr[:m//12]*=1.10
        tw=th[:,None]+t*1.2;j1=np.sin(t*rng.uniform(6,24,(m,1))+rng.rand(m,1)*6.3)*.0006*rng.exponential(1,(m,1))
        D=C[None]+Q[None]*((np.cos(tw)*rr[:,None])*R*w+j1)[...,None]+V[None]*((np.sin(tw)*rr[:,None])*R*.78*w+j1)[...,None]
        face=.5+.5*np.sin(2*a);K=k0+rng.normal(0,.11,(m,1))-.20+.32*face+.10*np.sin(tw)*rr[:,None]
        S.add(D,.00014*rng.uniform(.8,1.2,(m,1)),K)
    # short hairs escaping the weave
    for i in range(130):
        c=rng.randint(2,n-6);d=B[c]*rng.normal()+U[c]*abs(rng.normal());d/=np.linalg.norm(d);l=rng.uniform(.012,.030);q=np.linspace(0,1,8)[:,None];dn=(P[c+4]-P[c]);dn/=np.linalg.norm(dn)
        S.add((P[c]+d*(A+R)*w[c]*.72+dn*l*q+d*l*.35*np.sin(q*2.2))[None],.00008*np.linspace(1,.3,8),.6+rng.normal(0,.1))
N_=1.0
def build(o,f,ez):
    H=Head(o,f,ez);S=Strands();m=material();j=lambda s:rng.normal(0,s)
    for side in(1,-1):
        def go(keys,lift,n=34): return H.path([(side*a,e) for a,e in keys],lift,n)
        # under-layer hugging the scalp, darker, so nothing shows through
        for i in range(44):
            u=(i+.5)/44;el=np.interp(u,[0,.35,.7,1],[27,61,86,97]);root=(.3,el) if el<=88 else (179.7,180-el)
            I=lambda a,b,c,d:np.interp(u,[0,.12,.4,1],[a,b,c,d])
            P,D=go([root,(12*(1-u)+20*u,el-.5-6*u*0),(I(25,34,60,118),I(21,27,46,56)),(I(48,58,88,136),I(2,6,16,20)),(I(84,91,108,136),-16),(108,-34)],[.001,.003,.005,.008,.008,.006])
            lock(S,P,D,.013,int(230*N_),.56,.002,1.2,.22,.5,.0006,.00017,rootw=.9)
        # waved layers from the parting, back over the temples and ears into the braid
        for layer,(cnt,lf,bulge,k) in enumerate(((22,.006,.006,.44),(24,.010,.013,.54),(24,.013,.020,.62))):
            for i in range(cnt):
                u=(i+rng.uniform(.1,.9))/cnt;el=np.interp(u,[0,.35,.7,1],[26.5,62,86,97]);root=(.2+1.6*rng.rand(),el+j(1.2)) if el<=88 else (179.6,180-el)
                I=lambda a,b,c,d:np.interp(u,[0,.12,.4,1],[a,b,c,d])
                P,D=go([root,(I(13,18,34,60),I(30.5,35,58,78)),(I(29,37,62,118)+j(2.5),I(21,28,44,54)+j(2)),(I(47,58,88,136)+j(3),I(-1,4,16,22)+j(3)),(I(70,80,102,140)+j(3),I(-12,-9,-4,0)+j(3)),(I(94,98,112,138)+j(3),-22+j(3)),(108+j(3),-37+j(2))],
                       [.0015,lf,lf+.003,lf+bulge*.6+.003*rng.rand(),lf+bulge+.004*rng.rand(),lf+bulge*.8,.006])
                lock(S,P,D,rng.uniform(.008,.013),int(230*N_),k+j(.21),rng.uniform(.006,.013),rng.uniform(1.2,2.0),.5,.22,rootw=.45)
        # hairline: roots spread along the brow, growing up and away
        for i in range(40):
            a=np.interp(i+rng.rand(),[0,40],[.5,42]);e=np.interp(a,[0,8,20,30,42],[25,25,23.5,14,-1])
            P,D=go([(a,e),(a+4,e+4.5),(a+14,e+5),(a+29,e-3),(a+46,e-14),(a+64,e-24)],[.0003,.006,.012,.018,.022,.018],28)
            lock(S,P,D,.0065,int(110*N_),.60+j(.06),.0035,1.5,.35,.3,.0010,rootw=1.0,dark=.04)
        # layered ends that sweep off the face and flick outwards
        for i in range(17):
            q=i/16.;a0=2+10*rng.rand();z=rng.uniform(-6,6)
            P,D=go([(a0*.4,27+5*q),(15+6*q,28+7*q),(29+10*q,12+12*q+z*.3),(46+13*q,-4+9*q+z*.6),(68+12*q,-13+10*q+z),(86+12*q,-13+9*q+z),(100+10*q,-19+9*q+z)],[.003,.014,.020,.022,.030,.038+.008*rng.rand(),.040+.012*rng.rand()],36)
            lock(S,P,D,rng.uniform(.006,.010),int(170*N_),.72+j(.09),rng.uniform(.006,.010),rng.uniform(1.4,2.2),.45,.04,.0008,short=.22,rootw=.35)
        # curls falling in front of the ears
        for i,(a0,e1,ln) in enumerate(((58,-6,-50),(66,-8,-56),(74,-10,-46),(82,-10,-52))):
            P,D=go([(3+i*2,25+i*2),(28+2*i,20+i),(47+3*i,3),(a0,-14),(a0+5,-30),(a0-1,ln*.86),(a0+5,ln)],[.004,.016,.020,.022,.016,.016,.018],44)
            lock(S,P,D,.0050,int(110*N_),.64+j(.05),.0055,3.0,.6,.08,.0010,short=.4)
        # loose wisps
        for i in range(20):
            a=rng.uniform(1,60);e=np.interp(a,[0,10,30,60],[25,30,30,40])+rng.uniform(0,30)
            P,D=go([(a,e),(a+12,e+2),(a+28,e-9+j(3)),(a+46,e-24+j(5)),(a+60,e-36+j(6))],[.008,.018,.024+.006*rng.rand(),.030+.008*rng.rand(),.030+.010*rng.rand()],24)
            lock(S,P,D,.004,6,.7,.004,rng.uniform(1.0,1.8),.8,.5,.0014,.00008)
        # long loose hair behind the shoulders
        for i in range(34):
            az=np.interp(i+rng.rand(),[0,34],[100,180]);z=rng.uniform(.19,.30);lf=.006+.012*(i%3)/2
            P,D=go([(az*.985,rng.uniform(48,74)),(az,30),(az,4),(az,-22)],[.004,lf+.010,lf+.013,lf+.016],12)
            e=P[-1];x=e[0];tail=[e+np.array([x*.10,.004,-.05]),np.array([x*1.5+j(.010),.062+.018*(i%3)/2+.012,e[2]-.12]),np.array([x*1.75+j(.016),.090+.018*(i%3)/2,e[2]-z])]
            PP=resample(np.r_[P[::2],[*tail]],40)
            for _ in range(5): PP[1:-1]=.25*PP[:-2]+.5*PP[1:-1]+.25*PP[2:]
            U=PP-np.c_[np.zeros(40),np.full(40,-.03),np.minimum(PP[:,2],H.C[2])];U/=np.linalg.norm(U,axis=1)[:,None]
            lock(S,PP,U,rng.uniform(.013,.018),int(260*N_),.46+j(.07),rng.uniform(.005,.009),rng.uniform(2.0,3.0),.5,.22,.0012,short=.3)
    return H,S,m
