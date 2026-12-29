"""Poses and movements of a sculpted figure. Walking, running and most actions come from the engine of the creatures kit; here are the arms that keep clear of the body, fingers, skirts, half joints and riders, and the poses."""
import numpy as np,math
import bones as Bo
from bones import R,gaits
import moves_walk as Wk,moves_act as Ac
A=np.array
aa,between,slerp,curve,ease,X,Y,Z=R.aa,R.between,R.slerp,R.curve,R.ease,R.X,R.Y,R.Z
D3=lambda v:np.asarray(v,float)
gaits.TWO.setdefault('waddle',dict(about='mole, penguin, duck, very short legs. The whole body rolls from foot to foot',t=1.25,step=.80,lift=2.2,sway=3.6,arms=.45,bob=1.6))
gaits.TWO.setdefault('soldier',dict(about='guard on a march. Straight, even, arms swing from the shoulder',t=.98,step=1.05,lift=1.2,lean=-2,sway=.5,arms=1.25,bob=.7))
gaits.TWO.setdefault('old',dict(about='old or tired person. Short careful steps, bent back',t=1.3,step=.62,lift=.7,low=.05,lean=16,sway=1.1,arms=.45,elbow=22,bob=.5))
class Frames:
    """places and turns of all bones over time"""
    def __init__(s,sk,F): s.sk=sk;s.R=np.array([[r for r in f[0]] for f in F],float);s.p=np.array([[q for q in f[1]] for f in F],float);s.n=len(s.R)
def below(sk,b):
    """a bone and all that hangs on it"""
    o={b.id}
    for c in sk.B:
        if c.parent is not None and c.parent.id in o: o.add(c.id)
    return sorted(o)
def turn(fr,f,b,Q,ids):
    q=fr.p[f,b.id].copy();fr.R[f,ids]=Q@fr.R[f,ids];fr.p[f,ids]=q+(fr.p[f,ids]-q)@Q.T
class Mover:
    def __init__(m,sk,bind,js,V,W,tune=None):
        """V, W: points and weights of the light mesh, to know how thick the legs are"""
        m.sk,m.b,m.js=sk,bind,js;m.tune=tune or {};m.stiff=bool(getattr(bind,'stiff',False));m.s=sk.rig;m.sc=js.get('scale',2.)/2;m.rg=js.get('rig',{});m.arms=[l for l in sk.L if l.type=='arm'];m.sp=next(l for l in sk.L if l.type=='spine');m.sub={b.id:below(sk,b) for b in sk.B};m.dig={l:[q for q in sk.L if q.type=='digit' and q.side==l.side and q.on is l] for l in m.arms};m.skirt=bind.skirt;m.half=None
        m.belly=[l for l in sk.L if l.type in('spine','neck','head')];m.leg=[]
        m.V0,m.W0=V.astype(float),W;m.now='';m.sole={};m.g0=float(V[:,2].min())
        for l in m.s.legs: # the real soles, as they were sculpted
            if len(l.bones)<3: continue
            ids=[q.id for q in sk.B if q.limb is l and q.i>=2 or q.limb is not l and q.parent is not None and q.parent.limb is l];w=W[:,ids];g=np.where((w.sum(1)>.8)&(V[:,2]<m.g0+.03*m.sc))[0]
            if len(g)>8: g=g[::max(1,len(g)//400)];m.sole[l]=(ids,V[g].astype(float),w[g]/w[g].sum(1,keepdims=True))
        if m.skirt: # how thick are the legs under the skirt
            for l in m.s.legs:
                for b in l.bones[:2]:
                    g=(W[:,b.id]>.5);v=V[g].astype(float);d=b.b-b.a;L=np.linalg.norm(d);d=d/L;t=(v-b.a)@d/L;r=np.linalg.norm(v-b.a-((v-b.a)@d)[:,None]*d,axis=1);rr=[float(np.quantile(r[(t>a-.2)&(t<a+.2)],.88)) if ((t>a-.2)&(t<a+.2)).sum()>5 else .08*m.sc for a in(0,.33,.66,1)];m.leg.append((b,L,d,rr))
    # ---- hands
    def fingers(m,local,k,spread=0.):
        """k: 0 as in the picture, 1 fist, -1 stretched flat. Or a function of the arm and the finger"""
        for l in m.arms:
            pm=D3(l.bones[-1].b)-D3(l.bones[-1].a);pm/=np.linalg.norm(pm)+1e-9;G=m.dig[l];ax0=np.zeros(3)
            for q in G:
                P=q.P[:,:3];v=np.diff(P,axis=0)
                for i in range(len(v)-1): ax0+=np.cross(v[i],v[i+1])/(np.linalg.norm(v[i])*np.linalg.norm(v[i+1])+1e-9)
            if np.linalg.norm(ax0)<.05: ax0=np.cross(pm,[-(l.side or 1),0,0]) # a flat hand closes towards the body
            for q in G:
                c=k(l,q) if callable(k) else k;P=q.P[:,:3];v=np.diff(P,axis=0);v/=np.linalg.norm(v,axis=1,keepdims=True)+1e-9;ax=np.zeros(3)
                for i in range(len(v)-1): ax+=np.cross(v[i],v[i+1])
                ax=ax if np.linalg.norm(ax)>.08 else ax0;ax=ax/(np.linalg.norm(ax)+1e-9)
                now=[math.atan2(np.cross(pm if i==0 else v[i-1],v[i])@ax,(pm if i==0 else v[i-1])@v[i]) for i in range(len(v))];thumb=math.acos(np.clip(v[0]@pm,-1,1))>.75
                if c<0: c*=np.clip((np.linalg.norm(np.diff(P,axis=0),axis=1).sum()/max(1e-6,float(q.P[:,3].mean()))-1.)/4.,.25,1)
                if c>0: c*=np.clip((np.linalg.norm(np.diff(P,axis=0),axis=1).sum()/max(1e-6,float(q.P[:,3].mean()))-1.2)/3.6,.2,1) # thick short fingers close less
                for i,b in enumerate(q.bones):
                    if c>=0: full=(1.35 if i else 1.1)*(.55 if thumb else 1.);a=c*max(0,full-max(0,now[i]))
                    else: a=c*(max(0,now[i]) if i or not thumb else 0)*.92
                    local[b]=aa(ax,a)
    # ---- arms
    def aim(m,O,l,up,fore=None,hand=None,collar=.28):
        """points an arm: up and fore are directions in the world (x: away from the body). O = one frame (R,p)"""
        g=l.side or 1;R_,p=O;f=Frames(m.sk,[O]);w=lambda v:R.nrm(D3(v)*[g,1,1]);b=l.bones;c=l.par;d0=R.nrm(f.R[0,b[0].id]@(b[0].b-b[0].a));u=w(up)
        lift=max(0.,math.asin(np.clip(u[2],-1,1))-math.asin(np.clip(d0[2],-1,1)))
        if c.limb is not None and c.limb.type=='collar': turn(f,0,c,aa(Y,-g*lift*collar),m.sub[c.id])
        for q,t in zip(b,(up,fore or up,hand or fore or up)): d=R.nrm(f.R[0,q.id]@(q.b-q.a));turn(f,0,q,between(d,w(t)),m.sub[q.id])
        return f.R[0],f.p[0]
    def clear(m,f):
        """arms that would go into the belly are held further out"""
        for l in m.arms:
            g=l.side or 1;pts=[(b,t) for b in l.bones[1:] for t in(.0,.5,1.)]+[(q.bones[-1],1.) for q in m.dig[l]];rad=[float(np.interp(t,[0,1],[l.P[min(b.i,3),3],l.P[min(b.i+1,3),3]])) if b.limb is l else float(b.limb.P[-1,3]) for b,t in pts];rest=A([b.a+(b.b-b.a)*t for b,t in pts],float);r0=np.min([q.dist(rest)[0] for q in m.belly],0)-rad;need=np.minimum(r0,.035*m.sc);ang=np.zeros((f.n,2))
            ib=[b.id for b,_ in pts];off=A([(b.b-b.a)*t for b,t in pts],float);at=[-1,None]
            def low(k,ax,a):
                if at[0]!=k: at[0]=k;at[1]=np.einsum('nij,nj->ni',f.R[k][ib],off)+f.p[k][ib]
                P=p0+(at[1]-p0)@aa(ax,a).T;o=9.
                for q in m.belly: b=q.bones[min(len(q.bones)-1,1 if q.type=='spine' else 0)];d,_=q.dist((P-f.p[k,b.id])@f.R[k,b.id]+b.a);o=min(o,float((d-rad-need).min()))
                return o
            for k in range(0,f.n,2 if f.n>8 else 1): # lifted to the side, or swung out: whichever is less
                b0=l.bones[0];p0=f.p[k,b0.id];ch=f.R[k,m.sp.bones[-1].id];up=(ch.T@f.R[k,b0.id]@(b0.b-b0.a))[2]>.25*np.linalg.norm(b0.b-b0.a);A2=[ch@Y*(-g if not up else g),ch@Z*g]
                if low(k,Y,0.)>=-.002*m.sc: continue
                best=None
                for i,ax in enumerate(A2):
                    a=0.;top=low(k,ax,0.),0.
                    while a<1.0: # in large steps, then back in small ones
                        a+=.15;o=low(k,ax,a);top=max(top,(o,a))
                        if o>=-.002*m.sc:
                            for a2 in(a-.10,a-.05):
                                if low(k,ax,a2)>=-.002*m.sc: a=a2;break
                            break
                    c=(o<-.002*m.sc,a if o>=-.002*m.sc else 9-top[0],i,top[1]);best=min(best,c) if best else c
                ang[k:k+2,best[2]]=best[3]*(1 if best[2] or not up else -1)
            if not ang.any(): continue
            if f.n>8:
                for i in(0,1):
                    a=ang[:,i];E=np.array([np.roll(a,j) if f.loop else a[np.clip(np.arange(f.n)+j,0,f.n-1)] for j in range(-6,7)]);e=np.where(E.max(0)>-E.min(0),E.max(0),E.min(0));w=np.hanning(17);w/=w.sum();ang[:,i]=np.convolve(np.r_[e[-8:],e,e[:8]] if f.loop else np.r_[[e[0]]*8,e,[e[-1]]*8],w,'valid')
            for k in range(f.n): ch=f.R[k,m.sp.bones[-1].id];turn(f,k,l.bones[0],aa(ch@Y*-g,ang[k,0])@aa(ch@Z*g,ang[k,1]),m.sub[l.bones[0].id])
    # ---- feet on the floor
    def plant(m,f,i):
        """the engine moves the joints; this holds the sculpted soles still on the floor and out of it, and bends hip and knee to it"""
        N=f.n;sc=m.sc;sg=1/60;v=float(i.get('speed',0) or 0);nxt=(lambda a:np.roll(a,-1,0)) if f.loop else (lambda a:np.r_[a[1:],a[-1:]]);D={}
        for l,(ids,S_,w) in m.sole.items():
            P_=np.zeros((N,len(S_),3))
            for j,b in enumerate(ids): P_+=w[None,:,j:j+1]*(np.einsum('kab,nb->kna',f.R[:,b],S_-m.sk.B[b].a)+f.p[:,b][:,None])
            z=P_[...,2];lo=z.min(1);c=np.exp(-np.maximum(z,nxt(z))/(.003*sc));zz=np.maximum(z,nxt(z));c=np.exp(-(zz-zz.min(1,keepdims=True))/(.003*sc));c/=c.sum(1,keepdims=True);d=((nxt(P_)-P_)[...,:2]*c[...,None]).sum(1)/sg;D[l]=(lo-m.g0,d)
        if not D: return
        lim=lambda v:.55*max(v,.35*sc);h=np.concatenate([lo[(np.linalg.norm(d-[0,v],axis=1)<.35*v)&(lo<.12*sc)] for lo,d in D.values()]) if v else []
        up=float(np.median(h)) if len(h)>4 else float(np.quantile(np.min([lo for lo,_ in D.values()],0),.10)) # the whole figure comes down until it really stands
        if up>0: f.p[...,2]-=up;D={l:(lo-up,d) for l,(lo,d) in D.items()}
        if v:
            for _ in range(3): q=[d[(lo<.018*sc)&(np.linalg.norm(d-[0,v],axis=1)<lim(v)),1] for lo,d in D.values()];q=np.concatenate(q);v=float(q.mean()) if len(q)>4 else v
            i['speed']=v
        for l,(lo,d) in D.items():
            e=d-[0,v];on=(lo<.018*sc)&(np.linalg.norm(e,axis=1)<lim(v));on|=(lo<.055*sc)&(np.linalg.norm(e,axis=1)<.12*max(v,.6*sc))&(np.abs(nxt(lo)-lo)/sg<.10*sc);C=np.zeros((N,3))
            if on.all(): C[:,:2]=0 if f.loop else 0
            else:
                k0=int(np.where(~on)[0][0]) if f.loop else 0;o=[(k0+j)%N for j in range(N)] if f.loop else list(range(N));runs=[];cur=[]
                for k in o:
                    if on[k]: cur.append(k)
                    elif cur: runs.append(cur);cur=[]
                if cur: runs.append(cur)
                ks=[];vs=[]
                for r in runs:
                    if len(r)<3: continue
                    x=np.r_[np.zeros((1,2)),np.cumsum(-e[r]*sg,0)[:-1]];x-=x.mean(0) if f.loop or (r[0]>0 and r[-1]<N-1) else (x[0] if r[0]==0 else x[-1]);x=np.clip(x,-.07*sc,.07*sc)
                    for k,q in zip(r,x): ks.append(o.index(k));vs.append(q)
                if ks: # between two steps it goes over softly
                    ks=np.array(ks);vs=np.array(vs);t=np.arange(N)
                    if f.loop: ks=np.r_[ks-N,ks,ks+N];vs=np.r_[vs,vs,vs]
                    j=np.clip(np.searchsorted(ks,t,'right')-1,0,len(ks)-1);j2=np.minimum(j+1,len(ks)-1);u=np.clip((t-ks[j])/np.maximum(ks[j2]-ks[j],1),0,1);u=u*u*(3-2*u);x=vs[j]*(1-u)[:,None]+vs[j2]*u[:,None]
                    for a,k in enumerate(o): C[k,:2]=x[a]
            far=np.full(N,99.)
            for j in np.where(on)[0]: q=np.abs(np.arange(N)-j);far=np.minimum(far,np.minimum(q,N-q) if f.loop else q)
            cl=np.minimum(.024*sc,.005*sc*far);dz=np.where(on,-lo,np.maximum(0,cl-lo));near=np.where(lo<0,-lo,0);sm=dz.copy()
            for _ in range(2): sm=(np.roll(sm,1)+2*sm+np.roll(sm,-1))/4 if f.loop else np.convolve(np.r_[sm[:1],sm,sm[-1:]],[.25,.5,.25],'valid')
            C[:,2]=np.where(on,dz,np.maximum(sm,near))
            m.reach(f,l,C)
    def reach(m,f,l,C):
        """moves the ankle by C (one row for every frame); hip stays, knee bends"""
        b=l.bones;ft=[q for q in m.sub[b[2].id]];l1,l2=np.linalg.norm(b[0].b-b[0].a),np.linalg.norm(b[1].b-b[1].a)
        for k in range(f.n):
            if np.abs(C[k]).max()<1e-6: continue
            h,kn,a=f.p[k,b[0].id].copy(),f.p[k,b[1].id].copy(),f.p[k,b[2].id].copy();t=a+C[k];L1,L2=np.linalg.norm(kn-h),np.linalg.norm(a-kn);x=t-h;d=np.linalg.norm(x);top=max((L1+L2)*.9995,np.linalg.norm(a-h))
            if d>top: x*=top/d;d=top;t=h+x
            d=max(d,abs(L1-L2)*1.02);u=x/np.linalg.norm(x);u0=(a-h)/np.linalg.norm(a-h);bend=(kn-h)-((kn-h)@u0)*u0
            if np.linalg.norm(bend)<1e-5: bend=f.R[k,b[0].id]@D3([0,-1,0]);bend-=(bend@u0)*u0
            bend=between(u0,u)@R.nrm(bend);bend=R.nrm(bend-(bend@u)*u);ca=np.clip((L1*L1+d*d-L2*L2)/(2*L1*d),-1,1);k2=h+u*L1*ca+bend*L1*math.sqrt(1-ca*ca);Q0=between(kn-h,k2-h);Q1=between(a-kn,t-k2);f.R[k,b[0].id]=Q0@f.R[k,b[0].id];f.R[k,b[1].id]=Q1@f.R[k,b[1].id];f.p[k,b[1].id]=k2;f.p[k,ft]+=t-a
    # ---- everything after the engine
    def finish(m,F,loop,info=None,static=False):
        f=Frames(m.sk,F);f.loop=loop;m.clear(f);m.plant(f,info if info is not None else {});N=f.n;T=m.b.total if m.half is None else m.total;Ro=np.tile(np.eye(3),(N,T,1,1));po=np.zeros((N,T,3));n=m.sk.n;Ro[:,:n]=f.R;po[:,:n]=f.p
        if m.skirt: m.hang(Ro,po,loop,static)
        for b,w,c in m.b.riders:
            for k in range(N):
                i=np.where(w>0)[0];M=np.einsum('i,ijk->jk',w[i],Ro[k,i]);u,_,v=np.linalg.svd(M);Ro[k,b.id]=u@np.diag([1,1,np.linalg.det(u@v)])@v;q=np.zeros(3)
                for j in i: a=m.sk.all()[j].a;q+=w[j]*(po[k,j]+Ro[k,j]@(c-a))
                po[k,b.id]=q
        if m.half:
            for x,a,c in m.half.J:
                for k in range(N): Ro[k,x.id]=slerp(Ro[k,a[0]],Ro[k,c],.5)
                po[:,x.id]=po[:,c]
        return Ro,po
    def hang(m,Ro,po,loop,static):
        """a skirt: held at the belt, pulled down by its weight, pushed outward by the legs, slowed by the air"""
        s=m.skirt;C,K=s.C,s.m;par=s.parent;P0=s.P-par.a;N=len(Ro);seg=np.linalg.norm(np.diff(s.P,axis=1),axis=2);out0=s.P[:,1:]-np.concatenate([s.mid(s.P[:,1:,2].ravel()),np.zeros((s.C*s.m,1))],1).reshape(s.C,s.m,3);out0[...,2]=0;out0/=np.linalg.norm(out0,axis=2,keepdims=True)
        if static and all(np.abs(Ro[0,i]-np.eye(3)).max()<1e-4 and np.abs(po[0,i]-m.sk.B[i].a).max()<1e-4 for i in[par.id]+[q[0].id for q in m.leg]): # nothing has moved below the belt: the cloth stays as it was made
            for b in s.bones: po[:,b.id]=b.a
            return
        # places that must stay outside the legs: the joints, the middles between them down and across
        I=[];ix=lambda j,k:(j%C)*(K+1)+k
        for j in range(C):
            for k in range(1,K+1): I+=[(ix(j,k),ix(j,k)),(ix(j,k),ix(j+1,k))]+([(ix(j,k-1),ix(j,k))])
        I=np.array(I);nn=np.repeat(out0,1,1);on=np.zeros((C,K+1,3));on[:,1:]=out0;on[:,0]=out0[:,0];on=on.reshape(-1,3);gapw=.016*m.sc
        def caps(Rk,pk): # the legs now
            o=[]
            for b,L,d,rr in m.leg: o.append((pk[b.id],Rk[b.id]@d,L,rr))
            return o
        rest=caps(np.tile(np.eye(3),(len(m.sk.B),1,1)),D3([b.a for b in m.sk.B]));flat=s.P.reshape(-1,3);S0=(flat[I[:,0]]+flat[I[:,1]])/2
        def dist(x,cp): a,d,L,rr=cp;t=np.clip((x-a)@d/L,-.15,1.1);q=x-a-(t*L)[:,None]*d;return q,np.interp(t,[0,.33,.66,1],rr)+gapw
        reff=[]
        for cp in rest: q,r=dist(S0,cp);reff.append(np.minimum(0,np.linalg.norm(q,axis=1)-r)) # where it is closer already in the picture it may stay so
        stiff=np.array([0]+[.22*(.55**k) for k in range(K)])[None,:,None] if not static else np.array([0]+[.10*(.6**k) for k in range(K)])[None,:,None]
        x=None;v=None;rounds=(3 if loop else 1) if not static else 1;sub=2
        def yaw_only(Q): f=Q@D3([0,-1,0]);return aa(Z,math.atan2(f[0],-f[1]))
        def step(k,x,xo,its):
            Rp=Ro[k,par.id];pp=po[k,par.id];Y_=yaw_only(Rp);H=slerp(Rp,Y_,.45);T=pp+P0@H.T;T0=pp+P0@Rp.T;T=T+(T0[:,:1]-T[:,:1]);oN=on@H.T;cp=caps(Ro[k],po[k])
            for _ in range(its):
                x[:,0]=T0[:,0];x=x+stiff*(T-x);dv=x-T;x[:,1:]=(x+.22*((np.roll(dv,1,0)+np.roll(dv,-1,0))/2-dv))[:,1:]
                for q in range(1,K+1): d=x[:,q]-x[:,q-1];l=np.linalg.norm(d,axis=1,keepdims=True);x[:,q]=x[:,q-1]+d*(seg[:,q-1:q]/np.maximum(l,1e-6))
                X_=x.reshape(-1,3)
                for c,re in zip(cp,reff):
                    S_=(X_[I[:,0]]+X_[I[:,1]])/2;w,r=dist(S_,c);r=r+re;o=(oN[I[:,0]]+oN[I[:,1]]);o/=np.linalg.norm(o,axis=1,keepdims=True)+1e-9;d=c[1];wo=o-(o@d)[:,None]*d;wp=w-(w@d)[:,None]*d;a=(wo*wo).sum(1)+1e-9;b=(wo*wp).sum(1);cc=(wp*wp).sum(1)-r*r;hit=(np.linalg.norm(w,axis=1)<r)&(cc<0)
                    if hit.any(): h=np.where(hit,(-b+np.sqrt(np.maximum(b*b-a*cc,0)))/a,0);h=np.clip(h,0,.08*m.sc)[:,None]*o;ac=np.zeros_like(X_);ct=np.zeros(len(X_));[(np.add.at(ac,I[:,e],h),np.add.at(ct,I[:,e],hit*1.)) for e in(0,1)];X_+=ac/np.maximum(ct,1)[:,None]*1.0
                x=X_.reshape(C,K+1,3)
            x[:,0]=T0[:,0];x[...,2]=np.maximum(x[...,2],.01*m.sc);return x
        Rp=Ro[0,par.id];x=po[0,par.id]+P0@Rp.T;xo=x.copy();keep=[]
        for rd in range(rounds):
            for k in range(N):
                for _ in range(sub if not static else 40):
                    g=np.zeros((1,1,3));g[...,2]=-9.8*(1/60/sub)**2*m.sc;xn=x+(x-xo)*.90+g;xo=x;x=step(k,xn,xo,5)
                if rd==rounds-1: keep.append(x.copy())
        X_=np.array(keep)
        if N>8: # no trembling: the cloth is smoothed over a few frames, held at the belt
            w=np.array([1,3,6,7,6,3,1.]);w/=w.sum();rel=np.stack([(X_[k]-po[k,par.id])@Ro[k,par.id] for k in range(N)]);E=np.concatenate([rel[-3:],rel,rel[:3]]) if loop else np.concatenate([rel[:1]]*3+[rel]+[rel[-1:]]*3);rel=sum(w[j]*E[j:j+N] for j in range(7));X_=np.stack([po[k,par.id]+rel[k]@Ro[k,par.id].T for k in range(N)])
        for k in range(N):
            Rp=Ro[k,par.id];x=X_[k]
            for j in range(C):
                for q in range(K): b=s.bones[j*K+q];d0=Rp@(s.P[j,q+1]-s.P[j,q]);Ro[k,b.id]=between(d0,x[j,q+1]-x[j,q])@Rp;po[k,b.id]=x[j,q]
    # ---- poses
    def still(m,feet=None,loc=(0,0,0),hands=0.,local=None):
        lc=dict(local or {});m.fingers(lc,hands);return m.s.pose(loc,np.eye(3),lc,feet if feet is not None else None)
    def pose(m,name):
        s=m.s;reach=lambda ang:[math.cos(math.radians(ang)),0,math.sin(math.radians(ang))];O=None
        if name=='picture': O=m.still()
        elif name=='t pose':
            O=m.still(hands=-1)
            for l in m.arms: O=m.aim(O,l,reach(0))
        elif name=='a pose':
            O=m.still(hands=-.7)
            for l in m.arms: O=m.aim(O,l,reach(-42))
        elif name in POSES: O=POSES[name](m)
        if O is None: raise ValueError(f'no pose "{name}"')
        return m.finish([O],False,static=True)
    # ---- movements
    def clip(m,name):
        want,_,st=name.partition(':');s=m.s;m.now=name;old=s.L[0].d.get('move')
        if st: s.L[0].d['move']=st
        two=R.kind_(s)=='two' and all(len(l.bones)>2 for l in s.legs);kind=want
        if two and want=='attack': kind=R.attack_kinds(s)[0]
        plain=R.act;R.act=Ac.tuned(m,name,plain)
        try:
            if want in OWN: F,i=OWN[want](m)
            elif want in('walk','run') and two: F,i=Wk.walk(m,want)
            elif two and kind in Ac.ACTS: F,i=Ac.ACTS[kind](m);R.follow(s,F,i['loop']);i=dict(i,name=want)
            else: F,i=R.clips(s,[want])[0]
        finally: s.L[0].d['move']=old;R.act=plain
        hold=i.get('hands',HANDS.get(want.split()[0],.12));G=[]
        ids={}
        lc={};m.fingers(lc,hold if not callable(hold) else 0.)
        for k,(R_,p) in enumerate(F):
            if callable(hold): lc={};m.fingers(lc,lambda l,q:hold(k/max(1,len(F)-1),l))
            for b,Q in lc.items(): # fingers come after the arms
                a=b.parent;R_[b.id]=R_[a.id]@Q;p[b.id]=p[a.id]+R_[a.id]@(b.a-a.a)
        i=dict(i);Ro,po=m.finish(F,i['loop'],i);return Ro,po,dict(i,name=name)
HANDS=dict(run=.55,attack=.95,smash=1.,swing=1.,roar=-.35)
def pose_act(m,hands=0.,**k):
    s=m.s;st={l:k['legs'](l) for l in s.legs} if 'legs' in k else {};k=dict(k,legs=st);F,_=R.act(s,'x',2/60,lambda t:k);O=F[0];lc={};m.fingers(lc,hands)
    for b,Q in lc.items(): a=b.parent;O[0][b.id]=O[0][a.id]@Q;O[1][b.id]=O[1][a.id]+O[0][a.id]@(b.a-a.a)
    return O
def fight(m):
    O=pose_act(m,1.,hz=-.09,hy=.0,yaw=.35,hyaw=.15,flex=.12,nyaw=-.45,legs=lambda l:((.05*l.side,-.20 if l.side>0 else .20,0),0,None,0))
    for l in m.arms: O=m.aim(O,l,(.45,-.35,-.75) if l.side>0 else (.55,.05,-.8),(-.25,-.8,.45) if l.side>0 else (-.15,-.85,.40),(-.25,-.85,.35),collar=.1)
    return O
def cheer(m):
    O=pose_act(m,1.,hz=-.02,flex=-.12,head=.18,legs=lambda l:((.08*l.side,0,0),0,None,0))
    for l in m.arms: O=m.aim(O,l,(.62,-.12,.70),(.18,-.10,.95),collar=.35)
    return O
def point(m):
    O=pose_act(m,lambda l,q:(1. if l.side>0 or (m.dig[l] and q is not m.dig[l][min(1,len(m.dig[l])-1)]) else -.9) if l.side<0 else .3,yaw=.25,nyaw=-.2,legs=lambda l:((.03*l.side,-.12 if l.side<0 else .06,0),0,None,0))
    for l in m.arms:
        if l.side<0: O=m.aim(O,l,(.35,-.92,-.02),(.18,-.98,.04),collar=.15)
        else: O=m.aim(O,l,(.72,.18,-.62),(-.40,-.35,-.55),(-.6,-.4,-.4),collar=.05)
    return O
POSES={'fight':fight,'cheer':cheer,'point':point}
# ---- movements of our own
def jump(m):
    """sinks, throws the arms up, flies as long as gravity takes, lands on bent knees"""
    s=m.s;H=s.H;hi=float(np.clip(.55,.12*m.sc/H,.42*m.sc/H));air=2*math.sqrt(2*hi*H/9.81/m.sc)*1.05;t0,t1=.42*math.sqrt(m.sc),.62*math.sqrt(m.sc);T=t0+air+t1;a,b=t0/T,(t0+air)/T
    def fn(t):
        q=np.clip((t-a)/(b-a),0,1);y=4*hi*q*(1-q);pre=curve(t,[(0,0),(a*.62,1),(a,0),(b,.12),(b+(1-b)*.28,1.05),(b+(1-b)*.8,.05),(1,0)]);tk=math.sin(math.pi*q)**1.2 if 0<q<1 else 0;off=curve(t,[(a*.72,0),(a,1),(a+(b-a)*.35,.55),(a+(b-a)*.8,-.12),(b,0)]);L={}
        for l in s.legs: L[l]=((0,(-.05+.10*tk)*(0 if l.side>0 else 1),y+.10*off*(t<=a)+(.16*tk+.03*off)*(t>a)),0,None,.75*max(0,off)+.0)
        up=curve(t,[(0,0),(a*.6,-.55),(a,.85),(a+(b-a)*.4,1),(b,.35),(b+(1-b)*.3,-.15),(1,0)])
        return dict(hz=y-.24*pre+.05*max(0,off)*(t<=a),hy=.05*pre,pit=.16*pre-.05*tk,flex=.26*pre-.12*tk,head=.12*pre-.05*tk,arms=lambda l,q_:(-1.5*max(0,up)+.75*max(0,-up),.35+.55*abs(up),.10+.30*max(0,up)),legs=L,soft=.6)
    return R.act(s,'jump',T,fn)
def wave_(m):
    """a friendly wave with the right hand"""
    s=m.s;T=2.6
    def fn(t): k=curve(t,[(0,0),(.2,1),(.8,1),(1,0)]);return dict(hx=.03*k,roll=-.05*k,nyaw=-.06*k,tilt=.10*k,neck=.03*math.sin(6*math.pi*t),arms=lambda l,q:(.03,.2,.06),soft=.7)
    F,i=R.act(s,'wave',T,fn);n=len(F)
    for f in range(n):
        t=f/(n-1);k=curve(t,[(0,0),(.22,1),(.80,1),(1,0)]);w=math.sin(2*math.pi*t*T*1.6)*curve(t,[(.16,0),(.28,1),(.72,1),(.84,0)])
        for l in m.arms:
            if l.side>0 or k<=0: continue
            O=m.aim((list(F[f][0]),list(F[f][1])),l,(.86,-.22,.18),(.22+.30*w,-.12,.95),(.14+.42*w,-.10,.95),collar=.25);O2=[[],[]]
            for b in m.sk.B: O2[0].append(R.slerp(F[f][0][b.id],O[0][b.id],k));O2[1].append(None)
            F[f]=fk(m,F[f],O2[0])
    return F,dict(i,hands=-.35)
def fk(m,O,Rn):
    """places of the bones from their turns"""
    p=[None]*m.sk.n
    for b in m.sk.B:
        a=b.parent
        p[b.id]=O[1][b.id] if a is None or a.parent is None else p[a.id]+Rn[a.id]@(b.a-a.a)
    return Rn,p
def dig(m):
    """a mole at work: bent forward, both hands shovel in turn, the body rocks with them"""
    s=m.s;T=1.0*max(.8,math.sqrt(m.sc))
    def fn(t):
        a=2*math.pi*t;return dict(hz=-.10-.03*math.cos(2*a),hy=.10,pit=.24,flex=.42+.05*math.cos(2*a),yaw=.24*math.sin(a),roll=.05*math.cos(a),head=.30,nyaw=-.15*math.sin(a),arms=lambda l,q:(-.62-.48*math.sin(a+(0 if q>0 else math.pi)),.18+.26*math.cos(a+(0 if q>0 else math.pi)),.20),legs={l:((.03*l.side,.06*l.side,0),0,None,0) for l in s.legs},soft=.8)
    F,i=R.act(s,'dig',T,fn,loop=True);return F,dict(i,hands=.25)
def hammer(m):
    """a smith: the right arm lifts high behind the shoulder and falls, the left hand holds the work"""
    s=m.s;T=1.35*max(.8,math.sqrt(m.sc))
    def fn(t):
        u=curve(t,[(0,0),(.10,-.06),(.50,1),(.60,1.02),(.74,-.02),(.80,.10),(.88,.02),(1,0)]);d=curve(t,[(.58,0),(.74,1),(.85,.75),(1,.55)]) if t>.58 else curve(t,[(0,.55),(.3,0)])
        def arm(l,q):
            if q<0: return (-.75-1.65*max(0,u)+.12*d,.55+.85*max(0,u)*(1-.2*d),.10+.22*max(0,u))
            return (-.62,1.05,.10)
        return dict(hz=-.06-.05*d+.02*u,hy=.04*u-.05*d,yaw=-.22*u+.12*d,flex=.16-.12*u+.12*d,pit=.03+.05*d,head=.18-.02*u,nyaw=.14*u,arms=arm,legs={l:((.04*l.side,-.14*l.side,0),0,None,0) for l in s.legs},soft=.5)
    F,i=R.act(s,'hammer',T,fn,loop=True);return F,dict(i,hands=1.)
OWN=dict(jump=jump,wave=wave_,dig=dig,hammer=hammer)
