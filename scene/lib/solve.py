"""from boxes in a picture to a camera and places on flat ground"""
import numpy as np
A=np.array
TURN={'front':0.,'right':-np.pi/2,'back':np.pi,'left':np.pi/2} # turn of the model, if that face were seen left to right along +x
def stand_in(size,round_=False):
    w,d,h=size
    if round_: t=np.linspace(0,2*np.pi,24,endpoint=False);P=np.c_[.5*np.cos(t),.5*np.sin(t)]
    else: P=A([[-.5,-.5],[.5,-.5],[.5,.5],[-.5,.5]])
    return np.vstack([np.c_[P*[w,d],np.full(len(P),z)] for z in(0,h)])/h
def extremes(v):
    """few points that hold the outline of a model"""
    k=np.arange(300)+.5;a=np.arccos(1-2*k/300);b=np.pi*(1+5**.5)*k;D=np.c_[np.cos(b)*np.sin(a),np.sin(b)*np.sin(a),np.cos(a)]
    return v[np.unique((v@D.T).argmax(0))]
class Cam:
    def __init__(s,p,f,h,W,H): s.p,s.f,s.h,s.W,s.H=p,f,h,W,H
    def see(s,P):
        q=P-[0,0,s.h];c,n=np.cos(s.p),np.sin(s.p);z=np.maximum(q[...,1]*c-q[...,2]*n,.05)
        return np.stack([s.W/2+s.f*q[...,0]/z,s.H/2-s.f*(q[...,1]*n+q[...,2]*c)/z],-1)
    def ground(s,u,v):
        x=(u-s.W/2)/s.f;y=(s.H/2-v)/s.f;c,n=np.cos(s.p),np.sin(s.p);dz=-n+y*c
        t=s.h/np.maximum(-dz,1e-3);return np.stack([x*t,(c+y*n)*t],-1)
def spin(P,a): c,n=np.cos(a),np.sin(a);return np.stack([P[...,0]*c-P[...,1]*n,P[...,0]*n+P[...,1]*c,P[...,2]],-1)
def solve(T,L,W,H,say=None):
    """T: name -> dict(size, pts (height 1), differ). L: places dict(thing, box, edge|arrow). returns camera, places dict(at,turn,high,err)"""
    names=list(T);nt=len(names);n=len(L);ti=A([names.index(l['thing']) for l in L]);hi=A([T[l['thing']]['size'][2] for l in L],float);dif=A([bool(T[l['thing']].get('differ')) for l in L]);B=A([l['box'] for l in L],float)
    def unpack(x): c=Cam(x[0],np.exp(x[1])*W,np.exp(x[2]),W,H);s=np.where(dif,x[3+nt:3+nt+n],x[3+ti]);g=x[3+nt+n:3+nt+3*n].reshape(n,2);y=np.exp(g[:,1]);return c,s,np.c_[g[:,0]*y,y],x[3+nt+3*n:]
    def res(x,full=False):
        c,s,at,tu=unpack(x);R=[];E=[]
        for i,l in enumerate(L):
            q=T[l['thing']]['pts']*hi[i]*np.exp(s[i]);w=spin(q,tu[i])+[*at[i],0];u=c.see(w);b=A([u[:,0].min(),u[:,1].min(),u[:,0].max(),u[:,1].max()]);sz=np.sqrt((B[i,2]-B[i,0])*(B[i,3]-B[i,1]));e=(b-B[i])/(.05*sz+4);R+=list(e*[1,1,1,1.4]);E.append(np.abs(b-B[i]))
            if l.get('edge'):
                k,p0,p1=l['edge'];a=q.min(0);z=q.max(0);C={'front':[(a[0],a[1]),(z[0],a[1])],'right':[(z[0],a[1]),(z[0],z[1])],'back':[(z[0],z[1]),(a[0],z[1])],'left':[(a[0],z[1]),(a[0],a[1])]}[k];g=c.see(spin(A([[*C[0],0],[*C[1],0]]),tu[i])+[*at[i],0]);d,o=g[1]-g[0],A(p1,float)-p0;an=np.arctan2(d[0]*o[1]-d[1]*o[0],d@o);R+=[an/.06,.4*(g.mean(0)-(A(p0,float)+p1)/2)[0]/(.05*sz+4)]
            elif l.get('arrow'):
                p0,p1=l['arrow'];g=c.see(A([[*at[i],0],[at[i][0]+np.sin(tu[i])*hi[i],at[i][1]-np.cos(tu[i])*hi[i],0]]));d,o=g[1]-g[0],A(p1,float)-p0;R+=[np.arctan2(d[0]*o[1]-d[1]*o[0],d@o)/.08,0]
            else: R+=[tu[i]*.3,0]
        R=A(R);r=np.sign(R)*np.where(np.abs(R)<2,np.abs(R),2*np.sqrt(np.abs(R)-1).clip(0) if 0 else np.sqrt(np.maximum(4*np.abs(R)-4,0))) # far misses count less
        pr=np.r_[(x[0]-.42)/.25,(x[1]-np.log(1.25))/.3,x[3:3+nt]/.22,np.where(dif,x[3+nt:3+nt+n]/.6,x[3+nt:3+nt+n])]
        return (np.r_[r,pr],A(E)) if full else np.r_[r,pr]
    best=None
    for p0 in(.2,.4,.65):
        for f0 in(.9,1.5):
            c=Cam(p0,f0*W,1.,W,H);m=[]
            for i in range(n): g=c.ground(B[i,[0,2]].mean(),max(B[i,3],H/2-np.tan(p0-.06)*c.f));u=(B[i,3]-B[i,1])*g[1]/c.f;m.append(hi[i]/max(u,1e-3))
            h=float(np.median(m));c.h=h;x=np.zeros(3+nt+4*n);x[:3]=p0,np.log(f0),np.log(h)
            for i,l in enumerate(L):
                g=c.ground(B[i,[0,2]].mean(),max(B[i,3],H/2-np.tan(p0-.06)*c.f));x[3+nt+n+2*i:3+nt+n+2*i+2]=g[0]/g[1],np.log(g[1]);tu=0.
                if l.get('edge'): k,a,b=l['edge'];q=c.ground(A([a[0],b[0]],float),np.maximum(A([a[1],b[1]],float),H/2-np.tan(p0-.03)*c.f));d=q[1]-q[0];tu=np.arctan2(d[1],d[0])+TURN[k]
                elif l.get('arrow'): a,b=l['arrow'];q=c.ground(A([a[0],b[0]],float),A([a[1],b[1]],float));d=q[1]-q[0];tu=np.arctan2(d[0],-d[1])
                x[3+nt+3*n+i]=tu
            lam=1e-2;r=res(x);e=r@r
            for _ in range(60):
                J=np.empty((len(r),len(x)))
                for k in range(len(x)): y=x.copy();y[k]+=1e-5;J[:,k]=(res(y)-r)/1e-5
                N=J.T@J;g=J.T@r;ok=False
                for _ in range(7):
                    st=np.linalg.solve(N+lam*np.diag(np.diag(N)+1e-6),-g);y=x+np.clip(st,-.4,.4);r2=res(y);e2=r2@r2
                    if np.isfinite(e2) and e2<e: ok=True;break
                    lam*=5
                if not ok: break
                done=e-e2<1e-3*e;x,r,e=y,r2,e2;lam=max(lam/6,1e-6)
                if done: break
            if best is None or e<best[0]: best=(e,x)
    e,x=best;c,s,at,tu=unpack(x);_,E=res(x,True)
    return c,[dict(at=at[i].tolist(),turn=float(tu[i]),high=float(hi[i]*np.exp(s[i])),off=float(E[i].max())) for i in range(n)],{k:float(np.exp(x[3+j])) for j,k in enumerate(names)},float(e)
