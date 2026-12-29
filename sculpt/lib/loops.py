"""Rings and buckle frames: closed loops. A picture often shows only a piece of one, because a strap runs through it. The whole loop is worked out from the piece that is seen
(a circle, an oval or a frame with round corners, also turned), then built as one closed bar that goes on under the strap."""
import os,numpy as np
import sdf as S
A=lambda x:np.asarray(x,np.float32)
def line(q,x,z):
    """distance to the middle line of the bar. q: across, up, half width, half height, turn, corner (2 round, 6 square)"""
    cx,cz,a,b,th,n=q[:6];c,s=np.cos(th),np.sin(th);x,z=x-cx,z-cz;u,v=(x*c+z*s)/a,(z*c-x*s)/b;U,V=np.abs(u)+1e-6,np.abs(v)+1e-6;r=(U**n+V**n)**(1/n);gu,gv=(U/r)**(n-1)/a,(V/r)**(n-1)/b
    return (r-1)/np.maximum(np.hypot(gu,gv),1e-6)
def search(f,x,d,n=420):
    """the smallest value near x (Nelder and Mead)"""
    k=len(x);P=np.array([x]+[x+d*(np.arange(k)==i) for i in range(k)]);F=np.array([f(p) for p in P])
    for _ in range(n):
        i=np.argsort(F);P,F=P[i],F[i];c=P[:-1].mean(0);r=c+(c-P[-1]);fr=f(r)
        if fr<F[0]: e=c+2*(c-P[-1]);fe=f(e);P[-1],F[-1]=(e,fe) if fe<fr else (r,fr)
        elif fr<F[-2]: P[-1],F[-1]=r,fr
        else:
            e=c+.5*(P[-1]-c);fe=f(e)
            if fe<F[-1]: P[-1],F[-1]=e,fe
            else: P[1:]=P[0]+.5*(P[1:]-P[0]);F[1:]=[f(p) for p in P[1:]]
    i=int(np.argmin(F));return P[i],float(F[i])
def seen_(I,a):
    """the piece itself, with its hole open. a may name two halves: rings.f4+rings.f5"""
    import pmap as PT
    m,v=PT.mask(I,a.split('+'),holes=True)[:2];return m,v if isinstance(v,str) else v['view']
def halves(Q):
    """the two sides of one ring, cut apart by the strap that runs through it"""
    w=lambda p:p['u'][1]-p['u'][0];h=lambda p:p['z'][1]-p['z'][0];o=[];used=set()
    C=sorted((max(p['u'][0],q['u'][0])-min(p['u'][1],q['u'][1]),a,b) for a,p in Q.items() for b,q in Q.items() if a<b and p['view']==q['view'] and w(p)<.65*h(p) and w(q)<.65*h(q) and max(h(p),h(q))<1.6*min(h(p),h(q)) and (min(p['z'][1],q['z'][1])-max(p['z'][0],q['z'][0]))>.6*max(h(p),h(q)))
    for g,a,b in C:
        if 0<g<1.3*max(h(Q[a]),h(Q[b])) and not {a,b}&used: used|={a,b};o.append((a,b))
    return o
def find(I,a,T):
    """the whole loop of which part a shows a piece: [across, up, half width, half height, turn, corner, half the bar], or None when it is no loop"""
    import pmap as PT
    M,v=seen_(I,a);L=np.load(f'{I.d}/map/{v}1.npy');nm=[t for t in T if t[0]==1];kd={i:t[3].split()[0] for i,t in enumerate(nm,1)};B=I.box('dressed',v);h,w=L.shape;y,x=np.nonzero(M)
    if len(y)<60: return None
    m=int(max(np.ptp(y),np.ptp(x))*.35)+4;y0,y1,x0,x1=max(y.min()-m,0),min(y.max()+m,h),max(x.min()-m,0),min(x.max()+m,w);st=max(1,int(max(y1-y0,x1-x0)/90));ys,xs=np.meshgrid(np.arange(y0,y1,st),np.arange(x0,x1,st),indexing='ij');l=L[ys,xs];on=M[ys,xs]
    free=[i for i,k in kd.items() if k in('flat','studs','plate')];soft=[i for i,k in kd.items() if k in('raised','solid')];W=np.where(on,1.,np.where(np.isin(l,free),0.,np.where(np.isin(l,soft),.4,1.)));X=B[0]+(xs+.5)*(B[1]-B[0])/w;Z=B[3]-(ys+.5)*(B[3]-B[2])/h;px=abs(B[1]-B[0])/w*st
    u0,u1,z0,z1=X[on].min(),X[on].max(),Z[on].min(),Z[on].max();aw,bw=(u1-u0)/2,(z1-z0)/2;bar=max(on.sum()*px*px/(2*np.pi*max(np.hypot(aw,bw)/1.414,1e-4))/2,px);best=None
    for n in(2.,5.):
        for th in(0.,.35,-.35):
            def loss(q):
                if min(q[2],q[3])<q[5]*1.05 or q[5]<px*.4 or max(q[2],q[3])>2.2*max(aw,bw): return 9.
                o=1/(1+np.exp(np.clip((np.abs(line([*q[:5],n],X,Z))-q[5])/(.45*px),-30,30)));return float((W*(o-on)**2).sum()/on.sum())+.03*max(abs(q[4])-.6,0)
            q,f=search(loss,np.array([(u0+u1)/2,(z0+z1)/2,max(aw-bar,2*bar),max(bw-bar,2*bar),th,bar]),np.array([aw*.2,bw*.2,aw*.2,bw*.2,.15,bar*.4]))
            f+=.02*abs(q[4]) if n>3 else 0.
            if best is None or f<best[0]-.004: best=(f,[*q[:5],n,q[5]])
    f,q=best;o=np.abs(line(q[:6],X,Z))<q[6];k=W>.9;iou=(o&on&k).sum()/max(((o|on)&k).sum(),1);g=np.linspace(0,2*np.pi,72,endpoint=False);r=lambda t:np.abs(t)
    if iou<.68 or min(q[2],q[3])<1.5*q[6]: return None
    return [round(float(c),4) for c in q]
def fits(I,a,T):
    f=find(I,a,T);return f if f and .35<f[2]/f[3]<2.9 else None
def build(s,q):
    """one closed bar, lying on what is below it; where a strap covers it in the picture it lies a little deeper"""
    import pmap as PT
    I=s.pics;Q=q['loop'];q={**q,'of':q.get('of') or q['part']};v=I.parts['parts'][q['of'].split('+')[0]]['view'] if getattr(I,'parts',None) else 'front';sg=-1. if q.get('flip') else 1.;d=A(dict(front=(0,-1,0),back=(0,1,0),side=(sg,0,0))[v]);i=1 if v=='side' else 0;f0,lo,hi=s.on(q['on']);r=Q[6]
    t=np.linspace(0,2*np.pi,96,endpoint=False);c,n=np.cos(t),np.sin(t);e=2/Q[5];x,z=Q[2]*np.sign(c)*np.abs(c)**e,Q[3]*np.sign(n)*np.abs(n)**e;U=Q[0]+x*np.cos(Q[4])-z*np.sin(Q[4]);Z=Q[1]+x*np.sin(Q[4])+z*np.cos(Q[4])
    M,_=seen_(I,q['of']);B=I.box('dressed',v);h,w=M.shape;seen=M[np.clip(((B[3]-Z)/(B[3]-B[2])*h).astype(int),0,h-1),np.clip(((U-B[0])/(B[1]-B[0])*w).astype(int),0,w-1)]
    o=np.zeros((96,3),np.float32);o[:,i]=U;o[:,2]=Z;o+=d*(np.abs(np.r_[lo,hi]).max()+.3);C,ok=S.cast(f0,o,np.tile(-d,(96,1)));D=C@d
    if ok.sum()<20: return None
    ok=ok&(np.abs(D-np.median(D[ok]))<.08) # a ray through a gap lands on the far side
    k=ok.copy()
    for _ in range(4): G=np.c_[U,Z,np.ones(96)][k];pl=np.linalg.lstsq(G,D[k],rcond=None)[0];pl[:2]=np.clip(pl[:2],-1.2,1.2);e_=D-np.c_[U,Z,np.ones(96)]@pl;k=ok&(np.abs(e_-np.median(e_[ok]))<2.5*np.median(np.abs(e_[ok]-np.median(e_[ok])))+.004)
    e_=e_[seen&ok] if (seen&ok).sum()>8 else e_[ok];up=float(np.clip(np.quantile(e_,.9),-.02,.04))+r*1.1
    if os.environ.get('LOOPS'): print('LP',q['of'],'hit',ok.sum(),'plane',pl.round(3),'off',np.quantile(e_,[0,.25,.5,.9,1]).round(4),'up',round(up,4),'r',r,'D',np.quantile(D[ok],[0,.5,1]).round(3),flush=True)
    dip=np.where(seen,0.,q.get('under',.016))
    for _ in range(3): dip=(np.roll(dip,1)+dip*2+np.roll(dip,-1))/4
    sc=1/np.sqrt(1+pl[0]**2+pl[1]**2);ct,st=np.cos(Q[4]),np.sin(Q[4])
    def f(p):
        a,b=p[:,i],p[:,2];x,z=a-Q[0],b-Q[1];x,z=(x*ct+z*st)/Q[2],(z*ct-x*st)/Q[3];m=(np.abs(x)**Q[5]+np.abs(z)**Q[5])**(1/Q[5])+1e-9;an=np.arctan2(np.sign(z)*(np.abs(z)/m)**(Q[5]/2),np.sign(x)*(np.abs(x)/m)**(Q[5]/2))%(2*np.pi)
        t_=(p@d-(pl[0]*a+pl[1]*b+pl[2]+up-np.interp(an,t,dip,period=2*np.pi)))*sc;return (np.hypot(line(Q[:6],a,b),t_/.85)-r).astype(np.float32)
    R=max(Q[2],Q[3])*1.45+r+.01;c0=np.zeros(3,np.float32);c0[i]=Q[0];c0[2]=Q[1];y0=float(np.median(C[ok]@d));j=1-i;c0[j]=y0*d[j];e=np.full(3,R,np.float32);e[j]=R*max(abs(pl[0]),abs(pl[1]),.3)+.06;return f,c0-e,c0+e
