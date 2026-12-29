"""cloth that ends open: wide sleeves, shoulder capes, bell skirts (`bell`) and the bands that run along an edge (`trim`).
A bell is a thin hollow wall: a net from its upper end to its rim. The rim is one closed line found in the pictures, so it is clean from every side. A trim follows that line."""
import numpy as np
A=np.float32
def _pt():
    import pmap as PT
    return PT
def lab(I,items,v):
    """yes/no picture of what is seen of these items in a view, and the places of its columns and rows"""
    PT=_pt();M=None
    for it in items:
        try: m,_=PT.mask(I,it if '.' in it else f'{it}.{v[0]}',(),True)
        except ValueError: continue
        M=m if M is None else M|m
    if M is None or not M.any(): return None
    a0,a1,b0,b1=I.box('dressed',v);h,w=M.shape;return M,a0+(np.arange(w)+.5)*(a1-a0)/w,b1-(np.arange(h)+.5)*(b1-b0)/h
def side_of(M,U,sg): return M&(U*sg>0)[None]
def calm(v,n):
    if n<1: return v
    k=np.hanning(2*n+3)[1:-1];k/=k.sum();return np.convolve(np.pad(v,n,mode='edge'),k,'valid')
class Sheet:
    """a net of points (rows from the upper end to the rim, columns round it) as a surface one can ask for its distance"""
    def __init__(s,P,round_=True):
        from mathutils.bvhtree import BVHTree
        from mathutils.kdtree import KDTree
        P=np.asarray(P,float);s.P=P;m,n=P.shape[:2];i,j=np.meshgrid(np.arange(m-1),np.arange(n if round_ else n-1),indexing='ij');k=(j+1)%n;a,b,c,d=[(x*n+y).ravel() for x,y in((i,j),(i,k),(i+1,k),(i+1,j))]
        s.tree=BVHTree.FromPolygons(P.reshape(-1,3).tolist(),np.r_[np.c_[a,b,c],np.c_[a,c,d]].tolist());s.lo,s.hi=A(P.min((0,1))),A(P.max((0,1)))
        r=P[-1];r=np.r_[r,r[:1]] if round_ else r;l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(r,axis=0),axis=1))];s.long=float(l[-1]);g=np.linspace(0,l[-1],int(l[-1]/.0015)+2);R=np.stack([np.interp(g,l,r[:,x]) for x in range(3)],1);s.kd=KDTree(len(R))
        for x,q in enumerate(R): s.kd.insert(q,x)
        s.kd.balance()
    def ask(s,p,rim=False,far=.09):
        """distance to the net, and of the nearest place on it to the rim"""
        p=np.asarray(p,float);o=np.linalg.norm(np.maximum(np.maximum(s.lo-p,p-s.hi),0),axis=1);k=np.flatnonzero(o<far);d=o+far*.5;r=np.full(len(p),9.);fn=s.tree.find_nearest
        if len(k):
            H=[fn(q) for q in p[k].tolist()];d[k]=[h[3] for h in H]
            if rim: r[k]=[s.kd.find(h[0])[2] for h in H]
        return (d.astype(A),r.astype(A)) if rim else d.astype(A)
def wall(S,t):
    def f(p): return S.ask(p)-A(t/2)
    f.sheet=S;return f,S.lo-t,S.hi+t
def band(S,t,wide,out):
    """the trim: as wide as `wide` measured on the cloth, standing `out` off it on both sides"""
    import sdf as SD
    h=t/2+out
    def f(p): d,r=S.ask(p,True);return SD.smax(d-h,r-wide,.004).astype(A)
    return f,S.lo-h-.01,S.hi+h+.01
def ring_width(I,trim,v,sg=0):
    """how wide a band is: its area by the length of its middle"""
    q=lab(I,[trim],v)
    if q is None: return None
    M,U,Z=q;M=side_of(M,U,sg) if sg else M
    if M.sum()<60: return None
    px=abs(Z[1]-Z[0]);N=np.zeros(M.shape,np.int16);E=M.copy();r=0
    while E.any() and r<200: r+=1;N[E]=r;E=E&np.roll(E,1,0)&np.roll(E,-1,0)&np.roll(E,1,1)&np.roll(E,-1,1)
    top=M&(N>=np.maximum.reduce([np.roll(N,a,x) for a in(1,-1) for x in(0,1)]))&(N>2);return float(np.quantile(N[top],.6)*2*px*1.05) if top.any() else None
def loop(M,U,Z,n=60):
    """the two sides of a ring from its highest to its lowest place: height, left, right"""
    H=_pt().hullfill(M);y=np.flatnonzero(H.any(1));L=np.array([U[np.flatnonzero(H[i])[[0,-1]]] for i in y]);L=np.sort(L,1);z=Z[y];g=np.linspace(z[0],z[-1],n);return g,np.interp(-g,-z,L[:,0]),np.interp(-g,-z,L[:,1])
def thin(q,h):
    """the pictures show the outside of a wall that has a thickness: its middle lies that much further in"""
    z,l,r=q;m=(l+r)/2;w=np.maximum((r-l)/2-h,.3*(r-l)/2);c=(z[0]+z[-1])/2;k=max(.5,1-2*h/max(z[0]-z[-1],1e-3));return c+(z-c)*k,m-w,m+w
def seen_into(I,trim,v,sg=0):
    """does this picture look into the opening: the trim is a ring with something else inside it"""
    q=lab(I,[trim],v)
    if q is None: return False
    PT=_pt();M,U,Z=q;hd=[t[1] for t in PT.table(__import__('os').path.basename(I.d.rstrip('/'))) if t[3].split()[0]=='hand'];h=lab(I,hd,v) if hd else None;H=M|h[0] if h else M # a hand that comes out may hide a piece of the ring
    if sg: M,H=side_of(M,U,sg),side_of(H,U,sg)
    for _ in range(3): H=H|np.roll(H,1,0)|np.roll(H,-1,0)|np.roll(H,1,1)|np.roll(H,-1,1)
    return bool(M.sum()>200 and (PT.closed(H)&~H).sum()>.12*M.sum())
def sleeve(I,it,trim,sg,say=print,rows=44,cols=128,h=.014):
    """the net of one wide sleeve. sg: 1 = the figure's own left (+x). Its rim is the outer line of the trim: across from the front picture, depth from the side picture"""
    PT=_pt();F=lab(I,[it,trim],'front')
    if F is None: raise ValueError(f'"{it}" is a bell, but the front map does not show it')
    M,U,Z=F;M=side_of(M,U,sg);T,_,_=lab(I,[trim],'front');T=side_of(T,U,sg)
    if not T.any(): raise ValueError(f'"{it}" is a bell, but the front map shows no "{trim}" on this side')
    # the ring alone: specks far from it say nothing
    R=PT.runs(T);big=max(R,key=lambda r:sum(b-a for _,a,b in r));T0=np.zeros_like(T)
    for r in R:
        if sum(b-a for _,a,b in r)>.08*sum(b-a for _,a,b in big):
            for y,a,b in r: T0[y,a:b]=True
    T=T0;H=PT.hullfill(T);M=PT.closed(M|H);px=abs(Z[1]-Z[0]);zf,xl,xr=thin(loop(T,U,Z),h);inn,out=(xl,xr) if sg>0 else (xr,xl) # inner: towards the body
    S=lab(I,[it,trim],'side');Ts=lab(I,[trim],'side');deep=(zf[0]-zf[-1])*.4
    if S and Ts:
        zs,yf,yb=thin(loop(*Ts),h);Ms,Y,Zs=S;Ms=PT.closed(Ms|PT.hullfill(Ts[0]));rr=np.flatnonzero(Ms.any(1));Yr=np.array([np.sort(Y[np.flatnonzero(Ms[i])[[0,-1]]]) for i in rr]);zr=Zs[rr];n=max(2,int(.02/px));y0,y1=calm(Yr[:,0],n)+h*.6,calm(Yr[:,1],n)-h*.6
        top=Z[np.flatnonzero(M.any(1))[0]];K=np.array([zf[-1],zf[0],max(top,zf[0]+.02)]);Q_=np.array([zs[-1],zs[0],max(zr[0],zs[0]+.02)]);at=lambda z:np.interp(z,K,Q_) # the other arm may hang lower or higher
        depth=lambda z:(np.interp(-at(z),-zr,y0),np.interp(-at(z),-zr,y1))
    else:
        import depth as DP
        c=DP.middle(I,zf[0]);q=np.sqrt(np.clip(1-np.linspace(-1,1,len(zf))**2,0,1));yf,yb=c-deep*q/2,c+deep*q/2;depth=lambda z:(np.full(np.shape(z),c-deep*.4),np.full(np.shape(z),c+deep*.4))
    # which way the net runs: from the shoulder to the middle of the ring
    y,x=np.nonzero(side_of(lab(I,[it],'front')[0],U,sg)&~H);sc=Z[y]-np.abs(U[x]);k=sc>=np.quantile(sc,.965);J=np.array([U[x][k].mean(),Z[y][k].mean()]);yy,xx=np.nonzero(H);C=np.array([U[xx].mean(),Z[yy].mean()]);d=C-J;ln=np.linalg.norm(d);d/=ln
    a1=np.array([(inn[0]+out[0])/2,zf[0]]);b1=np.array([(inn[-1]+out[-1])/2,zf[-1]]);q1=(a1-b1)/np.linalg.norm(a1-b1);q0=np.array([-d[1],d[0]]);q0*=1 if q0@q1>0 else -1;s=np.linspace(0,1,rows);g=np.linspace(-1.2,1.2,1600);AA=[];BB=[]
    def inside(p,M=M): i=np.clip(np.searchsorted(U,p[:,0]) if U[1]>U[0] else np.searchsorted(-U,-p[:,0]),0,len(U)-1);j=np.clip(((Z[0]-p[:,1])/px).round().astype(int),0,len(Z)-1);return M[j,i]
    Al=PT.I_alpha(I,'front',M.shape)&~M;other=lambda p:inside(p,Al);wide_=0.
    for e in(.3,.4,.5): # how wide the arm is where it is seen whole
        c=J+d*ln*e;q=np.array([-d[1],d[0]]);k=inside(c+g[:,None]*q);m=int(np.argmin(np.abs(g)))
        if k[m]: r_=np.flatnonzero(~k);lo_=r_[r_<m].max() if (r_<m).any() else 0;hi_=r_[r_>m].min() if (r_>m).any() else len(g)-1;w_=g[hi_]-g[lo_];wide_=w_ if not wide_ else min(wide_,w_)
    wide_*=.8
    for e in s:
        q=q0*(1-e)+q1*e;q/=np.linalg.norm(q);c=J+d*ln*e if e<1 else (a1+b1)/2;p=c+g[:,None]*q;k=inside(p);m=int(np.argmin(np.abs(g)))
        if not k[m]: kk=np.flatnonzero(k);m=int(kk[np.argmin(np.abs(g[kk]))]) if len(kk) else m
        a=m
        while a+1<len(g) and k[a+1]: a+=1
        b=m
        while b>0 and k[b-1]: b-=1
        if e<.5: # near the shoulder a cape or the trunk hides some of it: there it goes on under them
            o=other(p);na,nb=a,b
            while na+1<len(g) and (o[na+1] or k[na+1]) and (g[na]-g[b])<wide_: na+=1
            while nb>0 and (o[nb-1] or k[nb-1]) and (g[na]-g[nb])<wide_: nb-=1
            a,b=na,nb
        AA.append(p[a]);BB.append(p[b])
    AA,BB=np.array(AA),np.array(BB);AA[-1],BB[-1]=a1,b1;n=3
    for Q in(AA,BB):
        for ax in(0,1): Q[1:-1,ax]=calm(Q[:,ax],n)[1:-1]
    f=np.arange(cols)*2*np.pi/cols;u=.5+.5*np.cos(f);E=AA[:,None]*u[None,:,None]+BB[:,None]*(1-u)[None,:,None];lo,hi=depth(E[...,1]);w=(hi-lo)/2;mid=(hi+lo)/2;zq=np.quantile(E[:rows//2,:,1],np.linspace(0,1,40));dw=(lambda r:(r[1]-r[0])/2)(depth(zq));w=np.maximum(w,np.where(s[:,None]<.5,.85*np.median(dw),0));Yy=mid-np.sin(f)[None]*w # sin>0: in front
    e=np.stack([E[...,0],Yy,E[...,1]],-1);v=1-u;t=np.linspace(0,1,len(zf));fr=np.sin(f)>=0;rim=np.stack([np.where(fr,np.interp(v,t,inn),np.interp(v,t,out)),np.where(fr,np.interp(v,t,yf),np.interp(v,t,yb)),np.interp(v,t,zf)],1) # in front the inner side, at the back the outer side: so one looks into it from the front and from the side
    P=e+(s**2)[:,None,None]*(rim-e[-1])[None]
    c=P[0].mean(0);X=[c+(P[0]-c)*k_+np.array([-sg*m_,0,-m_*.15]) for k_,m_ in((.75,.09),(.9,.045))];P=np.concatenate([X,P]);say(f'  {it}: a hollow sleeve, its opening {zf[0]-zf[-1]:.2f} high, {np.max(np.abs(out-inn)):.2f} wide and {np.max(yb-yf):.2f} deep');S_=Sheet(P);S_.axis=(np.array([J[0],np.mean(depth(J[1])),J[1]]),rim.mean(0));return S_
# ---- one thing round the body: cape, skirt, hem
def rounds(I,items,under=(),say=print,h=0.):
    """how far a thing goes out in front, at the back and to both sides at every height. Below its widest place it goes on widening the same way: the rim itself says where it ends"""
    PT=_pt();T=[t for t in PT.table(__import__('os').path.basename(I.d.rstrip('/'))) if t[0]==1];ok={0}|{i for i,t in enumerate(T,1) if t[1] in items or t[1] in under};O={}
    for v in('front','back','side'):
        q=lab(I,items,v)
        if q is None: continue
        M,U,Z=q;L=np.load(f'{I.d}/map/{v}1.npy');w=M.shape[1]
        for y in np.flatnonzero(M.any(1)):
            x=np.flatnonzero(M[y])
            for e,s_ in((x[0],-1),(x[-1],1)):
                n=min(max(e+s_*3,0),w-1);o=np.sign(U[1]-U[0])*s_
                if int(L[y,n]) in ok: O.setdefault(('x' if v!='side' else 'y',int(o)),[]).append((Z[y],U[e]*o))
    z=[a for q in O.values() for a,_ in q];z0,z1=min(z),max(z);G=np.linspace(z0-.12,z1+.12,260);dz=G[1]-G[0];R={}
    for ax in('x','y'):
        for o in(-1,1):
            q=np.array(O.get((ax,o),[]))
            if len(q)<8: R[ax,o]=None;continue
            i=np.round((q[:,0]-G[0])/dz).astype(int);V=np.full(len(G),np.nan)
            for j in np.unique(i): V[j]=q[i==j,1].max()
            k=np.flatnonzero(np.isfinite(V));w_=k[np.argmax(V[k]-1e-4*k)];k=k[k>=w_]
            if len(k)<6: R[ax,o]=np.full(len(G),np.nanmax(V));continue
            m=k[G[k]<G[w_]+max(.4*(G[k[-1]]-G[w_]),.06)];sl=float(np.clip(np.polyfit(G[m],V[m],1)[0],-1.6,.1)) if len(m)>4 else 0.;B=np.interp(G,G[k],V[k]);B[:w_]=V[w_]+.35*sl*(G[:w_]-G[w_]);j=k[-1];m=k[-max(6,len(k)//2):];su=float(np.clip(np.polyfit(G[m],V[m],1)[0],-1.6,.1));B[j+1:]=np.maximum(V[j]+min(su*1.2,-.5)*(G[j+1:]-G[j]),.35*V[j]);R[ax,o]=calm(B,max(1,int(.012/dz)))
    for ax in('x','y'):
        for o in(-1,1):
            if R[ax,o] is None: R[ax,o]=R[ax,-o] if R[ax,-o] is not None else R['x',1]
    cx,cy=(R['x',1]-R['x',-1])/2,(R['y',1]-R['y',-1])/2;a,b=np.maximum((R['x',1]+R['x',-1])/2-h,.04),np.maximum((R['y',1]+R['y',-1])/2-h,.04)
    return G,cx,cy,a,b
def wave(f,v,w,n=120,stiff=60.):
    """one closed smooth line through many places round a thing: f = the angle (0 front, 90 the figure's left)"""
    x=(f/(2*np.pi)%1)*n;i=x.astype(int)%n;t=x-np.floor(x);B=np.zeros((len(x),n));r=np.arange(len(x));B[r,i]+=1-t;B[r,(i+1)%n]+=t;I_=np.eye(n);D=np.roll(I_,1,0)-2*I_+np.roll(I_,-1,0);D1=(np.roll(I_,1,0)-I_)*.02;u=w.copy();w_=w/max(w.sum(),1e-9)
    for _ in range(12):
        W=u/max(w.sum(),1e-9);g=np.linalg.solve((B*W[:,None]).T@B+stiff*D.T@D/n+D1.T@D1/n+1e-9*I_,(B*W[:,None]).T@v);e=np.abs(B@g-v);u=w/(1+(e/.02)**2)
    return lambda a:np.interp((np.asarray(a)/(2*np.pi)%1)*n,np.arange(n+1),np.r_[g,g[:1]])
def edges(I,trim,E,under,say=print,stiff=15.,power=1.5):
    """the lower edge of a band that runs round something, and how wide it is, as lines over the angle"""
    PT=_pt();G,cx,cy,a,b=E;T=[t for t in PT.table(__import__('os').path.basename(I.d.rstrip('/'))) if t[0]==1];out=[];wid=[]
    aw={i for i,t in enumerate(T,1) if t[1]!=trim and t[1] not in under and t[3].split()[0] in('away','hand') or t[3].split()[0]=='hang'}
    for v in('front','side','back'):
        q=lab(I,[trim],v)
        if q is None: continue
        M,U,Z=q;L=np.load(f'{I.d}/map/{v}1.npy');px=abs(Z[1]-Z[0]);R=PT.runs(M);big=max(sum(b_-a_ for _,a_,b_ in r) for r in R);M=np.zeros_like(M)
        for r in R:
            if sum(b_-a_ for _,a_,b_ in r)>.1*big:
                for y,a_,b_ in r: M[y,a_:b_]=True
        c=np.flatnonzero(M.any(0));c=c[::max(1,len(c)//160)]
        for x in c:
            y=np.flatnonzero(M[:,x]);y0,y1=y[0],y[-1]
            if len(y)<3: continue
            z=Z[y1]-px/2;below=int(L[min(y1+3,len(Z)-1),x]);above=int(L[max(y0-3,0),x]);C=lambda K:np.interp(z,G,K)
            if v=='side': c_=np.clip((C(cy)-U[x])/C(b),-1,1);f=[np.arccos(c_)];f.append(-f[0]);fac=np.sqrt(1-c_**2)
            else: s_=np.clip((U[x]-C(cx))/C(a),-1,1);f=[np.arcsin(s_) if v=='front' else np.pi-np.arcsin(s_)];fac=np.sqrt(1-s_**2)
            w=.08+fac**power
            if below not in aw: out+=[(e,z,w) for e in f]
            if below not in aw and above not in aw and fac>.35: wid+=[(e,Z[y0]+px/2-z,w) for e in f]
    if len(out)<20: raise ValueError(f'"{trim}" is a trim, but the maps hardly show it')
    o=np.array(out);low=wave(o[:,0],o[:,1],o[:,2],stiff=stiff);q=np.array(wid) if len(wid)>10 else np.array([[0,.05,1.]]);m=float(np.median(q[:,1]));k=np.abs(q[:,1]-m)<.6*m;wd=wave(q[k,0],q[k,1],q[k,2],stiff=4000.) if k.sum()>20 else (lambda f:np.full(np.shape(f),m));say(f'  {trim}: a band {m:.3f} wide all round, its lower edge between {low(np.linspace(0,6.28,60)).min():.2f} and {low(np.linspace(0,6.28,60)).max():.2f}');return low,wd
def angle(p,E):
    G,cx,cy,a,b=E;z=p[:,2];q=lambda K:np.interp(z,G,K);return np.arctan2((p[:,0]-q(cx))/q(a),-(p[:,1]-q(cy))/q(b))
def cone(I,it,trim,under,say=print,rows=50,cols=180):
    """a shoulder cape or a free skirt: a hollow cone round the body"""
    E=rounds(I,[it]+([trim] if trim else []),under,say,.012);G,cx,cy,a,b=E;low,wd=edges(I,trim or it,E,[it,*under],say,15. if trim else 1.2);f=np.arange(cols)*2*np.pi/cols;M,U,Z=lab(I,[it]+([trim] if trim else []),'front');top=max(Z[np.flatnonzero(q[0].any(1))[0]] if v=='front' else q[2][np.flatnonzero(q[0].any(1))[0]] for v in('front','side','back') for q in [lab(I,[it]+([trim] if trim else []),v)] if q)
    h=low(f);s=np.linspace(0,1,rows)[:,None];z=(top+.02)*(1-s)+h[None]*s;q=lambda K:np.interp(z,G,K);P=np.stack([q(cx)+q(a)*np.sin(f),q(cy)-q(b)*np.cos(f),z],-1)
    tm=[np.ptp(q_[1][np.flatnonzero(q_[0][y_])]) if q_[0][y_].any() else 0. for q_ in(lab(I,[it],'front'),) for y_ in(np.flatnonzero(q_[0].any(1))[0]+3,)][0] # how wide it is right at its top
    if not trim and tm<.45*2*np.interp(np.linspace(h.min(),top,40),G,a).max(): # it closes at the top: a cap, a mushroom, a jellyfish. The dome as the pictures show it, down to the wavy rim
        Q=lab(I,[it],'front');zs_=np.array([Q[2][y_] for y_ in np.flatnonzero(Q[0].any(1))]);wd_=np.array([np.ptp(Q[1][np.flatnonzero(Q[0][y_])]) for y_ in np.flatnonzero(Q[0].any(1))]);m_=float(np.interp(top-.25*(top-h.mean()),zs_[::-1],wd_[::-1])/2/np.interp(top-.25*(top-h.mean()),G,a));u=np.linspace(0,1,rows)[:,None]
        th=u*np.pi/2;z1_=top-.0;K_=max(top-.25*(top-h.mean()),h.max()+.02);zz=np.where(u<.5,z1_-(z1_-K_)*(1-np.cos(np.pi*u)),0);lowr=np.clip((u-.5)/.5,0,1);zz=np.where(u<.5,zz,K_*(1-lowr)+h[None]*lowr);e_=.1*(top-K_);zc=np.minimum(zz,top-e_);cl=np.where(u<.5,np.sqrt(np.clip((top-zz)/e_,0,1)),1.) # the same measured outline from the rim to the top; only the last bit closes in a round tip
        ax_,ay_,mx_,my_=[np.interp(zc,G,k_) for k_ in(a,b,cx,cy)];ax_=np.maximum(ax_*cl,.002);ay_=np.maximum(ay_*cl,.002)
        P=np.stack([mx_+ax_*np.sin(f),my_-ay_*np.cos(f),zz],-1);say(f'  {it}: closed at the top like a cap')
    S=Sheet(P);S.wide=float(np.mean(wd(f)));say(f'  {it}: a hollow cone from {top:.2f} down to {h.min():.2f}');return S
def flare(R,E):
    """a measured body whose lower end is its rim: it widens on down there instead of closing"""
    G,cx,cy,a,b=E;R=np.array(R,float);z=R[:,0];n=len(z);lo=min(G[0]+.02,z[0]);q=lambda K,z_:np.interp(z_,G,K);za=z.min();k=z<=np.quantile(z,.35);t=np.clip((np.quantile(z,.35)-z)/(np.quantile(z,.35)-np.quantile(z,.2)),0,1)
    for j,g in((1,lambda z_:q(cx,z_)-q(a,z_)),(2,lambda z_:q(cx,z_)+q(a,z_)),(3,lambda z_:q(cy,z_)-q(b,z_)),(4,lambda z_:q(cy,z_)+q(b,z_))): R[:,j]=R[:,j]*(1-t)+g(z)*t
    zz=np.linspace(lo-.02,za,12)[:-1];X=np.stack([zz,q(cx,zz)-q(a,zz),q(cx,zz)+q(a,zz),q(cy,zz)-q(b,zz),q(cy,zz)+q(b,zz)],1);return np.r_[X,R]
def open_front(I,it,under,W,S):
    """a cape is cut open in front wherever the front picture shows the body through it or below its rim: the rim measured all round is a mean of front, side and back, and a bodice under it would stay hidden"""
    import pmap as PT
    import rods as RO
    V=RO.views(I).get('front')
    if V is None or it not in V.num: return W
    C=V.mask(it);U=V.u(np.arange(V.w));Z=V.z(np.arange(V.h));R=np.isin(V.L,[V.num[a_] for a_ in under if a_ in V.num]) # what is SEEN of them, not what is known to lie under the cape
    px=abs(U[1]-U[0]);pz=abs(Z[1]-Z[0]);n=max(1,int(round(.007/px)));ys=np.flatnonzero(C.any(1));xs=np.flatnonzero(C.any(0))
    if len(ys)<8: return W
    ed=lambda m:PT.edt(m) if hasattr(PT,'edt') else __import__('rods').edt(m)
    k=np.zeros(C.shape,bool);k[ys[0]:min(ys[-1]+int(.12/pz),C.shape[0]),xs[0]:xs[-1]+1]=True;R=R&k;R=ed(~R)>n;R=ed(R)<=n # specks are no opening
    if R.sum()*px*pz<.0006: return W
    D=np.where(R,-ed(~R),ed(R))*px;g,lo,hi=W;lo,hi=np.asarray(lo,float),np.asarray(hi,float);P=S.P if hasattr(S,'P') else None;cy=float((lo[1]+hi[1])/2)
    def f(p):
        p=np.asarray(p,A);i=np.clip((p[:,0]-U[0])/(U[1]-U[0]),0,len(U)-1.001);j=np.clip((p[:,2]-Z[0])/(Z[1]-Z[0]),0,len(Z)-1.001);i0,j0=i.astype(int),j.astype(int);a,b=i-i0,j-j0
        d=D[j0,i0]*(1-a)*(1-b)+D[j0,i0+1]*a*(1-b)+D[j0+1,i0]*(1-a)*b+D[j0+1,i0+1]*a*b
        cut=np.maximum(d,p[:,1]-cy) # only the front half
        return np.maximum(np.asarray(g(p),A),-cut).astype(A)
    print(f'  {it}: open in front where the picture shows {", ".join(under)}',flush=True);return f,lo,hi
CACHE={}
def shape(s,q):
    """make.py asks for a piece: s = the figure"""
    I=s.pics;tell=lambda t:print(t,flush=True);sg={'L':1,'R':-1}.get(q.get('half'),0);key=(I.d,q['what'],q.get('half'),q.get('trim'))
    if key not in CACHE: CACHE[key]=sleeve(I,q['what'],q['trim'],sg,tell) if sg else cone(I,q['what'],q.get('trim'),q.get('under',[]),tell)
    S=CACHE[key];t=float(q.get('thick',.014))
    if q['type']=='bell': return wall(S,t) if sg or not q.get('under') else open_front(I,q['what'],q['under'],wall(S,t),S)
    w=(ring_width(I,q['trim'],'front',sg) or ring_width(I,q['trim'],'side') or .045) if sg else S.wide
    w=max(w-t*.4,.012)
    return band(S,t,w,float(q['out']))
def forearm(s,q):
    """the hand comes out of a hollow sleeve: an arm runs from it up into the sleeve"""
    import sdf as SD,depth as DP
    g,lo,hi=s.shape(dict(q['shape']));I=s.pics;sg={'L':1,'R':-1}[q['half']];key=(I.d,q['sleeve'],q['half'],q['trim'])
    if key not in CACHE: CACHE[key]=sleeve(I,q['sleeve'],q['trim'],sg,lambda t:None)
    J,C=CACHE[key].axis;it=q['shape']['of'].split('.')[0];M,U,Z=lab(I,[it],'front');M=side_of(M,U,sg);y,x=np.nonzero(M);X=np.stack([U[x],Z[y]],1);dy=0.
    if DP.other(I,q['shape']['of'],q['shape']['side']): dy=float(C[1]-DP.middle(I,Z[y].max())) # only the front picture shows this hand: it lies in the middle of its sleeve
    e=np.array([J[0],J[2]])*.55+np.array([C[0],C[2]])*.45;dist=np.linalg.norm(X-e,axis=1);k=dist<=np.quantile(dist,.3);w=X[k].mean(0);d=w-e;l=np.linalg.norm(d);d/=l;o=np.abs((X[k]-w)@np.array([-d[1],d[0]]));r=float(np.clip(np.quantile(o,.8),.018,.05))
    yw=float(lo[1]+hi[1])/2+dy
    if not dy:
        S_=lab(I,[it],'side')
        if S_: my,mx=np.nonzero(S_[0]);k=S_[2][my]>=np.quantile(S_[2][my],.7);yw=float(S_[1][mx[k]].mean())
    P=A([[w[0],yw,w[1]],[e[0],J[1]*.5+C[1]*.5,e[1]]]);T,l1,h1=SD.tube(P,r,straight=True);v=A([0,dy,0])
    def f(p): p=np.asarray(p,A);return SD.smin(np.asarray(g(p-v),A),np.asarray(T(p),A),.015).astype(A)
    return f,np.minimum(lo+v,l1)-.01,np.maximum(hi+v,h1)+.01
def body(s,q,R_):
    """a robe or a skirt with a trim at its lower end: (its shape, the same before it was cut, the edge)"""
    import sdf as SD
    E=rounds(s.pics,[q['open_of'],q['rim'],*q.get('more',[])],q.get('under',[]),h=.008);low,wd=edges(s.pics,q['rim'],E,[q['open_of']],lambda t:None,1500.);g,lo,hi=SD.loft(flare(R_,E),q.get('square',2.))
    def f(p): p=np.asarray(p,A);return SD.smax(np.asarray(g(p),A),(low(angle(p,E))+.006-p[:,2]).astype(A),.006).astype(A)
    f.open=(g,lo,hi,E,low,wd);return f,lo,hi
def hem(s,q):
    """a band along the lower edge of a body"""
    import sdf as SD
    U=s.F.get(q['on'])
    if q.get('belt') and U is not None: # in the middle of a body: the same band, the body is not cut
        E=rounds(s.pics,[q['on'],q['belt']],[]);low,wd=edges(s.pics,q['belt'],E,[q['on']],lambda t:print(t,flush=True),300.);U.reach=max(U.reach,.08);O=(U,U.lo,U.hi,E,low,wd)
    else: O=next((getattr(f,'open') for f,*_ in (U.L if U else []) if hasattr(f,'open')),None)
    if O is None: raise ValueError(f'"{q["on"]}" has no open lower end')
    g,lo,hi,E,low,wd=O;t=float(q['out']);h=(t+.02)/2
    def f(p): p=np.asarray(p,A);a=angle(p,E);d=np.asarray(g(p),A);l=low(a);z=np.maximum(l-p[:,2],p[:,2]-l-wd(a));return SD.smax(np.abs(d-t+h)-h,z.astype(A),.005).astype(A)
    a=np.linspace(0,6.29,90);lo,hi=np.array(lo)-t-.01,np.array(hi)+t+.01;lo[2],hi[2]=low(a).min()-.02,(low(a)+wd(a)).max()+.02;return f,A(lo),A(hi)
def cuff(s,q):
    """a wide stiff cuff round an arm: a short tube with straight ends, open at both"""
    import sdf as SD
    I=s.pics;it=q['what'];sg={'L':1,'R':-1}[q['half']];M,U,Z=lab(I,[it],'front');M=side_of(M,U,sg);R=_pt().runs(M);big=max(R,key=lambda r:sum(b-a for _,a,b in r));X=np.array([(U[x],Z[y]) for y,a,b in big for x in range(a,b,2)]);c=X.mean(0)
    up=lab(I,q['on'],'front');y,x=np.nonzero(side_of(up[0],up[1],sg));d0=c-np.array([up[1][x].mean(),up[2][y].mean()]);d0/=np.linalg.norm(d0);best=None
    for g in np.radians(np.arange(-28,29,2.)): # square to its ends
        d=np.array([d0[0]*np.cos(g)-d0[1]*np.sin(g),d0[0]*np.sin(g)+d0[1]*np.cos(g)]);n=np.array([-d[1],d[0]]);t,o=(X-c)@d,(X-c)@n;e=np.ptp(np.quantile(t,[.01,.99]))*np.ptp(np.quantile(o,[.01,.99]))*(1+.1*abs(g))
        if best is None or e<best[0]: best=(e,d,n,t,o)
    _,d,n,t,o=best;t0,t1=np.quantile(t,[.004,.996]);g=np.linspace(t0,t1,11);L=[];Tm=[]
    for i in range(1,9):
        k=(t>=g[i])&(t<g[i+1])
        if k.sum()>8: L.append(np.quantile(o[k],[.01,.99]));Tm.append((g[i]+g[i+1])/2)
    L=np.array(L);p0,p1=np.polyfit(Tm,L[:,0],1),np.polyfit(Tm,L[:,1],1);S=lab(I,[it],'side');a_=np.median(L[:,1]-L[:,0])/2;b_,yc,sl=a_,0.,0.
    if S:
        r=max(_pt().runs(S[0]),key=lambda r:sum(b-a for _,a,b in r));E=np.array([(S[2][y],*sorted((S[1][a],S[1][b-1]))) for y,a,b in r if b-a>3]);k=np.abs(E[:,2]-E[:,1])>.6*np.quantile(E[:,2]-E[:,1],.8);E=E[k];b_=float(np.clip(np.median(E[:,2]-E[:,1])/2,.7*a_,1.5*a_));yc=float(np.median(E[:,1:].mean(1)));sl=float(np.clip(np.polyfit(E[:,0],E[:,1:].mean(1),1)[0],-.5,.5)) if len(E)>8 else 0.
    tm,h=(t0+t1)/2,(t1-t0)/2;w=float(q.get('thick',.016));dp=min(.03,h*.5)
    def f(p):
        p=np.asarray(p,A);v=np.stack([p[:,0],p[:,2]],1)-c;t,o=v@d,v@n;q0,q1=np.polyval(p0,np.clip(t,t0,t1)),np.polyval(p1,np.clip(t,t0,t1));a=np.maximum((q1-q0)/2,.01);x=o-(q0+q1)/2;y=p[:,1]-yc-sl*t*d[1];k0=np.sqrt((x/a)**2+(y/b_)**2);k1=np.sqrt((x/a**2)**2+(y/b_**2)**2);r=np.where(k0<1e-3,-min(b_,.05),k0*(k0-1)/np.maximum(k1,1e-9));e=np.abs(t-tm);z=SD.smax(r,e-h,.010);return SD.smax(z,-np.maximum(r+w,h-dp-e),.004).astype(A)
    K=[np.r_[c+d*t_+n*o_] for t_ in(t0,t1) for o_ in(L.min(),L.max())];K=np.array(K);m=.02+abs(sl)*h;return f,A([K[:,0].min()-m,yc-b_-m,K[:,1].min()-m]),A([K[:,0].max()+m,yc+b_+m,K[:,1].max()+m])
def wave_up(y,n=9):
    y=np.maximum.accumulate(y);k=np.ones(n)/n;return np.convolve(np.r_[2*y[0]-y[n//2:0:-1],y,np.full(n//2,y[-1])],k,'valid')
def hemline(views,G,a,cy,bb,f0,x0,xo=0.,inside=None):
    """the lower edge of cloth that is open in front, over the way round from its front edge (0) to the middle of the back (pi). Both halves alike; it may end in a point at the front edge"""
    A_=[];Z_=[];V_=[];q=lambda K,z:np.interp(z,G,K)
    for v,m in zip(('front','side','back'),views):
        if not m: continue
        M,U,Z=m;c=np.flatnonzero(M.sum(0)>2);r=np.array([np.flatnonzero(M[:,x])[-1] for x in c]);z=Z[r];u=U[c]-(0. if v=='side' else xo)
        if v=='front' and inside is not None: # where the front picture shows the inner side below the hem, it looks up into the cloth: that is not where the hem ends
            w_=max(2,int(.012/abs(Z[1]-Z[0])));see=np.array([inside[y+1:y+2+w_,x].any() for y,x in zip(r,c)]);z,u=z[~see],u[~see];r=r[~see];c=c[~see]
        if v=='side': f=np.arccos(np.clip((q(cy,z)-u)/q(bb,z),-1,1));k=(f>(1.25 if views[0] and A_ and len(A_[0])>30 else q(f0,z)+.06))&(f<2.8) # in front the front picture decides alone
        else: f=np.arcsin(np.clip(np.abs(u)/q(a,z),0,1));k=(f<1.25)&(np.abs(u)>q(x0,z)+.012) if v=='front' else f<1.25;f=f if v=='front' else np.pi-f
        A_.append(f[k]);Z_.append(z[k]);V_.append(np.full(k.sum(),float(v=='side')))
    f,z=np.concatenate(A_),np.concatenate(Z_)
    if len(f)<30: raise ValueError('its lower edge is hidden')
    b=np.clip((f/np.pi*30).astype(int),0,29);n=np.bincount(b,minlength=30);w0=1/np.sqrt(n[b]);w=w0;s=f/np.pi
    for _ in range(25): c=np.polyfit(s,z,3,w=w);w=w0/(1+(np.abs(z-np.polyval(c,s))/.02)**2)
    lo,hi=np.quantile(s,[.01,.99]);t=np.linspace(0,1,101);y=np.polyval(c,np.clip(t,lo,hi));k=(np.concatenate(V_)>0)&(s>.7)
    if k.sum()>8 and np.median(z[k]-np.interp(s[k],t,y))>.015: y=wave_up(y) # the back picture is drawn longer than the side picture shows it: it does not sink again behind
    return lambda fi:np.interp(np.where(np.mod(fi,2*np.pi)>np.pi,2*np.pi-np.mod(fi,2*np.pi),np.mod(fi,2*np.pi))/np.pi,t,y)
def within(s,q):
    """what is worn under an open skirt stays inside it. Well inside: the halves of trousers are melted together afterwards and swell"""
    import sdf as SD
    g,lo,hi=s.shape(dict(q['shape']));k=('within',s.pics.d,q['skirt'])
    if k not in CACHE:
        import locks,json
        try: locks.field(s.pics,json.load(open(f'{s.pics.d}/parts.json')),q['skirt'],say=lambda x:None)
        except ValueError: pass
    if k not in CACHE: return g,lo,hi
    G,a,cy,bb,f0,xo=CACHE[k]
    def f(p):
        p=np.asarray(p,A);p0=p;p=p-A([xo,0,0]);z=p[:,2];e=lambda K:np.interp(z,G,K);a_,b_=e(a)-.042,e(bb)-.042;x,y=p[:,0]/a_,(p[:,1]-e(cy))/b_;r=np.sqrt(x*x+y*y)+1e-6;t=np.abs(np.arctan2(p[:,0]/a_,-(p[:,1]-e(cy))/b_));d=(r-1)*np.minimum(a_,b_);open_=np.clip((e(f0)-t)/.35,0,1);return SD.smax(np.asarray(g(p0),A),(d-open_*.044).astype(A),.012).astype(A)
    return f,lo,hi
def openskirt(m,I,it,say=print,rows=60,cols=220,lining=False):
    """the skirt of a coat that hangs open in front: one wall from one front edge round the back to the other. Its two front edges and its hem are three clean lines"""
    k=(I.d,'open',it)
    if k not in CACHE:
        T=m.T;ok={0}|{i for i,t in enumerate(T,1) if m.kd[t[1]][0] in('legs','lining') or 'boot' in t[1] or 'shoe' in t[1] or 'sole' in t[1]};N={t[1]:i for i,t in enumerate(T,1)};mask=lambda v:(lambda q:q)(lab(I,[it],v))
        F,S,B=mask('front'),mask('side'),mask('back')
        if not F or not S: raise ValueError('not seen from the front and the side')
        def rows_(q,v): # for every row the outer places and, in front, the inner edges; only where they are free
            M,U,Z=q;L=np.load(f'{I.d}/map/{v}1.npy');w=M.shape[1];s_=1 if U[1]>U[0] else -1;o=[]
            for y in np.flatnonzero(M.any(1)):
                for sg in(1,-1):
                    x=np.flatnonzero(M[y]&(U*sg>0)) if v!='side' else np.flatnonzero(M[y])
                    if len(x)<4: continue
                    ends=sorted([(U[x[0]]*sg,x[0],-1),(U[x[-1]]*sg,x[-1],1)]);fr=[int(L[y,min(max(e[1]+3*e[2],0),w-1)]) in ok for e in ends];o.append((Z[y],sg,ends[0][0] if fr[0] else np.nan,ends[1][0] if fr[1] else np.nan))
                    if v=='side': break
            return np.array(o)
        f=rows_(F,'front');s=rows_(S,'side');b=rows_(B,'back') if B else np.zeros((0,4));z0=min(f[:,0].min(),s[:,0].min());z1=max(f[:,0].max(),s[:,0].max());G=np.linspace(z0-.05,z1+.05,200)
        def line(z,v,out=0,deg=2): # one calm curve; out: what lies furthest that way counts
            k=np.isfinite(v);z,v=z[k],v[k]
            if len(z)<12: return None
            w=np.ones(len(z))
            for _ in range(15): c=np.polyfit(z,v,deg,w=w);r=v-np.polyval(c,z);w=1/(1+(r/.012)**2)*np.where(r*out<0,.35,1.)
            i,j=np.quantile(z,[.01,.99]);y=np.polyval(c,np.clip(G,i,j));dc=np.polyder(c);return y+np.where(G<i,(G-i)*np.polyval(dc,i),0)+np.where(G>j,(G-j)*np.polyval(dc,j),0)
        def low_cut(z,v): # below the widest place the hem cuts it short
            k=np.isfinite(v);i=z[k][np.argmax(v[k])] if k.any() else -9;return np.where(z>=i-.005,v,np.nan)
        X=[line(q[:,0],low_cut(q[:,0],q[:,3]),1) for q in [np.concatenate([f[f[:,1]==g],b[b[:,1]==g]]) for g in(1,-1)]];X=[x for x in X if x is not None]
        if not X: raise ValueError('its outer edges are hidden')
        xo=float(np.clip(np.median((X[0]-X[1])[(G>z0+.05)&(G<z1-.05)])/2,-.05,.05)) if len(X)==2 else 0. # a drawing never stands quite in the middle
        a=np.maximum(np.mean(X,0)-.006,.05);inner=[line(q[:,0],q[:,2]) for g in(1,-1) for q in [f[f[:,1]==g]]];inner=[x for x in inner if x is not None];yf=line(s[:,0],-s[:,2]*1.,0);yf=None if yf is None else -yf;yb=line(s[:,0],low_cut(s[:,0],s[:,3]),1)
        if not inner or yf is None or yb is None: raise ValueError('its front edges are hidden')
        x0=np.median(inner,0) if len(inner)>1 else inner[0];sn=np.clip(x0/a,.05,.95);f0=np.arcsin(sn);yb=yb-.006;bb=np.maximum((yb-yf)/(1+np.cos(f0)),.05);cy=yb-bb;E=(G,np.zeros(len(G)),cy,a,bb)
        CACHE['within',I.d,it]=(G,a,cy,bb,f0,xo);L1=np.load(f'{I.d}/map/front1.npy');ln_=[i for i,t in enumerate(T,1) if m.kd[t[1]][0]=='lining'];low=hemline((F,S,B),G,a,cy,bb,f0,x0,xo,np.isin(L1,ln_) if ln_ else None);top=z1
        tp=[] # its top: where most of it begins, not the one place beside a strap where it reaches higher
        for q in (F,B):
            if q: M,_,Z=q;c=np.flatnonzero(M.sum(0)>.3*M.sum(0).max());tp.append(float(np.quantile(Z[M[:,c].argmax(0)],.72))) # it flares: out at the sides its top edge is already its outline
        if tp: top=float(np.clip(max(tp)+.004,z1-.10,z1))
        wt=[] # how wide it is at the waist, right below its top: from there it flares out in a bow, not in a straight line
        for q in (F,B):
            if not q: continue
            M,U,Z=q;r=[y for y in np.flatnonzero(M.any(1)) if top-.035<Z[y]<top-.006]
            for sg in(1,-1):
                v_=[(U[M[y]]*sg).max() for y in r if (U[M[y]]*sg>0).any()]
                if len(v_)>3: wt.append(float(np.median(v_))-sg*xo)
        waist=None
        if wt and max(wt)<.97*np.interp(top,G,a): waist=max(max(wt)/float(np.interp(top,G,a)),.6);say(f'  {it}: drawn in to {waist:.2f} at the waist')
        t=np.linspace(0,1,cols);P=[]
        for e in np.linspace(0,1,rows):
            z=np.full(cols,top*(1-e)+z0*e)
            for _ in range(12): g=np.interp(z,G,f0);fi=g+(2*np.pi-2*g)*t;z=top*(1-e)+low(fi)*e
            q=lambda K:np.interp(z,G,K);k_=1. if waist is None else 1-(1-waist)*np.clip((z-top+.13)/.13,0,1)**2;P.append(np.stack([xo+q(a)*k_*np.sin(fi),q(cy)-q(bb)*k_*np.cos(fi),z,fi],-1))
        P=np.array(P);n_=len(P)
        if any(t[1]!=it and m.kd[t[1]][0] in('raised','round') and '-' not in t[1] and any(p['item']==t[1] and p['view']=='front' and p['z'][0]<top+.02<p['z'][1]-.03 for p in I.parts['parts'].values()) for t in T): # below a sash or a belt: its top runs in under that, it does not stand off like a bucket
            c_=np.stack([np.full(cols,xo),np.full(cols,float(np.interp(top,G,cy)))],-1);U_=[]
            for dz,k_ in((.034,.74),(.026,.84),(.014,.93)): R_=P[0].copy();R_[:,:2]=c_+(P[0][:,:2]-c_)*k_;R_[:,2]+=dz;U_.append(R_)
            P=np.concatenate([np.array(U_),P])
        CACHE[k]=P;say(f'  {it}: open cloth, hem between {P[-1,:,2].min():.2f} and {P[-1,:,2].max():.2f}, its front edges {2*np.interp(z0+.1,G,x0):.2f} apart')
    P=CACHE[k];t=next((float(q) for q in m.kd[it][1:] if q.replace('.','',1).isdigit()),.012)
    if lining: # the same wall a little further in
        c=P[...,:2]*[0,1];c=np.repeat(P[...,:2].mean(1,keepdims=True),P.shape[1],1);d=P[...,:2]-c;l=np.linalg.norm(d,axis=-1,keepdims=True);Q=P[...,:3].copy();Q[...,:2]=c+d*(1-(t*.5+.004)/np.maximum(l,.05));Q[...,2]+=np.linspace(0,.008,P.shape[0])[:,None];n=max(1,P.shape[1]//110);return wall(Sheet(Q[:,n:-n],False),.007)
    return wall(Sheet(P[...,:3],False),t)
def brim(I,front,side,say=print):
    """the wide thin brim of a hat: a net from the foot of the crown to its rim. The side picture shows the near half of the rim whole: its lower edge there; the front picture tells how wide it is"""
    PT=_pt();it=front.split('.')[0];F,S=lab(I,[it],'front'),lab(I,[it],'side')
    if not F or not S: return None
    M,Y,Z=S;px=abs(Z[1]-Z[0]);L=np.load(f'{I.d}/map/side1.npy');c=np.flatnonzero(M.any(0));c=c[M[:,c].sum(0)>2]
    if len(c)<60: return None
    o=np.argsort(Y[c]);c=c[o];y=Y[c];z0=np.array([Z[np.flatnonzero(M[:,x])[-1]]-px/2 for x in c]);z1=np.array([Z[np.flatnonzero(M[:,x])[0]]+px/2 for x in c]);ya,yb=y[0],y[-1];e=max(3,len(c)//14);t=np.median(np.r_[(z1-z0)[e//2:e],(z1-z0)[-e:-e//2]])
    if t>.12*(yb-ya): return None
    t=float(np.clip(t,.012,.022));h=t/2;MF,U,ZF=F;x=np.flatnonzero(MF.any(0));xa,xb=sorted((U[x[0]],U[x[-1]]));xc,a=(xa+xb)/2,(xb-xa)/2-h*.5;cy,b=(ya+yb)/2,(yb-ya)/2-h*.5
    T=[q for q in PT.table(__import__('os').path.basename(I.d.rstrip('/'))) if q[0]==1];up={}
    for j,q in enumerate(c): # what stands on it
        r=np.flatnonzero(M[:,q])[0];v=L[max(r-int(.03/px),0):max(r-2,1),q];v=v[v>0]
        if len(v)>3: up.setdefault(int(np.bincount(v).argmax()),[]).append(j)
    cr=max(up,key=lambda k:len(up[k])) if up else 0
    if not cr or len(up[cr])<.2*len(c): return None
    j=np.array(up[cr]);yi0,yi1=y[j[0]],y[j[-1]];C=lab(I,[T[cr-1][1]],'front')
    if not C: return None
    f=np.arange(200)*2*np.pi/200
    def ring(zf,zb,zs): return (zf+zb)/4+zs/2+(zf-zb)/2*np.cos(f)+((zf+zb)/2-zs)/2*np.cos(2*f) # three known places, front, back and side, and one calm line through them
    e=max(2,len(c)//60);tip=[float(np.mean(ZF[np.flatnonzero(MF[:,q])])) for q in(x[max(1,len(x)//80)],x[-1-max(1,len(x)//80)])];md=(z0+z1)/2;zr=ring(float(np.median(md[:e])),float(np.median(md[-e:])),float(np.mean(tip)))
    ci,bi=(yi0+yi1)/2,(yi1-yi0)/2*.97;n=max(2,len(j)//25);zj=z1[j]-h;zi=ring(float(np.median(zj[:n])),float(np.median(zj[-n:])),float(np.median(zj[len(j)//2-n:len(j)//2+n])))
    low=C[2][np.flatnonzero(C[0].any(1))[-1]];rw=[np.flatnonzero(C[0][r]) for r in np.flatnonzero(C[0].any(1))[-max(4,int(.10/px)):]];rw=[r for r in rw if len(r)>4];xi=[sorted((C[1][r[0]],C[1][r[-1]])) for r in rw];xi=xi[int(np.argmax([q[1]-q[0] for q in xi]))];xci,ai=(xi[0]+xi[1])/2,min((xi[1]-xi[0])/2*.97,.85*a)
    lw=[(abs(U[q]-xc)/a,ZF[np.flatnonzero(MF[:,q])[-1]]+h) for q in x if .7<abs(U[q]-xc)/a<.97];pw=2. # round or pointed at the sides: the front picture's lower edge out there is the far half of the rim
    if len(lw)>20:
        lw=np.array(lw);zt,zk=zr[50],zr[100];er=lambda p_:float(np.median(np.abs(zt+(zk-zt)*(1-lw[:,0]**p_)**(1/p_)-lw[:,1])));pw=min(np.arange(1.2,2.01,.1),key=er);pw=float(pw) if er(pw)<.9*er(2.) else 2.
    u_=np.abs(np.sin(f))**pw+np.abs(np.cos(f))**pw;u_=u_**(-1/pw);zr=np.interp(-np.cos(f)*u_,-np.cos(np.linspace(0,np.pi,101)),zr[:101])
    R=np.stack([xc+a*np.sin(f)*u_,cy-b*np.cos(f)*u_,zr],1);N=np.stack([xci+ai*np.sin(f),ci-bi*np.cos(f),zi],1);m=N.mean(0);P=[m+(N-m)*k for k in(.02,.3,.6)]+[N*(1-k)+R*k for k in np.linspace(0,1,30)]
    say(f'  {front}: a brim, a sheet {t:.3f} thick from the foot of "{T[cr-1][1]}" to its rim, {2*a:.2f} wide and {2*b:.2f} deep, roundness {pw:.1f}');S_=Sheet(np.array(P));k=np.linalg.lstsq(np.c_[N[:,:2],np.ones(len(N))],N[:,2],rcond=None)[0];S_.crown=(T[cr-1][1],k);return wall(S_,t)
def crown(I,it):
    """does this stand on the brim of a hat: (the brim, how much further down the side picture shows it)"""
    PT=_pt()
    for t in PT.table(__import__('os').path.basename(I.d.rstrip('/'))):
        if t[0]!=1 or 'turned' not in t[3].split() or 'away' in t[3].split(): continue
        try: B=brim(I,t[1]+'.f',t[1]+'.s',lambda x:None)
        except (ValueError,IndexError): continue
        if B and B[0].sheet.crown[0]==it: F,S=lab(I,[it],'front'),lab(I,[it],'side');z=lambda q:q[2][np.flatnonzero(q[0].any(1))[-1]];return t[1],float(np.clip(z(F)-z(S),0,.3)+.02) if F and S else .02
    return None
def standing(s,q):
    """the crown of a hat: cut off along the brim it stands on, so that no gap is left"""
    import sdf as SD
    g,lo,hi=s.shape(dict(q['shape']));B=brim(s.pics,q['brim']+'.f',q['brim']+'.s',lambda x:None);k=B[0].sheet.crown[1]
    zl=float(lo[2])+.03 # below that its shape says nothing: it goes straight on down
    def f(p): p=np.asarray(p,A);r=p.copy();r[:,2]=np.maximum(r[:,2],zl);return SD.smax(np.asarray(g(r),A),(p[:,0]*k[0]+p[:,1]*k[1]+k[2]-p[:,2]).astype(A),.004).astype(A)
    lo=np.array(lo);lo[2]-=float(q.get('down',.1));return f,A(lo),hi
