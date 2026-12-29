"""Eyes with real eyeballs, sockets and lids for faces that are not realistic people: cartoon, orc, animal, one eye or many. (parts.txt: lidded on face)
Front map: the opening between the lids. Side map: how far back its inner and outer corner lie. From both: a ball that fills the opening, the skin moved to where the lids are, lids of a real thickness round the ball."""
import os,json,hashlib,numpy as np
import sdf as S
CODE=hashlib.md5(open(os.path.abspath(__file__)).read().encode()).hexdigest()
NA=160 # corners of an opening
sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1))
def labels(I,p):
    """the map this part is on, and which numbers on it hide what is behind them (a nose before the corner of an eye)"""
    import pmap as PT
    L=np.load(f"{I.d}/map/{p['view']}{p['map']}.npy");T=[t for t in PT.table(os.path.basename(I.d.rstrip('/'))) if t[0]==p['map']]
    return L,[i for i,t in enumerate(T,1) if t[3].split()[0] in('solid','mass','plate','ring','glasses','studs')]
def opening(I,a,p):
    """the outline of one opening as the front picture shows it: (NA,2) across and up, and which of it is really seen. Where a nose hides it, it goes on round"""
    import pmap as PT
    M,_=PT.mask(I,a,(),False,.006);a0,a1,b0,b1=I.box('dressed','front');h,w=M.shape;L,hide=labels(I,p);H=np.isin(L,hide);M=whites(I,M,H,np.isin(L,[i for i,t in enumerate(PT.table(os.path.basename(I.d.rstrip('/'))),1) if t[0]==p['map'] and t[3].split()[0] in('round','legs')]))
    y,x=np.nonzero(M);cx,cy=(x.min()+x.max()+1)/2,(y.min()+y.max()+1)/2;rx,ry=(x.max()-x.min()+1)/2,(y.max()-y.min()+1)/2;th=np.arange(NA)*2*np.pi/NA;r=np.linspace(0,1.6,260);X=cx+np.outer(np.cos(th),r)*rx;Y=cy-np.outer(np.sin(th),r)*ry
    g=lambda Q,X,Y:Q[np.clip(Y.astype(int),0,h-1),np.clip(X.astype(int),0,w-1)];IN=g(M,X,Y);k=np.array([np.flatnonzero(q)[-1] if q.any() else 0 for q in IN]);R=r[k]
    if True: R=rounded(R,th)
    e=4./min(rx,ry);seen=~g(H,cx+np.cos(th)*(R+e)*rx,cy-np.sin(th)*(R+e)*ry)
    for _ in range(3): seen=seen&np.roll(seen,1)&np.roll(seen,-1)
    if seen.sum()>NA*.3: i=np.flatnonzero(seen);R=np.interp(np.arange(NA),np.r_[i-NA,i,i+NA],np.tile(R[i],3))
    else: seen[:]=True
    for _ in range(3): R=(np.roll(R,1)+2*R+np.roll(R,-1))/4
    u=a0+(cx+np.cos(th)*R*rx)/w*(a1-a0);z=b1-(cy-np.sin(th)*R*ry)/h*(b1-b0);return snap(I,np.stack([u,z],1),seen),seen
def whites(I,M,H,skin):
    """the map takes the dark lashes for the eye, or loses the iris. Where the white of the eye is clearly seen, the opening is the convex area round the white"""
    import pmap as PT
    from pictures_on import lab
    h,w=M.shape;im=I.img('dressed','front');im=im[np.ix_(((np.arange(h)+.5)*im.shape[0]/h).astype(int),((np.arange(w)+.5)*im.shape[1]/w).astype(int))];y,x=np.nonzero(M);n=int(.35*np.ptp(y))+3;q=np.s_[max(y.min()-n,0):y.max()+n,max(x.min()-n,0):x.max()+n];X=lab(im[q][...,:3]);m=M[q];ch=np.hypot(X[...,1],X[...,2]);ring=~m&skin[q]
    if ring.sum()<50: return M
    sk=np.median(X[ring],0);d=np.linalg.norm((X-sk)[...,1:],axis=2);L_=X[...,0];top=np.quantile(L_[m],.95)
    W=m&(ch<.85*np.hypot(*sk[1:]))&(L_>.62*top)&(d>.04)
    if W.sum()<.1*m.sum(): return M
    K=np.zeros_like(W)
    for r in PT.runs(W): # crumbs do not count
        if sum(c-b for _,b,c in r)>.025*m.sum():
            for yy,b,c in r: K[yy,b:c]=1
    if K.sum()<.1*m.sum(): return M
    nb=H[q]
    for _ in range(6): nb=nb|np.roll(nb,1,0)|np.roll(nb,-1,0)|np.roll(nb,1,1)|np.roll(nb,-1,1)
    K|=m&nb;V=PT.hullfill(K);yk=np.flatnonzero(V.any(1))
    if V.sum()<.25*m.sum() or m.sum()<1.3*V.sum(): return M # the map is right already
    o=np.zeros_like(M);xx=np.arange(V.shape[1]);wd=np.ptp(np.flatnonzero(V.any(0)))+1;hi=len(yk) # the lid goes on in a bow over the iris, where no white is seen
    c=np.flatnonzero(V.any(0));t=np.array([np.flatnonzero(V[:,i])[0] for i in c],float);b=np.array([np.flatnonzero(V[:,i])[-1] for i in c],float);k0=np.array([np.flatnonzero(K[:,i])[0] if K[:,i].any() else 1e9 for i in c]);k1=np.array([np.flatnonzero(K[:,i])[-1] if K[:,i].any() else -1e9 for i in c])
    for e,kk,sg in((t,k0,-1),(b,k1,1)):
        off=np.abs(kk-e)>max(2,.06*hi);z=np.flatnonzero(np.diff(np.r_[0,off,0]))
        for i,j in z.reshape(-1,2):
            if j-i>.12*wd and i>.06*wd and j<.94*wd: u=np.linspace(-1,1,j-i);e[i:j]+=sg*(1-u*u)*min(.1*(j-i),.12*hi)
    for i,u,v in zip(c,t,b): V[max(int(round(u)),0):int(round(v))+1,i]=1
    o[q]=V;return o
def outward(P):
    T=np.roll(P,-1,0)-np.roll(P,1,0);N=np.stack([T[:,1],-T[:,0]],1);N/=np.linalg.norm(N,axis=1)[:,None]+1e-9;return N*np.sign(((P-P.mean(0))*N).sum(1).mean())
def light(I,P,N,s):
    """how light the front picture is at the distances s from the points P along N"""
    im=I.img('dressed','front');h,w=im.shape[:2];a0,a1,b0,b1=I.box('dressed','front');X=P[:,0][:,None]+N[:,0][:,None]*s;Z=P[:,1][:,None]+N[:,1][:,None]*s;x=np.clip((X-a0)/(a1-a0)*w-.5,0,w-1.01);y=np.clip((b1-Z)/(b1-b0)*h-.5,0,h-1.01);i,j=x.astype(int),y.astype(int);u,v=x-i,y-j;L=im[...,:3]@np.array([.3,.59,.11]);return (L[j,i]*(1-u)+L[j,i+1]*u)*(1-v)+(L[j+1,i]*(1-u)+L[j+1,i+1]*u)*v
def snap(I,P,seen):
    """the map is right to a few dots; the eye in the picture ends where light turns into the dark line of the lid"""
    hh=np.ptp(P[:,1])/2;m=float(min(.28*hh,.014));s=np.linspace(-m,m,29);N=outward(P);L=light(I,P,N,np.r_[s[0]-.003,s,s[-1]+.003]);G=np.maximum(L[:,:-2]-L[:,2:],0)*np.exp(-.5*(s/(.6*m))**2);G=np.where(G>.06,G,0)**2*seen[:,None];k=np.exp(-.5*(np.arange(-14,15)/6.)**2)
    a=sum(np.roll((G*s).sum(1),i)*c for i,c in zip(range(-14,15),k));b=sum(np.roll(G.sum(1),i)*c for i,c in zip(range(-14,15),k));P=P+N*(a/(b+.004))[:,None]
    for _ in range(2): P=(np.roll(P,1,0)+2*P+np.roll(P,-1,0))/4
    return P
def rounded(R,th):
    """without notches: an opening between two lids is a convex shape, unless it is plainly a crescent"""
    X=np.stack([np.cos(th),np.sin(th)],1);P=X*R[:,None];ar=lambda R:.5*np.sum(R*np.roll(R,-1))*np.sin(th[1]);best=R.copy()
    for i in range(len(R)):
        for j in range(i+2,min(i+len(R)//2,i+len(R)-1)): # the line from i to j, seen from the middle
            k=np.arange(i+1,j)%len(R);a,b=P[i],P[j%len(R)];n=np.array([b[1]-a[1],a[0]-b[0]]);d=X[k]@n;c=a@n
            if c>0: best[k]=np.maximum(best[k],np.where(d>1e-9,c/np.maximum(d,1e-9),0)*(d>0))
    return best if ar(best)<1.3*ar(R) else R
def beside(I,O,p,P,seen):
    """how far back the points P of the opening lie, from the side map: a slanting plane  y = a + b|x| + c z.  None if the side map does not show this eye"""
    import pmap as PT
    ov=lambda q:(min(p['z'][1],q['z'][1])-max(p['z'][0],q['z'][0]))/max(1e-6,min(p['z'][1]-p['z'][0],q['z'][1]-q['z'][0]))
    C=[(k,q) for k,q in O['parts'].items() if q['view']=='side' and q['item']==p['item'] and ov(q)>.3]
    if not C: return None
    row=sorted({round(abs(sum(q['u'])/2),2) for q in O['parts'].values() if q['view']=='front' and q['item']==p['item'] and ov(q)>.3});m=round(abs(sum(p['u'])/2),2);near=[c for c in C if c[1]['area']>.3*max(q['area'] for _,q in C)]
    near.sort(key=lambda c:sum(c[1]['u']));rank=min(range(len(row)),key=lambda i:abs(row[i]-m)) # eyes further out lie further back
    groups=[r for i,r in enumerate(row) if not i or r-row[i-1]>.03];rank=sum(m>=r-.03 for r in groups)-1
    k,q=near[rank] if len(near)==len(groups) else max(C,key=lambda c:c[1]['area'])
    M,_=PT.mask(I,k,(),False,.006);a0,a1,b0,b1=I.box('dressed','side');h,w=M.shape;L,hide=labels(I,q);H=np.isin(L,hide);X=np.abs(P[:,0]);z0,z1=P[:,1].min(),P[:,1].max();cross=P[:,0].min()*P[:,0].max()<0 and min(abs(P[:,0].min()),P[:,0].max())>.25*np.ptp(P[:,0]);A_=[];B_=[]
    for t in np.linspace(.12,.88,24):
        zf=z0+(z1-z0)*t;zs=q['z'][0]+(q['z'][1]-q['z'][0])*t;y=int(np.clip((b1-zs)/(b1-b0)*h,0,h-1));e=np.flatnonzero(M[y])
        if len(e)<3: continue
        ya,yb=a0+e[0]/w*(a1-a0),a0+(e[-1]+1)/w*(a1-a0);d=P[:,1]-zf;c=np.flatnonzero(d*np.roll(d,-1)<=0)
        if len(c)<2: continue
        xi,xo=min(c,key=lambda i:X[i]),max(c,key=lambda i:X[i])
        if cross: A_+=[[1,0,zf]];B_+=[ya];A_+=[[1,X[xo],zf]];B_+=[ya*.6+yb*.4];continue
        if seen[xi] and not H[y,max(e[0]-5,0)]: A_+=[[1,X[xi],zf]];B_+=[ya]
        if seen[xo] and not H[y,min(e[-1]+5,w-1)]: A_+=[[1,X[xo],zf]];B_+=[yb]
    if len(A_)<8: return None
    A_,B_=np.array(A_),np.array(B_);W=np.ones(len(B_));c0=np.array([1,X.mean(),(z0+z1)/2]);sx=max(np.ptp(X),1e-3);sz=z1-z0
    for _ in range(6):
        Q=np.r_[A_*W[:,None],[[0,sx,0]],[[0,0,sz*1.5]]];v=np.linalg.lstsq(Q,np.r_[B_*W,.45*sx if not cross else 0,0],rcond=None)[0];e=np.abs(A_@v-B_);W=1/np.sqrt(1+(e/.015)**2)
    v[1]=np.clip(v[1],-.3,2.);v[2]=np.clip(v[2],-.8,.8);b=np.median(B_-A_[:,1:]@v[1:]);return np.array([b,v[1],v[2]])
def folds(I,P,hh,up):
    """how far from the lid's edge the picture shows a fold (a dark line along the lid), or None"""
    N=outward(P);k=np.flatnonzero(N[:,1]*(1 if up else -1)>.75)
    if len(k)<8: return None
    s=np.linspace(0,1.5*hh,90);l=np.median(light(I,P[k],N[k],s),0);l=np.convolve(np.pad(l,2,mode='edge'),np.ones(5)/5,'valid');i0=next((i for i in range(2,60) if l[i]>=l[i-1] and l[i]>=l[i+1] and l[i]>l[:i+1].min()+.05),4);C=[] # behind the dark line of the lashes
    for i in range(max(i0,9)+2,80):
        if l[i]>min(l[i-1],l[i+1]): continue
        pr=min(l[i0:i].max(),l[i:min(i+25,90)].max())-l[i]
        if pr>.022: C.append((float(s[i]),float(pr)))
    return None if not C else C[0] if up else C[-1]
def fit(I,item,face,lo,hi,say=print,**k):
    """one record for every eye: the opening, its ball, how the skin has to move"""
    import pmap as PT
    O=json.load(open(I.d+'/parts.json'));F=[(a,p) for a,p in O['parts'].items() if p['item']==item and p['view']=='front'];big=max([p['area'] for _,p in F],default=0);E=[]
    for a,p in F:
        if p['area']<.12*big: continue
        P,seen=opening(I,a,p);v=beside(I,O,p,P,seen);X=np.abs(P[:,0]);w,hh=np.ptp(P[:,0])/2,np.ptp(P[:,1])/2;sd=1. if P[:,0].mean()>=0 else -1.;mid=P.min(0)/2+P.max(0)/2;cross=abs(mid[0])<.3*w
        yf,ok=S.cast(face,np.stack([P[:,0],np.full(NA,lo[1]-.3),P[:,1]],1),np.tile(S.A([0,1,0]),(NA,1)));yf=np.where(ok,yf[:,1],np.nan);yf=np.where(np.isfinite(yf),yf,np.nanmedian(yf) if ok.any() else lo[1])
        if v is None: v=np.linalg.lstsq(np.r_[np.c_[np.ones(NA),X,P[:,1]],[[0,.1,0],[0,0,1.]]],np.r_[yf,0,0],rcond=None)[0];src='the face'
        else: src='the side map'
        R3=np.stack([P[:,0],v[0]+v[1]*X+v[2]*P[:,1],P[:,1]],1);n=np.array([0. if cross else v[1]*sd,-1,v[2]]);n/=np.linalg.norm(n);m=np.array([mid[0],v[0]+v[1]*abs(mid[0])+v[2]*mid[1],mid[1]]);q=R3-m;q-=np.outer(q@n,n);rw=np.linalg.norm(q,axis=1).max();rnd=hh/max(w,1e-6)
        flat=k.get('flat') or float(np.interp(rnd,[.55,.9],[1.,.72]));t=k.get('lid') or float(np.clip(.09*hh,.0075,.016));up=np.array([0,0,1.]);x_=np.cross(up,n);x_/=np.linalg.norm(x_);z_=np.cross(n,x_);B=np.stack([x_,n,z_],1)
        R=rw*k.get('size',1.1)
        for _ in range(14): # large enough that it is seen through the whole opening
            r_=np.array([R,flat*R,R]);f,_,_=S.ellipsoid([0,0,0],r_,S.A(B));c=m-n*(flat*R*.75)
            for _ in range(5):
                y,ok=ybal(c,r_,B,P,t);
                if ok.mean()<.5: break
                c=c+np.array([0,1.,0])*np.median((R3[:,1]-y)[ok])
            ny=normal(c,r_,B,np.stack([P[:,0],y,P[:,1]],1))[:,1]
            if ok.all() and ny.max()<-.22: break
            R*=1.05
        y=np.where(ok,y,R3[:,1]);fu,fl=folds(I,P,hh,True),folds(I,P,hh,False)
        e=dict(part=a,seen=seen,P=P,mid=mid,w=w,hh=hh,c=c,r=r_,B=B,t=t,y=y,yf=yf,fu=float(np.clip(fu[0],.25*hh,1.3*hh)) if fu else .55*hh,fl=float(np.clip(fl[0],.25*hh,1.6*hh)) if fl else .5*hh,du=1. if fu else .5,dl=.8 if fl else 0.);E.append(e)
        say(f"  eye {a}: {2*w:.3f} wide {2*hh:.3f} high, depth from {src}, turned {np.degrees(np.arctan2(v[1],1)):.0f}, ball {R:.3f} flat {flat:.2f}, lids {t:.3f} thick, fold above {e['fu']:.3f}{'' if fu else ' (none seen)'}, below {e['fl']:.3f}{'' if fl else ' (none seen)'}, skin moved {np.median(y-yf):+.3f} (from {(y-yf).min():+.3f} to {(y-yf).max():+.3f})")
    I.__dict__.setdefault('openings',{})[item]=[(e['part'],e['P']) for e in E];return E
def ybal(c,r,B,P,t):
    """where a line from the front through P meets the ball grown by t"""
    r=r+t;o=(np.stack([P[:,0],np.zeros(len(P)),P[:,1]],1)-c)@B/r;d=(np.array([0,1.,0])@B)/r;a=d@d;b=o@d;g=b*b-a*((o*o).sum(1)-1);ok=g>0;return (-b-np.sqrt(np.maximum(g,0)))/a,ok
def normal(c,r,B,p): g=((p-c)@B)/r**2@B.T;return g/(np.linalg.norm(g,axis=1)[:,None]+1e-9)
def balls(E):
    L=[S.ellipsoid(e['c'],e['r'],S.A(e['B'])) for e in E];return (lambda p:np.min([f(p) for f,_,_ in L],0).astype(np.float32)),np.min([l for _,l,_ in L],0)-.004,np.max([h for _,_,h in L],0)+.004
def flat2(f,lo,hi,h):
    """a function of (across, up) kept as a grid, so that asking it is quick"""
    lo=np.asarray(lo,float);n=np.ceil((np.asarray(hi)-lo)/h).astype(int)+2;X,Y=np.meshgrid(lo[0]+np.arange(n[0])*h,lo[1]+np.arange(n[1])*h,indexing='ij');Q=np.stack([X.ravel(),Y.ravel()],1).astype(np.float32);F=np.concatenate([np.asarray(f(Q[i:i+20000]),np.float32) for i in range(0,len(Q),20000)]).reshape(n)
    def g(q): a=np.clip((q-lo)/h,0,n-1.001);i=a.astype(int);u,v=(a-i).T;i,j=i.T;return ((F[i,j]*(1-u)+F[i+1,j]*u)*(1-v)+(F[i,j+1]*(1-u)+F[i+1,j+1]*u)*v).astype(np.float32)
    return g
def clear(I,E):
    """what may not be covered by the nose that melts into the face later: the balls, and the free view on them that the front picture shows"""
    import pmap as PT
    f,lo,hi=balls(E);V=[(e,PT.field(I,dict(part=e['part'],holes=True)),S.poly2(e['P'])[0]) for e in E];lo=np.array(lo);lo[1]-=.25;ln=[(lambda d:(d/-d[1])[[0,2]])(e['B'][:,1]+np.array([0,-1.,0])) for e in E]
    def g(p):
        b=f(p);d=b+.012
        for (e,o,q),l_ in zip(V,ln):
            k=(np.abs(p[:,[0,2]]-e['mid'])<np.array([e['w'],e['hh']])+.05).all(1)&(b<.08)
            if k.any(): P_=p[k];d[k]=np.minimum(d[k],np.maximum(np.maximum(np.maximum(o(P_[:,0],P_[:,2])-.012,q(P_[:,[0,2]]-b[k][:,None]*l_))+.003,-(P_-e['c'])@e['B'][:,1]-.1*e['r'][1]),b[k]-.045))
        return d.astype(np.float32)
    return g,lo,hi
def socket(face,lo,hi,E):
    """the face with sockets and lids"""
    if not E: return face,lo,hi
    G=[]
    for e in E:
        P=e['P'];N=outward(P);ex=np.where(P[:,1]>e['mid'][1],e['fu'],e['fl']);C=[P];D=[e['y']-e['yf']]
        for s in(.5,1.): # the lids lie on the ball as far as the fold
            Q=P+N*(ex*s)[:,None];y,ok=ybal(e['c'],e['r'],e['B'],Q,e['t']);yf,o2=S.cast(face,np.stack([Q[:,0],np.full(NA,lo[1]-.3),Q[:,1]],1),np.tile(S.A([0,1,0]),(NA,1)));k=ok&o2;k&=np.abs(y-yf[:,1]-D[0])<.6*e['hh'];C.append(Q[k]);D.append((y-yf[:,1])[k])
        C=np.concatenate(C)[::3];D=np.concatenate(D)[::3];dr=e['B'][:,1]+np.array([0,-1.,0]);lean=(1.,(dr/-dr[1])[[0,2]]*np.array([1,1]));rc=max(e['fu'],e['fl'])+.55*max(e['w'],e['hh'])+1.2*float(np.abs(D).max());G.append(dict(e,lean=lean,of=flat2(S.poly2(P)[0],P.min(0)-rc-.02,P.max(0)+rc+.02,.0016),C=C,D=D,ex=max(e['fu'],e['fl']),reach=rc,ball=S.ellipsoid(e['c'],e['r'],S.A(e['B']))[0]))
    yb,ya=float(hi[1]),float(lo[1]);ym=ya+(yb-ya)*.42
    def shift(p):
        """how far the skin is moved at these places, and how steeply that changes"""
        num=np.zeros(len(p));den=np.zeros(len(p));w0=np.zeros(len(p))
        for g in G:
            L=g['reach'];q=p[:,[0,2]];k=np.flatnonzero((np.abs(q-g['mid'])<np.array([g['w'],g['hh']])+L).all(1))
            if not len(k): continue
            o=g['of'](q[k]);t_=np.clip((g['P'][:,1].min()+.35*g['hh']-q[k,1])/(.5*g['hh']),0,1);w=1-sm(g['ex']*.8*(1-t_)+.008*t_,L*(1-t_)+min(L,.09)*t_,o);j=w>0;k,w=k[j],w[j];d=((q[k][:,None]-g['C'][None])**2).sum(2);a=1/(d+(.12*g['hh'])**2)**1.5;v=(a@g['D'])/a.sum(1);num[k]+=w*w*v;den[k]+=w;w0[k]=np.maximum(w0[k],w)
        return np.where(den>0,num/np.maximum(den,1e-6),0.)
    A0=np.min([g['mid']-[g['w'],g['hh']]-g['reach'] for g in G],0)-.01;A1=np.max([g['mid']+[g['w'],g['hh']]+g['reach'] for g in G],0)+.01;sg_=flat2(lambda q:shift(np.stack([q[:,0],q[:,0],q[:,1]],1)),A0,A1,.004)
    slope=max([1.]+[float(np.sqrt(1+(1.5*np.abs(g['D']).max()/max(g['reach']-g['ex']*.8,1e-3))**2)) for g in G])
    def f(p):
        p=np.asarray(p,np.float32);t=np.clip((yb-p[:,1])/(yb-ym),0,1);t=t*t*(3-2*t);D=sg_(p[:,[0,2]])*t;q=p.copy();q[:,1]-=D.astype(np.float32);mv=np.abs(D)>1e-5;d=np.array(face(q),np.float32);d[mv]/=slope
        for g in G:
            k=np.flatnonzero((np.abs(p[:,[0,2]]-g['mid'])<np.array([g['w'],g['hh']])+g['reach']).all(1)&(p[:,1]<g['c'][1]+g['r'].max()))
            if not len(k): continue
            P_=p[k];o=g['of'](P_[:,[0,2]]-(g['ball'](P_)*g['lean'][0])[:,None]*g['lean'][1]);b=g['ball'](P_);v=d[k];t_=g['t'];up=P_[:,2]>g['mid'][1];edge=1+.35*np.exp(-(np.maximum(o,0)/(1.2*t_))**2) # the edge of a lid is a little thicker
            v=S.smin(v,(b-t_*edge).astype(np.float32),1.2*t_);z=np.clip(np.abs(P_[:,2]-g['mid'][1])/(.5*g['hh']),0,1)
            v=v+np.where(up,g['du'],g['dl'])*.5*t_*z*np.exp(-((o-np.where(up,g['fu'],g['fl']))/t_)**2) # the fold
            v=np.maximum(v,-(b+.012));v=S.smax(v,-np.maximum(o,-(P_-g['c'])@g['B'][:,1]-.1*g['r'][1]).astype(np.float32),.6*t_);d[k]=v
        return d.astype(np.float32)
    m=max(float(np.abs(g['D']).max()) for g in G)+.02;return f,np.asarray(lo,np.float32)-np.float32([0,m,0]),np.asarray(hi,np.float32)
def rims(I,h,w):
    """for every opening: its window on a front map of this size, the distance to its edge there, and what a nose or the like hides there"""
    k=('rims',h,w)
    if k not in I.c:
        a0,a1,b0,b1=I.box('dressed','front');o=[]
        for it,L in I.openings.items():
            for a,P in L:
                L0,hide=labels(I,json.load(open(I.d+'/parts.json'))['parts'][a]);H=np.isin(L0,hide);x0,x1=[int(np.clip((v-a0)/(a1-a0)*w,0,w)) for v in(P[:,0].min()-.04,P[:,0].max()+.04)];y0,y1=[int(np.clip((b1-v)/(b1-b0)*h,0,h)) for v in(P[:,1].max()+.04,P[:,1].min()-.04)];X,Y=np.meshgrid(a0+(np.arange(x0,x1)+.5)/w*(a1-a0),b1-(np.arange(y0,y1)+.5)/h*(b1-b0));H=H[np.ix_(((np.arange(y0,y1)+.5)*H.shape[0]/h).astype(int),((np.arange(x0,x1)+.5)*H.shape[1]/w).astype(int))]
                o.append((it,a,np.s_[y0:y1,x0:x1],S.poly2(P)[0](np.stack([X.ravel(),Y.ravel()],1).astype(np.float32)).reshape(X.shape),H))
        I.c[k]=o
    return I.c[k]
def edged(I,M,items):
    """the area of these items on the front map, with the exact edge of the eyes: skin outside, eye inside. The line of the lashes belongs to the skin, also where a brow lies over it"""
    M=M.copy()
    for it,a,w,o,H in rims(I,*M.shape):
        m=M[w]
        if it in items: m[:]=(o<0)&~H
        elif m.any(): m[:]=(m&((o>0)|H))|((o>0)&(o<.008)&~H)
    return M
def behind(I,im,a,item):
    """an eye that a nose hides in part: the iris is round, so what is hidden looks like the other side of it. im, a: picture and its area, upper row first"""
    im=im.copy();a=a.copy()
    for it,_,w,o,H in rims(I,*a.shape):
        if it!=item or not (H&(o<.01)).any(): continue
        c=im[w];b=a[w];L=c[...,:3]@np.float32([.3,.59,.11]);v=(o<-.003)&~H;dark=v&(L<.45*np.quantile(L[v],.95))
        if dark.sum()<30: continue
        y,x=np.nonzero(dark);cx,cy=(np.quantile(x,.02)+np.quantile(x,.98))/2,(np.quantile(y,.02)+np.quantile(y,.98))/2;rx=np.ptp(np.quantile(x,[.02,.98]))/2;cy=min(cy,np.quantile(y,.02)+rx) if cy<y.max() else cy;Y,X=np.nonzero(H&(o<.012));done=np.zeros(len(Y),bool)
        for fx,fy in((1,0),(0,1),(1,1)):
            x2=np.round(2*cx-X if fx else X).astype(int);y2=np.round(2*cy-Y if fy else Y).astype(int);k=(x2>=0)&(x2<v.shape[1])&(y2>=0)&(y2<v.shape[0])&~done;k[k]=v[y2[k],x2[k]];c[Y[k],X[k]]=c[y2[k],x2[k]];b[Y[k],X[k]]=1;done|=k
    return im,a
def lash(I,h,w,item=None):
    """1 beside the openings, where the dark line of the lashes is no smear but wanted (item: inside, the rim of the eye itself)"""
    M=np.zeros((h,w),bool)
    for it,_,q,o,H in rims(I,h,w):
        if item is None or it==item: M[q]|=(o>.001)&(o<.008)&~H if item is None else (o<-.001)&(o>-.02)
    return M
def zone(I,eyes,v):
    """for every place of the skin: does it belong to a lid (0..1), and how far aside the paint is taken: the wall of a lid gets the colour of the line along its edge"""
    z=np.zeros(len(v),np.float32);mv=np.zeros((len(v),2),np.float32)
    for E in eyes.values():
        for e in E:
            ex=max(e['fu'],e['fl']);k=np.flatnonzero((np.abs(v[:,[0,2]]-e['mid'])<np.array([e['w'],e['hh']])+ex+.12).all(1)&(v[:,1]<e['c'][1]+.3*e['r'].max()))
            if not len(k): continue
            P=e['P'];N=outward(P);s=np.linspace(.0015,.008,12);l=light(I,P,N,s);i=l.argmin(1);t=np.where(l.max(1)-l.min(1)>.08,s[i],.003);g=np.exp(-.5*(np.arange(-12,13)/5.)**2);g/=g.sum();t=sum(np.roll(t,a)*b for a,b in zip(range(-12,13),g));ok=np.flatnonzero(e['seen'])
            q=v[k][:,[0,2]];o=S.poly2(P)[0](q);z[k]=np.maximum(z[k],1-sm(ex,ex+.10,o));r=np.flatnonzero((o<.008)&(o>-.03));C=(P+N*t[:,None])[ok];T_=t[ok]
            for a in range(0,len(r),4000):
                j=r[a:a+4000];d=((q[j][:,None]-P[ok][None])**2).sum(2);b=np.exp(-(d-d.min(1,keepdims=True))/(2*.006**2));b/=b.sum(1,keepdims=True);w=1-sm(.3,1.,o[j]/(b@T_));mv[k[j]]=((b@C-q[j])*w[:,None]).astype(np.float32)
    return z,mv
def free(I):
    """above 0 inside the openings as the front map shows them"""
    import pmap as PT
    L=[(P.min(0),P.max(0),S.poly2(P)[0],PT.field(I,dict(part=a,holes=True))) for Q in I.openings.values() for a,P in Q]
    def f(p):
        o=np.full(len(p),-.05,np.float32)
        for lo,hi,g,m in L:
            k=((p[:,[0,2]]>lo-.03)&(p[:,[0,2]]<hi+.03)).all(1)
            if k.any(): q=p[k][:,[0,2]];o[k]=np.maximum(o[k],.002-np.maximum(g(q),m(q[:,0],q[:,1])-.012))
        return o
    return f
