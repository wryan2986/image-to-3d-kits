"""balloons: every spot of the item on the map becomes one smooth inflated body: a ball, a (bent) sausage, or a ring that lies round a waist or a knee.
Also good for soft sausage limbs, clouds, marshmallows, bubble letters, beads as big as a hand."""
import numpy as np
import sdf as S, rods as RO
A=RO.A
def pill(c,rx,ry,h):
    """a cushion that lies flat: an ellipse seen from above, with a round rim. h: half its height"""
    c=A(c);e=max(min(rx,ry)-h,.002);k=A([max(rx-h,.002),max(ry-h,.002)])
    def f(p):
        q=np.asarray(p,np.float32)-c;u=q[:,:2]/k;l=np.linalg.norm(u,axis=1);g=np.linalg.norm(u/k,axis=1);d=np.where(l<1e-4,-e,l*(l-1)/np.maximum(g,1e-6));return (np.hypot(np.maximum(d,0),q[:,2])-h).astype(np.float32)
    r=A([rx,ry,h])+.004;return f,c-r,c+r
def soft_(a,n):
    for ax in(0,1):
        p=np.pad(a,[(n+1,n) if k==ax else (0,0) for k in(0,1)],mode='edge').cumsum(ax);a=(np.take(p,range(2*n+1,p.shape[ax]),ax)-np.take(p,range(0,p.shape[ax]-2*n-1),ax))/(2*n+1)
    return a
def full_(b):
    """how much of its own convex outline a yes/no picture fills"""
    y,x=np.nonzero(b);Q=np.stack([x,y],1).astype(float);h=np.asarray(hull_(Q[::max(1,len(Q)//3000)]),float).reshape(-1,2)
    if len(h)<3: return 1.
    a=abs(np.sum(h[:,0]*np.roll(h[:,1],-1)-h[:,1]*np.roll(h[:,0],-1)))/2+np.linalg.norm(np.diff(h,axis=0),axis=1).sum()/2;return b.sum()/max(a,1.)
def crease(K,b,want,sure=True):
    """touching balloons of one item: cut along every dark line, then two neighbours become one again unless most of the border between them is dark"""
    import pmap as PT
    w=b.astype(np.float32);r=float(RO.edt(~np.pad(b,1)).max());c=np.zeros(b.shape,np.float32);k0=np.where(b,soft_(K*w,1)/np.maximum(soft_(w,1),1e-3),0)
    for n in(max(2,int(r*.1)),max(3,int(r*.2))): # a crease is darker than what lies on BOTH sides of it; a shade is not
        for a,d in((0,n),(n,0),(int(n*.7)+1,int(n*.7)+1),(int(n*.7)+1,-int(n*.7)-1)):
            p,q=np.roll(k0,(a,d),(0,1)),np.roll(k0,(-a,-d),(0,1));ok=b&np.roll(b,(a,d),(0,1))&np.roll(b,(-a,-d),(0,1));c=np.where(ok,np.maximum(c,(np.minimum(p,q)-k0)/np.maximum(np.minimum(p,q),.06)),c)
    c=np.where(b,c,0);t=.07;D=RO.edt(np.pad(~(b&~(c>t)),1,constant_values=True))[1:-1,1:-1];S=[s_ for s_ in RO.blobs(D>max(.09*r,1.)) if s_.sum()>.002*b.sum()]
    if len(S)<2: return [b]
    L=np.zeros(b.shape,np.int32)
    for i,s_ in enumerate(S[:40],1): L[s_]=i
    L=PT.nearest_label(L,b,600);cm=np.max([np.roll(c,s_,(0,1)) for s_ in((0,0),(0,1),(1,0),(0,-1),(-1,0),(0,2),(2,0),(0,-2),(-2,0))],0)
    while True:
        E={}
        for ax in(0,1):
            a,d=(L[:-1],L[1:]) if ax==0 else (L[:,:-1],L[:,1:]);m=(a!=d)&(a>0)&(d>0);v=(cm[:-1] if ax==0 else cm[:,:-1])[m]
            for x,y,z in zip(np.minimum(a,d)[m],np.maximum(a,d)[m],v): E.setdefault((int(x),int(y)),[]).append(z)
        if not E: break
        N=np.bincount(L.ravel());e={k:(np.mean(np.array(v)>t) if len(v)>3 else 1.)-(.6 if min(N[k[0]],N[k[1]])<.02*b.sum() else 0.) for k,v in E.items()};k=min(e,key=e.get)
        left=len(np.unique(L[L>0]))
        if left<=want or not sure and e[k]>=.72 and left<=2*want: break
        L[L==k[1]]=k[0]
    return [L==i for i in np.unique(L) if i>0]
def spots(I,V,it,half='',want=0):
    """the single balloons of an item in one picture, the largest first"""
    k=('balloons',V.v,V.g,it,half,want)
    if k in I.c: return I.c[k]
    o=[];M=RO.half_(V,V.mask(it),half);K=RO.light(I,V)
    B0=RO.blobs(M) if M.any() else [];big=[b for b in B0 if b.sum()>.08*B0[0].sum()];need=want-len(big)+1
    for nb,b in enumerate(B0):
        if nb or need<2: o.append(b);continue
        y,x=np.nonzero(b);y0,y1,x0,x1=y.min(),y.max()+1,x.min(),x.max()+1;q=max(1,int(np.ceil(max(y1-y0,x1-x0)/380)))
        if b.sum()/q/q<120: o.append(b);continue
        B_=b[y0:y1,x0:x1];h,w=(y1-y0)//q*q,(x1-x0)//q*q;sm=lambda a:a[:h,:w].reshape(h//q,q,w//q,q).mean((1,3));m=sm(B_.astype(np.float32))
        g=crease(np.where(m>.5,sm((K[y0:y1,x0:x1]*B_).astype(np.float32))/np.maximum(m,1e-3),0),m>.5,need,V.v=='front')
        if len(g)<2: o.append(b);continue
        import pmap as PT
        L=np.zeros(m.shape,np.int32)
        for i,a in enumerate(g,1): L[a]=i
        F=np.zeros(B_.shape,np.int32);F[:h,:w]=np.repeat(np.repeat(L,q,0),q,1);F=PT.nearest_label(np.where(B_,F,0),B_,200)
        for i in range(1,len(g)+1):
            a=np.zeros(b.shape,bool);a[y0:y1,x0:x1]=F==i
            if a.sum()>30: o.append(RO.blobs(a)[0])
    if len(o)>1 and V.v=='front': print(f'  {it}: {len(o)} balloons in the {V.v} picture',flush=True)
    I.c[k]=sorted(o,key=lambda a:-a.sum());return I.c[k]
def side_of(I,it,z0,z1,left,want=0):
    """the spot of the side picture at these heights: (its middle, half its depth)"""
    O=RO.views(I).get('side')
    if O is None or not O.mask(it).any(): return None
    best=None
    for b in spots(I,O,it,'',want):
        y,x=np.nonzero(b);a,c=float(O.z(y.max())),float(O.z(y.min()));o=(min(c,z1)-max(a,z0))/max(max(c,z1)-min(a,z0),1e-6)
        if best is None or o>best[0]: best=(o,float(O.u((x.min()+x.max())/2)),float((np.ptp(x)+1)*O.px/2),b)
    return best if best and best[0]>.45 else None
def trace(P):
    """the middle line of a spot, gently bent, and half its width along it: places from end to end"""
    c=P.mean(0);t=(P-c)@np.linalg.svd(P-c,full_matrices=False)[2][0];n=24
    for it in range(9):
        lo,hi=np.quantile(t,[.004,.996]);g=np.linspace(lo,hi,n+1);m=(g[1:]+g[:-1])/2;k=np.clip(np.searchsorted(g,t)-1,0,n-1);N=np.bincount(k,minlength=n);ok=N>3
        M=np.stack([np.bincount(k,P[:,a],n)/np.maximum(N,1) for a in(0,1)],1);u=(m-m.mean())/(np.ptp(m)/2);w=np.sqrt(N[ok])*(1.05-np.abs(u[ok])**4);C=np.stack([np.polyval(np.polyfit(u[ok],M[ok,a],3,w=w),np.linspace(-1.02,1.02,60)) for a in(0,1)],1)
        l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))];d=((P[:,None]-C[None])**2).sum(2) if len(P)<4000 else np.stack([((P-x)**2).sum(1) for x in C],1);j=np.clip(d.argmin(1),1,len(C)-2);T=(C[j+1]-C[j-1]);T/=np.linalg.norm(T,axis=1)[:,None]+1e-9;t=l[j]+((P-C[j])*T).sum(1)
    o=np.abs((P-C[j])@np.array([[0,1],[-1,0]])*T).sum(1) if False else np.abs((P-C[j])[:,0]*T[:,1]-(P-C[j])[:,1]*T[:,0]);r=np.array([np.quantile(o[np.abs(t-x)<l[-1]/40+1e-6],.985) if (np.abs(t-x)<l[-1]/40+1e-6).sum()>4 else np.nan for x in l]);ok=np.isfinite(r);r=np.interp(l,l[ok],r[ok]);return C,r,l
def hull_(P):
    """the points on the outside of a spot, going round"""
    P=P[np.lexsort((P[:,1],P[:,0]))];o=[]
    for Q in(P,P[::-1]):
        h=[]
        for p in Q:
            while len(h)>1 and (h[-1][0]-h[-2][0])*(p[1]-h[-2][1])-(h[-1][1]-h[-2][1])*(p[0]-h[-2][0])<=0: h.pop()
            h.append(p)
        o+=h[:-1]
    return np.array(o)
def filled(P,px):
    """how much of its own convex outline a spot fills"""
    h=hull_(P);a=abs(np.sum(h[:,0]*np.roll(h[:,1],-1)-h[:,1]*np.roll(h[:,0],-1)))/2;return a
def ball_of(P,N,px,V,num):
    """a ball of which other things hide a part: (middle, half its width, half its height) from the rim that is seen against the empty ground"""
    j,i=np.round(V.row(P[:,1])).astype(int),np.round(V.col(P[:,0])).astype(int);n=np.zeros(len(P),bool)
    for a,b in((0,4),(0,-4),(4,0),(-4,0),(3,3),(3,-3),(-3,3),(-3,-3)): n|=V.L[np.clip(j+a,0,V.h-1),np.clip(i+b,0,V.w-1)]==0
    Q=P[n]
    if len(Q)<25: return None
    X=np.c_[2*Q,np.ones(len(Q))];k=np.linalg.lstsq(X,(Q**2).sum(1),rcond=None)[0];c=k[:2];r=float(np.sqrt(max(k[2]+c@c,1e-6)));e=np.ptp(P,0)/2
    if not .8*e.max()<r<1.9*e.max() or np.std(np.linalg.norm(Q-c,axis=1))>.16*r: return None
    return c,r
def touch(M,f0):
    """balloons are twisted together: one that would float in front of or behind the thing it is tied to moves there, only forwards or backwards, so that the front picture stays the same"""
    g,lo,hi=M;lo,hi=np.asarray(lo,float),np.asarray(hi,float);G=np.stack(np.meshgrid(*[np.linspace(a,b,13) for a,b in zip(lo,hi)],indexing='ij'),-1).reshape(-1,3).astype(np.float32);v=np.asarray(g(G));P=G[v<0]
    if len(P)<8: return M
    want=-.12*float(-v.min());c=np.arange(0,.42,.012);best=None
    for d in c:
        for s_ in((1,-1) if d else (1,)):
            if float(np.min(f0(P+np.float32([0,s_*d,0]))))<want: best=s_*d;break
        if best is not None: break
    if not best: return M
    o=np.float32([0,best,0]);return (lambda p:g(np.asarray(p,np.float32)-o)),lo+o,hi+o
def build(s,q):
    from make import Union
    import pmap as PT, depth as DP
    I=s.pics;it,half=q['item'],q.get('half','');W=RO.views(I);U=Union();ar_={v_:int(RO.half_(W[v_],W[v_].mask(it),half).sum())*W[v_].px**2 for v_ in('front','back') if v_ in W};v=max(ar_,key=lambda v_:ar_[v_]*(1. if v_=='front' else .4)) if any(ar_.values()) else 'side';V=W[v];front=v!='side'
    if not V.mask(it).any(): raise ValueError(f'"{it}" is on none of the maps')
    want=int(q.get('n') or 0);B=spots(I,V,it,half,want);f0,flo,fhi=s.on(q['on']) if q.get('on') else (None,None,None)
    def add(M):
        if front and f0 is not None: M=touch(M,f0)
        U.add(M,k=.003 if U.lo is not None else 0.)
    def shape_(b):
        yy,xx=np.nonzero(b);P=np.stack([V.u(xx),V.z(yy)],1).astype(float);return P,b.sum()*V.px*V.sx/max(filled(P[::max(1,len(P)//4000)],V.px),1e-9)
    G=[b for b in B if b.sum()>=.03*B[0].sum()];moon=[]
    for b in list(G): # a sickle that gets thin at both ends is what peeps out from behind something
        P,so=shape_(b)
        if so>.86 or len(P)<60: continue
        L,r,l=trace(P[::max(1,len(P)//4000)]);u=l/l[-1]
        if so<.74 or max(np.median(r[u<.12]),np.median(r[u>.88]))<.72*np.median(r[np.abs(u-.5)<.15]): moon.append(b)
    if len(moon)>1: # both ends of one ball, left and right of what stands before it
        P=np.concatenate([shape_(b)[0] for b in moon]);cs=[shape_(b)[0].mean(0) for b in moon]
        if len(moon)==2 and half and abs(cs[0][1]-cs[1][1])<.35*np.ptp(P[:,1])+.02: moon=[moon[0]|moon[1]];G=[b for b in G if not (b&moon[0]).any()]+moon
    for b in G:
        if any(b is m for m in moon):
            P=shape_(b)[0];k_=ball_of(P,None,V.px,V,None)
            if k_:
                c,rr=k_;sd=side_of(I,it,c[1]-rr,c[1]+rr,c[0]>0,want) if front else None;y=sd[1] if sd else float(DP.middle(I,c[1]+rr)) if front else 0.;dp=float(np.clip(sd[2],.7*rr,1.2*rr)) if sd else rr;hz=min(rr,1.25*np.ptp(P[:,1])/2) if np.ptp(P[:,1])<1.5*rr else rr
                add(egg([c[0],y,c[1]],[rr,dp,hz],0.) if front else egg([y,c[0],c[1]],[rr,rr,hz],0.,True));continue
            m_,e_=(P.max(0)+P.min(0))/2,np.ptp(P,0)/2+V.px/2 # too little of its rim is free: an egg as big as the spot
            sd=side_of(I,it,P[:,1].min(),P[:,1].max(),m_[0]>0,want) if front else None;y=sd[1] if sd else float(DP.middle(I,m_[1]+e_[1])) if front else 0.;dp=float(np.clip(sd[2],.6*e_.min(),1.2*e_.max())) if sd else float(e_.min());add(egg([m_[0],y,m_[1]],[e_[0],dp,e_[1]],0.) if front else egg([y,*m_],[e_.min(),e_[0],e_[1]],0.));continue
        yy,xx=np.nonzero(b);P=np.stack([V.u(xx),V.z(yy)],1).astype(float);P=P[::max(1,len(P)//5000)];c=P.mean(0);w,H=np.ptp(P,0)/2+V.px/2;mid=(P.max(0)+P.min(0))/2
        sd=side_of(I,it,P[:,1].min(),P[:,1].max(),c[0]>0,want) if front else None;val,vec=np.linalg.eigh(np.cov((P-c).T));el=float(np.sqrt(val[1]/max(val[0],1e-12)));lie=abs(vec[1,1])<.42 # it lies
        def y_(x,z,r): # how far back it sits
            if not front: return 0.
            if sd: return sd[1]
            if f0 is not None:
                Q,ok=S.cast(f0,A([[x,flo[1]-.3,z]]),A([[0,1,0]]))
                if ok[0]: return float(Q[0,1])-.4*r
            return float(DP.middle(I,z+r))
        hole=PT.closed(b)&~b
        if hole.sum()>.3*b.sum(): # a ring one looks into
            hy,hx=np.nonzero(hole);o=np.array([V.u(hx).mean(),V.z(hy).mean()]);a=np.arctan2(*(P-o).T[::-1]);d=np.linalg.norm(P-o,axis=1);g=np.linspace(-np.pi,np.pi,41)[:-1];Rm=[];Rw=[]
            for x in g: k=np.abs((a-x+np.pi)%(2*np.pi)-np.pi)<.12;e=np.quantile(d[k],[.02,.98]) if k.sum()>3 else (np.nan,np.nan);Rm.append((e[0]+e[1])/2);Rw.append((e[1]-e[0])/2)
            Rm=np.array(Rm);ok=np.isfinite(Rm);Rm=np.interp(np.arange(40),np.flatnonzero(ok),Rm[ok]);r=float(np.nanmedian(Rw));X=o+np.stack([np.cos(g),np.sin(g)],1)*Rm[:,None];y=y_(o[0],o[1],r);C=np.stack([X[:,0],np.full(40,y),X[:,1]],1) if front else np.stack([np.full(40,y),X[:,0],X[:,1]],1);add(RO.tube(np.r_[C,C[:1]],np.full(41,r)));continue
        if front and lie and sd and sd[2]>1.35*H and w>1.35*H and abs(c[0])<.6*w+.02 or front and lie and sd and sd[2]>1.25*H and w<2.2*H and w>1.25*H: # a ring round a waist, a knee, a neck
            add(pill([mid[0],sd[1],mid[1]],w,sd[2],min(H,.98*min(w,sd[2]))));continue
        arm=front and lie and sd and abs(c[0])>w and sd[2]>1.3*H and c[1]>.5 # a forearm held out, not a shoe
        if el<1.45 or len(P)<150: # a ball, an egg
            a,e=2*np.sqrt(val[1]),2*np.sqrt(val[0]);t=float(np.degrees(np.arctan2(vec[0,1],vec[1,1])));t=(t+90)%180-90;dp=float(np.clip(sd[2],.75*e,1.35*a)) if sd else e;y=y_(mid[0],mid[1],e)
            add(egg([mid[0],y,mid[1]],[e,dp,a],t) if front else egg([y,mid[0],mid[1]],[e,e,a],t,True));continue
        L,r,l=trace(P);u=l/l[-1]*2-1;rm=float(np.median(r[np.abs(u)<.5]));k=(l>1.1*rm)&(l<l[-1]-1.1*rm)
        if k.sum()<8: k=np.abs(u)<.4
        R=np.clip(np.polyval(np.polyfit(u[k],r[k],2),u),.5*rm,1.15*r[k].max());y=np.array([y_(L[len(L)//2,0],L[len(L)//2,1],rm)]*len(L))
        if sd and not lie: # as far back as the side picture shows it, place by place
            O=W['side'];zs=[];ys=[]
            for row in np.unique(np.nonzero(sd[3])[0])[::3]: x=np.flatnonzero(sd[3][row]);zs.append(float(O.z(row)));ys.append(float(O.u((x[0]+x[-1])/2)))
            if len(zs)>4: m=np.polyfit(zs,ys,1 if l[-1]<6*rm else 2);y=np.polyval(m,np.clip(L[:,1],min(zs)+.1*np.ptp(zs),max(zs)-.1*np.ptp(zs)))
        elif arm and sd[2]>1.05*rm: # a forearm held out: its outer end is the front one
            e=max(sd[2]*1.15-.6*rm,0.);out=np.abs(L[:,0]);y=sd[1]+e-2*e*(out-out.min())/max(np.ptp(out),1e-6)
        C=np.stack([L[:,0],y,L[:,1]] if front else [np.zeros(len(L)),L[:,0],L[:,1]],1);s_=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))];g=np.linspace(min(R[0]*.95,.45*s_[-1]),s_[-1]-min(R[-1]*.95,.45*s_[-1]),14);C=np.stack([np.interp(g,s_,C[:,k_]) for k_ in range(3)],1);add(RO.tube(C,np.interp(g,s_,R)))
    if U.lo is None: raise ValueError(f'"{it}" is on none of the maps')
    return U,U.lo,U.hi
def egg(c,r,t,side=False):
    """an ellipsoid turned by t degrees in the plane of the picture"""
    a=np.radians(t);r=A(r);c=A(c);X,Z=A([np.cos(a),0,-np.sin(a)]),A([np.sin(a),0,np.cos(a)]);Y=A([0,1,0])
    if side: X,Z,Y=A([0,np.cos(a),-np.sin(a)]),A([0,np.sin(a),np.cos(a)]),A([1,0,0])
    B=np.stack([X,Y,Z]);f0=S.ellipsoid([0,0,0],r)[0]
    def f(p): return f0((np.asarray(p,np.float32)-c)@B.T)
    e=float(r.max())+.004;return f,c-e,c+e
