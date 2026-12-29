"""Solid shapes as distance functions. Every function takes points (N,3) and gives how far each is outside (+) or inside (-)."""
import numpy as np, math, os
A=lambda v:np.asarray(v,np.float32)
def norm(v): v=A(v);return v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-9)
def smin(a,b,k):
    if k<=0: return np.minimum(a,b)
    h=np.maximum(k-np.abs(a-b),0)/k;return np.minimum(a,b)-h*h*k*.25
def smax(a,b,k): return -smin(-a,-b,k)
def turnm(deg):
    """rotation from [x, y, z] degrees"""
    a,b,c=np.radians(deg);X=np.array([[1,0,0],[0,math.cos(a),-math.sin(a)],[0,math.sin(a),math.cos(a)]]);Y=np.array([[math.cos(b),0,math.sin(b)],[0,1,0],[-math.sin(b),0,math.cos(b)]]);Z=np.array([[math.cos(c),-math.sin(c),0],[math.sin(c),math.cos(c),0],[0,0,1]]);return A(Z@Y@X)
def spline(Q,n,closed=False):
    """smooth line through points (any number of columns), evenly spaced"""
    Q=np.asarray(Q,float)
    if len(Q)<3 and not closed: C=Q[0]+(Q[-1]-Q[0])*np.linspace(0,1,64)[:,None]
    else:
        P=np.r_[Q[-1:],Q,Q[:2]] if closed else np.r_[2*Q[:1]-Q[1:2],Q,2*Q[-1:]-Q[-2:-1]];C=[]
        for i in range(1,len(P)-2):
            p0,p1,p2,p3=P[i-1:i+3];d=[max(1e-5,np.linalg.norm((b-a)[:3]))**.5 for a,b in((p0,p1),(p1,p2),(p2,p3))];t0=0;t1=d[0];t2=t1+d[1];t3=t2+d[2];t=np.linspace(t1,t2,24,endpoint=False)[:,None]
            a1=(t1-t)/(t1-t0)*p0+(t-t0)/(t1-t0)*p1;a2=(t2-t)/(t2-t1)*p1+(t-t1)/(t2-t1)*p2;a3=(t3-t)/(t3-t2)*p2+(t-t2)/(t3-t2)*p3;b1=(t2-t)/(t2-t0)*a1+(t-t0)/(t2-t0)*a2;b2=(t3-t)/(t3-t1)*a2+(t-t1)/(t3-t1)*a3;C.append((t2-t)/(t2-t1)*b1+(t-t1)/(t2-t1)*b2)
        C=np.concatenate(C+[(Q[:1] if closed else Q[-1:])])
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C[:,:3],axis=0),axis=1))];t=np.linspace(0,s[-1],n);return np.stack([np.interp(t,s,C[:,i]) for i in range(C.shape[1])],1)
# ---- shapes
def ellipsoid(c,r,R=None):
    c,r=A(c),np.maximum(A(r),1e-4)
    def f(p):
        q=p-c;q=q@R if R is not None else q;k0=np.linalg.norm(q/r,axis=1);k1=np.linalg.norm(q/(r*r),axis=1);return np.where(k0<1e-4,-r.min(),k0*(k0-1)/np.maximum(k1,1e-9))
    e=r.max();return f,c-e,c+e
def box(c,size,rnd=0.,R=None):
    c,h=A(c),A(size)/2;rnd=min(rnd,float(h.min())*.98);h=h-rnd
    def f(p):
        q=p-c;q=np.abs(q@R if R is not None else q)-h;return np.linalg.norm(np.maximum(q,0),axis=1)+np.minimum(q.max(1),0)-rnd
    e=np.linalg.norm(h+rnd);return f,c-e,c+e
def frames(C,up=None):
    """directions across a line: sideways and up"""
    T=norm(np.gradient(C,axis=0));u=A(up) if up is not None else (A([0,0,1]) if abs(T[0,2])<.9 else A([0,-1,0]));U=np.zeros_like(T)
    for i,t in enumerate(T):
        if up is not None: u=A(up)
        v=u-t*(u@t);u=v/(np.linalg.norm(v)+1e-9);U[i]=u
    return T,norm(np.cross(T,U)),U
def nearest(p,C,closed=False,chunk=40000):
    """nearest place on a line of points: index and fraction"""
    a=C[:-1];d=C[1:]-a;dd=(d*d).sum(1)+1e-12;I=np.empty(len(p),np.int32);F=np.empty(len(p),np.float32);D=np.empty(len(p),np.float32)
    for s in range(0,len(p),chunk):
        q=p[s:s+chunk,None]-a[None];t=np.clip((q*d).sum(2)/dd,0,1);e=((q-t[...,None]*d)**2).sum(2);i=e.argmin(1);k=np.arange(len(i));I[s:s+chunk]=i;F[s:s+chunk]=t[k,i];D[s:s+chunk]=e[k,i]
    return I,F,np.sqrt(D)
def tube(Q,r,flat=1.,up=None,n=None,closed=False,twist=0.,straight=False):
    """a line with a thickness that may change; flat<1 makes a strap (thin in the `up` direction)"""
    Q=np.asarray(Q,float);r=np.atleast_1d(np.asarray(r,float));rr=np.interp(np.linspace(0,1,len(Q)),np.linspace(0,1,len(r)),r) if len(r)!=len(Q) else r;n=n or max(8,min(60,len(Q)*7));K=np.c_[Q,rr]
    if straight: s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1)+1e-9)];t=np.unique(np.r_[s,np.linspace(0,s[-1],n)]);C=np.stack([np.interp(t,s,K[:,i]) for i in range(4)],1)
    else: C=spline(K,n,closed)
    C=A(C);r=np.maximum(C[:,3],1e-4);C=C[:,:3];fl=np.atleast_1d(np.asarray(flat,float));fl=A(np.interp(np.linspace(0,1,len(C)),np.linspace(0,1,len(fl)),fl));T,S,U=frames(C,up)
    if twist: a=np.radians(twist)*np.linspace(0,1,len(C))[:,None];S,U=S*np.cos(a)+U*np.sin(a),U*np.cos(a)-S*np.sin(a)
    def f(p):
        i,t,d=nearest(p,C);R_=r[i]*(1-t)+r[i+1]*t
        if fl.min()>.999: return d-R_
        t_=t[:,None];q=p-(C[i]*(1-t_)+C[i+1]*t_);s=S[i]*(1-t_)+S[i+1]*t_;u=U[i]*(1-t_)+U[i+1]*t_;k=fl[i]*(1-t)+fl[i+1]*t;x=(q*s).sum(1);z=(q*u).sum(1);w=np.sqrt(np.maximum(d*d-x*x-z*z,0));a,b=R_,R_*k;k0=np.sqrt((x/a)**2+(z/b)**2+(w/a)**2);k1=np.sqrt((x/a**2)**2+(z/b**2)**2+(w/a**2)**2);return np.where(k0<1e-4,-b,k0*(k0-1)/np.maximum(k1,1e-9))
    e=r.max();return f,C.min(0)-e,C.max(0)+e
def rope(Q,r,plies=3,pitch=None,n=None,closed=False,phase=0.):
    """yarn or rope: strands wound round each other along a line. pitch: length of one turn"""
    Q=np.asarray(Q,float);r=np.atleast_1d(np.asarray(r,float));rr=np.interp(np.linspace(0,1,len(Q)),np.linspace(0,1,len(r)),r) if len(r)!=len(Q) else r;C=A(spline(np.c_[Q,rr],n or max(10,min(60,len(Q)*5)),closed));r=np.maximum(C[:,3],1e-4);C=C[:,:3];T,S,U=frames(C);L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))];pitch=pitch or 5.*float(r.max());o={1:0.,2:.34,3:.37,4:.45}.get(plies,.5);w0=1.-o*.92
    def f(p):
        i,t,d=nearest(p,C);R_=r[i]*(1-t)+r[i+1]*t;t_=t[:,None];q=p-(C[i]*(1-t_)+C[i+1]*t_);x=(q*(S[i]*(1-t_)+S[i+1]*t_)).sum(1);z=(q*(U[i]*(1-t_)+U[i+1]*t_)).sum(1);w2=np.maximum(d*d-x*x-z*z,0);a=(L[i]*(1-t)+L[i+1]*t)/pitch*2*np.pi+phase;m=np.full(len(p),9.,np.float32)
        for j in range(plies): b=a+j*2*np.pi/plies;m=np.minimum(m,np.sqrt((x-np.cos(b)*o*R_)**2+(z-np.sin(b)*o*R_)**2+w2)-R_*w0)
        return np.where(d>R_*2.2,d-R_*1.05,m*.86).astype(np.float32)
    e=r.max()*1.1;return f,C.min(0)-e,C.max(0)+e
def stitches(u,v):
    """height of knitted V-stitches, 0 to 1. u counts columns, v counts rows"""
    u=u-np.floor(u);s=np.where(u<.5,-1.,1.);x=np.abs(u-.5);v=v-np.floor(v);h=np.zeros(len(u),np.float32)
    for k in(-1,0,1): # one leg: from the middle below to the outside above
        a=v-.5-k;c=x-.255;l=a*.93+c*.36;w=c*.93-a*.36*.62;h=np.maximum(h,np.sqrt(np.maximum(0,1-(l/.80)**2-(w/.235)**2)))
    return h
def knitted(f,lo,hi,uv,deep):
    """the surface of f raised into stitches"""
    def g(p):
        d=f(p);k=np.abs(d)<deep*4;o=d.copy() if hasattr(d,'copy') else d
        if k.any(): u,v=uv(p[k]);o[k]=d[k]-deep*(stitches(u,v)-.55)
        return (o*.8).astype(np.float32)
    return g,lo-deep,hi+deep
def along(C,U):
    """place in the moving frame of a line: position, sideways, up, past the ends"""
    C=A(C);T=norm(np.gradient(C,axis=0));U=norm(U-T*(U*T).sum(1,keepdims=True));X=norm(np.cross(T,U))
    def g(p):
        i,t,d=nearest(p,C);t_=t[:,None];q=p-(C[i]*(1-t_)+C[i+1]*t_);x=(q*(X[i]*(1-t_)+X[i+1]*t_)).sum(1);z=(q*(U[i]*(1-t_)+U[i+1]*t_)).sum(1);return i,t,x,z,np.sqrt(np.maximum(d*d-x*x-z*z,0))
    return C,g
def band(C,U,wide,thick,rnd,stitch=0.):
    C,g=along(C,U);wd=A(np.interp(np.linspace(0,1,len(C)),np.linspace(0,1,len(np.atleast_1d(wide))),np.atleast_1d(wide)))
    def f(p):
        i,t,x,z,w=g(p);W=(wd[i]*(1-t)+wd[i+1]*t)/2;a=np.abs(x)-W+rnd;b=np.abs(z)-thick/2+rnd;d=np.minimum(np.maximum(a,b),0)+np.sqrt(np.maximum(a,0)**2+np.maximum(b,0)**2+w*w)-rnd
        if stitch: d=d+stitch*np.exp(-((np.abs(x)-W*.78)/(W*.05+.0015))**2)*(z>0)
        return d
    e=float(np.max(wd))/2+thick;return f,C.min(0)-e,C.max(0)+e
def lock(C,U,r,flat):
    """one lock of hair: a leaf-shaped, slightly keeled strand"""
    C,g=along(C,U);r=A(np.maximum(r,.0006))
    def f(p):
        i,t,x,z,w=g(p);R=r[i]*(1-t)+r[i+1]*t;d=np.sqrt(x*x+(z/flat)**2+w*w);h=np.abs(x)/R;return (d-R*(1-.10*np.minimum(h,1)))*np.where(d>R,1.,flat)*np.where(np.abs(z)>np.abs(x),flat,.9)
    e=float(r.max());return f,C.min(0)-e,C.max(0)+e
def loft(R,sq=2.):
    """rings [height, left, right, front, back] on top of each other"""
    R=np.asarray(R,float);z0,z1=R[0,0],R[-1,0];z=np.linspace(z0,z1,160);G=np.stack([np.interp(z,R[:,0],R[:,i]) for i in range(1,5)],1) if len(R)>40 else np.stack([curve(z,R[:,0],R[:,i]) for i in range(1,5)],1);cx,cy,rx,ry=(G[:,0]+G[:,1])/2,(G[:,2]+G[:,3])/2,np.maximum((G[:,1]-G[:,0])/2,.002),np.maximum((G[:,3]-G[:,2])/2,.002);sl=np.maximum(np.abs(np.gradient(rx,z)),np.abs(np.gradient(ry,z)));sl=A(1/np.sqrt(1+sl*sl)) # where it closes on top the way out is up, not sideways
    def f(p):
        t=np.clip(p[:,2],z0,z1);a=np.interp(t,z,rx);b=np.interp(t,z,ry);x=(p[:,0]-np.interp(t,z,cx));y=(p[:,1]-np.interp(t,z,cy))
        if sq==2: k0=np.sqrt((x/a)**2+(y/b)**2);k1=np.sqrt((x/a**2)**2+(y/b**2)**2);d=np.where(k0<1e-3,-np.minimum(a,b),k0*(k0-1)/np.maximum(k1,1e-9))
        else: k0=((np.abs(x)/a)**sq+(np.abs(y)/b)**sq)**(1/sq);d=(k0-1)*np.minimum(a,b)
        d=d*np.interp(t,z,sl);h=np.maximum(z0-p[:,2],p[:,2]-z1);return np.where(h>0,np.sqrt(np.maximum(d,0)**2+h*h),np.maximum(d,h))
    return f,A([G[:,0].min(),G[:,2].min(),z0]),A([G[:,1].max(),G[:,3].max(),z1])
def curve(x,X,Y):
    """smooth without overshoot"""
    X,Y=np.asarray(X,float),np.asarray(Y,float)
    if len(X)<3: return np.interp(x,X,Y)
    h=np.diff(X);d=np.diff(Y)/h;m=np.zeros(len(X));m[1:-1]=np.where(d[:-1]*d[1:]>0,2*d[:-1]*d[1:]/(d[:-1]+d[1:]+1e-12*np.sign(d[:-1]+d[1:]+1e-30)),0);m[0],m[-1]=d[0],d[-1];i=np.clip(np.searchsorted(X,x)-1,0,len(h)-1);t=np.clip((x-X[i])/h[i],0,1);return (2*t**3-3*t**2+1)*Y[i]+(t**3-2*t**2+t)*h[i]*m[i]+(-2*t**3+3*t**2)*Y[i+1]+(t**3-t**2)*h[i]*m[i+1]
def poly2(P,smooth=False):
    """distance to an outline in a plane, inside negative"""
    P=np.asarray(P,float);P=spline(P,max(40,len(P)*8),True)[:-1] if smooth else P;a=A(P);b=np.roll(a,-1,0);d=b-a;dd=(d*d).sum(1)+1e-12
    def f(q,chunk=60000):
        o=np.empty(len(q),np.float32)
        for s in range(0,len(q),chunk):
            w=q[s:s+chunk,None]-a[None];t=np.clip((w*d).sum(2)/dd,0,1);e=((w-t[...,None]*d)**2).sum(2).min(1);y=q[s:s+chunk,1][:,None];x=q[s:s+chunk,0][:,None];c=((a[:,1]>y)!=(b[:,1]>y))&(x<(b[:,0]-a[:,0])*(y-a[:,1])/(b[:,1]-a[:,1]+1e-12)+a[:,0]);o[s:s+chunk]=np.sqrt(e)*np.where(c.sum(1)%2==1,-1,1)
        return o
    return f,a.min(0),a.max(0)
def plate(P,c,X,Z,thick,rnd=.004,smooth=False,bend=0.,holes=()):
    """a flat piece with any outline. P in its own plane; X, Z the directions of that plane; bend curls it round its Z axis (radius, + bends the sides back)"""
    g,lo,hi=poly2(P,smooth);H=[poly2(h,smooth)[0] for h in holes];X,Z=norm(X),norm(Z);Y=norm(np.cross(Z,X));c=A(c);rnd=min(rnd,thick*.49)
    def f(p):
        q=p-c;x,y,z=q@X,q@Y,q@Z
        if bend: r=abs(bend);s=np.sign(bend);yy=y*s;rr=np.hypot(x,r-yy);x=np.arctan2(x,r-yy)*r;y=(r-rr)*s
        d=g(np.stack([x,z],1));
        for h in H: d=np.maximum(d,-h(np.stack([x,z],1)))
        w=np.stack([d+rnd,np.abs(y)-thick/2+rnd],1);return np.minimum(w.max(1),0)+np.linalg.norm(np.maximum(w,0),axis=1)-rnd
    e=float(np.abs(np.r_[lo,hi]).max())*1.42+thick;return f,c-e,c+e
# ---- to a mesh
from concurrent.futures import ThreadPoolExecutor
POOL=ThreadPoolExecutor(max(4,min(10,os.cpu_count() or 4)))
def many(f,P,n=16000):
    """f of many points, in small bites on all cores"""
    if len(P)<=n: return f(P)
    return np.concatenate(list(POOL.map(f,[P[i:i+n] for i in range(0,len(P),n)])))
def mesh(f,lo,hi,h):
    """the surface of f. Coarse look first, then fine only near the surface. Gives points and four-sided faces"""
    import openvdb as V
    B=4;lo=np.floor(A(lo)/h).astype(int)-3;hi=np.ceil(A(hi)/h).astype(int)+3;n=(np.ceil((hi-lo)/16).astype(int))*4 # blocks of 4, first looked at in fours
    m=n//4;I=np.stack(np.meshgrid(*[np.arange(k) for k in m],indexing='ij'),-1).reshape(-1,3);d=many(f,A((I*16+lo+7.5)*h));o2=np.stack(np.meshgrid(*[np.arange(2)]*3,indexing='ij'),-1).reshape(-1,3);near=np.abs(many(f,A(((I[:,None]*2+o2[None]).reshape(-1,3)*8+lo+3.5)*h))).reshape(-1,8).min(1)<h*8*.866*2+h*2;sg=np.repeat(np.repeat(np.repeat(np.sign(d).reshape(m),16,0),16,1),16,2).astype(np.float32);I=I[near|(np.abs(d)<h*16*.866*1.3+h*2)] # a thin layer says 'far away' a little beside itself, so every block is asked in eight places
    if not len(I): return np.zeros((0,3),np.float32),np.zeros((0,4),int)
    o4=np.stack(np.meshgrid(*[np.arange(4)]*3,indexing='ij'),-1).reshape(-1,3);J=(I[:,None]*4+o4[None]).reshape(-1,3);d=many(f,A((J*4+lo+1.5)*h));G=sg*(h*4);c=(J[:,None]*4+o4[None]).reshape(-1,3);G[c[:,0],c[:,1],c[:,2]]=np.repeat(np.sign(d)*h*4,64);J=J[np.abs(d)<h*4*.866*2.2+h*2];P=(J[:,None]*4+o4[None]).reshape(-1,3);G[P[:,0],P[:,1],P[:,2]]=np.clip(many(f,A((P+lo)*h)),-4*h,4*h)
    g=V.FloatGrid(4*h);g.copyFromArray(G);v,q=g.convertToQuads(0.);v=A((np.asarray(v)+lo)*h);q=np.asarray(q).astype(int);return v,q
def grad(f,p,e=.002):
    g=np.empty_like(p)
    for i in range(3):
        o=np.zeros(3,np.float32);o[i]=e;g[:,i]=f(p+o)-f(p-o)
    return norm(g)
def islands(v,q,least=.02):
    """drops crumbs"""
    n=len(v);L=np.arange(n)
    while True:
        m=L[q].min(1);K=L.copy();np.minimum.at(K,q.ravel(),np.repeat(m,4));K=K[K]
        if (K==L).all(): break
        L=K
    u,c=np.unique(L,return_counts=True);ok=np.isin(L,u[c>=max(8,least*c.max())]);i=np.cumsum(ok)-1;return v[ok],i[q[ok[q].all(1)]],len(u[c>=max(8,least*c.max())])
def cast(f,o,d,far=6.,steps=160):
    """walks from o in direction d until it meets the surface"""
    o,d=A(o),norm(d);t=np.zeros(len(o),np.float32);done=np.zeros(len(o),bool)
    for _ in range(steps):
        s=f(o+t[:,None]*d);done|=np.abs(s)<4e-4;t=np.where(done,t,t+np.clip(s*.8,-.02,.2))
        if done.all() or (t>far).all(): break
    return o+t[:,None]*d,done&(t<far)
