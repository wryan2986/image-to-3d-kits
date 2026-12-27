# Hearthkeep, measured from refs/keep.png. one unit = 100 px at the front towers; x right, y back, z up
import sys,os,math,time;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from kit import *
import kit
T0=time.time();R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/';A=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
opt=lambda k,d:type(d)(A[A.index(k)+1]) if k in A else d
bpy.ops.wm.read_factory_settings(use_empty=True)
stone=surf('Stone',.82,grain=14,gstr=.30,bump=.45,moss=1.);slate_=surf('SlateRoof',.55,grain=22,gstr=.35,bump=.35,moss=1.,dirt=.7);mortar=surf('Mortar',.95,dirt=.8);wood=surf('Wood',.62,grain=5,gstr=.55,bump=.5,streak=(9,9,1.1));plank=surf('Plank',.62,grain=5,gstr=.55,bump=.5,streak=(9,9,1.1));gold=surf('Gold',.30,1.,grain=9,gstr=.18,bump=.12,dirt=.75,spec=.5);iron=surf('Iron',.42,.85,grain=16,gstr=.35,bump=.35);cloth=surf('Cloth',.88,grain=120,gstr=.15,bump=.25,dirt=.45,sheen=.08,dist=.004);glass=surf('Glass',.12,0,dirt=.2,spec=.8)
St=Mesh('Stones',stone);Mo=Mesh('MortarBed',mortar);Sl=Mesh('Slates',slate_);Wo=Mesh('Timber',wood);Go=Mesh('GoldTrim',gold,True);Ir=Mesh('IronWork',iron,True);Cl=Mesh('Banners',cloth,True);Gl=Mesh('Panes',glass)
MOR=lin('#8E7246');GOLD=lin('#D9A441');IRON=lin('#4A4B52');BLUE=lin('#0B2580');DARK=lin('#1A1410')
def solid(M,lo,hi,col): V,F=box(lo,hi,.004);M.add(V,F,col)
TW,TB,D=2.87,2.55,4.35
CRN=4.30;CB=5.17;AP=6.22
def slit(M,f,u,v,h=.30,w=.085):
    slab(Gl,f,(u-w/2,v-h/2,.004),(u+w/2,v+h/2,.018),DARK,.004)
    for a in(-1,1): slab(M,f,(u+a*(w/2+.045)-.035,v-h/2-.02,-.02),(u+a*(w/2+.045)+.035,v+h/2+.02,.035),pick(STONE),.012)
    slab(M,f,(u-w/2-.085,v+h/2+.01,-.02),(u+w/2+.085,v+h/2+.085,.045),pick(STONE),.012);slab(M,f,(u-w/2-.085,v-h/2-.075,-.02),(u+w/2+.085,v-h/2-.005,.050),pick(STONE),.012)
def tower(c,front):
    lathe(Mo,(*c,0),[(1.00,0),(1.02,.55),(.80,.75),(.72,CRN),(.82,CRN+.02),(.86,CB),(.5,CB)],MOR,48)
    rf=lambda z:np.interp(z,[0,.52,.58,.70,CRN],[1.22,1.06,1.05,.86,.78]);f=cyl(c,rf,.95);L=2*math.pi*.95
    masonry(St,f,L,0,.54,.18,(.32,.50),True,out=.02);masonry(St,cyl(c,lambda z:np.interp(z,[.54,.68],[1.10,1.06]),1.08),2*math.pi*1.08,.54,.66,.12,(.30,.44),True,out=.02,b=.03,depth=.24);masonry(St,f,L,.66,CRN-.10,.165,(.24,.40),True)
    # crown: corbels, ring, battlements
    k=14
    for i in range(k):
        t=(i+.5)/k*L;slab(Wo,f,(t-.062,CRN-.27,-.02),(t+.062,CRN-.06,.17),pick(WOOD),.014);slab(Wo,f,(t-.055,CRN-.36,-.02),(t+.055,CRN-.26,.09),pick(WOOD),.014)
    r=.975;g=cyl(c,lambda z:r+0*z,r);Lr=2*math.pi*r;masonry(St,g,Lr,CRN-.07,CRN+.08,.15,(.30,.42),True,out=.025,depth=.28,b=.022);masonry(St,g,Lr,CRN+.08,CRN+.50,.14,(.26,.40),True,depth=.16)
    m=11
    for i in range(m):
        a=i/m*Lr;b=a+Lr/m*.62;h=CRN+.50
        for q in range(2): slab(St,g,(a,h+q*.13+.004,-.17),(b,h+(q+1)*.13,.004),pick(STONE),.018)
        slab(St,g,(a-.018,h+.262,-.19),(b+.018,h+.325,.022),pick(STONE),.020)
        if i%2==0: slit(St,g,a+(b-a)/2+Lr/m*.0,CRN+.36,.17,.06)
    lathe(Mo,(*c,0),[(.70,CRN+.2),(.70,CB+.02)],MOR,40);masonry(Wo,cyl(c,lambda z:.70+0*z,.70),2*math.pi*.70,CRN+.35,CB-.02,.4,(.13,.18),True)if False else None
    for i in range(22): t=i/22*2*math.pi*.70;slab(Wo,cyl(c,lambda z:.70+0*z,.70),(t+.004,CRN+.3,-.02),(t+.195,CB-.03,.022),pick(WOOD),.01)
    cone(Sl,c,CB,AP,.74,h=.105,w=.125);tube(Go,[(c[0]+.83*math.sin(t),c[1]-.83*math.cos(t),CB-.02) for t in np.linspace(0,2*math.pi,64,endpoint=False)],.040,GOLD,10,True);finial(Go,(*c,AP-.05),.88,GOLD)
    # slits and banner
    s_=1 if c[0]>0 else -1
    fa=lambda t:t*.95
    slit(St,f,fa(-.62*s_) if not front else fa(.62*-s_),1.75,.34);slit(St,f,fa(.72*s_),2.30,.34)
    d=norm([.10*s_*0,-1,0]);w,h=(.50,1.62) if front else (.42,1.25);z=3.72
    banner(Cl,Go,frame(np.array([*c,z])+d*(float(rf(z))+.075),(1,0,0),(0,0,1)) if False else (lambda p,c=c,z=z:np.c_[c[0]+p[:,0],c[1]-(np.interp(z+p[:,1],[0,.7,CRN],[1.05,.86,.78])+p[:,2]+.02),z+p[:,1]]),w,h,BLUE,GOLD,fz=.46,fl=.50)
for s in(-1,1): tower((s*TW,0.),True);tower((s*TB,D),False)
# ---- walls
WZ=3.50;WY=-.32
def parapet(f,L,z=WZ,n=6,skip=None,th=.30,low=False):
    masonry(St,f,L,z,z+.13,.13,(.34,.5),out=.07,depth=.36,b=.022);masonry(St,f,L,z+.13,z+(.18 if low else .36),.115,(.26,.42),depth=th)
    p=L/n
    for i in range(n):
        a,b=i*p+.19*p,(i+1)*p-.19*p
        if low or(skip and skip((a+b)/2)): continue
        for q in range(2): slab(St,f,(a,z+.364+q*.13,-th),(b,z+.36+(q+1)*.13,.004),pick(STONE),.02)
        slab(St,f,(a-.02,z+.622,-th-.02),(b+.02,z+.69,.026),pick(STONE),.022)
    k=int(L/.42)
    for i in range(k):
        u=(i+.5)*L/k
        if skip and skip(u): continue
        slab(Wo,f,(u-.065,z-.20,-.02),(u+.065,z,.17),pick(WOOD),.014);slab(Wo,f,(u-.055,z-.29,-.02),(u+.055,z-.19,.09),pick(WOOD),.014)
AR,SP=1.0,1.72;OR=1.27
f,L=wall((-TW,WY),(TW,WY));mid=L/2
def archclip(r):
    def c(u0,u1,a,b):
        z=(a+b)/2;hw=r if z<SP else (math.sqrt(max(0,r*r-(z-SP)**2)));l,h=mid-hw,mid+hw
        if u1<=l or u0>=h or hw==0: return [(u0,u1)]
        return ([(u0,l)] if u0<l else [])+([(h,u1)] if u1>h else [])
    return c
masonry(St,f,L,0,WZ,.175,(.28,.46),clip=archclip(OR-.02))
for a,b in((-TW,-OR+.06),(OR-.06,TW)): solid(Mo,(a,WY+.05,0),(b,WY+.55,WZ+.2),MOR)
solid(Mo,(-OR,WY+.05,SP+AR+.12),(OR,WY+.55,WZ+.2),MOR)
for i in range(24):# the spandrels behind the arch stones
    for q in(1,-1):
        t=(i+.5)/24*math.pi/2;x=(AR+.12)*math.cos(t);z=SP+(AR+.12)*math.sin(t);solid(Mo,(min(q*x,q*OR),WY+.07,z-.02),(max(q*x,q*OR)+.001,WY+.5,SP+AR+.2),MOR)
# arch stones, two rings deep enough to make the passage
polar=lambda p:np.c_[p[:,1]*np.cos(p[:,0]),WY-p[:,2],SP+p[:,1]*np.sin(p[:,0])]
n=15
for i in range(n): V,F=box((i/n*math.pi+.006,AR,-.62),((i+1)/n*math.pi-.006,OR+(.035 if i%2 else 0),.075),.020,.002);kk=np.argsort([0]);V=V.copy();St.add(polar(V),[q[::-1] for q in F],pick(STONE))
for q in(1,-1):
    z=.20
    for i in range(8): h=(SP-.20)/8;o=.05 if i%2 else 0;a,b=sorted((q*AR,q*(OR+o)));V,F=box((a,WY-.075,z+i*h+.005),(b,WY+.62,z+(i+1)*h-.005),.02,.002);St.add(V,F,pick(STONE))
parapet(f,L,skip=lambda u:abs(u-mid)<.62)
# raised centre of the parapet, with the shield banner
for q in range(5): V,F=box((-.52+.0,WY-.09,WZ+.13+q*.15+.004),(.52,WY+.36,WZ+.13+(q+1)*.15),.02,.002);St.add(V,F,pick(STONE))
for a,b in((-.55,-.22),(.22,.55)): V,F=box((a,WY-.11,WZ+.885),(b,WY+.38,WZ+1.10),.024,.002);St.add(V,F,pick(STONE))
V,F=box((-.2,WY-.05,WZ+.80),(.2,WY+.2,WZ+.98),.03);Go.add(V,F,GOLD);finial(Go,(0,WY-.06,WZ+.92),.72,GOLD)
def shield(f,w,h):
    nu,nv=30,34;U,W=np.meshgrid(np.linspace(-1,1,nu),np.linspace(0,1,nv));lo=lambda a:h*(1-.34*np.abs(a)**1.25);y=lambda a,t:.05+.012*np.sin(a*5+1)*t;V=np.stack([U*w/2,-W*lo(U),y(U,W)],-1).reshape(-1,3);Cl.add(f(V),[(i*nu+j,(i+1)*nu+j,(i+1)*nu+j+1,i*nu+j+1) for i in range(nv-1) for j in range(nu-1)],BLUE)
    e=np.array([(-1,t) for t in np.linspace(0,1,14)]+[(a,1) for a in np.linspace(-1,1,33)[1:-1]]+[(1,t) for t in np.linspace(1,0,14)]);tube(Go,f(np.stack([e[:,0]*w/2,-e[:,1]*lo(e[:,0]),y(e[:,0],e[:,1])],1)),.030,GOLD,8)
    for a in np.linspace(-.92,.92,27): z=-float(lo(np.array(a)));tube(Go,f(np.array([[a*w/2,z,.05],[a*w/2,z-.045,.055],[a*w/2,z-.09,.05]])),[.012,.013,.009],GOLD,6)
    fleur(Go,lambda p:f(p+np.array([0,-h*.47,.07])),.52,GOLD,.06);tube(Go,f(np.array([[x,.02,.06] for x in np.linspace(-w*.56,w*.56,6)])),.036,GOLD,10)
    for x in(-w*.58,w*.58): ball(Go,f(np.array([[x,.02,.06]]))[0],.060,GOLD)
shield(frame((0,WY-.11,WZ+.50),(1,0,0),(0,0,1)),.84,1.05)
for s in(-1,1): banner(Cl,Go,frame((s*1.53,WY-.03,2.92),(1,0,0),(0,0,1)),.33,1.00,BLUE,GOLD,.55)if False else None
def pennant(x):
    f=frame((x,WY-.03,3.02),(1,0,0),(0,0,1));w,h=.34,1.05;nu,nv=14,34;U,W=np.meshgrid(np.linspace(-1,1,nu),np.linspace(0,1,nv));y=lambda a,t:.045+.02*np.sin(a*4+x)*t;lo=lambda a:h*(1-.42*np.abs(a));V=np.stack([U*w/2,-W*lo(U),y(U,W)],-1).reshape(-1,3);Cl.add(f(V),[(i*nu+j,(i+1)*nu+j,(i+1)*nu+j+1,i*nu+j+1) for i in range(nv-1) for j in range(nu-1)],BLUE)
    e=np.array([(-1,t) for t in np.linspace(0,1,14)]+[(a,1) for a in np.linspace(-1,1,15)[1:-1]]+[(1,t) for t in np.linspace(1,0,14)]);tube(Go,f(np.stack([e[:,0]*w/2,-e[:,1]*lo(e[:,0]),y(e[:,0],e[:,1])],1)),.016,GOLD,8);tube(Go,f(np.array([[q,.02,.05] for q in np.linspace(-w*.72,w*.72,5)])),.024,GOLD)
    for q in(-1,1): tube(Go,f(np.array([[q*w*.72,.10,.05],[q*w*.72,-.70,.05]])),.020,GOLD);ball(Go,f(np.array([[q*w*.72,.12,.05]]))[0],.050,GOLD);ball(Go,f(np.array([[q*w*.72,-.72,.05]]))[0],.040,GOLD)
for s in(-1,1): pennant(s*1.66)
# doors
DY=WY+.42;solid(Gl,(-1.05,DY+.09,.1),(1.05,DY+.12,SP+AR+.05),DARK)
for q in(1,-1):
    xs=np.linspace(.02,.98,7)
    for a,b in zip(xs[:-1],xs[1:]): top=SP+math.sqrt(max(0,(AR+.04)**2-((a+b)/2)**2));lo,hi=sorted((q*a+q*.004,q*b-q*.004));V,F=box((lo,DY-.03+rng.normal()*.005,.22),(hi,DY+.07,top),.012,.001);Wo.add(V,F,pick(WOOD))
    for z in(.66,1.30): a,b=sorted((q*.10,q*.97));V,F=box((a,DY-.065,z-.045),(b,DY-.02,z+.045),.012);Ir.add(V,F,IRON);[ball(Ir,(q*x,DY-.07,z),.024,IRON*1.5,10) for x in np.linspace(.18,.90,5)]
    a,b=sorted((q*.88,q*.99));V,F=box((a,DY-.05,.22),(b,DY+.0,SP+.3),.015);Wo.add(V,F,pick(WOOD))
    c=np.array([q*.20,DY-.10,.98]);ball(Ir,c+[0,.03,.09],.035,IRON);tube(Ir,[c+[.085*math.sin(t),-.01,.085*math.cos(t)] for t in np.linspace(0,2*math.pi,24,endpoint=False)],.016,IRON,8,True)
# portcullis, half raised
PY=WY+.20
for x in np.linspace(-.90,.90,11):
    zt=SP+math.sqrt(max(0,AR**2-x*x))+.03;zb=SP+.42;solid(Ir,(x-.028,PY-.028,zb),(x+.028,PY+.028,max(zt,zb+.02)),IRON);lathe(Ir,(x,PY,zb-.13),[(.001,0),(.044,.10),(.030,.14)],IRON,8)
for z in(SP+.52,SP+.72,SP+.90): hw=math.sqrt(max(0,AR**2-(z-SP)**2))+.02;solid(Ir,(-hw,PY-.045,z-.026),(hw,PY-.005,z+.026),IRON);[ball(Ir,(x,PY-.05,z),.022,IRON*1.5,8) for x in np.linspace(-.90,.90,11) if abs(x)<hw]
# steps and stepped piers
for i,(y0,z1) in enumerate(((WY-.86,.075),(WY-.60,.15),(WY-.34,.225))):
    xs=np.linspace(-1.02,1.02,7)+np.r_[0,rng.normal(size=5)*.05,0]
    for a,b in zip(xs[:-1],xs[1:]): V,F=box((a+.004,y0,0),(b-.004,DY+.1 if i==2 else y0+.32,z1),.014,.002);St.add(V,F,pick(STONE))
for q in(1,-1):
    for x0,x1,y0,z0,z1 in((1.04,1.62,-.92,0,.38),(1.08,1.56,-.80,.38,.60),(1.08,1.48,-.50,.60,.90),(1.11,1.42,-.34,.90,1.12)):
        a,b=sorted((q*x0,q*x1));V,F=box((a,WY+y0,z0+.003),(b,WY+.02,z1),.035,.003);St.add(V,F,pick(STONE))
# side and back walls
for a,b,z in(((TW+.12,.3),(TB+.12,D-.2),WZ),((-TB-.12,D-.2),(-TW-.12,.3),WZ),((TB,D+.30),(-TB,D+.30),WZ)):
    f_,L_=wall(a,b);masonry(St,f_,L_,0,z,.175,(.28,.46));parapet(f_,L_,z,5) if abs(a[1]-b[1])>.1 else parapet(f_,L_,z-.32,5,skip=lambda u:False,low=True);n_=f_(np.array([[0,0,-.06],[L_,0,-.06],[L_,0,-.5],[0,0,-.5],[0,z+.3,-.06],[L_,z+.3,-.06],[L_,z+.3,-.5],[0,z+.3,-.5]]));Mo.add(n_,[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7),(3,2,1,0)],MOR)
    for u in np.linspace(0,L_,6)[1:-1]: slit(St,f_,u,2.1,.40,.10)
# ---- the hall and its roofs
def roofplane(a,b,c_,inside=None,w=.17,h=.135,under=True):
    """a,b: ends of the top edge (left to right seen from outside); c_: point on the lower edge under a"""
    a,b,c_=[np.array(p,float) for p in(a,b,c_)];x=norm(b-a);d=c_-a;d=d-x*(d@x);V_=np.linalg.norm(d);d/=V_;n=np.cross(d,x);n=n if n[2]>0 else -n;U=np.linalg.norm(b-a);g=lambda p:a+p[:,[0]]*x+p[:,[1]]*d+p[:,[2]]*n
    flip=np.dot(np.cross(x,d),n)<0
    M_=Mesh('t',None);slates(M_,g,U,V_,w,h,inside);V=np.concatenate(M_.V);Sl.add(V,[q[::-1] for q in M_.F] if flip else M_.F,np.concatenate(M_.C))
    if under and not inside: e=np.array([[0,0,-.03],[U,0,-.03],[U,V_,-.03],[0,V_,-.03]]);Mo.add(g(e),[(0,1,2,3)],DARK)
    return g,U,V_
def body(lo,hi): solid(Mo,lo,hi,MOR)
RY,RZ,EY,EZ=3.35,5.50,1.75,3.75 # main ridge and front eave
roofplane((-2.15,RY,RZ),(2.15,RY,RZ),(-2.15,EY,EZ));roofplane((2.15,RY,RZ),(-2.15,RY,RZ),(2.15,2*RY-EY,EZ));ridge(Go,(-2.15,RY,RZ+.03),(2.15,RY,RZ+.03),.040,GOLD)
body((-2.1,EY+.12,0),(2.1,D,EZ-.02));Mo.add([(-2.12,EY,EZ),(-2.12,D-.2,EZ),(-2.12,RY,RZ),(2.12,EY,EZ),(2.12,D-.2,EZ),(2.12,RY,RZ)],[(0,1,2),(3,5,4)],MOR)
hf=frame((-2.1,EY+.10,0),(1,0,0),(0,0,1));masonry(St,hf,4.2,2.6,EZ+.02,.165,(.26,.42))
for s in(-1,1):
    xi,xr,xo=s*1.32,s*2.02,s*2.75;zr,ze=4.72,3.72;y0,y1=.45,3.3
    a,b=((xr,y0,zr),(xr,y1,zr)) if s>0 else ((xr,y1,zr),(xr,y0,zr))
    roofplane(b if s>0 else b,a if s>0 else a,(xi,b[1],ze));roofplane(a,b,(xo,a[1],ze));ridge(Go,(xr,y0-.05,zr+.03),(xr,y1-.15,zr+.03),.038,GOLD);ball(Go,(xr,y0-.05,zr+.06),.075,GOLD)
    lo,hi=sorted((xi+s*.1,xo));body((lo,y0+.06,0),(hi,y1,ze));Mo.add([(xi,y0+.05,ze),(xo,y0+.05,ze),(xr,y0+.05,zr-.02)],[(0,1,2) if s>0 else (2,1,0)],MOR)
    gf=frame((min(xi,xo),y0+.03,0),(1,0,0),(0,0,1));masonry(St,gf,abs(xo-xi),2.8,zr,.165,(.24,.38),clip=lambda u0,u1,a,b,xi=xi,xr=xr,xo=xo,zr=zr,ze=ze:[(max(u0,(lambda t:min(abs(xr-min(xi,xo)),1e9)*t)(max(0,((a+b)/2-ze)/(zr-ze)))),min(u1,abs(xo-xi)-abs(max(xi,xo)-xr)*max(0,((a+b)/2-ze)/(zr-ze))))])
    iw,Li=wall((xi+s*.09,y1),(xi+s*.09,y0)) if s>0 else wall((xi+s*.09,y0),(xi+s*.09,y1));masonry(St,iw,Li,2.6,ze-.22,.165,(.26,.42))
    slit(St,hf,2.1+s*1.05,3.28,.34,.10)
    tube(Wo,[(xi,y0,ze-.05),(xi,y1-1.4,ze-.05)],.05,WOOD[0],6)
# timbered gable in the middle
GX,GY,GZ,GE=.82,1.30,5.22,4.22
for s in(-1,1):
    a,b=((0,GY-.16,GZ),(0,3.3,GZ)) if s<0 else ((0,3.3,GZ),(0,GY-.16,GZ));roofplane(b,a,(s*(GX+.12),b[1],GE-.18))
    beam=np.array([[0,GY-.20,GZ+.03],[s*(GX+.15),GY-.20,GE-.17]]);x=norm(beam[1]-beam[0]);V,F=box((0,-.075,0),(np.linalg.norm(beam[1]-beam[0]),.055,.10),.014);up=np.cross(x,[0,1,0]);up=up if up[2]>0 else -up;P=beam[0]+V[:,[0]]*x+V[:,[1]]*up+V[:,[2]]*np.array([0,1,0]);Wo.add(P,F if s<0 else [q[::-1] for q in F],WOOD[2])
ridge(Go,(0,GY-.18,GZ+.03),(0,2.9,GZ+.03),.036,GOLD);finial(Go,(0,GY-.18,GZ-.05),.62,GOLD)
body((-GX+.04,GY+.05,0),(GX-.04,3.,GE));Mo.add([(-GX,GY+.05,GE),(GX,GY+.05,GE),(0,GY+.05,GZ-.05)],[(0,1,2)],lin('#C9A873'))
gf=frame((-GX,GY+.02,0),(1,0,0),(0,0,1));masonry(St,gf,2*GX,2.6,3.80,.165,(.26,.42));slab(St,gf,(-.06,3.77,-.05),(2*GX+.06,3.87,.07),pick(STONE),.02);masonry(St,gf,2*GX,3.87,4.28,.165,(.2,.34),skip=lambda u,v:abs(u-GX)<.50)
g0=frame((0,GY+.0,0),(1,0,0),(0,0,1));B=lambda lo,hi:slab(Wo,g0,lo,hi,pick(WOOD),.014)
B((-.50,3.87,-.04),(.50,3.95,.07));B((-GX+.03,4.42,-.04),(GX-.03,4.52,.07))
for x in(-.47,0,.47): B((x-.05,3.92,-.04),(x+.05,4.44,.06))
B((-.05,4.50,-.04),(.05,GZ-.08,.05))
for s in(-1,1):
    q=np.array([[s*.42,4.50],[s*.06,4.90]]);d=q[1]-q[0];L_=np.linalg.norm(d);x=np.array([d[0],0,d[1]])/L_;V,F=box((0,-.04,0),(L_,.04,.05),.01);up=np.cross(x,[0,1,0]);Wo.add(np.array([q[0][0],GY-.045,q[0][1]])+V[:,[0]]*x+V[:,[1]]*up+V[:,[2]]*np.array([0,1,0]),F,WOOD[1])
    a,b=sorted((s*.05,s*.42));slab(Gl,g0,(a,3.95,.0),(b,4.42,.015),lin('#141B2B'),.003)
    for k in np.linspace(-.42,.42,8):# lead lattice
        for z in(1,-1):
            t=np.linspace(-.6,.6,40);u=(a+b)/2+t*.72;v=4.185+z*t+k;ok=(u>a)&(u<b)&(v>3.95)&(v<4.42)
            if ok.sum()>1: tube(Ir,g0(np.c_[u[ok],v[ok],np.full(ok.sum(),.02)])[[0,-1]],.0085,IRON,6)
# low roof between gate and gable
z0,z1=3.62,3.98;y0,y1=.12,.98
roofplane((-.55,y1,z1),(.55,y1,z1),(-.55,y0,z0),w=.15,h=.12);body((-1.32,y0+.05,0),(1.32,GY+.1,z0-.03))
for s in(-1,1):
    a,b,c_=np.array([s*.55,y1,z1]),np.array([s*1.32,y0,z0]),np.array([s*.55,y0,z0]);roofplane(*(((-1.32,y1,z0+.28),(-.55,y1,z1),(-1.32,y0,z0)) if s<0 else ((.55,y1,z1),(1.32,y1,z0+.28),(.55,y0,z0))),w=.15,h=.12);ridge(Go,a+[0,0,.05],(s*1.30,y0+.02,z0+.06),.030,GOLD)
# bell-cote on the ridge
cx=.33;by=RY-.32
bf=frame((-cx,by,0),(1,0,0),(0,0,1));body((-cx+.03,by+.03,4.6),(cx-.03,by+.62,5.95));masonry(St,bf,2*cx,4.85,5.92,.16,(.2,.32));slab(St,bf,(-.06,4.93,-.05),(2*cx+.06,5.05,.07),pick(STONE),.02)
for a,b in(((cx,by),(cx,by+.65)),((-cx,by+.65),(-cx,by)),((cx,by+.65),(-cx,by+.65))): f_,L_=wall(a,b);masonry(St,f_,L_,4.85,5.92,.16,(.2,.32))
slit(St,bf,cx,5.42,.40,.15)
for q in(1,-1): tube(Ir,bf(np.array([[cx-.07,5.42-q*.18,.022],[cx+.07,5.42+q*.18,.022]])),.008,IRON,6)
Mo.add([(-cx,by+.02,5.90),(cx,by+.02,5.90),(0,by+.02,6.35),(-cx,by+.65,5.90),(cx,by+.65,5.90),(0,by+.65,6.35)],[(0,1,2),(4,3,5)],lin('#C9A873'))
for s in(-1,1):
    for i in range(3):
        V,F=box((i*.19,-.05,-.10),((i+1)*.19-.006,.06,.72),.02,.002);x=norm([s*.72,0,-.70]);up=np.array([s*.70,0,.72]);up/=np.linalg.norm(up);St.add(np.array([0,by,6.38])+V[:,[0]]*x+V[:,[1]]*up+V[:,[2]]*np.array([0,1,0]),F if s<0 else [q[::-1] for q in F],pick(STONE))
V,F=box((-.10,by-.03,6.36),(.10,by+.20,6.50),.02);St.add(V,F,pick(STONE));finial(Go,(0,by+.08,6.50),.75,GOLD)
for s in(-1,1):# stone gable ends of the hall
    f_,L_=wall((s*2.14,EY),(s*2.14,2*RY-EY)) if s>0 else wall((s*2.14,2*RY-EY),(s*2.14,EY));m_=L_/2
    masonry(St,f_,L_,3.6,RZ-.05,.165,(.24,.40),depth=.05,clip=lambda u0,u1,a,b,m_=m_:[(max(u0,m_*max(0,((a+b)/2-EZ)/(RZ-EZ))),min(u1,2*m_-m_*max(0,((a+b)/2-EZ)/(RZ-EZ))))])
obs=[m.make() for m in(St,Mo,Sl,Wo,Go,Ir,Cl,Gl)]
for m in(St,Mo,Sl,Wo,Go,Ir,Cl,Gl): print('PART',m.n,len(m.F))
import bmesh
for o in obs:# make every face point outwards
    if o.name in('Banners',): continue
    bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(o.data);bm.free()
print('BUILT',round(time.time()-T0));import scene;scene.run(A,opt,R,'keep')
