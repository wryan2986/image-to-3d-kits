# Every kind of part a soft figure can be made of: puppets, plush, toys, cartoon people.
# x = left/right (+ is right as seen from the front), y = front/back (- is the front), z = height. The figure is modelled with its arms straight out.
import sys,os,math,numpy as np,bpy
import parts as PT
from parts import kit,PAL,Bad,reg,one,MATN,NUM,R2,P3,P2,PTS
from kit import lin,norm,catmull
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt
PIC={} # set -> view -> dict(M=mask, a0,a1 across, b0,b1 up); filled by the tool
class Need(Bad): pass
def P_(PT_,mat): return PT_.m(mat)
def c1(mat): return PAL[mat][1][0]
def vcol(mat,n,r=.035):
    C=np.array([np.asarray(c[:3],float) for c in PAL[mat][1]]);k=kit.rng.integers(len(C),size=n);return C.mean(0)*(1+kit.rng.normal(size=(n,1))*r)
def smooth(y,ok,lam):
    """a smooth line through the good points; bridges the others"""
    ok=np.asarray(ok,float).copy();y=np.array(y,float);g=np.where(ok>.5)[0];n=len(y)
    if len(g):
        for a,b,q in((0,g[0],g[0]),(g[-1]+1,n,g[-1])):
            e=slice(a,b)
            if b>a and ok[e].max()<.01: y[e]=y[q];ok[e]=.3
    for a,b in zip(g[:-1],g[1:]): # a gap in the middle: a calm curve from one side to the other
        if b-a<3: continue
        L=b-a;ch=(y[b]-y[a])/L;k0=(y[a]-y[max(g[0],a-4)])/max(1,a-max(g[0],a-4));k1=(y[min(g[-1],b+4)]-y[b])/max(1,min(g[-1],b+4)-b);lim=abs(ch)*1.5+.10*np.ptp(y[g])/L
        k0,k1=np.clip([k0,k1],-lim*2,lim*2);t=np.arange(1,L)/L;y[a+1:b]=(2*t**3-3*t**2+1)*y[a]+(t**3-2*t**2+t)*L*k0+(-2*t**3+3*t**2)*y[b]+(t**3-t**2)*L*k1;ok[a+1:b]=.5
    D=np.diff(np.eye(n),2,axis=0);W=np.diag(np.asarray(ok,float)+1e-6);return np.linalg.solve(W+lam*D.T@D,W@np.where(np.asarray(ok)>0,y,0))
def grid_faces(n,m,closed=True,off=0): return [(off+i*m+j,off+i*m+(j+1)%m,off+(i+1)*m+(j+1)%m,off+(i+1)*m+j) for i in range(n-1) for j in range(m if closed else m-1)]
# ---------------------------------------------------------------- measuring in the pictures
def view(s,v):
    if s not in PIC: raise Need(f'there is no picture set "{s}". There are: {", ".join(PIC)}')
    if v not in PIC[s]: raise Need(f'the "{s}" pictures have no {v} view')
    return PIC[s][v]
def span(s,v,z,lim=None,mid=None):
    """left and right edge of the figure in one view at heights z; nan where there is nothing"""
    q=view(s,v);M=q['M'];h,w=M.shape;o=np.full((len(z),2),np.nan)
    for i,t in enumerate(z):
        r=(q['b1']-t)/(q['b1']-q['b0'])*h
        if not(0<=r<h): continue
        x=q['a0']+(np.where(M[int(r)])[0]+.5)/w*(q['a1']-q['a0'])
        if lim is not None: x=x[(x>=lim[0])&(x<=lim[1])]
        if len(x): o[i]=x.min(),x.max()
    return o
FIT={} # pieces the kit found in the dressed picture by their colour
def measured(d):
    """rings of a soft shape: height, left, right, front, back"""
    s=d['picture'];z0,z1=d['z'];f=view(s,'front');z0,z1=max(z0,f['b0']),min(z1,f['b1'])
    if z1-z0<.02: raise Need(f'z {d["z"]} is outside the "{s}" picture, which goes from {f["b0"]:.2f} to {f["b1"]:.2f}')
    n=90;t=(1-np.cos(np.linspace(0,math.pi,n)))/2;e=(z1-z0)*.0015;z=z0+e+(z1-z0-2*e)*t
    F=span(s,'front',z,d['x']);ss=s if 'side' in PIC[s] or s not in PIC else 'dressed';one=s not in('body','head','hair','dressed') and 'side' not in PIC[s];S=span(ss,'side',z,d['y']) if 'side' in PIC.get(ss,{}) and d['deep'] is None and not one else None # a piece with only a front picture is as deep as it is wide
    M=f['M'];W=np.array([np.ptp(np.where(r)[0]) if r.any() else 0 for r in M]);aw=W>.72*W.max();arm=None
    if W.max()>1.45*np.median(W[W>0]) and s in('body','coat') and aw.any(): # arms held out: the rows they fill say nothing about the body
        r=np.where(aw)[0];h=len(W);arm=(f['b1']-(r.max()+1)/h*(f['b1']-f['b0'])-.03,f['b1']-r.min()/h*(f['b1']-f['b0'])+.03)
    def line(q,skip,mid_=0.):
        ok=np.isfinite(q)
        for a,b in skip or []:
            w=(z>a-.03)&(z<b+.03);g=np.where(w&ok)[0]
            if len(g)>6 and (a,b)!=arm and s in('body','head'): # this edge may be calm there (the back of the head behind a nose): then it is measured after all
                v=q[g];sl=abs(v[3:]-v[:-3])/np.maximum(z[g][3:]-z[g][:-3],1e-6)
                if sl.max()<1.3: continue
            ok&=~w
        g=np.where(ok)[0]
        if len(g)>5:
            q=q.copy();md=np.nanmedian(q[ok]);ref=np.nanmean(q[ok])
            for a,b,e,i in((0,g[0],g[0],g[:14]),(g[-1]+1,n,g[-1],g[-14:])):
                if b>a: # go on in the same direction, but never wider than the last good place
                    k=np.polyfit(z[i],q[i],1)[0];v=q[e]+k*(z[a:b]-z[e]);lo,hi=sorted((q[e],q[e]+(mid_-q[e])*.6));q[a:b]=np.clip(v,lo,hi)
            w_=ok.astype(float);w_[:g[0]]=.02;w_[g[-1]+1:]=.02
        if ok.sum()<6: raise Need('hardly anything of the picture is left to measure. Check "z", "x" and the skip ranges against the grid picture')
        return smooth(np.nan_to_num(q),w_,2.+60*(1-d['detail']))
    sk=(d['skip_front'] or [])+([arm] if arm else [])
    mx=float(np.nanmedian(F.mean(1))) if np.isfinite(F).any() else 0.
    x0,x1=line(F[:,0],sk,mx),line(F[:,1],sk,mx)
    if d['even']: w=(x1-x0)/2;c_=0. if f['a0']<=0<=f['a1'] else (f['a0']+f['a1'])/2;x0,x1=c_-w,c_+w # a thing beside the body is even round its own middle
    if S is not None: my=float(np.nanmedian(S.mean(1))) if np.isfinite(S).any() else 0.;y0,y1=line(S[:,0],d['skip_side'],my),line(S[:,1],d['skip_side'],my)
    else: k=(d['deep'] or 1.)*(x1-x0)/2;y0,y1=d['y_mid']-k,d['y_mid']+k
    return np.c_[z,x0,x1,y0,y1]
def rings_(d):
    R=rings0(d)
    if d.get('flipped'): R=R.copy();R[:,[1,2]]=-R[:,[2,1]]
    return R
def rings(d):
    R=rings_(d)
    if d.get('ends','round')=='flat': return R
    H=R[-1,0]-R[0,0];top=(R[:,2]-R[:,1]).max()/2;R=R.copy()
    for e,s in((0,1),(-1,-1)):
        if d['ends'] in('flat top','flat bottom') and (d['ends']=='flat top')==(e==-1): continue
        w=min(R[e,2]-R[e,1],R[e,4]-R[e,3])/2
        if w<top*.12: continue
        h=min(w*d['roundness'],H*.35);q=np.clip(abs(R[:,0]-R[e,0])/h,0,1);k=np.sqrt(np.clip(1-(1-q)**2,.0004,1))
        for a,b in((1,2),(3,4)): c=(R[:,a]+R[:,b])/2;u=(R[:,b]-R[:,a])/2*k;R[:,a]=c-u;R[:,b]=c+u
    return R
def rings0(d):
    if d.get('rings'):
        q=np.array(d['rings'],float)
        if q.ndim!=2 or q.shape[1]!=5 or len(q)<2 or (np.diff(q[:,0])<=0).any(): raise Bad('"rings" must be a list of [height, left, right, front, back], going up')
        u=(1-np.cos(np.linspace(0,math.pi,90)))/2;R=np.stack([catmull(q,u)[:,i] for i in range(5)],1);return R
    if d.get('z') is None: raise Bad('needs "z": [bottom, top], so the kit can measure it in the picture (or "rings" by hand)')
    return measured(d)
def loft(R,m,sq=2.,grow=0.):
    """rings -> points, m around, starting at the front and going to the right"""
    a=np.arange(m)*2*math.pi/m;c,s=np.sin(a),-np.cos(a);p=2/sq;f=lambda v:np.sign(v)*np.abs(v)**p;cx,cy=(R[:,1]+R[:,2])/2,(R[:,3]+R[:,4])/2;rx,ry=np.maximum((R[:,2]-R[:,1])/2,.002)+grow,np.maximum((R[:,4]-R[:,3])/2,.002)+grow
    return np.stack([cx[:,None]+rx[:,None]*f(c),cy[:,None]+ry[:,None]*f(s),np.tile(R[:,[0]],(1,m))],-1)
class Shape:
    """a finished surface other parts can be fixed to"""
    def __init__(s,V,F): s.V=np.asarray(V,float);s.F=F;s.t=None
    @property
    def tree(s):
        if s.t is None: s.t=BVHTree.FromPolygons(s.V.tolist(),s.F)
        return s.t
def solid(P,V,F,mat,C=None):
    P.m(mat).add(V,F,vcol(mat,len(V)) if C is None else C);P.surf(V,F)
def tilted(V,d,mid=None):
    if d.get('tilt'):
        a=-math.radians(d['tilt']);o=V.reshape(-1,3).mean(0) if mid is None else np.array([0,*mid]);W=V-o;c,s=math.cos(a),math.sin(a);V=np.stack([W[...,0],W[...,1]*c+W[...,2]*s,-W[...,1]*s+W[...,2]*c],-1)+o
    if d.get('move'): V=V+np.array(d['move'],float)
    return V
def soft(P,d,on):
    if d['knit'] and d['knit']<18: raise Bad(f'"knit" {d["knit"]} gives giant stitches. Count the stitches you see from the front and double that, usually 24 to 40')
    R=rings(d);m=96
    if on and getattr(on[0],'shift',None) is not None and on[0].pic==d['picture']: R=R+on[0].shift
    elif d['picture'] in FIT and (not on or on[0].kind in('limb','soft')): # the kit knows its place from the dressed picture
        q=FIT[d['picture']]
        if 'y' in q: # round pieces: also how far back they sit and how they lean
            P.fit=q;R=R+np.array([0,0,0,1,1])*(q['y']-(R[:,3]+R[:,4]).mean()/2)
            if d.get('tilt') is None: d=dict(d,tilt=q.get('tilt'))
        P.shift=np.zeros(5);P.pic=d['picture']
        if on and on[0].kind=='limb':
            B=np.concatenate([b[0] for T in on for b in T.B]);k=abs(B[:,2]-R[-9,0])<.08;B=B[k] if k.sum()>5 else B;P.leg=np.array([(R[-9,1]+R[-9,2])/2-(B[:,0].min()+B[:,0].max())/2,(R[-9,3]+R[-9,4])/2-(B[:,1].min()+B[:,1].max())/2])
    elif on: # it sits round another part: move it there, whatever the two pictures say
        B=np.concatenate([b[0] for T in on for b in T.B]);lo,hi=B[:,2].min(),B[:,2].max();e=0 if lo<R[0,0]+.02<hi else -1 if lo<R[-1,0]-.02<hi else None
        if e is None: raise Bad(f'does not touch "{on[0].name}", so it cannot sit on it. Check z')
        k=abs(B[:,2]-R[e,0])<.06;k=k if k.sum()>5 else abs(B[:,2]-R[e,0])<.15;f=R[min(max(e,-8),8)]if 0 else R[8 if e==0 else -9];dx=(B[k,0].min()+B[k,0].max())/2-(f[1]+f[2])/2;dy=(B[k,1].min()+B[k,1].max())/2-(f[3]+f[4])/2;P.shift=np.array([0,dx,dx,dy,dy]);P.pic=d['picture'];R=R+P.shift
    G=tilted(loft(R,m,d['square'],d['grow']),d,(q['y'],q['z']) if (q:=getattr(P,'fit',None)) else None);n=len(G)
    if d['brim']:
        k=max(2,int(np.searchsorted((G[:,:,2].mean(1)-G[:,:,2].mean(1)[0]),d['brim'])));t=np.linspace(0,1,14);B_=np.stack([at(G,np.arange(m)/m,np.full(m,q*k/(n-1)))[0] for q in t]);N_=np.stack([at(G,np.arange(m)/m,np.full(m,q*k/(n-1)))[1] for q in t]);B_=B_+N_*(d['brim_thick']*(np.sin(math.pi*np.clip(t,.04,.96))**.45-1)+.006)[:,None,None]
        if d['knit']: knit(P,lambda u,v:at(B_,u,v),d['material'],d['knit'],girth(B_),height(B_))
        else: solid(P,B_.reshape(-1,3),grid_faces(14,m),d['material'])
        I_=B_.mean(1,keepdims=True)*.04+B_*.96;P.m(d['material']).add(I_.reshape(-1,3),grid_faces(14,m),vcol(d['material'],14*m)*.6)
        c_=G.mean(1,keepdims=True);w=np.linalg.norm(G-c_,axis=-1,keepdims=True)+1e-9;f_=np.clip((k+3-np.arange(n))/3,0,1)[:,None,None];G=G-(G-c_)/w*np.minimum(d['brim_thick']*.8*f_,w*.5)
    if d['knit']: knit(P,lambda u,v:at(G,u,v),d['material'],d['knit'],girth(G),height(G),d['stripes']);G=G.mean(1,keepdims=True)*[1,1,0]*.03+G*[.97,.97,1]
    V=G.reshape(-1,3);F=grid_faces(n,m)+[tuple(range(m))[::-1],tuple(range((n-1)*m,n*m))];solid(P,V,F,d['material']);P.G=G;P.mat=d['material']
def at(G,u,v):
    """point and outward direction of a ring surface; u around 0..1 (closed), v up 0..1"""
    n,m=G.shape[:2];u=np.asarray(u)%1*m;v=np.clip(np.asarray(v),0,1)*(n-1);i=np.minimum(v.astype(int),n-2);j=u.astype(int)%m;f,g=(v-i)[...,None],(u-u.astype(int))[...,None];k=(j+1)%m
    p=(G[i,j]*(1-g)+G[i,k]*g)*(1-f)+(G[i+1,j]*(1-g)+G[i+1,k]*g)*f;a=G[i,k]-G[i,j];b=G[i+1,j]-G[i,j];q=np.cross(a,b);return p,q/(np.linalg.norm(q,axis=-1,keepdims=True)+1e-12)
def girth(G): return float(np.linalg.norm(np.roll(G,-1,1)-G,axis=-1).sum(1).max())
def height(G): return float(np.linalg.norm(np.diff(G,axis=0),axis=-1).sum(0).mean())
_lobe=None
def lobe():
    global _lobe
    if _lobe is None:
        n,m=7,8;t=np.linspace(0,math.pi,n);a=np.arange(m)*2*math.pi/m;V=np.stack([np.outer(np.sin(t)**.8,np.cos(a)),np.repeat(-np.cos(t)[:,None],m,1),np.outer(np.sin(t)**.8,np.sin(a))],-1).reshape(-1,3);_lobe=V,grid_faces(n,m)
    return _lobe
def knit(P,f,mat,cols,L,H,stripes=None,along=False,open_=False):
    """rows of V-shaped stitches over a surface f(u,v) -> point, out. L around, H up"""
    cols=int(cols);w=L/cols;rows=max(1,int(round(H/(w*.80))));V0,F0=lobe();U,VV=[],[]
    if H/rows<w*.3: rows=max(1,int(H/(w*.5)))
    for r in range(rows):
        for c in range(cols):
            for s in(-1,1): U.append((c+.5+s*.24)/cols);VV.append((r+.5,s,c))
    U=np.array(U);Q=np.array(VV);v=Q[:,0]/rows;p,n=f(U,v);du=f(U+.15/cols,v)[0]-f(U-.15/cols,v)[0];dv=f(U,np.minimum(v+.2/rows,1))[0]-f(U,np.maximum(v-.2/rows,0))[0];real=np.linalg.norm(du,axis=1)/.3
    keep=real>w*.18;p,n,du,dv,real,Q,v=[q[keep] for q in(p,n,du,dv,real,Q,v)];X=du/np.linalg.norm(du,axis=1)[:,None];Y=dv/(np.linalg.norm(dv,axis=1)[:,None]+1e-9);h=H/rows
    a=Q[:,1]*.42;A=X*np.cos(a)[:,None]-Y*np.sin(a)[:,None]*0+0;ax=Y*np.cos(a)[:,None]+X*np.sin(a)[:,None];sx=np.cross(ax,n);k=len(p);W=p[:,None]+V0[None,:,[0]]*sx[:,None]*(real*.29)[:,None,None]+V0[None,:,[1]]*ax[:,None]*(h*.74)+V0[None,:,[2]]*n[:,None]*(real*.25)[:,None,None]
    if stripes:
        names=stripes['colours'];i=((v if along else v)*stripes['count']).astype(int)%len(names) if stripes.get('way','up')=='up' else (Q[:,2]/cols*stripes['count']).astype(int)%len(names)
    else: names=[mat];i=np.zeros(k,int)
    F=np.array(F0)
    for j,nm in enumerate(names):
        q=np.where(i==j)[0]
        if len(q): C=np.repeat(vcol(nm,len(q),.05),len(V0),0);P.m(nm).add(W[q].reshape(-1,3),[tuple(int(e) for e in g) for g in (F[None]+np.arange(len(q))[:,None,None]*len(V0)).reshape(-1,4)],C)
# ---------------------------------------------------------------- arms, legs, sleeves, hands
def path(Q,n): Q=np.asarray(Q,float);s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))];u=np.linspace(0,1,n*4);C=catmull(Q,u) if len(Q)>2 else Q[0]+(Q[-1]-Q[0])*u[:,None];s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))];t=np.linspace(0,s[-1],n);return np.stack([np.interp(t,s,C[:,i]) for i in range(3)],1)
def thick(s,C):
    """half thickness of a limb across its line in the front picture"""
    q=view(s,'front');M=q['M'];h,w=M.shape;T=np.gradient(C[:,[0,2]],axis=0);T/=np.linalg.norm(T,axis=1)[:,None]+1e-9;N=np.c_[-T[:,1],T[:,0]];k=np.arange(0,.6,.003);o=[]
    for p,n in zip(C[:,[0,2]],N):
        r=[]
        for g in(1,-1):
            Q=p+n*(g*k)[:,None];i=((Q[:,0]-q['a0'])/(q['a1']-q['a0'])*w).astype(int);j=((q['b1']-Q[:,1])/(q['b1']-q['b0'])*h).astype(int);ok=(i>=0)&(i<w)&(j>=0)&(j<h);ok[ok]=M[j[ok],i[ok]];r.append(k[np.argmin(ok)] if not ok.all() else k[-1])
        o.append(r)
    o=np.array(o)
    if (o.min(1)<.004).mean()>.3: raise Need('its line runs outside the figure in the picture. Put the points in the middle of the limb')
    return (o[:,0]+o[:,1])/2,(o[:,0]-o[:,1])/2,N
def ringtube(C,r,m,flat=1.):
    T=np.gradient(C,axis=0);T/=np.linalg.norm(T,axis=1)[:,None]+1e-12;U=np.zeros_like(T);u=np.array([0,-1.,0]) if abs(T[0,1])<.9 else np.array([1.,0,0])
    for i,t in enumerate(T): u=norm(u-t*(u@t));U[i]=u
    B=np.cross(T,U);a=np.arange(m)*2*math.pi/m;return C[:,None]+r[:,None,None]*(flat*np.cos(a)[None,:,None]*U[:,None]+np.sin(a)[None,:,None]*B[:,None])
def limb(P,d):
    n=60;C=path(d['points'],n)
    if d['r'] is None:
        r,off,N=thick(d['picture'],C);j=len(r);ok=np.ones(j,bool);md=np.median(r);ds=np.linalg.norm(C[1]-C[0]);jump=np.gradient(r)/ds*np.sign(np.arange(j)-j/2)>.45;bad=jump|(r>md*1.7);bad|=np.roll(bad,1)|np.roll(bad,-1)|np.roll(bad,2)|np.roll(bad,-2);mi=j//2+int(np.argmin(np.abs(r[j//2-8:j//2+8]-md)))-8;b=np.where(bad)[0];lo=b[b<mi].max()+1 if (b<mi).any() else 0;hi=b[b>mi].min() if (b>mi).any() else j;ok[:lo]=False;ok[hi:]=False;ok=ok if ok.sum()>8 else r<md*1.35;r=smooth(r,ok,30.);off=smooth(np.clip(off,-md*.4,md*.4),ok,60.);C=C+np.c_[N[:,0]*off,0*off,N[:,1]*off]
    else: q=d['r'] if isinstance(d['r'],list) else [d['r']]*2;r=np.interp(np.linspace(0,1,n),np.linspace(0,1,len(q)),q)
    r=np.maximum(r+d['grow'],.004)
    if not d['open']: # rounded ends
        k=8;t=np.linspace(0,math.pi/2,k);T0,T1=norm(C[0]-C[1]),norm(C[-1]-C[-2]);C=np.r_[[C[0]+T0*r[0]*.9*math.cos(q) for q in t[:-1]],C,[C[-1]+T1*r[-1]*.9*math.sin(q) for q in t[1:]]];r=np.r_[[max(.002,r[0]*math.sin(q)) for q in t[:-1]],r,[max(.002,r[-1]*math.cos(q)) for q in t[1:]]]
    m=36;G=ringtube(C,r,m,d['flat'])
    if d['open']: # a hollow end: turn the edge in
        e=[];t=.018
        for s_,sh in((.6,-.0),(1.,.03),(1.,.25)): c=C[-1]-norm(C[-1]-C[-2])*sh*r[-1]*2;e.append(c+(G[-1]-C[-1])*(1-s_*t/r[-1]))
        G=np.r_[G,np.array(e)]
    V=G.reshape(-1,3);n=len(G);solid(P,V,grid_faces(n,m)+[tuple(range(m))[::-1],tuple(range((n-1)*m,n*m))],d['material']);P.G=G;P.axis=C
    if d['cuff']: j=int(n*(1-d['cuff']/max(.01,np.linalg.norm(C[-1]-C[0]))));j=min(max(1,j),len(C)-3);H=ringtube(C[j:],r[j:]+.012,m,d['flat']);H=np.r_[[C[j]+(H[0]-C[j])*.93],H,[C[-1]+(H[-1]-C[-1])*.9]];solid(P,H.reshape(-1,3),grid_faces(len(H),m),d['material'])
def fuse(L,vox,it=6):
    """several closed shapes melted into one smooth one"""
    V=[];F=[];k=0
    for v,f in L: V.append(v);F+=[tuple(int(i)+k for i in q) for q in f];k+=len(v)
    me=bpy.data.meshes.new('f');me.from_pydata(np.concatenate(V).tolist(),[],F);ob=bpy.data.objects.new('f',me);bpy.context.scene.collection.objects.link(ob);a=ob.modifiers.new('r','REMESH');a.mode='VOXEL';a.voxel_size=vox;b=ob.modifiers.new('s','SMOOTH');b.factor=.5;b.iterations=it
    e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());q=e.to_mesh();v=np.array([c.co[:] for c in q.vertices]);f=[tuple(p.vertices) for p in q.polygons];e.to_mesh_clear();bpy.data.objects.remove(ob);bpy.data.meshes.remove(me);return v,f
def cap(a,b,r0,r1,m=14,flat=1.):
    a,b=np.array(a,float),np.array(b,float);k=6;t=np.linspace(0,math.pi/2,k);T=norm(b-a);C=np.r_[[a-T*r0*math.cos(q) for q in t],[b+T*r1*math.sin(q) for q in t]];r=np.r_[[max(.001,r0*math.sin(q)) for q in t],[max(.001,r1*math.cos(q)) for q in t]];G=ringtube(C,r,m,flat);n=len(G);return G.reshape(-1,3),grid_faces(n,m)+[tuple(range(m))[::-1],tuple(range((n-1)*m,n*m))]
def hand(P,d):
    """palm, fingers and a thumb, melted together"""
    a,b=np.array(d['at'],float),np.array(d['to'],float);T=norm(b-a);L=np.linalg.norm(b-a);w=d['wide'];n=d['fingers'];S=norm(np.array(dict(up=(0,0,1.),front=(0,-1.,0))[d['fan']])-T*T[dict(up=2,front=1)[d['fan']]]*(1 if d['fan']=='up' else -1));N=np.cross(T,S);fr=w/n/2*1.10;pl=L*(1-d['finger_part'])
    X=[cap(a+T*fr+S*(w*.5-fr)*g*.75,a+T*pl+S*(w*.5-fr)*g*.9,fr*1.15,fr*1.12) for g in np.linspace(-1,1,max(2,n))]
    X.append(cap(a,a+T*pl*.8,d['wrist'] or w*.33,w*.42))
    for i in range(n):
        g=np.linspace(-1,1,n)[i] if n>1 else 0;le=L*(1-.10*abs(g));p=a+T*pl*.9+S*(w*.5-fr)*g;q=a+T*(le-fr)+S*(w*.5-fr)*g*1.08;c=N*d['curl']*L*.25;mid=(p+q)/2+c*.25;X+=[cap(p,mid,fr*1.02,fr),cap(mid,q+c,fr,fr*.94)]
    t=d['thumb']
    if t!='none':
        v={'up':S,'down':-S,'front':N if N[1]<0 else -N,'back':N if N[1]>0 else -N}[t];p=a+T*pl*.15+v*w*.22;q=a+T*(pl+L*.10)+v*(w*.5+fr*.35 if t in('up','down') else fr*1.7);X.append(cap(p,q,fr*1.05,fr*.9))
    V,F=fuse(X,max(.006,w/26),5);solid(P,V,F,d['material'])
# ---------------------------------------------------------------- the face
def perch(d,on,r,out):
    """[x, z] on a surface -> the middle of a ball of radius r of which the part `out` stands out"""
    a=d['at']
    if len(a)==3: return np.array(a,float)
    if not on: raise Bad('"at" has two numbers [x, z], so it also needs "on": the part it sits on')
    p,_=cast(on,'front',[a]);return p[0]+np.array([0,r*(1-2*out),0])
def blob(P,d,on):
    s=d['size'];s=np.array([s]*3 if not isinstance(s,list) else s,float)/2;n,m=40,56;t=np.linspace(.001,math.pi-.001,n);a=np.arange(m)*2*math.pi/m;G=np.stack([np.outer(np.sin(t),np.sin(a))*s[0],-np.outer(np.sin(t),np.cos(a))*s[1],-np.repeat(np.cos(t)[:,None],m,1)*s[2]],-1)+perch(d,on,s[1],d['out']);G=tilted(G,d);solid(P,G.reshape(-1,3),grid_faces(n,m)+[tuple(range(m))[::-1],tuple(range((n-1)*m,n*m))],d['material']);P.G=G;P.mat=d['material']
def eye(P,d,on):
    """a ball with a pupil, and a lid that closes over it"""
    r=d['r'];c=perch(d,on,r,d['out']);n,m=48,48;lk=norm([d['look'][0],-1.,d['look'][1]]);Q=np.linspace(.001,math.pi-.001,n);a=np.arange(m)*2*math.pi/m;X=norm(np.cross(lk,[0,0,1.]));Z=np.cross(X,lk);pu=math.asin(min(.95,d['pupil']/r));ir=math.asin(min(.97,d['iris']/r)) if d['iris'] else 0
    Q=np.sort(np.r_[Q,pu-.004,pu+.004,*( [ir-.004,ir+.004] if ir else [])]);n=len(Q);G=c+r*(np.cos(Q)[:,None,None]*lk+np.sin(Q)[:,None,None]*(np.cos(a)[None,:,None]*X+np.sin(a)[None,:,None]*Z));C=np.tile(c1(d['white'])[:3],(n*m,1)).astype(float);w=np.repeat(Q,m)
    if ir: C[w<ir]=c1(d['iris_material'])[:3]
    C[w<=pu]=lin('#0B0A0A');V=G.reshape(-1,3);F=[q[::-1] for q in grid_faces(n,m)]+[tuple(range(m)),tuple(range((n-1)*m,n*m))[::-1]];P.m('Eyeball').add(V,F,C);P.surf(V,F)
    for k,cover in((1,d['lid']),(-1,d['low_lid'])):
        if not cover: continue
        # a shell round the ball, from its edge in front over the top to the back
        g0=math.radians((.5-cover)*160);th=np.linspace(0,math.pi,30);ph=np.linspace(g0,math.radians(172),26);sh=np.stack([np.tile(-np.cos(th),(len(ph),1)),-np.sin(th)*np.cos(ph)[:,None],np.sin(th)*np.sin(ph)[:,None]*k],-1);i_,o_=sh*r*1.03,sh*r*1.15;f_=lambda q:np.array([-np.cos(th),-np.sin(th)*math.cos(q),np.sin(th)*math.sin(q)*k]).T*r;e=[f_(g0-.035)*1.05,f_(g0-.05)*1.09,f_(g0-.035)*1.13]
        G=np.concatenate([i_[::-1],e,o_]);t=math.radians(d['lid_tilt'])*(1 if c[0]>=0 else -1);cs,sn=math.cos(t),math.sin(t);G=np.stack([G[...,0]*cs-G[...,2]*sn,G[...,1],G[...,0]*sn+G[...,2]*cs],-1)+c;solid(P,G.reshape(-1,3),grid_faces(len(G),len(th),False),d['lid_material'])
def curve(L,x):
    if len(L)<3: return np.interp(x,L[:,0],L[:,1])
    c=catmull(np.c_[L,0*L[:,0]],np.linspace(0,1,80));return np.interp(x,c[:,0],c[:,1])
def mouth(P,d,on):
    """presses an opening into the surface it is on"""
    T=on[0];g=getattr(T,'G',None)
    if g is None: raise Bad('"on" must be a soft or blob part')
    k0=T.mat;z=[q[1] for q in d['line']];x=[q[0] for q in d['line']];lo,hi=min(z)-d['open']-.03,max(z)+.03;n,m=g.shape[:2];zz=g[:,:,2].mean(1);v=np.interp(np.linspace(lo,hi,90),zz,np.arange(n)/(n-1));v=np.unique(np.r_[np.arange(n)/(n-1),v]);w=.30;u=np.unique(np.r_[np.arange(m)/m,np.linspace(-w,w,300)%1]);A=np.stack([at(g,u,np.full(len(u),t))[0] for t in v]);T.B0=list(T.B);T.M.clear();T.B=[];n,m=A.shape[:2];solid(T,A.reshape(-1,3),grid_faces(n,m)+[tuple(range(m))[::-1],tuple(range((n-1)*m,n*m))],k0)
    L=np.array(sorted(d['line']),float);k=max(T.M,key=lambda q:T.M[q].k);M=T.M[k];V=np.concatenate(M.V);C=np.concatenate(M.C);x=V[:,0];zt=curve(L,x);u=np.clip((x-L[0,0])/(L[-1,0]-L[0,0]),0,1);op=d['open']*np.sin(math.pi*u)**.6;zb=zt-op;cy=T.B[0][0][:,1].mean();front=V[:,1]<cy;ins=front&(x>L[0,0])&(x<L[-1,0])&(V[:,2]<zt)&(V[:,2]>zb);h=np.maximum(op,1e-4);t=np.clip((V[:,2]-zb)/h,0,1);g=np.where(ins,np.minimum(1,np.minimum(t,1-t)*5)*np.minimum(1,np.minimum(u,1-u)*7),0)
    if ins.sum()<12: raise Bad('no part of the surface lies between this line and the opening. Check "line" and "open" against the grid')
    V[:,1]+=g*d['deep'];C[ins]=np.array(c1(d['material'])[:3])*(.8+.2*(1-g[ins]))[:,None]
    lip=front&~ins&(x>L[0,0]-.01)&(x<L[-1,0]+.01)&(np.minimum(abs(V[:,2]-zt),abs(V[:,2]-zb))<.03);V[lip,1]-=.008;M.V=[V];M.C=[C];T.B=[(V,M.F)]
# ---------------------------------------------------------------- things fixed on a surface
DIR=dict(side=(-1.,0,0),front=(0,1.,0),back=(0,-1.,0),right=(-1.,0,0),left=(1.,0,0))
def cast(on,v,Q,plain=False):
    """points [across, up] seen from one side -> places on the surface and which way it faces"""
    D=Vector(DIR[v]);p=[];n=[];i=0 if v in('front','back') else 1;Ts=[BVHTree.FromPolygons(b[0].tolist(),b[1]) for T in on for b in (getattr(T,'B0',T.B) if plain else T.B)]
    for a,z in Q:
        o=[0,0,z];o[i]=a;o=Vector(o)-D*30;h=[t.ray_cast(o,D) for t in Ts];h=[q for q in h if q[0] is not None]
        if h: q=min(h,key=lambda q:q[3]);nn=q[1] if q[1].dot(D)<0 else -q[1];p.append(q[0][:]);n.append(nn[:])
        else:
            far=o+D*30;ys=[t_ for T in on for t_ in (T.B[0][0][:,1 if i==0 else 0].min()*.8+T.B[0][0][:,1 if i==0 else 0].max()*.2,T.B[0][0][:,1 if i==0 else 0].max()*.8+T.B[0][0][:,1 if i==0 else 0].min()*.2)];far[1 if i==0 else 0]=min(ys) if D[1 if i==0 else 0]>0 else max(ys);q=min((t.find_nearest(far) for t in Ts),key=lambda q:q[3])
            if q[3]>.12: raise Bad(f'the point [{a}, {z}] is not on "{on[0].name}" when seen from the {v}')
            nn=q[1] if q[1].dot(D)<=.2 else -q[1];p.append(q[0][:]);n.append(nn[:])
    return np.array(p),np.array(n)
def dashes(P,p,n,mat,L=.045,gap=.03,r=.0075,closed=False):
    if closed: p=np.r_[p,p[:1]];n=np.r_[n,n[:1]]
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];k=max(1,int(round(s[-1]/(L+gap))));f=lambda t,A:np.stack([np.interp(t,s,A[:,i]) for i in range(3)],1)
    for i in range(k):
        t=(i+np.linspace(.08,.08+L/(L+gap),6))/k*s[-1];q=f(t,p)+f(t,n)*(np.array([-.5,.45,.75,.75,.45,-.5])*r)[:,None];kit.tube(P.m(mat),q,[r*.75,r,r,r,r,r*.75],c1(mat),7)
def seam(P,d,on):
    if d['where']=='ring' and len(on)>1 and len({T.kind+str(T.name) for T in on})==1: # left and right are two things, each gets its own ring
        for T in on: seam(P,d,[T])
        return
    v=d['seen_from'];w=d['where'];B=on[0].B[0][0];lo,hi=B.min(0),B.max(0)
    for T in on[1:]:
        for b in T.B: lo=np.minimum(lo,b[0].min(0));hi=np.maximum(hi,b[0].max(0))
    if d['points']: Q=np.array(d['points'],float);u=np.linspace(0,1,80);Q=np.c_[Q,0*Q[:,0]];Q=(catmull(Q,u) if len(Q)>2 and d['curved'] else np.stack([np.interp(u,np.linspace(0,1,len(Q)),Q[:,i]) for i in range(3)],1))[:,:2]
    elif w=='middle': z=np.linspace(lo[2],hi[2],90)[2:-2];z=z[(z>=(d['z'] or [-9,9])[0])&(z<=(d['z'] or [-9,9])[1])];c=0. if v in('front','back') else (lo[1]+hi[1])/2;c=c if d['at'] is None else d['at'];Q=np.c_[0*z+c,z]
    elif w=='ring': # all the way round at one height
        z=d['at'];a=np.linspace(0,2*math.pi,120,endpoint=False);c=(lo+hi)/2;p=[];n=[];Ts=[BVHTree.FromPolygons(b[0].tolist(),b[1]) for T in on for b in T.B]
        for t in a:
            D=Vector((-math.sin(t),math.cos(t),0));o=Vector((c[0],c[1],z))-D*20;h=[q for q in(k.ray_cast(o,D) for k in Ts) if q[0] is not None]
            if h: q=min(h,key=lambda q:q[3]);nn=q[1] if q[1].dot(D)<0 else -q[1];p.append(q[0][:]);n.append(nn[:])
        if len(p)<60: raise Bad(f'nothing of "{on[0].name}" is at height {z}. It goes from {lo[2]:.2f} to {hi[2]:.2f}')
        dashes(P,np.array(p),np.array(n),d['material'],d['stitch'],d['stitch']*.65,d['size'],True);return
    p,n=cast(on,v,Q);dashes(P,p,n,d['material'],d['stitch'],d['stitch']*.65,d['size'])
def inside(q,p):
    x,y=p[:,0],p[:,1];o=np.zeros(len(p),bool);n=len(q)
    for i in range(n): a,b=q[i],q[i-1];k=(a[1]>y)!=(b[1]>y);o^=k&(x<(b[0]-a[0])*(y-a[1])/((b[1]-a[1]) or 1e-9)+a[0])
    return o
def patch(P,d,on):
    """a flat piece of cloth or leather lying on a surface"""
    q=np.array(d['points'],float);k=d['round']
    if k: # cut the corners round
        o=[]
        for i in range(len(q)):
            a,b,c=q[i-1],q[i],q[(i+1)%len(q)];e,f=min(k,np.linalg.norm(a-b)*.45),min(k,np.linalg.norm(c-b)*.45);s,t=b+norm(a-b)*e,b+norm(c-b)*f;o+=[(1-u)**2*s+2*u*(1-u)*b+u*u*t for u in np.linspace(0,1,6)]
        q=np.array(o)
    E=[];st=max(.012,np.ptp(q,0).max()/40)
    for a,b in zip(q,np.roll(q,-1,0)): m=max(1,int(np.linalg.norm(b-a)/st));E+=[a+(b-a)*i/m for i in range(m)]
    E=np.array(E);X,Z=np.meshgrid(np.arange(q[:,0].min(),q[:,0].max(),st),np.arange(q[:,1].min(),q[:,1].max(),st));I=np.c_[X.ravel(),Z.ravel()];I=I[inside(E,I)];dist=np.min(np.linalg.norm(I[:,None]-E[None],axis=2),1) if len(I) else np.zeros(0);I=I[dist>st*.5];dist=dist[dist>st*.5] if len(dist) else dist
    A=np.r_[E,I];r=delaunay_2d_cdt([Vector(a) for a in A],[],[list(range(len(E)))],1,1e-6);A=np.array([v[:] for v in r[0]]);tri=[tuple(t) for t in r[2]];p,n=cast(on,d['seen_from'],A);m=len(A);ds=np.min(np.linalg.norm(A[:,None]-E[None],axis=2),1);t=d['thick'];bl=np.clip(ds/max(t*1.2,.01),0,1);h=t*(.55+.45*np.sqrt(1-(1-bl)**2))+d['lift']
    top=p+n*h[:,None];bot=p-n*.02;V=np.r_[top,bot];ori=np.sign(np.cross(top[tri[0][1]]-top[tri[0][0]],top[tri[0][2]]-top[tri[0][0]])@n[tri[0][0]]) or 1;F=[t_ if ori>0 else t_[::-1] for t_ in tri];cnt={}
    for f in F:
        for a,b in zip(f,f[1:]+f[:1]): cnt[(a,b)]=1
    F+=[(b,a,a+m,b+m) for a,b in cnt if (b,a) not in cnt];solid(P,V,F,d['material'])
    if d['stitched']: c=E.mean(0);i=E+np.array([norm(c-e) for e in E])*d['stitch_in'];p,n=cast(on,d['seen_from'],i);dashes(P,p+n*(t*.95+d['lift']),n,d['stitched'],closed=True)
def button(P,d,on):
    p,n=cast(on,d['seen_from'],[d['at']]);p,n=p[0],norm(n[0]);f=kit.frame(p+n*d['lift'],norm(np.cross([0,0,1.],n)),(0,0,1.));r=d['size']/2;t=d['thick'];prof=[(.001,t*.55),(r*.62,t*.55),(r*.72,t*.85),(r*.86,t),(r*.97,t*.8),(r,t*.4),(r*.95,0),(.001,-.02)];m=48;a=np.arange(m)*2*math.pi/m
    G=np.array([[(q*math.cos(b),q*math.sin(b),z) for b in a] for q,z in prof]);V=f(G.reshape(-1,3));P.m(d['material']).add(V,[q for q in grid_faces(len(prof),m)],vcol(d['material'],len(V),.02));P.surf(V,grid_faces(len(prof),m))
    h=d['holes'];hr=r*.11
    for i in range(h): b=math.pi*(2*i/h+.25);q=f(np.array([[r*.26*math.cos(b),r*.26*math.sin(b),t*.57]]))[0];kit.tube(P.m('dark'),np.array([q-n*.004,q+n*.002]),hr,lin('#1A0F08'),12)
    if d['loop']: x=np.linspace(0,1,24);L=np.stack([r*.1+r*1.35*np.sin(math.pi*x)**.7,(x-.5)*r*.35,0*x+t*.5],1);kit.tube(P.m(d['loop']),f(L),r*.075,c1(d['loop']),8)
# ---------------------------------------------------------------- clothes
def garment(P,d,on):
    """a hollow piece of clothing round the body: coat, skirt, shirt, dress"""
    d=dict(d)
    if d['picture']=='dressed' and not d['skip_front'] and d.get('z'): # where do the arms join it? From there up the outline says nothing about the cloth
        q=view('dressed','front');M=q['M'];h,w=M.shape;z0,z1=d['z'];zz=np.arange(z0+.02,z0+.02+.55*(q['b1']-q['b0']),.0035*(q['b1']-q['b0']));c=int((0-q['a0'])/(q['a1']-q['a0'])*w);E=[];pit=None
        for t in zz:
            r=M[min(h-1,max(0,int((q['b1']-t)/(q['b1']-q['b0'])*h)))];a=b=c
            while a>0 and r[a-1]: a-=1
            while b<w-1 and r[b+1]: b+=1
            E.append((a,b))
            if len(E)>14 and (b-a)>1.07*min(y-x for x,y in E[8:]): pit=t;break # a coat gets narrower upwards. Where it grows, a sleeve has joined it
        if pit is not None and pit>z0+.2*(z1-z0):
            M2=np.zeros_like(M)
            for t in np.linspace(z0,pit,h):
                j=min(h-1,max(0,int((q['b1']-t)/(q['b1']-q['b0'])*h)));r=M[j];a=b=c
                if not r[c]: continue
                while a>0 and r[a-1]: a-=1
                while b<w-1 and r[b+1]: b+=1
                M2[j,a:b+1]=True # only what hangs together with the middle, not the arms beside it
            PIC['_cloth']=dict(PIC['dressed'],front=dict(q,M=M2));d['picture']='_cloth';pit-=.04;d['skip_front']=[[pit,z1]];d['skip_side']=d['skip_side'] or [[pit,z1]];u=(q['a1']-q['a0'])/w;e=[(q['a0']+a*u,q['a0']+b*u) for a,b in E[:-2]];d['x']=d['x'] or [min(a for a,_ in e)-.01,max(b for _,b in e)+.02]
        if d['top'] is None and pit is not None and 'body' in PIC:
            H_=PIC['body']['front']['b1']-PIC['body']['front']['b0'];t=np.linspace(pit-.02,pit+.4*H_,60);w_=np.ptp(span('body','front',t),axis=1);t=np.linspace(t[int(np.nanargmax(w_))],t[int(np.nanargmax(w_))]+.2*H_,40);w_=np.ptp(span('body','front',t),axis=1);k_=int(np.nanargmin(w_));zn=float(t[k_])
            if 0<k_<39 and z1>zn+.05: raise Bad(f'goes up to z {z1}, but the neck is at z {zn:.2f}. A coat or shirt ends at the neck. What stands higher in the picture is the hood or collar, a part of its own. Write "z": [{z0}, {zn:.2f}]')
            t=np.linspace(z1-.1,z1+.25,30);g=lambda v:float(np.nanmin(np.ptp(span('body',v,t),axis=1)));d['top']=[1.4*g('front'),1.4*g('side')]
    R=rings_(d);k=int(np.argmax((R[:,2]-R[:,1])*(R[:,0]<R[0,0]+.12*(R[-1,0]-R[0,0]))));R[:k,1:]=R[k,1:] # the hem looks curved from above, but it is as wide as just over it
    if d['top']:
        a,b=d['top'];c=R[:,1:].copy();cx,cy=(c[:,0]+c[:,1])/2,(c[:,2]+c[:,3])/2;z=R[:,0]
        for i,(lo,hi,mid,half,sk) in enumerate(((1,2,cx,a/2,d['skip_front']),(3,4,cy,b/2,d['skip_side']))):
            s0=min([q[0] for q in sk or [] if q[1]>=z[-1]-.03] or [z[-1]-.35*(z[-1]-z[0])]);u=np.clip((z-s0)/(z[-1]-s0),0,1);k=int(np.argmin(abs(z-s0)));w0=(R[k,hi]-R[k,lo])/2;w=np.where(u>0,half+(w0-half)*np.sqrt(np.clip(1-u**d['shoulder'],0,1)),(R[:,hi]-R[:,lo])/2);kk=(z<s0-.01)&(z>s0-.4*(s0-z[0]));tp=min(0.,np.polyfit(z[kk],(R[kk,hi]-R[kk,lo])/2,1)[0]) if kk.sum()>4 else 0.;w=np.where(u>0,np.minimum(w,np.maximum(half,w0+tp*(z-s0))),w);R[:,lo],R[:,hi]=mid-w,mid+w
    Z=np.concatenate([b[0] for T in on for b in T.B]) if on else None
    m=120;G=tilted(loft(R,m,d['square'],d['grow']),d)
    if d['folds']: # soft folds, deeper near the hem
        a=np.arange(m)*2*math.pi/m;t=1-np.linspace(0,1,len(G));w=(np.sin(a*d['folds']+.6)+.5*np.sin(a*(d['folds']*2-1)+2.))*.5;c=G.mean(1,keepdims=True);v=(G-c)*[1,1,0];v/=np.linalg.norm(v,axis=-1,keepdims=True)+1e-9;G=G+v*(w[None]*(t**1.5)[:,None]*d['fold_deep'])[...,None]
    on=[q for q in on or [] if q.name not in P.hides] # what it hides cannot poke through
    if on: # never let the body poke through
        T=[BVHTree.FromPolygons(b[0].tolist(),b[1]) for q in on for b in q.B];c=G.mean(1);g=d['gap']
        for i in range(len(G)):
            for j in range(m):
                v=G[i,j]-c[i];r=np.linalg.norm(v)
                if r<1e-6: continue
                v/=r
                for t in T:
                    h=t.ray_cast(Vector(c[i]+v*4),Vector(-v))
                    if h[0] is not None and h[3]<4 and 4-h[3]+g>r and 4-h[3]<r+.25: r=4-h[3]+g
                G[i,j]=c[i]+v*r
        G=(G+np.roll(G,1,1)+np.roll(G,-1,1))/3
    n=len(G);c=G.mean(1,keepdims=True);t=d['thick'];v=(G-c)*[1,1,0];v/=np.linalg.norm(v,axis=-1,keepdims=True)+1e-9;I=G-v*t;S=[I[::-1],[ (G[0]+I[0])/2-[0,0,t*.45]],G,[(G[-1]+I[-1])/2+[0,0,t*.45]],I[-1:]];K=np.concatenate([np.asarray(s) for s in S])
    solid(P,K.reshape(-1,3),grid_faces(len(K),m),d['material']);P.G=G;P.B=[(G.reshape(-1,3),grid_faces(n,m))]
def bag(P,d):
    """an open bag: a rim that goes round, and a bottom. Hoods, pouches, sacks"""
    R=np.array(d['rim'],float);m=96;C=np.r_[R,R[:1]];u=np.linspace(0,1,m*3);k=len(R);w=np.arange(-1,k+2);Q=np.array([R[i%k] for i in w]);t=u*k;i=np.minimum(t.astype(int),k-1);f=(t-i)[:,None];g=lambda a:Q[i+a];L=.5*((2*g(1))+(g(2)-g(0))*f+(2*g(0)-5*g(1)+4*g(2)-g(3))*f**2+(3*g(1)-g(0)-3*g(2)+g(3))*f**3);s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(L,axis=0),axis=1))];q=np.linspace(0,s[-1],m,endpoint=False);L=np.stack([np.interp(q,s,L[:,j]) for j in range(3)],1)
    b=np.array(d['bottom'],float);c=L.mean(0);n=26;t=np.linspace(0,1,n);full=d['full'];ex=1/max(.2,full)/2;G=np.array([c+(b-c)*q+(L-c)*max(0,1-q**2.2)**ex for q in t[::-1]*.0+np.sin(t[::1]*math.pi/2*.985)])
    if d['puff']: v=L-c;v/=np.linalg.norm(v,axis=1)[:,None];G+=np.sin(math.pi*np.minimum(1,t*1.15))[:,None,None]*v[None]*d['puff']
    ce=(c+b)/2;out=G-ce;out/=np.linalg.norm(out,axis=-1,keepdims=True)+1e-9;I=G-out*d['thick'];K=np.concatenate([G[::-1],[(G[0]+I[0])/2+(c-b)/(np.linalg.norm(c-b)+1e-9)*d['thick']*.4],I]);V=K.reshape(-1,3);F=grid_faces(len(K),m)+[tuple(range(m))[::-1],tuple(range((len(K)-1)*m,len(K)*m))];solid(P,V,F,d['material']);P.B=[(G.reshape(-1,3),grid_faces(n,m))]
    if d['stitched']: e=np.array([(G[1]*.0+G[0]*.55+G[2]*.45)])[0];dashes(P,e+out[1]*.004,out[1],d['stitched'],closed=True)
def band(P,d,on):
    """a strip: scarf, belt, ribbon, strap. Either wrapped round something at a height, or along points"""
    n=160
    if d['thick']>.5*d['wide']: raise Bad(f'"thick" {d["thick"]} makes a tube like a lifebuoy. Cloth is flat: at most half of "wide", here {.4*d["wide"]:.2f}')
    if d['around'] is not None:
        z=d['around'];B=np.concatenate([b[0] for T in on for b in T.B]) if on else None
        if B is None: raise Bad('"around" also needs "on": the parts it goes round')
        k=abs(B[:,2]-z)<max(.03,d['wide']*.5)
        if k.sum()<10: raise Bad(f'nothing is at height {z}')
        c=B[k].mean(0);a=np.linspace(0,2*math.pi,n,endpoint=False);r=[];Ts=[BVHTree.FromPolygons(b[0].tolist(),b[1]) for T in on for b in T.B]
        for t in a:
            D=Vector((-math.sin(t),math.cos(t),0));e=0
            for zz in np.linspace(z-d['wide']*.3,z+d['wide']*.3,3):
                o=Vector((c[0],c[1],zz))-D*10
                for q in Ts:
                    h=q.ray_cast(o,D)
                    if h[0] is not None and h[3]<10: e=max(e,10-h[3])
            r.append(e)
        r=np.array(r);r=np.where(r>0,r,np.median(r));K=np.exp(-.5*(np.arange(-12,13)/6)**2);K/=K.sum();r=np.maximum(np.convolve(np.r_[r[-12:],r,r[:12]],K,'valid'),0)+d['thick']*.5+d['gap'];C=np.c_[c[0]+r*np.sin(a),c[1]-r*np.cos(a),z-d['droop']*np.cos(a)];closed=True;O=np.c_[np.sin(a),-np.cos(a),0*a]
    else:
        if not d['points']: raise Bad('needs "around" (a height) or "points"')
        closed=False;C=path(d['points'],n)
        if on and d['seen_from']:
            i=0 if d['seen_from'] in('front','back') else 1;p,nn=cast(on,d['seen_from'],np.c_[C[:,i],C[:,2]]);K=np.ones(15)/15;sm=lambda A:np.stack([np.convolve(np.pad(A[:,j],7,'edge'),K,'valid') for j in range(3)],1);O=sm(nn);O/=np.linalg.norm(O,axis=1)[:,None];C=sm(p)+O*(d['thick']*.5+d['gap']+.012)
        else: O=np.tile(np.array([0,-1.,0]),(n,1)) if abs(np.ptp(C[:,1]))<np.ptp(C[:,0])+np.ptp(C[:,2]) else np.tile(np.array([0,0,1.]),(n,1))
    T=np.roll(C,-1,0)-np.roll(C,1,0) if closed else np.gradient(C,axis=0);T/=np.linalg.norm(T,axis=1)[:,None]+1e-9;S=np.cross(O,T);S/=np.linalg.norm(S,axis=1)[:,None]+1e-9;O=np.cross(T,S);m=32;a=np.arange(m)*2*math.pi/m;fx=np.sign(np.cos(a))*abs(np.cos(a))**.55;fy=np.sign(np.sin(a))*abs(np.sin(a))**.8
    inn=.80 if d['knit'] else 1.;mk=lambda k:C[:,None]+S[:,None]*(fx*d['wide']/2*(1 if k==1 else .95))[None,:,None]+O[:,None]*(fy*d['thick']/2*k)[None,:,None];G=mk(inn);G=np.r_[G,G[:1]] if closed else G;F=grid_faces(len(G),m)
    if not closed: F+=[tuple(range(m))[::-1],tuple(range((len(G)-1)*m,len(G)*m))]
    H=mk(1.);H=np.r_[H,H[:1]] if closed else H;L=float(np.linalg.norm(np.diff(C,axis=0),axis=1).sum());st=d['stripes'];V=G.reshape(-1,3)
    if st: i=(np.linspace(0,.9999,len(G))*st['count']).astype(int)%len(st['colours']);cs=np.array([c1(q)[:3] for q in st['colours']]);solid(P,V,F,st['colours'][0],np.repeat(cs[i],m,0))
    else: solid(P,V,F,d['material'])
    if d['knit']: knit(P,lambda u,v:at(H,u,v),d['material'],d['knit']*2,girth(H),L,st)
    if d['fringe'] and not closed:
        e=C[-1];t=T[-1];k=d['fringe_count'];names=st['colours'] if st else [d['material']]
        for j in range(k): x=((j+.5)/k-.5)*d['wide']*.95;q=np.linspace(0,1,14)[:,None];ln=d['fringe']*(1+kit.rng.normal()*.05);p=e+S[-1]*x*(1+.18*q)+t*ln*q-t*.02+O[-1]*.01*np.sin(q*3+j);rope(P,p,d['wide']/k*.52,names[j%len(names)])
# ---------------------------------------------------------------- yarn hair
def rope(P,p,r,mat,ply=3,turn=None,shade=1.):
    """a thick twisted thread with a round end"""
    p=np.asarray(p,float);L=np.linalg.norm(np.diff(p,axis=0),axis=1).sum();n=max(12,int(L/(r*.30)));p=path(p,n) if len(p)>1 else p;m=18;k=np.linspace(0,L,n);T=np.gradient(p,axis=0);T/=np.linalg.norm(T,axis=1)[:,None]+1e-9;u=norm(np.cross(T[0],[.3,.5,.8]));U=[]
    for t in T: u=norm(u-t*(u@t));U.append(u)
    U=np.array(U);B=np.cross(T,U);tw=k/(r*(turn or 3.4))*2*math.pi*ply/2;a=np.arange(m)*2*math.pi/m;gr=abs(np.cos((ply*a[None]-tw[:,None])/2))**.8;R=r*(.70+.36*gr);e=np.sqrt(np.clip(1-(1-np.clip((L-k)/(r*1.1),0,1))**2,.02,1))*np.sqrt(np.clip(1-(1-np.clip(k/(r*.8),0,1))**2,.01,1));R=R*e[:,None];V=p[:,None]+R[...,None]*(np.cos(a)[None,:,None]*U[:,None]+np.sin(a)[None,:,None]*B[:,None]);c=np.array(PAL[mat][1][kit.rng.integers(len(PAL[mat][1]))][:3],float)*(1+kit.rng.normal()*.05)*shade
    C=c*(.45+.58*gr)[...,None];P.m(mat).add(V.reshape(-1,3),grid_faces(n,m)+[tuple(range(m))[::-1],tuple(range((n-1)*m,n*m))],C.reshape(-1,3))
def seenhair(s,p,n):
    """does the hair picture show hair at this place of the surface? looks in the view that faces it"""
    q=PIC[s];v='front' if -n[1]>=max(abs(n[0]),0) else 'back' if n[1]>abs(n[0]) and 'back' in q else 'side'
    if v not in q: v='front'
    def look(v):
        g=q[v];M=g['M'];a=p[1] if v=='side' else p[0];i=int((a-g['a0'])/(g['a1']-g['a0'])*M.shape[1]);j=int((g['b1']-p[2])/(g['b1']-g['b0'])*M.shape[0]);return 0<=i<M.shape[1] and 0<=j<M.shape[0] and bool(M[j,i])
    return look(v)
def yarn(P,d,on):
    """threads lying in rows over the head, wherever the hair picture shows hair"""
    s=d['picture'];r=d['size']/2;L=d['long'];T=on[0];G=T.G if hasattr(T,'G') else None
    if G is None: raise Bad('"on" must be a soft or blob part, for example the head')
    if s not in PIC: raise Need(f'there is no picture set "{s}"')
    z0,z1=G[...,2].min(),G[...,2].max();gs=PIC[s]['front'];top=min(z1,gs['b1'] if d['z'] is None else d['z'][1]);bot=gs['b0'] if d['z'] is None else d['z'][0];rows=np.arange(top-r,max(bot,z0)+L*.25,-d['row']);b0=getattr(T,'B0',T.B)[0];B=BVHTree.FromPolygons(b0[0].tolist(),b0[1]);cx=G.reshape(-1,3).mean(0);cnt=0;ex=d['not_at'] or []
    for i,z in enumerate(rows):
        g=G[int(np.argmin(abs(G[:,0,2]-z)))];ln=np.linalg.norm(np.roll(g,-1,0)-g,axis=1).sum();k=max(6,int(ln/(d['size']*d['spread'])));lift=r*(.6+1.1*(i%2)*.5)
        for j in range(k):
            u=(j+.5*(i%2)+kit.rng.normal()*.12)/k;m=len(g);f=u%1*m;a=int(f);p=g[a]*(1-f+a)+g[(a+1)%m]*(f-a);h=B.find_nearest(Vector(p));n=np.array(h[1][:]);n=n if n@(p-cx)>0 else -n
            if not seenhair(s,p,n) or any(e[0]<p[0]<e[1] and e[2]<p[2]<e[3] and p[1]<cx[1] for e in ex): continue
            q=[p+n*lift];ll=min(L*(1+kit.rng.normal()*.10),max(L*.35,(z-gs['b0'])*1.12));st=10;sw=kit.rng.normal()*.35;dr=np.array([sw*.25,0,-1.])
            for e in range(st):
                x=q[-1]+norm(dr-n*(dr@n)*(.9 if e<st*.7 else .5))*ll/st;h=B.find_nearest(Vector(x));b=np.array(h[0][:]);n2=np.array(h[1][:]);n2=n2 if n2@(b-cx)>0 else -n2;out=lift+(d['puff']*((e+1)/st)**1.2);dd=(x-b)@n2
                if x[2]>z0: x=x+n2*(out-dd)
                else: x=x+np.r_[norm(x[:2]-cx[:2])*0.,0]
                n=n2;q.append(x);dr=np.array([sw*.25*math.cos(e*.7),0,-1.])
            rope(P,np.array(q),r*(1+kit.rng.normal()*.05),d['material'],shade=1-.10*((i+1)%2)*.6);cnt+=1
    if cnt<4: raise Bad(f'only {cnt} threads found a place. Check that the "{s}" picture shows hair on this part')
    P.count=cnt
def lock(P,d,on):
    """a bundle of threads side by side: eyebrow, moustache half, fringe, ponytail"""
    Q=np.array(d['line'],float);n=d['count'];v=d['seen_from'];u=np.linspace(0,1,40);L=np.stack([np.interp(u,np.linspace(0,1,len(Q)),Q[:,i]) for i in(0,1)],1) if len(Q)<3 else catmull(np.c_[Q,0*Q[:,0]],u)[:,:2];r=d['size']/2;fall=np.array(d['fall'],float);PP=[];NN=[]
    for j in range(n):
        t=(j+.5)/n;a=np.array([np.interp(t,u,L[:,0]),np.interp(t,u,L[:,1])]);e=1-d['taper']*abs(2*t-1)**2;W=np.linspace(0,1,11)[:,None];w=a-fall*e*.5+fall*e*W+np.array([0,1.])*d['arch']*(4*W*(1-W))*np.linalg.norm(fall)*.5;p,nn=cast(on,v,w,True);PP.append(p);NN.append(nn)
    ax=1 if v in('front','back') else 0;sg=-1 if v in('front','side') and ax==1 else 1;far=max((q[:,ax]*sg).max() for q in PP)
    for p,nn in zip(PP,NN):
        f=d['flat'];p=p.copy();p[:,ax]=p[:,ax]*(1-f)+far*sg*f;nn=nn*(1-f)+f*np.eye(3)[ax]*sg;nn/=np.linalg.norm(nn,axis=1)[:,None];h=d['lift']+r*.8+d['puff']*np.sin(math.pi*np.linspace(.05,.95,11));rope(P,p+nn*h[:,None],r*(1+kit.rng.normal()*.04),d['material'])

# ---------------------------------------------------------------- materials
def add(k,surf,*h): PAL[k]=(surf,[lin(q) for q in h]);PT.BASE[k]=PAL[k]
add('felt','Felt','#E08A1E','#DB831A','#E59126');add('yarn','Yarn','#E9D6B4','#E2CDA8','#EFDFC2');add('wool','Yarn','#27315F','#222B55');add('redwool','Yarn','#A3202A');add('oilcloth','Oilcloth','#E9B51C','#E4AF18');add('rubber','Rubber','#40542E','#3C4F2B');add('thread','Thread','#EFDDAE');add('whiteball','Eyeball','#F4EFE4');add('wooden','Wood','#A9713F','#A06A3A');add('leather','Oilcloth','#7A4A2A');add('plastic','Rubber','#C93A34');add('cotton','Felt','#D8D2C4');add('skin','Skin','#E0A98A','#DDA585')
def materials():
    base()
    s=kit.surf
    PT.MATS.update(Felt=s('Felt',.95,grain=95,gstr=.30,bump=.5,dirt=.15,sheen=.0,spec=.06,dist=.012),Yarn=s('Yarn',.92,grain=70,gstr=.12,bump=.35,dirt=.12,spec=.05,dist=.006),Oilcloth=s('Oilcloth',.40,grain=9,gstr=.03,bump=.30,dirt=.12,spec=.28,dist=.02),Rubber=s('Rubber',.42,grain=7,gstr=.14,bump=.12,dirt=.6,spec=.5),Thread=s('Thread',.85,grain=60,gstr=.1,bump=.2,dirt=.35),Eyeball=s('Eyeball',.14,grain=3,gstr=.02,bump=0.,dirt=.25,spec=.6),Skin=s('Skin',.5,grain=40,gstr=.05,bump=.05,dirt=.25));fibres(PT.MATS['Felt'],42,2.2)
def fibres(m,sc,dist,rough=.6):
    for q in m.node_tree.nodes:
        if q.type=='TEX_NOISE' and q.inputs['Scale'].default_value>20: q.inputs['Scale'].default_value=sc;q.inputs['Distortion'].default_value=dist;q.inputs['Detail'].default_value=3;q.inputs['Roughness'].default_value=rough
base=PT.materials;PT.materials=materials
PT.SMOOTH|={'Felt','Yarn','Oilcloth','Rubber','Thread','Eyeball','Skin'}
# ---------------------------------------------------------------- the list
PT.CAT_ALL=dict(PT.CAT);KEEP=('turned','ring','rope','sphere','block','beam','shape');OLD={k:PT.CAT[k] for k in KEEP};PT.CAT.clear()
ST='stripes';FL='line';SIDE=one('front','side','back','left','right');SKIP='ranges'
MEAS=dict(z=(R2,None),x=(R2,None),y=(R2,None),skip_front=(SKIP,None),skip_side=(SKIP,None),deep=(NUM,None),y_mid=(NUM,0.),rings=('rings',None),even=('yes/no',True),square=(NUM,2.),grow=(NUM,0.),detail=(NUM,.6),ends=(one('round','flat','flat top','flat bottom'),'round'),roundness=(NUM,.6),tilt=(NUM,None),move=(P3,None))
def fix(name,fn,about,req,opt=None,on='needed',phase=1): PT.CAT[name]=dict(fn=fn,about=about,req=req,opt=opt or {},face=False,on=on,phase=phase)
S=dict(material=MATN);F_=lambda x:{'picture':('word',x)}
fix('soft',soft,'A rounded shape measured from the pictures: head, trunk, foot, boot, hat. Give z (bottom and top) and the kit reads its width in the front view and its depth in the side view. x and y keep the measuring between two lines, so a neighbour is not measured too. skip_front / skip_side: heights where something else sticks out (an arm, a nose); the kit draws a smooth line across. knit: how many stitches go round, for woolly things. brim: height of a turned-up edge at the bottom of a hat. on: the part it sits round (a hat on the head, a boot on the leg): the kit then moves it there, so that nothing sticks out beside it.',S,dict(MEAS,**F_('body'),knit=(NUM,0),stripes=(ST,None),brim=(NUM,0),brim_thick=(NUM,.05)),'maybe',0)
fix('limb',limb,'A tube along points: arm, leg, tail, sleeve, trouser leg. Put the points along the middle. Without r the kit measures how thick it is in the front view. grow makes it a little thicker (a sleeve over an arm). open leaves the last end hollow, cuff is the length of a turned-up end.',dict(points=PTS,material=MATN),dict(r=('radii',None),flat=(NUM,1.),grow=(NUM,0.),open=('yes/no',False),cuff=(NUM,0),**F_('body')),None,0)
fix('hand',hand,'A soft hand: palm, round fingers and a thumb, melted together. at is the wrist, to is the tip of the longest finger. fan says how the fingers lie beside each other: up (one above the other) or front (one behind the other).',dict(at=P3,to=P3,wide=NUM,material=MATN),dict(fingers=('count',4),finger_part=(NUM,.42),thumb=(one('up','down','front','back','none'),'front'),fan=(one('up','front'),'front'),curl=(NUM,0.),wrist=(NUM,None)),None,0)
fix('blob',blob,'A ball or egg: nose, tail, pompom, paw. size is one number, or [wide, deep, tall]. Easiest: at [x, z] from the front view and on: the kit finds the surface; out is how much of it stands out (0.5 half, 1 all).',dict(at='p23',size='size3',material=MATN),dict(tilt=(NUM,0.),out=(NUM,.85)),'maybe',2)
fix('eye',eye,'An eyeball with a pupil and eyelids. r is half its width. Easiest: at [x, z] from the front view and on: the head; out is how much of the ball stands out. lid is how far the upper lid is closed (0 open, 0.5 half, 1 shut). lid_tilt lifts the outer end, in degrees. look moves the pupil: [right, up], small numbers. Use mirror x for the other eye.',dict(at='p23',r=NUM,pupil=NUM,lid_material=MATN),dict(out=(NUM,.6),lid=(NUM,0.),low_lid=(NUM,0.),lid_tilt=(NUM,0.),look=(P2,[0,0]),iris=(NUM,0),iris_material=(MATN,'bluecloth'),white=(MATN,'whiteball')),'maybe',2)
fix('mouth',mouth,'An open mouth pressed into the head. line is the upper edge of the opening, points [x, z] from left to right. open is how tall it is in the middle.',dict(line=FL,open=NUM),dict(deep=(NUM,.08),material=(MATN,'redcloth')),'needed',1)
fix('garment',garment,'A hollow piece of clothing round the body: coat, dress, skirt, shirt. Measured like soft, from the picture of the piece or the dressed picture. Give the body parts under it in "on": the kit keeps the cloth outside them. Skip the heights where the sleeves are. top is the size of the neck hole [wide, deep]: from the start of the last skip range up, the cloth curves in to it (shoulder 2 round, 1 straight).',S,dict(MEAS,**F_('dressed'),thick=(NUM,.03),gap=(NUM,.02),folds=('count0',0),fold_deep=(NUM,.02),top=(P2,None),shoulder=(NUM,2.)),'maybe',2)
fix('bag',bag,'An open bag: hood, pouch, sack. rim is a closed line of points round the opening, bottom is its lowest point. puff makes it bulge.',dict(rim=PTS,bottom=P3,material=MATN),dict(thick=(NUM,.025),puff=(NUM,.03),full=(NUM,1.),stitched=(MATN,None)),None,2)
fix('band',band,'A strip: scarf, belt, ribbon, strap, trim. Round something: around (a height) and on. Or along points; with on and seen_from it lies on that surface. droop lowers the front. knit is how many stitches across. fringe is the length of the threads at the end.',dict(wide=NUM,thick=NUM,material=MATN),dict(around=(NUM,None),points=(PTS,None),seen_from=(SIDE,None),gap=(NUM,.0),droop=(NUM,0.),knit=(NUM,0),stripes=(ST,None),fringe=(NUM,0),fringe_count=('count',7)),'maybe',3)
fix('patch',patch,'A flat piece lying on something: pocket, collar flap, badge, cheek, spot. points [across, up] as seen from seen_from. stitched: colour of a line of stitches along its edge.',dict(points='flat',seen_from=SIDE,material=MATN),dict(thick=(NUM,.02),round=(NUM,.03),lift=(NUM,0.),stitched=(MATN,None),stitch_in=(NUM,.025)),'needed',4)
fix('seam',seam,'A line of hand stitches on something. where: middle (a line up the middle, seen from that side), ring (all the way round at height at), or points [across, up].',{},dict(seen_from=(SIDE,'front'),where=(one('middle','ring','points'),'middle'),at=(NUM,None),z=(R2,None),points=(FL,None),curved=('yes/no',True),material=(MATN,'thread'),stitch=(NUM,.045),size=(NUM,.008)),'needed',5)
fix('button',button,'A round button with holes, on something. loop: material of a small loop beside it.',dict(at=P2,size=NUM,material=MATN),dict(seen_from=(SIDE,'front'),holes=('count0',4),thick=(NUM,.03),lift=(NUM,0.),loop=(MATN,None)),'needed',5)
fix('yarn',yarn,'Hair or a beard of thick threads. The kit lays rows of threads over the part it is on, everywhere the hair picture shows hair. You only give size (how thick a thread is), long, and row (how far one row is below the last). not_at: boxes [left, right, bottom, top] in the front view to leave free (eyebrows, moustache, mouth).',dict(size=NUM,long=NUM,row=NUM,material=MATN),dict(**F_('hair'),z=(R2,None),spread=(NUM,1.05),puff=(NUM,.05),not_at=('boxes',None)),'needed',4)
fix('lock',lock,'A bundle of threads side by side: an eyebrow, half a moustache, a fringe. line is where the middles of the threads lie, points [across, up]. fall is which way each thread runs and how long it is, [across, up]. arch bends them upward. flat 1 keeps them all standing out as far as the foremost one (eyebrows on a forehead that slopes back), 0 follows the surface.',dict(line=FL,fall=P2,size=NUM,count='count',material=MATN),dict(seen_from=(SIDE,'front'),flat=(NUM,0.),puff=(NUM,.03),lift=(NUM,0.),arch=(NUM,.2),taper=(NUM,.35)),'needed',5)
PT.CAT.update({k:dict(v,on=None,phase=0) for k,v in OLD.items()})
