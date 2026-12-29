"""How far back everything in a face lies. A front picture tells how far out a thing is, a side picture how far back. Where the border between the same two items
is seen at the same height in both, both are known: that is a true place on the face. The face is bent so that it goes through all these places."""
import os,json,numpy as np
FREE=('glasses','plate','ring','studs','rod','cage','disc','ball','coil','beads') # these stand off the face or are too thin
def rows(L,box,front):
    """for every row: the borders [(inner item, outer item, place)] going outwards from the middle (front) or backwards from the profile (side)"""
    h,w=L.shape;a0,a1,b0,b1=box;U=a0+(np.arange(w)+.5)*(a1-a0)/w
    if U[0]>U[-1]: L=L[:,::-1];U=U[::-1]
    def walk(l,u,least=5):
        if not len(l): return []
        c=np.flatnonzero(np.diff(l))+1;s=np.r_[0,c,len(l)];R=[(int(l[a]),a,b) for a,b in zip(s[:-1],s[1:]) if b-a>=least];o=[]
        for (p,a,b),(q,c_,d) in zip(R[:-1],R[1:]):
            if p and q and p!=q: o.append((p,q,float((u[b-1]+u[c_])/2)))
        return o
    out=[]
    for y in range(h):
        l=L[y]
        if front:
            m=int(np.argmin(np.abs(U)));out.append((walk(l[m:],U[m:]),[(p,q,-u) for p,q,u in walk(l[:m][::-1],U[:m][::-1])]))
        else:
            x=np.flatnonzero(l);out.append(walk(l[x[0]:],U[x[0]:]) if len(x) else [])
    return out
def places(d,box,fill):
    """[(out, back, up, weight)] from the maps of the figure in folder d. box(view): the edges of a view, fill(labels, area): fills gaps with the nearest item"""
    import pmap as PT
    n=os.path.basename(d.rstrip('/'));T=[t for t in PT.table(n) if t[0]==1];kind={i:t[3].split() for i,t in enumerate(T,1)};hair={i for i,k in kind.items() if 'mass' in k};free=[i for i,k in kind.items() if set(k)&set(FREE)]
    M={}
    for v in('front','side'):
        p=f'{d}/map/{v}1.npy'
        if not os.path.exists(p): return np.zeros((0,4))
        L=np.load(p).astype(np.int16);A=L>0;K=np.where(np.isin(L,free),0,L);M[v]=np.where(A,fill(K,A),0)
    F=rows(M['front'],box('front'),True);S=rows(M['side'],box('side'),False);H=len(F);b=box('front');o=[]
    for y in range(0,H,3):
        z=b[3]-(b[3]-b[2])*(y+.5)/H;bs=box('side');ys=int((bs[3]-z)/(bs[3]-bs[2])*len(S))
        if not 0<=ys<len(S): continue
        s=S[ys]
        for h in F[y]:
            for k in {(p,q) for p,q,_ in h}:
                a=[u for p,q,u in h if (p,q)==k];c=[u for p,q,u in s if (p,q)==k]
                if len(a)!=len(c): continue # not clear which is which
                for x,yb in zip(a,c): o.append((x,yb,z,.35 if hair&set(k) else 1.,k[0]*100+k[1]))
    return np.array(o) if o else np.zeros((0,5))
def bend(f,lo,hi,P,say=None,NX=15,NZ=31,cap=.3):
    """the shape f, moved to and fro so that its front goes through the places P. Its outline from the front and its profile stay"""
    import sdf as S
    w,z0,z1=float(max(-lo[0],hi[0])),float(lo[2]),float(hi[2]);P=P[(P[:,0]<w*.985)&(P[:,2]>z0)&(P[:,2]<z1)]
    if len(P)<25: return None
    def front(x,z):
        o=np.stack([x,np.full(len(x),float(lo[1])-.2),z],1).astype(np.float32);C,ok=S.cast(f,o,np.tile(np.float32([0,1,0]),(len(x),1)));return C[:,1],ok
    Y=np.zeros(len(P));n_=np.zeros(len(P))
    for sd in(1,-1): y,ok=front(P[:,0]*sd,P[:,2]);Y+=np.where(ok,y,0);n_+=ok
    k=n_>0;P=P[k];D=P[:,1]-Y[k]/n_[k];W=P[:,3].copy()
    k=np.abs(D)<cap*1.5;P,D,W=P[k],D[k],W[k]
    if len(P)<25: return None
    for q in np.unique(P[:,4]): i=P[:,4]==q;W[i]*=min(1.,30./i.sum()) # a long border counts no more than a short one
    za=np.linspace(z0,z1,40);X=np.r_[P[:,0],np.zeros(40)];Z=np.r_[P[:,2],za];D_=np.r_[D,np.zeros(40)];W_=np.r_[W,np.full(40,3.)] # the profile is right already
    def cell(x,z):
        a=np.clip((np.sqrt(np.square(x)+.0016)-.04)/w*(NX-1),0,NX-1.001);b=np.clip((z-z0)/(z1-z0)*(NZ-1),0,NZ-1.001);i,j=a.astype(int),b.astype(int);return i,j,a-i,b-j
    i,j,u,v=cell(X,Z);n=len(X);B=np.zeros((n,NX*NZ));r=np.arange(n)
    for di,dj,c in((0,0,(1-u)*(1-v)),(1,0,u*(1-v)),(0,1,(1-u)*v),(1,1,u*v)): B[r,(j+dj)*NX+i+di]+=c
    R=[];hx,hz=w/(NX-1),(z1-z0)/(NZ-1);id_=lambda i,j:j*NX+i
    for j in range(NZ):
        for i in range(NX):
            if 0<i<NX-1: e=np.zeros(NX*NZ);e[[id_(i-1,j),id_(i,j),id_(i+1,j)]]=1,-2,1;R.append(e*(.02/hx)**2*8)
            if 0<j<NZ-1: e=np.zeros(NX*NZ);e[[id_(i,j-1),id_(i,j),id_(i,j+1)]]=1,-2,1;R.append(e*(.02/hz)**2*8)
            if j<NZ-1: e=np.zeros(NX*NZ);e[[id_(i,j),id_(i,j+1)]]=1,-1;R.append(e*.25)
            if i<NX-1: e=np.zeros(NX*NZ);e[[id_(i,j),id_(i+1,j)]]=1,-1;R.append(e*.08)
    R=np.array(R);wt=np.sqrt(W_);
    for _ in range(8): # places far from what the others say count less and less
        g=np.linalg.lstsq(np.r_[B*wt[:,None],R],np.r_[D_*wt,np.zeros(len(R))],rcond=None)[0];e=np.abs(B@g-D_);wt=np.sqrt(W_/(1+(e/.03)**2))
    G=np.clip(g,-cap,cap).reshape(NZ,NX);gz,gx=np.gradient(G,hz,hx);sl=np.sqrt(1+(gx**2+gz**2))
    yb=float(hi[1]);ya=float(lo[1]);ym=ya+(yb-ya)*.42 # in front all of it, at the back nothing
    if say: k=np.arange(n)<len(P);say(f'face bent to {len(P)} places: they lay {np.median(np.abs(D)):.3f} off, now {np.median(e[k]):.3f}')
    def pick(A_,i,j,u,v): return (A_[j,i]*(1-u)+A_[j,i+1]*u)*(1-v)+(A_[j+1,i]*(1-u)+A_[j+1,i+1]*u)*v
    def h(p):
        c=cell(p[:,0],p[:,2]);d=pick(G,*c);t=np.clip((yb-p[:,1])/(yb-ym),0,1);t=t*t*(3-2*t);q=np.array(p,np.float32);q[:,1]=p[:,1]-d*t
        return (f(q)/pick(sl,*c)).astype(np.float32)
    def shift(p): t=np.clip((yb-p[:,1])/(yb-ym),0,1);return pick(G,*cell(p[:,0],p[:,2]))*t*t*(3-2*t)
    h.shift=shift
    return h,lo-np.float32([0,cap*.5,0]),hi
def _shift(M,r,ax):
    o=np.zeros_like(M);n=M.shape[ax]
    a=[slice(None)]*2;b=[slice(None)]*2
    if r>0: a[ax]=slice(r,None);b[ax]=slice(None,n-r)
    else: a[ax]=slice(None,n+r);b[ax]=slice(-r,None)
    o[tuple(a)]=M[tuple(b)];return o
def _grow(M,r,shrink=False):
    M=~M if shrink else M
    for ax in(0,1):
        o=M.copy();k=1;done=0
        while done<r: s=min(k,r-done);o=o|_shift(o,s,ax)|_shift(o,-s,ax);done+=s;k*=2
        M=o
    return ~M if shrink else M
def core(I,q,thin=.035,signed=False):
    """how wide the main body of a thing is at every height, without the loose locks round it: up -> (distance from its middle, half its width)"""
    import pmap as PT
    M,v=PT.mask(I,q['part'],(),False,q.get('mend',0.),True);a0,a1,b0,b1=I.box('dressed',v);h,w=M.shape;r=max(1,int(thin/abs(b1-b0)*h));B=_grow(_grow(M,r,True),r)&M
    if B.sum()<.4*M.sum(): B=M
    y=np.flatnonzero(B.any(1));L=np.array([np.flatnonzero(B[i])[0] for i in y],float);R=np.array([np.flatnonzero(B[i])[-1]+1 for i in y],float);yy=np.arange(h);L,R=np.interp(yy,y,L),np.interp(yy,y,R)
    n=max(1,int(.03/abs(b1-b0)*h));k=np.hanning(2*n+3)[1:-1];k/=k.sum();L,R=[np.convolve(np.pad(e,n,mode='edge'),k,'valid') for e in(L,R)]
    c=a0+(L+R)/2*(a1-a0)/w;H=np.maximum((R-L)/2*abs(a1-a0)/w,.004);z=b1-(yy+.5)*(b1-b0)/h
    return lambda u,up:((lambda e:e if signed else np.abs(e))(u-np.interp(up,z[::-1],c[::-1])),np.interp(up,z[::-1],H[::-1]))
def heading(I,front,along,top=False):
    """where a limb goes in the front picture, told by what sits above and below it (sleeve, hand): a short stub of an arm is wider than it is long, and its own shape says nothing"""
    import pmap as PT
    it,_,sf=front.partition('.');C=[]
    for a in [it]+list(along or []):
        it_=a
        try: M,v=PT.mask(I,f'{a}.{sf}',(),False,0.,True)
        except ValueError: continue
        if not M.any(): continue
        a0,a1,b0,b1=I.box('dressed',v);h,w=M.shape;y,x=np.nonzero(M);C.append((b1-(y.mean()+.5)*(b1-b0)/h,it_ if top else a0+(x.mean()+.5)*(a1-a0)/w))
    if top: return not C or max(C)[1]==it
    if len(C)<2: return None
    hi,lo=max(C),min(C);d=np.array([lo[1]-hi[1],lo[0]-hi[0]]);l=np.linalg.norm(d);return d/l if l>.03 else None
def near(I,front,along,up):
    """the place just inside the next item above (up) or below an arm in the front picture: across, up. None: there is none"""
    import pmap as PT
    it,_,sf=front.partition('.')
    def pts(a):
        try: M,v=PT.mask(I,f'{a}.{sf}',(),False,0.,True)
        except ValueError: return None
        if M.sum()<50: return None
        a0,a1,b0,b1=I.box('dressed',v);h,w=M.shape;y,x=np.nonzero(M);return np.stack([a0+(x+.5)*(a1-a0)/w,b1-(y+.5)*(b1-b0)/h],1)
    me=pts(it);best=None
    if me is None: return None
    for a in along:
        X=pts(a)
        if X is None or (X[:,1].mean()>me[:,1].mean())!=up: continue
        zz=np.quantile(X[:,1],[.0,.3] if up else [.7,1.]);k=(X[:,1]>=zz[0])&(X[:,1]<=zz[1]);c=X[k].mean(0);d=np.linalg.norm(c-me.mean(0))
        if best is None or d<best[0]: best=(d,c)
    return None if best is None else best[1]
def way(I,part,n=14,to=None):
    """the middle line of a limb in one picture from its upper end down, how wide it is square to that line, and how far it leans from upright (degrees)"""
    import pmap as PT
    M,v=PT.mask(I,part,(),False,0.,True);a0,a1,b0,b1=I.box('dressed',v);h,w=M.shape;y,x=np.nonzero(M);X=np.stack([a0+(x+.5)*(a1-a0)/w,b1-(y+.5)*(b1-b0)/h],1).astype(float);X=X[::max(1,len(X)//30000)]
    c=X.mean(0);s,V=np.linalg.svd(X-c,full_matrices=False)[1:];d=V[0]*(-1 if V[0][1]>0 else 1);d=to if to is not None and (s[0]<1.7*s[1] or abs(float(np.dot(to,d)))<.75 and s[0]<3.2*s[1]) else d;q=np.array([-d[1],d[0]]);t=(X-c)@d;o=(X-c)@q;lo,hi=np.quantile(t,[.003,.997]);g=np.linspace(lo,hi,n+1);C=[];W=[]
    for i in range(n):
        k=(t>=g[i])&(t<=g[i+1]);a,b=(np.quantile(o[k],[.01,.99]) if k.sum()>5 else (np.nan,np.nan));C.append((a+b)/2);W.append((b-a)/2)
    C,W=np.array(C),np.array(W);k=np.isfinite(W);r=np.arange(n);C,W=np.interp(r,r[k],C[k]),np.interp(r,r[k],W[k]);e=max(1,n//5) # at slanting ends the slices are cut short: the width further in goes on
    W[:e]=np.maximum(W[:e],W[e]*.93);W[-e:]=np.maximum(W[-e:],W[-e-1]*.93);C[:e]=C[e]+(C[:e]-C[e])*.3;C[-e:]=C[-e-1]+(C[-e:]-C[-e-1])*.3
    m=(g[:-1]+g[1:])/2;m[0],m[-1]=lo,hi;L=c+m[:,None]*d+C[:,None]*q
    return L,W,float(np.degrees(np.arctan2(abs(d[0]),abs(d[1])))),float(s[0]/max(s[1],1e-9))
def chain(I,items):
    """the whole arm in the side picture (sleeve, forearm, bracer, hand): for every height its middle and half its depth"""
    import pmap as PT
    U=None
    for it in items:
        try: M,v=PT.mask(I,f'{it}.s',(),False,0.,True)
        except ValueError: continue
        U=M.copy() if U is None else U|M
    if U is None: return None
    a0,a1,b0,b1=I.box('dressed','side');h,w=U.shape;o=[]
    for y in range(0,h,2):
        x=np.flatnonzero(U[y])
        if len(x)<4: continue
        r=max(np.split(x,np.flatnonzero(np.diff(x)>3)+1),key=len);o.append((b1-(y+.5)*(b1-b0)/h,a0+(r[0]+r[-1]+1)/2/w*(a1-a0),len(r)/w*abs(a1-a0)/2))
    if len(o)<=8: return None
    o=np.array(o[::-1]);k=o[:,2]>.55*np.median(o[:,2]);return o[k] if k.sum()>8 else o # where it runs out to a point, its middle says nothing
def turned(I,front,side,down=.12,up=0.,say=print):
    """a thing as if made on a lathe, also when it leans (a hat, a bottle, a pipe): its axis is found in the side picture, then it is as wide as in the front picture and as deep as in the side picture at every place ALONG THE AXIS"""
    import pmap as PT
    def pts(part):
        M,v=PT.mask(I,part,(),False,0.,True);a0,a1,b0,b1=I.box('dressed',v);h,w=M.shape;y,x=np.nonzero(M);return np.stack([a0+(x+.5)*(a1-a0)/w,b1-(y+.5)*(b1-b0)/h],1)
    X=pts(side);X=X[::max(1,len(X)//40000)];c=X.mean(0);n=60;best=None
    def cut(th):
        d=np.array([np.sin(th),np.cos(th)]);q=np.array([np.cos(th),-np.sin(th)]);t=(X-c)@d;o=(X-c)@q;lo,hi=np.quantile(t,[.002,.998]);i=np.clip(((t-lo)/(hi-lo)*n).astype(int),0,n-1);A,B,K=np.full(n,np.nan),np.full(n,np.nan),np.bincount(i,minlength=n)
        r=np.argsort(i,kind='stable');s_=np.r_[0,np.cumsum(K)]
        for j in range(n):
            if K[j]>4: A[j],B[j]=np.quantile(o[r[s_[j]:s_[j+1]]],[.01,.99])
        return d,q,lo,hi,A,B,K
    for g in np.radians(np.arange(-40,41,2.)): # the axis is where the middle line is straight and upright, and the ends are square to it
        d,q,lo,hi,A,B,K=cut(g);k=np.isfinite(A)&(K>0);m=(A+B)[k]/2;w=K[k]/K[k].sum();e=np.sqrt((w*(m-(w*m).sum())**2).sum())+.0004*abs(np.degrees(g))
        if best is None or e<best[0]: best=(e,g)
    th=best[1];d,q,lo,hi,A,B,K=cut(th);j=np.arange(n);k=np.isfinite(A);A,B=np.interp(j,j[k],A[k]),np.interp(j,j[k],B[k]);t=lo+(j+.5)/n*(hi-lo);b=np.maximum((B-A)/2,.004);m=(A+B)/2
    Y=pts(front);z=Y[:,1];z0,z1=np.quantile(z,[.002,.998]);i=np.clip(((z-z0)/(z1-z0)*n).astype(int),0,n-1);L,R=np.full(n,np.nan),np.full(n,np.nan)
    for s in range(n):
        r=Y[i==s,0]
        if len(r)>4: L[s],R[s]=np.quantile(r,[.005,.995])
    k=np.isfinite(L);L,R=np.interp(j,j[k],L[k]),np.interp(j,j[k],R[k]);a=np.maximum((R-L)/2,.004);xc=(L+R)/2;sm=lambda v:np.convolve(np.pad(v,2,mode='edge'),[.1,.2,.4,.2,.1],'valid');a,b,m=sm(a),sm(b),sm(m);xm=np.full(n,float(np.median(xc)));say(f'  {front}: leans {np.degrees(th):+.0f} degrees');edge=PT.field(I,dict(part=side,mend=.02))
    a[:3]=np.maximum(a[:3],a[3]);b[:3]=np.maximum(b[:3],b[3])
    if 2*a.max()>1.6*(hi-lo):
        import cloth as CL
        B_=CL.brim(I,front,side,say) or brim_(I,front,side,say)
        if B_: return B_
    fr_=PT.field(I,dict(part=front,mend=.02));brim=2*a.max()>1.6*(hi-lo);down=.01 if brim else down
    def f(p):
        p=np.asarray(p,float);V=np.stack([p[:,1]-c[0],p[:,2]-c[1]],1);u=V@d;aa,bb,mm=np.interp(u,t,a),np.interp(u,t,b),np.interp(u,t,m);x=p[:,0]-np.interp(u,t,xm);y=V@q-mm;w=np.minimum(aa,bb);r=(np.sqrt((x/aa)**2+(y/bb)**2)-1)*w;sl=np.interp(u,t,np.abs(np.gradient(np.minimum(a,b),t)));r=r/np.sqrt(1+np.clip(sl,0,3)**2)
        e_=edge(p[:,1],p[:,2])-(.004 if brim else .02);e_=np.where(u>hi-.03,-1.,e_) if up else e_ # up: it goes on inside what hides its upper end
        if brim: e_=np.maximum(e_,np.where(p[:,1]<c[0],fr_(p[:,0],p[:,2])-.006-np.clip((p[:,1]-c[0]+.12)/.12,0,1)*.2,-1.)) # where the picture shows the face there is no brim before it
        return np.maximum(np.maximum(r,e_),np.maximum(u-hi-up,lo-down-u)).astype(np.float32) # its rim is cut where the side picture cuts it
    g=PT.field(I,dict(part=front,mend=.02));u_=np.linspace(*g.u,36);z_=np.linspace(*g.z,48);y_=np.linspace(X[:,0].min(),X[:,0].max(),36);G=np.stack(np.meshgrid(u_,y_,z_,indexing='ij'),-1);got=(f(G.reshape(-1,3).astype(np.float32)).reshape(G.shape[:3])<0).any(1);want=g(*np.meshgrid(u_,z_,indexing='ij'))<0;iou=(got&want).sum()/max((got|want).sum(),1)
    if iou<.84: say(f'  WRONG: "{front.split(".")[0]}" is no lathe shape: it leans to the side as well (only {iou*100:.0f}% of its front outline fits). A hat: make it two items, the brim `turned` and the crown `round`. Anything else: `round`')
    r=float(np.hypot(b.max()+np.abs(m).max(),max(hi+up,down-lo)))+.05;return f,np.float32([(xm-a).min()-.02,c[0]-r,c[1]-r]),np.float32([(xm+a).max()+.02,c[0]+r,c[1]+r])
def brim_(I,front,side,say=print):
    """the wide brim of a hat: a thin sheet all round. In the side picture its lower edge is the rim and its upper edge the middle; between them it bends"""
    import pmap as PT
    M,v=PT.mask(I,side,(),False,0.,True);a0,a1,b0,b1=I.box('dressed',v);h,w=M.shape;Y=[];Z0=[];Z1=[]
    for x in range(w):
        k=np.flatnonzero(M[:,x])
        if len(k)>2: Y.append(a0+(x+.5)*(a1-a0)/w);Z1.append(b1-k[0]*(b1-b0)/h);Z0.append(b1-(k[-1]+1)*(b1-b0)/h)
    Y,Z0,Z1=map(np.array,(Y,Z0,Z1));i=np.argsort(Y);Y,Z0,Z1=Y[i],Z0[i],Z1[i];n=len(Y)
    if n<60: return None
    y0,y1=Y[0],Y[-1];yc,b=(y0+y1)/2,(y1-y0)/2;e=max(3,n//14);t=float(np.clip(np.median(np.r_[(Z1-Z0)[e//2:e],(Z1-Z0)[-e:-e//2]]),.012,.028))
    if np.median(np.r_[(Z1-Z0)[e//2:e],(Z1-Z0)[-e:-e//2]])>.12*(y1-y0): return None # thick at its rim: that is no sheet
    F,vf=PT.mask(I,front,(),False,0.,True);c0,c1,d0,d1=I.box('dressed',vf);fh,fw=F.shape;c=np.flatnonzero(F.any(0));x0,x1=c0+c[0]*(c1-c0)/fw,c0+(c[-1]+1)*(c1-c0)/fw;xc,a=(x0+x1)/2,(x1-x0)/2
    O=I.parts['parts'];it=side.split('.')[0];up=np.zeros(n,bool) # columns where something stands on it: there its middle is not seen
    k=int(.012/abs(b1-b0)*h)+1;L=np.load(f"{I.d}/map/side{O[side]['map'] if side in O else 1}.npy");me=np.unique(L[M])
    for j,(y,z) in enumerate(zip(Y,Z1)):
        r=int((b1-z)/(b1-b0)*h);q=int((y-a0)/(a1-a0)*w);col=L[max(r-3*k,0):max(r-1,0),min(max(q,0),w-1)];up[j]=(col>0).mean()>.5 if len(col) else False
    m=max(2,n//40);sm=lambda q:np.convolve(np.pad([np.median(q[max(0,i-m):i+m+1]) for i in range(n)],2*m,mode='edge'),np.ones(4*m+1)/(4*m+1),'valid')
    ok=np.flatnonzero(~up);top=np.interp(Y,Y[ok],Z1[ok]) if len(ok)>8 else Z1;E=sm(Z0)+t/2;G=sm(top)-t/2
    def fair(v,sg,wt): # a rim is one smooth curve: where hair or a brow covers it, the free places on both sides say how it runs
        q=(Y-yc)/b;w=wt.copy()
        for _ in range(12): c_=np.polyfit(q,v,3,w=w);d_=(v-np.polyval(c_,q))*sg;w=wt/(1+(d_/.012)**2)*np.where(d_>-.006,1.,.6)
        return np.polyval(c_,q)
    q_=np.clip((Y-yc)/b,-1,1);xs=a*np.sqrt(1-q_**2);col=lambda x:np.clip(((x-c0)/(c1-c0)*fw).astype(int),0,fw-1);lowf=np.array([d1-(np.flatnonzero(F[:,c_])[-1]+1)*(d1-d0)/fh if F[:,c_].any() else np.nan for c_ in range(fw)]);fz=np.nanmax([lowf[col(xc+xs*.97)],lowf[col(xc-xs*.97)]],0)+t/2 # the front half of the rim is seen in the front picture too: nowhere lower than there, else it hides the eyes
    fz=np.where(np.isfinite(fz)&(q_<.1),fz,-9.);E=np.maximum(E,fz)
    E=fair(E,-1.,np.ones(n));E=np.maximum(E,np.where(fz>-5,np.polyval(np.polyfit(q_[fz>-5],fz[fz>-5],4),q_) if (fz>-5).sum()>30 else E,-9.)-.004);G=np.maximum(fair(G,1.,np.where(up,.05,1.)),E)
    say(f'  {front}: a brim, a sheet {t:.3f} thick, {2*a:.2f} wide and {2*b:.2f} deep');R=t/2*.9
    def mid(x,y):
        g,e_=np.interp(y,Y,G),np.interp(y,Y,E);xe=a*np.sqrt(np.clip(1-((y-yc)/b)**2,.0004,1));return g+(e_-g)*np.clip(np.abs(x-xc)/xe,0,1.3)**1.5
    def f(p):
        p=np.asarray(p,np.float32);x,y=p[:,0],p[:,1];q=.008;hx=(mid(x+q,y)-mid(x-q,y))/(2*q);hy=(mid(x,y+q)-mid(x,y-q))/(2*q);B=np.abs(p[:,2]-mid(x,y))/np.sqrt(1+np.minimum(hx**2+hy**2,9))-t/2+R;r=np.hypot((x-xc)/a,(y-yc)/b);A=(r-1)*min(a,b)+R
        return ((np.minimum(np.maximum(A,B),0)+np.hypot(np.maximum(A,0),np.maximum(B,0))-R)*.8).astype(np.float32)
    return f,np.float32([x0-.02,y0-.02,min(E.min(),G.min())-.06]),np.float32([x1+.02,y1+.02,max(E.max(),G.max())+.06])
def hang(I,front,side,thick=.02,flip=False,board=False):
    """cloth that hangs free: a thin curved sheet. Its outline from the front (or back) picture; the side picture tells how far it goes round the body at every height"""
    import pmap as PT
    F=PT.field(I,dict(part=front,mend=.02));back=F.view=='back';sg=-1. if flip else 1.;h_=max(thick/2,.003);r=h_*.9
    def rows(part):
        M,v=PT.mask(I,part,(),False,.02,True);a0,a1,b0,b1=I.box('dressed',v);h,w=M.shape;Z=[];Q=[]
        for y in range(0,h,3):
            x=np.flatnonzero(M[y])
            if len(x)>2: q=a0+np.array([x[0],x[-1]+1])*(a1-a0)/w;Z.append(b1-(y+.5)*(b1-b0)/h);Q.append(sorted(q))
        Z,Q=np.array(Z)[::-1],np.array(Q)[::-1];n=max(2,int(.05/abs(Z[1]-Z[0])));sm=lambda q:np.convolve(np.pad([np.median(q[max(0,i-n):i+n+1]) for i in range(len(q))],n,mode='edge'),np.ones(2*n+1)/(2*n+1),'valid')
        return Z,sm(Q[:,0]),sm(Q[:,1])
    Zf,U0,U1=rows(front)
    try: Zs,Y0,Y1=rows(side)
    except (ValueError,IndexError): raise ValueError(f'"{front.split(".")[0]}" is hanging cloth (hang), but the side picture does not show it. Use: raised .02 on X')
    near=np.where(U0*U1<0,0.,np.minimum(np.abs(U0),np.abs(U1)));far=np.maximum(np.abs(U0),np.abs(U1))
    def mid(u,z): # the middle of the sheet: in front near the middle of the body, further round the more it goes to the side
        m0,m1=np.interp(z,Zf,near),np.interp(z,Zf,far);y0,y1=np.interp(z,Zs,Y0)+h_,np.interp(z,Zs,Y1)-h_;y1=np.maximum(y1,y0);t=np.clip((np.abs(u)-m0)/np.maximum(m1-m0,.02),0,1.15);return y1-(y1-y0)*t**1.7 if back else y0+(y1-y0)*t**1.7
    if board: # stiff: it stands at the angle at which it is as wide as in the front picture and as deep as in the side picture, its outer side a little bulged
        c0=float(np.median((U0+U1)/2));o_=1. if c0>=0 else -1.;W_=U1-U0;H0=h_
        X_,Y_=[],[]
        for z in np.linspace(max(Zf[0],Zs[0]),min(Zf[-1],Zs[-1]),60):
            u_=[np.interp(z,Zf,U0),np.interp(z,Zf,U1)][::int(o_)]
            for u,y in zip(u_,([np.interp(z,Zs,Y1)-h_,np.interp(z,Zs,Y0)+h_] if back else [np.interp(z,Zs,Y0)+h_,np.interp(z,Zs,Y1)-h_])): X_.append((u,z));Y_.append(y)
        X_,Y_=np.array(X_),np.array(Y_);cu,cz=X_.mean(0);su=max(np.ptp(X_[:,0])/2,.02);B_=lambda u,z:np.stack([np.ones_like(u),(u-cu)/su,z-cz,((u-cu)/su)**2,(u-cu)/su*(z-cz)],-1);w=np.ones(len(Y_))
        for _ in range(15): k_=np.linalg.solve((B_(*X_.T)*w[:,None]).T@B_(*X_.T)+np.diag([0,0,.5,2.,2.])*len(Y_)*.02,(B_(*X_.T)*w[:,None]).T@Y_);r_=np.abs(Y_-B_(*X_.T)@k_);w=1/(1+(r_/(np.median(r_)*2+.004))**2)
        bu=.05*su*(-1 if not back else 1);mid=lambda u,z:B_(np.clip(u,cu-1.1*su,cu+1.1*su),z)@k_+bu*(1-np.clip((u-cu)/su,-1,1)**2)
    def f(p):
        p=np.asarray(p,np.float32);u,z=p[:,0]*sg,p[:,2];e=.006;c=mid(u,z);gu=(mid(u+e,z)-mid(u-e,z))/(2*e);gz=(mid(u,z+e)-mid(u,z-e))/(2*e);b=np.abs(p[:,1]-c)/np.sqrt(1+np.minimum(gu**2+gz**2,16))-h_+r;a=F(u,z)+r
        if board: b=b+h_*.75*np.clip(1+(a-r)/np.clip(np.interp(z,Zf,W_)*.4,.008,.05),0,1) # thin at its edge
        return ((np.minimum(np.maximum(a,b),0)+np.hypot(np.maximum(a,0),np.maximum(b,0))-r)*.8).astype(np.float32)
    u=sorted([F.u[0]*sg,F.u[1]*sg]);return f,np.float32([u[0]-.02,Y0.min()-.05,F.z[0]-.02]),np.float32([u[1]+.02,Y1.max()+.05,F.z[1]+.02])
def cutout(I,front,side,rim=.4,flip=False,into=None):
    import pmap as PT
    F0=PT.field(I,dict(part=front,mend=.03));F=F0;u_=0.
    if into: # it goes on up behind what stands on it (the head), never wider than that
        H=PT.field(I,dict(part=into,mend=.03));u_=.1
        def F(u,z): return np.minimum(F0(u,z),np.maximum(np.minimum.reduce([F0(u,z-k) for k in(.02,.04,.06,.08,.1)])+.01,H(u,z)+.035))
        F.u,F.z=F0.u,F0.z
    sg=-1. if flip else 1.
    try: M,v=PT.mask(I,side,(),False,.03,True)
    except ValueError: raise ValueError(f'"{front}" is a cutout, but the side picture does not show how thick it is')
    a0,a1,b0,b1=I.box('dressed',v);h,w=M.shape;Z=[];Y=[]
    for y in range(0,h,3):
        x=np.flatnonzero(M[y])
        if len(x)>3: q=sorted([a0+x[0]*(a1-a0)/w,a0+(x[-1]+1)*(a1-a0)/w]);Z.append(b1-(y+.5)*(b1-b0)/h);Y.append(q)
    Z,Y=np.array(Z)[::-1],np.array(Y)[::-1];t=np.median(Y[:,1]-Y[:,0]);k=np.abs(Y[:,1]-Y[:,0]-t)<.25*t
    for _ in range(4): # both faces are flat: straight lines, whatever hangs before them
        c0,c1=(np.polyfit(Z[k],Y[k,i],1) if k.sum()>5 and np.ptp(Z[k])>.1 else [0.,float(np.median(Y[k,i]))] for i in(0,1));e=np.maximum(np.abs(Y[:,0]-np.polyval(c0,Z)),np.abs(Y[:,1]-np.polyval(c1,Z)));k2=e<max(.012,1.5*np.median(e[k]))
        if k2.sum()<8: break
        k=k2
    zm=float(np.median(Z[k]));sl=float(np.clip((c0[0]+c1[0])/2,-.12,.12)) # a sheet stands nearly upright and is equally thick all over
    y0_,y1_=np.polyval(c0,zm),np.polyval(c1,zm);lo,hi=y0_+sl*(Z-zm),y1_+sl*(Z-zm);r=float(np.clip(rim*t/2,.004,.05))
    def f(p):
        p=np.asarray(p,np.float32);a=F(p[:,0]*sg,p[:,2])+r;l,u=np.interp(p[:,2],Z,lo),np.interp(p[:,2],Z,hi);b=np.abs(p[:,1]-(l+u)/2)-(u-l)/2+r
        return (np.minimum(np.maximum(a,b),0)+np.hypot(np.maximum(a,0),np.maximum(b,0))-r).astype(np.float32)
    u=sorted([F.u[0]*sg,F.u[1]*sg]);return f,np.float32([u[0]-.02,lo.min()-.02,F.z[0]-.02]),np.float32([u[1]+.02,hi.max()+.02,F.z[1]+u_+.02])
def other(I,front,side):
    """a raised arm, a held-out hand: the side picture shows only the figure's left one. Does it show another one than this, at other heights?"""
    import pmap as PT
    if isinstance(side,str) and side.endswith('.s') and not isinstance(front,list) and str(front).split('.')[0]==side[:-2]:
        try: hid=not PT.mask(I,side,mend=.03,under=True)[0].any()
        except ValueError: hid=True # no side picture of it at all
        if hid: return True
    a,b=PT.field(I,dict(part=front,mend=.03)),PT.field(I,dict(part=side,mend=.03))
    if a.u[0]*a.u[1]<0 or a.view=='side': return False
    return min(a.z[1],b.z[1])-max(a.z[0],b.z[0])<.45*(a.z[1]-a.z[0])
def middle(I,z):
    """how far back the middle of the trunk lies at the height of the shoulders below z: there an arm begins that no side picture shows"""
    import pmap as PT
    O=I.parts['parts'];ok={t[1] for t in PT.table(os.path.basename(I.d)) if t[3].split()[0] in('round','solid') and 'away' not in t[3].split()};c=[(p['area'],p['item']) for p in O.values() if p['item'] in ok and p['view']=='front' and p['u'][0]<-.03 and p['u'][1]>.03]
    for _,i in sorted(c,reverse=True):
        s=[a for a,p in O.items() if p['item']==i and p['view']=='side']
        if s:
            f=PT.field(I,dict(part=s,mend=.03));y=np.linspace(min(f.u),max(f.u),160);o=[]
            for z_ in np.linspace(f.z[0]+.45*(f.z[1]-f.z[0]),f.z[1]-.08*(f.z[1]-f.z[0]),15): # an arm covers part of it: from its first to its last dot
                k=np.flatnonzero(f(y,np.full(160,z_))<0)
                if len(k): o.append((y[k[0]]+y[k[-1]])/2)
            if o: return float(np.median(o))
    return 0.
def arm_of(I,part):
    """the arm this hand belongs to: the nearest round piece of the front picture on the same side"""
    import pmap as PT
    O=I.parts['parts'];kd={t[1]:t[3].split() for t in PT.table(os.path.basename(I.d))};f=PT.field(I,dict(part=part,mend=.03));sg=np.sign(sum(f.u));c=np.array([sum(f.u)/2,sum(f.z)/2]);b=None
    for a,p in O.items():
        if p['view']!='front' or p['item']==part.split('.')[0] or kd.get(p['item'],['?'])[0]!='round' or 'away' in kd[p['item']] or p['u'][0]*sg<0 and p['u'][1]*sg<0 or p['area']<600 or p['u'][0]<-.12<.12<p['u'][1]: continue
        g=np.hypot(max(p['u'][0]-c[0],0,c[0]-p['u'][1]),max(p['z'][0]-c[1],0,c[1]-p['z'][1]))
        if g<.25 and (b is None or p['area']>b[1]): b=(a,p['area'])
    if b is None: return None
    A_,w,*_=way(I,b[0]);e=[A_[0],A_[-1]];k=int(np.argmin([np.linalg.norm(q-c) for q in e]));return e[k],float(w[0 if k==0 else -1])
def lone(I,part,flip=False,flat=.8):
    """a thing that only the front picture shows: its outline from there, and as thick as it is wide, round like a cushion"""
    import pmap as PT
    f=PT.field(I,dict(part=part,mend=.03));R=max(min(f.deep,.2),.004,.36*min(abs(f.u[1]-f.u[0]),f.z[1]-f.z[0]));sg=-1. if flip else 1.;y=middle(I,f.z[1]);seen=None;ar=arm_of(I,part) if part.split('.')[0].startswith(('hand','glove','mitt','paw','claw')) else None;box=None
    if ar: # half of it is hidden in the cuff: it runs on to the end of the arm
        c=np.array([sum(f.u)/2,sum(f.z)/2]);a_=ar[0];r=min(max(R,.8*ar[1])*.9,.5*max(abs(f.u[1]-f.u[0]),f.z[1]-f.z[0]));L_=max(np.linalg.norm(a_-c),1e-4);d_=(a_-c)/L_;L_=min(L_,.14);a_=c+d_*L_
        box=np.array([c-r,c+r,a_-r,a_+r]);seen=PT.field(I,dict(all='front'))
    def g(p):
        v=g0(p)
        if ar:
            q=np.stack([p[:,0]*sg-c[0],p[:,2]-c[1]],1);t=np.clip(q@d_,0,L_);w_=np.linalg.norm(q-t[:,None]*d_,axis=1);import sdf as S;v=S.smin(v,(np.hypot(w_,(p[:,1]-y)/flat)-r).astype(np.float32),.02)
            if seen is not None: v=np.maximum(v,seen(p[:,0]*sg,p[:,2])) # what is hidden of it never sticks out where the picture shows something else or nothing
        return v.astype(np.float32)
    def g0(p):
        p=np.asarray(p,np.float32);e=f(p[:,0]*sg,p[:,2]);d=np.clip(-e,0,R);h=np.sqrt(np.maximum(R*R-(R-d)**2,0))*flat;return np.where(e>0,np.hypot(np.maximum(e,0),np.maximum(np.abs(p[:,1]-y)-0,0)),np.maximum(e,(np.abs(p[:,1]-y)-h)*.7)).astype(np.float32)
    u=[f.u[0]*sg,f.u[1]*sg];z=list(f.z);r_=R
    if ar: u+=list(box[:,0]*sg);z+=list(box[:,1]);r_=max(R,r)
    return g,np.float32([min(u)-.02,y-r_-.02,min(z)-.02]),np.float32([max(u)+.02,y+r_+.02,max(z)+.02])
def shoulder(I,item,front):
    """how far back an arm begins: in the middle of the shoulder piece it comes out of, else in the middle of the trunk"""
    import pmap as PT
    O=I.parts['parts'];f=PT.field(I,dict(part=front,mend=.03));zt=f.z[1];x=sum(f.u)/2;c=[];no={t[1] for t in PT.table(os.path.basename(I.d)) if t[3].split()[0] in('mass','strands','locks','hang','ribbon','rod','hand','paint')} # hair and ribbons beside the shoulder are no shoulder
    for a,p in O.items():
        if p['view']=='front' and p['item']!=item and p['item'] not in no and p['u'][0]*p['u'][1]>0 and p['u'][0]*x>0 and p['z'][0]-.03<zt<p['z'][1]+.03 and p['u'][0]-.03<x<p['u'][1]+.03:
            s=[q for q in O.values() if q['item']==p['item'] and q['view']=='side' and min(q['z'][1],p['z'][1])-max(q['z'][0],p['z'][0])>.5*(p['z'][1]-p['z'][0])]
            if s: q=max(s,key=lambda q:q['area']);c.append((p['area'],sum(q['u'])/2))
    if not c: # the upper end of the arm itself in the side picture
        s=[k for k,q in O.items() if q['item']==item and q['view']=='side' and q['z'][1]>zt-.12]
        if s:
            try: return float(way(I,max(s,key=lambda k:O[k]['area']))[0][0,0])
            except ValueError: pass
    return max(c)[1] if c else middle(I,zt)
def droop(I,front,side,r=.055):
    """a wide sleeve on an arm that is held out: the cloth hangs straight down from the line between shoulder and hand. Its outline is the one of the front picture; how far forward it is changes along the arm, not with the height"""
    import pmap as PT
    f=PT.field(I,dict(part=front,mend=.03));O=I.parts['parts'];sg=1. if sum(f.u)>0 else -1.;U=np.array([f.u[0],f.u[1]])*sg;inn,out=float(U.min()),float(U.max());it=front.split('.')[0]
    ys=shoulder(I,it,front);hs=[t[1] for t in PT.table(os.path.basename(I.d)) if t[3].split()[0]=='hand' or t[3].split()[:2]==['human','hand']];yh=None
    for q in sorted((q for q in O.values() if q['item'] in hs and q['view']=='front' and sum(q['u'])*sg>0),key=lambda q:-q['area']):
        c=[p for p in O.values() if p['item']==q['item'] and p['view']=='side' and abs(sum(p['z'])-sum(q['z']))<.14 and p['area']>.2*q['area']]
        if c: yh=sum(max(c,key=lambda p:p['area'])['u'])/2;break
    s=O[side]['u'];yf=min(s) # the front end of the cloth in the side picture
    yh=yf+r if yh is None else max(yh,yf+.3*r) if yh<yf else yh
    def g(p):
        p=np.asarray(p,np.float32);e=f(p[:,0],p[:,2]);t=np.clip((p[:,0]*sg-inn)/max(out-inn,1e-4),0,1);y=ys+(yh-ys)*t;R=r*(1+.5*t);d=np.clip(-e,0,R);h=np.sqrt(np.maximum(R*R-(R-d)**2,0));k=1/np.sqrt(1+((yh-ys)/max(out-inn,1e-4))**2) # square to the slanting sheet
        return np.where(e>0,np.hypot(np.maximum(e,0),np.abs(p[:,1]-y)*k),np.maximum(e,(np.abs(p[:,1]-y)*k-h)*.8)).astype(np.float32)
    m=1.6*r+.03;return g,np.float32([min(f.u)-.02,min(ys,yh)-m*1.6,f.z[0]-.02]),np.float32([max(f.u)+.02,max(ys,yh)+m*1.6,f.z[1]+.02])
def limb(I,front,side,up=.0,down=.0,flip=False,along=None,into=None,under=None):
    """an arm or a leg that leans: built along its own middle line, round, as wide as the front picture shows it and as deep as the side picture shows it"""
    A_,wf,*_=way(I,front,to=heading(I,front,along));B_,ws,*_=way(I,side);alone=other(I,front,side);own=not isinstance(side,str)
    if own: # this spot surely belongs to this arm: it counts unless only a sliver of the arm is seen
        a_,b_=(__import__("pmap").field(I,dict(part=q,mend=.03)) for q in(front,side));alone=b_.z[1]-b_.z[0]<.4*(a_.z[1]-a_.z[0])
    if alone: B_=np.full_like(B_,shoulder(I,side[0].split('.')[0],front) if own else middle(I,A_[:,1].max()));ws=wf.copy()
    sg=-1. if flip else 1.;P=np.stack([A_[:,0]*sg,np.interp(np.linspace(0,1,len(A_)),np.linspace(0,1,len(B_)),B_[:,0]),A_[:,1]],1)
    Q=chain(I,[side.split('.')[0]]+list(along)) if along and not alone and not own else None
    if own and not alone: # the side picture shows the left and the right arm at different places: only its own part counts, and from the shoulder down to it the arm runs straight
        z_=np.array(B_[::-1,1]);y_=np.array(B_[::-1,0]);w_=ws[::-1];zt=A_[:,1].max()
        if zt-z_[-1]>.06: z_=np.r_[z_,zt];y_=np.r_[y_,shoulder(I,side[0].split('.')[0],front)];w_=np.r_[w_,w_[-1]]
        import pmap as PT
        O=I.parts['parts'];hs=[t[1] for t in PT.table(os.path.basename(I.d)) if t[3].split()[0]=='hand'];e_=A_[-1]
        for h in hs: # and it ends at its hand
            f_=[q for q in O.values() if q['item']==h and q['view']=='front' and abs(sum(q['u'])/2-e_[0])<.13 and q['z'][0]-.05<e_[1]<q['z'][1]+.13];s_=[q for q in O.values() if q['item']==h and q['view']=='side' and f_ and abs(sum(q['z'])-sum(f_[0]['z']))<.12]
            if s_: hy,hz=sum(s_[0]['u'])/2,s_[0]['z'][1]-.02;m_=len(z_)//2;k_=z_>hz+.02;z_,y_,w_=(np.r_[hz,z_[k_][m_:]],np.r_[hy,y_[k_][m_:]],np.r_[w_[0],w_[k_][m_:]]) if k_.sum()>m_ else (np.r_[hz,zt],np.r_[hy,y_[-1]],w_[[0,-1]])
        P[:,1]=np.interp(A_[:,1],z_,y_);ws=np.clip(np.interp(A_[:,1],z_,w_),wf*.8,wf*1.2)
    if Q is not None: # armour hides much of an arm from the side: where it runs is read off everything that sits on it, at the same height
        P[:,1]=np.interp(A_[:,1],Q[:,0],Q[:,1]);an=np.arctan2(np.abs(np.gradient(P[:,1])),np.maximum(np.abs(np.gradient(A_[:,1])),1e-4));ws=np.clip(np.interp(A_[:,1],Q[:,0],Q[:,2])*np.cos(np.minimum(an,.9)),wf*.8,wf*1.25);ws=np.convolve(np.pad(ws,2,mode='edge'),[.1,.2,.4,.2,.1],'valid')
    to_=None
    if not own and Q is None: # only one hand can be seen (a shield hides the other): the arm that has it still ends at it
        import pmap as PT
        O=I.parts['parts'];e_=A_[-1]
        for h in [t[1] for t in PT.table(os.path.basename(I.d)) if t[0]==1 and t[3].split()[0]=='hand' or t[3].split()[:2]==['human','hand']]:
            f_=[q for q in O.values() if q['item']==h and q['view']=='front' and max(q['u'][0]-e_[0],e_[0]-q['u'][1])<.08 and q['z'][0]-.06<e_[1]<q['z'][1]+.13]
            s_=[q for q in O.values() if q['item']==h and q['view']=='side' and f_ and abs(sum(q['z'])-sum(f_[0]['z']))<.14 and q['area']>.2*f_[0]['area']]
            if s_:
                hy=sum(max(s_,key=lambda q:q['area'])['u'])/2
                if abs(hy-P[-1,1])>.07: t_=np.r_[0,np.cumsum(np.linalg.norm(np.diff(A_,axis=0),axis=1))];t_/=t_[-1];P[:,1]=P[0,1]*(1-t_)+hy*t_;ws=np.clip(ws,wf*.85,wf*1.15);to_=np.array([sum(f_[0]['u'])/2*sg,hy,sum(f_[0]['z'])/2])
                break
    import pmap as PT
    T_={t[1]:t[3].split() for t in PT.table(os.path.basename(I.d)) if t[0]==1};nm_=list(T_);L_=np.load(f'{I.d}/map/front1.npy') if front.split('.')[1:] and front.split('.')[1][0]=='f' else None
    if L_ is not None and not os.path.basename(I.d.rstrip('/')).endswith('_head'): # where a shield hides the arm in front, the arm runs behind the shield
        b_=I.box('dressed','front');hi_=np.full(len(P),np.nan)
        for i in range(len(P)):
            r_,c_=int((b_[3]-P[i,2])/(b_[3]-b_[2])*L_.shape[0]),int((P[i,0]*sg-b_[0])/(b_[1]-b_[0])*L_.shape[1]);h_=nm_[L_[r_,c_]-1] if 0<=r_<L_.shape[0] and 0<=c_<L_.shape[1] and L_[r_,c_]>0 else None
            if h_ and h_!=front.split('.')[0] and T_[h_][0] in('solid','plate','board','balloon','disc','pot'):
                s_=[q for q in I.parts['parts'].values() if q['item']==h_ and q['view']=='side'];f_=[q for q in I.parts['parts'].values() if q['item']==h_ and q['view']=='front']
                if s_ and max(q['u'][1]-q['u'][0] for q in f_)>3.2*float(np.median(wf)): q=max(s_,key=lambda q:q['area']);hi_[i]=max(q['u'])-.4*float(np.median(wf))
        k_=np.isfinite(hi_)
        if k_.sum()>1: P[k_,1]=np.maximum(P[k_,1],hi_[k_])
    for ax in(1,1): P[:,ax]=np.convolve(np.pad(P[:,ax],1,mode='edge'),[.25,.5,.25],'valid')
    a=(P[0]-P[2]);b=(P[-1]-P[-3]);a/=np.linalg.norm(a);b/=np.linalg.norm(b);e=.94;P0=P[0]+a*up
    if along is not None and not alone and heading(I,front,along,True): P0=P0*[1,1,1]-np.array([np.sign(P0[0])*wf[0]*.5,0,wf[0]*.15]);e=.7 # the shoulder end goes into the body
    P1=P[-1]+b*down
    n1=.94
    if to_ is not None: d_=to_-P[-1];l_=np.linalg.norm(d_);P1=P[-1]+d_*min(1.,max(down,.05)/max(l_,1e-6));n1=.75 # into the fist, not past it
    for it in under or []: # a cuff at its lower end: it runs on beneath the whole of it, else the cuff hangs on nothing and tears
        import pmap as PT
        try: M,v=PT.mask(I,f'{it}.f',(),False,0.,True)
        except ValueError: continue
        a0,a1,b0,b1=I.box('dressed',v);h,w=M.shape;y,x=np.nonzero(M);X=np.stack([(a0+(x+.5)*(a1-a0)/w)*sg,b1-(y+.5)*(b1-b0)/h],1);e_=P[-1][[0,2]];X=X[X[:,0]*e_[0]>0]
        d2=np.array([b[0],b[2]]);l_=np.linalg.norm(d2);d2=d2/max(l_,1e-6);t=(X-e_)@d2;o_=np.abs((X-e_)@np.array([-d2[1],d2[0]]));k=o_<1.6*wf[-1]
        if k.sum()<60: continue
        L_=float(np.quantile(t[k],.97))
        if .01<L_-.012<.35 and float(np.quantile(t[k],.5))>-.02: P1=P[-1]+b/max(l_,.5)*(L_-.012);n1=float(np.clip((np.quantile(o_[k&(t>L_*.5)],.97)-.02)/wf[-1],.94,1.25))
    if into: # it runs on into the hand below it and into the sleeve above it, whatever gap the map leaves there
        for up_ in(False,True):
            c=near(I,front,into,up_)
            if c is None: continue
            e_=P[0] if up_ else P[-1];y_=np.interp(c[1],Q[:,0],Q[:,1]) if Q is not None else e_[1];c=np.array([c[0]*sg,y_,c[1]]);d_=c-e_;l_=np.linalg.norm(d_)
            if .01<l_<.2 and (d_[2]>0)==up_:
                if up_ and e==.94: # up into the middle of the sleeve, as deep as the side picture shows the sleeve there, else skin comes out through its front
                    import pmap as PT
                    for it in into:
                        try: M,v=PT.mask(I,f'{it}.s',(),False,0.,True)
                        except ValueError: continue
                        a0,a1,b0,b1=I.box('dressed',v);h,w=M.shape;r_=int((b1-c[2])/(b1-b0)*h);x_=np.flatnonzero(M[max(r_-3,0):r_+4].any(0)) if 0<=r_<h else []
                        if len(x_)>6: ym=a0+(x_.mean()+.5)*(a1-a0)/w;c[1]=c[1]+np.clip(ym-c[1],-1.2*ws[0],1.2*ws[0]);wf=wf.copy();ws=ws.copy();break
                    P0=c;e=.8
                elif up_: pass
                else: P1=c;n1=.8
    P=np.r_[[P0],P,[P1]];wf=np.r_[wf[0]*e,wf,wf[-1]*n1];ws=np.r_[ws[0]*e,ws,ws[-1]*n1]
    D=np.diff(P,axis=0);l=np.linalg.norm(D,axis=1);N=len(l)
    def f(p):
        p=np.asarray(p,float);best=np.full(len(p),9.);bi=np.zeros(len(p),int);bt=np.zeros(len(p))
        for i in range(N): t=np.clip((p-P[i])@D[i]/l[i]**2,0,1);e=np.linalg.norm(p-P[i]-t[:,None]*D[i],axis=1);k=e<best;best[k]=e[k];bi[k]=i;bt[k]=t[k]
        s=bi+bt;C=np.stack([np.interp(s,np.arange(N+1),P[:,j]) for j in range(3)],1);T=np.stack([np.interp(s,np.arange(N)+.5,D[:,j]/l) for j in range(3)],1);T/=np.linalg.norm(T,axis=1)[:,None]
        a,b=np.interp(s,np.arange(N+1),wf),np.interp(s,np.arange(N+1),ws);X=np.stack([T[:,2],np.zeros(len(p)),-T[:,0]],1);X/=np.maximum(np.linalg.norm(X,axis=1),1e-6)[:,None];Y=np.cross(T,X);v=p-C;x,y,z=[(v*q).sum(1) for q in(X,Y,T)];m=np.minimum(a,b)
        return ((np.sqrt((x/a)**2+(y/b)**2+(z/(m*.45))**2)-1)*m*.9).astype(np.float32)
    f.top=(P[0],float(l.sum()),float(wf[:3].max()));r=float(max(wf.max(),ws.max()))+.02;return f,np.float32(P.min(0)-r),np.float32(P.max(0)+r)
