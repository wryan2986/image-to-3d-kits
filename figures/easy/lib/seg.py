# which part of the dressed picture is which piece, by colour. Gives the kit places and colours, so the builder does not have to read them
import numpy as np
def lab(c):
    c=np.clip(np.asarray(c,float),0,1);l=np.where(c>.04045,((c+.055)/1.055)**2.4,c/12.92);x=l@np.array([[.4124,.2126,.0193],[.3576,.7152,.1192],[.1805,.0722,.9505]])/np.array([.9505,1,1.089]);f=np.where(x>.008856,np.cbrt(x),7.787*x+16/116);return np.stack([116*f[...,1]-16,500*(f[...,0]-f[...,1]),200*(f[...,1]-f[...,2])],-1)
W=np.array([.45,1,1]) # light and shadow count less than the colour itself
def inner(M,k=2):
    N=M.copy()
    for _ in range(k): N=N&np.roll(N,1,0)&np.roll(N,-1,0)&np.roll(N,1,1)&np.roll(N,-1,1)
    return N if N.sum()>50 else M
def groups(im,k=6,join=26,n=5000):
    """main colours of a picture: [(share, median rgb, pixels)], the biggest first. Light and dark of one colour are one group"""
    c=im[...,:3][inner(im[...,3]>.5)];r=np.random.default_rng(1);c=c[r.permutation(len(c))[:n]];X=lab(c)*W;C=X[r.permutation(len(X))[:1]]
    for _ in range(k-1): d=((X[:,None]-C[None])**2).sum(2).min(1);C=np.r_[C,X[[int(np.argmax(d*(d<np.quantile(d,.985))))]]]
    for _ in range(14):
        a=((X[:,None]-C[None])**2).sum(2).argmin(1);C=np.array([X[a==i].mean(0) if (a==i).any() else C[i] for i in range(k)])
    g=[[i] for i in range(k) if (a==i).sum()>n*.004];hue=lambda i:C[i]
    def far(p,q): # colours that differ only in brightness belong together, but white and black do not belong to anything
        A,B=C[p],C[q];la,lb=np.hypot(*A[1:]),np.hypot(*B[1:]);dh=np.linalg.norm(A[1:]/max(la,14)-B[1:]/max(lb,14))*28+abs(la-lb)*.35;return dh+abs(A[0]-B[0])*.45
    while len(g)>1:
        d,i,j=min((max(far(p,q) for p in g[i] for q in g[j]),i,j) for i in range(len(g)) for j in range(i))
        if d>join: break
        g[j]+=g[i];del g[i]
    return sorted([(float(np.isin(a,q).mean()),c[np.isin(a,q)]) for q in g],key=lambda t:-t[0])
def three(c):
    """middle, lighter, lighter still: what the picture shows in plain light"""
    c=c[np.argsort(c@np.array([.3,.59,.11]))];k=len(c);return ['#%02X%02X%02X'%tuple(int(round(float(z)*255)) for z in np.median(c[int(k*p):max(int(k*p)+1,int(k*q))],0)) for p,q in((.42,.56),(.56,.7),(.7,.84))]
def vote(M,r):
    P=np.pad(M.astype(np.float32),((r+1,r),(r+1,r))).cumsum(0).cumsum(1);k=2*r+1;return P[k:,k:]-P[:-k,k:]-P[k:,:-k]+P[:-k,:-k]
def split(pics,dressed,r=None):
    """pics {name: [images]}. {name: mask} for one dressed view"""
    names=list(pics);F=dressed[...,3]>.5;X=lab(dressed[...,:3][F])*W;D=[]
    for n in names:
        c=np.concatenate([im[...,:3][inner(im[...,3]>.5)] for im in pics[n]]);q=np.random.default_rng(2);c=lab(c[q.permutation(len(c))[:1500]])*W;C=c[q.permutation(len(c))[:24]]
        for _ in range(8): a=((c[:,None]-C[None])**2).sum(2).argmin(1);C=np.array([c[a==i].mean(0) if (a==i).any() else C[i] for i in range(len(C))])
        w=np.bincount(a,minlength=len(C))/len(c);C=C[w>.012];D.append(np.concatenate([((x[:,None]-C[None])**2).sum(2).min(1) for x in np.array_split(X,max(1,len(X)//20000))]))
    D=np.exp(-np.sqrt(np.array(D))/6.);D/=D.sum(0)+1e-9;r=r or max(2,len(F)//110);S=[]
    for d in D: z=np.zeros(F.shape,np.float32);z[F]=d;S.append(vote(z,r))
    a=np.argmax(S,0);return {n:(a==i)&F for i,n in enumerate(names)}

def box(M,b,frac=.03):
    """left, right, bottom, top of a mask in picture numbers, without crumbs"""
    if M.sum()<60: return None
    H,W=M.shape;y,x=np.where(M);t=lambda q,n:np.interp([.002,.998],np.arange(len(q))/max(1,len(q)-1),np.sort(q))
    x0,x1=t(x,W);y0,y1=t(y,H);return [b[0]+x0/W*(b[1]-b[0]),b[0]+(x1+1)/W*(b[1]-b[0]),b[3]-(y1+1)/H*(b[3]-b[2]),b[3]-y0/H*(b[3]-b[2])]
def lean(P,pw,M,b):
    """how a round piece P (its own picture, pw wide) leans in the side view M: tilt in degrees (minus: back), middle y and z, how well it fits"""
    u=.012;H,W=M.shape;gy=np.arange(b[0]-.1,b[1]+.1,u);gz=np.arange(b[2]-.1,b[3]+.1,u);ix=((gy-b[0])/(b[1]-b[0])*W).astype(int);iz=((b[3]-gz)/(b[3]-b[2])*H).astype(int);ok=(ix>=0)&(ix<W);oz=(iz>=0)&(iz<H);T=np.zeros((len(gz),len(gy)),bool);T[np.ix_(oz,ok)]=M[np.ix_(iz[oz],ix[ok])];Z,Y=np.meshgrid(gz,gy,indexing='ij');cy,cz=Y[T].mean(),Z[T].mean();h,w=P.shape;k=pw/w;yy,xx=np.where(P);mx,my=xx.mean(),yy.mean();best=(-1,)
    for a in range(-48,49,4):
        r=np.radians(a);c,s=np.cos(r),np.sin(r);dy,dz=Y-cy,Z-cz
        # the piece turned by a, looked up backwards
        p=dy*c-dz*s;q=dy*s+dz*c;i=(mx+p/k).astype(int);j=(my-q/k).astype(int);g=(i>=0)&(i<w)&(j>=0)&(j<h);R=np.zeros(T.shape,bool);R[g]=P[j[g],i[g]];iou=(R&T).sum()/(R|T).sum()
        if iou>best[0]: best=(float(iou),a,cy,cz,((w/2-mx)*k*c+(my-h/2)*k*s,-(w/2-mx)*k*s+(my-h/2)*k*c))
    return dict(fit=best[0],tilt=-best[1],y=float(best[2]+best[4][0]),z=float(best[3]+best[4][1]))
