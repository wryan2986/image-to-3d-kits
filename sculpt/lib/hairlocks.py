"""Hair, beards and fur whose outline ends in locks. `mass` cuts one block with the outlines of all pictures, and where a point of the front picture meets a gap of the side picture
only crumbs are left. Here the block is cut without its points (a smooth closed body), and every point of an outline becomes a lock of its own: rooted in the body, round, ending in a tip.
Its place in the third direction is searched where the other picture hides it, and it is repeated round the head, so that the hair has tips from every side."""
import numpy as np,os
from anime import Map2,soft2,blur1,grow
from locks import main,opened,paths
TELL=bool(os.environ.get('TELL'))
def rows(M,box,calm=.075,narrow=True):
    """how far the mask reaches to both sides at every height: up (rising), from, to"""
    a0,a1,b0,b1=box;h,w=M.shape;y=np.flatnonzero(M.any(1));px=(b1-b0)/h
    e=np.array([(np.flatnonzero(M[i])[0],np.flatnonzero(M[i])[-1]+1) for i in y],float);U=np.sort(a0+e*(a1-a0)/w,1);z=b1-(y+.5)*px;k=max(1.,calm/px/2);n=max(1,int(calm*.6/px));i=np.clip(np.arange(len(y))[:,None]+np.arange(-n,n+1,2)[None],0,len(y)-1);m=(U[:,0]+U[:,1])/2 # where locks were cut off the body has steps: it takes the narrow places as its own width, the locks stand out from there
    if not narrow: return z[::-1],blur1(U[:,0],k)[::-1],blur1(U[:,1],k)[::-1]
    a,b=np.minimum(U[:,0][i].max(1),m),np.maximum(U[:,1][i].min(1),m);return z[::-1],blur1(a,k)[::-1],blur1(b,k)[::-1]
def calmed(M,r):
    """a mask with a calm rim: notches and bumps smaller than r dots are gone"""
    A=np.pad(M,3*r).astype(np.float32)
    for _ in range(3):
        for ax in(0,1): c=np.cumsum(np.insert(A,0,0,ax),ax);n=A.shape[ax];i=np.arange(n);A=(np.take(c,np.minimum(i+r+1,n),ax)-np.take(c,np.maximum(i-r,0),ax))/(2*r+1)
    return A[3*r:-3*r,3*r:-3*r]
def boxed(A,r):
    for _ in range(3):
        for ax in(0,1): c=np.cumsum(np.insert(A,0,0,ax),ax,dtype=np.float64);n=A.shape[ax];i=np.arange(n);A=(np.take(c,np.minimum(i+r+1,n),ax)-np.take(c,np.maximum(i-r,0),ax)).astype(np.float32)/(2*r+1)
    return A
def picked(M,box):
    """a picture's values at places (u, up), smoothly between its dots, 0 outside"""
    a0,a1,b0,b1=box;h,w=M.shape;M=np.pad(M,1).astype(np.float32)
    def f(u,z):
        x=np.clip((u-a0)/(a1-a0)*w+.5,0,w+.99);y=np.clip((b1-z)/(b1-b0)*h+.5,0,h+.99);i,j=x.astype(int),y.astype(int);x,y=(x-i).astype(np.float32),(y-j).astype(np.float32);return (M[j,i]*(1-x)+M[j,i+1]*x)*(1-y)+(M[j+1,i]*(1-x)+M[j+1,i+1]*x)*y
    return f
def relief(I,it,fine=.006,wide=.035):
    """the locks inside the hair, taken from the light and dark in every picture: h(p,n) from -1 (a dark furrow) to 1 (a lit ridge), n: where the hair faces there"""
    import pmap as PT
    names=[t[1] for t in PT.table(os.path.basename(I.d.rstrip('/'))) if t[0]==1];num=names.index(it)+1;G={}
    for v in('front','side','back'):
        try: L=np.load(f'{I.d}/map/{v}1.npy')==num
        except OSError: continue
        if L.sum()<200: continue
        im=I.img('dressed',v);h,w=im.shape[:2];b=I.box('dressed',v);px=(b[3]-b[2])/h;m=(L[((np.arange(h)+.5)*L.shape[0]/h).astype(int)][:,((np.arange(w)+.5)*L.shape[1]/w).astype(int)]&(im[...,3]>.9)).astype(np.float32);l=(im[...,:3]@np.float32([.3,.59,.11]))*m
        mean=lambda A,d:boxed(A,max(1,int(d/px)));a=mean(l,fine)/np.maximum(mean(m,fine),.05);c=mean(l,wide)/np.maximum(mean(m,wide),.05);d=(a-c)*m;sd=max(float(d[m>0].std()),.02);G[v]=(picked(np.tanh(d/sd/1.3)*m,b),picked(mean(m,.02),b))
    def f(p,n):
        t=np.zeros(len(p),np.float32);a=t.copy()
        for v,w in(('front',-n[:,1]),('back',n[:,1]),('side',np.abs(n[:,0]))):
            if v in G: u=p[:,1] if v=='side' else p[:,0];k=np.clip(w-.15,0,1)**2*np.clip(G[v][1](u,p[:,2])*2-1,0,1);t+=k*G[v][0](u,p[:,2]);a+=k
        return t/np.maximum(a,.02)
    return f
def leaf(C,r,N,b,edge):
    """one lock: half as thick as r in the direction N, half as broad as b across. edge 1: folded like paper with a ridge along its middle, 0: round"""
    import sdf as S
    K=S.spline(np.c_[C,r,b],40);C_,g=S.along(K[:,:3],S.A(np.tile(N,(40,1)) if np.ndim(N)==1 else np.stack([np.interp(np.linspace(0,1,40),np.linspace(0,1,len(N)),N[:,k]) for k in range(3)],1)));r_=S.A(np.maximum(K[:,3],.0012));b_=S.A(np.maximum(K[:,4],.0012));m=2.-.7*edge
    def f(p):
        i,t,x,z,w=g(p);R=r_[i]*(1-t)+r_[i+1]*t;B=b_[i]*(1-t)+b_[i+1]*t;ro=np.minimum(.004,.35*R);R=R-ro;B=B-ro;a=np.abs(x)/B;c=np.abs(z)/R;k=np.maximum((a**m+c**m)**(1/m),1e-3);g_=np.hypot((a/k)**(m-1)/B,(c/k)**(m-1)/R);d=np.maximum((k-1)/np.maximum(g_,1e-3),-np.minimum(R,B));return np.where(d>0,np.hypot(d,w),d+w)-ro # its edges are never thinner than the net can show
    e=float(max(r_.max(),b_.max()))+.004;return f,C_.min(0)-e,C_.max(0)+e
def tipped(C,q,U,Z,px,edge=0.):
    """the middle line of a lock with its very last dot as a sharp end, and a root inside the body"""
    d=C[-1,:2]-C[max(len(C)-4,0),:2];d=d/max(np.linalg.norm(d),1e-6);y=np.concatenate([np.full(b-a,t) for t,a,b in q]);x=np.concatenate([np.arange(a,b) for _,a,b in q]);P=np.stack([U[np.clip(x,0,len(U)-1)],Z[np.clip(y,0,len(Z)-1)]],1)
    P=P[np.linalg.norm(P-C[-1,:2],axis=1)<max(6*px,2.5*C[-1,2])];t=(P-C[-1,:2])@d;e=P[np.argmax(t)] if len(P) and t.max()>0 else C[-1,:2]+d*px;C=np.r_[C,[[*e,.2*px]]]
    l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C[:,:2],axis=0),axis=1))];r0=max(np.quantile(C[:max(len(C)//2,3),2],.8),2*px);t=1-l/l[-1];C[:,2]=(1-edge)*np.minimum(np.maximum(C[:,2],.5*r0*t),r0*np.interp(t,[0,.4,1],[.08,.9,1.2]))+edge*r0*np.interp(t,[0,.7,1],[.04,.9,1.05]) # paper runs out in a straight line, hair in a curve
    r=C[0,:2]-C[min(2,len(C)-1),:2];r=r/max(np.linalg.norm(r),1e-6);return np.r_[[[*(C[0,:2]+r*min(.07,3*C[0,2])),C[0,2]*.95]],C]
def build(s,q,V,out,lo,hi,soft,loose,say=print):
    """s: the figure, V and out: what the pictures show before it (see mass in make.py)"""
    import pmap as PT,sdf as S
    from make import Union,Bad
    I=s.pics;it=q['part'];thin=q.get('thin',.045);names=[t[1] for t in PT.table(os.path.basename(I.d.rstrip('/'))) if t[0]==1];num=names.index(it)+1;W={};O={};R={};bx={};grown=False;See={};on=set(q.get('body',()))
    for v in('front','side','back'):
        try: M=PT.mask(I,f'{it}.{v[0]}',(),False,.01,True)[0]
        except ValueError: continue
        b=bx[v]=I.box('dressed',v);px=(b[3]-b[2])/M.shape[0];L=np.load(f'{I.d}/map/{v}1.npy');skin_=np.isin(L,[names.index(a)+1 for a in on if a in names]);inner=[]
        for j_ in set(np.unique(L).tolist())-{0,num}-{names.index(a)+1 for a in on if a in names}: # a button eye or a tooth in the middle of the face hides no hair: skin is all round it
            B_=L==j_;G_=B_.copy()
            for _ in range(max(2,int(.012/px))): G_=G_|np.roll(G_,1,0)|np.roll(G_,-1,0)|np.roll(G_,1,1)|np.roll(G_,-1,1)
            r_=G_&~B_;oth=np.isin(L,[k_ for k_ in inner])
            if r_.any() and (r_&(skin_|oth)).sum()>.8*r_.sum(): inner.append(j_)
        hide=(L>0)&~skin_&(L!=num)&~np.isin(L,inner);M=M.copy();m0=M.sum();top=np.flatnonzero(M.any(1))[0]
        for _ in range(int(q.get('up',.07)/px)): # under a hat it goes on a little
            N=np.roll(M,-1,0)&hide;N[-1]=False;N[top+int(.1/px):]=False;M|=N
        mine=main(L==num,.01);See[v]=Map2(soft2(np.pad(mine|hide|(L==0),99,constant_values=True),2),[b[0]-99*(b[1]-b[0])/L.shape[1],b[1]+99*(b[1]-b[0])/L.shape[1],b[2]-99*px,b[3]+99*px]) # all but the places where the picture shows skin before the hair (an eyelash is no hair)
        grown=grown or (M.sum()>1.02*m0);o=main(opened(M,int(thin/px)));W[v]=M;O[v]=o if o.sum()>.4*M.sum() else M;R[v]=main(M,.03)&(L==num)&~O[v]
    if 'side' not in O or not('front' in O or 'back' in O): raise Bad(f'"{it}": strands need the hair on the side map and on the front or back map')
    edge=float(q.get('fold',0.))
    TIPS=[]
    for v in O:
        b=bx[v];h,w=O[v].shape;px=(b[3]-b[2])/h;U=b[0]+(np.arange(w)+.5)*(b[1]-b[0])/w;Z=b[3]-(np.arange(h)+.5)*px
        for C,q_ in paths(R[v],O[v],U,Z,px,q.get('least',.05),True):
            C=tipped(C,q_,U,Z,px,edge);d=C[-1,:2]-C[1,:2];ln=np.linalg.norm(np.diff(C[1:,:2],axis=0),axis=1).sum();TIPS.append((v,C,d[1]<-.6*ln)) # does it hang, or is it a curl?
    hang=[t for t in TIPS if t[2]];inset=q.get('inset',.028) if len(hang)>max(3,.6*len(TIPS)) else 0.
    if grown and not inset: raise Bad(f'"{it}": short hair under a hat cannot be strands. Write `mass .1 on ...` for it in parts.txt')
    F0,B0=O.get('front',O.get('back')),O.get('back',O.get('front'));bf,bk=bx.get('front',bx.get('back')),bx.get('back',bx.get('front'));rf,rb,rs=[rows(m_,b_,.075 if inset else .14,inset>0) for m_,b_ in((F0,bf),(B0,bk),(O['side'],bx['side']))];Fo={v:Map2(calmed(o,max(1,int(.016*o.shape[0]/(bx[v][3]-bx[v][2])))),bx[v]) for v,o in O.items()};Fw={v:Map2(soft2(m,1),bx[v]) for v,m in W.items()}
    if not inset: # the front picture says how wide it is at most, and the ridges need their room
        g_=q.get('relief',.012)*.8;rf,rs=[(z_,a_+g_,b_-g_) for z_,a_,b_ in(rf,rs)];rb=(rb[0],np.maximum(rb[1]+g_,np.interp(rb[0],rf[0],rf[1])),np.minimum(rb[2]-g_,np.interp(rb[0],rf[0],rf[2])))
    z0,z1=max(min(rf[0][0],rb[0][0]),rs[0][0]),min(max(rf[0][-1],rb[0][-1]),rs[0][-1]);at=lambda r,z:(np.interp(z,r[0],r[1]),np.interp(z,r[0],r[2]));pw=2.+(1-soft)*4
    def body(p): # an oval at every height: as wide as the front (before its middle) or back picture shows it, as deep as in the side picture
        z=p[:,2];y0,y1=at(rs,z);yc=(y0+y1)/2;D=np.maximum((y1-y0)/2,.01);v=(p[:,1]-yc)/D;t=np.clip(v*1.5+.5,0,1);t=t*t*(3-2*t);(a0,a1),(b0,b1)=at(rf,z),at(rb,z);x0,x1=a0*(1-t)+b0*t,a1*(1-t)+b1*t;H=np.maximum((x1-x0)/2,.01);u=(p[:,0]-(x0+x1)/2)/H
        return (((np.abs(u)**pw+np.abs(v)**pw)**(1/pw)-1)*np.minimum(H,D)*.8).astype(np.float32)
    def edges(F,p,k): # the outlines themselves
        e=F['side'](p[:,1],p[:,2]);g=[F[v](p[:,0],p[:,2]) for v in('front','back') if v in F];g=np.minimum(*g) if len(g)>1 else g[0];return S.smax(e,g,k)
    def carve(e,p,k):
        F_=None
        for W_ in V:
            _,t_,hit=out(p,W_);v_='side' if W_[0] in('left','right') else W_[0];s_=See[v_](p[:,W_[2]],p[:,2])+(0. if inset else .005);c=np.minimum(s_,t_+.014+(0 if inset else np.clip(s_-.02,0,.06)))
            if W_[0]=='front': F_=np.maximum(np.maximum(s_,-(t_+.03)),t_-.05)
            elif F_ is not None and W_[0]=='right' and not inset: y0,y1=at(rs,p[:,2]);x0,x1=at(rf,p[:,2]);c=np.minimum(c,np.maximum(np.maximum(F_,p[:,1]-(y0+.25*(y1-y0))),np.abs(p[:,0]-(x0+x1)/2)-.37*(x1-x0))) # only what hangs into the forehead
            e=S.smax(e,c,k)
        return e
    if os.environ.get('DBG'): s.dbg=dict(body=body,See=See,V=V,out=out,carve=carve,rs=rs,rf=rf,rb=rb,loose=loose)
    # ---- the locks
    X=Union();n_={};mid=lambda z:(sum(at(rs,z))/2,sum(at(rf,z))/2)
    zs=np.linspace(z0,z1,80);wide=np.array([(at(rf,z)[1]-at(rf,z)[0])/2 for z in zs]);deep=np.array([(at(rs,z)[1]-at(rs,z)[0])/2 for z in zs])
    def room(P,r):
        """how far a lock through P would stick out of the other pictures"""
        return float(np.maximum(np.maximum(Fw['side'](P[:,1],P[:,2]),np.min([Fw[v](P[:,0],P[:,2]) for v in('front','back') if v in Fw],0))+.35*r,0).max())
    def core(p): p=np.asarray(p,np.float32);return S.smax(body(p),edges(Fw if inset else Fo,p,.01)-(0 if inset else .1),.01 if inset else .05)
    def rim(v):
        """the outermost place of the hair at every height, on both sides"""
        z,a_,b_=rows(W[v],bx[v],0);return {-1.:(z,a_),1.:(z,b_)}
    for no,(v,C,down) in enumerate(TIPS if inset else ()):
        if v!='side' and abs(C[-1,0]-mid(np.clip(C[-1,1],z0,z1))[1])<.05 and any(t[0]=='side' and abs(t[1][-1,1]-C[-1,1])<.07 for t in TIPS): continue # the tip in the middle of a beard: the side picture has made it already
        n_[v]=n_.get(v,0)+1;zr=C[1,1];yc,xc=mid(np.clip(zr,z0,z1));w_=max(float(np.interp(zr,zs,wide)),.03);dp=max(float(np.interp(zr,zs,deep)),.03);c0=yc if v=='side' else xc;sg=1. if C[1,0]>c0 else -1.;front=v=='side' and sg<0
        rr=np.maximum(C[1:,2],.0012);L_=C[1:].copy();r0=float(rr[:3].max());bb=rr*(1.5 if edge else 1.2)
        low=C[-1,1]<z0+.12 or not front
        if down and inset and low: # a hanging lock: from its tip it runs up on the outline of the hair, broader and broader, until it goes in under the locks above it
            ln=float(np.clip(q.get('long',17.)*r0,.15 if front else .42,.2 if front else .62));zz=C[1,1]+np.linspace(ln,0,13)[:-1];zz=zz[zz<z1-.01];E_=rim(v)[sg];k=len(rr);z_t=C[-1,1];sl=(C[-1,0]-C[1,0])/min(C[-1,1]-C[1,1],-1e-3)
            line=C[1,0]+sg*r0+sl*(zz-C[1,1])+sg*.1*(zz-C[1,1]);o_=np.interp(zz,*E_);o_=np.minimum(o_,line) if sg>0 else np.maximum(o_,line);o_=blur1(o_,1.) if len(o_)>2 else o_;ru=np.interp(zz-C[1,1],[0,ln*.7,ln],[max(r0,.02),.032,.006]);L_=np.r_[np.stack([o_-sg*(ru+.035*np.clip((zz-zz[-1])/ln-.72,0,1)/.28),zz,ru],1),L_];rr=np.r_[ru,np.minimum(rr,max(.034,.8*r0)) if len(rr) else rr]
            L_[:-1,0]=blur1(L_[:,0],1.2)[:-1];rr=np.r_[blur1(rr,1.)[:-1],rr[-1]]
            bm=float(np.clip(4.2*r0,.05 if front else .08,.115));hz=np.maximum(L_[:,1]-z_t,0);bb=bm*np.interp(hz,[0,min(.24,.55*hz.max()),.8*hz.max(),hz.max()],[.03,1.,.95,.7])
        else: L_=np.r_[C[:1],L_];rr=np.r_[C[0,2],rr];bb=np.r_[bb[0],bb]
        for a in () if front and inset and not low else (0,) if not(down and inset) or front else ((0,-32,32,-62,62) if no%2 else (0,-20,20,-46,46)) if v=='side' else (0,-26,26):
            c,s_=(1.,0.) if abs(a)==1 else (np.cos(np.radians(a)),np.sin(np.radians(a)));best=None
            for mv in np.linspace(-.45,.45,19) if a==0 else (.35*a,) if abs(a)==1 else (0.,): # what sticks out in front (a moustache) has two wings
                if v=='side': P=np.stack([xc+np.abs(L_[:,0]-yc)/dp*w_*s_+mv*w_,yc+(L_[:,0]-yc)*c,L_[:,1]],1);N=np.array([s_*dp,sg*c*w_,0.])
                else: P=np.stack([xc+(L_[:,0]-xc)*c,yc+np.abs(L_[:,0]-xc)/w_*dp*s_+mv*dp*2,L_[:,1]],1);N=np.array([sg*c*dp,s_*w_,0.])
                e=room(P[-4:],rr[-4:])+.02*abs(mv-(0. if down and inset or a else ((no*.618)%1-.5)*.6)) # curls stand here and there, not in a row
                if best is None or e<best[0]: best=(e,P,N/np.linalg.norm(N))
            e_,P,N=best
            if a==0: P0=core(P)
            elif down and inset and abs(a)>1: # as far out as the lock it repeats
                for _ in range(4): P=P-N*np.clip(core(P)-P0,-.03,.03)[:,None]
            if down and inset and a and len(P)>6: P=P-N*(np.interp(np.arange(len(P)),[0,1,2,4],[.06,.045,.025,0.]))[:,None] # its upper end goes in under the others
            if TELL: print('  lock',v,np.round(C[-1,:2],2),a,np.round(e_,3),down,np.round([ln,r0],3),flush=True)
            if a and room(P[-4:],rr[-4:])>.02: continue # a copy that would be cut off helps nobody
            T=S.norm(P[-1]-P[0]);X_=np.cross(T,N);X_/=max(np.linalg.norm(X_),1e-6);k_=np.ones(len(P))
            for m_ in(-1,1): # where its side would stick out it is narrower
                for f_ in(.8,.6,.45): D_=P+m_*X_*(bb*f_)[:,None];bad=np.maximum(Fw['side'](D_[:,1],D_[:,2]),np.min([Fw[u](D_[:,0],D_[:,2]) for u in('front','back') if u in Fw],0))>.004;k_[bad]=np.minimum(k_[bad],f_*.8)
            k_=blur1(k_,1.);X.add(leaf(P,rr,N,np.maximum(bb*k_,np.minimum(rr,bb)),edge),k=.003)
    say(f'  {it}: a body from {z0:.2f} to {z1:.2f} with locks: '*bool(n_)+', '.join(f'{b_} in the {a_} picture' for a_,b_ in n_.items()))
    kc=q.get('round',.035);amp=q.get('relief',.006 if inset else .012);H_=relief(I,it) if amp else None;X=X if inset else Union()
    def ridges(p,e,k,of): # the locks in the pictures as real ridges
        k=k&(np.abs(e)<.022)
        if amp and k.any(): n=S.grad(of,p[k],.015);e[k]-=amp*H_(p[k],n)
        return e
    def f(p):
        p=np.asarray(p,np.float32);e=body(p);k=e<(.03 if inset else .16)
        if k.any():
            P_=p[k];g=S.smax(e[k],edges(Fw if inset else Fo,P_,.01)-(0 if inset else .1),.01 if inset else .05)
            if not inset: g=e[k]
            if inset: y0,y1=at(rs,P_[:,2]);t_=np.clip(((P_[:,1]-(y0+y1)/2)/np.maximum((y1-y0)/2,.01)+.75)/.5,0,1);g=g+inset*t_*np.clip((z1-.02-P_[:,2])/.1,0,1) # room for the locks that lie on it
            if not inset: cut=lambda p_:carve(S.smin(body(p_),loose(p_),.012),p_,.03);g=cut(P_);e=np.array(e,np.float32);e[k]=ridges(P_,g,g<.03,cut);return e
            g=ridges(P_,np.array(carve(g,P_,kc),np.float32),g<.03,body);e=np.array(e,np.float32);e[k]=np.maximum(g,e[k])
        if X.lo is not None:
            l=X(p);k=l<.03
            if k.any(): P_=p[k];g=S.smax(l[k],edges(Fw,P_,.004)-.002,.004);l[k]=carve(g,P_,.006)
            e=S.smin(e,l,.012)
        return e.astype(np.float32)
    if not inset: say(f'  {it}: curls and loose hair at the rim of the pictures, and the locks inside as ridges');return f,np.float32(np.minimum(lo,[min(rf[1].min(),rb[1].min()),rs[1].min(),z0])-.03),np.float32(np.maximum(hi,[max(rf[2].max(),rb[2].max()),rs[2].max(),z1])+.03)
    lo=np.array([min(rf[1].min(),rb[1].min()),rs[1].min(),z0]);hi=np.array([max(rf[2].max(),rb[2].max()),rs[2].max(),z1])
    if X.lo is not None: lo,hi=np.minimum(lo,X.lo),np.maximum(hi,X.hi)
    return f,np.float32(lo-.01),np.float32(hi+.01)
