"""Living things of any shape. Every body is a set of chains (spine, legs, tail, wings ...).
The same chains make the skin (a smooth distance field) and the skeleton, so whatever can be modelled can also move.
Axes: x = left/right, front = -y, z = up, metres. A point is [x, y, z, half width, other half width]."""
import numpy as np, math, zlib
import openvdb as vdb
A=np.array
def nrm(v): return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)
def spline(P,n=10):
    """a smooth line through all points (centripetal, so it never loops), n steps for each piece; returns samples and their position 0..k in points"""
    P=A(P,float);k=len(P)
    if k==2: t=np.linspace(0,1,n+1);return P[0]+(P[1]-P[0])*t[:,None],t
    Q=np.vstack([2*P[0]-P[1],P,2*P[-1]-P[-2]]);O=[];U=[]
    for i in range(1,k):
        p0,p1,p2,p3=Q[i-1:i+3];d=[max(1e-4,np.linalg.norm((b-a)[:3])**.5) for a,b in((p0,p1),(p1,p2),(p2,p3))]
        t0,t1,t2,t3=0,d[0],d[0]+d[1],sum(d);t=np.linspace(t1,t2,n,endpoint=False)[:,None]
        a1=(t1-t)/(t1-t0)*p0+(t-t0)/(t1-t0)*p1;a2=(t2-t)/(t2-t1)*p1+(t-t1)/(t2-t1)*p2;a3=(t3-t)/(t3-t2)*p2+(t-t2)/(t3-t2)*p3
        b1=(t2-t)/(t2-t0)*a1+(t-t0)/(t2-t0)*a2;b2=(t3-t)/(t3-t1)*a2+(t-t1)/(t3-t1)*a3
        O.append((t2-t)/(t2-t1)*b1+(t-t1)/(t2-t1)*b2);U.append(i-1+np.linspace(0,1,n,endpoint=False))
    O=np.vstack(O+[P[-1:]]);O[:,3:]=np.maximum(O[:,3:],P[:,3:].min()*.6);return O,np.append(np.concatenate(U),k-1)
class Limb:
    def __init__(s,d,side=0):
        s.d=d;s.name=d['name']+('' if not side else ' L' if side>0 else ' R');s.side=side;s.type=d.get('type','limb')
        P=[list(p)+[p[3]]*(5-len(p)) for p in d['points']];P=A(P,float)
        if side<0: P[:,0]*=-1
        s.P=P;s.C,s.U=spline(P,d.get('_n',10));st=d.get('stiff',.6 if s.type=='leg' else 0.) # bones are straight, joints are not
        if st: s.C=s.C*(1-st)+st*np.stack([np.interp(s.U,np.arange(len(P)),P[:,k]) for k in range(5)],1);s.C[1:-1]=.5*s.C[1:-1]+.25*(s.C[2:]+s.C[:-2])
        T=nrm(np.gradient(s.C[:,:3],axis=0));T[1:-1]=nrm(T[1:-1]*2+T[2:]+T[:-2]);run=nrm(P[-1,:3]-P[0,:3]);ref=A([1.,0,0]) if abs(run[0])<.75 else A([0.,1,0])
        X=nrm(ref-(T@ref)[:,None]*T);s.T,s.X,s.Y=T,X,np.cross(T,X);s.arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(s.C[:,:3],axis=0),axis=1))];s.len=s.arc[-1]
        s.jarc=np.interp(np.arange(len(P)),s.U,s.arc);s.blend=d.get('blend',.8*min(P[0,3:]));s.on=None;s.bones=[]
    def dist(s,p):
        """signed distance and position along the chain (metres) for points p"""
        n=len(s.C)-1;best=np.full(len(p),1e9);pos=np.zeros(len(p))
        for i in range(n):
            a,b=s.C[i,:3],s.C[i+1,:3];ab=b-a;L2=ab@ab;t=(p-a)@ab/max(L2,1e-12);u=np.clip(t,0,1);q=p-a-u[:,None]*ab
            X=s.X[i]+(s.X[i+1]-s.X[i])*u[:,None];w=s.C[i,3]+(s.C[i+1,3]-s.C[i,3])*u;h=s.C[i,4]+(s.C[i+1,4]-s.C[i,4])*u;t_=ab/max(L2,1e-12)**.5;ax=q@t_;x=(q*X).sum(1);y=(q*np.cross(np.broadcast_to(t_,X.shape),X)).sum(1);e=np.minimum(w,h)
            k0=np.sqrt((x/w)**2+(y/h)**2+(ax/e)**2)+1e-9;k1=np.sqrt((x/w**2)**2+(y/h**2)**2+(ax/e**2)**2)+1e-9;d=np.where(k0<.2,(k0-1)*np.minimum(w,h),k0*(k0-1)/k1)
            g=d<best;best=np.where(g,d,best);pos=np.where(g,s.arc[i]+u*(s.arc[i+1]-s.arc[i]),pos)
        return best,pos
def smin(a,b,k):
    k=np.maximum(k,1e-6);h=np.maximum(k-np.abs(a-b),0)/k;return np.minimum(a,b)-h*h*h*k/6
def rot(deg):
    x,y,z=np.radians(deg);cx,sx,cy,sy,cz,sz=math.cos(x),math.sin(x),math.cos(y),math.sin(y),math.cos(z),math.sin(z)
    return A([[cz,-sz,0],[sz,cz,0],[0,0,1]])@A([[cy,0,sy],[0,1,0],[-sy,0,cy]])@A([[1,0,0],[0,cx,-sx],[0,sx,cx]])
class Lump:
    def __init__(s,d,side=0):
        s.d=d;s.c=A(d['at'],float);s.r=A(d['size'] if isinstance(d['size'],list) else [d['size']]*3,float);s.R=rot(d.get('turn',[0,0,0]));s.cut=d.get('cut',False);s.k=d.get('blend',float(min(s.r))*.9);s.on=d.get('on')
        if side<0: s.c=s.c*[-1,1,1];M=np.diag([-1.,1,1]);s.R=M@s.R@M
    def dist(s,p):
        if s.d.get('tower'): # a standing body: at every height as wide as from the front and as deep as from the side
            T=A(s.d['tower'],float);z=p[:,2];w,a,b=[np.interp(z,T[:,0],T[:,k]) for k in(1,2,3)];d=np.maximum((b-a)/2,1e-4);w=np.maximum(w,1e-4);n=s.d.get('corner');f_=.5*np.ones(len(p));n=2.35*np.ones(len(p)) if n is None else n*np.ones(len(p))
            if T.shape[1]>5 and not s.d.get('corner'): f_,n=np.interp(z,T[:,0],T[:,4]),np.interp(z,T[:,0],T[:,5]) # a head is widest at the ears and narrower at the face
            c_=a+f_*(b-a);y_=p[:,1]-c_;y_=np.where(y_<0,-y_/np.maximum(f_*(b-a),1e-4),y_/np.maximum((1-f_)*(b-a),1e-4));x_=np.abs(p[:,0])/w;e=(x_**n+y_**n)**(1/n);sl=np.interp(z,T[:,0],np.abs(np.gradient(T[:,1],T[:,0]))+np.abs(np.gradient(T[:,3]-T[:,2],T[:,0]))/2);r=(e-1)*np.minimum(w,d)/np.sqrt(1+np.clip(sl,0,4)**2);cap=np.maximum(T[0,0]-z,z-T[-1,0]);return np.where(cap>0,np.hypot(np.maximum(r,0),cap),np.maximum(r,cap))
        q=(p-s.c)@s.R;k0=np.linalg.norm(q/s.r,axis=1)+1e-9;k1=np.linalg.norm(q/s.r**2,axis=1)+1e-9;return np.where(k0<.2,(k0-1)*s.r.min(),k0*(k0-1)/k1)
def mirrored(L,cls):
    O=[]
    for d in L: O+=[cls(d,1),cls(d,-1)] if d.get('mirror') else [cls(d)]
    return O
def limbs(J):
    L=mirrored(J['limbs'],Limb);by={l.name:l for l in L}
    for l in L:
        o=l.d.get('on')
        if o: l.on=by.get(o+{0:'',1:' L',-1:' R'}[l.side]) or by.get(o)
        if o and l.on is None: raise ValueError(f'"{l.name}" is on "{o}", but there is no limb with that name before it')
    return L
def field(L,M,p):
    """distance of the whole body at points p"""
    D=None
    for l in L:
        if l.d.get('skin') is False: continue
        d,u=l.dist(p)
        if D is None: D=d;continue
        D=smin(D,d,l.blend*np.clip(1.15-u/max(l.len*.55,1e-6),.12,1))
    for m in M:
        d=m.dist(p);D=smin(D,d,m.k) if not m.cut else -smin(-D,d,m.k)
    return D
def skin(J,L,M,cells=230):
    """the skin as quads"""
    V=[l for l in L if l.d.get('skin') is not False];lo=np.min([(l.C[:,:3]-l.C[:,3:].max(1)[:,None]).min(0) for l in V]+[m.c-m.r.max() for m in M if not m.cut],axis=0);hi=np.max([(l.C[:,:3]+l.C[:,3:].max(1)[:,None]).max(0) for l in V]+[m.c+m.r.max() for m in M if not m.cut],axis=0)
    if 'finer' not in J: # a large head on a small body does not need a finer grid
        hd_=[l for l in V if l.type in('head','jaw')];hx_=max([float((l.C[:,:3].max(0)-l.C[:,:3].min(0)).max()+1.4*l.C[:,3:].max()) for l in hd_] or [0]);J=dict(J,finer=float(np.clip(.65*(hi-lo).max()/max(hx_,1e-6),1.15,2.6)))
    h=max((hi-lo).max()/cells,(np.prod(hi-lo)/2.2e7)**(1/3));h=J.get('cell',max(h,(sum(2*math.pi*float((np.linalg.norm(np.diff(l.C[:,:3],axis=0),axis=1)*l.C[1:,3:].mean(1)).sum())*(J.get('finer',2.6)**2 if l.type in('head','jaw') or l.d.get('fine') else 1.) for l in V)/(130000 if cells<=170 else 190000))**.5));lo=lo-4*h;hi=hi+4*h;ax=[];fine=[l for l in V if l.type in('head','jaw') or l.d.get('fine')]
    for i in range(3): # cells are smaller round heads and anything marked fine
        t=np.linspace(lo[i],hi[i],2000);g=np.ones(2000)
        for l in fine: r=l.C[:,3:].max();a,b=l.C[:,i].min()-r*.7,l.C[:,i].max()+r*.7;sm=.10*(b-a)+3*h;g=np.maximum(g,1+(J.get('finer',2.6)-1)*np.clip(np.minimum((t-a)/sm+1,(b-t)/sm+1),0,1))
        c=np.r_[0,np.cumsum((g[1:]+g[:-1])/2*np.diff(t))]/h;ax.append(np.interp(np.arange(int(c[-1])+1),c,t))
    n=A([len(a) for a in ax]);D=np.full(n,1e3,np.float32)
    def box(c0,c1,pad):
        a=A([max(0,np.searchsorted(ax[i],c0[i]-pad)-1) for i in range(3)]);b=A([min(n[i],np.searchsorted(ax[i],c1[i]+pad)+1) for i in range(3)]);S=tuple(slice(i,j) for i,j in zip(a,b));G=np.stack(np.meshgrid(*[ax[i][S[i]] for i in range(3)],indexing='ij'),-1);return S,G.reshape(-1,3),G.shape[:3]
    if any(m.d.get('tower') for m in M): # the outline body decides the shape, the chains only hold it together
        def thin(l):
            if l.type not in('spine','neck','head'): return l
            s_=object.__new__(Limb);s_.__dict__.update(l.__dict__);s_.C=l.C.copy();s_.C[:,3:]*=.68;return s_
        V=[thin(l) for l in V]
    first=True
    for l in V: # each chain only touches the grid near itself
        pad=max(3*h,l.blend*1.1);st=9;N=len(l.C);T=np.full(n,1e3,np.float32);U=np.zeros(n,np.float32);full=l
        for i in range(0,N-1,st):
            j=min(N-1,i+st);s=object.__new__(Limb);s.C,s.X,s.arc=l.C[i:j+1],l.X[i:j+1],l.arc[i:j+1];r=s.C[:,3:].max();S,G,sh=box(s.C[:,:3].min(0)-r,s.C[:,:3].max(0)+r,pad);d,u=Limb.dist(s,G);d=d.reshape(sh).astype(np.float32);u=u.reshape(sh);g=d<T[S];T[S]=np.where(g,d,T[S]);U[S]=np.where(g,u,U[S])
        r=l.C[:,3:].max();S,_,_=box(l.C[:,:3].min(0)-r,l.C[:,:3].max(0)+r,pad)
        if first: D=T;first=False
        else: D[S]=smin(D[S],T[S],(l.blend*np.clip(1.15-U[S]/max(l.len*.55,1e-6),.12,1)).astype(np.float32))
    for m in M:
        S,G,sh=box(m.c-m.r.max(),m.c+m.r.max(),max(3*h,m.k*1.1));d=m.dist(G).reshape(sh).astype(np.float32);D[S]=smin(D[S],d,m.k) if not m.cut else -smin(-D[S],d,m.k)
    g=vdb.FloatGrid(4*h);g.copyFromArray(np.clip(D,-4*h,4*h),tolerance=0);v,q=g.convertToQuads(0.);v=np.asarray(v,float);v=np.stack([np.interp(v[:,i],np.arange(n[i]),ax[i]) for i in range(3)],1);q=np.asarray(q);a_,b_,c_,d_=[v[q[:,i]] for i in range(4)];q=q if (np.cross(c_-a_,d_-b_)*(a_+c_)/2).sum()>0 else q[:,::-1] # outside is outside
    lab=np.arange(len(v)) # keep only the largest connected piece
    for _ in range(200):
        m=lab[q].min(1);new=lab.copy();np.minimum.at(new,q.ravel(),np.repeat(m,4));new=new[new]
        if (new==lab).all(): break
        lab=new
    ids,c=np.unique(lab,return_counts=True);keep=np.isin(lab,ids[c>=(cm_:=.004 if not J.get('pictures') else .03)*c.max()]);loose=int((c>=cm_*c.max()).sum());mp=np.cumsum(keep)-1;q=mp[q[keep[q[:,0]]]];v=v[keep]
    return v,q,h,loose
def relax(v,q,n=6,w=.5):
    E=np.unique(np.sort(np.vstack([q[:,[0,1]],q[:,[1,2]],q[:,[2,3]],q[:,[3,0]]]),1),axis=0);c=np.bincount(E.ravel(),minlength=len(v))[:,None]
    for i in range(n):
        s=np.zeros_like(v);np.add.at(s,E[:,0],v[E[:,1]]);np.add.at(s,E[:,1],v[E[:,0]]);v=v+(w if i%2==0 else -w*1.04)*(s/np.maximum(c,1)-v) # smooth without shrinking
    return v
def normals(v,f):
    n=np.zeros_like(v);a,b,c=v[f[:,0]],v[f[:,1]],v[f[:,2]];k=np.cross(b-a,c-a)
    if f.shape[1]==4: k=np.cross(c-a,v[f[:,3]]-b)
    for i in range(f.shape[1]): np.add.at(n,f[:,i],k)
    return nrm(n)
def tube(P,seg=14,n=9,ridge=0):
    """a closed horn, claw or tooth along points; returns vertices, faces, position 0..1"""
    d=dict(name='x',points=P,_n=n);l=Limb(d);a=np.arange(seg)*2*math.pi/seg;k=len(l.C);u=l.arc/l.len;r=1+ridge*np.sin(u*2*math.pi*9)[:,None]*(1-u[:,None])
    v=l.C[:,None,:3]+(np.cos(a)[None,:,None]*l.X[:,None]*(l.C[:,3]*r[:,0])[:,None,None]+np.sin(a)[None,:,None]*l.Y[:,None]*(l.C[:,4]*r[:,0])[:,None,None]);v=np.vstack([v.reshape(-1,3),l.C[:1,:3],l.C[-1:,:3]+l.T[-1]*l.C[-1,3]*.6])
    F=[[i*seg+j,i*seg+(j+1)%seg,(i+1)*seg+(j+1)%seg,(i+1)*seg+j] for i in range(k-1) for j in range(seg)];F+=[[k*seg,(j+1)%seg,j,j] for j in range(seg)]+[[k*seg+1,(k-1)*seg+j,(k-1)*seg+(j+1)%seg,(k-1)*seg+(j+1)%seg] for j in range(seg)]
    return v,A(F),np.r_[np.repeat(u,seg),0,1]
def noise(p,scale,seed=0,oct=3):
    """soft random patches, about -1..1"""
    out=0;amp=1;tot=0
    for o in range(oct):
        q=p/scale*2**o+seed*17.3+o*5.1;i=np.floor(q).astype(np.int64);f=q-i;f=f*f*(3-2*f);r=0
        for c in range(8):
            b=A([c&1,c>>1&1,c>>2&1]);k=i+b;hsh=(k[:,0]*73856093^k[:,1]*19349663^k[:,2]*83492791^(seed*2654435)) & 0xffffff;hsh=(hsh*1103515245+12345)&0xffffff;val=hsh/0xffffff*2-1;r=r+val*np.prod(np.where(b,f,1-f),axis=1)
        out=out+amp*r;tot+=amp;amp*=.5
    return out/tot*1.6
def cells_(p,scale,seed=0):
    """distance to the nearest and second nearest of scattered points: spots, scales, giraffe patches"""
    q=p/scale;i=np.floor(q).astype(np.int64);a=np.full(len(p),9.);b=np.full(len(p),9.)
    for x in(-1,0,1):
        for y in(-1,0,1):
            for z in(-1,0,1):
                k=i+[x,y,z];o=[]
                for s in range(3): hs=(k[:,0]*73856093^k[:,1]*19349663^k[:,2]*83492791^((seed+s*77+1)*2654435))&0xffffff;o.append(((hs*1103515245+12345)&0xffffff)/0xffffff)
                d=np.linalg.norm(k+np.stack(o,1)-q,axis=1);n=d<a;b=np.where(n,a,np.minimum(b,d));a=np.where(n,d,a)
    return a,b
