"""arms of bodies that stand upright: marked once in the front picture and once in the side picture, taken off the body there, and built as limbs of their own"""
import numpy as np
A=np.asarray
WHAT=('shoulder','elbow','wrist','fingertip')
def problems(K):
    O=[]
    for i,a in enumerate(K.get('arms',[]) or []):
        n=f'arm {i+1}'
        if not isinstance(a,dict): O.append(f'{n}: must be {{"front": [...], "side": [...]}}');continue
        for k,g in(('front','grid-front.jpg, [distance from the 0 line, up]'),('side','grid-side.jpg, [across, up], the arm nearest to you')):
            if not isinstance(a.get(k),list) or len(a[k])!=4 or any(not isinstance(p,list) or len(p)!=2 for p in a[k]): O.append(f'{n}: "{k}" needs 4 places on the middle of the arm: shoulder, elbow, wrist, fingertip. Read them from {g}')
        if a.get('far') and len(a['far'])!=4: O.append(f'{n}: "far" needs the same 4 places for the arm of the other side, from grid-side.jpg')
        if not O:
            f=np.abs(A(a['front'],float))
            if f[-1,0]<f[0,0]*.5: O.append(f'{n}: in "front" the fingertip is nearer to the middle than the shoulder. The first number is the distance from the 0 line')
            d=abs(a['front'][0][1]-a['side'][0][1]);l=np.abs(np.diff(f,axis=0)).sum()
            if d>.45*l: O.append(f'{n}: the shoulder is at height {a["front"][0][1]} in "front" but {a["side"][0][1]} in "side". It is the same place, read it again')
    return O
def forgotten(K,V):
    """the other arm peeps out in the side picture, but "far" is empty. V: pictures without the near arm"""
    if not K.get('arms') or K['arms'][0].get('far') or not K.get('hip'): return []
    s=V['side'];H=np.ptp(np.where(s.M.any(1))[0])*s.px;a=K['arms'][0]['side'];z0,z1=min(p[1] for p in a)-.05*H,a[0][1]+.02*H;w=int(.13*H/s.px);j0,j1=[int(np.clip((s.b[3]-z)/s.px,w,s.h-w-1)) for z in(z1,z0)];e=np.where(s.M.any(1),s.M.argmax(1),np.nan)
    if j1-j0<4: return []
    m=lambda i,j:np.nanmedian(e[i:j]) if np.isfinite(e[i:j]).any() else np.nan
    b=np.array([min(m(j-w,j-w//2),m(j+w//2,j+w))-m(j-3,j+4) for j in range(j0,j1)])
    if not np.isfinite(b).any(): return []
    k=int(np.nanargmax(b));z=s.b[3]-(j0+k)*s.px
    return [f'arm 1: in the side picture something sticks out in front of the body at height {z:.2f}. If it is the other arm, give its 4 places in "far" (shoulder, elbow, wrist, fingertip, each [across, up] from grid-side.jpg; places hidden behind the body are estimated). If it belongs to the body, write "far": "none"'] if b[k]*s.px>.07*H else []
def path(P,n=33):
    """a soft line through the marks: n places"""
    P=A(P,float);u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];t=np.linspace(0,u[-1],n);Q=np.stack([np.interp(t,u,P[:,k]) for k in range(P.shape[1])],1)
    for _ in range(4): Q[1:-1]=.25*Q[:-2]+.5*Q[1:-1]+.25*Q[2:]
    return Q
def field(Q,W,X,Z):
    """distance of every place from the arm, 1 = its edge"""
    D=np.full(X.shape,9e9);m=2.5*W.max();x0,x1,z0,z1=Q[:,0].min()-m,Q[:,0].max()+m,Q[:,1].min()-m,Q[:,1].max()+m;k=np.where((X>x0)&(X<x1)&(Z>z0)&(Z<z1));x,z=X[k],Z[k];e=np.full(x.shape,9e9)
    for a,b,r,s in zip(Q[:-1],Q[1:],W[:-1],W[1:]):
        d=b-a;t=np.clip(((x-a[0])*d[0]+(z-a[1])*d[1])/max(d@d,1e-12),0,1);e=np.minimum(e,np.hypot(x-a[0]-t*d[0],z-a[1]-t*d[1])/(r+(s-r)*t))
    D[k]=e;return D
def widths(f,Q):
    """half the thickness of the arm along its line, from the front picture. Where it lies against the body it stays as thick as where it is free"""
    d=np.gradient(Q,axis=0);d/=np.maximum(np.linalg.norm(d,axis=1,keepdims=True),1e-9);n=np.stack([-d[:,1],d[:,0]],1);L=np.linalg.norm(Q[-1]-Q[0]);M=f.M.astype(np.float32);R=[];C=Q.copy();st=np.arange(0,.6*L,f.px)
    for i,(q,m) in enumerate(zip(Q,n)):
        e=[]
        for g in(1,-1): p=q+m*g*st[:,None];o=f.look(M,p[:,0],p[:,1])<.5;e.append(st[o.argmax()] if o.any() else 9.)
        R.append(e)
    R=A(R);w=R.sum(1)/2;k=np.arange(len(Q))/(len(Q)-1);free=(k>.25)&(w<9);ref=np.median(w[free&(k<.8)]) if (free&(k<.8)).any() else .12*L
    ok=(w<9)&(R.max(1)<9);mid=np.where(free&(k<.8)&(w<1.6*ref)&(w>.5*ref))[0];m=int(mid[0]) if len(mid) else len(Q)//2;w[m]=min(max(w[m],.6*ref),1.4*ref)
    for i in range(m-1,-1,-1): w[i]=min(w[i],1.06*w[i+1],1.45*ref) if ok[i] else min(1.03*w[i+1],1.45*ref);w[i]=max(w[i],.9*w[i+1]) # towards the shoulder, inside the body
    for i in range(m+1,len(Q)): w[i]=np.clip(w[i] if ok[i] else w[i-1],.90*w[i-1],1.12*w[i-1]) # towards the hand
    for i in range(m,len(Q)):
        if ok[i] and k[i]<.9: C[i]+=np.clip((R[i,0]-R[i,1])/2,-.6*w[i],.6*w[i])*n[i]
    for _ in range(3): w[1:-1]=.25*w[:-2]+.5*w[1:-1]+.25*w[2:];C[1:-1]=.25*C[:-2]+.5*C[1:-1]+.25*C[2:]
    return np.maximum(w,.02*L),C
def rows(s,cap,axis):
    """the body alone: every row runs from edge to edge, and where an arm lies over the edge it is drawn on from the rows above and below"""
    free=s.M&~cap;E=np.full((s.h,2),np.nan);on=np.zeros(s.h,bool)
    for j in range(s.h):
        i=int(np.clip((axis(s.b[3]-(j+.5)*s.px)-s.b[0])/s.px,0,s.w-1));r=s.M[j]|cap[j]
        if not r[i]: continue
        on[j]=True;q=np.where(~r[:i])[0];a=int(q[-1])+1 if len(q) else 0;q=np.where(~r[i:])[0];b=i+int(q[0])-1 if len(q) else s.w-1
        w=max(2,int(.008*s.w));m=free[j,a:b+1];k=np.where(m)[0]
        if not len(k): continue
        # the edge counts only if no arm lies there
        if not cap[j,max(0,a-w):a+w].any(): E[j,0]=a
        if not cap[j,b-w:b+w+1].any(): E[j,1]=b
    M=s.M&~cap;J=np.arange(s.h);x=np.arange(s.w)[None]
    for g in(0,1):
        k=~np.isnan(E[:,g])
        if k.sum()<2: return s.M
        E[:,g]=np.interp(J,J[k],E[k,g])
    B=on[:,None]&(x>=E[:,:1])&(x<=E[:,1:]);touch=(cap&s.M).any(1)[:,None];return np.where(touch,B,s.M)
def grids(s): y,x=np.mgrid[0:s.h,0:s.w];return s.b[0]+(x+.5)*s.px,s.b[3]-(y+.5)*s.px
def hide(W,V,K):
    """takes the arms off the body in all pictures. The whole pictures stay in V[..].full for the arms themselves"""
    if not W: return
    import copy
    V.pop('top',None);f=V['front'];s=V['side'];hip,sk=A(K.get('hip') or [0,0],float),A(K['skull'],float)
    ax=lambda z:float(np.interp(z,[hip[1],sk[1]],[hip[0],sk[0]])) if K.get('hip') else 0.
    for v in(f,s,V.get('back')):
        if v is not None: v.full=v.M.copy()
    for a in W:
        F=A(a['front'],float);F[:,0]=np.abs(F[:,0]);Q=path(F);a['w'],a['c']=widths(f,Q)
    for n in('front','back'):
        if n not in V: continue
        v=V[n];X,Z=grids(v);cap=np.zeros(v.M.shape,bool)
        for a in W: cap|=field(a['c'],a['w']*1.18,np.abs(X),Z)<1
        v.M=rows(v,cap,lambda z:0.);v.paint=v.M&~cap
    X,Z=grids(s);cap=np.zeros(s.M.shape,bool)
    for a in W:
        for k in('side','far'):
            if a.get(k): cap|=field(path(a[k]),a['w']*1.35,X,Z)<1
    s.M=rows(s,cap,ax);s.paint=s.M&~cap
def chains(W,V):
    """the limb: out and up from the front picture, forward from the side picture"""
    O=[]
    for i,a in enumerate(W or []):
        S=path(a['side']);c,w=a['c'],a['w'];n=len(c)-1;P=[]
        for t in(0,.24,.48,.74,.93): k=int(round(t*n));P.append([c[k,0],S[k,0],c[k,1],w[k]*.97,w[k]*.97])
        P[0][0]=max(P[0][0]-.9*P[0][3],.3*P[0][0]);O.append(dict(name='arm' if len(W)==1 else f'arm {i+1}',type='arm',on='spine',mirror=True,marked=i,blend=round(float(w[2])*.45,4),points=[[round(float(x),4) for x in p] for p in P]))
    return O
def shift(W,v,which):
    """places in the side picture for the skin of the arm: the arm may be held a little higher or lower there than in front"""
    a=W[which];S=path(a['side']);c=a['c'];p=np.stack([np.abs(v[:,0]),v[:,2]],1);C=np.stack([c[:,0],c[:,1]],1);k=((p[:,None]-C[None])**2).sum(2).argmin(1);o=v.copy();o[:,2]+=S[k,1]-c[k,1];return o
def stance(J,V):
    """moves the leg of the side picture under the hip"""
    if not J.get('stance'): return
    s=V['side'];dy,zb,a,b=J['stance'];n=int(round(dy/s.px));X,Z=grids(s);low=Z[:,0]<zb;own=(X>a)&(X<b)
    if not n: return
    for k in('M','paint'):
        if hasattr(s,k): m=getattr(s,k).copy();m[low]=np.roll(m&own,n,1)[low];setattr(s,k,m)
    s.im=s.im.copy();s.im[low]=np.roll(s.im,n,1)[low]
