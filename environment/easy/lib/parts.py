# Every kind of part a building can be made of. parts.json names them; this file turns them into geometry.
# x = left/right (0 is the middle, + is right as seen from the front), y = front/back (- is the front), z = height (0 is the ground)
import bpy,sys,os,math,numpy as np
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','lib'))
import kit
from kit import lin,norm,box,frame,wall,cyl,vary,tube,lathe,ball,_F
from mathutils import Vector
from mathutils.bvhtree import BVHTree

class Bad(Exception): pass
PAL={ # name: (surface, colours)
 'stone':('Stone',kit.STONE),
 'greystone':('Stone',[lin(x) for x in('#A0947C','#8E8470','#ADA189','#968C76')]),
 'rock':('Rock',[lin(x) for x in('#6E6B69','#5D5B5C','#7C7873','#64615F')]),
 'mossstone':('Stone',[lin(x) for x in('#B49C7C','#A6916F','#BFA888','#95895C')]),
 'mossrock':('Rock',[lin(x) for x in('#7E7A55','#6C6C42','#8A8468','#747048')]),
 'darkrock':('Rock',[lin(x) for x in('#4A4A50','#3E3F46','#56555A')]),
 'plaster':('Plaster',[lin(x) for x in('#E3CFA2','#DDC797')]),
 'wood':('Wood',kit.WOOD),
 'darkwood':('Wood',[lin(x) for x in('#5A3418','#4E2C14','#673D1E')]),
 'bark':('Wood',[lin(x) for x in('#77603A','#6A5432','#846C44')]),
 'oak':('Wood',[lin(x) for x in('#8F5E33','#82532B','#9C6A3C')]),
 'lightwood':('Wood',[lin(x) for x in('#B9854A','#AA773F','#C79457')]),
 'blue':('Slate',[lin(x) for x in('#34507E','#2C4570','#3E5B8A','#2A4068','#3A5682')]),'slate':('Slate',list(kit.SLATE)),
 'red':('Slate',[lin(x) for x in('#A24A26','#93401F','#B1562E','#8A3A1E')]),
 'gold':('Gold',[lin('#D9A441')]),'iron':('Iron',[lin('#4A4B52')]),'copper':('Gold',[lin('#C06A35')]),'bronze':('Gold',[lin('#8A6234')]),
 'bluecloth':('Cloth',[lin('#0B2580')]),'redcloth':('Cloth',[lin('#8A1C12')]),'cream':('Cloth',[lin('#E6D9B8')]),
 'dark':('Glass',[lin('#1A1410')]),'glass':('Glass',[lin('#22304A')]),
 'yellowglow':('GlowY',[lin('#FFC24A')]),'greenglow':('GlowG',[lin('#3CF08A')]),'purpleglow':('GlowP',[lin('#9A6BFF')]),'blueglow':('GlowB',[lin('#5FA8FF')]),
 'green':('Leaf',[lin(x) for x in('#4F6B24','#5E7A2B','#6F8A34','#435C20')]),'lightgreen':('Leaf',[lin(x) for x in('#A09A34','#8A8C32','#B8AE45','#767F30')]),'pine':('Leaf',[lin(x) for x in('#24472F','#2D5437','#1D3B28')]),
 'autumn':('Leaf',[lin(x) for x in('#C8892A','#B66A22','#D69B35')]),'pink':('Leaf',[lin(x) for x in('#D7A5A0','#E0B7AE','#9AA060')]),
 'grass':('Leaf',[lin(x) for x in('#6B7A34','#7A883C')]),'water':('Glass',[lin('#3E7C93')]),
}
PAL.update({'thatch':('Straw',[lin(x) for x in('#B08A4A','#9E7A3E','#C09A58','#8C6C38')]),'shingle':('Wood',[lin(x) for x in('#7A5A3C','#6B4E34','#8A6848','#5E452E')]),'greencloth':('Cloth',[lin('#2F5A2A')]),'whitecloth':('Cloth',[lin('#DCD6C8')])})
PAL.update({'fire':('Fire',[lin(x) for x in('#FF8A1E','#FFB02E','#F76A12')]),'sackcloth':('Cloth',[lin('#A98455')]),'sharpwood':('Wood',[lin(x) for x in('#D2A468','#C8985A','#DBB079')])})
BASE=dict(PAL) # what every project starts with; parts.json can add its own under "materials"
STYLE='painted'
def hexok(q): return isinstance(q,str) and len(q)==7 and q[0]=='#' and all(k in '0123456789abcdefABCDEF' for k in q[1:])
def own(js):
    """materials and style belonging to this one building or project. returns problems"""
    global STYLE
    import difflib
    PAL.clear();PAL.update(BASE);e=[];STYLE=js.get('style','painted')
    if STYLE not in('painted','clean'): e.append('"style" must be "painted" (grain, wear and moss) or "clean" (smooth, plain colours)');STYLE='painted'
    M=js.get('materials',{})
    if not isinstance(M,dict): return e+['"materials" must look like {"my red brick": {"like": "stone", "colours": ["#A0523C", "#8E4632"]}}']
    for k,v in M.items():
        if not isinstance(v,dict) or v.get('like') not in BASE: g=difflib.get_close_matches(str(v.get('like') if isinstance(v,dict) else v),BASE,1);e.append(f'material "{k}": "like" must be one of the materials in PARTS.md'+(f'. Did you mean "{g[0]}"?' if g else ''));continue
        c=v.get('colours') or v.get('colors')
        if not isinstance(c,list) or not c or not all(hexok(q) for q in c): e.append(f'material "{k}": "colours" must be a list like ["#A0523C", "#8E4632"]. ./kit colour reads them off the picture');continue
        sf=BASE[v['like']][0];PAL[k]=('Glow' if sf.startswith('Glow') else sf,[lin(q) for q in c])
    return e
MATS={}
def materials():
    def s(name,rough,metal=0.,**k):
        if STYLE=='clean': k=dict(k,gstr=0.,bump=0.,moss=0.,dirt=0.,blots=.12);rough=max(rough,.55) if not metal else rough
        return kit.surf(name,rough,metal,**k)
    MATS.clear()
    MATS.update(Stone=s('Stone',.82,grain=14,gstr=.30,bump=.45,moss=.8),Rock=s('Rock',.88,grain=6,gstr=.5,bump=.8,moss=.5,dist=.05),Plaster=s('Plaster',.92,grain=9,gstr=.18,bump=.25,dirt=.7),Slate=s('SlateRoof',.60,grain=22,gstr=.35,bump=.35,moss=.4,dirt=.7),Mortar=s('Mortar',.95,dirt=.8),Wood=s('Wood',.62,grain=5,gstr=.55,bump=.5,streak=(9,9,1.1)),Gold=s('Gold',.32,1.,grain=9,gstr=.18,bump=.12,dirt=.7,spec=.5),Iron=s('Iron',.42,.85,grain=16,gstr=.35,bump=.35),Cloth=s('Cloth',.88,grain=120,gstr=.15,bump=.25,dirt=.45,sheen=.08,dist=.004),Glass=s('Glass',.12,0,dirt=.2,spec=.8),Leaf=s('Leaf',.75,grain=30,gstr=.3,bump=.2,dirt=.7),Straw=s('Straw',.92,grain=26,gstr=.7,bump=.8,dirt=.9,streak=(14,14,1.5)))
    m,n,L,b=kit.nodes('Glow');a=n.new('ShaderNodeAttribute');a.attribute_name='Col';[L.new(a.outputs['Color'],b.inputs[q]) for q in('Base Color','Emission Color')];b.inputs['Emission Strength'].default_value=1.6;MATS['Glow']=m
    m,n,L,b=kit.nodes('Fire');a=n.new('ShaderNodeAttribute');a.attribute_name='Col';[L.new(a.outputs['Color'],b.inputs[q]) for q in('Base Color','Emission Color')];b.inputs['Emission Strength'].default_value=.55;b.inputs['Roughness'].default_value=1.;MATS['Fire']=m
    for k,c in(('GlowY',(1,.52,.10,1)),('GlowG',(.05,.9,.30,1)),('GlowP',(.33,.14,1,1)),('GlowB',(.12,.40,1,1))):
        m,n,L,b=kit.nodes(k);b.inputs['Base Color'].default_value=c;b.inputs['Emission Color'].default_value=c;b.inputs['Emission Strength'].default_value=1.6;MATS[k]=m
SMOOTH={'Gold','Iron','Cloth','Fire'}
class Part:
    """collects one part's faces, sorted by surface"""
    def __init__(s,name): s.name=name;s.M={};s.B=[] # B: smooth inner solids, used to attach things
    def m(s,mat):
        k=mat if mat in MATS or mat in('Mortar',) else PAL[mat][0]
        if k not in s.M: s.M[k]=kit.Mesh(k,None)
        return s.M[k]
    def surf(s,V,F): s.B.append((np.asarray(V,float),[tuple(f) for f in F]))
def col(mat,flat=False): c=PAL[mat][1];return c[0] if flat else kit.pick(c)
def slab(P,f,lo,hi,mat,b=.014,jit=.0015):
    lo,hi=np.minimum(lo,hi),np.maximum(lo,hi)
    if (hi-lo).min()<=1e-4: return
    V,F=box(lo,hi,b,jit);P.m(mat).add(f(V),F,col(mat))
ident=lambda p:p
MOR=lin('#8E7246')
def bed(P,lo,hi,c=MOR,show=True):
    V,F=box(lo,hi,.003)
    if show: P.m('Mortar').add(V,F,c)
    P.surf(V,F)
def pal(mat):
    kit.STONE=PAL[mat][1] if PAL[mat][0] in('Stone','Rock') else PAL['stone'][1]
SIZE=dict(Slate=(.17,.14),Straw=(.085,.36),Wood=(.15,.22),Stone=(.30,.24),Rock=(.34,.28)) # width and height of one tile for each surface
RM='blue';RK=1. # the covering being laid now, and how big its tiles are
def tiles(mat,k=None):
    global RM,RK
    kit.SLATE=PAL[mat][1];RM=mat
    if k is not None: RK=k
def edge(d):
    """ridge material when no trim is asked for"""
    t=d['trim'] or d['tiles'];return t if d['trim'] or PAL[t][0] in('Wood','Gold','Iron') else None
# ---------------------------------------------------------------- walls
def cover(P,f,L,z0,z1,mat,closed=False,clip=None,size=1.,curved=False):
    """dress a wall surface f(u,z,out) of length L"""
    s=PAL[mat][0]
    if s in('Stone','Rock'): pal(mat);kit.masonry(P.m(mat),f,L,z0,z1,.17*size,(.26*size,.44*size),closed,clip=clip)
    elif s=='Wood':
        n=max(1,round(L/(.17*size)))
        for i in range(n):
            a,b=i*L/n,(i+1)*L/n;r=clip(a,b,(z0+z1)/2,0) if clip and clip.__name__=='u' else [(a,b)];top=z1
            if clip and clip.__name__!='u':
                zs=[z for z in np.linspace(z0,z1,40) if any(q[1]-q[0]>.02 for q in clip(a,b,z,z))];top=max(zs) if zs else z0
            if top-z0>.03: slab(P,f,(a+.004,z0,-.05),(b-.004,top,.0+kit.rng.normal()*.005),mat,.01)
    else:
        n=48 if closed or curved else 2;us=np.linspace(0,L,n)
        if clip:
            zs=np.linspace(z0,z1,24);V=[];F=[]
            for z in zs:
                r=clip(0,L,z,z);a,b=r[0] if r else (L/2,L/2);b=max(a,b);V+=[(a,z,0),(b,z,0)]
            F=[(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(zs)-1)];P.m(mat).add(f(np.array(V,float)),F,col(mat,True))
        else: V=np.array([(u,z,0) for z in(z0,z1) for u in us],float);P.m(mat).add(f(V),[(i,i+1,n+i+1,n+i) for i in range(n-1)],col(mat,True))
def tapered(a,b,z0,z1,t):
    """wall map whose top leans inward by t"""
    g,L=wall(a,b)
    def f(p):
        p=np.array(p,float);s=np.clip((p[:,1]-z0)/max(z1-z0,1e-6),0,1.05);p[:,0]=L/2+(p[:,0]-L/2)*(L-2*t*s)/L;p[:,2]=p[:,2]-t*s;return g(p)
    return f,L
def corners(x,y): return [((x[0],y[0]),(x[1],y[0])),((x[1],y[0]),(x[1],y[1])),((x[1],y[1]),(x[0],y[1])),((x[0],y[1]),(x[0],y[0]))]
def walls(P,d):
    x,y,z,m,t=d['x'],d['y'],d['z'],d['material'],d['top_inset'];w,q=x[1]-x[0],y[1]-y[0]
    if 2*t>=min(w,q): raise Bad(f"top_inset {t} is too big for a wall this narrow; use less than {min(w,q)/2:.2f}")
    for a,b in corners(x,y): f,L=tapered(a,b,z[0],z[1],t);cover(P,f,L,z[0],z[1],m,size=d['stone_size'])
    e=.03;V=[(px,py,pz) for pz,i in((z[0],0),(z[1],t)) for px,py in((x[0]+i+e,y[0]+i+e),(x[1]-i-e,y[0]+i+e),(x[1]-i-e,y[1]-i-e),(x[0]+i+e,y[1]-i-e))];F=[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7),(3,2,1,0)];P.m('Mortar').add(V,F,MOR if PAL[m][0]!='Wood' else col('darkwood',True));P.surf(V,F)
    if PAL[m][0] in('Stone','Rock') and min(w,q)-2*t>.5: # flat stones along the top edge, seen from above
        X0,X1,Y0,Y1=x[0]+t+.01,x[1]-t-.01,y[0]+t+.01,y[1]-t-.01;B=min(.34,(X1-X0)/2,(Y1-Y0)/2);zt=z[1]
        for lo,hi,ax in((X0,X1,0),(X0,X1,1),(Y0+B,Y1-B,2),(Y0+B,Y1-B,3)):
            k=max(1,round((hi-lo)/(.36*d['stone_size'])))
            if hi-lo<.05: continue
            for i in range(k):
                a,b=lo+(hi-lo)*i/k+.005,lo+(hi-lo)*(i+1)/k-.005;p0,p1={0:((a,Y0),(b,Y0+B)),1:((a,Y1-B),(b,Y1)),2:((X0,a),(X0+B,b)),3:((X1-B,a),(X1,b))}[ax];slab(P,ident,(*p0,zt-.05),(*p1,zt+.004),m,.01)
    if d['corner_stones']:
        pal(d['corner_stones']);h=.24*d['stone_size'];n=max(1,round((z[1]-z[0])/h));h=(z[1]-z[0])/n
        for (cx,cy) in((x[0],y[0]),(x[1],y[0]),(x[1],y[1]),(x[0],y[1])):
            sx,sy=1 if cx==x[0] else -1,1 if cy==y[0] else -1
            for j in range(n):
                i=t*(j+.5)/n;l1,l2=(.40,.24) if j%2 else (.24,.40);l1,l2=l1*d['stone_size'],l2*d['stone_size'];X,Y=cx+sx*i,cy+sy*i;slab(P,ident,(X-sx*.035,Y-sy*.035,z[0]+j*h+.004),(X+sx*l1,Y+sy*l2,z[0]+(j+1)*h-.004),d['corner_stones'],.022)
def prof(p,at=None):
    q=np.array(p,float)
    if q.ndim!=2 or q.shape[1]!=2 or len(q)<2 or (np.diff(q[:,0])<0).any(): raise Bad('"profile" must be a list of [height, radius] pairs going up, for example [[0,1.2],[0.5,1.0],[4,0.9]]')
    return q
def round_walls(P,d):
    q=prof(d['profile']);c=d['at'];m=d['material'];rf=lambda z:np.interp(z,q[:,0],q[:,1]);z0,z1=q[0,0],q[-1,0];rr=float(rf((z0+z1)/2));P.round=(c,rf)
    cover(P,cyl(c,rf,rr),2*math.pi*rr,z0,z1,m,True,size=d['stone_size']);M=kit.Mesh('t',None);lathe(M,(*c,0),[(max(.01,r-.03),z) for z,r in q],MOR,48);P.m('Mortar').add(M.V[0],M.F,MOR);P.surf(M.V[0],M.F)
    for zb in d['bands']: ring(P,dict(at=[*c,zb],r=float(rf(zb))+.01,size=.09,material='iron'))
# ---------------------------------------------------------------- roofs
def rows(P,f,V_,w,h,lo,hi):
    """tiles on a slope: f(across, down 0..1, out); lo/hi give the edges at each depth"""
    if RK<=0 or PAL[RM][0] not in SIZE:
        q=np.linspace(0,1,25);V=np.concatenate([f(np.array([[lo(t),t,.012],[(lo(t)+hi(t))/2,t,.012],[hi(t),t,.012]])) for t in q]);P.m(RM).add(V,[(3*i+j,3*i+3+j,3*i+4+j,3*i+1+j) for i in range(24) for j in(0,1)],col(RM,True));return
    w,h=[a*RK*b for a,b in zip(SIZE[PAL[RM][0]],(w/.17,h/.14))];n=max(2,int(round(V_/h)))
    for j in range(n):
        a,b=lo((j+.6)/n),hi((j+.6)/n);k=max(1,int(round((b-a)/w)));e=np.linspace(a,b,k+1)
        if j%2 and k>1: e=np.r_[a,(e[:-1]+e[1:])/2,b]
        slant=abs(lo(1.)-lo(0.))+abs(hi(1.)-hi(0.))>1e-3;t0,t1=max(0,j-.25)/n,min(1,(j+1)/n)
        if slant: e[0],e[-1]=min(lo(t0),lo(t1)),max(hi(t0),hi(t1))
        for iu,(u0,u1) in enumerate(zip(e[:-1],e[1:])):
            if u1-u0<.015: continue
            r=kit.rng.uniform(0,.12);V,F=box((u0+.004,j-.25,-.012),(u1-.004,j+1+r,.012),.006);t=np.clip((V[:,1]-j+.25)/1.25,0,1);V[:,2]+=.024*t+kit.rng.normal()*.002;V[:,1]=np.clip(V[:,1]/n,0,1.02)
            if slant and (iu<2 or iu>len(e)-4): q=np.clip(V[:,1],0,1);V[:,0]=np.clip(V[:,0],[lo(t_) for t_ in q],[hi(t_) for t_ in q])
            P.m(RM).add(f(V),F,kit.pick(kit.SLATE))
def slope(P,A,B,C,D,fl,mat,w=.17,h=.14,cl=0.):
    """a roof side: top edge A-B, bottom edge D-C (D under A), seen from outside with A on the left"""
    A,B,C,D=[np.array(p,float) for p in(A,B,C,D)];tiles(mat);X=norm(C-D);H=A[2]-D[2];mid=lambda v:v@X;run=((C+D)/2-(A+B)/2);run=run-X*(run@X);rl=math.hypot(run[0],run[1]);V_=math.hypot(rl,H);O=(A+B)/2;O=O-X*(O@X);out=norm(np.array([run[0]*H/max(rl,1e-6),run[1]*H/max(rl,1e-6),rl])) if rl>1e-6 else np.array([0,0,1.])
    lo=lambda s:float((A+(D-A)*s)@X);hi=lambda s:float((B+(C-B)*s)@X)
    def lift(p):
        s=np.clip(p[:,1],0,1.1);a=A@X+(D-A)@X*s;b=B@X+(C-B)@X*s;t=np.clip(abs(p[:,0]-(a+b)/2)/np.maximum((b-a)/2,.03),0,1);return cl*t**3*s**3
    def f(p): s=p[:,1];g=s if not fl else 1-(1-np.clip(s,0,1))**(1+fl)+np.clip(s-1,0,1)*.3;return O+p[:,[0]]*X+s[:,None]*np.array([run[0],run[1],0])-np.c_[0*s,0*s,g*H-(lift(p) if cl else 0)]+p[:,[2]]*out
    rows(P,f,V_,w,h,lo,hi)
    ss=np.linspace(0,1,9 if fl or cl else 2);k=11 if cl else 2;V=np.concatenate([f(np.array([[u,s,-.03] for u in np.linspace(lo(s),hi(s),k)])) for s in ss]);F=[(k*i+j,k*i+k+j,k*i+k+j+1,k*i+j+1) for i in range(len(ss)-1) for j in range(k-1)];P.m('Mortar').add(V,F,lin('#2A2320'));P.surf(V,F);return f,lo,hi
def trimline(P,Q,mat,r=.038):
    Q=np.asarray(Q,float);tube(P.m(mat),Q,r,col(mat,True),10)
def gable_roof(P,d):
    tiles(d['tiles'],d.get('tile_size',1.))
    x,y,z=d['x'],d['y'],d['z'];T=d['tiles']
    if d['ridge']=='x': g=lambda a,b,c:(a,b,c);a0,a1,b0,b1=*x,*y
    else: g=lambda a,b,c:(b,a,c);a0,a1,b0,b1=*y,*x
    m=(b0+b1)/2;e,r=z;S1=(g(a0,m,r),g(a1,m,r),g(a1,b0,e),g(a0,b0,e));S2=(g(a1,m,r),g(a0,m,r),g(a0,b1,e),g(a1,b1,e));slope(P,*S1,0,T);slope(P,*S2,0,T)
    tr=d['trim'];trimline(P,[g(a0-.03,m,r+.03),g(a1+.03,m,r+.03)],tr if PAL[tr][0]!='Slate' else 'iron',.042) if tr else [slab(P,ident,np.array(g(q,m-.07,r-.02)),np.array(g(q+.2,m+.07,r+.05)),T,.02) for q in np.arange(a0,a1-.1,.205)]
    for a in(a0,a1):
        for b in(b0,b1):
            beam(P,dict(zip(('from','to','size','material'),(g(a,m,r-.03),g(a,b,e-.03),.09,'wood'))))
            if tr: trimline(P,[g(a,m,r+.02),g(a,b,e+.02)],tr,.028)
    if d['gable']:
        i=d['overhang'];k=(r-e)/(m-b0);B0,B1=b0+i,b1-i;ze=e+k*i-.05;w=B1-B0
        for a,s in((a0+i,0),(a1-i,1)):
            p,q=(g(a,B0,0)[:2],g(a,B1,0)[:2]) if (s==1)==(d['ridge']=='x') else (g(a,B1,0)[:2],g(a,B0,0)[:2]);f,L=wall(p,q);cl=lambda u0,u1,za,zb,L=L,ze=ze,k=k:[(max(u0,max(0,((za+zb)/2-ze)/k)),min(u1,L-max(0,((za+zb)/2-ze)/k)))];cover(P,f,L,ze,ze+k*L/2-.03,d['gable'],clip=cl)
        n=[g(q,b,c) for q in(a0+i+.03,a1-i-.03) for b,c in((B0,ze),(B1,ze),(m,ze+k*w/2-.02))];F=[(0,1,2),(5,4,3),(0,3,4,1),(1,4,5,2),(2,5,3,0)];P.m('Mortar').add(n,F,MOR);P.surf(n,F)
    if d.get('porch_x'): porch(P,d)
def cross_roof(P,d):
    """two house roofs through each other: a gable on every side"""
    x,y,z=d['x'],d['y'],d['z'];w=d['wing'];cx=sum(x)/2;h=d['wing_height'] or z[1]-z[0]-.02;q={k:d[k] for k in('tiles','trim','gable','overhang','tile_size')}
    gable_roof(P,dict(q,x=x,y=d['y_main'] or y,z=z,ridge='x'));a=(x[1]-x[0])*w/2;m=d['wing_x'] if d['wing_x'] is not None else cx;gable_roof(P,dict(q,x=[m-a,m+a],y=y,z=[z[0]+d['wing_up'],min(z[0]+d['wing_up']+h,z[1]+.5)],ridge='y'))
def porch(P,d):
    """a small gable standing on the front (or back) slope of a bigger roof"""
    if not d['porch_x']: return
    if not d['porch_z']: raise Bad('porch_x also needs porch_z: [bottom, point] of the small triangle')
    y=d['y'];cy=sum(y)/2;s=d['porch_side'];o=d['porch_out'];Y=[y[0]-o,cy] if s=='front' else [cy,y[1]+o]
    if d['porch_z'][1]>d['z'][1]+.02: raise Bad('the point of the porch is higher than the main roof. Lower porch_z')
    gable_roof(P,dict(x=d['porch_x'],y=Y,z=d['porch_z'],ridge='y',tiles=d['tiles'],trim=d['trim'],gable=d['porch_gable'],overhang=.12,porch_x=None,tile_size=d['tile_size']))
    if d['porch_gable']!='plaster' or not d['porch_beams']: return
    (a,b),(e,r)=d['porch_x'],d['porch_z'];m=(a+b)/2;h=r-e;w=(b-a)/2;f=Y[0]+.12-.02 if s=='front' else Y[1]-.12+.02;t=min(.12,.11*h+.02)
    B=lambda p,q:beam(P,dict([('from',(p[0],f,p[1])),('to',(q[0],f,q[1])),('size',t),('material','darkwood')]))
    lo=e+.16*h;at=lambda z:w*(1-(z-e)/h)-.10
    B((m-at(lo),lo),(m+at(lo),lo));B((m,lo),(m,r-.22*h))
    for g in(1,-1): B((m+g*.04,lo+.06*h),(m+g*at(e+.46*h),e+.46*h))
def hip_roof(P,d):
    tiles(d['tiles'],d.get('tile_size',1.))
    x,y,z=d['x'],d['y'],d['z'];e,r=z;cx,cy=sum(x)/2,sum(y)/2;l=d['ridge_length'];w,q=x[1]-x[0],y[1]-y[0];ax=w>=q
    if l>max(w,q): raise Bad(f'ridge_length {l} is longer than the roof ({max(w,q):.2f})')
    R0,R1=((cx-l/2,cy,r),(cx+l/2,cy,r)) if ax else ((cx,cy-l/2,r),(cx,cy+l/2,r));a,b,c_,g=(x[0],y[0],e),(x[1],y[0],e),(x[1],y[1],e),(x[0],y[1],e);T,fl=d['tiles'],d['flare'];cl=d['corner_lift']
    S=[(R0,R1,b,a),(R1,R1,c_,b),(R1,R0,g,c_),(R0,R0,a,g)] if ax else [(R0,R0,b,a),(R0,R1,c_,b),(R1,R1,g,c_),(R1,R0,a,g)]
    for s in S:
        f,lo,hi=slope(P,*s,fl,T,cl=cl);u=np.linspace(0,1.,18);k=d['trim_size'];ev=d['eave'] or d['trim']
        if d['trim']: # a rib that gets broader towards the corner and ends in one smooth tip, turned up a little
            q=f(np.array([[lo(v),v,.03] for v in u]));t=q[-1]-q[-2];t[2]=max(t[2],0);t/=np.linalg.norm(t)+1e-9;e=.034*k;q=np.r_[q,[q[-1]+t*e*1.6+[0,0,e*.7],q[-1]+t*e*2.8+[0,0,e*2.]]];tube(P.m(d['trim']),q,np.r_[np.linspace(.75,1.25,18)*e,e*1.0,e*.35],col(d['trim'],True),10)
        if ev: trimline(P,f(np.array([[a,.995,-.065] for a in np.linspace(lo(1.),hi(1.),13)])),ev,.030*(k if ev==d['trim'] else 1.4))
    if d['trim'] and l>.05: trimline(P,[np.array(R0)+[0,0,.03],np.array(R1)+[0,0,.03]],d['trim'],.042*d['trim_size'])
    porch(P,d)
def cone_roof(P,d):
    c,r,(z0,z1),fl=d['at'],d['r'],d['z'],d['flare'];tiles(d['tiles'],d['tile_size'])
    if d['profile']:
        q=prof(d['profile'])[::-1];l=np.r_[0,np.cumsum(np.hypot(np.diff(q[:,0]),np.diff(q[:,1])))];l/=l[-1];K=kit.catmull(np.c_[q[:,1],q[:,0],0*l],np.linspace(0,1,60)) if len(q)>2 else np.c_[q[[0,-1]][:,1],q[[0,-1]][:,0],[0,0]];l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(K,axis=0),axis=1))];L=l[-1];l=l/L;rad=lambda s_:np.maximum(.012,np.interp(s_,l,K[:,0]));hgt=lambda s_:np.interp(s_,l,K[:,1]);r,z0,z1=float(q[-1,1]),float(q[-1,0]),float(q[0,0])
    else: L=math.hypot(z1-z0,r);rad=lambda s_:r*np.asarray(s_,float);hgt=lambda s_:z0+(z1-z0)*(1-np.asarray(s_,float))**(1+fl)
    def nrm(s_): e=.02;dr,dz=rad(np.minimum(s_+e,1.))-rad(np.maximum(s_-e,.0)),hgt(np.minimum(s_+e,1.))-hgt(np.maximum(s_-e,.0));m=np.hypot(dr,dz)+1e-9;return -dz/m,dr/m
    sf=PAL[RM][0];ss=np.linspace(1,.0,28)
    if RK>0 and sf in SIZE:
        tw,th_=SIZE[sf][0]*.94*RK,SIZE[sf][1]*.93*RK;n=max(3,int(round(L/th_)))
        for j in range(n):
            s1=(j+1)/n;k=max(7,int(round(2*math.pi*max(float(rad(s1)),float(rad((j+.3)/n)))/tw)))
            for i in range(k):
                t=(i+.5*(j%2))*2*math.pi/k;dt=math.pi/k*.965;V,F=box((-1,j-.3,-.010),(1,j+1+kit.rng.uniform(0,.12),.012),.006);S=np.clip(V[:,1],.02,n)/n;an=t+V[:,0]*dt;w=V[:,2]+.024*np.clip(V[:,1]-j+.3,0,1.4);no,nz_=nrm(S);q=rad(S)+w*no;P.m(RM).add(np.c_[c[0]+q*np.sin(an),c[1]-q*np.cos(an),hgt(S)+w*nz_],F,kit.pick(kit.SLATE))
    else: M=kit.Mesh('t',None);lathe(M,(*c,0),[(float(rad(s_)),float(hgt(s_))) for s_ in ss],0,56);P.m(RM).add(M.V[0],M.F,col(RM,True))
    M=kit.Mesh('t',None);lathe(M,(*c,0),[(max(.004,float(rad(s_))-.02),float(hgt(s_))-.02) for s_ in ss],MOR,40);P.m('Mortar').add(M.V[0],M.F,lin('#2A2320'));P.surf(M.V[0],M.F);zz=np.array([float(hgt(s_)) for s_ in ss]);rr=np.array([float(rad(s_)) for s_ in ss]);P.round=(c,lambda z:np.interp(z,zz,rr))
    if d['trim']: ring(P,dict(at=[*c,z0-.01],r=r+.01,size=.07,material=d['trim']))
    for i in range(int(d['ribs'])):
        t=2*math.pi*(i+d['rib_turn'])/d['ribs'];trimline(P,[np.array([c[0]+(float(rad(s_))+.03*float(nrm(s_)[0]))*math.sin(t),c[1]-(float(rad(s_))+.03*float(nrm(s_)[0]))*math.cos(t),float(hgt(s_))+.03]) for s_ in np.linspace(1.,.03,24)],d['trim'] or 'gold',.045)
def curved_roof(P,d):
    """a roof whose side outline is given point by point: bent, one side longer, rounded, stepped"""
    ax=d['ridge'];a0,a1=d['along'];T=d['tiles'];tiles(T,d['tile_size']);q=np.array(d['outline'],float);g=(lambda a,b,c:np.stack([a,b,c],-1)) if ax=='x' else (lambda a,b,c:np.stack([b,a,c],-1))
    if len(q)<3 or (np.diff(q[:,0])<=0).any(): raise Bad('"outline" needs 3 or more points [across, height] going from one lower edge over the top to the other, with across always growing')
    t=int(np.argmax(q[:,1]))
    if t in(0,len(q)-1): raise Bad('the highest point of "outline" must lie between the two lower edges. For a single slope use lean_to')
    def line(p):
        if d['bend'] and len(p)>2:
            l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];u=np.linspace(0,l[-1],40);sl=np.diff(p,axis=0)/np.diff(l)[:,None];m=np.r_[sl[:1],(sl[1:]+sl[:-1])/2,sl[-1:]];o=[]
            for k in u: i=min(len(l)-2,int(np.searchsorted(l,k,'right')-1));h=l[i+1]-l[i];x=(k-l[i])/h;o.append((2*x**3-3*x*x+1)*p[i]+(x**3-2*x*x+x)*h*m[i]+(3*x*x-2*x**3)*p[i+1]+(x**3-x*x)*h*m[i+1])
            p=np.array(o)
        return p
    LR=[line(q[:t+1][::-1]),line(q[t:])];mid=(a0+a1)/2;half=(a1-a0)/2;sag=d['sag'];dip=lambda a:-sag*(1-np.minimum(1,np.abs((a-mid)/half))**2);es=d['end_slope'];hb,ht=float(min(q[0,1],q[-1,1])),float(q[t,1]);inset=lambda h:es*np.clip((h-hb)/(ht-hb),0,1)
    if 2*es>=a1-a0: raise Bad('"end_slope" is too big: nothing would be left of the ridge')
    for i,K in enumerate(LR):
        sg=-1 if i==0 else 1;l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(K,axis=0),axis=1))];VL=l[-1];l=l/VL;D=np.gradient(K,l,axis=0);D/=np.linalg.norm(D,axis=1)[:,None]+1e-9
        flp=(1 if i==0 else -1)*(1 if ax=='x' else -1)
        def f(p,K=K,l=l,D=D,VL=VL,sg=sg,flp=flp):
            p=np.asarray(p,float);s_=np.clip(p[:,1],0,1);ov=np.clip(p[:,1]-1,0,1)*VL;b=np.interp(s_,l,K[:,0]);h=np.interp(s_,l,K[:,1]);db=np.interp(s_,l,D[:,0]);dh=np.interp(s_,l,D[:,1]);a=mid+flp*p[:,0]*(1-inset(h)/half);return g(a,b+ov*db-dh*sg*p[:,2],h+ov*dh+db*sg*p[:,2]+dip(a)*(1-.6*s_))
        rows(P,f,VL,.17,.14,lambda s_:-half,lambda s_:half);ss=np.linspace(0,1,17);uu=np.linspace(-half,half,9);V=np.concatenate([f(np.array([[u,s_,-.03] for u in uu])) for s_ in ss]);F=[(9*r+c,9*r+9+c,9*r+10+c,9*r+1+c) for r in range(16) for c in range(8)];P.m('Mortar').add(V,F,lin('#2A2320'));P.surf(V,F)
        for u in(-half,half):
            if d['trim']: trimline(P,f(np.array([[u,s_,.03] for s_ in ss])),d['trim'],.034)
            E=f(np.array([[u-(.03 if u>0 else -.03),s_,-.07] for s_ in ss]));tube(P.m('wood'),E,.05,col('wood',True),6)
        if d['trim']: trimline(P,f(np.array([[u,1.,.02] for u in uu])),d['trim'],.028)
    aa=np.linspace(a0-.02+es,a1+.02-es,9);top=LR[0][0];trimline(P,g(aa,0*aa+top[0],top[1]+dip(np.clip(aa,a0,a1))+.02),d['trim'] or edge(d) or T,.045)
    if es>0:
        top_=float(LR[0][0][1]);bl=lambda h:np.interp(h,LR[0][::-1][:,1],LR[0][::-1][:,0]);br=lambda h:np.interp(h,LR[1][::-1][:,1],LR[1][::-1][:,0]);L_=math.hypot(es,top_-hb)
        for a,sg in((a0,-1),(a1,1)):
            m=(sg==-1)==(ax=='x');o_=1 if not m else -1
            def fe(p,a=a,sg=sg,o_=o_): p=np.asarray(p,float);h=top_-(top_-hb)*p[:,1];return g(a-sg*es*(1-p[:,1])+sg*p[:,2]*(top_-hb)/L_,o_*p[:,0],h+p[:,2]*es/L_)
            hh=lambda s_:top_-(top_-hb)*min(1.,max(0.,s_));lo=(lambda s_:float(bl(hh(s_)))) if o_==1 else (lambda s_:-float(br(hh(s_))));hi=(lambda s_:float(br(hh(s_)))) if o_==1 else (lambda s_:-float(bl(hh(s_))))
            tiles(T,d['tile_size']);rows(P,fe,L_,.17,.14,lo,hi);ss=np.linspace(0,1,17);V=np.concatenate([fe(np.array([[lo(s_),s_,-.03],[hi(s_),s_,-.03]])) for s_ in ss]);F=[(2*i,2*i+2,2*i+3,2*i+1) for i in range(16)];P.m('Mortar').add(V,F,lin('#2A2320'));P.surf(V,F)
            for e_ in(lo,hi): trimline(P,fe(np.array([[e_(s_),s_,.03] for s_ in ss])),d['trim'] or T,.04)
    elif d['gable']:
        o=d['overhang'];B=np.concatenate([LR[0][::-1],LR[1][1:]]);k=(B[:,0]>=B[0,0]+o-1e-6)&(B[:,0]<=B[-1,0]-o+1e-6);B=B[k]
        if len(B)<3: raise Bad('"overhang" is too big for this roof')
        base=float(min(B[0,1],B[-1,1]))-.05
        for a,front in((a0+o,True),(a1-o,False)):
            dz=float(dip(a))*.8-.04;m=(front==(ax=='x'));y0,y1=float(B[0,0]),float(B[-1,0]);W=y1-y0
            pt=lambda b,a=a:tuple(g(np.float64(a),np.float64(b),np.float64(0)))[:2];w,L=wall(pt(y0),pt(y1)) if not m else wall(pt(y1),pt(y0));H=B[:,1]+dz
            def cl(u0,u1,za,zb,m=m,H=H):
                z=(za+zb)/2;ok=np.where(H>z)[0]
                if not len(ok): return [(W/2,W/2)]
                e0=np.interp(z,[H[ok[0]-1],H[ok[0]]],[B[ok[0]-1,0],B[ok[0],0]]) if ok[0]>0 else y0;e1=B[ok[-1],0] if ok[-1]==len(H)-1 else np.interp(z,[H[ok[-1]+1],H[ok[-1]]],[B[ok[-1]+1,0],B[ok[-1],0]]);lo,hi=(y1-e1,y1-e0) if m else (e0-y0,e1-y0);return [(max(u0,float(lo)),min(u1,float(hi)))]
            cover(P,w,L,base,float(H.max())-.02,d['gable'],clip=cl)
        for a in(a0+o+.03,a1-o-.09):
            pts=[tuple(g(np.float64(e),np.float64(b),np.float64(h))) for e in(a,a+.06) for b,h in [(B[0,0],base)]+[(b,h+float(dip(a))*.8-.05) for b,h in B]+[(B[-1,0],base)]];n=len(B)+2;F=[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]+[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)];P.m('Mortar').add(pts,F,MOR);P.surf(pts,F)
    if d['porch_x'] and ax=='x': porch(P,dict(d,y=[float(q[0,0]),float(q[-1,0])],z=[float(min(q[0,1],q[-1,1])),float(q[:,1].max())]))
def ngon(P,mat,A,B_):
    """solid between two copies of a flat outline"""
    n=len(A);V=np.concatenate([A,B_]);F=[tuple(range(n))[::-1],tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)];P.m(mat).add(V,F,col(mat,True));P.surf(V,F)
def outline_ok(q,k='points'):
    q=np.array(q,float)
    if len(q)<3: raise Bad(f'"{k}" needs 3 or more points to make a shape')
    ar=float(np.sum(q[:,0]*np.roll(q[:,1],-1)-np.roll(q[:,0],-1)*q[:,1]))/2
    if abs(ar)<1e-4: raise Bad(f'"{k}" makes a line, not a shape')
    return q if ar>0 else q[::-1]
def rounded(q): return kit.catmull(np.c_[np.r_[q,q[:1]],np.zeros(len(q)+1)],np.linspace(0,1,8*len(q)+1))[:-1,:2]
def shape(P,d):
    q=outline_ok(d['points']);q=rounded(q) if d['round'] else q;a,b=d['between'];mk=dict(front=lambda t:np.c_[q[:,0],0*q[:,0]+t,q[:,1]],side=lambda t:np.c_[0*q[:,0]+t,q],top=lambda t:np.c_[q,0*q[:,0]+t])[d['seen_from']];ngon(P,d['material'],mk(a),mk(b)) if d['seen_from']=='front' else ngon(P,d['material'],mk(a),mk(b))
def cutout(P,d,f):
    q=outline_ok(d['points']);q=rounded(q) if d['round'] else q;t=d['thick'];ngon(P,d['material'],f(np.c_[q,np.full(len(q),-.01)]),f(np.c_[q,np.full(len(q),t)]))
def sheet(P,q,mat,trim,k=1.):
    """one flat sheet of roof between any four corners: A, B the top edge seen from outside with A on the left, C under B, D under A"""
    A,B,C,D=[np.array(p,float) for p in q];tiles(mat,k);L=max(np.linalg.norm(B-A),np.linalg.norm(C-D));V_=(np.linalg.norm(D-A)+np.linalg.norm(C-B))/2;out=norm(np.cross((D+C-A-B),(B+C-A-D)))
    def f(p): p=np.asarray(p,float);a,t=(p[:,0]/L)[:,None],p[:,[1]];return (1-t)*((1-a)*A+a*B)+t*((1-a)*D+a*C)+p[:,[2]]*out
    rows(P,f,V_,.17,.14,lambda t:0.,lambda t:L)
    V,F=box((0,0,-.075),(L,1,-.03),.004);P.m('Wood').add(f(V),F,col('wood',True));P.surf(f(V),F) # boards underneath
    for u,v,w in((A,D,0),(B,C,0),(D,C,1),(A,B,1)):
        beam(P,{'from':u-out*.07,'to':v-out*.07,'size':.075,'material':'wood'})
        if trim: trimline(P,[u+out*.02,v+out*.02],trim,.034)
def lean_to(P,d):
    x,y,(e,r),h=d['x'],d['y'],d['z'],d['high'];sheet(P,{'back':((x[0],y[1],r),(x[1],y[1],r),(x[1],y[0],e),(x[0],y[0],e)),'front':((x[1],y[0],r),(x[0],y[0],r),(x[0],y[1],e),(x[1],y[1],e)),'left':((x[0],y[0],r),(x[0],y[1],r),(x[1],y[1],e),(x[1],y[0],e)),'right':((x[1],y[1],r),(x[1],y[0],r),(x[0],y[0],e),(x[0],y[1],e))}[h],d['tiles'],d['trim'],d['tile_size'])
def panel_roof(P,d):
    q=[np.array(p,float) for p in d['corners']]
    if len(q)!=4: raise Bad('"corners" needs exactly four points, going round the roof')
    i=max(range(4),key=lambda i:q[i][2]+q[(i+1)%4][2]);q=q[i:]+q[:i];n=np.cross(q[3]-q[0],q[1]-q[0])
    if abs(n[2])<1e-3: raise Bad('these four corners make an upright wall or a line, not a roof. Go round the edge in order')
    if n[2]<0: q=[q[1],q[0],q[3],q[2]]
    sheet(P,q,d['tiles'],d['trim'],d['tile_size'])
# ---------------------------------------------------------------- tops and floors
def battlements(P,d):
    x,y,z,m,n,t=d['x'],d['y'],d['z'],d['material'],d['n'],d['thick'];H=z[1]-z[0];zl=z[0]+H*.5;w=PAL[m][0]=='Wood'
    for i,(a,b) in enumerate(corners(x,y)):
        f,L=wall(a,b);k=n if i%2==0 else max(2,round(n*(y[1]-y[0])/(x[1]-x[0])));k=k if L>0 else 2
        cover(P,f,L,z[0],zl,m,size=.9);q=wall(a,b)[0](np.array([[0,z[0],-.03],[L,z[0],-.03],[L,z[0],-t],[0,z[0],-t],[0,zl,-.03],[L,zl,-.03],[L,zl,-t],[0,zl,-t]]));F=[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7),(3,2,1,0)];P.m('Mortar').add(q,F,col('darkwood',True) if w else MOR);P.surf(q,F);p=L/(k-.4)
        for j in range(k): slab(P,f,(j*p,zl+.004,-t),(min(L,j*p+.6*p),z[1]-(0 if w else .06),.004),m,.02);slab(P,f,(max(0,j*p-.02),z[1]-.06,-t-.02),(min(L,j*p+.6*p+.02),z[1],.025),m,.02)
def round_battlements(P,d):
    c,r,z,m,n,t=d['at'],d['r'],d['z'],d['material'],d['n'],d['thick'];zl=z[0]+(z[1]-z[0])*.5;f=cyl(c,lambda v:r+0*v,r);L=2*math.pi*r;cover(P,f,L,z[0],zl,m,True,size=.9);M=kit.Mesh('t',None);lathe(M,(*c,0),[(r-t,z[0]),(r-.03,z[0]),(r-.03,zl),(r-t,zl),(r-t,z[0]+.01)],MOR,48);P.m('Mortar').add(M.V[0],M.F[:-2],col('darkwood',True) if PAL[m][0]=='Wood' else MOR);P.surf(M.V[0],M.F[:-2]);P.round=(c,lambda v:r+0*v)
    for j in range(n):
        a=j*L/n
        for q in range(3): u=L/n*.6/3;slab(P,f,(a+q*u,zl+.004,-t),(a+(q+1)*u-.002,z[1],.004),m,.015)
def deck(P,d):
    x,y,z=d['x'],d['y'],d['z'];n=max(1,round((x[1]-x[0])/.19));w=(x[1]-x[0])/n;t=d['thick']
    for i in range(n): slab(P,ident,(x[0]+i*w+.004,y[0],z-t),(x[0]+(i+1)*w-.004,y[1],z+kit.rng.normal()*.004),d['material'],.01)
    V,F=box((x[0]+.02,y[0]+.02,z-t+.005),(x[1]-.02,y[1]-.02,z-.01),.002);P.surf(V,F)
def round_deck(P,d):
    c,r,z,t=d['at'],d['r'],d['z'],d['thick'];n=max(2,round(2*r/.19));w=2*r/n
    for i in range(n): a=-r+i*w;h=math.sqrt(max(.0004,r*r-max(abs(a),abs(a+w))**2 if abs(a+w/2)>w else r*r-w*w));slab(P,ident,(c[0]+a+.004,c[1]-h,z-t),(c[0]+a+w-.004,c[1]+h,z+kit.rng.normal()*.004),d['material'],.01)
    M=kit.Mesh('t',None);lathe(M,(*c,0),[(r,z-t),(r,z-.012)],col(d['material'],True),48);P.m(d['material']).add(M.V[0],M.F,col(d['material'],True));P.surf(M.V[0],M.F)
def arches(P,d):
    x,y,z,n,m,t=d['x'],d['y'],d['z'],d['n'],d['material'],d['thick'];pw=d['post'];zs=z[0];H=z[1]-z[0]
    for i,(a,b) in enumerate(corners(x,y)):
        f,L=wall(a,b);k=n if i%2==0 else(d['n_side'] or max(1,round(n*(y[1]-y[0])/(x[1]-x[0]))));bay=(L-pw)/k;r=(bay-pw)/2
        if r<=.02: raise Bad(f'{k} arches with posts {pw} wide do not fit in {L:.2f}; use a smaller "post" or fewer arches')
        r_=min(r,(H-d['top'])*.8);sp=z[1]-d['top']-r_
        for j in range(k+1): slab(P,f,(j*bay,zs,-t),(j*bay+pw,z[1],.0),m,.012)
        for j in range(k):
            c=j*bay+pw+r;q=np.linspace(0,math.pi,13)
            for u,v in zip(q[:-1],q[1:]):
                xa,xb=c-r*math.cos(u),c-r*math.cos(v);za,zb=sp+r_*math.sin(u),sp+r_*math.sin(v);V=[(xa,za,o) for o in(-t,0)]+[(xb,zb,o) for o in(-t,0)]+[(xa,z[1],o) for o in(-t,0)]+[(xb,z[1],o) for o in(-t,0)];F=[(1,3,7,5),(2,0,4,6),(0,2,3,1),(4,5,7,6)];V=f(np.array(V,float));P.m(m).add(V,F,col(m,True))
        bq=f(np.array([[0,zs,-.02],[L,zs,-.02],[L,z[1],-.02],[0,z[1],-.02]]));P.surf(bq,[(0,1,2,3)])
def round_arches(P,d):
    c,z,n,m,t=d['at'],d['z'],d['n'],d['material'],d['thick'];R=d['r'];f=cyl(c,lambda q:R+0*np.asarray(q),R);L=2*math.pi*R;pw=d['post'];H=z[1]-z[0];bay=L/n;r=(bay-pw)/2
    if r<=.02: raise Bad(f'{n} arches with posts {pw} wide do not fit round a circle of radius {R}; use a smaller "post" or fewer arches')
    r_=min(r,(H-d['top'])*.8);sp=z[1]-d['top']-r_
    for j in range(n):
        a=(j+.5)*bay-pw/2;slab(P,f,(a,z[0],-t),(a+pw,z[1],.0),m,.012);c_=(j+1)*bay;q=np.linspace(0,math.pi,13)
        for u,v in zip(q[:-1],q[1:]):
            xa,xb=c_-r*math.cos(u),c_-r*math.cos(v);za,zb=sp+r_*math.sin(u),sp+r_*math.sin(v);V=[(xa,za,o) for o in(-t,0)]+[(xb,zb,o) for o in(-t,0)]+[(xa,z[1],o) for o in(-t,0)]+[(xb,z[1],o) for o in(-t,0)];F=[(1,3,7,5),(2,0,4,6),(0,2,3,1),(4,5,7,6)];P.m(m).add(f(np.array(V,float)),F,col(m,True))
# ---------------------------------------------------------------- timber and loose pieces
def beam(P,d):
    a,b=np.array(d['from'],float),np.array(d['to'],float);L=np.linalg.norm(b-a)
    if L<.01: raise Bad('"from" and "to" are the same point')
    s=d['size'];s=(s,s) if np.ndim(s)==0 else s;x=(b-a)/L;n=np.cross(x,[0,0,1.]) if abs(x[2])<.95 else np.array([0,-1.,0]);n=norm(n-x*(n@x));u=np.cross(n,x);V,F=box((0,-s[0]/2,-s[1]/2),(L,s[0]/2,s[1]/2),.12*min(s),.0015);m=d['material'];Q=a+V[:,[0]]*x+V[:,[1]]*(u if abs(x[2])>=.95 else n)+V[:,[2]]*(n if abs(x[2])>=.95 else u);P.m(m).add(Q,F,col(m));P.surf(Q,F)
    if d.get('pointed'):
        t=min(s)*1.1;g=(u if abs(x[2])>=.95 else n)*s[0]/2;h=(n if abs(x[2])>=.95 else u)*s[1]/2;V=[b-x*.002+g*i+h*j for i,j in((1,1),(-1,1),(-1,-1),(1,-1))]+[b+x*t];P.m('Wood').add(V,[(0,1,4),(1,2,4),(2,3,4),(3,0,4),(3,2,1,0)],col('sharpwood') if PAL[m][0]=='Wood' else col(m))
def block(P,d):
    x,y,z,m=d['x'],d['y'],d['z'],d['material'];k=PAL[m][0]
    if d['stones'] and k in('Stone','Rock'):
        for a,b in corners(x,y): f,L=wall(a,b);cover(P,f,L,z[0],z[1],m,size=1.15)
        slab(P,ident,(x[0]+.03,y[0]+.03,z[0]),(x[1]-.03,y[1]-.03,z[1]-.01),m,.01)
    elif k=='Wood' and min(x[1]-x[0],z[1]-z[0])>.25:
        for a,b in corners(x,y): f,L=wall(a,b);n=max(1,round((z[1]-z[0])/.15));h=(z[1]-z[0])/n;[slab(P,f,(0,z[0]+i*h+.003,-.04),(L,z[0]+(i+1)*h-.003,.0),m,.008) for i in range(n)]
        slab(P,ident,(x[0]+.02,y[0]+.02,z[0]),(x[1]-.02,y[1]-.02,z[1]-.01),m,.01)
    else: slab(P,ident,(x[0],y[0],z[0]),(x[1],y[1],z[1]),m,.02)
    V,F=box((x[0],y[0],z[0]),(x[1],y[1],z[1]),.002);P.surf(V,F)
def solid(P,m,V,F,c=None): P.m(m).add(V,F,col(m,True) if c is None else c);P.surf(V,F)
def hull(P,d):
    """body of a car, boat, plane, machine: an outline seen from the side, narrower or wider with the height"""
    q=outline_ok(d['points']);z=q[:,1];lo,hi=z.min(),z.max();W=sorted([[float(a),float(b)] for a,b in d['widths']]) if d['widths'] else [[lo,d['width']],[hi,d['width']]];cx=d['middle'];n=len(q)
    if d['widths']: # extra points where the width changes its slope
        o=[]
        for i in range(n):
            a,b=q[i],q[(i+1)%n];o.append(a);ks=sorted([(w[0]-a[1])/(b[1]-a[1]) for w in W if min(a[1],b[1])+1e-4<w[0]<max(a[1],b[1])-1e-4]) if abs(b[1]-a[1])>1e-6 else [];o+=[a+(b-a)*k for k in ks]
        q=np.array(o);n=len(q)
    h=np.interp(q[:,1],[w[0] for w in W],[w[1] for w in W])/2;V=np.r_[np.c_[cx-h,q],np.c_[cx+h,q]]
    import mathutils
    T=mathutils.geometry.tessellate_polygon([[mathutils.Vector((0,a,b)) for a,b in q]]);ar=sum(q[i-1][0]*q[i][1]-q[i][0]*q[i-1][1] for i in range(n));F=[]
    for t in T:
        a,b,c=[q[i] for i in t];t=t if ((b-a)[0]*(c-a)[1]-(b-a)[1]*(c-a)[0])*1>0 else t[::-1];F+=[tuple(i+n for i in t),tuple(t[::-1])]
    F+=[(i,(i+1)%n,(i+1)%n+n,i+n) if ar>0 else (i+n,(i+1)%n+n,(i+1)%n,i) for i in range(n)];solid(P,d['material'],V,F)
def tube_part(P,d):
    """bent pipe with any number of sides, closed and rounded at its ends"""
    p=np.array(d['points'],float);k=int(d['sides']);Q=kit.catmull(p,np.linspace(0,1,1+int(d['bends'])*(len(p)-1))) if d['round'] and len(p)>2 else p;R=np.array(d['r'] if isinstance(d['r'],list) else [d['r']]*2,float);le=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))];r=np.interp(le/le[-1],np.linspace(0,1,len(R)),R);t0,t1=norm(Q[1]-Q[0]),norm(Q[-1]-Q[-2])
    if d['ends']=='dome': Q=np.r_[[Q[0]-t0*r[0]*.45],Q,[Q[-1]+t1*r[-1]*.45]];r=np.r_[r[0]*.55,r,r[-1]*.55]
    T=np.gradient(Q,axis=0);T/=np.linalg.norm(T,axis=1)[:,None];u=norm(np.cross(T[0],[0,1.,0] if abs(T[0][1])<.8 else [1.,0,0]));V=[]
    for i in range(len(Q)):
        u=norm(u-T[i]*(u@T[i]));v=np.cross(T[i],u);b=1/max(.6,abs(T[i]@norm(Q[min(i+1,len(Q)-1)]-Q[max(i-1,0)])));V+=[Q[i]+(u*math.cos(a)+v*math.sin(a))*r[i]*b for a in (np.arange(k)+.5)*2*math.pi/k]
    n=len(Q);F=[(i*k+j,i*k+(j+1)%k,(i+1)*k+(j+1)%k,(i+1)*k+j) for i in range(n-1) for j in range(k)]+[tuple(range(k))[::-1],tuple(range((n-1)*k,n*k))];solid(P,d['material'],np.array(V),F)
def dish(P,d):
    """shallow bowl that looks in any direction: antenna, lamp shade, shield, plate"""
    c=np.array(d['at'],float);n=norm(np.array(d['towards'],float));R=d['r'];dp=d['depth'] or R*.32;k=int(d['sides']);u=norm(np.cross(n,[0,0,1.] if abs(n[2])<.95 else [0,1.,0]));v=np.cross(n,u);t=max(.02,R*.05);rs=np.linspace(0,1,6)[1:];V=[c-n*dp]+[c-n*dp*(1-q*q)+(u*math.cos(a)+v*math.sin(a))*R*q for q in rs for a in np.arange(k)*2*math.pi/k];m=len(V);V=np.array(V);V=np.r_[V,V-n*t];F=[(0,1+j,1+(j+1)%k) for j in range(k)]+[(1+i*k+j,1+(i+1)*k+j,1+(i+1)*k+(j+1)%k,1+i*k+(j+1)%k) for i in range(4) for j in range(k)];G=[tuple(i+m for i in f[::-1]) for f in F]
    s_=np.cross(V[F[0][1]]-V[0],V[F[0][2]]-V[0])@n
    if s_<0: F,G=[f[::-1] for f in F],[f[::-1] for f in G]
    e=1+4*k;H=[(e+j,e+m+j,e+m+(j+1)%k,e+(j+1)%k) for j in range(k)];H=H if s_>0 else [f[::-1] for f in H];solid(P,d['material'],V,F+G+H)
    if d['arm']: tube(P.m(d['arm']),[c-n*dp*.9,c+n*R*.75],R*.05,col(d['arm'],True),8);ball(P.m(d['arm']),c+n*R*.78,R*.12,col(d['arm'],True),10)
def fronds(P,d):
    """crown of big single leaves: palm, fern, banana, agave"""
    c=np.array(d['at'],float);L=d['length'];n=int(d['count']);W=d['wide'] or L*.32;up,dr=d['rise'],d['droop'];m=d['material'];sh=np.array([.30,.85,1.,.88,.60,.03]);s_=np.linspace(0,1,6)
    for i in range(n):
        a=2*math.pi*(i+.25)/n+(.12*math.sin(i*2.7));k=1+.07*math.sin(i*4.1);o=np.array([math.sin(a),-math.cos(a),0]);w=np.array([math.cos(a),math.sin(a),0]);x=L*k*(s_-.12*s_**3);z=L*k*(up*1.6*s_-(up*1.6+dr)*s_**2);M=[c+o*x[j]+[0,0,z[j]] for j in range(6)];V=[]
        for j in range(6): h=W/2*sh[j];V+=[M[j]-w*h-[0,0,h*.55],M[j],M[j]+w*h-[0,0,h*.55]]
        V=np.array(V);t=max(.01,W*.05);V=np.r_[V,V-[0,0,t]];F=[]
        for j in range(5):
            for q in(0,1): b=3*j+q;F+=[(b,b+3,b+4,b+1),(b+18,b+19,b+22,b+21)]
            F+=[(3*j,3*j+18,3*j+21,3*j+3),(3*j+2,3*j+5,3*j+23,3*j+20)]
        F+=[(0,1,19,18),(1,2,20,19)];cc=PAL[m][1];solid(P,m,V,F,np.array(cc[i%len(cc)]))
def open_box(P,d):
    """bed of a cart, trough, open crate, coffin, boat-like tub"""
    x,y,z=d['x'],d['y'],d['z'];t=d['thick'];m=d['material'];n=max(1,int(d['boards']));fl=d['flare'];fz=z[0]+d['floor_height'];fh=d['front_height'];bh=d['back_height']
    nb=max(2,int(round((y[1]-y[0])/.32)))
    for i in range(nb): a,b=[y[0]+t*.5+(y[1]-y[0]-t)*k/nb for k in(i,i+1)];slab(P,ident,(x[0]+t*.5,a+.004,fz),(x[1]-t*.5,b-.004,fz+t),m,.01)
    def side(p0,p1,nx,ny,h):
        if h<=0: return
        k=max(1,int(round(n*h/(z[1]-z[0]))));L=math.hypot(p1[0]-p0[0],p1[1]-p0[1]);ux,uy=(p1[0]-p0[0])/L,(p1[1]-p0[1])/L
        for i in range(k):
            a,b=z[0]+h*i/k,z[0]+h*(i+1)/k;f=lambda q:np.c_[p0[0]+ux*q[:,0]+nx*(q[:,2]+fl*(q[:,1]-z[0])/(z[1]-z[0])),p0[1]+uy*q[:,0]+ny*(q[:,2]+fl*(q[:,1]-z[0])/(z[1]-z[0])),q[:,1]];slab(P,f,(-fl*b/(z[1]),a+.004,-t),(L+fl*b/(z[1]),b-.004,0),m,.012)
    H=z[1]-z[0];side((x[0],y[0]),(x[1],y[0]),0,-1,H if fh is None else fh);side((x[1],y[1]),(x[0],y[1]),0,1,H if bh is None else bh);side((x[1],y[0]),(x[1],y[1]),1,0,H);side((x[0],y[1]),(x[0],y[0]),-1,0,H)
def steps(P,d):
    x,y,z,n,t=d['x'],d['y'],d['z'],d['n'],d['high'];m=d['material']
    for i in range(n):
        h=z[0]+(z[1]-z[0])*(i+1)/n;q=i/n;X,Y=list(x),list(y)
        if t=='back': Y[0]=y[0]+(y[1]-y[0])*q
        elif t=='front': Y[1]=y[1]-(y[1]-y[0])*q
        elif t=='right': X[0]=x[0]+(x[1]-x[0])*q
        else: X[1]=x[1]-(x[1]-x[0])*q
        slab(P,ident,(X[0],Y[0],z[0]+(z[1]-z[0])*i/n),(X[1],Y[1],h),m,.018)
def chimney(P,d):
    (cx,cy),(w,q),z,m=d['at'],d['size'],d['z'],d['material'];x,y=(cx-w/2,cx+w/2),(cy-q/2,cy+q/2);walls(P,dict(x=x,y=y,z=[z[0],z[1]-.12],material=m,top_inset=0,corner_stones=None,stone_size=.8));slab(P,ident,(x[0]-.05,y[0]-.05,z[1]-.12),(x[1]+.05,y[1]+.05,z[1]-.02),m,.025);slab(P,ident,(x[0]+.08,y[0]+.08,z[1]-.06),(x[1]-.08,y[1]-.08,z[1]),'dark',.01)
def finial(P,d):
    if d['shape']=='fleur': return kit.finial(P.m(d['material']),d['at'],d['size']*1.25,col(d['material'],True))
    s=d['size'];lathe(P.m(d['material']),d['at'],[(r*s,z*s) for r,z in((.13,-.02),(.16,.03),(.10,.09),(.085,.16),(.13,.20),(.13,.24),(.085,.28),(.08,.52),(.12,.56),(.12,.60),(.075,.64),(.095,.72),(.05,.86),(.004,1.))],col(d['material'],True),20)
def sphere(P,d): ball(P.m(d['material']),d['at'],d['r'],col(d['material'],True),20)
def ring(P,d): x,y,z=d['at'];t=np.linspace(0,2*math.pi,56,endpoint=False);tube(P.m(d['material']),np.c_[x+d['r']*np.sin(t),y-d['r']*np.cos(t),np.full(56,z)],d['size']/2,col(d['material'],True),10,True)
def turned(P,d):
    q=prof(d['profile']);M=kit.Mesh('t',None);lathe(M,(*d['at'],0),[(max(.004,r),z) for z,r in q],0,32);P.m(d['material']).add(M.V[0],M.F,col(d['material'],True));P.surf(M.V[0],M.F);P.round=(d['at'],lambda z:np.interp(z,q[:,0],q[:,1]))
def barrel(P,d):
    (x,y,z),r,h=d['at'],d['r'],d['h'];R=lambda t:r*(.80+.20*np.sin(np.clip(t,0,1)*math.pi)**.8);n=14;ts=np.linspace(0,1,11);V0=[]
    for i in range(n): # bent boards, each a little rounded, so the lines between them are dark
        V=[];K=5
        for t in ts:
            for j in range(K): a=(i+.02+.96*j/(K-1))*2*math.pi/n;q=R(t)*(.965 if j in(0,K-1) else 1.);V.append((x+q*math.sin(a),y-q*math.cos(a),z+h*t))
        P.m(d['material']).add(V,[(K*i_+j,K*i_+j+1,K*i_+K+j+1,K*i_+K+j) for i_ in range(len(ts)-1) for j in range(K-1)],col(d['material']))
    M=kit.Mesh('t',None);lathe(M,(x,y,z),[(float(R(t))*.95,h*t) for t in ts],0,28);P.m('darkwood').add(M.V[0],M.F[:-2],lin('#2A1A0E'));P.surf(M.V[0],M.F)
    lathe(P.m(d['material']),(x,y,z),[(r*.77,h*.93),(r*.77,h*.955)],col(d['material'],True),24)
    for v in(.13,.33,.67,.87): t=np.linspace(0,2*math.pi,40,endpoint=False);w=.028*h;W=[(x+q*np.sin(a),y-q*np.cos(a),z+h*v+c) for a in t for q,c in((float(R(v))+.002,-w),(float(R(v))+.012,-w),(float(R(v))+.012,w),(float(R(v))+.002,w))];P.m('iron').add(W,[(4*i+j,4*((i+1)%40)+j,4*((i+1)%40)+(j+1)%4,4*i+(j+1)%4) for i in range(40) for j in range(4)],col('iron',True))
def sack(P,d):
    x,y,z=d['at'];s=d['size'];m=d['material'];M=kit.Mesh('t',None);lathe(M,(0,0,0),[(r*s,h*s) for r,h in((.22,0),(.40,.03),(.50,.16),(.50,.34),(.43,.52),(.28,.68),(.13,.76),(.09,.80),(.14,.86),(.20,.93),(.17,.95),(.02,.90))],0,26);V=M.V[0];a=np.arctan2(V[:,1],V[:,0]);k=1+.05*np.sin(3*a+x*9)+.035*np.sin(7*a+y*7)*np.clip(V[:,2]/s,0,1);V=np.c_[V[:,0]*k,V[:,1]*k,V[:,2]]+np.array([x,y,z]);P.m(m).add(V,M.F,col(m,True));P.surf(V,M.F);t=np.linspace(0,2*math.pi,20,endpoint=False);tube(P.m('lightwood'),np.c_[x+.10*s*np.cos(t),y+.10*s*np.sin(t),np.full(20,z+.80*s)],.018*s+.003,col('lightwood',True),6,True)
def fire(P,d):
    (x,y,z),r,h=d['at'],d['r'],d['h'];g=np.random.default_rng(3);M=P.m('Fire');C=[lin(q) for q in('#F0560E','#FF8A1E','#FFC63A')];m=d['material']
    if d['material']!='fire': M=P.m(m);C=[col(m,True)]*3
    if d['basket']:
        I=P.m('iron');k=col('iron',True);H=h*.42;t=np.linspace(0,2*math.pi,40,endpoint=False)
        for v,q in((0,.82),(.5,.96),(1,1.08)): tube(I,np.c_[x+r*q*np.sin(t),y-r*q*np.cos(t),np.full(40,z+H*v)],.055*r+.008,k,8,True)
        n=max(8,int(2*math.pi*r/.13))
        for i in range(n): a=2*math.pi*i/n;tube(I,[(x+r*q*math.sin(a),y-r*q*math.cos(a),z+H*v) for v,q in((-.03,.80),(.5,.97),(1.12,1.10))],.04*r+.006,k,6)
        M_=kit.Mesh('t',None);lathe(M_,(x,y,z),[(r*.80,-.01),(r*.80,.02)],0,24);P.m('iron').add(M_.V[0],M_.F,k)
    if d['wood']:
        for i in range(5): a=i*2*math.pi/5+.4;p=np.array([x+r*.75*math.sin(a),y-r*.75*math.cos(a),z+.05*h]);tube(P.m('darkwood'),[p,(x-r*.12*math.sin(a),y+r*.12*math.cos(a),z+.34*h)],.13*r,col('darkwood',True),8)
    for ring_,(n,q,lo,hi,w) in enumerate(((9,.62,.42,.72,.24),(6,.34,.62,.92,.25),(3,.12,.85,1.,.24))): # tongues: low red ones outside, tall yellow ones in the middle
        for i in range(n):
            a=2*math.pi*(i+.5*ring_+g.uniform(-.2,.2))/n;H=h*g.uniform(lo,hi);u=np.linspace(0,1,12);b=g.uniform(0,6);sw=.16*r*np.sin(u*4.5+b)*u;ax=x+(q*r*(1-.55*u))*math.sin(a)+sw*math.cos(a);ay=y-(q*r*(1-.55*u))*math.cos(a)+sw*math.sin(a);R=w*r*np.interp(u,[0,.22,.5,.8,1],[.75,1.,.72,.30,.02]);k=M.k;tube(M,np.c_[ax,ay,z+.04*h+u*H],R,C[ring_],9)
            if m=='fire': c0,c1=np.array(C[min(2,ring_+1)]),np.array(C[max(0,ring_-1)]);t=np.repeat(u,9)[:,None];M.C[-1]=np.ones((108,1))*c0*(1-t)+c1*t
def hanging_banner(P,d):
    x,y,z=d['at'];L=d['pole'];w,h=d['size'];pm=d['pole_material'];g=dict(right=(1.,0,0),left=(-1.,0,0),front=(0,-1.,0),back=(0,1.,0))[d['toward']];g=np.array(g);o=np.array([x,y,z],float);c=col(pm,True)
    if w>L: raise Bad(f'the cloth ({w} wide) is wider than its pole ({L} long)')
    k=.022+.012*w;tube(P.m(pm),np.array([o-g*.06,o,o+g*L,o+g*(L+.01),o+g*(L+k*1.2),o+g*(L+k*3),o+g*(L+k*6)]),[k,k,k,k*2.,k*2.1,k*1.7,.002],c,12)
    m=o+g*(L-w/2-.05*L-.02)-np.array([0,0,k+.02]);nrm=np.cross(g,[0,0,1.]) # hangs near the outer end
    if nrm[1]>0 or (nrm[1]==0 and nrm[0]<0): r_=-g
    else: r_=g
    n=np.cross(r_,[0,0,1.]);F=lambda sg:(lambda p:m+np.outer(np.asarray(p,float)[:,0],r_*sg)+np.outer(np.asarray(p,float)[:,1]-h,[0,0,1.])+np.outer(np.asarray(p,float)[:,2]-.05,n*sg));q=dict(d,size=[w,h]);banner(P,q,F(1))
    if d['sign']!='none': s=min(w*.80,h*.55);emblem(P,dict(size=s,shape=d['sign'],material=d['sign_material']),lambda p:F(-1)(np.asarray(p,float)*np.array([1,1,1.])+np.array([0,h*.54-s/2,.055])))
    for t in np.linspace(-.42,.42,4): p=m+r_*w*t;a=np.linspace(0,2*math.pi,14,endpoint=False);tube(P.m(pm),np.array([p+np.array([0,0,k+.01])+n*math.cos(b)*(k+.012)+np.array([0,0,1.])*math.sin(b)*(k+.016) for b in a]),.010,c,6,True)
def gate(P,d):
    x,y,z=d['at'];w,h=d['size'];m=d['material'];g,r=[np.array(q,float) for q in dict(front=((0,-1,0),(1,0,0)),back=((0,1,0),(-1,0,0)),right=((1,0,0),(0,1,0)),left=((-1,0,0),(0,-1,0)))[d['toward']]];f=lambda p:np.array([x,y,z],float)+np.outer(np.asarray(p,float)[:,0],r)+np.outer(np.asarray(p,float)[:,1],[0,0,1.])+np.outer(np.asarray(p,float)[:,2],g);k=d['leaves'];W=w/k;t=.05
    for i in range(k):
        a=-w/2+i*W+.008;b=a+W-.016;n=max(2,round((b-a)/d['board']))
        for j in range(n): slab(P,f,(a+(b-a)*j/n+.003,0,-t),(a+(b-a)*(j+1)/n-.003,h,t+kit.rng.normal()*.002),m,.008)
        slab(P,f,(a+.01,.01,-t*.6),(b-.01,h-.01,t*.6),'dark',.002)
        for v in(.24,.76):
            for s in(1,-1): slab(P,f,(a,h*v-.035,s*t),(b,h*v+.035,s*(t+.016)),d['straps'],.004);[ball(P.m(d['straps']),f(np.array([[u,h*v,s*(t+.016)]]))[0],.017,col(d['straps'],True)*1.4,8) for u in np.linspace(a+.05,b-.05,max(2,round((b-a)/.17)))]
    if k==2: [slab(P,f,(-.055,.02,q-.012),(.055,h+.02,q+.012),m,.006) for q in(t+.022,-t-.022)] # the board where the two leaves meet
    if d['posts']:
        e=d['post_size'];[beam(P,{'from':f(np.array([[q*(w/2+e/2),0,0]]))[0],'to':f(np.array([[q*(w/2+e/2),d['post_height'] or h*1.2,0]]))[0],'size':e,'material':d['posts'],'pointed':d['pointed']}) for q in(-1,1)]
    V,F=box((-w/2,0,-t),(w/2,h,t),.002);P.surf(f(V),F)
def railing(P,d):
    x,y,z=d['x'],d['y'],d['z'];m=d['material'];e=d['post'];H=z[1]-z[0];S=dict(front=((x[0],y[0]),(x[1],y[0])),back=((x[1],y[1]),(x[0],y[1])),left=((x[0],y[1]),(x[0],y[0])),right=((x[1],y[0]),(x[1],y[1])))
    for k,(a,b) in S.items():
        if k==d['open_side'] and not d['gap']: continue
        a,b=np.array(a,float),np.array(b,float);i=0 if k in('front','back') else 1;runs=[(a,b)]
        if k==d['open_side']:
            g0,g1=d['gap'];A,B=(a,b) if a[i]<b[i] else (b,a);p,q=A.copy(),A.copy();p[i],q[i]=g0,g1;runs=[r for r in((A,p),(q,B)) if r[1][i]-r[0][i]>e]
        for a,b in runs:
            L=np.linalg.norm(b-a);v=(b-a)/L;n=max(1,round(L/.75))
            for j in range(n+1): p=a+v*L*j/n;beam(P,{'from':(*p,z[0]),'to':(*p,z[1]+.03),'size':e,'material':m})
            for h in([.96,.12] if d['boards'] else [.96,.5]): beam(P,{'from':(*a,z[0]+H*h),'to':(*b,z[0]+H*h),'size':[e*.75,e*.85],'material':m})
            if d['boards']:
                n=max(1,round(L/(e*2.4)))
                for j in range(n): p=a+v*L*(j+.5)/n;beam(P,{'from':(*p,z[0]+H*.12),'to':(*p,z[0]+H*.93),'size':[e*1.15,e*.4] if i==0 else [e*.4,e*1.15],'material':m})
def rope(P,d): tube(P.m(d['material']),np.array(d['points'],float),d['size']/2,col(d['material'],True),8)
def ladder(P,d):
    a,b=np.array(d['from'],float),np.array(d['to'],float);L=np.linalg.norm(b-a);v=(b-a)/L;s=np.cross(v,[0,0,1.]) if abs(v[2])<.99 else np.array([1.,0,0]);s=norm(s) if d['across']=='auto' else dict(x=np.array([1.,0,0]),y=np.array([0,1.,0]))[d['across']];w=d['width']/2
    for q in(-1,1): beam(P,{'from':a+s*w*q,'to':b+s*w*q,'size':.07,'material':d['material']})
    for i in range(1,int(L/.22)): p=a+v*i*.22;beam(P,{'from':p-s*w,'to':p+s*w,'size':.045,'material':d['material']})
def logs(P,d):
    x,y,z,r=d['x'],d['y'],d['z'],d['r'];al=d['along'];lo,hi=(y if al=='x' else x);n=max(1,int((hi-lo)/(2*r)));R=max(1,int((z[1]-z[0]-2*r)/(1.73*r))+1);A=x if al=='x' else y
    for j in range(R):
        for i in range(max(1,n-j)):
            q=lo+r+(hi-lo-2*r*n)/2+i*2*r+j*r;h=z[0]+r+j*1.73*r;e=kit.rng.normal(size=2)*.04;p=[(A[0]+e[0],q,h),(A[1]+e[1],q,h)] if al=='x' else [(q,A[0]+e[0],h),(q,A[1]+e[1],h)];tube(P.m(d['material']),np.linspace(p[0],p[1],3),r*.97,col(d['material']),12);[tube(P.m('lightwood'),np.array([np.array(p[k])*1.,np.array(p[k])+(np.array(p[k])-np.array(p[1-k]))/np.linalg.norm(np.array(p[k])-np.array(p[1-k]))*.008]),r*.80,col('lightwood',True),12) for k in(0,1)]
def stone(P,c,s,m,seed=None,cut=9):
    """a faceted boulder"""
    r=kit.rng;import bmesh;N=r.normal(size=(cut+8,3));N/=np.linalg.norm(N,axis=1)[:,None];N[:,2]*=.8;D=r.uniform(.72,1.,len(N));n,k=22,15;t=np.linspace(0,2*math.pi,n,endpoint=False);ph=np.linspace(0,math.pi,k);V=np.array([(math.sin(p)*math.cos(a),math.sin(p)*math.sin(a),math.cos(p)) for p in ph for a in t]);q=np.maximum(V@N.T,1e-3);R=np.minimum(1.,(D/q).min(1));V=V*R[:,None]*np.asarray(s,float)/2+np.asarray(c,float);F=[(i*n+j,(i+1)*n+j,(i+1)*n+(j+1)%n,i*n+(j+1)%n) for i in range(k-1) for j in range(n)];C=np.array([kit.pick(PAL[m][1])]*len(V));P.m(m).add(V,F,C);P.surf(V,F)
def boulder(P,d): a=d['at'];stone(P,(a[0],a[1],a[2]+d['size'][2]*.42),np.array(d['size'])*[1.08,1.08,1.16],d['material'])
def standing_stone(P,d):
    c,(w,q,h),m=d['at'],d['size'],d['material'];r=kit.rng;n=9;ph=r.uniform(0,1);R=[(0,1.),(.18,1.02),(.40,.94),(.62,.80),(.80,.60),(.93,.34),(1.,.10)];lean=np.array([r.normal()*.05,r.normal()*.05]);rad=1+r.normal(size=n)*.06;G=[]
    for j,(z,k) in enumerate(R):
        a=(np.arange(n)+ph+(.5 if j%2 else 0))*2*math.pi/n;e=k*rad*(1+r.normal(size=n)*.035);G.append(np.c_[c[0]+w/2*e*np.sin(a)+lean[0]*w*z,c[1]-q/2*e*np.cos(a)+lean[1]*q*z,np.full(n,c[2]+h*z)+(r.normal(size=n)*.012*h if 0<j<6 else 0)])
    V=np.concatenate(G);F=[]
    for j in range(len(R)-1):
        for i in range(n):
            a,b,e,f=j*n+i,j*n+(i+1)%n,(j+1)*n+i,(j+1)*n+(i+1)%n;F+=[(a,b,e),(b,f,e)] if j%2==0 else [(a,b,f),(a,f,e)]
    F.append(tuple(range((len(R)-1)*n,len(R)*n)));Z=V[:,2]
    for t in F:
        t=list(t);zz=(Z[t].mean()-c[2])/h;moss=d['moss'] and r.uniform()<(.75 if zz<.22 else .45 if zz>.72 else .12);mm='mossrock' if moss else m;P.m(mm).add(V[t],[tuple(range(len(t)))],kit.pick(PAL[mm][1]))
    P.surf(V,F)
    if d['rune']!='none':
        o=np.array(c[:2],float);u=dict(front=(0,-1),back=(0,1),left=(-1,0),right=(1,0)).get(d['rune_side']) or tuple(o/(np.linalg.norm(o)+1e-9));u=np.array(u,float);T=np.array([-u[1],u[0]]);bv=BVHTree.FromPolygons(V.tolist(),F);s=min(w,q)*.26;g=col('greenglow',True)
        def on(L):
            K=[]
            for x,z in L:
                p=o+T*x+u*(w+q);hit=bv.ray_cast(Vector((*p,c[2]+h*.52+z)),Vector((-u[0],-u[1],0)));K.append(np.array(hit[0])+[*(u*.012),0] if hit[0] is not None else None)
            return [k for k in K if k is not None]
        th=np.linspace(0,2*math.pi,21)
        lines=[[(s*math.sin(a),s*math.cos(a)) for a in th],[(0,z) for z in np.linspace(-2.1*s,2.1*s,14)]] if d['rune']=='circle' else [[(0,1.3*s),(.4*s,.65*s),(.8*s,0),(.4*s,-.65*s),(0,-1.3*s),(-.4*s,-.65*s),(-.8*s,0),(-.4*s,.65*s),(0,1.3*s)]]
        for L in lines:
            K=on(L)
            if len(K)>2: tube(P.m('greenglow'),np.array(K),.016,g,6)
def rocks(P,d):
    x,y,z,m=d['x'],d['y'],d['z'],d['material'];s=d['size'];cx,cy=sum(x)/2,sum(y)/2;hx,hy=(x[1]-x[0])/2,(y[1]-y[0])/2;H=z[1]-z[0];r=kit.rng;n=d['n'] or int(np.clip(5*hx*hy*4/(s*s)*.55,6,160))
    M=kit.Mesh('t',None);lathe(M,(0,0,0),[(1.,0),(.86,.35),(.6,.68),(.02,.86)],0,24);V=M.V[0]*[hx*.9,hy*.9,H]+[cx,cy,z[0]];P.m('Mortar').add(V,M.F,PAL[m][1][1]);P.surf(V,M.F)
    for i in range(n):
        t=2*math.pi*i*.618;q=math.sqrt((i+.5)/n)*.93;h=(1-q**1.7)*H;k=s*r.uniform(.75,1.35);X,Y=cx+q*hx*math.cos(t),cy+q*hy*math.sin(t);k=min(k,2.2*min(hx,hy));stone(P,(np.clip(X,x[0]+k*.4,x[1]-k*.4) if k<2*hx else cx,np.clip(Y,y[0]+k*.4,y[1]-k*.4) if k<2*hy else cy,max(z[0]+k*.25,z[0]+h-k*.38)),(k,k*r.uniform(.8,1.1),k*r.uniform(.7,1.)),m)
def stakes(P,d):
    if d['at']: c,r=d['at'],d['r'];t=np.linspace(0,2*math.pi,200);L=np.c_[c[0]+r*np.sin(t),c[1]-r*np.cos(t)]
    else: L=np.array(d['points'],float)
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(L,axis=0),axis=1))];w=d['size'];n=max(1,round(s[-1]/w));z=d['z'];g=d['gap'];N=n+(0 if d['at'] else 1);Q=[];M=P.m(d['material']);T=P.m(d['tips'])
    if z[1]-z[0]<w*1.2: raise Bad('these stakes are wider than they are tall. Check "z" and "size"')
    for i in range(N):
        q=s[-1]*i/n;p=np.array([np.interp(q,s,L[:,k]) for k in(0,1)])
        if g and abs(p[0]-(g[0]+g[1])/2)<(g[1]-g[0])/2 and p[1]<(d['at'][1] if d['at'] else 1e9): Q.append(None);continue
        Q.append(p);e=kit.rng.normal()*.025;zc=z[1]-w*1.05+e;j=kit.rng.uniform(.96,1.03);lathe(M,(*p,0),[(w*.49*j,z[0]),(w*.475*j,(z[0]+zc)/2),(w*.47*j,zc),(w*.41,zc+w*.09)],col(d['material']),14)
        lathe(T,(*p,0),[(w*.455,zc+w*.03),(w*.27,zc+w*.52),(.005,z[1]+e)],col(d['tips']),7);V,F=box((p[0]-w/2,p[1]-w/2,z[0]),(p[0]+w/2,p[1]+w/2,z[1]-w*.5),.002);P.surf(V,F)
    dk=lin('#2B1A0E');B=P.m(d['band_material']);bc=col(d['band_material'],True)
    for i in range(N if d['at'] else N-1):
        p,q=Q[i],Q[(i+1)%N]
        if p is None or q is None: continue
        v=q-p;l=np.linalg.norm(v);v/=l;o=np.array([v[1],-v[0]]);f=lambda a,v=v,o=o,p=p:np.c_[p[0]+a[:,0]*v[0]+a[:,2]*o[0],p[1]+a[:,0]*v[1]+a[:,2]*o[1],a[:,1]]
        V,F=box((0,z[0],-.06*w),(l,z[1]-w*1.1,.06*w),.001);P.m('Mortar').add(f(V),F,dk) # dark behind the gaps, so the logs read one by one
        for h in d['bands']:
            for sd in(1,-1): V,F=box((-.012,h-.045,.47*w*sd-(.012 if sd<0 else 0)),(l+.012,h+.045,.47*w*sd+(.028 if sd>0 else -.016)),.004);B.add(f(V),F,bc);ball(B,f(np.array([[0,h,sd*(.47*w+.026)]]))[0],.020+.02*w,lin('#8C8C90'),8)
def wheel(P,d):
    c,r,w,m=np.array(d['at'],float),d['r'],d['width'],d['material'];ax=np.array([1.,0,0]) if d['axis']=='x' else np.array([0,1.,0]);u=np.cross(ax,[0,0,1.]);t=np.linspace(0,2*math.pi,48,endpoint=False);R=lambda a,q,o:c+u*math.cos(a)*q+np.array([0,0,1.])*math.sin(a)*q+ax*o
    if d['disc'] and not d['paddles']: # tyre with a full disc inside, as on a car
        k=int(d['sides']);t=(np.arange(k)+.5)*2*math.pi/k;ty=d['tyre'] or m;q=r*d['disc'];n=k;g=w*.10
        def lat(rs,os,mt):
            V=np.concatenate([[R(a,x,o) for a in t] for x,o in zip(rs,os)]);l=len(rs);F=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(l-1) for j in range(n)]+[tuple(range(n))[::-1],tuple(range((l-1)*n,l*n))];V=np.array(V)
            if np.cross(V[F[0][1]]-V[F[0][0]],V[F[0][3]]-V[F[0][0]])@(V[F[0][0]]-c)<0 and rs[0]<rs[1]: F=[f[::-1] for f in F]
            solid(P,mt,V,F)
        lat([r*.86,r,r,r*.86],[-w/2,-w/2+g,w/2-g,w/2],ty);lat([q*.94,q,q,q*.94],[-w/2-w*.05,-w/2+.01,w/2-.01,w/2+w*.05],m)
        if d['hub']: lat([q*.35,q*.4,q*.4,q*.35],[-w/2-w*.10,-w/2,w/2,w/2+w*.10],d['hub'])
        return
    if not d['paddles'] and (d['tyre'] or d['rim']): # a cart wheel: solid ring of wood, tyre round it, round hub
        ri=r*(1-(d['rim'] or .16));A_=lambda a,q,o:np.array([R(k,q,o) for k in a]);t=np.linspace(0,2*math.pi,56,endpoint=False);n=len(t)
        def band(q0,q1,h_,mt): V=np.concatenate([A_(t,q0,-h_),A_(t,q1,-h_),A_(t,q1,h_),A_(t,q0,h_)]);P.m(mt).add(V,[(i*n+j,i*n+(j+1)%n,((i+1)%4)*n+(j+1)%n,((i+1)%4)*n+j) for i in range(4) for j in range(n)],col(mt,True));P.surf(V,[(i*n+j,i*n+(j+1)%n,((i+1)%4)*n+(j+1)%n,((i+1)%4)*n+j) for i in range(4) for j in range(n)])
        ty=r*.05 if d['tyre'] else 0;band(ri,r-ty,w/2,m)
        if ty: band(r-ty,r,w/2+.004,d['tyre'])
        [beam(P,{'from':R(a,r*.1,0),'to':R(a,ri+.01,0),'size':(max(.03,r*.11),max(.03,w*.55)),'material':m}) for a in np.linspace(0,2*math.pi,d['spokes'],endpoint=False)+.2];hb=d['hub'] or m;tube(P.m(m),[c-ax*(w/2+.03),c+ax*(w/2+.03)],r*.2,col(m,True),20);tube(P.m(hb),[c-ax*(w/2+.07),c+ax*(w/2+.07)],r*.11,col(hb,True),16);return
    for o in((-w/2,w/2) if w>.15 else (0,)): tube(P.m(m),[R(a,r*.95,o) for a in t],r*.05+.015,col(m,True),8,True);tube(P.m(m),[R(a,r*.62,o) for a in t],r*.03+.01,col(m,True),8,True) if r>.5 else None;[beam(P,{'from':R(a,0,o),'to':R(a,r*.93,o),'size':r*.07+.02,'material':m}) for a in np.linspace(0,2*math.pi,d['spokes'],endpoint=False)]
    if d['paddles']:
        for a in np.linspace(0,2*math.pi,d['paddles'],endpoint=False): beam(P,{'from':R(a,r*.95,-w/2),'to':R(a,r*.95,w/2),'size':(r*.14,.05),'material':m})
    tube(P.m('iron'),[c-ax*(w/2+.06),c+ax*(w/2+.06)],r*.10+.02,col('iron',True),12)
AIM=dict(front=(0,-1.),back=(0,1.),left=(-1.,0),right=(1.,0))
def cannon(P,d):
    a=AIM[d['aim']];L=d['length'];e=math.radians(d['tilt']);o=np.array(d['at'],float)+[0,0,L*.34];v=norm([a[0]*math.cos(e),a[1]*math.cos(e),math.sin(e)]);s=np.array([-a[1],a[0],0]);m=d['material'];u=np.cross(s,v);r=L*.17
    pr=[(.0,-.50),(.5,-.50),(.95,-.42),(1.12,-.38),(1.12,-.32),(1.,-.30),(.86,.0),(.94,.02),(.94,.06),(.84,.08),(.78,.38),(1.02,.42),(1.08,.50),(.70,.50),(.62,.20),(.0,.20)];n=28;t=np.arange(n)*2*math.pi/n;V=np.array([o+v*z*L+(s*math.cos(q)+u*math.sin(q))*max(.003,k)*r for k,z in pr for q in t]);F=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(len(pr)-1) for j in range(n)];P.m(m).add(V,F,col(m,True));P.surf(V,F)
    f=np.array([*a,0]);b=np.array(d['at'],float)
    for q in(-1,1):
        p=b+s*q*r*1.45;beam(P,{'from':p-f*L*.42+[0,0,L*.16],'to':p+f*L*.30+[0,0,L*.16],'size':(L*.09,L*.20),'material':'wood'})
        for k in(-.30,.22): wheel(P,dict(at=p+f*L*k+s*q*L*.08+[0,0,L*.12],r=L*.12,width=.06,material='darkwood',axis='x' if abs(a[1]) else 'y',spokes=4,paddles=0,tyre=None,rim=0,hub=None))
def ballista(P,d):
    a=AIM[d['aim']];L=d['length'];b=np.array(d['at'],float);f=np.array([*a,0]);s=np.array([-a[1],a[0],0]);h=L*.42;B=lambda p,q,k,m='wood':beam(P,{'from':p,'to':q,'size':k*L,'material':m});Z=lambda z:np.array([0,0,z])
    for q in(-1,1): B(b+s*q*L*.22,b+Z(h),.07);B(b+f*L*.22*q,b+Z(h),.07)
    n=b+Z(h);B(n-f*L*.50,n+f*L*.48+Z(.02),.10)
    for q in(-1,1):
        t=n+f*L*.28;B(t,t+s*q*L*.20,.10);k=t+s*q*L*.18;B(k-Z(L*.12),k+Z(L*.12),.08,'darkwood');e=t+s*q*L*.58-f*L*.16;pts=[k,k+s*q*L*.20+f*L*.02,e];tube(P.m('wood'),kit.catmull(np.array(pts),np.linspace(0,1,14)),np.linspace(.045,.02,14)*L,col('wood',True),8);tube(P.m('cream'),[e,n-f*L*.18+Z(L*.06)],.008*L+.004,col('cream',True),6);ring_=np.linspace(-L*.09,L*.09,3);[tube(P.m('gold'),[k+Z(z)-s*.05*L,k+Z(z)+s*.05*L],.045*L,col('gold',True),8) for z in ring_[[0,2]]]
    tube(P.m('lightwood'),[n-f*L*.30+Z(L*.07),n+f*L*.52+Z(L*.07)],.016*L,col('lightwood',True),8);t=n+f*L*.52+Z(L*.07);tube(P.m('iron'),[t,t+f*L*.12],[.045*L,.002],col('iron',True),6)
    wheel(P,dict(at=n-f*L*.42+s*L*.10,r=L*.12,width=.05,material='wood',axis='x' if abs(a[1]) else 'y',spokes=6,paddles=0))
def flag(P,d):
    x,y,z=d['at'];h,(w,k)=d['pole'],d['size'];pm=d['pole_material'];tr=d['trim'];tube(P.m(pm),[(x,y,z),(x,y,z+h)],.022,col(pm,True),8);ball(P.m(pm),(x,y,z+h+.03),.05,col(pm,True));nu,nv=26,10;U,W=np.meshgrid(np.linspace(0,1,nu),np.linspace(-1,1,nv));V=np.stack([U*w,.06*np.sin(U*7)*U,z+h-.06-k/2+W*k/2*((1-.45*U) if d['tip']=='cut' else np.maximum(.015,1-U**1.25))+.05*np.sin(U*6)*U],-1).reshape(-1,3);V=flydir(d,V);F=[(i*nu+j,i*nu+j+1,(i+1)*nu+j+1,(i+1)*nu+j) for i in range(nv-1) for j in range(nu-1)];P.m(d['material']).add(V,F,col(d['material'],True));e=np.r_[V[:nu],V[-nu:][::-1]]
    if tr: tube(P.m(tr),e,.013,col(tr,True),6)
def flydir(d,V):
    x,y,_=d['at'];g,q=dict(right=(1,0),left=(-1,0),front=(-1,1),back=(1,1))[d['toward']];return np.c_[x+g*V[:,0],y+V[:,1],V[:,2]] if q==0 else np.c_[x+V[:,1],y+g*V[:,0],V[:,2]]
def _sign(P,d):
    if d['sign']=='none': return
    x,y,z=d['at'];h,(w,k)=d['pole'],d['size'];U=.34;c=flydir(d,np.array([[U*w,.06*math.sin(U*7)*U,z+h-.06-k/2+.05*math.sin(U*6)*U-k*.02]]))[0];n=np.array([0,1,0]) if d['toward'] in('left','right') else np.array([1,0,0]);ac=np.array([1,0,0]) if d['toward'] in('left','right') else np.array([0,1,0])
    for s in(1,-1): emblem(P,dict(size=k*.55,shape=d['sign'],material=d['sign_material']),lambda p,s=s:c+np.outer(np.asarray(p)[:,0]*s,ac)+np.outer(np.asarray(p)[:,1]-k*.275,[0,0,1])-np.outer(np.asarray(p)[:,2]*.4+.004,n*s))
def sun(P,d):
    c=np.array(d['at'],float);r=d['r'];ball(P.m('gold'),c,r*.42,col('gold',True),18)
    for i in range(12):
        t=i*math.pi/6;q=r*(1. if i%2==0 else .72);u=np.array([math.sin(t),0,math.cos(t)]);tube(P.m('gold'),[c+u*r*.36,c+u*q],[r*.13,.004],col('gold',True),6)
# ---------------------------------------------------------------- plants
def trunk(P,d):
    p=np.array(d['points'],float);u=np.linspace(0,1,6*len(p));Q=kit.catmull(p,u);r=np.linspace(d['r'][0],d['r'][1],len(u))*(1+.10*np.sin(u*31));tube(P.m(d['material']),Q,r,col(d['material'],True),11)
def _cards(P,C,N,s,m):
    r=kit.rng
    for c,n in zip(C,N):
        n=norm(n+r.normal(size=3)*.55);a=norm(np.cross(n,r.normal(size=3)));b=np.cross(n,a);k=s*r.uniform(.7,1.3);V=[c-a*k,c+b*k*.45+n*k*.12,c+a*k,c-b*k*.45+n*k*.12];P.m(m).add(np.array(V),[(0,1,2,3)],vary(kit.pick(PAL[m][1]),.12,.04)*(.62+.5*max(0,n[2]*.5+.5)))
def leaves(P,d):
    c,s,m=np.array(d['at'],float),np.array(d['size'],float)/2,d['material'];r=kit.rng;k=d['leaf'];cl=max(8,int(np.clip((s[0]*s[1]+s[1]*s[2]+s[0]*s[2])*9,8,60)));t=r.normal(size=(cl,3));t/=np.linalg.norm(t,axis=1)[:,None];ce=c+t*s*.70;R=s.mean()*.40
    M=kit.Mesh('t',None);ball(M,(0,0,0),1.,0,18);V=M.V[0]*s*.72+c;P.m(m).add(V,M.F,PAL[m][1][0]*.6);P.surf(M.V[0]*s*.95+c,M.F)
    for q in ce: n=int(np.clip(4.5*R*R*12.6/(k*k)*.5,30,420));v=r.normal(size=(n,3));v/=np.linalg.norm(v,axis=1)[:,None];_cards(P,q+v*np.minimum(R,s*.40)*r.uniform(.8,1.,(n,1)),v+t.mean(0)*.0,k,m)
def pine(P,d):
    (x,y),r,(z0,z1),m=d['at'],d['r'],d['z'],d['material'];n=d['layers'];H=z1-z0;g=kit.rng;M=kit.Mesh('t',None);lathe(M,(x,y,0),[(r*.6,z0+.05),(.02,z1-.05)],0,18);P.m(m).add(M.V[0],M.F,PAL[m][1][2]*.4)
    M=kit.Mesh('t',None);lathe(M,(x,y,0),[(r*.9,z0),(.02,z1)],0,18);P.surf(M.V[0],M.F)
    for j in range(n):
        q=j/n;R=r*(1-q)**.85+.03;zt=z0+H*q;h=H/n*1.9;b=max(6,int(15*R/r+5))
        for i in range(b):
            a=(i+g.uniform(-.3,.3)+.5*(j%2))*2*math.pi/b;l=R*g.uniform(.86,1.04);u=np.array([math.sin(a),-math.cos(a),0]);t=np.linspace(.12,1,max(4,int(l/.07)));p=np.array([x,y,zt])+u*(t*l)[:,None]+np.c_[0*t,0*t,h*.55*(1-t)**1.3];C=np.repeat(p,7,0)+g.normal(size=(7*len(p),3))*np.array([.05,.05,.03])*(R/r*.6+.5);_cards(P,np.minimum(C,[9e9,9e9,z1]),np.tile([0,0,1.],(len(C),1))+u*.5,.075+.03*r,m)
# ---------------------------------------------------------------- things fixed onto a wall
FACE=dict(front=(np.array([1.,0,0]),np.array([0,-1.,0])),back=(np.array([-1.,0,0]),np.array([0,1.,0])),right=(np.array([0,1.,0]),np.array([1.,0,0])),left=(np.array([0,-1.,0]),np.array([-1.,0,0])))
def attach(tgt,face,u,v0,v1,w,others=()):
    """map (right,up,out) onto the target part's surface; u is x on front/back, y on left/right"""
    X,N=FACE[face];ax=0 if face in('front','back') else 1;oa=1-ax;sg=X[ax]
    if hasattr(tgt,'round'):
        c,rf=tgt.round;du=u-c[ax]
        R0=float(rf((v0+v1)/2))
        if abs(du)>R0*.985: raise Bad(f"it is wider than, or off the edge of, '{tgt.name}' (radius {float(rf((v0+v1)/2)):.2f} there)")
        th0=math.asin(max(-1,min(1,du/R0))) # bend it round the wall, so that it keeps its shape near the edge too
        def f(p): z=v0+p[:,1];r=rf(z);th=th0+sg*p[:,0]/R0;o=r+p[:,2];V=np.zeros((len(p),3));V[:,ax]=c[ax]+o*np.sin(th);V[:,oa]=c[oa]+N[oa]*o*np.cos(th);V[:,2]=z;return V
        return f
    if not tgt.B: raise Bad(f"nothing can be fixed onto '{tgt.name}'; choose a wall, roof, block or beam")
    if not hasattr(tgt,'bvh'):
        V=[];F=[];k=0
        for a,b in tgt.B: V+=a.tolist();F+=[tuple(i+k for i in q) for q in b];k+=len(a)
        tgt.bvh=BVHTree.FromPolygons(V,F)
    def hit(a,z): p=np.zeros(3);p[ax]=a;p[oa]=N[oa]*60;p[2]=z;r=tgt.bvh.ray_cast(Vector(p),Vector(-N));return None if r[0] is None else r[0][oa]*N[oa]
    h=v1-v0;zs=(v0+h*.12,v0+h*.88);H=[[hit(u+q*w*.42,z) for q in(-1,0,1)] for z in zs];A=[max([k for k in r if k is not None],default=None) for r in H]
    if A[0] is None and A[1] is None:
        b=np.concatenate([a for a,_ in tgt.B]);lo,hi=b.min(0),b.max(0);raise Bad(f"there is no '{tgt.name}' behind it on the {face}. '{tgt.name}' covers {'x' if ax==0 else 'y'} {lo[ax]:.2f} to {hi[ax]:.2f}, z {lo[2]:.2f} to {hi[2]:.2f}; this is at {'x' if ax==0 else 'y'} {u:.2f}, z {v0:.2f} to {v1:.2f}")
    a,b=[A[i] if A[i] is not None else A[1-i] for i in(0,1)]
    if abs(a-b)>.9*h: a=b=max(a,b)
    push=0.
    for o in others: # a ledge or base in front of the wall must not cover the door
        if o is tgt or not o.B: continue
        if not hasattr(o,'bvh'):
            V=[];F=[];k=0
            for p_,q_ in o.B: V+=p_.tolist();F+=[tuple(i+k for i in q) for q in q_];k+=len(p_)
            o.bvh=BVHTree.FromPolygons(V,F)
        t0=tgt;tgt=o;g=[hit(u+q*w*.42,z) for q in(-1,0,1) for z in(v0+.07,v0+h*.3,v0+h*.6,v1-.02)];tgt=t0;g=[q for q in g if q is not None and max(a,b)<q<max(a,b)+.45]
        if g: m_=max([a,b]+g);push=max(push,m_-min(a,b));a=b=m_
    k=(b-a)/(zs[1]-zs[0]) if h>0 else 0
    def f(p): z=v0+p[:,1];V=np.zeros((len(p),3));V[:,ax]=u+sg*p[:,0];V[:,oa]=N[oa]*(a+(z-zs[0])*k+.03+p[:,2]);V[:,2]=z;return V
    f.push=push;return f
def archtop(w,h,arched,n=9):
    """half outline (x,z) of an opening, from bottom right over the top"""
    r=w/2
    if not arched: return [(r,0),(r,h),(-r,h),(-r,0)]
    t=np.linspace(0,math.pi,n);return [(r,0)]+[(r*math.cos(a),h-r+r*math.sin(a)) for a in t]+[(-r,0)]
def surround(P,f,w,h,arched,m,t,o=.07,sill=True):
    if arched:
        r=w/2;zs=h-r;n=max(5,int(round(math.pi*(r+t/2)/.17))|1)
        for i in range(n):
            a,b=i*math.pi/n,(i+1)*math.pi/n;V,F=box((a+.01,r,-.02),(b-.01,r+t,o),.012);P.m(m).add(f(np.c_[V[:,1]*np.cos(V[:,0]),zs+V[:,1]*np.sin(V[:,0]),V[:,2]]),F,col(m))
    else: zs=h;slab(P,f,(-w/2-t,h,-.02),(w/2+t,h+t,o+.01),m)
    k=max(1,round(zs/.24)) if PAL[m][0]!='Wood' else 1
    for q in(-1,1):
        for i in range(k): slab(P,f,(q*w/2,zs*i/k+.003,-.02),(q*(w/2+t*(1.25 if i%2 and k>1 else 1)),zs*(i+1)/k-.003,o),m)
    if sill: slab(P,f,(-w/2-t,-.07,-.02),(w/2+t,0,o+.03),m)
def panel(P,f,w,h,arched,m,o):
    q=archtop(w,h,arched,17);n=len(q);V=np.array([(a,b,o) for a,b in q]+[(0,h/2,o)]);P.m(m).add(f(V),[(n,i,i+1) for i in range(n-1)]+[(n,n-1,0)],col(m,True))
def door(P,d,f):
    w,h=d['size'];a=d['arched'];panel(P,f,w,h,a,'dark',.008)
    n=max(3,round(w/.13))
    if not d['open']:
        for i in range(n):
            x0,x1=-w/2+i*w/n,-w/2+(i+1)*w/n;xm=(x0+x1)/2;top=h if not a else h-w/2+math.sqrt(max(0,(w/2)**2-xm*xm));slab(P,f,(x0+.004,.0,.0),(x1-.004,top,.03+kit.rng.normal()*.003),d['material'],.006)
        for z in(.22,.68): slab(P,f,(-w/2+.02,h*z-.03,.02),(w/2-.02,h*z+.03,.05),'iron',.006);[ball(P.m('iron'),f(np.array([[x,h*z,.05]]))[0],.018,col('iron',True)*1.5,8) for x in np.linspace(-w*.4,w*.4,4)]
        t=np.linspace(0,2*math.pi,18,endpoint=False);tube(P.m('iron'),f(np.c_[w*.26+.05*np.sin(t),h*.45+.05*np.cos(t),np.full(18,.065)]),.011,col('iron',True),6,True)
    if d['frame']: surround(P,f,w,h,a,d['frame'],d['frame_width'],.08,False)
def lit(k): return k+'glow' if k+'glow' in PAL else k
def window(P,d,f):
    w,h=d['size'];a=d['arched'];m=lit(d['light']);panel(P,f,w,h,a,m,.010)
    if d['bars']=='lattice':
        for q in(1,-1):
            for k in np.arange(-(w+h),w+h,.13):
                t=np.linspace(0,h,60);x=q*(t*.8-h*.4)+k;top=h-w/2+np.sqrt(np.maximum(0,(w/2)**2-x*x)) if a else h;ok=(np.abs(x)<w/2)&(t<top)
                if ok.sum()>2: tube(P.m('iron'),f(np.c_[x[ok],t[ok],np.full(ok.sum(),.02)])[[0,-1]],.008,col('iron',True),5)
    elif d['bars']=='cross': slab(P,f,(-.02,0,0),(.02,h,.045),'wood',.006);slab(P,f,(-w/2,h*.5-.02,0),(w/2,h*.5+.02,.045),'wood',.006)
    if d['frame']: surround(P,f,w,h,a,d['frame'],d['frame_width'])
    if d['shutters']:
        sm=d['shutters'];sw=w*.48;e=d['frame_width']+.015 if d['frame'] else .02;nb=max(2,int(round(sw/.12)))
        for g in(-1,1):
            c=g*(w/2+e+sw/2)
            for i in range(nb): u=c-sw/2+sw*i/nb;slab(P,f,(u+.003,.01,0),(u+sw/nb-.003,h-.01,.05),sm,.008)
            for v in(.18,.82): slab(P,f,(c-sw/2+.01,h*v-.035,.05),(c+sw/2-.01,h*v+.035,.075),sm,.008)
def banner(P,d,f):
    w,h=d['size'];m=d['material'];st=d['end'];nu,nv=22,40;U,W=np.meshgrid(np.linspace(-1,1,nu),np.linspace(0,1,nv));lo=dict(point=lambda a:h*(1-.30*np.abs(a)),swallow=lambda a:h*(1-.20*(1-np.abs(a))),flat=lambda a:h+0*a)[st];y=lambda a,t:.05+.022*np.sin(a*5)*t;V=np.stack([U*w/2,h-W*lo(U),y(U,W)],-1).reshape(-1,3);P.m(m).add(f(V),[(i*nu+j,(i+1)*nu+j,(i+1)*nu+j+1,i*nu+j+1) for i in range(nv-1) for j in range(nu-1)],col(m,True))
    e=np.array([(-1,t) for t in np.linspace(0,1,16)]+[(a,1) for a in np.linspace(-1,1,23)[1:-1]]+[(1,t) for t in np.linspace(1,0,16)]);tr=d['trim'];rod=tr or 'wood';g=col(rod,True)
    if tr: tube(P.m(tr),f(np.stack([e[:,0]*w/2,h-e[:,1]*lo(e[:,0]),y(e[:,0],e[:,1])],1)),.016,g,8)
    tube(P.m(rod),f(np.array([[x,h,.06] for x in np.linspace(-w*.6,w*.6,6)])),.024,g,10);[ball(P.m(rod),f(np.array([[x,h,.06]]))[0],.042,g) for x in(-w*.62,w*.62)]
    if d['sign']!='none': s=min(w*.80,h*.55);emblem(P,dict(size=s,shape=d['sign'],material=d['sign_material']),lambda p:f(np.asarray(p,float)+np.array([0,h*.54-s/2,.045])))
def face_beam(P,d,f): raise NotImplementedError
def emblem(P,d,f):
    r=d['size']/2;m=d['material'];g=col(m,True);M=P.m(m)
    if d['shape']=='fleur': e=min(1,d['size']/.35);kit.fleur(M,lambda p:f(p*np.array([1,1,e])+np.array([0,r,.08*e-.03])),2*r,g,.06)
    else:
        t=np.linspace(0,2*math.pi,40,endpoint=False);O=lambda q,cx=0,cz=0:f(np.c_[cx+q*np.sin(t),r+cz+q*np.cos(t),np.full(40,.03)])
        if d['shape']=='circle': tube(M,O(r),.03*r+.012,g,8,True)
        elif d['shape']=='rune': tube(M,O(r),.022,g,8,True);[tube(M,O(r*.42,r*.38*math.sin(a),r*.38*math.cos(a)),.018,g,8,True) for a in(0,2.094,4.189)]
        elif d['shape']=='star':
            tube(M,O(r*.7),.016,g,8,True);[tube(M,f(np.array([[0,r,.03],[q*math.sin(a),r+q*math.cos(a),.03]])),[.05*r+.01,.003],g,6) for a,q in((k*math.pi/4,r if k%2==0 else r*.7) for k in range(8))]
def medallion(P,d,f):
    R=d['size']/2;w=min(.3*R,.12);k=max(8,int(round(2*math.pi*R/.17)));pal(d['ring']);g=lambda p:f(np.c_[p[:,1]*np.sin(p[:,0]),R+p[:,1]*np.cos(p[:,0]),p[:,2]])
    for i in range(k): slab(P,g,(i*2*math.pi/k+.012/R,R-w,-.02),((i+1)*2*math.pi/k-.012/R,R,.07),d['ring'],.01)
    t=np.linspace(0,2*math.pi,36,endpoint=False);V=np.r_[[[0,R,.015]],np.c_[(R-w)*np.sin(t),R+(R-w)*np.cos(t),np.full(36,.015)]];P.m(d['face_material']).add(f(V),[(0,(i+1)%36+1,i+1) for i in range(36)],col(d['face_material'],True))
    r=(R-w)*.86;emblem(P,dict(size=2*r,shape=d['shape'],material=lit(d['light'])),lambda p:f(np.asarray(p,float)+np.array([0,R-r,0])))
def lantern(P,d,f):
    h=d['size'];o=h*.42;w=h*.17;m=d['material'];g=col(m,True);M=P.m(m)
    def lt(mm,q,n=4,turn=math.pi/4):
        T=kit.Mesh('t',None);lathe(T,(0,0,0),[(a,b*h) for a,b in q],0,n);V=T.V[0];c,s=math.cos(turn),math.sin(turn);P.m(mm).add(f(np.c_[V[:,0]*c-V[:,1]*s,V[:,2],V[:,0]*s+V[:,1]*c+o]),T.F,col(mm,True))
    lt(lit(d['light']),[(w*.82,.09),(w*1.02,.50)]);lt(m,[(.01,.0),(w*1.3,.03),(w*1.3,.09),(w*.8,.09)]);lt(m,[(w*1.55,.49),(w*1.55,.53),(w*.45,.70),(.01,.74)])
    for a in range(4):
        q=a*math.pi/2+math.pi/4;tube(M,f(np.array([[w*1.0*math.sin(q),.07*h,o+w*1.0*math.cos(q)],[w*1.25*math.sin(q),.51*h,o+w*1.25*math.cos(q)]])),.022*h+.003,g,6)
    tube(M,f(np.array([[0,.72*h,o],[0,.95*h,o]])),.018*h+.003,g,6);tube(M,f(np.array([[0,.95*h,-.02],[0,.95*h,o*.6],[0,.95*h,o*1.15]])),.03*h+.003,g,8);tube(M,f(np.array([[0,.62*h,.0],[0,.70*h,o*.35],[0,.93*h,o*.75]])),.022*h+.003,g,8)
    slab(P,f,(-.06*h,.55*h,-.02),(.06*h,h,.03),m,.005)
def awning(P,d,f):
    w,h=d['size'];o=d['out'];n=10;t=np.linspace(0,1,8);V=np.array([(x,h*(1-s),o*s+.03) for s in t for x in np.linspace(-w/2,w/2,n+1)]);[P.m('cream' if i%2 else d['material']).add(f(V)[[j*(n+1)+i+k for j in range(8) for k in(0,1)]],[(2*j,2*j+2,2*j+3,2*j+1) for j in range(7)],col('cream' if i%2 else d['material'],True)) for i in range(n)]
# ---------------------------------------------------------------- the catalogue: what each part needs
R2,P2,P3,NUM,PTS='range','xy','xyz','number','points'
MATN='material'
CAT={}
def reg(name,fn,about,req,opt=None,face=False): CAT[name]=dict(fn=fn,about=about,req=req,opt=opt or {},face=face)
one=lambda *a:('one',a)
reg('walls',walls,'A box of wall with four sides. For a tower, use ONE of these for the whole wall: top_inset makes it narrower at the top (how far each side leans in), and corner_stones puts big stones of another material up the four corners. Example: material stone, corner_stones greystone.',dict(x=R2,y=R2,z=R2,material=MATN),dict(top_inset=(NUM,0),corner_stones=(MATN,None),stone_size=(NUM,1)))
reg('round_walls',round_walls,'A round tower or round base. profile is [height, radius] pairs from bottom to top.',dict(at=P2,profile='profile',material=MATN),dict(bands=('numbers',[]),stone_size=(NUM,1)))
PORCH=dict(porch_x=(R2,None),porch_z=(R2,None),porch_out=(NUM,.08),porch_side=(one('front','back'),'front'),porch_gable=(MATN,'plaster'),porch_beams=('yes/no',True))
reg('gable_roof',gable_roof,'A roof with two slopes and a ridge. For a small triangle over the door, also give porch_x and porch_z: the edges of the small triangle in the front picture. x and y are the outer edges of the roof, overhang included. z is [eave height, ridge height]. ridge says which way the ridge runs.',dict(x=R2,y=R2,z=R2,ridge=one('x','y'),tiles=MATN),dict(trim=(MATN,None),tile_size=(NUM,1),gable=(MATN,'plaster'),overhang=(NUM,.15),**PORCH))
reg('cross_roof',cross_roof,'Two house roofs crossing: use this when you see a triangle (gable) on the FRONT and also a triangle on the SIDE. One ridge runs left to right, the other front to back. x and y are the outer edges of the whole roof. z is [eave height, ridge height]. wing is how wide the front triangle is, compared with the whole roof (1 = full width, 0.4 = a porch).',dict(x=R2,y=R2,z=R2,tiles=MATN),dict(wing=(NUM,1.),wing_x=(NUM,None),wing_up=(NUM,0.),wing_height=(NUM,None),y_main=(R2,None),trim=(MATN,None),tile_size=(NUM,1),gable=(MATN,'plaster'),overhang=(NUM,.15)))
reg('hip_roof',hip_roof,'A roof sloping on all four sides. For a small triangle over the door, also give porch_x and porch_z: the edges of the small triangle in the front picture. With ridge_length 0 it is a pyramid with a point. flare 0 is straight, 0.6 sweeps up at the edges. corner_lift turns the four corners up by that much, like a pagoda (0.1 to 0.25). trim is the four ribs, trim_size 2 makes them twice as thick. eave is the material along the lower edge, if it is not the same as trim.',dict(x=R2,y=R2,z=R2,tiles=MATN),dict(ridge_length=(NUM,0),flare=(NUM,0),corner_lift=(NUM,0),trim=(MATN,None),trim_size=(NUM,1),eave=(MATN,None),tile_size=(NUM,1),**PORCH))
reg('cone_roof',cone_roof,'A round pointed roof. flare above 0 sweeps up at the edge, -0.5 makes a dome. For an onion, a bell or any other round shape give profile: [height, radius] pairs from the lower edge up. ribs is the number of straight strips running from the edge up to the point (count them in the top view), 0 if there are none.',dict(at=P2,r=NUM,z=R2,tiles=MATN),dict(profile=('profile',None),flare=(NUM,0),ribs=(NUM,0),rib_turn=(NUM,0),trim=(MATN,None),tile_size=(NUM,1)))
reg('curved_roof',curved_roof,'A roof with any side outline: bent slopes, one slope longer than the other, a round top, a broken slope. along is where it starts and ends in the direction of the ridge. outline is a list of [across, height] points from one lower edge, over the top, to the other: if ridge is "x" read them off the SIDE picture (across is y), if ridge is "y" off the FRONT picture (across is x). 5 to 9 points. bend true makes smooth curves through them, false straight pieces. sag makes the ridge hang down in the middle by that much. end_slope 0 leaves an upright triangle wall at both ends; above 0 the ends slope too and get tiles, and the ridge is shorter than the lower edge by that much at each end.',dict(ridge=one('x','y'),along=R2,outline='flat',tiles=MATN),dict(bend=('yes/no',True),sag=(NUM,0),end_slope=(NUM,0),trim=(MATN,None),tile_size=(NUM,1),gable=(MATN,'plaster'),overhang=(NUM,.15),**PORCH))
reg('lean_to',lean_to,'A roof with one slope. high says which side is the high side.',dict(x=R2,y=R2,z=R2,high=one('front','back','left','right'),tiles=MATN),dict(trim=(MATN,None),tile_size=(NUM,1)))
reg('panel_roof',panel_roof,'One flat sheet of roof between any four corners. Use it when a small roof slopes two ways at once (down to the left AND down to the front). corners goes round the edge in order, each [x, y, z]: read x and y off the top picture, z off the front and side.',dict(corners=PTS,tiles=MATN),dict(trim=(MATN,None),tile_size=(NUM,1)))
reg('battlements',battlements,'A square ring of wall with teeth on top. n is how many teeth you can count on the front.',dict(x=R2,y=R2,z=R2,n='count',material=MATN),dict(thick=(NUM,.22)))
reg('round_battlements',round_battlements,'A round ring of wall with teeth on top. n is how many teeth go all the way round.',dict(at=P2,r=NUM,z=R2,n='count',material=MATN),dict(thick=(NUM,.22)))
reg('arches',arches,'An open gallery you can see through: four sides of posts with round arches between them. n is how many arches on the front.',dict(x=R2,y=R2,z=R2,n='count',material=MATN),dict(n_side=('count',None),post=(NUM,.16),top=(NUM,.10),thick=(NUM,.14)))
reg('deck',deck,'A flat plank floor. z is the height of the top surface.',dict(x=R2,y=R2,z=NUM),dict(thick=(NUM,.10),material=(MATN,'wood')))
reg('round_deck',round_deck,'A round plank floor. z is the height of the top surface.',dict(at=P2,r=NUM,z=NUM),dict(thick=(NUM,.10),material=(MATN,'wood')))
reg('beam',beam,'A straight piece of timber (or stone) between two points: posts, rails, braces, crane arms. pointed true sharpens the "to" end, for gate posts and stakes.',{'from':P3,'to':P3,'size':'size'},dict(pointed=('yes/no',False),material=(MATN,'wood')))
reg('shape',shape,'A solid of ANY outline, for things no other part can make: a carved bracket, a curved beam, a dragon head, a sign board. points go round the outline in order. seen_from front: points are [x, z] and between is [y, y]. side: points are [y, z] and between is [x, x]. top: points are [x, y] and between is [z, z]. round true makes a smooth curve through the points.',dict(points='flat',between=R2,seen_from=one('front','side','top'),material=MATN),dict(round=('yes/no',False)))
reg('hull',hull,'A closed body with a slanted or stepped outline: car, truck cab, boat, plane, machine. points is its outline seen from the side, [y, z] in order (front = small y). width is how wide it is; if it is narrower at the top, give widths instead: [[height, width], ...]. Slanted windows on it: cutout with \"on\" this hull.',dict(points='flat',material=MATN),dict(width=(NUM,1.),widths=('profile',None),middle=(NUM,0)))
reg('tube',tube_part,'A bent pipe or stem through a list of points [x, y, z]: cactus arm, bumper, handle, pipe, hose, horn, segmented palm trunk. r is one thickness or a list along its length ([0.2, 0.15] or bulges [0.2, 0.17, 0.2, 0.16]). sides 6 to 8 with bends 1 looks low-poly, sides 16 with bends 6 smooth. round false keeps sharp bends. ends: dome or flat.',dict(points=PTS,r='radii',material=MATN),dict(sides=('count',12),bends=('count',5),round=('yes/no',True),ends=(one('dome','flat'),'dome')))
reg('dish',dish,'A shallow round bowl that looks in any direction: antenna dish, lamp shade, shield, plate. at is the middle of its rim, towards the direction it opens to, as [x, y, z] (up to the front: [0, -1, 1]). arm is the material of a rod with a knob in the middle.',dict(at=P3,r=NUM,towards=P3,material=MATN),dict(depth=(NUM,None),arm=(MATN,None),sides=('count',20)))
reg('fronds',fronds,'A crown of big single leaves that arch out from one point: palm, fern, banana plant, agave. at is the point where they meet. length of one leaf, wide its width. rise is how far the leaves go up first (0 to 0.6), droop how far the tips hang below the middle (0 to 1), both as parts of the length. Give the material two or three greens, the leaves take turns. Not leaves: those are bushy clumps.',dict(at=P3,length=NUM,material=MATN),dict(count=('count',7),wide=(NUM,None),rise=(NUM,.3),droop=(NUM,.4)))
reg('open_box',open_box,'A box of boards that is OPEN at the top, with a floor inside: the bed of a cart, a trough, an open crate, a stall counter. Never use walls or block for these: they are closed on top. front_height and back_height are measured from the bottom of the box (not from the ground); 0 leaves that side open. boards is the number of boards one above the other. flare leans the sides outwards.',dict(x=R2,y=R2,z=R2,material=MATN),dict(boards=('count',3),thick=(NUM,.08),floor_height=(NUM,.0),front_height=(NUM,None),back_height=(NUM,None),flare=(NUM,0)))
reg('block',block,'A plain box: crate, plinth, ledge, stone slab, band around a wall. stones true shows single stones: use it for the stone foot of a building.',dict(x=R2,y=R2,z=R2,material=MATN),dict(stones=('yes/no',False)))
reg('steps',steps,'Stairs. high says which side is the top.',dict(x=R2,y=R2,z=R2,n='count',high=one('front','back','left','right')),dict(material=(MATN,'stone')))
reg('chimney',chimney,'A chimney. at is its middle, size is [width, depth].',dict(at=P2,size=P2,z=R2),dict(material=(MATN,'stone')))
reg('finial',finial,'Spike for the top of a roof. size is its full height. point is a plain spike, fleur has a lily on top.',dict(at=P3,size=NUM),dict(shape=(one('point','fleur'),'point'),material=(MATN,'gold')))
reg('flag',lambda P,d:(flag(P,d),_sign(P,d))[0],'A pole with a flying flag. at is the foot of the pole, size is [length, height] of the cloth. tip point makes it run out into a point. trim is its edge, sign is what is drawn on it.',dict(at=P3,pole=NUM,size=P2),dict(toward=(one('left','right','front','back'),'right'),pole_material=(MATN,'gold'),trim=(MATN,None),sign=(one('none','fleur','circle','star','rune'),'none'),sign_material=(MATN,'gold'),tip=(one('cut','point'),'cut'),material=(MATN,'bluecloth')))
reg('hanging_banner',hanging_banner,'A banner that hangs straight down from a pole sticking out sideways (from a tower, post or roof). at is where the pole comes out, pole is how long it is, toward is the way it points. size is [width, height] of the cloth, and it hangs near the outer end. The sign is on both sides.',dict(at=P3,pole=NUM,size=P2),dict(toward=(one('left','right','front','back'),'right'),end=(one('point','swallow','flat'),'swallow'),trim=(MATN,'gold'),sign=(one('none','fleur','circle','star','rune'),'none'),sign_material=(MATN,'gold'),pole_material=(MATN,'gold'),material=(MATN,'bluecloth')))
reg('sun',sun,'The golden sun of the chapel.',dict(at=P3,r=NUM))
reg('sphere',sphere,'A ball: orb, lantern light, cannonball, knob.',dict(at=P3,r=NUM,material=MATN))
reg('ring',ring,'A level hoop: iron band, gold trim around a tower.',dict(at=P3,r=NUM,size=NUM),dict(material=(MATN,'gold')))
reg('turned',turned,'Anything round like a vase: cauldron, still, pot, brazier, pillar, bell. profile is [height, radius] pairs from bottom to top.',dict(at=P2,profile='profile',material=MATN))
reg('fire',fire,'Real flames: for a campfire, a fire bowl, a torch or a forge. at is the middle of its bottom, r how wide (half), h how tall the flames are. basket true puts an iron basket around it. wood true puts burning logs under it. Never use a glowing ball or cone for a fire.',dict(at=P3,r=NUM,h=NUM),dict(basket=('yes/no',False),wood=('yes/no',True),material=(MATN,'fire')))
reg('sack',sack,'A round full sack, tied at the top. at is the middle of its bottom, size is its height.',dict(at=P3,size=NUM),dict(material=(MATN,'sackcloth')))
reg('barrel',barrel,'A barrel standing up. at is the middle of its bottom.',dict(at=P3,r=NUM,h=NUM),dict(material=(MATN,'wood')))
reg('rope',rope,'Rope, chain or pipe through a list of points.',dict(points=PTS),dict(size=(NUM,.05),material=(MATN,'lightwood')))
reg('ladder',ladder,'A ladder. across says which way the rungs run.',{'from':P3,'to':P3},dict(width=(NUM,.4),across=(one('auto','x','y'),'auto'),material=(MATN,'wood')))
reg('logs',logs,'A stack of round logs. They must not be inside a solid block: build a shed from thin blocks (two sides, a back, a roof) and leave its front open. along says which way they lie, r is the radius of one log.',dict(x=R2,y=R2,z=R2,r=NUM,along=one('x','y')),dict(material=(MATN,'wood')))
reg('round_arches',round_arches,'An open ROUND gallery you can see through: posts in a circle with round arches between them. n is how many arches all the way round (you see about half of them from the front). Put a round_deck or ring below it, and nothing solid behind it.',dict(at=P2,r=NUM,z=R2,n='count',material=MATN),dict(post=(NUM,.16),top=(NUM,.10),thick=(NUM,.14)))
reg('boulder',boulder,'One rock. at is the middle of its bottom, size is [width, depth, height].',dict(at=P3,size=P3),dict(material=(MATN,'rock')))
reg('standing_stone',standing_stone,'One tall rough rock standing on its end, narrow at the top, with moss. at is the middle of its bottom (z 0 for the ground), size is [width, depth, height]. rune draws a glowing green sign on it, on the side that looks away from the building.',dict(at=P3,size=P3),dict(material=(MATN,'greystone'),moss=('yes/no',True),rune=(one('none','circle','diamond'),'none'),rune_side=(one('out','front','back','left','right'),'out')))
reg('rocks',rocks,'A heap of rocks filling the box x, y, z, highest in the middle. size is the size of one rock.',dict(x=R2,y=R2,z=R2),dict(size=(NUM,.5),n=('count',None),material=(MATN,'rock')))
reg('gate',gate,'A gate or double door that stands by itself in a fence: upright boards with iron straps, seen from both sides. at is the middle of its bottom, size is [width, height] of the opening. posts gives it a post on each side.',dict(at=P3,size=P2),dict(toward=(one('front','back','left','right'),'front'),leaves=('count',2),board=(NUM,.16),straps=(MATN,'iron'),posts=(MATN,'wood'),post_size=(NUM,.2),post_height=(NUM,None),pointed=('yes/no',True),material=(MATN,'wood')))
reg('railing',railing,'A railing round a platform: posts, rails and short upright boards on all four sides. x and y are the edges of the platform, z is [floor, top of the rail]. open_side leaves that whole side out; with gap [low, high] only that piece of it (for a ladder).',dict(x=R2,y=R2,z=R2),dict(open_side=(one('none','front','back','left','right'),'none'),gap=(R2,None),boards=('yes/no',True),post=(NUM,.09),material=(MATN,'wood')))
reg('stakes',stakes,'A fence of pointed logs. Give points (a line on the ground) or at and r (a ring). size is the width of one log. gap [x0,x1] leaves a gate in the front of a ring. bands is a list of heights for iron bands with studs. The top is level all the way round: pictures look down a little, so the far side LOOKS taller, but it is not. Never raise it.',dict(z=R2),dict(points=('line',None),at=(P2,None),r=(NUM,None),size=(NUM,.2),gap=(R2,None),bands=('numbers',[]),band_material=(MATN,'iron'),tips=(MATN,'sharpwood'),material=(MATN,'wood')))
reg('wheel',wheel,'A spoked wheel. axis is the way the axle points. paddles above 0 makes a waterwheel. For a cart wheel give tyre (material of the dark ring outside) and rim (how thick the wooden ring is, as a part of r, for example 0.18); hub is the material of the round middle. For the wheel of a car or machine (no spokes) give disc: how big the full disc inside the tyre is, as a part of r, for example 0.6; tyre is then the material of the tyre, material that of the disc; sides 8 to 12 makes it low-poly.',dict(at=P3,r=NUM,axis=one('x','y')),dict(width=(NUM,.1),tyre=(MATN,None),rim=(NUM,0),hub=(MATN,None),disc=(NUM,0),sides=('count',24),spokes=('count',8),paddles=('count0',0),material=(MATN,'wood')))
reg('cannon',cannon,'A cannon on its carriage. at is the floor under its middle. tilt is degrees up.',dict(at=P3,length=NUM),dict(aim=(one('front','back','left','right'),'front'),tilt=(NUM,15),material=(MATN,'bronze')))
reg('ballista',ballista,'A giant crossbow on a stand. at is the floor under its middle.',dict(at=P3,length=NUM),dict(aim=(one('front','back','left','right'),'front')))
reg('trunk',trunk,'A tree trunk, branch or root through a list of points. r is [thickness at the start, at the end].',dict(points=PTS,r=P2),dict(material=(MATN,'bark')))
reg('leaves',leaves,'One round clump of leaves. at is its middle, size is [width, depth, height]. Use 12 to 20 for a big tree, overlapping, with lightgreen ones on the sunny top left and green ones below and behind.',dict(at=P3,size=P3),dict(leaf=(NUM,.09),material=(MATN,'green')))
reg('pine',pine,'The green part of a pine tree.',dict(at=P2,r=NUM,z=R2),dict(layers=('count',9),material=(MATN,'pine')))
reg('door',door,'A plank door. at is [middle, bottom].',dict(at=P2,size=P2),dict(arched=('yes/no',True),open=('yes/no',False),frame=(MATN,'stone'),frame_width=(NUM,.14),material=(MATN,'wood')),True)
reg('window',window,'A window. Also fits into the triangle of a gable roof: "on" then names the roof. at is [middle, bottom]. size is the glass only: the frame comes around it, and shutters (give their material) stand open left and right of it. bars lattice = small slanted panes. Dark or bluish glass is light "dark", not a colour. For an arrow slit use a tall thin size.',dict(at=P2,size=P2),dict(arched=('yes/no',False),bars=(one('none','cross','lattice'),'none'),light=('light','dark'),frame=(MATN,'stone'),frame_width=(NUM,.09),shutters=(MATN,None)),True)
reg('banner',banner,'A hanging banner. at is [middle, bottom]. trim is its edge and rod, sign is what is drawn on it. For any other sign, put a cutout on the wall in front of it.',dict(at=P2,size=P2),dict(end=(one('point','swallow','flat'),'point'),trim=(MATN,None),sign=(one('none','fleur','circle','star','rune'),'none'),sign_material=(MATN,'gold'),material=(MATN,'bluecloth')),True)
reg('medallion',medallion,'A round stone ring in the wall with a glowing or gold sign in it. at is [middle, bottom], size is how wide the whole ring is.',dict(at=P2,size=NUM),dict(shape=(one('rune','circle','star','fleur'),'rune'),light=('light','green'),ring=(MATN,'greystone'),face_material=(MATN,'greystone')),True)
reg('lantern',lantern,'A lamp hanging from a small arm on a wall. at is [middle, bottom], size is the whole height, from the bottom of the lamp to the arm.',dict(at=P2,size=NUM),dict(material=(MATN,'iron'),light=('light','yellow')),True)
reg('emblem',emblem,'A sign on a wall or roof. at is [middle, bottom], size is its height.',dict(at=P2,size=NUM,shape=one('fleur','circle','rune','star')),dict(material=(MATN,'gold')),True)
reg('cutout',cutout,'A flat shape of ANY outline lying on a wall or roof: a crest, a letter, a carved board, a shutter. at is [middle, bottom]. points are [across, up] measured from at, going round the outline in order.',dict(at=P2,points='flat'),dict(thick=(NUM,.05),round=('yes/no',False),material=(MATN,'wood')),True)
reg('face_beam',face_beam,'A timber lying flat on a wall: half-timbering, trim, rails. from and to are [across, height].',{'from':P2,'to':P2},dict(size=(NUM,.12),material=(MATN,'wood')),True)
reg('awning',awning,'A striped cloth shade over a door or stall. at is [middle, bottom], out is how far it sticks out.',dict(at=P2,size=P2,out=NUM),dict(material=(MATN,'bluecloth')),True)
COMMON=('name','type','copies','step','mirror','group')
# ---------------------------------------------------------------- reading and checking parts.json
isn=lambda v:isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v)
def chk(k,t,v):
    lst=lambda n:isinstance(v,list) and len(v)==n and all(isn(q) for q in v);bad=lambda s:(_ for _ in()).throw(Bad(f'"{k}" must be {s}, but it is {v!r}'))
    if isinstance(t,tuple):
        if v not in t[1]: bad('one of '+', '.join(t[1]))
    elif t==NUM: isn(v) or bad('a number')
    elif t=='count': (isinstance(v,int) and 1<=v<=400) or bad('a whole number, 1 or more')
    elif t=='count0': (isinstance(v,int) and 0<=v<=400) or bad('a whole number, 0 or more')
    elif t==R2:
        lst(2) or bad('two numbers, [low, high]')
        if v[0]>=v[1]: bad('[low, high] with the smaller number first')
    elif t==P2: lst(2) or bad('two numbers')
    elif t==P3: lst(3) or bad('three numbers')
    elif t=='size': (isn(v) and v>0) or lst(2) or bad('a thickness (one number) or [width, height]')
    elif t in(PTS,'line'):
        n=3 if t==PTS else 2;(isinstance(v,list) and len(v)>=2 and all(isinstance(q,list) and len(q)==n and all(isn(w) for w in q) for q in v)) or bad(f'a list of at least two points, each with {n} numbers')
    elif t=='radii': (isn(v) or (isinstance(v,list) and v and all(isn(q) for q in v))) or bad('a number or a list of numbers')
    elif t=='numbers': (isinstance(v,list) and all(isn(q) for q in v)) or bad('a list of numbers')
    elif t=='profile': prof(v)
    elif t=='yes/no': isinstance(v,bool) or bad('true or false')
    elif t=='light': (isinstance(v,str) and lit(v) in PAL) or bad('dark, glass, yellow, green, purple, blue, or the name of a material')
    elif t=='flat': (isinstance(v,list) and len(v)>=3 and all(isinstance(q,list) and len(q)==2 and all(isn(w) for w in q) for q in v)) or bad('a list of at least three points, each [a, b]')
    elif t==MATN: v in PAL or bad('one of '+', '.join(PAL))
def expand(js):
    """checks every line, fills in defaults, makes the copies. returns (parts, problems)"""
    import difflib
    out,err,names=[],own(js) if isinstance(js,dict) else [],set()
    if not isinstance(js,dict) or not isinstance(js.get('parts'),list): return [],['parts.json must look like {"seen": [...], "parts": [...]}']
    for i,p in enumerate(js['parts']):
        nm=p.get('name') if isinstance(p,dict) else None;w=f"part {i+1}"+(f" ('{nm}')" if nm else '')
        if not isinstance(p,dict): err.append(f'{w}: must be {{...}}');continue
        if not nm: err.append(f'{w}: needs a "name"');continue
        if nm in names: err.append(f'{w}: the name "{nm}" is used twice; give each part its own name');continue
        names.add(nm);t=p.get('type')
        if t not in CAT:
            g=difflib.get_close_matches(str(t),CAT,1);err.append(f'{w}: there is no type "{t}"'+(f'; did you mean "{g[0]}"?' if g else '')+' See PARTS.md for the list');continue
        c=CAT[t];req=dict(c['req'],**(dict(face=one('front','back','left','right'),on='part') if c['face'] else {}));e0=len(err);d={k:v[1] for k,v in c['opt'].items()}
        for k in req:
            if k not in p: err.append(f'{w}: a {t} needs "{k}"')
        for k,v in p.items():
            if k in COMMON: continue
            if k not in req and k not in c['opt']: g=difflib.get_close_matches(k,[*req,*c['opt']],1);err.append(f'{w}: a {t} has no "{k}"'+(f'; did you mean "{g[0]}"?' if g else f'. It can have: {", ".join([*req,*c["opt"]])}'));continue
            ty=req[k] if k in req else c['opt'][k][0]
            try:
                if ty=='part': isinstance(v,str) or (_ for _ in()).throw(Bad('"on" must be the name of another part'))
                elif not(v is None and k in c['opt']): chk(k,ty,v)
                d[k]=v
            except Bad as x: err.append(f'{w}: {x}')
        n,st=p.get('copies',1),p.get('step')
        if n!=1:
            if not(isinstance(n,int) and 1<n<=60): err.append(f'{w}: "copies" must be a whole number from 2 to 60')
            elif not(isinstance(st,list) and len(st)==3 and all(isn(q) for q in st)): err.append(f'{w}: "copies" also needs "step": [x, y, z], how far each copy moves')
        if 'mirror' in p and p['mirror'] not in('x','y'): err.append(f'{w}: "mirror" must be "x" (left/right twin) or "y" (front/back twin)')
        if t=='stakes' and not(d['points'] or(d['at'] and d['r'])): err.append(f'{w}: stakes need "points", or "at" and "r"')
        if len(err)>e0: continue
        d.update(name=nm,type=t);L=[d]
        if n!=1: L=[shift(d,[q*j for q in st]) for j in range(n)]
        if 'mirror' in p: L+=[flip(q,p['mirror']) for q in L]
        out+=L
    for d in out:
        if 'on' in d and d['on'] not in names: g=difflib.get_close_matches(d['on'],names,1);err.append(f"part '{d['name']}': \"on\" says \"{d['on']}\", but no part has that name"+(f'; did you mean "{g[0]}"?' if g else ''))
        elif 'on' in d and d['on']==d['name']: err.append(f"part '{d['name']}': \"on\" cannot be itself")
    return out,list(dict.fromkeys(err))
import copy
def shift(d,s):
    d=copy.deepcopy(d);x,y,z=s;t=d['type']
    if CAT[t]['face']:
        a=x if d['face'] in('front','back') else y
        for k in('at','from','to'):
            if k in d: d[k]=[d[k][0]+a,d[k][1]+z]
        return d
    for k,v in(('x',x),('y',y)):
        if isinstance(d.get(k),list): d[k]=[q+v for q in d[k]]
    if 'z' in d: d['z']=[q+z for q in d['z']] if isinstance(d['z'],list) else d['z']+z
    for k in('at','from','to'):
        if d.get(k): d[k]=[q+w for q,w in zip(d[k],s)]
    if t=='shape':
        i,j=dict(front=(0,2),side=(1,2),top=(0,1))[d['seen_from']];k=3-i-j;d['points']=[[a+s[i],b+s[j]] for a,b in d['points']];d['between']=[q+s[k] for q in d['between']];return d
    if t=='hull':
        d['points']=[[a+y,b+z] for a,b in d['points']];d['middle']+=x
        if d['widths']: d['widths']=[[a+z,b] for a,b in d['widths']]
        return d
    if t=='curved_roof': i=0 if d['ridge']=='x' else 1;d['along']=[q+s[i] for q in d['along']];d['outline']=[[a+s[1-i],b+z] for a,b in d['outline']]
    if d.get('points'): d['points']=[[q+w for q,w in zip(p,s)] for p in d['points']]
    if 'profile' in d: d['profile']=[[a+z,b] for a,b in d['profile']]
    if d.get('corners'): d['corners']=[[q+w for q,w in zip(p,s)] for p in d['corners']]
    if d.get('bands') and t=='stakes': d['bands']=[q+z for q in d['bands']]
    if d.get('gap'): d['gap']=[q+(y if d.get('open_side') in('left','right') else x) for q in d['gap']]
    return d
def flip(d,ax):
    d=copy.deepcopy(d);i=0 if ax=='x' else 1;sw=dict(left='right',right='left') if i==0 else dict(front='back',back='front');g=CAT[d['type']]['face']
    if g:
        across=0 if d['face'] in('front','back') else 1
        if across==i:
            if d['type']=='cutout': d['points']=[[-a,b] for a,b in d['points']]
            for k in('at','from','to'):
                if k in d: d[k]=[-d[k][0],d[k][1]]
        else: d['face']=sw.get(d['face'],d['face'])
        return d
    if d['type']=='shape':
        q=dict(front=(0,2),side=(1,2),top=(0,1))[d['seen_from']]
        if i in q: j=q.index(i);d['points']=[[-v if n==j else v for n,v in enumerate(p)] for p in d['points']]
        else: d['between']=[-d['between'][1],-d['between'][0]]
        return d
    if d['type']=='hull':
        if i==0: d['middle']=-d['middle']
        else: d['points']=[[-a,b] for a,b in d['points']]
        return d
    if d['type']=='dish': d['towards']=[-q if j==i else q for j,q in enumerate(d['towards'])]
    if d['type']=='curved_roof':
        if (d['ridge']=='x')==(i==0): d['along']=[-d['along'][1],-d['along'][0]]
        else: d['outline']=[[-a,b] for a,b in d['outline']][::-1]
        return d
    if isinstance(d.get(ax),list): d[ax]=[-d[ax][1],-d[ax][0]]
    for k in('at','from','to'):
        if d.get(k): d[k]=[-q if j==i else q for j,q in enumerate(d[k])]
    if d.get('points'): d['points']=[[-q if j==i else q for j,q in enumerate(p)] for p in d['points']]
    if d.get('corners'): d['corners']=[[-q if j==i else q for j,q in enumerate(p)] for p in d['corners']]
    for k in('high','aim','toward','open_side'):
        if k in d: d[k]=sw.get(d[k],d[k])
    if d.get('gap') and i==(1 if d.get('open_side') in('left','right') else 0): d['gap']=[-d['gap'][1],-d['gap'][0]]
    return d
def build(L):
    """returns {name: [Part,...]}, problems"""
    if getattr(materials,'style',None)!=STYLE or not MATS: materials();materials.style=STYLE
    kit.rng=np.random.default_rng(7);done={};err=[]
    for face in(False,True):
        for d in L:
            c=CAT[d['type']]
            if c['face']!=face: continue
            P=Part(d['name']);P.kind=d['type']
            try:
                if not face: c['fn'](P,d)
                else:
                    T=done.get(d['on'])
                    if not T: raise Bad(f"\"on\": \"{d['on']}\" was not built")
                    best=None;x=None
                    if d['type']=='face_beam':
                        a,b=d['from'],d['to'];u,v0,v1,w=(a[0]+b[0])/2,min(a[1],b[1]),max(a[1],b[1]),abs(a[0]-b[0]);s=d['size'];v0,v1=(v0-s/2,v1+s/2) if v1-v0<s else (v0,v1);w=max(w,s)
                    elif d['type']=='cutout':
                        q=np.array(d['points'],float);u,v0=d['at'];w=2*float(np.abs(q[:,0]).max());v1=v0+float(q[:,1].max())
                    else: u,v0=d['at'];s=d['size'];w,h=(s,s) if isn(s) else s;v1=v0+h
                    for q in T:
                        try: best=attach(q,d['face'],u,v0,v1,w,[p for n_,ps in done.items() for p in ps if p.kind=='walls'] if d['type'] in('door','window') else ());break
                        except Bad as e: x=e
                    if best is None: raise x
                    if d['type']=='face_beam':
                        sg=FACE[d['face']][0][0 if d['face'] in('front','back') else 1];p=np.array([[sg*(a[0]-u),a[1]-v0],[sg*(b[0]-u),b[1]-v0]]);L_=np.linalg.norm(p[1]-p[0]);e=(p[1]-p[0])/max(L_,1e-6);k=max(1,int(L_/.3)) if hasattr(q,'round') else 1
                        for i in range(k): V,F=box((L_*i/k,-s/2,-.05),(L_*(i+1)/k,s/2,.05),.01,.001);P.m(d['material']).add(best(np.c_[p[0]+V[:,[0]]*e+V[:,[1]]*np.array([-e[1],e[0]]),V[:,2]]),F,col(d['material']))
                    else:
                        if getattr(best,'push',0)>.04: t=d['frame_width'] if d['frame'] else 0;slab(P,best,(-w/2-t,0,-best.push-.12),(w/2+t,h-(w*.30 if d['arched'] else 0),-.004),d['frame'] or 'stone')
                        c['fn'](P,d,best)
                done.setdefault(d['name'],[]).append(P)
            except Bad as e: err.append(f"part '{d['name']}' ({d['type']}): {e}")
            except Exception as e: err.append(f"part '{d['name']}' ({d['type']}): could not be built ({type(e).__name__}: {e}). Check its numbers")
    return done,list(dict.fromkeys(err))
EXTRA={} # more kinds of values, explained; other kits fill this
def doc1(n):
    """all about one part"""
    c=CAT[n];i=doc(True);return i[n]
def doc(each=False):
    """PARTS.md: one line for each part. ./kit part NAME shows the rest, from the same table the checker uses"""
    ex=dict(range='`[low, high]`',xy='`[a, b]`',xyz='`[x, y, z]`',number='number',points='list of `[x, y, z]`',line='list of `[x, y]`',count='whole number',count0='whole number',light='`"dark"`, `"glass"`, `"yellow"`, `"green"`, `"purple"`, `"blue"` or a material',flat='list of `[a, b]`',profile='`[[height, radius], ...]`',material='material',numbers='list of numbers',radii='number or list of numbers',size='number or `[width, height]`',part='name of the part it is fixed to')
    ex.update(EXTRA);ex['yes/no']='`true` / `false`';T=lambda t:' / '.join(f'`"{q}"`' for q in t[1]) if isinstance(t,tuple) else ex.get(t,t);J=lambda v:'none' if v is None else f'`{v}`' if not isinstance(v,bool) else f'`{str(v).lower()}`';o=[]
    if each: return {n:f"{n}: {c['about']}\n   Needed: "+', '.join(f'{k} {T(t)}' for k,t in c['req'].items())+(', face, on' if c['face'] else '')+('\n   Optional: '+', '.join(f'{k} {T(t)} (normally {J(v)})' for k,(t,v) in c['opt'].items()) if c['opt'] else '') for n,c in CAT.items()}
    for head,g in(('Parts that stand on their own',False),('Parts fixed onto a wall or roof',True)):
        o.append(f'## {head}\n')
        if g: o.append('All of these also need `"face"` (`"front"`, `"back"`, `"left"` or `"right"`) and `"on"` (the name of the wall or roof they sit on). The first number of `at` is **x** on the front and back, and **y** on the left and right.\n')
        for n,c in CAT.items():
            if c['face']!=g: continue
            o.append(f"- `{n}` "+c['about'].split('. ')[0].rstrip('.')+'.');continue
            o.append(f"### {n}\n{c['about']}\n\n- **Needed:** "+', '.join(f'`{k}` {T(t)}' for k,t in c['req'].items())+('\n- **Optional:** '+', '.join(f'`{k}` {T(t)} (normally {J(v)})' for k,(t,v) in c['opt'].items()) if c['opt'] else '')+'\n')
    return '\n'.join(o)
