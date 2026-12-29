"""loose things on a drawn head: a ponytail, bun or long hanging locks (`locks`), a ribbon (`ribbon`) and a flat ornament (`ornament`).
Shapes come from the parts maps. A ribbon or ornament is one sheet that runs slantwise through the pictures, so that front, side and back all see it broadside; the locks are a smooth body behind it, with strands of their own and pointed ends, tied to the head by a stem"""
import numpy as np,os
from anime import sm,blur1,soft2,grow,Map2
KINDS=('locks','ribbon','ornament','open','lining')
def segs(r,gap):
    d=np.flatnonzero(np.diff(np.r_[0,r.astype(np.int8),0]));o=[]
    for a,b in zip(d[::2],d[1::2]):
        if o and a-o[-1][1]<=gap: o[-1][1]=b
        else: o.append([a,b])
    return [q for q in o if q[1]-q[0]>2]
def main(M,least=.05):
    """without the specks a map paints elsewhere"""
    import pmap as PT
    R=PT.runs(M);A_=[sum(b-a for _,a,b in r) for r in R];o=np.zeros_like(M)
    for r,a_ in zip(R,A_):
        if a_>=least*max(A_):
            for y,a,b in r: o[y,a:b]=True
    return o
def close(M,r): P=np.pad(M,r+1);return grow(grow(P,r),-r)[r+1:-r-1,r+1:-r-1]
def opened(M,r): P=np.pad(M,r+1);return (grow(grow(P,-r),r)&P)[r+1:-r-1,r+1:-r-1]
class Maps:
    def __init__(s,I):
        import pmap as PT
        s.I=I;n=os.path.basename(I.d.rstrip('/'));s.T=[t for t in PT.table(n) if t[0]==1];s.num={t[1]:i for i,t in enumerate(s.T,1)};s.kd={t[1]:[w for w in t[3].split() if w!='away'] for t in s.T}
        s.L={v:np.load(f'{I.d}/map/{v}1.npy').astype(np.int16) for v in('front','side','back') if os.path.exists(f'{I.d}/map/{v}1.npy')};s.B={v:I.box('dressed',v) for v in s.L}
        s.U={v:s.B[v][0]+(np.arange(L.shape[1])+.5)*(s.B[v][1]-s.B[v][0])/L.shape[1] for v,L in s.L.items()};s.Z={v:s.B[v][3]-(np.arange(L.shape[0])+.5)*(s.B[v][3]-s.B[v][2])/L.shape[0] for v,L in s.L.items()};s.px={v:(b[3]-b[2])/s.L[v].shape[0] for v,b in s.B.items()}
        hd=[i for t,i in s.num.items() if 'hair' in t or t in('head','face')];z=s.Z['front'][np.flatnonzero(np.isin(s.L['front'],hd).any(1))];s.k=1. if n.endswith('_head') or not len(z) else float(min(1.,np.ptp(z)/1.9)) # how large the head is in this figure: all small sizes below are meant for a head 2 high
    def on(s,it): w=s.kd[it];return w[w.index('on')+1].split(',') if 'on' in w else []
    def mask(s,v,*it): return np.isin(s.L[v],[s.num[i] for i in it if i in s.num])
    def loose(s,it):
        """what lies on the locks: ribbons and ornaments, named after them or touching them"""
        o=[]
        for q,w in s.kd.items():
            if q==it or w[0] not in('ribbon','ornament') and not(w[0] in('raised','flat','plate') and it in s.on(q)): continue
            if it in s.on(q) or any((grow(s.mask(v,it),4)&s.mask(v,q)).sum()>40 for v in s.L): o.append(q)
        return o
def sheet(m,it):
    """the ribbon or ornament as a height field: Y(x,z), with the picture it is cut out of. Runs from its near edge in front to its outer edge on the side"""
    A={v:main(m.mask(v,it)) if m.mask(v,it).any() else m.mask(v,it) for v in m.L}
    if 'side' not in A or A['side'].sum()<60: raise ValueError(f'{it}: the side map does not show it; use "raised .02 on ..." for it')
    v='front' if A['front'].sum()>=.35*A.get('back',A['front']).sum() else 'back';F=A[v];S=A['side'];gap=lambda q:max(2,int(.006*m.k/m.px[q]));zf,zs=m.Z[v],m.Z['side'];U,Y=m.U[v],m.U['side'];y=np.flatnonzero(F.any(1))
    x=np.sort(U[np.flatnonzero(F.any(0))]);cx=(x[0]+x[-1])/2;W=x[-1]-x[0];mid=abs(cx)<.12*W;out=1 if cx>=0 else -1;g=np.linspace(x[0]-.02*m.k,x[-1]+.02*m.k,160);R=[];H=[]
    sy=np.flatnonzero(S.any(1));last=None;st=max(1,len(y)//220)
    fz=lambda z:zs[sy[-1]]+(z-zf[y[-1]])*(zs[sy[0]]-zs[sy[-1]])/(zf[y[0]]-zf[y[-1]]) # the two pictures never draw it equally long
    for i in y[::st]:
        a=[sorted((U[p],U[q-1])) for p,q in segs(F[i],gap(v))];j=int(np.argmin(np.abs(zs-fz(zf[i]))));b=[(Y[p],Y[q-1]) for p,q in segs(S[j],gap('side'))]
        if not a: continue
        if b:
            a=sorted(a);b=sorted(b)
            if mid: h=max(abs(a[0][0]-cx),abs(a[-1][1]-cx),1e-3);k=np.clip(np.abs(g-cx)/h,0,1);r=b[-1][1]-(b[-1][1]-b[0][0])*k if v=='back' else b[0][0]+(b[-1][1]-b[0][0])*k
            else:
                if len(a)!=len(b): a=[(a[0][0],a[-1][1])];b=[(b[0][0],b[-1][1])]
                xk=np.array(a).ravel();yk=np.array(b).ravel()
                if out<0: yk=yk[::-1]
                xk=xk+np.arange(len(xk))*1e-5;r=np.interp(g,xk,yk)
            last=r
        if last is not None: R.append(last);H.append(zf[i])
    if not R: raise ValueError(f'{it}: front and side map show it at different heights')
    R=np.array(R);H=np.array(H);o=np.argsort(H);R,H=R[o],H[o]
    if m.kd[it][0]=='ornament' and len(R)>8 and not mid: # a stiff thing is flat
        E=np.array([[np.interp(p,g,r),1,p,h] for r,h,i in zip(R,H,y[::st][-len(R):]) for p in U[np.flatnonzero(F[i])][::6]]);q=np.linalg.lstsq(E[:,1:],E[:,0],rcond=None)[0];G_=q[0]+q[1]*g[None]+q[2]*H[:,None];R=np.clip(G_,E[:,0].min()-.02*m.k,E[:,0].max()+.02*m.k)
    k=max(1,int(.035*m.k/max((H[-1]-H[0])/max(len(H)-1,1),1e-6)));R=np.stack([blur1(np.pad(R[:,i],3*k,mode='edge'),k)[3*k:-3*k] if len(R)>3 else R[:,i] for i in range(R.shape[1])],1)
    for _ in range(3): R[:,1:-1]=(R[:,:-2]+2*R[:,1:-1]+R[:,2:])/4
    sc_=m.k*.6;top_=H[-1]
    if m.kd[it][0]=='ribbon' and len(H)>3: # comes out from under the hair of the head: its hidden end leans in under it
        yy,xx=np.nonzero(S);n_=max(2,int(.04*m.k/m.px['side']));t_=yy.min();a_=m.L['side'][max(t_-n_,0):t_,xx[yy<t_+n_]];hr=[i for t,i in m.num.items() if t=='hair']
        if a_.size and np.isin(a_,hr).mean()>.5:
            sc_=m.k;e_=np.linspace(.03,.18,6)*sc_;sg_=np.sign(R[-1].mean());R=np.r_[R,[R[-1]-sg_*q*q/(.1*sc_) for q in e_]];H=np.r_[H,H[-1]+e_]
    gz=np.gradient(R,axis=0)/np.maximum(np.gradient(H)[:,None],1e-4) if len(H)>2 else np.zeros_like(R);gx=np.gradient(R,g,axis=1);sl=np.minimum(np.sqrt(1+gx**2+gz**2),5.)
    def at(T):
        def f(x,z):
            X=np.clip((x-g[0])/(g[1]-g[0]),0,len(g)-1.01);q=np.clip(np.interp(z,H,np.arange(len(H))),0,len(H)-1.01) if len(H)>1 else np.zeros(len(z));i,j=X.astype(int),q.astype(int);a,b=X-i,q-j;j1=np.minimum(j+1,len(H)-1);return (T[j,i]*(1-a)+T[j,i+1]*a)*(1-b)+(T[j1,i]*(1-a)+T[j1,i+1]*a)*b
        return f
    F=close(F,gap(v))
    if m.kd[it][0]=='ribbon': # its upper end goes on behind what covers it
        n=int(.18*sc_/m.px[v]);K=F.copy();hid=(m.L[v]>0)
        for _ in range(n): K[:-1]|=K[1:]&hid[:-1]
        F=K
    M=Map2(soft2(opened(F,1),2),m.B[v]);return at(R),at(sl),M,(g[0],g[-1],float(R.min()),float(R.max()),H[0],top_+(.18*sc_ if m.kd[it][0]=='ribbon' else 0)),v
def flat(m,it,say):
    """a ribbon: thin, a little fuller in the middle. An ornament: a leaf with a round back"""
    import sdf as S
    Y,sl,M,b,v=sheet(m,it);k=m.kd[it][0];sc=max(b[1]-b[0],b[5]-b[4]);t0,t1=(max(.006*m.k,.0022),.012*m.k) if k=='ribbon' else (max(.006*m.k,.0025),.026*m.k);num=next((float(q) for q in m.kd[it][1:] if q.replace('.','',1).isdigit()),None)
    if num: t1=max(num-t0,.004)
    wd=(.03 if k=='ribbon' else .07)*m.k
    def f(p):
        p=np.asarray(p,np.float32);e=M(p[:,0],p[:,2]);t=t0+t1*np.sqrt(np.clip(-e/wd,0,1));q=np.abs(p[:,1]-Y(p[:,0],p[:,2]))/sl(p[:,0],p[:,2])-t;return S.smax(e*.9,q,.004*m.k).astype(np.float32)
    say(f'  {it}: {k}, a sheet from y {b[2]:+.2f} to {b[3]:+.2f}, cut out of the {v} picture');e=t0+t1+.03*m.k;return f,np.float32([b[0]-e,b[2]-e*2,b[4]-e]),np.float32([b[1]+e,b[3]+e*2,b[5]+e])
def paths(R,core,U,Z,px,least,runs=False):
    """thin locks that leave the body of the hair: their middle line from the root to the tip, with half the width. Where a lock splits, every tip is a lock of its own"""
    import pmap as PT
    o=[]
    for q in PT.runs(R):
        if sum(b-a for _,a,b in q)*px**2<least**2*.12: continue
        yy=[t[0] for t in q];y0,y1=max(min(yy)-4,0),max(yy)+5;x0,x1=max(min(t[1] for t in q)-4,0),max(t[2] for t in q)+5;m_=np.zeros((min(y1,R.shape[0])-y0,min(x1,R.shape[1])-x0),bool)
        for y,a,b in q: m_[y-y0,a-x0:b-x0]=True
        c=core[y0:y0+m_.shape[0],x0:x0+m_.shape[1]];root=grow(np.pad(c,4),3)[4:-4,4:-4]&m_
        if not root.any(): continue
        # of two places where it touches the body the upper one is the root
        lab=max(PT.runs(root),key=lambda r:-min(t[0] for t in r));g=np.zeros_like(root)
        for y,a,b in lab: g[y,a:b]=True
        st=max(2,int(least/9/px));m4=np.pad(m_,2);seen=np.pad(g,2);who=np.full(seen.shape,-1,int);N=[] # x,z,half width,parent,children
        for _ in range(500):
            nw=seen
            for _ in range(st): nw=grow(nw,1)&m4
            new=nw&~seen
            if not new.any(): break
            w2=np.full(seen.shape,-1,int)
            for r in PT.runs(new):
                n_=sum(b-a for _,a,b in r)
                if n_<3: continue
                ys=np.concatenate([np.full(b-a,y) for y,a,b in r]);xs=np.concatenate([np.arange(a,b) for _,a,b in r]);k=who[np.clip(ys.min()-2,0,None):ys.max()+3,np.clip(xs.min()-2,0,None):xs.max()+3];k=k[k>=0];par=int(np.bincount(k).argmax()) if len(k) else -1;w2[ys,xs]=len(N);N.append([U[np.clip(x0-2+xs,0,len(U)-1)].mean(),Z[np.clip(y0-2+ys,0,len(Z)-1)].mean(),n_/st*px/2,par,0])
                if par>=0: N[par][4]+=1
            who=w2;seen=nw
        free=set(range(len(N)))
        for e in sorted((i for i,n in enumerate(N) if not n[4]),key=lambda i:N[i][1]): # the lowest tips first; what two share belongs to the longer one
            C=[];own=0;i=e
            while i>=0: C.append(N[i][:3]);own+=i in free;free.discard(i);i=N[i][3]
            C=np.array(C[::-1])
            if len(C)<3 or own<3: continue
            C[:,2]=np.minimum(C[:,2],1.6*np.median(C[-max(own,3):,2]));L_=np.linalg.norm(np.diff(C[:,:2],axis=0),axis=1)
            if L_.sum()>least and L_[-own:].sum()>.55*least: o.append((C,q) if runs else C)
    return o
def oval(z,cx,cy,hx,hy):
    """a closed body out of ovals, one at every height (z upwards)"""
    sl=1/np.sqrt(1+np.minimum(np.maximum(np.abs(np.gradient(hx,z))+np.abs(np.gradient(cx,z)),np.abs(np.gradient(hy,z))+np.abs(np.gradient(cy,z))),6)**2)
    def f(p):
        w=np.clip(p[:,2],z[0],z[-1]);q=lambda a:np.interp(w,z,a);x,y=p[:,0]-q(cx),p[:,1]-q(cy);a,b=q(hx),q(hy);k=np.sqrt((x/a)**2+(y/b)**2);r=np.hypot(x,y);d=np.where(k>1e-3,r*(1-1/np.maximum(k,1e-3)),-np.minimum(a,b));d=np.maximum(d,-np.minimum(a,b))*q(sl);h=np.abs(p[:,2]-w);return np.where(h>0,np.hypot(np.maximum(d,0),h),d).astype(np.float32)
    return f,np.float32([(cx-hx).min(),(cy-hy).min(),z[0]]),np.float32([(cx+hx).max(),(cy+hy).max(),z[-1]])
def sidelocks(H,Lb,ax,px,hair,wide,xc,ear):
    """long locks that hang down beside the face, seen by the front and the side picture: a body of ovals each. Returns them and the dots they take from the pictures"""
    G={};F={}
    for v in('front','side'):
        if v not in H: return [],{}
        u,z=ax(v);c=opened(H[v],int(.115/px));o=[]
        for C,q in paths(H[v]&~grow(c,1),c,u,z,px,.35,True):
            y=np.clip(((z[0]-C[:,1])/px).round().astype(int),0,len(z)-1);n=[]
            rows={}
            for k,a,b in q: r=rows.get(k,(9**9,-1));rows[k]=(min(r[0],a),max(r[1],b))
            for k in y:
                if k in rows: a,b=rows[k];n.append((Lb[v][k,max(a-5,0)] not in hair)and(Lb[v][k,min(b+4,len(u)-1)] not in hair))
            zz=[z[k] for k in rows]
            if max(zz)-min(zz)<.35 or not n or np.mean(n)<.55 or C[-1,1]>C[0,1]: continue
            ks=sorted(rows,reverse=True);E=np.array([(z[k],*sorted((u[rows[k][0]],u[min(rows[k][1],len(u)-1)]))) for k in ks]);sg=0
            if v=='side' and abs(E[:,1:].mean()-ear)>.6*wide: continue
            if v=='front':
                if abs(E[:,1:].mean()-xc)<.55*wide: continue
                sg=1 if E[:,1:].mean()>xc else -1
            if any(np.array_equal(E,t[1]) for t in o): continue
            o.append((sg,E,q))
        F[v]=o
    if not F['front'] or not F['side']: return [],{}
    o=[];sd=max(F['side'],key=lambda t:np.ptp(t[1][:,0]));gone={v:np.zeros_like(H[v]) for v in F}
    for sg in(-1,1):
        f=[t for t in F['front'] if t[0]==sg and abs(t[1][-1,0]-sd[1][-1,0])<.3]
        if not f: continue
        f=max(f,key=lambda t:np.ptp(t[1][:,0]))
        for v,r in(('front',f[2]),('side',sd[2])):
            for y,a,b in r: gone[v][y,a:b]=True
        E,D=f[1],sd[1];lo,hi=(E[0,0]+D[0,0])/2,max(E[-1,0],D[-1,0]);z=np.linspace(lo,hi+.14,160);t=lambda K:np.interp(z,[lo,hi],[K[0,0],hi]);k=max(2,int(.02/(z[1]-z[0])))
        q=[blur1(np.interp(t(K),K[:,0],K[:,j]),k) for K in(E,D) for j in(1,2)];tp=np.sqrt(np.clip((z-lo)/.10,0,1))*(1-.75*np.clip((z-hi)/.14,0,1));inn=np.clip((z-hi)/.14,0,1)*.10;hx,hy=(q[1]-q[0])/2,(q[3]-q[2])/2;cx,cy=(q[0]+q[1])/2-sg*inn,(q[2]+q[3])/2
        if np.median(hx)<.05: k_=np.linspace(int(np.searchsorted(z,hi)),0,18).astype(int);r_=np.minimum(hx,hy);o.append((np.stack([cx+sg*inn,cy,z],1)[k_],np.maximum(r_[k_],.6*np.median(r_))*np.interp(np.arange(18),[0,13,17],[1,.9,.12])));continue
        o.append(oval(z,cx,cy,np.maximum(hx*tp,.002),np.maximum(hy*tp,.002)))
    return o,gone
def tie(m,it,A,up,X):
    """where the hair of the head and the locks meet, and the way from there into the head"""
    t=[]
    for v in('front' if A['front'].any() else 'back','side'):
        o=m.mask(v,*X);c=grow(o,5)&grow(A[v]|m.mask(v,*up),5);y,x=np.nonzero(c)
        if len(y)<20: return None
        z=m.Z[v][y];k=z>=np.quantile(z,.55);h=np.nonzero(o);t.append((np.median(m.U[v][x[k]]),np.median(z[k]),m.U[v][h[1]].mean(),m.Z[v][h[0]].mean()))
    z=(t[0][1]+t[1][1])/2;a=np.array([t[0][0],t[1][0],z]);u=np.array([t[0][2],t[1][2],z*.7+.15*(t[0][3]+t[1][3])])-a;return a,u/(np.linalg.norm(u)+1e-6)
def gathers(h):
    """the hair of the head runs together towards every tie: cones that belong to the head's own hair"""
    import sdf as S
    m=Maps(h.I);o=[]
    for it,w in m.kd.items():
        if w[0]!='locks': continue
        X=[q for q in m.on(it) if q in m.num];A={v:m.mask(v,it) for v in m.L};w_=[m.U[v][np.flatnonzero(r)] for v in A for r in A[v][np.flatnonzero(A[v].any(1))][::9]];r=.17*np.median([np.ptp(q) for q in w_]) if w_ else .05;t=tie(m,it,A,m.loose(it),X) if X else None
        if t is None: continue
        a,u=t;r=min(r,.075);P=np.array([a-u*r*.6,a+u*r*.5,a+u*r*1.6,a+u*r*2.9,a+u*r*4.2]);c,lo,hi=S.tube(P,np.array([1.25,1.5,2.1,2.9,3.4])*r);sl={v:Map2(soft2(close(m.mask(v,it,*m.loose(it),*X),3),2),m.B[v]) for v in('front','side')};o.append(((lambda p,c=c,sl=sl:S.smax(S.smax(np.asarray(c(p),np.float32),sl['front'](p[:,0],p[:,2]).astype(np.float32),.02),sl['side'](p[:,1],p[:,2]).astype(np.float32),.02)),lo,hi)) # never outside the drawn outline
    return o
def locks(m,it,say):
    """a ponytail, a bun, hanging locks: closed and smooth, its ends pointed"""
    import sdf as S
    up=m.loose(it);A={v:main(m.mask(v,it),.015) if m.mask(v,it).any() else m.mask(v,it) for v in m.L};X=[q for q in m.on(it) if q in m.num] or [q for q in m.num if 'hair' in q and q!=it]
    if 'side' not in A or A['side'].sum()<100: raise ValueError(f'{it}: the side map does not show it')
    U=[];area=lambda s_:sum((A[v]&((m.U[v]*s_>0)[None])).sum() for v in('front','back') if v in A);both=min(area(1),area(-1))>.25*max(area(1),area(-1)) and not any((A[v]&(np.abs(m.U[v])<.02)[None]).any() for v in('front','back') if v in A)
    for sg in((1,-1) if both else (0,)): U.append(one(m,it,up,X,A,sg,say))
    if len(U)==1: return U[0]
    return lambda p:np.minimum(U[0][0](p),U[1][0](p)),np.minimum(U[0][1],U[1][1]),np.maximum(U[0][2],U[1][2])
def one(m,it,up,X,A,sg,say):
    import sdf as S
    A={v:a&((m.U[v]*sg>0)[None]) if sg and v!='side' else a for v,a in A.items()};zz=lambda v:m.Z[v][np.flatnonzero(A[v].any(1))]
    vf='front' if A['front'].sum()>=.85*A.get('back',A['front']).sum() else 'back';ends={v:(zz(v).min(),zz(v).max()) for v in A if A[v].sum()>100}
    if vf in ends and abs(ends[vf][0]-ends['side'][0])>.04*m.k and abs(ends[vf][1]-ends['side'][1])<.12*m.k+.02: # the pictures disagree how long it is: each is stretched to the middle of both
        import copy
        m=copy.copy(m);m.Z,m.px,m.B=dict(m.Z),dict(m.px),dict(m.B);lo=(ends[vf][0]+ends['side'][0])/2;hi=(ends[vf][1]+ends['side'][1])/2
        for v,(a,b) in ends.items():
            if v not in(vf,'side'): continue
            k=(hi-lo)/(b-a);g=lambda z:lo+(z-a)*k;B_=m.B[v];m.Z[v]=g(m.Z[v]);m.px[v]=m.px[v]*k;m.B[v]=(B_[0],B_[1],g(B_[2]),g(B_[3]))
        zz=lambda v:m.Z[v][np.flatnonzero(A[v].any(1))]
    top=max(zz(vf).max(),zz('side').max());low=min(zz(vf).min(),zz('side').min());zg=np.linspace(low,top,500);dz=zg[1]-zg[0]
    # what covers it counts as part of its picture, so that a ribbon cuts no lock in two; how wide it is, only its own dots say
    wide=np.median([np.ptp(m.U[v][np.flatnonzero(r)]) for v in(vf,'side') for r in A[v][np.flatnonzero(A[v].any(1))][::7]]);q_=float(np.clip(wide/.2,m.k,1.)) # small sizes follow the width of the locks
    full={v:close(A[v]|m.mask(v,*up)&grow(A[v],int(.05*m.k/m.px[v])),max(2,int(.008*m.k/m.px[v]))) for v in A};core={}
    for v in A:
        r=max(2,int(.11*wide/m.px[v]));core[v]=opened(full[v],r)
        if core[v].sum()<.4*full[v].sum(): core[v]=opened(full[v],max(1,r//2))
    def ext(v):
        """left and right rim of the body at every height"""
        M=core[v];o=np.full((len(zg),2),np.nan);Z=m.Z[v]
        for i,z in enumerate(zg):
            y=int(round((Z[0]-z)/m.px[v]))
            if 0<=y<len(M):
                x=m.U[v][np.flatnonzero(M[y])]
                if len(x)>2: o[i]=x.min(),x.max()
        return o
    F,D=ext(vf),ext('side')
    if vf=='front' and 'back' in A and A['back'].sum()>100: # hidden behind the head in front: the back picture knows how far it goes
        G=ext('back');j=np.isfinite(F[:,0])&np.isfinite(G[:,0]);hid=X and (grow(m.mask('front',*X),6)&A['front']).sum()>50
        if hid and j.any(): F[j,0]=np.where(np.minimum(F[j,0],G[j,0])<F[j,0]-.06,G[j,0],F[j,0]) if A['front'].sum()<.6*A['back'].sum() else F[j,0]
    def fill(E):
        g=np.isfinite(E[:,0]);a,b=np.flatnonzero(g)[[0,-1]];c=np.interp(zg,zg[g],(E[g,0]+E[g,1])/2);w=np.interp(zg,zg[g],(E[g,1]-E[g,0])/2)
        if a>0: w[:a]=w[a]*np.sqrt(np.linspace(0,1,a)) # goes on in the other picture: runs out in a point
        if b<len(zg)-1: k=len(zg)-1-b;w[b+1:]=w[b]*np.sqrt(np.clip(1-(np.arange(1,k+1)/k)**2,0,1))
        s_=max(2,int(.03*q_/dz));c,w=[blur1(np.pad(q,4*s_,mode='edge'),s_)[4*s_:-4*s_] for q in(c,w)];e=np.minimum(np.arange(len(zg)),np.arange(len(zg))[::-1])*dz;return c,np.maximum(w*np.sqrt(np.clip(e/(.012*q_),0,1)),1e-3*q_)
    (cx,hx),(cy,hy)=fill(F),fill(D);ov=oval(zg,cx,cy,hx,hy)[0]
    sil={v:Map2(soft2(core[v]|(m.L[v]>0)&~full[v],2),m.B[v]) for v in(vf,'side')} # where a picture shows background there is no hair
    cov=[]
    for q in up:
        if m.kd[q][0] not in('ribbon','ornament'): continue
        try: Y,sy,M,b,_=sheet(m,q);cov.append((Y,sy,M,b,m.kd[q][0]=='ribbon'))
        except ValueError: pass
    def body(p):
        d=ov(p)
        near=np.flatnonzero(d<.06*q_)
        if len(near):
            P=p[near];e=d[near]
            for v,i in((vf,0),('side',1)): e=S.smax(e,sil[v](P[:,i],P[:,2]).astype(np.float32),.012*q_)
            for Y,sy,M,b_,rb in cov: # no hair before the ribbon, neither from the front nor from the side: the body lies behind the whole sheet, which runs out softly above and below
                f_=(P[:,1]-Y(P[:,0],P[:,2]))/sy(P[:,0],P[:,2])-.010*q_;f_=np.maximum(f_,np.maximum(b_[4]-P[:,2],P[:,2]-b_[5])*.7 if rb else M(P[:,0],P[:,2])-.03*q_);e=S.smax(e,-f_.astype(np.float32),.03*q_)
            d=d.astype(np.float32);d[near]=e
        return d.astype(np.float32)
    # locks that leave the body
    pa={v:paths(full[v]&A[v]&~grow(core[v],1),core[v],m.U[v],m.Z[v],m.px[v],.18*max(wide,.1*q_)) for v in(vf,'side')};T=[];used=set();ip=lambda c,j,t=np.linspace(0,1,18):np.interp(t,np.linspace(0,1,len(c)),c[:,j]);at=lambda a:lambda z:np.interp(z,zg,a)
    for a in sorted(pa[vf],key=lambda c:-len(c)):
        best=None
        for i,b in enumerate(pa['side']):
            q=(min(a[:,1].max(),b[:,1].max())-max(a[:,1].min(),b[:,1].min()))/max(np.ptp(a[:,1]),np.ptp(b[:,1]),1e-3)
            if i not in used and q>.45 and (best is None or q>best[0]): best=(q,i)
        r=ip(a,2)
        if best: used.add(best[1]);b=pa['side'][best[1]];P=np.stack([ip(a,0),ip(b,0),ip(a,1)],1);r=(r+ip(b,2))/2
        else: z=ip(a,1);P=np.stack([ip(a,0),at(cy)(z),z],1)
        T.append((P,r))
    for i,b in enumerate(pa['side']):
        if i not in used: z=ip(b,1);T.append((np.stack([at(cx)(z),ip(b,0),z],1),ip(b,2)))
    G=[]
    for P,r in T:
        r=np.minimum(r,.16*wide);r[-4:]*=[.85,.62,.36,.06];d=P[0]-P[2];d/=np.linalg.norm(d)+1e-6;q=P[0]+d*.03*q_;c=np.array([at(cx)(P[0][2]),at(cy)(P[0][2]),P[0][2]]);P=np.r_[[P[0]+(c-P[0])*.35,(q+P[0])/2],P];r=np.r_[r[0],r[0],r];G.append(S.tube(P,np.maximum(r,max(.0025*q_,.0015)),.7))
    # the stem: where the hair of the head and the locks meet
    t=tie(m,it,A,up,X) if X else None
    if t is not None:
        a,u=t;z=float(np.clip(a[2],zg[0]+.03*q_,zg[-1]-.03*q_));c=np.array([at(cx)(z),at(cy)(z),z]);R_=.17*wide;G.append(S.tube(np.array([c,c*.45+a*.55,a,a+u*R_]),np.array([1.8,1.6,1.4,1.3])*R_));say(f'  {it}: tied to the head at {a.round(2)}')
    say(f'  {it}: a body {2*hx.max():.2f} wide and {2*hy.max():.2f} deep, {len(T)} locks of their own')
    def f(p):
        p=np.asarray(p,np.float32);d=body(p)
        for g,lo,hi in G:
            k=np.flatnonzero(((p>lo-.03*q_)&(p<hi+.03*q_)).all(1))
            if len(k): d[k]=S.smin(d[k],np.asarray(g(p[k]),np.float32),.012*q_)
        return d
    lo=np.float32([(cx-hx).min(),(cy-hy).min(),zg[0]]);hi=np.float32([(cx+hx).max(),(cy+hy).max(),zg[-1]])
    for _,a,b in G: lo=np.minimum(lo,a);hi=np.maximum(hi,b)
    return f,lo-.02*q_-.008,hi+.02*q_+.008
def opencloth(m,it,say):
    """cloth that hangs open in front: the skirt of a coat, a cloak. A thin wall round the body; where the front picture shows what is behind it, its front half is open. A lining is the same wall seen from inside"""
    import sdf as S
    lin=m.kd[it][0]=='lining';co=m.on(it)[0] if lin else it
    if lin and m.kd.get(co,[''])[0]!='open': raise ValueError(f'{it}: "lining on X" needs an X of the kind "open"')
    if not m.on(co): # a skirt or cloak: three clean lines. A collar lies `on` something and is made below
        import cloth as CL
        try: return CL.openskirt(m,m.I,co,say,lining=lin)
        except ValueError as e: say(f'  {co}: {e}: made the simple way')
    A={v:main(m.mask(v,co)) for v in m.L};zz=lambda v:m.Z[v][np.flatnonzero(A[v].any(1))]
    if 'back' in A and A['front'].any() and A['side'].any(): # specks of its colour far from where the other two pictures show it
        z_=np.r_[zz('front'),zz('side')];A['back']=A['back']&((m.Z['back']>z_.min()-.05)&(m.Z['back']<z_.max()+.05))[:,None]
    top=max(zz(v).max() for v in A if A[v].any());low=min(zz(v).min() for v in A if A[v].any());zg=np.linspace(low,top,300);dz=zg[1]-zg[0]
    def rim(v):
        o=np.full((len(zg),2),np.nan)
        for i,z in enumerate(zg):
            y=int(round((m.Z[v][0]-z)/m.px[v]))
            if 0<=y<len(A[v]):
                x=m.U[v][np.flatnonzero(A[v][y])]
                if len(x)>2: o[i]=x.min(),x.max()
        g=np.isfinite(o[:,0]);k=max(2,int(.02/dz));return [blur1(np.interp(zg,zg[g],o[g,j]),k) for j in(0,1)]
    F=rim('front')
    if 'back' in A and A['back'].any(): B=rim('back');F=[np.minimum(F[0],B[0]),np.maximum(F[1],B[1])]
    D=rim('side')
    for q,g_ in((F,(-1,1)),(D,(0,1))): # a hem that hangs lower in one place keeps its width
        for j,sg in enumerate(g_):
            if not sg: continue
            i=int(np.argmax(q[j][:len(zg)//2]*sg));q[j][:i]=q[j][i]
    cx,cy=(F[0]+F[1])/2,(D[0]+D[1])/2;hx,hy=(F[1]-F[0])/2,(D[1]-D[0])/2;b=oval(zg,cx,cy,hx,hy);t=next((float(q) for q in m.kd[it][1:] if q.replace('.','',1).isdigit()),.012);R=lambda v:max(2,int((.03 if v=='back' else .012)/m.px[v]))
    on_top=[i for i,w in enumerate(m.T,1) if co in m.on(w[1]) and m.kd[w[1]][0]!='lining'];C={v:Map2(soft2(close(A[v]|np.isin(m.L[v],on_top)&grow(A[v],int(.25/m.px[v])),R(v)),2),m.B[v]) for v in A}
    def f(p):
        p=np.asarray(p,np.float32);d=b[0](p);z=np.clip(p[:,2],zg[0],zg[-1]);y=(p[:,1]-np.interp(z,zg,cy))/np.maximum(np.interp(z,zg,hy),.01)
        wall=np.maximum(d,-d-t) if not lin else np.maximum(d+t*.8,-d-t*1.7);w=sm(-.15,.25,y) # 1 = the back half
        e=C['front'](p[:,0],p[:,2])-.6*w
        if 'back' in C: e=np.maximum(e,C['back'](p[:,0],p[:,2])-.6*(1-w))
        if 'back' in C: e=np.maximum(e,np.minimum(C['front'](p[:,0],p[:,2]),C['back'](p[:,0],p[:,2]))-.004) # where neither front nor back picture shows it there is none
        e=np.maximum(e,C['side'](p[:,1],p[:,2])-.05);e=np.maximum(e,np.maximum(p[:,2]-top,low-p[:,2]));return S.smax(wall,e+(.004 if lin else 0),.003).astype(np.float32)
    say(f'  {it}: open cloth from {low:.2f} to {top:.2f}');return f,b[1]-.02,b[2]+.02
def field(I,O,it,say=print):
    m=Maps(I)
    if m.kd[it][0] in('open','lining'): return opencloth(m,it,say)
    return locks(m,it,say) if m.kd[it][0]=='locks' else flat(m,it,say)
