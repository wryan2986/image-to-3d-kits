"""Skeleton, skin weights and movement for any set of chains. No Blender in here."""
import numpy as np, math
from shape import nrm,A
class Bone:
    def __init__(s,name,a,b,parent,limb=None,i=0): s.name,s.a,s.b,s.parent,s.limb,s.i=name,A(a,float),A(b,float),parent,limb,i
def skeleton(L,extra=()):
    B=[Bone('root',[0,0,0],[0,-.2,0],None)]
    for l in L:
        P=l.P[:,:3];par=B[0]
        if l.on is not None: # the parent is the bone nearest to where this chain starts
            _,u=l.on.dist(P[:1]);k=int(np.clip(np.searchsorted(l.on.jarc,u[0],'right')-1,0,len(l.on.bones)-1));par=l.on.bones[k]
        l.par=par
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
    return W/np.maximum(W.sum(1,keepdims=True),1e-9)
def smooth(W,E,n=4):
    c=np.maximum(np.bincount(E.ravel(),minlength=len(W)),1)[:,None]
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
    """smooth value through keys [(time,value)...]"""
    T=[k[0] for k in K];V=[k[1] for k in K]
    if t<=T[0]: return V[0]
    for a,b,x,y in zip(T,T[1:],V,V[1:]):
        if t<=b: return x+(y-x)*float(ease((t-a)/(b-a)))
    return V[-1]
class Leg:
    def __init__(s,l,ground):
        s.l=l;P=l.P[:,:3];n=len(P)-1;H=max(P[0,2]-ground,1e-3);m=n
        while m>2 and max(P[m,2],P[m-1,2])-ground<.17*H and abs(P[m,2]-P[m-1,2])<.8*np.linalg.norm((P[m]-P[m-1])[:2]): m-=1 # bones that lie on the ground are the foot
        s.m=m;s.foot=P[m];s.v=np.diff(P[:m+1],axis=0);ax=P[m]-P[0];s.ax=nrm(ax);s.rest=np.linalg.norm(ax);s.reach=np.linalg.norm(s.v,axis=1).sum()
        N=np.zeros(3)
        for i in range(m-1): N+=np.cross(s.v[i],s.v[i+1])*(1 if i==0 else .6**i*np.sign(np.cross(s.v[i],s.v[i+1])@(N if np.linalg.norm(N)>1e-9 else X)) or 1)
        s.n=nrm(N) if np.linalg.norm(N)>1e-3*s.reach**2 else X*1.;e=np.cross(s.n,s.ax);s.a=A([math.atan2(q@e,q@s.ax) for q in s.v])
        if np.abs(s.a).max()<.12: s.a=s.a+A([.09*(-1)**i*(-1 if l.P[0,1]<0 else 1) for i in range(m)]) # a stiff straight leg still has to know which way to bend
        s.H=H
    def solve(s,hip,Rh,foot):
        """rotations of the leg bones so that it reaches the foot: the leg folds or stretches in its own way"""
        ax0=Rh@s.ax;d=np.linalg.norm(foot-hip);L=np.linalg.norm(s.v,axis=1);n=Rh@s.n
        def end(f): a=s.a*f;return math.hypot((L*np.cos(a)).sum(),(L*np.sin(a)).sum())
        lo,hi=0.,min(3.2,2.9/max(np.abs(s.a).max(),1e-3));d=np.clip(d,end(hi),end(0)*.999)
        for _ in range(26):
            f=(lo+hi)/2
            if end(f)>d: lo=f
            else: hi=f
        a=s.a*f;off=math.atan2((L*np.sin(a)).sum(),(L*np.cos(a)).sum());Q=between(ax0,foot-hip);return [Q@aa(n,s.a[i]*(f-1)-off)@Rh for i in range(s.m)]
class Pose:
    def __init__(s,R): s.R=[np.eye(3)]*len(R.B);s.p=[b.a.copy() for b in R.B];s.root=np.zeros(3)
class Rig:
    def __init__(s,L,B):
        s.L,s.B=L,B;s.legs=[l for l in L if l.type=='leg'];z=min([l.P[:,2].min() for l in s.legs] or [min((l.C[:,2]-l.C[:,4]).min() for l in L)]);s.ground=z;s.leg={l:Leg(l,z) for l in s.legs}
        s.spine=next((l for l in L if l.type=='spine'),L[0]);s.size=max(np.ptp(np.vstack([l.P[:,:3] for l in L]),axis=0));s.H=np.mean([g.H for g in s.leg.values()]) if s.legs else s.size*.25
        # head end: the end of the spine that is further to the front
        P=s.spine.P[:,:3];s.front=len(P)-1 if P[-1,1]<P[0,1]+1e-6 or P[-1,2]>P[0,2]+.5*abs(P[-1,1]-P[0,1]) else 0
        r=sorted(s.legs,key=lambda l:l.P[-1,1]);ys=[];s.pair={}
        for l in r:
            k=l.d['name'];
            if k not in ys: ys.append(k)
            s.pair[l]=ys.index(k)
        s.pairs=len(ys);s.names=ys;s.upright=s.spine.P[-1,2]-s.spine.P[0,2]>1.2*abs(s.spine.P[-1,1]-s.spine.P[0,1])
    def pose(s,loc=(0,0,0),turn=np.eye(3),local=None,feet=None,footpitch=None):
        """turn: rotation of the first bone; local: {bone: rotation relative to its parent}; feet: {leg: wanted place of the foot}"""
        local=local or {};n=len(s.B);R=[None]*n;p=[None]*n;loc=A(loc,float)
        for b in s.B:
            if b.parent is None: R[b.id]=np.eye(3);p[b.id]=b.a.copy();continue
            q=b.parent.id;top=b.parent.parent is None;l=b.limb
            if top: p[b.id]=b.a+loc;R[b.id]=turn@local.get(b,np.eye(3))
            else: p[b.id]=p[q]+R[q]@(b.a-b.parent.a);R[b.id]=R[q]@local.get(b,np.eye(3))
            if l in s.leg and feet and l in feet:
                g=s.leg[l]
                if b.i==0: g.q=g.solve(p[b.id],R[q] if not top else R[b.id],feet[l]+0.)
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
def move(s,kind,fps=30):
    """walk, trot or run, on the spot. Feet travel exactly with the ground, so nothing slides at the speed that is given"""
    n=s.pairs;H=s.H;bug=n>=3;loop=[];run=kind=='run'
    if not s.legs: return crawl(s,run,fps)
    duty={'walk':.62,'trot':.48,'run':.38 if n==1 else .30}[kind] if not bug else (.6 if not run else .54)
    T={'walk':1.22,'trot':.80,'run':.74 if n==1 else .68}[kind]*math.sqrt(max(H,.02)) if not bug else (1.05 if not run else .55)*math.sqrt(max(H,.02));T=max(.3,T)
    reach=min(g.reach-g.rest for g in s.leg.values());travel=H*({'walk':.62,'trot':.62,'run':.80}[kind] if not bug else (.75 if not run else .95));travel*=s.L[0].d.get('stride',1)
    N=max(12,int(round(T*fps)));lift=H*({'walk':.13,'trot':.2,'run':.27}[kind] if not bug else .3);low=-(.035 if kind=='walk' else .06)*H if not bug else 0
    gal=run and n==2
    for f in range(N):
        t=f/N;local={};feet={};fp={}
        for l,g in s.leg.items():
            u=(t-gait(s,l,'gallop' if gal else kind if kind!='run' else 'trot'))%1;home=g.foot+0.;fw=.0
            if u<duty: k=u/duty;y=(k-.5)*travel;z=0.;pi=-.0
            else: k=(u-duty)/(1-duty);e=k-math.sin(2*math.pi*k)/(2*math.pi)*.85;y=(.5-e)*travel;z=lift*(math.sin(math.pi*k)**1.0*(1.1-.35*k) if not bug else math.sin(math.pi*k))
            if g.m<len(l.bones) or n<=2: # the heel lifts before the foot leaves the ground, the toes come up before it lands
                roll=curve(u,[(0,-.16),(duty*.18,0),(duty*.62,0),(duty,.62),(duty+(1-duty)*.35,.95 if run else .7),(1-(1-duty)*.2,-.22),(1,-.16)]);fp[l]=roll
                ln=np.linalg.norm(l.P[g.m+1:,:3][-1]-l.P[g.m,:3]) if g.m<len(l.bones) else 0;z+=max(0,math.sin(max(0,roll))*ln*(.85 if u<duty else .4))
            feet[l]=home+[0,y,z]
        b2=math.cos(4*math.pi*t);b1=math.sin(2*math.pi*t)
        if gal: bob=.075*H*math.cos(2*math.pi*(t-.72));pit=.11*math.sin(2*math.pi*(t-.60));flex=.34*math.sin(2*math.pi*(t-.17))
        elif bug: bob=.03*H*b2;pit=.012*b2;flex=0
        else: bob=(.022 if kind=='walk' else .05)*H*(b2 if kind=='walk' else -b2)*(-1 if n==1 and kind=='walk' else 1);pit=.014*b2+(.13 if run and n==1 else 0);flex=0
        sway=(.03*H if n==1 and not run else .012*H if not bug else .01*H)*b1;yaw=(.10 if n==1 else .05 if not bug else .03)*b1;roll=(.045 if n==1 else .03 if not bug else .02)*b1
        spine(s,local,yaw=-yaw*1.9 if n==1 else -yaw*1.6,pitch=flex,roll=-roll*1.4,head=pit*.8+flex*.9+.03*b2,headyaw=yaw*.8)
        arms(s,local,lambda l,q:((.38 if not run else .75)*math.sin(2*math.pi*t)*q*(-1)+(.10 if not run else 0),(.25+.12*math.sin(2*math.pi*t)*q) if not run else 1.35,.05))
        soft(s,t,local,1. if not run else 1.35,1,.12 if run else 0);wings(s,t,local,0.04,1);loop.append(s.pose([sway,0,low+bob],aa(Z,yaw)@aa(X,pit)@aa(Y,roll),local,feet,fp))
    return loop,dict(name=kind,loop=True,speed=round(travel/duty/T,2),seconds=round(N/fps,2))
def crawl(s,run,fps):
    """no legs: a wave runs along the body"""
    T=1.6 if not run else .9;N=int(T*fps);O=[];swim=s.L[0].d.get('swim')
    for f in range(N):
        t=f/N;local={};spine(s,local,wave_=.34*min(1,7/len(s.spine.bones)) if not swim else .2*min(1,7/len(s.spine.bones)),t=t);soft(s,t,local,1.2);wings(s,t,local,.35 if swim else .04,0 if swim else 1);O.append(s.pose([0,0,0],np.eye(3),local))
    return O,dict(name='run' if run else 'walk',loop=True,speed=round(s.size*.55/T,2),seconds=T)
def still(s): return {l:g.foot+0. for l,g in s.leg.items()}
def idle(s,fps=30):
    T=4.;N=int(T*fps);O=[]
    for f in range(N):
        t=f/N;b=math.sin(4*math.pi*t);w=math.sin(2*math.pi*t);local={};spine(s,local,yaw=.05*w,pitch=.018*b,head=.03*b+.02*w,headyaw=.16*math.sin(2*math.pi*t+.6)+.05*b);arms(s,local,lambda l,q:(.03*b,.16+.03*b,.05+.015*b));soft(s,t,local,.75 if s.legs else 1.);wings(s,t,local,.025,1);jaw(s,local,.02+.02*b)
        O.append(s.pose([.014*s.H*w,0,-.012*s.H*(1+b)],aa(Y,.008*w),local,still(s)))
    return O,dict(name='idle',loop=True,speed=0,seconds=T)
def attack(s,fps=30):
    T=1.5;N=int(T*fps)+1;O=[];H=s.H;front=[l for l in s.legs if s.pair[l]==0] if s.pairs>=2 else [];bug=s.pairs>=3;up=s.upright
    for f in range(N):
        t=f/(N-1);local={};c=curve(t,[(0,0),(.32,-1),(.46,1),(.58,.9),(1,0)]);o=curve(t,[(0,0),(.30,.35),(.42,1),(.52,.15),(.7,.1),(1,0)]);rise=curve(t,[(0,0),(.32,1),(.46,.15),(1,0)]);feet=still(s)
        for l in front:
            if bug: k=curve(t,[(0,0),(.1,.1),(.32,1),(.47,.25),(.6,.1),(.8,0),(1,0)]);feet[l]=feet[l]+[0,-.55*H*k-.25*H*max(0,c),1.25*H*k]
            else: k=curve(t,[(.30,0),(.40,1),(.50,0),(.74,0),(.86,.5),(1,0)]);y=curve(t,[(.30,0),(.50,1),(.74,1),(1,0)]);feet[l]=feet[l]+[0,-.42*H*y,.22*H*k]
        spine(s,local,pitch=(-.35 if not up else .5)*(-c if up else c)*(1 if up else .3),yaw=.35*c if up else 0,head=-.25*rise+.35*max(0,c)*(1 if not up else 0));arms(s,local,lambda l,q:((1.9*rise-1.2*max(0,c)) if (q>0 or not up) else .3*c,.5+.9*rise,.25*rise))
        jaw(s,local,.62*o);soft(s,t,local,1.1,1,-.25*rise);wings(s,t,local,.1,1-.75*rise);local_={}
        O.append(s.pose([0,-.42*H*c if c>0 else -.20*H*c,(-.13 if not bug else .10)*H*rise-.03*H*abs(c)],aa(X,(.10 if not bug else -.30)*rise-.05*max(0,c)),local,feet))
    return O,dict(name='attack',loop=False,speed=0,seconds=T)
def roar(s,fps=30):
    T=2.6;N=int(T*fps)+1;O=[];H=s.H
    for f in range(N):
        t=f/(N-1);local={};k=curve(t,[(0,0),(.16,-.45),(.34,1),(.74,1),(1,0)]);sh=.05*math.sin(t*2*math.pi*16)*max(0,min(1,(k-.6)*2.5));spine(s,local,pitch=-.30*k*(1 if s.upright else .8),yaw=.4*sh,head=(.62 if not s.upright else .4)*k,headyaw=.22*math.sin(2*math.pi*(t-.3)*1.6)*max(0,k)+sh);arms(s,local,lambda l,q:(-.25*k,.35+.75*max(0,k),.10+.75*max(0,k)));jaw(s,local,.72*max(0,k)+sh)
        soft(s,t,local,1.2,2,.2*k);wings(s,t*2,local,.08*max(0,k),1-.95*max(0,k));O.append(s.pose([0,.10*H*k,.035*H*k-.05*H*max(0,-k)],aa(X,-.10*k),local,still(s)))
    return O,dict(name='roar',loop=False,speed=0,seconds=T)
def fly(s,fps=30):
    T=max(.5,1.0*math.sqrt(s.size/3));N=int(T*fps);O=[]
    for f in range(N):
        t=f/N;local={};spine(s,local,pitch=.05*math.sin(2*math.pi*t));soft(s,t,local,.8);wings(s,t,local,.95,0);feet={}
        for l,g in s.leg.items(): # legs trail behind, drawn up under the belly
            pr=np.eye(3);W_=[[.10,.80,-.38],[.05,.86,-.30],[.02,.98,-.12],[0,.9,-.4],[0,.8,-.5]]
            for i,b in enumerate(l.bones):
                w=nrm(A(W_[min(i,4)])*[l.side or 1,1,1]+[0,0,.05*math.sin(2*math.pi*(t-.2))]);F=slerp(np.eye(3),between(nrm(b.b-b.a),w),.8);local[b]=pr.T@F;pr=F
        arms(s,local,lambda l,q:(-.5,.6,.1));O.append(s.pose([0,0,s.H*.9-.09*s.size*.5*math.sin(2*math.pi*(t-.02))],aa(X,.06*math.sin(2*math.pi*(t+.2))),local))
    return O,dict(name='fly',loop=True,speed=round(s.size*2.2/T,1),seconds=round(T,2))
def clips(s,want=None):
    m={'idle':lambda:idle(s),'walk':lambda:move(s,'walk'),'trot':lambda:move(s,'trot'),'run':lambda:move(s,'run'),'attack':lambda:attack(s),'roar':lambda:roar(s),'fly':lambda:fly(s)};d=['idle','walk']+(['trot'] if s.pairs==2 else [])+['run','attack','roar']+(['fly'] if any(l.type=='wing' for l in s.L) else []);return [m[k]() for k in(want or d)]
