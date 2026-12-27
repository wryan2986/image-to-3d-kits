"""Skeleton, skin weights and movement for any set of chains. No Blender in here."""
import numpy as np, math
from shape import nrm,A
import gaits
class Bone:
    def __init__(s,name,a,b,parent,limb=None,i=0): s.name,s.a,s.b,s.parent,s.limb,s.i=name,A(a,float),A(b,float),parent,limb,i
def skeleton(L,extra=()):
    B=[Bone('root',[0,0,0],[0,-.2,0],None)];g=[l for l in L if l.type=='leg'];nm=sorted({l.d['name'] for l in g},key=lambda k:min(l.P[-1,1] for l in g if l.d['name']==k));sp=next((l for l in L if l.type=='spine'),L[0]);bl=[l for l in g if len(nm)==2 and l.d['name']==nm[0] and l.d.get('blade',True) and sp.P[-1,2]-sp.P[0,2]<1.2*abs(sp.P[-1,1]-sp.P[0,1])]
    for l in L:
        P=l.P[:,:3];par=B[0]
        if not g and l is sp and l.d.get('fine_bones',1): # a body without legs bends everywhere: more and even joints
            k=int(np.clip(round(l.len/max(1.5*l.C[:,3:].mean(),1e-6)),len(P)-1,32));l.jarc=np.linspace(0,l.len,k+1);P=np.stack([np.interp(l.jarc,l.arc,l.C[:,q]) for q in range(3)],1)
        if l.on is not None: # the parent is the bone nearest to where this chain starts
            _,u=l.on.dist(P[:1]);k=int(np.clip(np.searchsorted(l.on.jarc,u[0],'right')-1,0,len(l.on.bones)-1));par=l.on.bones[k]
        l.par=par;l.blade=None
        if l in bl: # the shoulder blade: it swings under the skin and gives the front leg a good part of its stride
            n=.27*(P[0,2]-P[-1,2]);top=P[0]+A([-.12*np.sign(P[0,0]),.46,.88])*n;par=Bone(f'{l.name} blade',top,P[0],par);par.of=l;l.blade=par;B.append(par)
        for i in range(len(P)-1): b=Bone(f'{l.name} {i+1}',P[i],P[i+1],par,l,i);B.append(b);l.bones.append(b);par=b
    for i,b in enumerate(B): b.id=i
    return B
def weights(L,B,v,near=None):
    """four strongest bones for each vertex"""
    n=len(v);D=np.full((n,len(L)),9.);W=np.zeros((n,len(B)));pos=[];V=[l for l in L if l.d.get('skin') is not False];ix={l:i for i,l in enumerate(L)}
    for l in V: d,u=l.dist(v);D[:,ix[l]]=d;pos.append((l,u))
    best=D.argmin(1);ok=np.zeros((n,len(L)),bool);ok[np.arange(n),best]=True
    for l in L:
        i=ix[l]
        if l.on is not None: j=ix[l.on];ok[best==i,j]=True;ok[best==j,i]=True
    dm=D.min(1)
    for l,u in pos:
        i=ix[l];tau=max(1e-4,l.blend*.28);w=np.where(ok[:,i],np.exp(-(D[:,i]-dm)/tau),0)
        if l.on is not None: # near its root a chain shares its skin with the parent, further out it is alone
            j=ix[l.on];far=np.clip(u/max(1e-6,min(l.len*.4,l.blend*2+l.P[0,3:].max())),0,1);W_=w
        if len(l.bones)==1: W[:,l.bones[0].id]+=w;continue
        J=l.jarc;R=np.interp(u,l.arc,l.C[:,3:].max(1));left=w.copy()
        for k,b in enumerate(l.bones[:-1]): # at each joint one bone fades into the next
            r=np.minimum(R*.95,.42*min(J[k+1]-J[k],J[k+2]-J[k+1]));t=np.clip((u-J[k+1])/np.maximum(2*r,1e-6)+.5,0,1);t=t*t*(3-2*t);W[:,b.id]+=left*(1-t);left=left*t
        W[:,l.bones[-1].id]+=left
    for b in B: # shoulder blades take the skin near them from the spine
        l=getattr(b,'of',None)
        if l is None: continue
        ab=b.b-b.a;n=np.linalg.norm(ab);t=np.clip((v-b.a)@ab/n**2,0,1);d=np.linalg.norm((v-b.a-t[:,None]*ab)*[.8,1,1],axis=1);r=n*.55+l.P[0,3:].max();k=np.clip(1.25-d/r,0,1);k=k*k*(3-2*k)*np.clip(.5+v[:,0]*np.sign(l.P[0,0])/(.5*abs(l.P[0,0])+1e-6),0,1)
        own=[x.id for x in l.bones];sb=[x.id for x in l.on.bones] if l.on is not None else [];got=W[:,sb]*k[:,None]*.9;W[:,sb]-=got;W[:,b.id]+=got.sum(1);q=W[:,own[0]]*np.clip((v[:,2]-l.P[0,2])/(.5*n)+.3,0,1)*.7;W[:,own[0]]-=q;W[:,b.id]+=q
    return W/np.maximum(W.sum(1,keepdims=True),1e-9)
def smooth(W,E,n=4):
    c=np.maximum(np.bincount(E.ravel(),minlength=len(W)),1)[:,None]
    t=W.sum(1);W=np.where(t[:,None]>1e-3,W/np.maximum(t,1e-12)[:,None],0)
    for _ in range(400): # skin that lost its bone (the throat beside a separate jaw) takes over the bone of its neighbours, or it would stay behind when the animal moves
        z=W.sum(1)<.5
        if not z.any(): break
        S=np.zeros_like(W);np.add.at(S,E[:,0],W[E[:,1]]);np.add.at(S,E[:,1],W[E[:,0]]);q=S.sum(1);g=z&(q>0)
        if not g.any(): break
        W[g]=S[g]/q[g][:,None]
    for _ in range(n): S=np.zeros_like(W);np.add.at(S,E[:,0],W[E[:,1]]);np.add.at(S,E[:,1],W[E[:,0]]);W=.5*W+.5*S/c
    return W
def top4(W):
    k=np.argsort(-W,1)[:,:4];w=np.take_along_axis(W,k,1);return k,w/np.maximum(w.sum(1,keepdims=True),1e-9)
# ---- rotations
def aa(ax,a):
    ax=nrm(A(ax,float));c,s=math.cos(a),math.sin(a);x,y,z=ax;K=A([[0,-z,y],[z,0,-x],[-y,x,0]]);return np.eye(3)+s*K+(1-c)*K@K
def between(a,b):
    a,b=nrm(a),nrm(b);c=float(np.clip(a@b,-1,1));x=np.cross(a,b);s=np.linalg.norm(x)
    if s<1e-7: return np.eye(3) if c>0 else aa(np.cross(a,[1,0,0]) if abs(a[0])<.9 else [0,0,1],math.pi)
    return aa(x,math.atan2(s,c))
X,Y,Z=A([1.,0,0]),A([0.,1,0]),A([0.,0,1])
def ease(t): t=np.clip(t,0,1);return t*t*(3-2*t)
def curve(t,K):
    """a flowing line through keys [(time,value)...]: it only stops where the value turns round or stays"""
    T=[k[0] for k in K];V=[k[1] for k in K];n=len(K)
    if t<=T[0]: return V[0]
    if t>=T[-1]: return V[-1]
    h=[T[i+1]-T[i] for i in range(n-1)];d=[(V[i+1]-V[i])/h[i] for i in range(n-1)];m=[0.]*n
    for i in range(1,n-1):
        if d[i-1]*d[i]>0: a=2*h[i]+h[i-1];b=h[i]+2*h[i-1];m[i]=(a+b)/(a/d[i-1]+b/d[i])
    i=next(j for j in range(n-1) if t<=T[j+1]);u=(t-T[i])/h[i]
    return (2*u**3-3*u*u+1)*V[i]+(u**3-2*u*u+u)*h[i]*m[i]+(3*u*u-2*u**3)*V[i+1]+(u**3-u*u)*h[i]*m[i+1]
def ring(C):
    """smooth endless line through values at even steps"""
    C=A(C,float);F=np.fft.rfft(C);n=len(C);k=np.arange(len(F));w=np.exp(-(k/(.62*n))**4*3);F=F*w;q=np.where((k==0)|((n%2==0)&(k==n//2)),1.,2.)/n
    return lambda u:float((q*(F*np.exp(2j*np.pi*k*u)).real).sum())
class Chain:
    """bones in a row that fold or stretch in the way they are already bent"""
    def __init__(s,P):
        m=len(P)-1;s.m=m;s.v=np.diff(P,axis=0);ax=P[m]-P[0];s.ax=nrm(ax);s.rest=np.linalg.norm(ax);s.L=np.linalg.norm(s.v,axis=1);s.reach=s.L.sum()
        N=np.zeros(3)
        for i in range(m-1): N+=np.cross(s.v[i],s.v[i+1])*(1 if i==0 else .6**i*np.sign(np.cross(s.v[i],s.v[i+1])@(N if np.linalg.norm(N)>1e-9 else X)) or 1)
        s.n=nrm(N) if np.linalg.norm(N)>1e-3*s.reach**2 else X*1.;e=np.cross(s.n,s.ax);s.a=A([math.atan2(q@e,q@s.ax) for q in s.v])
        if np.abs(s.a).max()<.12: s.a=s.a+A([.09*(-1)**i*(-1 if P[0,1]<0 else 1) for i in range(m)]) # a stiff straight leg still has to know which way to bend
    def end(s,f): a=s.a*f;return math.hypot((s.L*np.cos(a)).sum(),(s.L*np.sin(a)).sum())
    def solve(s,hip,Rh,foot):
        """rotations of the bones so that the chain reaches the foot"""
        ax0=Rh@s.ax;d=np.linalg.norm(foot-hip);L=s.L;n=Rh@s.n;lo,hi=0.,max(min(3.2,2.9/max(np.abs(s.a).max(),1e-3)),1.25/max(np.abs(s.a).max(),1e-3) if s.m==2 else 0);d=np.clip(d,s.end(hi),s.end(0)*.999)
        for _ in range(26):
            f=(lo+hi)/2
            if s.end(f)>d: lo=f
            else: hi=f
        a=s.a*f;off=math.atan2((L*np.sin(a)).sum(),(L*np.cos(a)).sum());Q=between(ax0,foot-hip);return [Q@aa(n,s.a[i]*(f-1)-off)@Rh for i in range(s.m)]
class Leg(Chain):
    def __init__(s,l,ground):
        s.l=l;P=l.P[:,:3];n=len(P)-1;H=max(P[0,2]-ground,1e-3);m=n
        while m>2 and max(P[m,2],P[m-1,2])-ground<.19*H and abs(P[m,2]-P[m-1,2])<(.8 if m<4 else 2.2)*np.linalg.norm((P[m]-P[m-1])[:2]): m-=1 # bones that lie on the ground are the foot
        super().__init__(P[:m+1]);s.foot=P[m];s.H=H;s.ankle=None
        v=P[m]-P[m-1]
        if m==3 and n>m and -v[2]>.6*np.linalg.norm(v): s.ankle=v;s.up=Chain(P[:m]);s.heel=v[1]<-.12*np.linalg.norm(v) # it walks on its toes: the bone above the paw has its own angle, like a dog's hock and wrist
    def solve(s,hip,Rh,foot,lean=0.):
        if s.ankle is None: return super().solve(hip,Rh,foot)
        far=s.up.reach*.985
        if s.heel: lean-=.9*max(0,1-np.linalg.norm(foot-hip)/s.rest) # in a crouch the hock sinks back too
        def at(e): R=aa(X,e);an=foot-R@s.ankle;return R,an,np.linalg.norm(an-hip)
        R,an,d=at(lean)
        if d>far: # out of reach: the ankle gives way, as little as possible, towards the line from the hip to the foot
            v=R@s.ankle;t=foot-hip;D=math.atan2(v[1]*t[2]-v[2]*t[1],v[1]*t[1]+v[2]*t[2]);D+=-2*math.pi if lean>.3 and D>1.6 else 2*math.pi if lean<-.3 and D<-1.6 else 0;lo,hi=0.,1.
            for _ in range(18):
                f=(lo+hi)/2
                if at(lean+f*D)[2]>far: lo=f
                else: hi=f
            R,an,d=at(lean+hi*D)
        return s.up.solve(hip,Rh,an)+[R]
class Pose:
    def __init__(s,R): s.R=[np.eye(3)]*len(R.B);s.p=[b.a.copy() for b in R.B];s.root=np.zeros(3)
class Rig:
    def __init__(s,L,B):
        s.L,s.B=L,B;s.legs=[l for l in L if l.type=='leg'];z=min((l.C[:,2]-l.C[:,4]).min() for l in (s.legs or L));z=0. if abs(z)<(.09*np.mean([l.P[0,2]-z for l in s.legs]) if s.legs else .01*max(np.ptp(l.P[:,1]) for l in L)) else z;s.ground=z;s.leg={l:Leg(l,z) for l in s.legs}
        s.spine=next((l for l in L if l.type=='spine'),L[0]);s.size=max(np.ptp(np.vstack([l.P[:,:3] for l in L]),axis=0));s.H=np.mean([g.H for g in s.leg.values()]) if s.legs else s.size*.25
        # head end: the end of the spine that is further to the front
        P=s.spine.P[:,:3];s.front=len(P)-1 if P[-1,1]<P[0,1]+1e-6 or P[-1,2]>P[0,2]+.5*abs(P[-1,1]-P[0,1]) else 0
        r=sorted(s.legs,key=lambda l:l.P[-1,1]);ys=[];s.pair={}
        for l in r:
            k=l.d['name'];
            if k not in ys: ys.append(k)
            s.pair[l]=ys.index(k)
        if not s.legs: s.line=Line(s)
        s.pairs=len(ys);s.names=ys;s.upright=s.spine.P[-1,2]-s.spine.P[0,2]>1.2*abs(s.spine.P[-1,1]-s.spine.P[0,1])
    def lift_(s,l,a):
        """how far a tilted foot has to come up so that its toes stay above the floor"""
        g=s.leg[l];P=l.P[:,:3]
        if abs(a)<1e-6 or len(P)-1<=g.m: return 0.
        lo=0.;at=np.zeros(3)
        for i in range(g.m,len(P)-1): at=at+aa(X,a*(1 if i==g.m else .4))@(P[i+1]-P[i]);lo=min(lo,at[2]-(P[i+1]-P[g.m])[2])
        return -lo
    def pose(s,loc=(0,0,0),turn=np.eye(3),local=None,feet=None,footpitch=None,lean=None,legs=None):
        """turn: rotation of the first bone; local: {bone: rotation relative to its parent}; feet: {leg: wanted place of the foot}"""
        local=local or {};n=len(s.B);R=[None]*n;p=[None]*n;loc=A(loc,float)
        for b in s.B:
            if b.parent is None: R[b.id]=np.eye(3);p[b.id]=b.a.copy();continue
            q=b.parent.id;top=b.parent.parent is None;l=b.limb
            if top: p[b.id]=b.a+loc;R[b.id]=turn@local.get(b,np.eye(3))
            else: p[b.id]=p[q]+R[q]@(b.a-b.parent.a);R[b.id]=R[q]@local.get(b,np.eye(3))
            if legs and l in legs: R[b.id]=legs[l][b.i];continue
            if l in s.leg and feet and l in feet:
                g=s.leg[l]
                if b.i==0: g.q=g.solve(p[b.id],R[q] if not top else R[b.id],feet[l]+[0,0,s.lift_(l,(footpitch or {}).get(l,0.))],(lean or {}).get(l,0.))
                if b.i<g.m: R[b.id]=g.q[b.i]
                else: a=(footpitch or {}).get(l,0.);R[b.id]=aa(X,a*(1 if b.i==g.m else .4))@(np.eye(3))
        return R,p
# ---- movements. Each returns frames of (R,p) and facts about the clip
def wave(k,t,amp,lag=.12): return amp*math.sin(2*math.pi*(t-k*lag))
def soft(s,t,local,amp=1.,speed=1,lift=0.):
    """tails, ears, tentacles, feelers and folded wings follow along"""
    for l in s.L:
        if l.type in('tail','tentacle','feeler','ear','hang'):
            n=len(l.bones);a={'tail':.16,'tentacle':.3,'feeler':.14,'ear':.12,'hang':.12}[l.type]*amp;ph=(hash_(l.name)%7)/7 if l.type!='tail' else 0
            side=nrm(np.cross(l.P[-1,:3]-l.P[0,:3],Z)+1e-6)
            for i,b in enumerate(l.bones): g=(.35+.65*(i+1)/n)*min(1.,5/n);local[b]=aa(Z,wave(i,t*speed+ph,a*g,.7/n))@aa(side,wave(i,t*speed*(2 if speed==1 else 1)+ph+.2,a*.35*g,.7/n)+lift*g)
def hash_(n): return sum(ord(c)*(i+3) for i,c in enumerate(n))
def spread(s,local,k=1.): pass
def slerp(R0,R1,k):
    Q=R1@R0.T;a=math.acos(np.clip((np.trace(Q)-1)/2,-1,1))
    if a<1e-6: return R0
    x=A([Q[2,1]-Q[1,2],Q[0,2]-Q[2,0],Q[1,0]-Q[0,1]]);return aa(x if np.linalg.norm(x)>1e-9 else X,a*k)@R0
def wings(s,t,local,flap=0.,fold=1.):
    """open wings beat, folded wings lie against the body. The kit finds the folded shape itself"""
    ab={} # turn of each wing bone when folded, measured from the body
    W=[l for l in s.L if l.type in('wing','finger')]
    for l in W:
        q=l.side or 1
        if l.d.get('sheet') is not None: # a wing cut from a picture: folded = as in the picture; open = turned out to the side
            P=l.P[:,:3];d=P[-1]-P[0];up_=math.degrees(math.atan2(abs(d[0]),np.linalg.norm(d[1:])));tn=math.radians(l.d.get('open',max(0,70-up_)))*(1-fold)
            for i,b in enumerate(l.bones): up=flap*[.75,.30,.28][min(i,2)]*math.sin(2*math.pi*(t-.09*i));local[b]=aa(Z,q*tn)@aa(Y,-q*(up+.4*(1-fold)*(up_<30))) if i==0 else aa(Y,-q*up)
            continue
        if l.type=='wing':
            n=len(l.bones);T=[[.30,.90,.42],[.10,-.93,.30],[.04,.99,-.16]]
            for i,b in enumerate(l.bones):
                d=nrm(b.b-b.a);w=nrm(A(T[min(i,2)])*[q,1,1]);F=between(d,w);ab[b]=F
                up=flap*[.75,.42,.32][min(i,2)]*math.sin(2*math.pi*(t-.09*i));back=flap*.22*max(0,math.cos(2*math.pi*(t-.05)))*(1 if i==1 else 0);open_=aa(Y,-q*(up+(.10*flap if i==0 else 0)))@aa(Z,q*back)
                par=ab.get(b.parent,np.eye(3)) if i else np.eye(3);local[b]=slerp(open_,par.T@F,fold) if fold else open_
        else:
            fam=[x for x in W if x.type=='finger' and x.side==l.side];k=fam.index(l)/max(1,len(fam)-1)
            for i,b in enumerate(l.bones):
                d=nrm(b.b-b.a);w=nrm(A([(.10-.12*k)*q,.97,-.10-.34*k]));F=between(d,w);ab[b]=F;open_=aa(Y,-q*flap*.17*math.sin(2*math.pi*(t-.2-.07*i)));par=ab.get(b.parent,np.eye(3));local[b]=slerp(open_,par.T@F,fold) if fold else open_
def arms(s,local,f):
    for l in s.L:
        if l.type=='arm':
            q=l.side or 1;P=l.P[:,:3];d=nrm(P[-1]-P[0]);down=math.radians(l.d.get('down',max(0,58-math.degrees(math.acos(np.clip(d@-Z,-1,1)))) if 0 else 0))
            now=math.acos(np.clip(d@-Z,-1,1));want=min(now,math.radians(l.d.get('rest',16)));sw,el,out=f(l,q);n=len(l.bones)
            base=aa(Y,q*(now-want-out)) if abs(d[0])>.2 else np.eye(3);local[l.bones[0]]=aa(X,sw)@base
            if n>1: local[l.bones[1]]=np.linalg.inv(base)@aa(X,-abs(el))@base
def spine(s,local,yaw=0.,pitch=0.,roll=0.,wave_=0.,t=0.,head=0.,headyaw=0.):
    bs=s.spine.bones;n=len(bs)
    for i,b in enumerate(bs):
        w=wave_*math.sin(2*math.pi*(t-i*.9/n)) if wave_ else 0
        if i==0: local[b]=aa(Z,w);continue
        local[b]=aa(Z,yaw/n+w)@aa(X,pitch/n)@aa(Y,roll/n)
    for l in s.L:
        if l.type in('neck','head'):
            for b in l.bones: local[b]=aa(X,-head/len(l.bones))@aa(Z,headyaw/len(l.bones))
def jaw(s,local,a):
    for l in s.L:
        if l.type=='jaw': local[l.bones[0]]=aa(X,a) if abs(l.P[-1,0]-l.P[0,0])<.5*np.linalg.norm(l.P[-1,:3]-l.P[0,:3]) else aa(Z,a*(l.side or 1))
        if l.type=='fang': local[l.bones[0]]=aa(X,-a*.8)
def gait(s,l,kind):
    """when in the cycle this leg starts its step, for any number of legs"""
    i=s.pair[l];r=0 if l.side>=0 else 1;n=s.pairs
    if n==1: return r*.5
    if n==2:
        hind=i==1
        if kind=='walk': return (0 if hind else .25)+r*.5
        if kind=='trot': return ((1 if hind else 0)+r)%2*.5
        return (.0+r*.1) if hind else (.42+r*.12) # gallop
    return ((i+r)%2)*.5+(n-1-i)*.05/max(1,n-2)
def move(s,kind,fps=60):
    """walk, trot or run, on the spot. Feet travel exactly with the ground, so nothing slides at the speed that is given"""
    if s.legs and s.L[0].d.get('move')!='simple':
        k_=kind_(s)
        if k_=='two': return two(s,kind,fps)
        if k_=='many' or style(s)[0].get('engine')=='side': return many(s,kind,fps)
    n=s.pairs;H=s.H;bug=n>=3;loop=[];run=kind=='run'
    if not s.legs: return crawl(s,kind,fps)
    if s.pairs==2 and not s.upright and len(s.legs)==4 and all(g.m>=2 for g in s.leg.values()) and s.L[0].d.get('move')!='simple': return stride(s,kind,fps)
    duty={'walk':.62,'trot':.44,'run':.38 if n==1 else .30}[kind] if not bug else (.6 if not run else .54)
    T={'walk':1.22,'trot':.74,'run':.74 if n==1 else .64}[kind]*math.sqrt(max(H,.02)) if not bug else (1.05 if not run else .55)*math.sqrt(max(H,.02));T=max(.3,T)
    reach=min(g.reach-g.rest for g in s.leg.values());travel=H*({'walk':.62,'trot':.70,'run':.80 if n==1 else 1.0}[kind] if not bug else (.75 if not run else .95));travel*=s.L[0].d.get('stride',1)
    if s.pairs!=2 or s.upright:
        g_,mo=style(s) if s.pairs!=2 else ({},{});q=lambda k,d=1.:g_.get(k,d)
    else: g_,mo={},{};q=lambda k,d=1.:d
    T*=q('t')/mo.get('speed',1);travel*=q('step')*mo.get('stride',1);drag=q('drag',0);sway_=q('sway')*mo.get('sway',1);bob_=q('bob')*mo.get('bounce',1);lean_=math.radians(q('lean',0));crouch=q('low',0)+mo.get('crouch',0)
    N=max(12,int(round(T*fps)));lift=q('lift')*mo.get('lift',1)*H*({'walk':.13,'trot':.2,'run':.27}[kind] if not bug else .3);low=-(.035 if kind=='walk' else .06 if n==1 or kind=='trot' else .11)*H if not bug else 0
    low-=crouch*H;ripple=q('ripple',0)
    gal=run and n==2
    for f in range(N):
        t=f/N;local={};feet={};fp={};ln_={}
        for l,g in s.leg.items():
            slow=drag if l.side<0 else 0;u=(t-gait(s,l,'gallop' if gal else kind if kind!='run' else 'trot')-(ripple*(s.pairs-1-s.pair[l])*.5/max(1,s.pairs) if bug else 0))%1;home=g.foot+0.;fw=.0
            if u<duty: k=u/duty;y=(k-.5)*travel;z=0.;pi=-.0
            else: k=(u-duty)/(1-duty);e=k-math.sin(2*math.pi*k)/(2*math.pi)*.85;y=(.5-e)*travel;z=lift*(math.sin(math.pi*k)**1.0*(1.1-.35*k) if not bug else math.sin(math.pi*k))
            if g.m<len(l.bones) or n<=2: # the heel lifts before the foot leaves the ground, the toes come up before it lands
                roll=curve(u,[(0,-.16),(duty*.18,0),(duty*.62,0),(duty,.62),(duty+(1-duty)*.35,.95 if run else .7),(1-(1-duty)*.2,-.22),(1,-.16)]);fp[l]=roll
                ln=np.linalg.norm(l.P[g.m+1:,:3][-1]-l.P[g.m,:3]) if g.m<len(l.bones) else 0;z+=max(0,math.sin(max(0,roll))*ln*(.85 if u<duty else .4))
            if g.ankle is not None: # hock and wrist: give a little under the weight, push off, fold up under the leg, reach out again
                hind=g.heel or s.pair[l]==n-1;hard={'walk':.8,'trot':1.,'run':1.15}[kind];o=1-duty
                th=curve(u,[(0,-.16),(duty*.4,-.10 if hind else .02),(duty*.72,.16),(duty,.72*hard),(duty+o*.30,(1.15 if hind else 1.55)*hard),(duty+o*.55,(.75 if hind else 1.15)*hard),(duty+o*.88,-.26),(1,-.16)])
                ln_[l]=th;fp[l]=curve(u,[(0,-.10),(duty*.14,0),(duty*.66,0),(duty,.80*hard),(duty+o*.32,(1.45 if hind else 1.95)*hard),(duty+o*.60,(.85 if hind else 1.2)*hard),(duty+o*.90,-.30),(1,-.10)])
                k=max(0,(u-duty)/o);La=np.linalg.norm(g.ankle);z=(H*{'walk':.05,'trot':.10,'run':.15}[kind]*math.sin(math.pi*k)+La*.80*(1-math.cos(max(0,th))) if u>=duty else 0)+max(0,math.sin(min(max(0,fp[l]),1.5)))*ln*(.85 if u<duty else .85*(1-ease(k*1.6))+.15*math.sin(math.pi*k))
            z*=1-slow;fp[l]=fp.get(l,0)*(1-slow*.6);feet[l]=home+[0,y,z]
        b2=math.cos(4*math.pi*t);b1=math.sin(2*math.pi*t)
        if gal: bob=.085*H*math.cos(2*math.pi*(t-.93));flex=-.52*math.sin(2*math.pi*(t-.18));pit=.075*math.sin(2*math.pi*(t-.38))-.5*flex # the back rounds when the hind legs swing under it and stretches when they push
        elif bug: bob=.03*H*b2;pit=.012*b2;flex=0
            # walking the body is highest over the standing leg, trotting and running it is lowest there and flies in between
        else: bob=(.022 if kind=='walk' else .05)*H*(1 if kind=='walk' else -1)*math.cos(4*math.pi*(t-duty/2));pit=.014*b2+(.13 if run and n==1 else 0);flex=0
        sway=(.03*H if n==1 and not run else .012*H if not bug else .01*H)*b1;yaw=(.10 if n==1 else .05 if not bug else .03)*b1;roll=(.045 if n==1 else .03 if not bug else .02)*b1
        bob*=bob_;sway*=sway_;roll*=sway_
        if drag: roll+=.05*drag*(1+math.sin(2*math.pi*(t-.2)));pit+=.06*drag*math.sin(2*math.pi*(t-.1))
        if lean_: pit+=lean_*(.5 if s.upright else 0)
        spine(s,local,yaw=-yaw*1.9 if n==1 else -yaw*1.6,pitch=flex+(lean_ if s.upright else 0),roll=-roll*1.4,head=pit*.8+(lean_ if s.upright else 0)+flex*.9+.03*b2,headyaw=yaw*.8)
        ar=q('arms');eb=math.radians(q('elbow',0));arms(s,local,lambda l,q:((.38 if not run else .75)*ar*math.sin(2*math.pi*t)*q*(-1)+(.10 if not run else 0)+eb*.3+lean_*.5,(.25+.12*math.sin(2*math.pi*t)*q+eb) if not run else 1.35,.05))
        soft(s,t,local,1. if not run else 1.35,1,.12 if run else 0);wings(s,t,local,0.04,1);loop.append(s.pose([sway,0,low+bob],aa(Z,yaw)@aa(X,pit)@aa(Y,roll),local,feet,fp,ln_))
    return loop,dict(name=kind,loop=True,speed=round(travel/duty/T,2),seconds=round(N/fps,3))
def hold_head(s,local,Rc,keep=.85,nod_=0.,yaw=0.):
    """the head keeps looking ahead while the chest turns under it"""
    nk=[b for l in s.L if l.type=='neck' and not getattr(l.on,'type','')=='head' for b in l.bones];hd=[l for l in s.L if l.type=='head'];seq=nk+[l.bones[0] for l in hd];k=max(1,len(nk)+(1 if hd else 0))
    want=aa(Z,yaw)@aa(X,nod_);Q=Rc.T@slerp(Rc,want,keep)
    for b in seq: local[b]=slerp(np.eye(3),Q,1/k)
class Walker:
    """legs that are not driven by measured joint curves: two legs, six and more, and legs that stand out to the side. Feet first, then the body, then the legs"""
    def __init__(w,s,kind,duty,trav,phase,lift,roll,wide=0.,early=.8,out=0.,narrow=1.):
        w.s,w.kind,w.duty,w.trav,w.phase,w.lift,w.roll,w.early,w.out=s,kind,duty,trav,phase,lift,roll,early,out;w.d={}
        for l,g in s.leg.items():
            P=l.P[:,:3];m=g.m;f=g.foot.copy();sd=np.sign(f[0]) or 1.;f[0]=f[0]*narrow+sd*wide;q=dict(foot=f,nb=len(l.bones)-m,kind='tip')
            if q['nb']>0:
                v=P[-1]-P[m];h=v*[1,1,0];n=np.linalg.norm(h);q['ax']=np.cross(Z,h/n) if n>1e-6 else X;q['ln']=n
                if g.ankle is None and P[m][2]-s.ground>.25*n: # a whole foot: heel, ball, toes
                    q['kind']='sole';q['heel']=np.array([0,0,s.ground-P[m][2]])-h*.24;b=P[m+1]-P[m] if q['nb']>1 else v*.72;q['tip']=v-b;q['ball']=np.array([b[0],b[1],max(b[2],s.ground-P[m][2])])
                else: q['kind']='toe';q['ball']=v
            w.d[l]=q
    def stance(w,l,k):
        """place of the ankle (or the ball, or the tip) and tilt of the foot; k 0..1 while it is down"""
        q=w.d[l];p=q['foot']+[0,(k-.5)*w.trav,0]
        if q['kind']=='tip': return p,0.
        r0,r1=w.roll;r=curve(k,[(0,-r0),(.16,0),(.55,0),(1,r1)])
        if q['kind']=='toe' and r<0: r*=.4
        c=q['heel'] if r<0 and q['kind']=='sole' else q['ball'];return p+c-aa(q['ax'],r)@c,r
    def place(w,l,u):
        """(place, tilt) at any time u of this leg's own stride"""
        s,q=w.s,w.d[l];d=w.duty
        if u<d: return w.stance(l,u/d)
        k=(u-d)/(1-d);e=.01;f=(1-d)/d/e;(a,ra),(a_,_),(b,rb),(b_,_)=w.stance(l,1),w.stance(l,1-e),w.stance(l,0),w.stance(l,e);va,vb=(a-a_)*f,(b_-b)*f;h=(2*k**3-3*k*k+1)*a+(k**3-2*k*k+k)*va+(3*k*k-2*k**3)*b+(k**3-k*k)*vb
        h[2]=(1-ease(k))*(a[2]+va[2]*k*max(0,1-k/.4)**2)+ease(k)*b[2]+w.lift*math.sin(math.pi*k**w.early)**2;h[0]+=np.sign(q['foot'][0])*w.out*math.sin(math.pi*k)**2
        r=curve(k,[(0,ra),(.30,ra*.72),(.68,-.10),(.90,rb*1.1),(1,rb)]) if q['kind']!='tip' else 0.
        if q['kind']!='tip': # nothing scrapes over the floor
            M=aa(q['ax'],r);low=min((M@q['ball']-q['ball'])[2],(M@q['heel']-q['heel'])[2],(M@q['ball']+aa(q['ax'],w.toes(l,u,r))@q['tip']-q['ball']-q['tip'])[2]) if q['kind']=='sole' else (M@q['ball']-q['ball'])[2];need=q['foot'][2]-low+.016*s.H*math.sin(math.pi*k);x=need-h[2];h[2]+=.006*s.H*math.log1p(math.exp(min(60,x/(.006*s.H))))*math.sin(math.pi*k)**.5
        return h,r
    def toes(w,l,u,r):
        """tilt of the toes: flat until they leave the floor, then they follow the foot, and before landing they are raised a little"""
        d=w.duty
        if u<=d: return min(r,0.) if r<0 else 0.
        k=(u-d)/(1-d);return r*(ease(k/.38) if r>0 else 1.)-.12*math.sin(math.pi*np.clip((k-.45)/.55,0,1))
    def solve(w,l,u,hip,Rh,swivel=0.,lean=None):
        s,g,q=w.s,w.s.leg[l],w.d[l];p,r=w.place(l,u);R=(g.solve(hip,Rh,p,lean or 0.) if g.ankle is not None else Chain.solve(g,hip,Rh,p))
        if swivel: # the knee turns out to the side
            c=g.up if g.ankle is not None else g;sd=np.sign(l.P[0,0]) or 1.;ax=nrm(p-hip);kn=np.cross(R[0]@c.n,ax);sg=np.sign(c.v[0]@np.cross(c.n,c.ax)) or 1.;kn=nrm(kn-(kn@ax)*ax)*sg # which way the knee points, also when the leg is almost straight
            old=Rh@(np.cross(c.n,c.ax)*sg);want=np.array([sd,0,.35])*swivel+old*(1-swivel);want=nrm(want-(want@ax)*ax);M=aa(ax,math.atan2(np.cross(kn,want)@ax,kn@want));R=[M@x for x in R]
        n=q['nb']
        if n>0: R=list(R)+[aa(q['ax'],r)]+[aa(q['ax'],w.toes(l,u,r))]*(n-1)
        return R
    def room(w,l,u,hip,far): # how high the hip may be so that this leg still reaches
        p,_=w.place(l,u);g=w.s.leg[l];L_=(g.up.reach+np.linalg.norm(g.ankle)*.93 if g.ankle is not None else g.reach)*far;c=L_**2-((p-hip)[:2]**2).sum();return p[2]+math.sqrt(max(c,1e-6))
def soft_low(z,n=3): F=np.fft.rfft(z);F[n+1:]=0;return np.fft.irfft(F,len(z))
def two(s,kind,fps=60):
    """people, ogres, birds. Heel first, roll over the ball, push off; the hips turn with the leg, the chest against it, the head stays level"""
    g_,mo=style(s);q=lambda k,d=1.:g_.get(k,d);H=s.H;run=kind!='walk';sc=math.sqrt(max(H,.02));sp=mo.get('speed',1);T=(1.14 if not run else .74)*sc*q('t')/sp;N=max(14,int(round(T*fps)));T=N/fps;duty=(.62 if not run else .36)+q('hold',0)
    step=(1.45 if not run else 2.75)*q('step')*mo.get('stride',1);drag=q('drag',0);crouch=(q('low',0)+mo.get('crouch',0)+(.05 if run else 0))*H;lean=math.radians(q('lean',0)+(9 if run and s.upright else 0));sway=q('sway')*mo.get('sway',1);bob=q('bob')*mo.get('bounce',1);lift=q('lift')*mo.get('lift',1);dig=any(g.ankle is not None for g in s.leg.values())
    ph={l:0. if l.side>=0 else .5+.06*drag for l in s.legs};far=.985 if not run else .97;hipz=np.mean([l.P[0,2] for l in s.legs]);nb=len(s.spine.bones);cx=np.mean([l.P[0,:3] for l in s.legs],axis=0)
    def body(t):
        c=math.cos(2*math.pi*(t-.02));yaw=-(.085 if not run else .13)*c*min(1.6,.6+.4*sway);lst=-(.045 if not run else .06)*math.sin(2*math.pi*(t-.03))*sway+.05*drag*math.sin(2*math.pi*(t-.35));sx=(.035 if not run else .012)*H*math.sin(2*math.pi*(t-.05))*sway;sy=.012*H*math.sin(4*math.pi*(t-.08))*bob
        return yaw,lst,np.array([sx,sy,0.])
    for tr in range(30): # as long a step as the legs allow
        W={}
        for l in s.legs: dd=duty*(1-.12*drag if l.side<0 else 1);W[l]=Walker(s,kind,dd,step*dd*H,0,(.035 if not run else .23)*H*lift*(1-.75*drag if l.side<0 else 1),((.33 if not run else .12)*(1-.8*drag if l.side<0 else 1)*min(1.2,lift),(.80 if not run else 1.0)*(1-.55*drag if l.side<0 else 1)),early=.8 if not run else .72,narrow=q('narrow',.86 if not run else .70))
        M=72;cand=np.full(M,9e9)
        for i in range(M):
            t=i/M;yaw,lst,sh=body(t);Rb=aa(Z,yaw)@aa(Y,lst)
            for l in s.legs:
                u=(t-ph[l])%1;w=W[l]
                if u<w.duty*1.0: off=Rb@(l.P[0,:3]-cx);hp=cx+off+sh;cand[i]=min(cand[i],w.room(l,u,hp,far)-off[2])
        z=np.minimum(cand,hipz-crouch)
        if run: z=(np.nanmin(np.where(cand<8e9,cand,np.nan)) if (cand<8e9).any() else hipz)*0+hipz-crouch-(.045*bob*H)*np.cos(4*math.pi*(np.arange(M)/M-W[s.legs[0]].duty/2))-.02*H
        else: z=np.where(cand>8e9,hipz-crouch,z);z=soft_low(z,4)
        over=max(0.,(z-cand).max());drop=hipz-crouch-(z-over).mean()
        if drop<(.055 if not run else .12)*H or tr==29: z=z-over;break
        step*=.96
    zf=ring(z);O=[]
    if bob!=1 and not run: zm=z.mean();zz=zm+(z-zm)*bob;zz-=max(0,(zz-cand).max());zf=ring(zz)
    for f in range(N):
        t=f/N;local={};yaw,lst,sh=body(t);turn=aa(Z,yaw)@aa(Y,lst)@aa(X,lean*.35);late=lambda a:2*math.pi*(t-a);up_=s.upright
        cy=(.10 if not run else .20)*math.cos(late(.06))*min(1.4,.5+.5*sway);croll=lst*-.75;heavy=.022*(bob-.4)*math.sin(4*math.pi*(t-.13))
        for i,b in enumerate(s.spine.bones):
            if i==0: local[b]=np.eye(3);continue
            k=1/(nb-1);local[b]=aa(Z,(-yaw+cy)*k)@aa(X,(lean*.65+heavy)*k)@aa(Y,(-lst+croll)*k)
        chest=turn
        for b in s.spine.bones: chest=chest@local[b]
        ln=lean if up_ else 0;hold_head(s,local,chest,.86,nod_=math.radians(q('head',0))+.030*math.sin(4*math.pi*(t-.17))*bob*(1 if not run else 1.4)+ln*.12,yaw=.02*math.cos(late(.1)))
        ar=q('arms');eb=math.radians(q('elbow',0));hold=math.radians(q('hands',0))
        def arm(l,q_):
            P=l.P[:,:3];up=lambda v:math.atan2(-v[1],-v[2]) if v[2]<0 else .5;v0,v1=P[1]-P[0],P[-1]-P[1] if len(P)>2 else P[1]-P[0];f0=np.clip(up(v0),-.4,.6);f1=np.clip(up(v1)-f0,0,.9) # how far it already points forward, and how far it is already bent
            a=math.cos(late(.07))*q_;b=math.cos(late(.13))*q_ # plus = this arm is behind
            return ((.36 if not run else .56)*ar*a+f0+(.05 if not run else .30)-ln*.55-hold,max(0,(.20 if not run else 1.18)+eb*(1 if not run else .55)+(.20 if not run else .34)*ar*(.5-.5*b)-f1),.05+.03*sway*abs(a)+q('elbows',0))
        arms(s,local,arm);soft(s,t,local,.8 if not run else 1.1,1,.12 if run else 0);wings(s,t,local,.04,1);R,p=s.pose([0,0,0],turn,local);hp=np.mean([p[l.bones[0].id] for l in s.legs],0);loc=np.array([cx[0]+sh[0]-hp[0],cx[1]+sh[1]-hp[1],zf(t)-hp[2]]);legs={}
        for l in s.legs:
            w=W[l];u=(t-ph[l])%1;d=w.duty;b=l.bones[0];Rp=R[b.parent.id] if b.parent.parent is not None else turn;th=None
            if dig: o=1-d;hd=.8 if not run else 1.15;th=curve(u,[(0,-.16),(d*.4,-.10),(d*.72,.16),(d,.66*hd),(d+o*.30,1.05*hd),(d+o*.55,.70*hd),(d+o*.88,-.26),(1,-.16)])
            legs[l]=w.solve(l,u,p[b.id]+loc,Rp,lean=th)
        O.append(s.pose(loc,turn,local,legs=legs))
    return O,dict(name=kind,loop=True,speed=round(float(step*H/T),2),seconds=round(T,3),style=mo['style'])
def many(s,kind,fps=60):
    """six legs and more, and four legs that stand out to the side like a lizard's"""
    g_,mo=style(s);q=lambda k,d=1.:g_.get(k,d);H=s.H;n=s.pairs;run=kind=='run';mid=kind=='trot';spr=q('bend',0);sc=math.sqrt(max(H,.02));T=(1.12 if not run else .62 if not mid else .8)*sc*q('t')/mo.get('speed',1);T=T if not mid else .85*sc*q('t')/mo.get('speed',1);N=max(12,int(round(T*fps)));T=N/fps
    duty=q('duty',.68) if kind=='walk' else .58 if mid else .52;P0=np.array([l.P[0,:3] for l in s.legs]);side=np.mean([abs(s.leg[l].foot[0]-l.P[0,0]) for l in s.legs]);nat=side>.45*H;wide=0. if nat or not spr else .46*H;low=(q('low',0)+mo.get('crouch',0)+(.38 if spr and not nat else 0))*H;sway=q('sway')*mo.get('sway',1);bob=q('bob')*mo.get('bounce',1)
    clear=min([(l.C[:,2]-l.C[:,3:].max(1)).min() for l in s.L if l.type in('spine','head','neck','jaw')])-s.ground;low=min(low,max(0,.8*clear));size_=H+.35*side;step=(1.15 if kind=='walk' else 1.6 if run else 1.35)*size_*q('step')*mo.get('stride',1);rip=q('ripple',0);ph={}
    for l in s.legs:
        i=s.pair[l];r=0 if l.side>=0 else 1
        ph[l]=((i+r)%2*.5+(n-1-i)*(.045 if not run else .02))%1 if not rip else ((n-1-i)/n*.92+r*.5)%1
        if n==2: ph[l]=([.0,.5][r] if i==1 else [.5,.0][r]+(-.12 if kind=='walk' else -.04 if mid else 0))%1
    ln=max(1e-6,abs(s.spine.P[-1,1]-s.spine.P[0,1]));bs=s.spine.bones;nb=len(bs);lift=(.26 if not run else .30)*(H if not spr else .55*H)*q('lift')*mo.get('lift',1);hind=[l for l in s.legs if s.pair[l]==n-1 and l.side>=0] or s.legs[:1];fore=[l for l in s.legs if s.pair[l]==0 and l.side>=0] or s.legs[:1];A_=math.radians(spr)*(1 if kind=='walk' else 1.15)*mo.get('flex',1)
    def body(t):
        local={};yh=-A_*math.cos(2*math.pi*(t-ph[hind[0]]-.04));yf=-A_*math.cos(2*math.pi*(t-ph[fore[0]]-.04)) # each girdle turns the landing foot forward
        if not spr: yh=yf=.022*sway*math.sin(2*math.pi*t)
        a,b=(yh,yf) if s.front else (yf,yh);b2=math.sin(4*math.pi*(t-.08));roll=(.020*sway if not spr else .035)*math.sin(2*math.pi*(t+.05));pit=.008*bob*math.sin(4*math.pi*(t+.03))
        for i,x in enumerate(bs): local[x]=np.eye(3) if i==0 else aa(Z,(b-a)/max(1,nb-1))
        turn=aa(Z,a)@aa(X,pit)@aa(Y,roll);head=turn
        for x in bs: head=head@local[x]
        if s.front==0: head=turn
        hold_head(s,local,head,.80 if spr else .5,yaw=-.12*yf if spr else 0.)
        soft(s,t,local,.35 if not spr else .45);wings(s,t,local,.04,1)
        for l in s.L: # a tail goes on with the wave, a thick rear end only follows softly
            if l.type=='tail':
                k=len(l.bones);fat=heavy_end(l)
                for i,x in enumerate(l.bones): local[x]=(aa(Z,(-yh*.55 if i==0 else 0)+A_*1.05*(.6+.8*i/k)*math.cos(2*math.pi*(t-ph[hind[0]]-.04-.16*(i+1)*5/k))*(5/k)*.55) if spr else aa(X,.010*bob*math.sin(4*math.pi*(t-.14)) if i==0 else 0)@aa(Z,.022*sway*math.sin(2*math.pi*(t-.18)) if i==0 else 0) if fat else local.get(x,np.eye(3)))
        return local,turn,np.array([(.010*H*sway if not spr else .03*H)*math.sin(2*math.pi*(t+.02)),0,-low+(.012*H*b2*bob if not spr else .012*H*b2)])
    ctr=np.mean([b.a*.5+b.b*.5 for b in bs],axis=0)
    def at(t):
        local,turn,sh=body(t);R,p=s.pose([0,0,0],turn,local);now=np.mean([p[b.id]+R[b.id]@((b.b-b.a)*.5) for b in bs],axis=0);loc=ctr-now+sh;return local,turn,loc,R,p
    pull=0.
    for tr in range(36):
        w=Walker(s,kind,duty,step*duty,0,lift,((.12,.55) if not run else (.05,.75)),wide=wide,early=.78,out=(.07*H if not spr else .16*H));bad=0
        for l in s.legs: w.d[l]['foot'][0]+=(l.P[0,0]-w.d[l]['foot'][0])*pull
        for i in range(24):
            local,turn,loc,R,p=at(i/24)
            for l in s.legs:
                u=(i/24-ph[l])%1
                if u<duty: g=s.leg[l];hp=p[l.bones[0].id]+loc;bad=max(bad,np.linalg.norm(w.place(l,u)[0]-hp)/g.reach)
        if bad<.982: break
        if tr<9 and low<.6*clear: low+=.013*H # first a little lower, then shorter steps
        elif pull<.30: pull+=.03
        else: step*=.95
    O=[]
    for f in range(N):
        t=f/N;local,turn,loc,R,p=at(t);legs={}
        for l in s.legs:
            u=(t-ph[l])%1;b=l.bones[0];Rp=R[b.parent.id] if b.parent.parent is not None else turn
            if nat and spr or not spr: Rp=slerp(Rp,np.eye(3),.6)
            legs[l]=w.solve(l,u,p[b.id]+loc,Rp,swivel=0. if nat or not spr else .85)
        jaw(s,local,.0);O.append(s.pose(loc,turn,local,legs=legs))
    return O,dict(name=kind,loop=True,speed=round(float(step/T),2),seconds=round(T,3),style=mo['style'])
def heavy_end(l): return l.type=='tail' and l.C[:,3:].max()>.17*l.len and len(l.bones)<=5
def kind_(s): return 'none' if not s.legs else 'two' if s.pairs==1 else 'many' if s.pairs>=3 else 'four'
def style(s):
    """the way of moving: "move" on the spine, as a name or as {"style": name, "speed": 1.2, ...}"""
    m=s.L[0].d.get('move') or {};m={'style':m} if isinstance(m,str) else dict(m);k=kind_(s);T=gaits.BODIES[k];n=m.setdefault('style','heavy' if k=='four' and s.H>1.6 else 'swim' if s.L[0].d.get('swim') else gaits.FIRST[k])
    if n not in T: raise ValueError(f'"move": this body cannot move like "{n}". Use one of: '+', '.join(T))
    bad=[q for q in m if q!='style' and q not in gaits.MODIFIERS]
    if bad: raise ValueError(f'"move" does not know "{bad[0]}". It knows: '+', '.join(gaits.MODIFIERS))
    return T[n],m
def physics(T,L,g=9.81,rho=.1,N=256):
    """how a body moves on the feet that push it: up and down, nose up and down, side to side. L: [(landing time, duty, share of the weight, x, y)]"""
    t=np.arange(N)/N;fz=np.zeros(N);mx=np.zeros(N);my=np.zeros(N)
    for p,d,w,x,y in L:
        u=(t-p)%1;k=u/d;f=np.where(u<d,np.sin(np.pi*k)+(.30*np.sin(3*np.pi*k) if d>.5 else 0),0);f=f/f.mean()*w;fz+=f;yy=y;mx+=yy*f;my-=x*f
    def twice(a):
        F=np.fft.rfft(a-a.mean());k=np.arange(len(F));k[0]=1;F=-F/(2*np.pi*k/T)**2;F[0]=0;return np.fft.irfft(F,N)
    return [lambda q,c=c:float(np.interp(q%1*N,np.arange(N+1),np.r_[c,c[0]])) for c in(twice(g*fz),twice(g*mx/rho),twice(g*my/rho))]
class Step:
    """one leg driven by joint curves. All angles turn about the left-right axis, plus = the lower end goes back"""
    def __init__(s,l,g,J,hind,duty,lift=1.):
        s.l,s.g=l,g;V=np.diff(l.P[:,:3],axis=0);s.m=g.m;s.V=V[:g.m];s.c=[complex(v[1],v[2]) for v in s.V];s.hind=hind;s.duty=duty;s.toe=l.P[g.m+1:,:3]-l.P[g.m,:3] if g.m<len(V) else np.zeros((1,3));s.ln=np.linalg.norm(s.toe[-1]);s.hoof=len(V)>g.m and -s.toe[-1][2]>.55*np.hypot(*s.toe[-1][:2]);s.wt=[1.,.75] if hind else [1.,.12]
        names=(['knee','hock'] if hind else ['elbow','wrist']) if s.m>=3 else ['knee'];an=[1,-1] if hind or s.m<3 else [-1,1];s.sg=[];s.rest=[];s.J=[]
        for i in range(s.m-1):
            q=np.angle(s.c[i+1]/s.c[i]);sg=an[min(i,1)] if abs(q)<.25 else (1 if q>0 else -1);s.sg.append(sg);s.rest.append(q*sg) # how much the joint is bent when standing
            r,c=J[names[min(i,len(names)-1)]];D=J['duty'];f=ring([r-x for x in c]);s.J.append((f,D))
        s.lift=lift;s.far=.988 if duty>.5 else .975 if duty>.33 else .955
    def bend(s,u):
        O=[]
        for f,D in s.J:
            w=u/s.duty*D if u<s.duty else D+(u-s.duty)/(1-s.duty)*(1-D);k=0 if u<s.duty else math.sin(math.pi*(u-s.duty)/(1-s.duty));O.append(math.radians(f(w))*(1+(s.lift-1)*k))
        return O
    def fold(s,b,f):
        """turn of each bone for joint changes b and an extra fold f"""
        a=[0.]
        for i in range(s.m-1): q=s.rest[i]+b[i]+f*s.wt[min(i,1)];lo=.06 if s.wt[min(i,1)]>.5 else -.60;q=lo+.10*math.log1p(math.exp(min(60,(q-lo)/.10)));a.append(a[-1]+s.sg[i]*(q-s.rest[i]))
        return a
    def end(s,a): return sum(c*np.exp(1j*x) for c,x in zip(s.c,a))
    def reach(s,b,d):
        lo,hi=-1.6,2.4
        for _ in range(22):
            f=(lo+hi)/2
            if abs(s.end(s.fold(b,f)))>d: lo=f
            else: hi=f
        return f
    def stand(s,u,hip,ball):
        """joint angles that put the ball of the foot on its place; returns (turn of the leg, extra fold, how much is missing)"""
        t=complex(ball[1]-hip[1],ball[2]-hip[2]);b=s.bend(u);f=s.reach(b,abs(t));e=s.end(s.fold(b,f));return float(np.angle(t/e)),f,max(0,abs(t)-s.far*abs(s.end(s.fold(b,-1.6)))),float(np.angle(t*1j))
def stride(s,kind,fps=60):
    """walk, trot, run for animals on four legs, from joint curves and physics"""
    St,mo=style(s);G=dict(St[kind]);H=s.H;sc=math.sqrt(H);T=G['t']*sc/mo.get('speed',1);N=max(12,int(round(T*fps)));T=N/fps;hindname=s.names[1];lift=mo.get('lift',1)
    P={};limp=G.get('limp',0)
    for l in s.legs:
        h=l.d['name']==hindname;i=(2 if h else 0)+(0 if l.side>=0 else 1);P[l]=(h,G['feet'][i],G['duty'][1 if h else 0]*(1-.25*limp if (h and l.side<0) else 1))
    S={l:Step(l,s.leg[l],St['joints'][kind],h,d,lift*(1-limp*.7 if h and l.side<0 else 1)) for l,(h,p,d) in P.items()}
    com=np.mean([b.a*.5+b.b*.5 for b in s.spine.bones],axis=0);yf=np.mean([s.leg[l].foot[1] for l in s.legs if not P[l][0]]);yh=np.mean([s.leg[l].foot[1] for l in s.legs if P[l][0]]);wb=yh-yf;cy=yf+.42*wb # 58 % of the weight is on the front legs
    zf,pf,rf=physics(T,[(p,d,(.42 if h else .58)/2,s.leg[l].foot[0],s.leg[l].foot[1]-cy) for l,(h,p,d) in P.items()],rho=(.36*wb)**2)
    _,_,rl=physics(T,[(p,d,(.42 if h else .58)/2,s.leg[l].foot[0],0) for l,(h,p,d) in P.items()],rho=(.36*wb)**2)
    top=lambda f:max(abs(f(q/64)) for q in range(64));hold=lambda f,m:(lambda q,k=min(1,m/max(top(f),1e-9)):f(q)*k) # slow animals keep their balance with their muscles instead of tipping from step to step
    mz,mp=dict(walk=(.018,2.2),trot=(.05,3.5),run=(.055,7.5))[kind];slow_=max(.35,min(1,.62/max(G['duty']))**2) if kind=='walk' else 1;zf=hold(zf,mz*H*G.get('heave',1));pf=hold(pf,math.radians(mp)*slow_*G.get('rock',1))
    bo=mo.get('bounce',1);sw=G.get('sway',1)*mo.get('sway',1);fx=math.radians(G['flex'])*mo.get('flex',1);bs=s.spine.bones;nb=len(bs);nk=[l for l in s.L if l.type in('neck','head')];cr=G.get('low',0)+mo.get('crouch',0)
    jw=np.array([1/(1+.9*i) for i in range(nb-1)]);jw/=max(jw.sum(),1e-9) # most of the bending is in the loins
    if s.front==0: jw=jw[::-1]
    gal=kind=='run' and abs(G['feet'][0]-G['feet'][1])<.4
    fl=[l.bones[0].id for l in s.legs if not P[l][0]];hl=[l.bones[0].id for l in s.legs if P[l][0]]
    def level(p): f_,h_=np.mean([p[i] for i in fl],0),np.mean([p[i] for i in hl],0);return math.atan2(f_[2]-h_[2],h_[1]-f_[1])
    level0=level([b.a for b in s.B])
    def body(t,low):
        local={};flex=fx*math.cos(2*math.pi*(t-G['at'])*(1 if gal or G['flex']>=9 else 2));lat=(0 if gal else .055)*math.sin(2*math.pi*(t-G['feet'][2]-.05))*min(1.5,sw);nose=pf(t)*bo*(.72 if gal else 1)
        for i,b in enumerate(bs): local[b]=np.eye(3) if i==0 else aa(Z,lat*(1 if i<=nb/2 else -.6))@aa(X,flex*jw[i-1])
        roll=np.clip(rl(t)*.22*sw+(.018*sw*math.sin(2*math.pi*(t-G['feet'][2]+.02)) if not gal else .03*math.sin(2*math.pi*t)),-.12,.12);tip=nose-flex*.55
        if fx: # rounding the back must not drop the chest: the line from hip to shoulder only follows the forces
            _,p=s.pose([0,0,0],aa(X,tip),{b:local[b] for b in bs});tip+=level(p)-level0+nose
        turn=aa(Z,-lat*.7)@aa(X,tip)@aa(Y,roll)
        chest=tip+flex;tuck=math.radians(G['neck']+mo.get('neck',0));dip=math.radians(G['nod'])*math.cos(2*math.pi*(t-G['feet'][0]-.08)*(1 if gal else 2));lag=math.radians(1.5)*math.sin(2*math.pi*(t-.1)*(1 if gal else 2))
        nod(s,local,tuck+chest*.62+dip*.6,math.radians(G['head'])+chest*.30-dip*.35+lag,yaw=lat*.8)
        for l,(h,p,d) in P.items():
            if l.blade is not None:
                r,c=St['joints'][kind]['blade'];u=(t-p)%1;D=St['joints'][kind]['duty'];w=u/d*D if u<d else D+(u-d)/(1-d)*(1-D);local[l.blade]=aa(X,math.radians(ring(c)(w)-r)*1.45)
        R,p=s.pose([0,0,0],turn,local);now=np.mean([p[b.id]+R[b.id]@((b.b-b.a)*.5) for b in bs],axis=0);loc=com-now+[.012*H*sw*math.sin(2*math.pi*(t-G['feet'][2]-.12)) if not gal else 0,0,zf(t)*bo+low]
        return local,turn,loc,{l:p[l.bones[0].id]+loc for l in s.legs}
    md=float(np.mean([d for h,p,d in P.values()]))
    pitch={'walk':(-.10,.62),'trot':(-.06,.85),'run':(.05,1.0)}[kind];sink={'walk':.16,'trot':.28,'run':.38}[kind];r0=lambda l:-.06 if S[l].hoof else pitch[0]
    def ground(l,u,trav):
        """place of the ball of the foot and tilt of the paw while it is down"""
        h,p,d=P[l];g=s.leg[l];k=u/d;hf=S[l].hoof;r=curve(k,[(0,pitch[0]),(.14,0),(.60 if kind!='run' else .44,0),(1,pitch[1]*(.8 if h else 1))]) if not hf else curve(k,[(0,-.06),(.45,-sink),(.80,-.02),(1,pitch[1]*.75)]);y=(k-.5)*trav*d/md+((.045 if not h else -.03) if not gal else (G.get('back',.12) if not h else .13))*H-G.get('under',0)*H*h;q=S[l].ln
        return g.foot+[0,y,0]+(S[l].toe[-1]-aa(X,r)@S[l].toe[-1] if r>0 or hf else A([0,0,-r*q*.15])),r # the toe tip stays where it is while the heel comes up
    # as far as the legs can reach without the body sinking too low
    trav=G['step']*mo.get('stride',1)*md*H;best=None
    for tr in range(16):
        for low in(np.linspace(.03,{'walk':-.045,'trot':-.075,'run':-.15}[kind],10)-cr)*H:
            miss=0;f2=0
            for l in s.legs:
                h,p,d=P[l]
                for k in(0,.25,.5,.75,1): hip=body((p+k*d*.999)%1,low)[3][l];b,_=ground(l,k*d*.999,trav);a,f,m,_=S[l].stand(k*d*.999,hip,b);miss=max(miss,m);f2+=(f-.05)**2
            c=f2+(0 if miss<.004*H else 1e3*miss/H)
            if best is None or c<best[0]: best=(c,low,trav,miss)
        if best[3]<.012*H: break
        trav*=.95;best=None if tr<15 else best
    _,low,trav,_=best;tab={}
    for l in s.legs: # how the leg leaves the ground and how it has to arrive
        h,p,d=P[l];e=.012;q=lambda u:S[l].stand(u,body((p+u)%1,low)[3][l],ground(l,u,trav)[0])
        a0,a1=q(d-e*d),q(d*.9999);b0,b1=q(0),q(e*d);w=(1-d)/(e*d);tab[l]=(a1[3],(a1[3]-a0[3])*w,b0[3],(b1[3]-b0[3])*w,a1[1],0,b0[1],0,a1[0],b0[0]) # direction from hip to foot, extra fold
    her=lambda k,x0,v0,x1,v1:(2*k**3-3*k*k+1)*x0+(k**3-2*k*k+k)*v0+(3*k*k-2*k**3)*x1+(k**3-k*k)*v1
    leng={}
    for l in s.legs: # how fast hip and foot come apart while the foot stands, at both ends of the step
        h,p,d=P[l];q=lambda u:np.linalg.norm((ground(l,u,trav)[0]-body((p+u)%1,low)[3][l])[1:]);e=.02;w=(1-d)/(e*d);leng[l]=((q(d*.9999)-q(d-e*d))*w,(q(e*d)-q(0))*w)
    def free(l,k,hip):
        """length of the swinging leg: measured joints, but never longer than the room above the ground"""
        h,p,d=P[l];st=S[l];x=tab[l];g=s.leg[l];b=st.bend(d+(1-d)*k);way=her(k,x[0],x[1],x[2],x[3]);w0=.30 if gal and h else .5;f=x[4]*(1-float(ease(k/w0)))+x[6]*float(ease((k-.5)/.5));return way,b,f,abs(st.end(st.fold(b,f)))
    slope={}
    def air(l,k,hip):
        h,p,d=P[l];st=S[l];x=tab[l];g=s.leg[l];way,b,f,have=free(l,k,hip)
        if l not in slope: e=.02;slope[l]=(leng[l][0]-(free(l,e,hip)[3]-free(l,0,hip)[3])/e,leng[l][1]-(free(l,1,hip)[3]-free(l,1-e,hip)[3])/e)
        a,c=slope[l];w1,w2=.17,.26;q=1-k;have+=a*k*(1-k/w1)**2*(k<w1)-c*q*(1-q/w2)**2*(q<w2);top_=abs(st.end(st.fold(b,-1.6)))*(.995-.05*math.sin(math.pi*k)**.6);e=.015*H*math.sin(math.pi*k)+1e-5;have=top_-e*math.log1p(math.exp(min(60,(top_-have)/e))) # in the air a leg is never quite straight
        paw=lambda al:al[-1]+curve(k,[(0,x[8]),(.38,((.55 if not h else .35) if not st.hoof else .75)*lift),(.80,-.15 if not st.hoof else .10),(1,x[9])])
        al=None
        for _ in range(3):
            f=st.reach(b,have) if al is None else f;q_=st.fold(b,f);al=[way-float(np.angle(st.end(q_)*1j))+z for z in q_];r=paw(al);tp=(aa(X,r)@st.toe[-1])[2];toe=max(0,-tp+st.toe[-1][2]) if st.hoof else max(0,-tp+min(st.toe[-1][2],0));room=(hip[2]-g.foot[2]-.03*H*math.sin(math.pi*k)-toe)/max(.2,math.cos(way));e=.012*H*math.sin(math.pi*k)+1e-5;want=room-e*math.log1p(math.exp(min(60,(room-have)/e)));f=st.reach(b,max(want,.35*H))
        q_=st.fold(b,f);al=[way-float(np.angle(st.end(q_)*1j))+z for z in q_];return al,paw(al)
    for l in s.legs:
        h,p,d=P[l];st=S[l];cn=lambda q,ph,f:ph+st.fold(st.bend(q),f)[-1];q0=tab[l]
        tab[l]=q0[:8]+(ground(l,d*.9999,trav)[1]-cn(d*.9999,q0[8],q0[4]),r0(l)-cn(0,q0[9],q0[6]))
    Bd=[body(f_/N,low) for f_ in range(N)];AL={}
    for l in s.legs:
        h,p,d=P[l];st=S[l];rows=[];mask=[]
        for f_ in range(N):
            u=(f_/N-p)%1;hip=Bd[f_][3][l]
            if u<d: k=u/d;ball,r=ground(l,u,trav);ph,f,_,_=st.stand(u,hip,ball);al=[ph+x for x in st.fold(st.bend(u),f)];m=ease((k-.80)/.2)
            else: k=(u-d)/(1-d);al,r=air(l,k,hip);m=1-ease((k-.10)/.12)*(1-ease((k-.80)/.15))
            rows.append(al+[r]);mask.append(float(m))
        a_=A(rows);g_=a_.copy()
        for _ in range(3): g_=.25*np.roll(g_,1,0)+.5*g_+.25*np.roll(g_,-1,0) # the moment of leaving the ground is soft
        AL[l]=a_+(g_-a_)*A(mask)[:,None]
    O=[]
    for f_ in range(N):
        t=f_/N;local,turn,loc,hips=Bd[f_];legs={}
        for l in s.legs:
            h,p,d=P[l];st=S[l];u=(t-p)%1;hip=hips[l];al=AL[l][f_][:-1];r=AL[l][f_][-1];Rm=[aa(X,x_) for x_ in al];e=sum(R_@v for R_,v in zip(Rm,st.V));tx=s.leg[l].foot[0]-hip[0]
            Q=between(e,A([tx*(1-.12*math.sin(math.pi*(u-d)/(1-d)) if u>=d else 1),e[1],e[2]]));legs[l]=[Q@R_ for R_ in Rm]+[aa(X,r)]+[aa(X,r*.6 if r>0 else r)]*(len(l.bones)-st.m-1)
        soft(s,t,local,.45 if kind!='run' else .6,1,.10 if kind=='trot' else .30 if kind=='run' else 0);wings(s,t,local,0.04,1);jaw(s,local,{'walk':.03,'trot':.10,'run':.20}[kind]*G.get('mouth',St.get('mouth',0)))
        O.append(s.pose(loc,turn,local,legs=legs))
    return O,dict(name=kind,loop=True,speed=round(float(trav/md/T),2),seconds=round(T,3),style=mo.get('style','wolf'))
def still(s): return {l:g.foot+0. for l,g in s.leg.items()}
def safe(s,loc,turn,local,feet=None,fp=None,ln=None,legs=None):
    """the pose, but a long neck that would push the head into the floor bends up as far as needed"""
    hd=[l for l in s.L if l.type in('head','jaw','neck') and l.on is not None];nk=[b for l in s.L if l.type=='neck' and getattr(l.on,'type','')!='head' for b in l.bones] or [l.bones[0] for l in s.L if l.type=='head'][:1];loc=A(loc,float)
    for _ in range(4): # legs fold only so far: a body that sinks too deep is held up by them
        O=s.pose(loc,turn,local,feet,fp,ln,legs);e=max([(feet[l][2]+s.lift_(l,(fp or {}).get(l,0.))-O[1][l.bones[g.m].id][2])*(1-float(ease((feet[l][2]-g.foot[2]-.03*s.H)/(.12*s.H)))) for l,g in s.leg.items() if feet and len(l.bones)>g.m and feet[l][2]<g.foot[2]+.15*s.H]+[0.])
        if e<.002*s.H: break
        loc=loc+[0,0,e*1.05]
    if not nk: return O
    pts=[(l.bones[-1],l.P[-1,:3],float(np.max(l.P[-1,3:]))*.9) for l in hd];lim=s.ground+.01*s.H
    def low(lc): R,p=s.pose(loc,turn,lc);return min((p[b.id]+R[b.id]@(e-b.a))[2]-ra-min(0,e[2]-ra-lim) for b,e,ra in pts)
    if not pts or low(local)>=lim: return O
    def up(a):
        c=dict(local)
        for b in nk: c[b]=aa(X,-a/len(nk))@c.get(b,np.eye(3))
        return c
    lo,hi=0.,1.6
    for _ in range(11):
        a=(lo+hi)/2
        if low(up(a))<lim: lo=a
        else: hi=a
    return s.pose(loc,turn,up(hi),feet,fp,ln,legs)
def nod(s,local,neck,head,yaw=0.,tilt=0.):
    """neck and head turn apart from each other: plus is up. The neck may sink while the head stays level"""
    for l in s.L:
        if l.type in('neck','head'):
            a=neck if l.type=='neck' else head;k=len(l.bones)
            for i,b in enumerate(l.bones):
                if l.type=='head' and i: local[b]=np.eye(3);continue # a skull does not bend
                w=1/k if l.type=='neck' else 1.;local[b]=aa(Z,yaw*w*.5)@aa(X,-a*w)@aa(Y,tilt*w*.5)
def bite(s,fps=60):
    """a four-legged hunter: sinks back with the head low, throws itself forward from the hind legs, snaps, shakes, steps back"""
    T=1.7*max(.8,min(1.5,math.sqrt(s.H/.7)));N=int(T*fps)+1;O=[];H=s.H
    for f in range(N):
        t=f/(N-1);local={};feet=still(s);fp={};ln={}
        y=curve(t,[(0,0),(.24,.26),(.29,.27),(.42,-.74),(.50,-.72),(.66,-.60),(.88,-.04),(1,0)]);z=curve(t,[(0,0),(.24,-.20),(.29,-.21),(.37,.02),(.46,-.13),(.66,-.10),(.88,-.02),(1,0)])
        pit=curve(t,[(0,0),(.24,.10),(.30,.05),(.37,-.09),(.47,.10),(.66,.07),(1,0)]);flex=curve(t,[(0,0),(.26,.20),(.39,-.26),(.48,.10),(.7,.06),(1,0)])
        sh=math.sin(2*math.pi*(t-.49)/.085)*curve(t,[(.48,0),(.52,1),(.62,.8),(.70,0)]) # the shake
        neck=curve(t,[(0,0),(.24,-.52),(.30,-.48),(.39,-.34),(.47,-.44),(.66,-.38),(.88,-.05),(1,0)]);hd=curve(t,[(0,0),(.24,.36),(.30,.38),(.38,.26),(.43,-.02),(.52,-.10),(.68,.05),(1,0)])
        op=curve(t,[(0,0),(.14,.10),(.28,.16),(.385,.72),(.425,.70),(.455,.05),(.68,.08),(.80,.02),(1,0)])
        for l,g in s.leg.items():
            r=.0 if l.side>=0 else .025;c=t-r;v=np.linalg.norm(g.ankle) if g.ankle is not None else 0
            if s.pair[l]==0: # front paws leave last, land first, and step back one after the other
                a=curve(c,[(.29,0),(.44,1),(.70+r*3,1),(.80+r*3,.0),(1,0)]);u=curve(c,[(.29,0),(.36,1),(.44,0)]);b=curve(c,[(.70+r*3,0),(.75+r*3,1),(.80+r*3,0)]);feet[l]=feet[l]+[0,-.68*H*a,H*(.30*u+.10*b)];th=1.15*curve(c,[(.27,0),(.335,1),(.40,-.20),(.45,0)])+.7*b;fp[l]=th*1.1
            else:
                pu=curve(c,[(.28,0),(.39,1),(.46,.85),(.60,.35),(.68,0)]);a=curve(c,[(.47,0),(.57,1),(.82+r*3,1),(.92+r*3,0),(1,0)]);u=curve(c,[(.47,0),(.52,1),(.57,0)])+curve(c,[(.82+r*3,0),(.87+r*3,1),(.92+r*3,0)]);feet[l]=feet[l]+[0,-.24*H*a,H*(.05*pu+.09*u)];th=.62*pu+.6*u;fp[l]=th*.9
            ln[l]=th if v else 0.;fp[l]=fp[l] if v else fp[l]*.5
        spine(s,local,pitch=flex,yaw=.16*sh,roll=.10*sh);nod(s,local,neck,hd-.25*pit,yaw=.62*sh,tilt=.35*sh);jaw(s,local,op);soft(s,t,local,.25,1,-.22*curve(t,[(0,0),(.25,1),(.42,-.6),(.7,.2),(1,0)]));wings(s,t,local,.1,1-.55*curve(t,[(.1,0),(.38,1),(.55,.6),(.9,0)]))
        O.append(safe(s,[0,H*y,H*z],aa(X,pit-.4*flex),local,feet,fp,ln))
    return O,dict(name='attack',loop=False,speed=0,seconds=round(T,2))
def snarl(s,fps=60):
    """a threat: body low, head level with the shoulders, teeth bared, two short lunges of the head"""
    T=3.;N=int(T*fps)+1;O=[];H=s.H
    for f in range(N):
        t=f/(N-1);local={};k=curve(t,[(0,0),(.20,1),(.82,1),(1,0)]);g=math.sin(2*math.pi*t*T*9)*.018*k;p=curve(t,[(.30,0),(.355,1),(.45,0),(.56,0),(.615,1),(.73,0)])
        spine(s,local,pitch=.05*k,yaw=.05*math.sin(2*math.pi*t)*k);nod(s,local,-.62*k+.16*p,.44*k+.08*p+g,yaw=.16*math.sin(2*math.pi*(t-.15))*k,tilt=.10*math.sin(2*math.pi*(t-.15))*k);jaw(s,local,.20*k+.34*p+g)
        soft(s,t,local,.08,1,.18*k);[local.__setitem__(l.bones[0],aa(X,.55*k)@local.get(l.bones[0],np.eye(3))) for l in s.L if l.type=='ear'] # ears flat
        wings(s,t,local,.03,1-.3*k);O.append(safe(s,[0,H*(.07*k-.13*p),-H*(.13*k+.01*p)],aa(X,.045*k),local,still(s)))
    return O,dict(name='snarl',loop=False,speed=0,seconds=T)
def howl(s,fps=60):
    """the muzzle goes up slowly until it points at the sky, stays there with a slight tremble and sinks again"""
    T=5.;N=int(T*fps)+1;O=[];H=s.H
    for f in range(N):
        t=f/(N-1);local={};d=curve(t,[(0,0),(.13,1),(.24,0)]);k=curve(t,[(.12,0),(.36,1),(.76,1),(.97,0)]);o=curve(t,[(.24,0),(.33,1),(.52,.75),(.70,.95),(.79,0)]);tr=math.sin(2*math.pi*t*T*5.5)*.010*o
        spine(s,local,pitch=-.03*k);nod(s,local,.52*k-.34*d+.03*math.sin(2*math.pi*(t-.4)*2)*k,.52*k-.12*d+tr,yaw=.10*math.sin(2*math.pi*(t-.36))*k);jaw(s,local,.34*o+tr);soft(s,t,local,.12,1,-.10*k)
        [local.__setitem__(l.bones[0],aa(X,.45*k)@local.get(l.bones[0],np.eye(3))) for l in s.L if l.type=='ear'];wings(s,t,local,.03,1);O.append(safe(s,[0,.03*H*k,-.075*H*k-.02*H*d],aa(X,-.05*k),local,still(s)))
    return O,dict(name='howl',loop=False,speed=0,seconds=T)
# ---- actions: one description per frame, one engine for every body
def act(s,name,T,fn,fps=60,loop=False):
    """fn(t) tells what the body does. Lengths in leg heights, angles in radians. hy, hz: hips forward (-) and up (+); pit: hips turn nose down (+); flex, yaw, roll: chest against the hips;
    neck, head: up (+); nyaw, tilt, jaw; legs: {leg: (place of the foot on the floor, share of free, place under the shoulder in the turned body, tilt of the foot)}"""
    N=int(round(T*fps))+(0 if loop else 1);O=[];H=s.H;hind=[l for l in s.legs if s.pair[l]==s.pairs-1] or s.legs;c0=np.mean([l.P[0,:3] for l in hind],0)
    for f in range(N):
        t=f/(N if loop else N-1);k=dict(hx=0,hy=0,hz=0,pit=0,hyaw=0,hroll=0,flex=0,yaw=0,roll=0,neck=0,head=0,nyaw=0,tilt=0,jaw=0,soft=.4,tail=0,ears=0,fold=1,flap=.04,arms=None,legs={},twist=0);k.update(fn(t));local={}
        hip=aa(Z,k['hyaw'])@aa(X,k['pit'])@aa(Y,k['hroll'])
        if s.front: turn=hip;spine(s,local,pitch=k['flex'],yaw=k['yaw'],roll=k['roll'])
        else: turn=aa(Z,k['hyaw']+k['yaw'])@aa(X,k['pit']+k['flex'])@aa(Y,k['hroll']+k['roll']);spine(s,local,pitch=-k['flex'],yaw=-k['yaw'],roll=-k['roll'])
        nod(s,local,k['neck'],k['head'],yaw=k['nyaw'],tilt=k['tilt'])
        if k['arms']: arms(s,local,k['arms'])
        else: arms(s,local,lambda l,q:(.03,.2,.06))
        jaw(s,local,k['jaw']);soft(s,t,local,k['soft'],1,k['tail']);wings(s,t,local,k['flap'],k['fold'])
        if k['ears']:
            for l in s.L:
                if l.type=='ear': local[l.bones[0]]=aa(X,k['ears'])@local.get(l.bones[0],np.eye(3))
        R,p=s.pose([0,0,0],turn,local);now=np.mean([p[l.bones[0].id] for l in hind],0);loc=c0+A([k['hx'],k['hy'],k['hz']])*H-now;feet={};fp={};ln={}
        for l,g in s.leg.items():
            fl,free,vec,th=k['legs'].get(l,((0,0,0),0,None,0));P=g.foot+A(fl)*H
            if free>0:
                b=l.bones[0];Rp=R[b.parent.id] if b.parent.parent is not None else turn;h_=p[b.id]+loc;P=P*(1-free)+free*(h_+Rp@(A(vec)*[l.side or 1,1,1]*H))
                an=aa(X,th)@g.ankle if g.ankle is not None else A([0,0,0.]);v_=P-an-h_;q_=np.linalg.norm(v_)/((g.up.reach if g.ankle is not None else g.reach)*.965)
                if q_>1: k_=min(1.,free*4);P=P*(1-k_)+k_*(h_+an+v_/q_) # a foot in the air goes only as far as the leg reaches
            P[2]=max(P[2],g.foot[2]);feet[l]=P;ln[l]=th if g.ankle is not None else 0.;fp[l]=th*(1. if g.ankle is not None else .5)
        O.append(safe(s,loc,turn,local,feet,fp,ln))
    return O,dict(name=name,loop=loop,speed=0,seconds=round(T,2))
def bump(t,a,b): return math.sin(math.pi*np.clip((t-a)/(b-a),0,1))**2
def go_(t,a,b): return float(ease((t-a)/(b-a)))
def big(s,lo=.85,hi=1.55): return max(lo,min(hi,math.sqrt(s.H/.7))) # large animals move slower
def rear(s,fps=60,name='attack'):
    """horse: sinks on its hind legs, goes up, strikes out with the front hooves one after the other, comes down heavily"""
    T=2.5*big(s,.9,1.35);F=[l for l in s.legs if s.pair[l]==0]
    def fn(t):
        up=curve(t,[(0,0),(.14,-.10),(.36,1),(.56,.97),(.72,.05),(.78,-.08),(.90,0),(1,0)]);pre=curve(t,[(0,0),(.15,1),(.32,.55),(.58,.6),(.74,.5),(.80,.7),(1,0)]);L={}
        for l in s.legs:
            if l in F:
                r=0 if l.side>=0 else .075;fr=go_(t,.17+r*.25,.29+r*.25)*(1-go_(t,.64+r*.3,.715+r*.3));st=curve(t,[(.34+r,0),(.40+r,-.25),(.45+r,1),(.51+r*.8,0),(.55+r*.5,-.1),(.595+r*.4,.55),(.64+r*.3,0)])
                L[l]=((0,0,0),fr,(.03,-.20-.42*st,-.52+.18*st),1.5*bump(t,.16,.36)+(1.15-1.5*st)*fr*(1-bump(t,.62,.74)))
            else: L[l]=((0,-.10*go_(t,.08,.14)*(1-go_(t,.86,.94)),.07*bump(t,.08,.14)+.06*bump(t,.86,.94)),0,None,.30*max(0,up)*bump(t,.2,.7))
        return dict(hy=.10*pre-.02,hz=-.17*pre+.02*max(0,up),pit=-.88*up,flex=-.10*up,neck=.10*up-.25*bump(t,.02,.24)-.30*bump(t,.68,.92),head=-.50*max(0,up)+.12*bump(t,.40,.60),nyaw=.10*math.sin(6*math.pi*t)*max(0,up),jaw=.20*bump(t,.30,.62),ears=.9*curve(t,[(0,0),(.12,1),(.7,1),(1,0)]),tail=-.25*up,legs=L,soft=.5,fold=1-.8*max(0,up),flap=.4*max(0,up))
    return act(s,name,T,fn,fps)
def kick(s,fps=60,name='kick'):
    """horse, donkey, zebra: looks back, leans on the front legs, the hind end comes up and both hooves shoot out"""
    T=1.7*big(s,.9,1.3);F=[l for l in s.legs if s.pair[l]==0]
    def fn(t):
        up=curve(t,[(0,0),(.20,-.18),(.36,.85),(.44,1),(.54,.55),(.66,-.12),(.80,0),(1,0)]);L={}
        for l in s.legs:
            if l in F: L[l]=((0,0,0),0,None,0)
            else:
                r=0 if l.side>=0 else .012;fr=go_(t,.25+r,.31+r)*(1-go_(t,.56+r,.655+r));st=curve(t,[(.31+r,-.15),(.375+r,-.05),(.435+r,1),(.465+r,.95),(.54+r,.05),(.6,0)])
                L[l]=((0,0,0),fr,(.03,.12+.72*st,-.60+.42*st),(1.0*(1-st)+1.7*st)*fr+.5*bump(t,.22,.32))
        return dict(hy=-.10*max(0,up)+.03*bump(t,.02,.26),hz=.30*up-.05*bump(t,.6,.8),pit=.42*up,flex=.12*up-.10*bump(t,.36,.52),neck=-.42*max(0,up)+.10*bump(t,0,.24),head=.20*max(0,up),nyaw=.35*bump(t,.02,.36),ears=1.1*curve(t,[(0,0),(.12,1),(.7,1),(1,0)]),tail=.5*max(0,up),legs=L)
    return act(s,name,T,fn,fps)
def steps_back(t,l,a,b,far,s):
    """a leg that stands `far` forward and goes home in one step, the four one after the other"""
    i=s.legs.index(l);n=len(s.legs);w=(b-a)*.42;q=a+(b-a-w)*(((i*2+i//2)%n)/max(1,n-1));return far*(1-go_(t,q,q+w)),bump(t,q,q+w)
def pounce(s,fps=60,name='attack'):
    """cat: flat on the floor, the hind end treads from side to side, a flat leap with the front paws out, both paws land on the prey, a bite, back"""
    T=2.7*big(s,.85,1.3);F=[l for l in s.legs if s.pair[l]==0];D=1.35
    def fn(t):
        cr=curve(t,[(0,0),(.16,1),(.335,1),(.40,0),(1,0)]);w=math.sin(2*math.pi*(t-.17)/.055)*bump(t,.16,.335);fly=curve(t,[(.335,0),(.40,.40),(.475,1),(1,1)]);home=go_(t,.72,.97);hy=.12*cr-D*fly*(1-home);L={};air=bump(t,.36,.53);land=bump(t,.46,.66)
        for l in s.legs:
            if l in F:
                back,u=steps_back(t,l,.72,.97,D+.18,s);r=0 if l.side>=0 else .012;fr=go_(t,.335+r,.375+r)*(1-go_(t,.44+r,.48+r));pl=back if t>.44 else 0
                L[l]=((0,-pl,.08*u),fr,(.10*bump(t,.36,.47),-.62,-.38),1.0*bump(t,.325,.40)-.75*bump(t,.385,.485)+.55*u)
            else:
                back,u=steps_back(t,l,.72,.97,D-.05,s);fr=go_(t,.40,.43)*(1-go_(t,.52,.56));pl=back if t>.48 else 0;L[l]=((0,-pl,.03*max(0,w*(l.side or 1))*cr+.08*u),fr,(0,.40-.62*go_(t,.43,.54),-.62),.75*bump(t,.34,.52)+.5*u)
        return dict(hy=hy,hx=.035*w,hz=-.30*cr+.20*air-.16*land*(1-home),pit=-.02*cr-.24*bump(t,.335,.445)+.20*bump(t,.43,.56)+.12*land,flex=.12*cr-.20*bump(t,.345,.455)+.36*bump(t,.44,.58),hyaw=.05*w,hroll=.05*w,neck=-.30*cr-.10*air-.42*bump(t,.46,.76),head=.34*cr+.05*air+.05*land,nyaw=.45*math.sin(2*math.pi*(t-.56)/.075)*bump(t,.55,.68),jaw=.10*cr+.75*curve(t,[(.36,0),(.44,1),(.50,.9),(.525,.08),(.66,.12),(.72,0)]),ears=.8*curve(t,[(.05,0),(.2,.3),(.38,1),(.7,.8),(.9,0)]),tail=-.10*cr,soft=.35+.9*cr,legs=L,fold=1-.7*air,flap=.3*air)
    return act(s,name,T,fn,fps)
def swipe(s,fps=60,name='attack'):
    """bear: comes up on its hind legs, one wide blow with the right paw, one with the left, drops on all fours"""
    T=2.7*big(s,.9,1.3);F=[l for l in s.legs if s.pair[l]==0]
    def fn(t):
        up=curve(t,[(0,0),(.10,-.12),(.27,1),(.60,.92),(.74,0),(.80,-.10),(1,0)]);L={};sw={}
        for q,a in((-1,.27),(1,.44)): sw[q]=(curve(t,[(a-.10,0),(a+.02,-1),(a+.085,1),(a+.16,.75),(a+.24,0)]),bump(t,a-.08,a+.22)) # out and back, then across the front
        yaw=.42*(sw[-1][0]*sw[-1][1]-sw[1][0]*sw[1][1])
        for l in s.legs:
            if l in F:
                q=1 if l.side>=0 else -1;x,k=sw[q];r=0 if q<0 else .02;fr=go_(t,.12+r,.20+r)*(1-go_(t,.655+r,.735+r))
                L[l]=((0,0,0),fr,(.14+k*(.12-.42*x),-.30-.48*k*(1-.55*x*x)-.10*k,-.52+k*(.46-.24*(x+1)*.5)),1.2*bump(t,.10,.28)+fr*(.45-.9*k*x))
            else: L[l]=((.05*(l.side or 1)*bump(t,.1,.9),0,0),0,None,.12*max(0,up))
        return dict(hy=.10*max(0,up)-.10*bump(t,.26,.70),hz=-.13*max(0,up)-.10*bump(t,.70,.90)+.03*up,pit=-.78*up,flex=-.10*up,yaw=yaw,roll=-.35*yaw,hyaw=.35*yaw,neck=-.02*up-.20*bump(t,.70,.95),head=-.42*max(0,up),nyaw=-.45*yaw,tilt=.10*yaw,jaw=.10*max(0,up)+.45*(sw[-1][1]*max(0,sw[-1][0])+sw[1][1]*max(0,sw[1][0])),ears=.8*max(0,up),legs=L)
    return act(s,name,T,fn,fps)
def gore(s,fps=60,name='attack'):
    """bull, rhino, elephant, boar: head down, a push with the whole body, the head is thrown up"""
    T=2.0*big(s,.9,1.5);D=.55
    def fn(t):
        lo=curve(t,[(0,0),(.26,1),(.42,1),(.50,-.75),(.58,-.6),(.78,0),(1,0)]);y=curve(t,[(0,0),(.25,.16),(.31,.17),(.44,-D),(.62,-D*.95),(.93,0),(1,0)]);L={}
        for l in s.legs:
            fr=s.pair[l]==0;r=(0 if l.side>=0 else .055)+(0 if fr else .05);back,u=steps_back(t,l,.62,.95,1,s);g=go_(t,.28+r,.37+r);L[l]=((0,-D*g*back,.13*bump(t,.28+r,.37+r)+.08*u),0,None,.7*bump(t,.27+r,.35+r)+.5*u)
        paw=[l for l in s.legs if s.pair[l]==0 and l.side<0]
        if paw and t<.28: z=bump(t,.05,.16)+bump(t,.14,.25);L[paw[0]]=((0,.16*math.sin(4*math.pi*(t-.05)/.20)*bump(t,.05,.25),.07*z),0,None,.5*z) # scrapes the floor
        return dict(hy=y,hz=-.07*max(0,lo)-.03*bump(t,.4,.6),pit=.07*max(0,lo)-.10*bump(t,.43,.60),flex=.08*lo,neck=-.50*max(0,lo)-.42*min(0,lo)*1.0,head=-.35*max(0,lo)-.40*min(0,lo),tilt=.45*bump(t,.42,.62),nyaw=.22*bump(t,.44,.64),jaw=.12*bump(t,.4,.6),ears=.6*max(0,lo),tail=-.35*bump(t,.2,.6),legs=L)
    return act(s,name,T,fn,fps)
def lash(s,fps=60,name='attack'):
    """crocodile, lizard: the body bends away like a bow, the open jaws whip to the other side, a hard shake"""
    T=1.7*big(s,.8,1.4)
    def fn(t):
        b=curve(t,[(0,0),(.28,1),(.36,1),(.45,-1),(.52,-.75),(.80,-.10),(1,0)]);sh=math.sin(2*math.pi*(t-.52)/.10)*bump(t,.50,.74);y=curve(t,[(0,0),(.30,.14),(.36,.14),(.45,-.30),(.66,-.26),(.90,0),(1,0)])
        return dict(hy=y,hz=-.16*bump(t,.02,.86),pit=-.03,yaw=.42*b,hyaw=-.16*b,neck=-.10*bump(t,.0,.6)+.05,head=.24*bump(t,.24,.48),nyaw=.55*b+.40*sh,tilt=.30*sh,jaw=curve(t,[(0,0),(.22,.18),(.36,.62),(.425,.85),(.465,.04),(.74,.08),(1,0)]),soft=.6)
    return act(s,name,T,fn,fps)
def smash(s,fps=60,name='attack'):
    """ogre, troll, golem: both fists go up over the head, a step forward, the whole body comes down with them, a heavy stop, slowly up again"""
    T=2.3*big(s,.85,1.35);st=[l for l in s.legs if l.side>=0]
    def fn(t):
        up=curve(t,[(0,0),(.07,-.10),(.33,1),(.40,1.04),(.485,-.25),(.62,-.22),(.86,0),(1,0)]);dn=curve(t,[(.39,0),(.485,1),(.52,1.06),(.62,1),(.88,0),(1,0)]);go=go_(t,.36,.47)*(1-go_(t,.80,.92));L={}
        for l in s.legs: L[l]=((0,-.42*go,.12*bump(t,.36,.47)+.07*bump(t,.80,.92)),0,None,.0) if l in st else ((0,0,0),0,None,.0)
        def arm(l,q): r=.0 if q>=0 else .012;return (-2.55*curve(t-r,[(0,0),(.33,1),(.41,1.03),(.485,.47),(.62,.42),(.90,0),(1,0)]),.25+1.05*bump(t,.10,.46)+.12*dn,.10+.16*max(0,up)-.10*dn)
        return dict(hy=.08*max(0,up)-.26*go,hz=-.05*bump(t,0,.2)+.0*up-.24*dn-.02*go,pit=-.05*max(0,up)+.26*dn,flex=-.24*max(0,up)+.60*dn,neck=0,head=.10*max(0,up)+.42*dn,jaw=.55*curve(t,[(.30,0),(.42,1),(.52,.8),(.66,0)]),ears=.3*dn,arms=arm,legs=L,soft=.5)
    return act(s,name,T,fn,fps)
def swing(s,fps=60,name='attack'):
    """people, goblins, imps: the right hand winds up behind the shoulder, the hips turn first, the blow goes across, the arm runs out"""
    T=1.35*big(s,.8,1.4);st=[l for l in s.legs if l.side>=0]
    def fn(t):
        w=curve(t,[(0,0),(.27,-1),(.34,-1.03),(.46,1),(.56,1.08),(.70,.8),(1,0)]);h=curve(t,[(0,0),(.27,-1),(.31,-1),(.42,1),(.62,.9),(1,0)]);go=go_(t,.27,.40)*(1-go_(t,.76,.92));L={};k=bump(t,.0,1)**.3
        for l in s.legs: L[l]=((0,-.40*go,.10*bump(t,.27,.40)+.06*bump(t,.76,.92)),0,None,0) if l in st else ((0,0,0),0,None,.35*bump(t,.36,.9))
        def arm(l,q):
            if q<0: return curve(t,[(0,0),(.27,.75),(.34,.70),(.43,-1.35),(.52,-1.55),(.72,-.9),(1,0)]),curve(t,[(0,.2),(.27,1.75),(.35,1.7),(.44,.25),(.56,.45),(.76,.6),(1,.2)]),curve(t,[(0,.06),(.27,.65),(.38,.60),(.46,.05),(.56,-.30),(1,.06)])
            return curve(t,[(0,0),(.27,-.95),(.34,-.9),(.46,.35),(.70,.2),(1,0)]),curve(t,[(0,.2),(.27,.9),(.46,1.2),(1,.2)]),.10
        return dict(hy=.08*bump(t,.0,.36)-.24*go,hz=-.06*bump(t,.0,.40)-.09*go,hyaw=.26*h,yaw=.42*w,roll=.06*w,pit=.04*go,flex=.20*go-.06*bump(t,0,.36),nyaw=-.55*w-.2*h,head=.05*go,jaw=.35*bump(t,.34,.62),arms=arm,legs=L)
    return act(s,name,T,fn,fps)
def rearup(s,fps=60,name='attack'):
    """spider and other bodies with many legs: a threat with the front legs in the air, a strike of a quarter of a second, the prey is pulled to the fangs"""
    T=1.9*big(s,.8,1.35);n=s.pairs;F=[l for l in s.legs if s.pair[l]==0];M=[l for l in s.legs if s.pair[l]==1] if n>=4 else [];hs=s.H
    def fn(t):
        up=curve(t,[(0,0),(.06,-.08),(.24,1),(.40,.96),(.47,-.25),(.60,-.15),(.80,0),(1,0)]);L={};y=curve(t,[(0,0),(.26,.14),(.40,.17),(.47,-.30),(.60,-.26),(.88,0),(1,0)])
        for l in s.legs:
            if l in F or l in M:
                m=.55 if l in M else 1.;r=(0 if l.side>=0 else .012)+(.015 if l in M else 0);a=curve(t-r,[(.02,0),(.20,1),(.40,1),(.475,0),(1,0)]);g=curve(t-r,[(.40,0),(.475,1),(.58,.25),(.72,.1),(.90,0),(1,0)]);tr=.05*math.sin(2*math.pi*t*T*5)*a
                hp=l.P[0,:3];rch=(l.d.get('_',0) or 1);out=s.leg[l].foot-hp;L[l]=((( -.10*a*m-.16*g)*np.sign(out[0] or 1),(-.18*a-.34*g)*m,(1.20*a*m+tr*m+.10*bump(t,.62,.9))),0,None,0)
            else: L[l]=((0,0,0),0,None,0)
        return dict(hy=y,hz=-.10*max(0,up)-.10*bump(t,.42,.70),pit=-.30*up,head=0,jaw=curve(t,[(0,0),(.22,.7),(.42,1),(.49,.1),(.60,.45),(.68,.1),(1,0)]),soft=.5,legs=L)
    return act(s,name,T,fn,fps)
ATTACKS=dict(bite=lambda s,n,f=60:bite(s,f),rear=lambda s,n:rear(s,name=n),kick=lambda s,n:kick(s,name=n),pounce=lambda s,n:pounce(s,name=n),swipe=lambda s,n:swipe(s,name=n),gore=lambda s,n:gore(s,name=n),lash=lambda s,n:lash(s,name=n),smash=lambda s,n:smash(s,name=n),swing=lambda s,n:swing(s,name=n),strike=lambda s,n:(rearup(s,name=n) if s.legs else strike(s)))
BY_STYLE=dict(cat='pounce',stalk='pounce',bear='swipe',horse='rear',heavy='gore',sprawl='lash',brute='smash',tank='strike')
def attack_kinds(s):
    k=kind_(s);d=s.L[0].d.get('attack')
    v=[x for x in str(d).split() if x in ATTACKS] if d else [];ok={'four':('bite','rear','kick','pounce','swipe','gore','lash'),'two':('smash','swing'),'many':('strike',),'none':('strike',)}[k];v=[x for x in v if x in ok]
    if v: return v
    a=BY_STYLE.get(style(s)[1]['style']) if k!='none' else 'strike'
    if a=='gore' and sum(l.len for l in s.L if l.type=='neck')>.6*s.H and any(l.type=='jaw' for l in s.L): a='bite' # a long neck strikes, it does not ram
    if a in ok: return [a]+(['kick'] if a=='rear' else [])
    if k=='two': return ['swing'] if any(l.type=='arm' for l in s.L) else ['smash']
    if k=='four': return ['bite'] if any(l.type=='jaw' for l in s.L) else ['gore']
    return ['strike']
def roar(s,fps=60):
    """a deep breath with the head drawn back, the head is thrown forward with the mouth open, the whole body behind it; it swells a second time and dies away"""
    T=3.1*big(s,.85,1.25);up=s.upright;two_=s.pairs==1
    def fn(t):
        i=curve(t,[(0,0),(.20,1),(.25,1),(.325,0),(1,0)]);k=curve(t,[(.24,0),(.34,1.06),(.42,1),(.60,.92),(.70,1.04),(.82,.8),(.95,0),(1,0)]);o=curve(t,[(0,0),(.12,.10),(.22,.16),(.32,1),(.55,.82),(.66,1),(.80,.55),(.90,.04),(1,0)]);q=t*T;tr=(math.sin(2*math.pi*q*11)*.6+math.sin(2*math.pi*q*17+1)*.4)*.020*max(0,k)*o;sw=math.sin(2*math.pi*(t-.34)/.62)*max(0,k)*(1-go_(t,.80,.95))
        arm=lambda l,q_:(.10*i+.38*k,.35*i+.95*k,.06+.10*i+.72*k)
        if up: b=dict(hz=-.03*i-.09*k,hy=.05*i-.06*k,flex=-.20*i+.12*k,pit=.03*k,head=.28*i+.10*k+tr,neck=.12*i-.15*k,nyaw=.24*sw)
        else: b=dict(hz=.02*i-.05*k,hy=.08*i-.11*k,pit=-.04*i+.02*k,flex=-.10*i+.05*k,neck=.30*i-.12*k,head=-.22*i+.30*k+tr,nyaw=.24*sw)
        return dict(b,yaw=.05*sw,jaw=.70*o+tr*2,ears=.8*max(0,k),tail=-.12*i+.10*k,soft=.35,arms=arm,fold=1-.85*max(0,k),flap=.06*max(0,k))
    return act(s,'roar',T,fn,fps)
def idle(s,fps=60):
    """breathing, weight goes from one side to the other, the head looks around in two short turns and rests in between, tail and ears live"""
    T=6.;up=s.upright;bug=s.pairs>=3
    def fn(t):
        b=math.sin(6*math.pi*t);w=curve(t,[(0,-1),(.10,-1),(.24,1),(.60,1),(.76,-1),(1,-1)]);lk=curve(t,[(0,0),(.16,0),(.215,1),(.40,1),(.455,-.25),(.52,-.3),(.62,-.95),(.80,-.9),(.875,0),(1,0)]);tl=curve(t,[(0,0),(.17,0),(.23,1),(.39,.9),(.46,0),(1,0)])
        q=.35 if bug else 1;return dict(hx=.018*w*q,hz=-.010*(1+b)-(.008 if not bug else .004)*(1-w*w),hroll=.012*w*q,roll=-.014*w*q,yaw=.03*lk*q,flex=(.012 if not up else -.014)*b,neck=.018*b,head=-.012*b+.03*tl,nyaw=.30*lk*q,tilt=.07*tl*q,jaw=.012+.012*b,soft=.75,arms=lambda l,q_:(.03+.02*b-.015*w*q_,.20+.03*b,.06+.012*b),fold=1,flap=.025)
    return act(s,'idle',T,fn,fps,loop=True)
def fly(s,fps=60):
    T=max(.5,1.0*math.sqrt(s.size/3));N=int(T*fps);O=[]
    for f in range(N):
        t=f/N;local={};spine(s,local,pitch=.05*math.sin(2*math.pi*t));soft(s,t,local,.8);wings(s,t,local,.95,0);feet={}
        for l,g in s.leg.items(): # legs trail behind, drawn up under the belly
            pr=np.eye(3);W_=[[.10,.80,-.38],[.05,.86,-.30],[.02,.98,-.12],[0,.9,-.4],[0,.8,-.5]]
            for i,b in enumerate(l.bones):
                w=nrm(A(W_[min(i,4)])*[l.side or 1,1,1]+[0,0,.05*math.sin(2*math.pi*(t-.2))]);F=slerp(np.eye(3),between(nrm(b.b-b.a),w),.8);local[b]=pr.T@F;pr=F
        arms(s,local,lambda l,q:(-.5,.6,.1));O.append(s.pose([0,0,s.H*.9-.09*s.size*.5*math.sin(2*math.pi*(t-.02))],aa(X,.06*math.sin(2*math.pi*(t+.2))),local))
    return O,dict(name='fly',loop=True,speed=round(s.size*2.2/T,1),seconds=round(T,2))
def follow(s,F,loop,fps=60):
    """tails and ears are springs: they lag behind the body, swing past and settle"""
    n=len(F);sub_=3;dt=1/fps/sub_
    for l in s.L:
        if l.type not in('tail','ear','hang','tentacle','feeler') or (l.d.get('spring')==0 and l.type!='tail') or (not s.legs and l in s.line.limbs): continue
        size=max(l.len,.02);hz={'tail':1.9,'ear':8.5,'hang':2.2,'tentacle':1.6,'feeler':4.}[l.type]*float(l.d.get('spring',1))/(math.sqrt(size/.5) if l.type!='ear' else 1)*(3. if heavy_end(l) else 1);st=None;rounds=4 if loop else 1;zt=.62 if l.type!='ear' else .95
        for turn in range(rounds):
            for f in range(n):
                R,p=F[f];j=p[l.bones[0].id].copy();D=np.eye(3);new=[]
                if st is None: st=[]
                for i,b in enumerate(l.bones):
                    v=b.b-b.a;L=np.linalg.norm(v);aim=j+D@(R[b.id]@v);w=2*math.pi*hz*(1.25-.4*i/len(l.bones))
                    if len(st)<=i: st.append([aim.copy(),np.zeros(3),j.copy()])
                    x,q,j0=st[i]
                    if l.type=='ear': x=x+(j-j0)*.88 # an ear turns with the head and only trails a little in the wind
                    jn=j.copy()
                    m_=max(sub_,int(math.ceil(w/fps/.12)));dt=1/fps/m_
                    for _ in range(m_): q=q+((aim-x)*w*w-q*2*zt*w)*dt;x=x+q*dt
                    d=x-j;d=d/max(np.linalg.norm(d),1e-9);t0=nrm(D@(R[b.id]@v));c=float(np.clip(d@t0,-1,1));mx=.55 if l.type!='ear' else .40
                    an=math.acos(c)
                    if an>1e-4: d=slerp(np.eye(3),between(t0,d),mx*math.tanh(an/mx)/an)@t0 # it cannot bend further and further: a soft end, no stop
                    x2=j+d*L;ra=float(np.max(l.P[min(i+1,len(l.P)-1),3:]))*.9;zf=min(b.b[2],s.ground+ra)
                    if x2[2]<zf and l.type!='ear' and j[2]>zf-L*.95: # it lies on the floor, not in it
                        h=nrm(np.append(d[:2]+(R[l.bones[0].parent.id]@A([0,.25,0]))[:2],0.))[:2];dz=min(zf-j[2],L*.98);x2=j+A([*(h*math.sqrt(max(L*L-dz*dz,1e-9))),dz]);d=(x2-j)/L;q=q*[1,1,.0]
                    st[i]=[x2,q,jn];D=between(t0,d)@D;new.append((b,D@R[b.id],j.copy()));j=x2
                if turn==rounds-1:
                    for b,r_,j_ in new: R[b.id]=r_;p[b.id]=j_
# ---- bodies without legs
NOLEGS=""" The body is laid along a line in space, from the nose to the tip of the tail: every place has a heading (left, right) and a pitch (up, down).
Where the body goes is not drawn by hand: the parts that hold the ground decide it, so nothing slides.
Snake: every piece follows the piece in front of it, along one track (Hirose's serpenoid line; Hu et al. 2009, PNAS 106:10081).
Sidewinder: two waves, sideways and up-down, a quarter of a turn apart, run to the tail; the pieces that touch the sand lie still, about two at a time, in lines 33 degrees off the way it goes (Marvi et al. 2014, Science 346:224).
Eel: a little more than one wave on the body, growing towards the tail, running faster than the animal swims (Tytell & Lauder 2004, J Exp Biol 207:1825).
Inchworm: front feet hold, the back end is brought up and the body stands in a loop; then the back end holds and the front reaches out."""
PI2=2*math.pi
def glide_(x): x=np.clip(x,0,1);return x*x*x*(10-15*x+6*x*x)
class Line:
    """the bones from the nose to the tip of the tail"""
    def __init__(s,r):
        s.r=r;g=[];by=lambda *t:[l for l in r.L if l.type in t]
        sp=r.spine;hd=[l for l in by('head')][:1];nk=[l for l in by('neck') if hd and hd[0].on is l][:1] or by('neck')[:1];tl=sorted([l for l in by('tail') if l.on is sp],key=lambda l:-l.len)[:1]
        for l in hd+nk: g+=[(l,b,-1) for b in reversed(l.bones)]
        g+=[(sp,b,1) for b in sp.bones] if r.front==0 else [(sp,b,-1) for b in reversed(sp.bones)]
        for l in tl: g+=[(l,b,1) for b in l.bones]
        s.g=g;s.limbs=[*hd,*nk,sp,*tl];s.head=hd[0] if hd else None;V=np.array([(b.b-b.a)*q for l,b,q in g]);n=np.linalg.norm(V,axis=1);s.n=len(g);s.len=n;s.s1=np.cumsum(n);s.s0=s.s1-n;s.L=s.s1[-1];s.mid=(s.s0+s.s1)/2
        V=V/n[:,None]
        if s.head: # a skull does not bend
            k=len(s.head.bones);v=nrm((V[:k]*n[:k,None]).sum(0));V[:k]=v
        s.th0=np.unwrap(np.arctan2(V[:,0],V[:,1]));s.ph0=np.arcsin(np.clip(V[:,2],-1,1));s.skull=len(s.head.bones) if s.head else 0
        s.rad=np.array([np.interp((l.jarc[b.i]+l.jarc[b.i+1])/2,l.arc,l.C[:,4]) for l,b,q in g]);s.z0=np.array([(b.a[2]+b.b[2])/2 for l,b,q in g])-r.ground
        g_=np.convolve(np.pad(s.rad,2,mode='edge'),np.ones(5)/5,'valid');s.slim=np.arctan(np.gradient(g_,s.mid));down=s.z0<s.rad*1.6+.012*s.L;s.first=next((i for i in range(s.n) if down[i:i+3].all()),0) # the front may be carried off the ground
        s.up=s.s0[s.first];s.F0=[s.frame(a,b) for a,b in zip(s.th0,s.ph0)];s.ids=[b.id for l,b,q in g]
    @staticmethod
    def frame(th,ph,ro=0.):
        c,z=math.cos(th),math.sin(th);d=np.array([z*math.cos(ph),c*math.cos(ph),math.sin(ph)]);x=np.array([c,-z,0.]);u=np.cross(x,d)
        if ro: x,u=x*math.cos(ro)+u*math.sin(ro),u*math.cos(ro)-x*math.sin(ro)
        return np.stack([d,x,u],1)
    def turns(s,f):
        """f(s) -> heading, pitch, roll for places along the body (arrays). Returns a rotation for every bone"""
        q=np.stack([s.s0+(s.s1-s.s0)*k for k in(.1,.37,.63,.9)]);sh=q.shape;th,ph,ro=[np.broadcast_to(x,q.size).reshape(sh) for x in f(q.ravel())]
        d=np.stack([np.sin(th)*np.cos(ph),np.cos(th)*np.cos(ph),np.sin(ph)],-1);d=nrm(d.mean(0));T=th.mean(0);hor=np.cos(ph).mean(0);p=np.arctan2(d[:,2],np.hypot(d[:,0],d[:,1])*np.where(hor<0,-1,1));k=s.skull
        if k: T=T.copy();p=p.copy();w=s.len[:k]/s.len[:k].sum();T[:k]=(T[:k]*w).sum();p[:k]=(p[:k]*w).sum()
        return [s.frame(a,b,c)@F.T for a,b,c,F in zip(T,p,ro.mean(0),s.F0)]
    def legs(s,R):
        O={l:[None]*len(l.bones) for l in s.limbs}
        for (l,b,q),M in zip(s.g,R): O[l][b.i]=M
        return O
    def middles(s,R,p): return np.array([p[b.id]+R[b.id]@((b.b-b.a)*.5) for l,b,q in s.g])
def lay(s,T,fps,shape,mode,loop=True,extra=None,height=None,speed=None,turn=0.):
    """shape(t) -> f(s). mode(t,M,D) -> weights for: 'still' (n), 'glide' (n): parts that hold the ground, or parts that may only slide along themselves"""
    ln=s.line;N=int(round(T*fps));m=N if loop else N+1;Q=[];Rs=[];Lc=[]
    for f in range(m):
        t=f/N;R=ln.turns(shape(t));lg=ln.legs(R);lc={}
        if extra: extra(t,lc)
        r,p=s.pose([0,0,0],np.eye(3),lc,legs=lg);Q.append(ln.middles(r,p));Rs.append(lg);Lc.append(lc)
    Q=np.array(Q);loc=np.zeros((m+1,3));dirs=np.array([[(M@F)[:,0] for M,F in zip([Rs[f][l][b.i] for l,b,q in ln.g],ln.F0)] for f in range(m)]);step=[]
    for f in range(m if loop else m-1):
        a,b=f,(f+1)%m;dq=(Q[b]-Q[a])[:,:2];w,kind=mode((f+.5)/N)
        if kind=='still': d=-(dq*w[:,None]).sum(0)/w.sum()
        elif kind=='none': d=np.zeros(2)
        else: # may slide along itself, not sideways
            tt=nrm((dirs[a]+dirs[b])[:,:2]);nn=np.stack([-tt[:,1],tt[:,0]],1);A_=(w[:,None,None]*nn[:,:,None]*nn[:,None,:]).sum(0);c=-(w*(nn*dq).sum(1))[:,None]*nn;d=np.linalg.solve(A_+np.eye(2)*1e-6*w.sum(),c.sum(0))
        step.append(d);loc[f+1,:2]=loc[f,:2]+d
    D=loc[m,:2].copy() if loop else np.zeros(2)
    if speed is not None: D=np.array([0,-speed*T]);loc[:]=0
    for f in range(m+1): loc[f,:2]-=D*f/N if speed is None else 0
    return Q,Rs,Lc,loc[:m],D,N
def settle(s,Q,Rs,Lc,loc,hold=None,z=None,sway=None):
    """heights and the middle, then the frames"""
    m=len(Q);O=[];c=Q[:,:,:2]+loc[:,None,:2];rest=np.array([(b.a+b.b)/2 for l,b,q in s.line.g]);w=s.line.len/s.line.L
    if sway=='centre': loc[:,:2]=-((Q[:,:,:2]*w[None,:,None]).sum(1))+(rest[:,:2]*w[:,None]).sum(0)*[0,1]
    elif hold is None: loc[:,:2]+=(rest[:,:2]*w[:,None]).sum(0)*[0,1]-(c*w[None,:,None]).sum(1).mean(0)
    loc[:,2]=z
    for f in range(m): O.append(s.pose(loc[f],np.eye(3),Lc[f],legs=Rs[f]))
    return O
def crawl(s,kind,fps=60):
    _,mo=style(s);st=mo['style'];fast=kind=='run';ln=s.line;L=ln.L;sz=math.sqrt(max(L,.05)/5);sp=mo.get('speed',1);fx=mo.get('flex',1)*mo.get('stride',1);li=mo.get('lift',1);up=ln.up;fat=np.percentile(ln.rad,85);rest=lambda q,k=1.:np.interp(q,ln.mid,ln.ph0)*k;slim=lambda q:np.interp(q,ln.mid,ln.slim)
    if st in('sidewind','slither') and up<.12*L and not ln.skull: up=.0
    front=lambda q,a,b:glide_((q-a)/max(b-a,1e-6)) # 0 at the head, 1 where the body lies on the ground
    ground=lambda t:np.where(ln.mid>=up,ln.len,0.)
    def touch(Q,at): # as low as the floor allows
        k=ln.mid>=at;z=np.array([-(q[k,2]-ln.rad[k]-s.ground).min() for q in Q])
        for _ in range(6): z=np.maximum(z,.25*np.roll(z,1)+.5*z+.25*np.roll(z,-1))
        return z
    info=dict(name=kind,loop=True,style=st)
    def other(amp,flap=0.,fold=1.):
        def g(t,lc): soft(s,t,lc,amp);wings(s,t,lc,flap,fold);jaw(s,lc,.0)
        return g
    if st=='slither':
        T=(1.75 if not fast else .95)*sz/sp;A=(.86 if not fast else .98)*fx;A=min(A,1.45);lam=min(.95*L,max(.46*(L-up*.6),A*PI2*1.35*fat))
        def shape(t):
            def f(q):
                x=PI2*(t-(q-up)/lam);w=.10+.90*front(q,.0,up*1.25+.10*L);th=A*np.cos(x)*w
                hump=.0 if not li else .07*li*(1.4 if fast else 1.)*np.sin(2*x)*front(q,up,up+.1*L) # the bends are carried a little lighter than the straight pieces between them
                return th,rest(q)+hump*(ln.rad.max()/.1/ L*5)**0,.0*q
            return f
        a=lay(s,T,fps,shape,lambda t:(ground(t),'glide'),extra=other(.8));Q,Rs,Lc,loc,D,N=a
        O=settle(s,Q,Rs,Lc,loc,z=touch(Q,up))
    elif st=='sidewind':
        T=(1.9 if not fast else 1.05)*sz/sp;lam=min(.95*L,max(.50*L,11*fat));be=.40 if not fast else .34;al=math.radians(33);thu=math.pi-al;h=(.050 if not fast else .062)*L*li
        def wavy(x): # x: place in the wave, 0..1. first be: on the sand. then the arch
            k=np.clip((x-be)/(1-be),0,1);b=np.sin(math.pi*k)**2;return k,b
        def make(lo,ad):
            def shape(t):
                def f(q):
                    x=((q-up)/lam-t)%1;k,b=wavy(x);th=thu-(thu-lo)*b+ad;w=front(q,.02*L,up+.13*L);dz=h*PI2*np.sin(PI2*k)/(2*(1-be)*lam)*1.;ph=np.arctan(dz)*np.clip(w*1.2,0,1)+rest(q)*(1-w)*.55+slim(q)*w
                    look=.30+.10*np.sin(PI2*(t-.1));return look+(th-look)*w,ph,.0*q
                return f
            return shape
        def hold(t): # the parts on the sand
            x=((ln.mid-up)/lam-t)%1;m_=1/(1+np.exp(-(np.minimum(x-.02,be-.02-x))/.012));return m_*ln.len*(ln.mid>up+.10*L)+1e-6,'still'
        lo=.05;ad=0.
        for it in range(4): # turn the whole pattern until it travels straight ahead
            a=lay(s,T,fps,make(lo,ad),hold,extra=other(.4));D=a[4];ad+=math.atan2(-D[0],-D[1])*-1
        Q,Rs,Lc,loc,D,N=a;O=settle(s,Q,Rs,Lc,loc,z=touch(Q,up+.05*L))
    elif st=='swim':
        T=(1.35 if not fast else .72)*sz/sp;lam=.80*L;c=lam/T;v=.70*c
        def shape(t):
            def f(q):
                u=q/L;x=PI2*(t-q/lam);A=(.10+.62*u**1.15)*(1.15 if fast else 1.)*fx;A=np.minimum(A,1.2);th=A*np.cos(x)
                return th,.055*np.sin(PI2*(t*1.-u*.9))*(.3+u),-.16*np.sin(x)*(.3+.7*u)
            return f
        a=lay(s,T,fps,shape,lambda t:(ground(t),'none'),extra=other(1.,.35,0.),speed=v);Q,Rs,Lc,loc,D,N=a;w=ln.len/L
        z=np.array([.13*L+ln.rad.max()+s.ground-(q[:,2]*w).sum() for q in Q])+.012*L*np.sin(PI2*np.arange(len(Q))/N);O=settle(s,Q,Rs,Lc,loc,z=z,sway='centre')
    else: # inchworm
        T=(2.1 if not fast else 1.15)*sz/sp;a0=.13*L if ln.skull else .10*L;a0=max(a0,ln.s1[ln.skull-1]*1.15 if ln.skull else 0);b0=.86*L;A1=min((1.88 if not fast else 1.72)*min(1.08,fx),(b0-a0)/(PI2*.68*fat));A0=.16
        cyc=lambda t:t%1
        def amp(t): return A0+(A1-A0)*(glide_((t-.03)/.44) if t<.5 else 1-glide_((t-.53)/.43))
        def shape(t):
            t=cyc(t);A=amp(t);back=math.sin(math.pi*np.clip((t-.03)/.44,0,1))**2;reach=math.sin(math.pi*np.clip((t-.53)/.43,0,1))**1.6;late=glide_((t-.72)/.2)*(1-glide_((t-.92)/.06)) if t>.5 else 0
            def f(q):
                u=np.clip((q-a0)/(b0-a0),0,1);ph=A*np.sin(PI2*u)
                ph=ph+.30*back*np.where(u>.5,np.sin(math.pi*(u-.5)*2)**2,0)+np.where(q>b0,-.06*back*np.clip((q-b0)/(L-b0)*3,0,1),0) # the back end is picked up and swung forward
                ph=ph-.62*reach*np.where(u<.62,np.cos(math.pi/2*u/.62)**2,0)*(1-.25*np.where(q<a0,1-q/a0,0)) # the front lifts off, reaches, and comes down
                hd=rest(q)*(1-front(q,0,a0))*.22;th=.10*np.sin(PI2*2*(t-.5))*reach*(1-front(q,0,.45*L));return th,ph+hd+slim(q)*(1-.0*q),.0*q
            return f
        fr=((ln.mid<a0)&(np.arange(ln.n)>=ln.skull)|((ln.mid<a0*1.1)&(ln.mid>a0*.7)))*ln.len+1e-9;re=((ln.mid>b0))*ln.len+1e-9
        a=lay(s,T,fps,shape,lambda t:(fr if t%1<.5 else re,'still'),extra=other(.3));Q,Rs,Lc,loc,D,N=a
        zf=lambda q,w:((ln.rad+s.ground-q[:,2])*w).sum()/w.sum();z=np.array([(lambda k:zf(q,fr)*(1-k)+zf(q,re)*k)(float(glide_((f/N-.485)/.03))*(1-float(glide_((f/N-.985)/.03)))) for f,q in enumerate(Q)]);z=np.maximum(z,touch(Q,0));O=settle(s,Q,Rs,Lc,loc,z=z)
    info.update(speed=round(float(-D[1])/ (len(Q)/fps),2),seconds=round(len(Q)/fps,3));info['drift']=round(float(D[0]),3);return O,info
def pose_clip(s,name,T,fps,shape,still,extra,loop=False):
    """a movement on the spot: the part that lies on the ground stays there"""
    ln=s.line;w=np.where(still,ln.len,0.)+1e-9
    Q,Rs,Lc,loc,D,N=lay(s,T,fps,shape,lambda t:(w,'still'),loop=loop,extra=extra);z=np.array([((ln.z0+s.ground-q[:,2])*w).sum()/w.sum() for q in Q])
    rest=np.array([(b.a+b.b)/2 for l,b,q in ln.g]);loc[:,:2]+=((rest-Q[0])[:,:2]*w[:,None]).sum(0)/w.sum();loc[:,2]=z;O=[s.pose(loc[f],np.eye(3),Lc[f],legs=Rs[f]) for f in range(len(Q))]
    return O,dict(name=name,loop=loop,speed=0,seconds=round(T,2))
def snake_front(ln): return max(ln.up*1.12,.40*ln.L)
def snake_idle(s,fps=60):
    """lies still; the raised front weaves slowly, the head holds its gaze and then looks elsewhere, the body breathes"""
    ln=s.line;T=6.;F=max(ln.up*1.05,.2*ln.L)
    def shape(t):
        look=curve(t,[(0,0),(.10,0),(.17,.42),(.40,.46),(.49,-.38),(.74,-.34),(.86,0),(1,0)]);sw=math.sin(PI2*t);br=math.sin(PI2*3*t)
        def f(q):
            e=np.clip(1-q/F,0,1);b=e*e*(3-2*e);th=np.interp(q,ln.mid,ln.th0)+b*(look*(.35+.65*e))+.16*np.sin(PI2*(t+.45*q/F))*b*(1-b)*4;return th,np.interp(q,ln.mid,ln.ph0)+.05*b*(1-b)*4*math.sin(PI2*(t+.2))+.012*br*b,0*q
        return f
    def extra(t,lc): soft(s,t,lc,.8);wings(s,t,lc,.02,1);jaw(s,lc,0)
    return pose_clip(s,'idle',T,fps,shape,ln.mid>F,extra,True)
def strike(s,fps=60):
    """draws the front into a tight S and lifts it, waits, throws the head forward in a tenth of a second with the mouth wide open, bites, draws back"""
    ln=s.line;T=2.4;F=max(ln.up*1.12,.52*ln.L);hd_=max(ln.s1[max(ln.skull-1,0)]*1.6,1e-6)
    A=lambda t:curve(t,[(0,0),(.30,1.95),(.42,2.05),(.462,.02),(.53,.0),(.80,1.0),(1,0)]);P=lambda t:curve(t,[(0,0),(.28,.95),(.42,1.05),(.462,.26),(.53,.22),(.78,.55),(1,0)]);keep=lambda t:curve(t,[(0,1),(.24,0),(.80,0),(1,1)])
    def shape(t):
        a,p,k=A(t),P(t),keep(t);tr=.04*math.sin(PI2*t*T*6)*curve(t,[(.28,0),(.32,1),(.40,1),(.43,0)]);hd=curve(t,[(0,0),(.28,.10),(.40,.0),(.445,-.50),(.475,-.08),(.56,.10),(.75,.05),(1,0)])
        def f(q):
            x=np.clip(q/F,0,1);b=glide_((1-x)*2.);win=glide_(x/.16)*glide_((1-x)/.22);th=np.interp(q,ln.mid,ln.th0)*(1-b*(1-k))+(a+tr)*np.sin(PI2*(1.35*x+.02))*win
            ph=np.interp(q,ln.mid,ln.ph0)*(1-b*(1-k)*.8)-p*np.exp(-((x-.62)/.20)**2)*(x<1);return th,ph+hd*glide_((1-q/hd_)*1.8),0*q
        return f
    def extra(t,lc): soft(s,t,lc,.3);wings(s,t,lc,.1,1-curve(t,[(.1,0),(.3,.6),(.6,.6),(.9,0)]));jaw(s,lc,curve(t,[(0,0),(.32,.05),(.415,.12),(.447,1.10),(.470,1.15),(.500,.16),(.57,.12),(.65,.34),(.76,.04),(1,0)]))
    return pose_clip(s,'attack',T,fps,shape,ln.mid>F,extra)
def hiss(s,name='hiss',fps=60):
    """rears up in a loose S, opens the mouth and sways from side to side; feints once"""
    ln=s.line;T=3.6;F=snake_front(ln)
    def shape(t):
        k=curve(t,[(0,0),(.22,1),(.80,1),(1,0)]);g=curve(t,[(.50,0),(.545,1),(.62,.2),(.70,0)]);sw=math.sin(PI2*1.5*(t-.2))*k;v=.012*math.sin(PI2*t*T*13)*k
        def f(q):
            x=np.clip(q/F,0,1);e=1-x;b=glide_(e*2.2);w=np.sin(math.pi*x)**.7;th=np.interp(q,ln.mid,ln.th0)*(1-.8*b*k)+(.85*k-.6*g)*np.sin(PI2*(1.15*x+.05))*w+.30*sw*w*np.cos(math.pi*x*.9)
            ph=np.interp(q,ln.mid,ln.ph0)*(1-.35*b*k)-(.80*k-.30*g)*np.sin(math.pi*np.clip(x*1.02,0,1))**2+(.10*k-.22*g+v)*glide_(1-q/max(ln.s1[max(ln.skull-1,0)]*1.6,1e-6));return th,ph,0*q
        return f
    def extra(t,lc): soft(s,t,lc,.5);wings(s,t,lc,.06,1-.9*curve(t,[(.05,0),(.25,1),(.8,1),(1,0)]));jaw(s,lc,curve(t,[(0,0),(.16,.05),(.27,.62),(.48,.55),(.54,.95),(.62,.6),(.76,.5),(.86,.05),(1,0)]))
    return pose_clip(s,name,T,fps,shape,ln.mid>F,extra)
def clips(s,want=None):
    m={'idle':lambda:idle(s),'walk':lambda:move(s,'walk'),'trot':lambda:move(s,'trot'),'run':lambda:move(s,'run'),'roar':lambda:roar(s),'fly':lambda:fly(s),'snarl':lambda:snarl(s),'howl':lambda:howl(s)};first='roar';ak=attack_kinds(s);m['attack']=lambda:ATTACKS[ak[0]](s,'attack')
    for a_ in ATTACKS: m[a_]=lambda a_=a_:ATTACKS[a_](s,a_)
    if not s.legs: m.update(idle=lambda:snake_idle(s),attack=lambda:strike(s),hiss=lambda:hiss(s),roar=lambda:hiss(s,'roar'));first='hiss'
    v=[q for q in s.L[0].d.get('voice',first).split() if q in m];d=['idle','walk']+(['trot'] if s.pairs==2 else [])+['run','attack']+ak[1:]+v+(['fly'] if any(l.type=='wing' for l in s.L) else []);O=[m[k]() for k in(want or d)]
    for F,i in O: follow(s,F,i['loop'])
    return O
