"""the skeleton from a few marks: the outline of the side, front and back picture says where legs, spine, neck and tail run. Front = small y"""
import numpy as np,heapq,json,math
A=np.asarray
# how high the middle joint sits, as part of the belly height: front leg, hind leg; and the kind of foot
LEGS={'hoof':(.60,.68,'hoof'),'paw':(.46,.62,'paw'),'flat':(.32,.36,'paw'),'claws':(.45,.55,'claws'),'web':(.4,.45,'web'),'bird':(.45,.6,'bird')}
HEAD=['nose','lip','mouth','chin','eye','skull','ear_root','ear_tip'];ACROSS=['eye_x','mouth_x','ear_x','eye_width','ear_width']
class G:
    """a small copy of a cut-out picture, with metres"""
    def __init__(s,V,n=420):
        s.b=V.b;w=s.b[1]-s.b[0];h=s.b[3]-s.b[2];s.p=max(w,h)/n;s.w,s.h=int(w/s.p),int(h/s.p);s.a=s.b[0]+(np.arange(s.w)+.5)*s.p;s.z=s.b[3]-(np.arange(s.h)+.5)*s.p;X,Z=np.meshgrid(s.a,s.z);s.M=V.look(V.M.astype(np.float32),X.ravel(),Z.ravel()).reshape(s.h,s.w)>.5;s.X,s.Z=X,Z
    def i(s,a): return int(np.clip((a-s.b[0])/s.p,0,s.w-1))
    def j(s,z): return int(np.clip((s.b[3]-z)/s.p,0,s.h-1))
    def on(s,a,z): return bool(s.M[s.j(z),s.i(a)])
    def row(s,z):
        """stretches of the animal at one height: list of (from, to)"""
        r=np.r_[0,s.M[s.j(z)].astype(int),0];d=np.diff(r);return [(s.b[0]+x*s.p,s.b[0]+y*s.p) for x,y in zip(np.where(d==1)[0],np.where(d==-1)[0]) if (y-x)>=2]
    def col(s,a,z):
        """the stretch of the animal straight up and down through one place"""
        i,j=s.i(a),s.j(z)
        if not s.M[j,i]:
            k=np.where(s.M[:,i])[0]
            if not len(k): return None
            j=k[np.abs(k-j).argmin()]
        u=j
        while u>0 and s.M[u-1,i]: u-=1
        while j<s.h-1 and s.M[j+1,i]: j+=1
        return s.b[3]-(j+1)*s.p,s.b[3]-u*s.p
    def near(s,a,z): k=np.argwhere(s.M);d=(s.a[k[:,1]]-a)**2+(s.z[k[:,0]]-z)**2;t=k[d.argmin()];return float(s.a[t[1]]),float(s.z[t[0]]),float(np.sqrt(d.min()))
    def edge(s):
        M=s.M;q=np.pad(M,1);e=M&~(q[:-2,1:-1]&q[2:,1:-1]&q[1:-1,:-2]&q[1:-1,2:]);return s.X[e],s.Z[e]
    def depth(s):
        """distance to the outline, inside"""
        x,z=s.edge();D=np.zeros(s.M.shape);k=np.argwhere(s.M);P=np.c_[s.X[s.M],s.Z[s.M]];o=[]
        for c in np.array_split(P,max(1,len(P)//3000)): o.append(np.sqrt(((c[:,None,0]-x)**2+(c[:,None,1]-z)**2).min(1)))
        D[s.M]=np.concatenate(o);return D
    def path(s,p,q,n,wall=None):
        """n points down the middle of a limb, from place p to place q"""
        D=s.depth() if not hasattr(s,'D') else s.D;s.D=D;a=s.near(*p);b=s.near(*q);S=(s.j(a[1]),s.i(a[0]));T=(s.j(b[1]),s.i(b[0]));top=D.max();C={S:0.};F={};H=[(0.,S)]
        while H:
            c,u=heapq.heappop(H)
            if u==T: break
            if c>C[u]: continue
            for dj,di in((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
                v=(u[0]+dj,u[1]+di)
                if 0<=v[0]<s.h and 0<=v[1]<s.w and s.M[v]:
                    c2=c+np.hypot(dj,di)*s.p*(1+min(60,(.012*top+s.p)/max(D[v],1e-6)*40))*(30 if wall is not None and s.a[v[1]]<wall else 1);
                    if c2<C.get(v,1e18): C[v]=c2;F[v]=u;heapq.heappush(H,(c2,v))
        if T not in F and T!=S: return [list(p)]+[list(A(p)+(A(q)-A(p))*t) for t in np.linspace(0,1,n)[1:]]
        P=[T]
        while P[-1]!=S: P.append(F[P[-1]])
        P=A([[s.a[i],s.z[j]] for j,i in P[::-1]]);k=np.ones(9)/9
        if len(P)>12: P=np.stack([np.convolve(np.pad(P[:,x],4,mode='edge'),k,'valid') for x in(0,1)],1)
        l=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))];return [[float(np.interp(t,l,P[:,0])),float(np.interp(t,l,P[:,1]))] for t in np.linspace(0,l[-1],n)]
def feet(g,pairs=2):
    """the feet of the side nearest to us, as (front end, back end). They stand a little lower in the picture than those of the other side"""
    H=np.ptp(g.Z[g.M]);z0=g.Z[g.M].min();low=np.array([g.Z[:,i][g.M[:,i]].min() if g.M[:,i].any() else 9e9 for i in range(g.w)])-z0
    def groups(lim,a=0,b=None):
        on=low<lim;on[:a]=False;on[b if b is not None else g.w:]=False;r=np.r_[0,on.astype(int),0];d=np.diff(r);O=[]
        for x in zip(np.where(d==1)[0],np.where(d==-1)[0]):
            if O and (x[0]-O[-1][1])*g.p<.02*H: O[-1][1]=x[1]
            else: O.append(list(x))
        return [x for x in O if (x[1]-x[0])*g.p>.03*H]
    R=groups(.035*H)
    if not R: return []
    a,b=R[0][0],R[-1][1];O=[];n=max(1,pairs)
    if len(R)>=n: # as many groups as pairs: the widest gaps part them
        c=sorted(np.argsort([-(R[i+1][0]-R[i][1]) for i in range(len(R)-1)])[:n-1]) if len(R)>1 else [];k=0;S=[]
        for q in list(c)+[len(R)-1]: S.append((R[k][0],R[q][1]));k=q+1
    else: S=[(a+(b-a)*i//n,a+(b-a)*(i+1)//n) for i in range(n)]
    for x,y in S:
        m=low[x:y].min();G_=groups(m+.011*H,x,y) or [[x,y]];t=min(G_,key=lambda q:np.percentile(low[q[0]:q[1]],30)-.02*H*min(1,(q[1]-q[0])*g.p/(.1*H)));t=max(groups(m+.005*H,*t) or [t],key=lambda q:q[1]) if (t[1]-t[0])*g.p>.2*H else t;O.append((float(g.b[0]+t[0]*g.p),float(g.b[0]+t[1]*g.p)))
    return O
def trace(g,f,top,z0,side=0,lean=.62):
    """follows one leg from the foot up. Where it grows together with another leg or the body it keeps its last width"""
    H=top-z0;z=z0+.10*H;R=[];pr=(f[0]+(f[1]-f[0])*(1-lean),f[1]) if side==0 else f;w=pr[1]-pr[0];first=True
    while z<top:
        r=[x for x in g.row(z) if min(x[1],pr[1])-max(x[0],pr[0])>0]
        if r:
            x=max(r,key=lambda x:min(x[1],pr[1])-max(x[0],pr[0]));lim=1.06*w if side else 1.22*w if not first else 1.25*w
            if x[1]-x[0]>lim+2*g.p:
                da,db=abs(x[0]-pr[0]),abs(x[1]-pr[1]);w=min(w*1.012,.6*H);x=(x[0],x[0]+w) if da<=db else (x[1]-w,x[1])
            else: w=.7*w+.3*(x[1]-x[0])
            pr=x;first=False
        R.append((z,pr[0],pr[1]));z+=max(g.p,.01*H)
    return A(R)
def at(R,z): return float(np.interp(z,R[:,0],(R[:,1]+R[:,2])/2)),float(np.interp(z,R[:,0],R[:,2]-R[:,1]))
def r3(p): return [round(float(x),3) for x in p]
def guess(V,legs='paw',pairs=2):
    g=G(V['side']);F=feet(g,pairs);x,z=g.X[g.M],g.Z[g.M];i=x.argmax();return dict(legs=legs,feet=[r3(f) for f in F],tail_root=None,tail_tip=None,**{k:None for k in HEAD+ACROSS},limbs=[]) if pairs>1 else dict(legs=legs,stand='up',hip=None,feet=[r3(f) for f in F],arms=[dict(front=[None]*4,side=[None]*4,far=None)],tail_root=None,tail_tip=None,**{k:None for k in HEAD+ACROSS},limbs=[])
ASK=dict(nose='tip of the nose',lip='where the mouth line begins at the front',mouth='corner of the mouth, at the back end of the mouth line',chin='lowest point of the chin',eye='middle of the eye',skull='back of the skull, in the MIDDLE between top and throat where head and neck meet',ear_root='middle of the root of the near ear',ear_tip='tip of the near ear',tail_root='where the tail leaves the body (write "none" if there is no tail)',tail_tip='tip of the tail',eye_x='from the middle line to the middle of the eye',mouth_x='from the middle line to the corner of the mouth',ear_x='from the middle line to the middle of the ear',eye_width='width of the open eye',ear_width='width of one ear')
def check(K,V):
    """what is missing or cannot be true, in words"""
    O=[];S=[];g=G(V['side']);ln=g.b[1]-g.b[0];hs='headside' in V;no=lambda k:K.get(k)in(None,'none')
    for k in HEAD+['tail_root','tail_tip']:
        if K.get(k) is None: S.append(f'{k}: {ASK[k]}. Read [across, up] from '+('grid-headside.jpg' if hs and k in HEAD else 'grid-side.jpg'))
        elif K[k]!='none':
            a,z,d=g.near(*K[k])
            if d>.012*ln: S.append(f'{k} {K[k]} lies {d:.2f} m outside the animal. The nearest place on the animal is [{a:.2f}, {z:.2f}]. Look again: {ASK[k]}')
    for k in ACROSS:
        if K.get(k) is None and not(k in('ear_x','ear_width') and no('ear_root')): S.append(f'{k}: {ASK[k]}, one number in metres. Read it from '+('grid-headfront.jpg' if 'headfront' in V else 'grid-front.jpg'))
    if not any(no(k) for k in HEAD[:6]):
        n,l,m,c,e,s=[K[k] for k in HEAD[:6]];t=lambda b,m_: S.append(m_) if b else None
        t(l[0]>=m[0],'lip must be in front of mouth (a smaller first number)');t(c[1]>=m[1]+.35*abs(m[0]-n[0]) or c[1]>=l[1],'chin must be below lip');t(e[1]<=min(l[1],m[1]),'eye must be above the mouth line');t(s[0]<=e[0],'skull must be behind the eye (a larger first number)');t(abs(s[0]-n[0])<.3*abs(e[0]-n[0]),'skull is too close to the nose')
    if K.get('stand')=='up' and not(isinstance(K.get('hip'),list) and len(K['hip'])==2): S.append('hip: middle of the body at the height of the hips, just above the legs, [across, up] from grid-side.jpg')
    if K.get('feet') and not K.get('far_feet') and K.get('stand')!='up': # a foot on the ground far from every marked foot is a leg that nobody counted
        m0=g.Z[g.M].min();H_=np.ptp(g.Z[g.M]);lo=np.array([g.Z[:,i][g.M[:,i]].min() if g.M[:,i].any() else 9e9 for i in range(g.w)]);o=np.r_[0,(lo<m0+.12*H_).astype(int),0];d=np.diff(o)
        for i,j in zip(np.where(d==1)[0],np.where(d==-1)[0]):
            a,b=g.b[0]+i*g.p,g.b[0]+j*g.p
            if b-a>.05*ln and min(max(f[0]-b,a-f[1],0) for f in K['feet'])>.053*ln: S.append(f'feet: there is a foot on the ground at [{a:.2f}, {b:.2f}], far from every foot in your list. Count the legs in the concept picture and in grid-side.jpg: every PAIR of legs needs one entry in feet. If it really is only a foot of the far side, add "far_feet": true')
    if not K.get('feet'): S.append('feet: list of [front end, back end] of every foot of the NEAR side, read from the bottom of grid-side.jpg')
    return S
def x_of(V,k,z0,top,out=True,stand=False):
    """distance of a leg from the middle, by height, from the front or back picture: the outermost stretch on each side"""
    if k not in V: return None
    g=G(V[k]);R=[]
    H=top-z0;gz=g.Z[g.M].min();lo=np.array([g.Z[:,i][g.M[:,i]].min() if g.M[:,i].any() else 9e9 for i in range(g.w)])-gz;hw=float(np.abs(g.a[g.M.any(0)]).max());on=np.r_[0,(lo<.16*H).astype(int),0];d=np.diff(on);S=[]
    for i,j in zip(np.where(d==1)[0],np.where(d==-1)[0]):
        a,b=g.a[i],g.a[j-1]
        if a*b<0 and abs(a+b)<.5*(b-a): continue # a tail in the middle
        if b-a>.03*hw: S.append((lo[i:j].min(),i,j))
    if stand: # below the body every leg stands alone
        for z in np.linspace(gz+.01*H,gz+.93*H,24):
            q=[(max(0,min(a*s,b*s)),max(a*s,b*s)) for s in(1,-1) for a,b in [max([r for r in g.row(z) if s*(r[0]+r[1])>0],key=lambda r:r[1]-r[0],default=(None,None))] if a is not None]
            if q: a,b=np.mean(q,0);R.append((z0+z-gz,(a+b)/2,(b-a)/2))
        if len(R)>4: R=A(R);return R[:,0],R[:,1],R[:,2]
        R=[]
    T=[]
    for s in(1,-1): # the leg of the pair that is nearer to us stands lower in the picture; follow it up from its foot
        q=[x for x in S if s*(g.a[x[1]]+g.a[x[2]-1])>0]
        if q:
            m=min(q);k2=np.where(lo[m[1]:m[2]]<m[0]+.045*H)[0];f=(g.a[m[1]+k2[0]],g.a[m[1]+k2[-1]])
            if f[1]-f[0]>.03*hw: t=trace(g,f,gz+.85*H,gz,side=1);T.append((t[:,0]-gz,np.abs(t[:,1]+t[:,2])/2,abs(sum(f))/2,(t[:,2]-t[:,1])/2,(f[1]-f[0])/2))
    if T and all(len(t[0])>4 for t in T):
        z=np.linspace(0,.85*H,14);x=np.mean([np.interp(z,np.r_[0,t[0]],np.r_[t[2],t[1]]) for t in T],0);c0=np.median(x[2:7]);x=np.clip(x,c0-.10*H,c0+.10*H);x=np.convolve(np.pad(x,1,mode='edge'),[.25,.5,.25],'valid');w=np.mean([np.interp(z,np.r_[0,t[0]],np.r_[t[4],t[3]]) for t in T],0);return z0+z,x,w
    for t in np.linspace(.08,.9,14):
        r=g.row(gz+t*H);w=[]
        for s in(1,-1):
            q=[(max(0,min(a*s,b*s)),max(a*s,b*s)) for a,b in r if max(a*s,b*s)>0]
            if q: w.append(max(q,key=lambda x:x[1]))
        if w: a,b=np.mean(w,0);R.append((z0+t*H,a,b))
    R=A(R)
    if not len(R): return None
    W=np.median((R[:,2]-R[:,1])[:6]);wide=(R[:,2]-R[:,1])>1.35*W;c=np.where(wide,R[:,2]-W/2,(R[:,1]+R[:,2])/2);return R[:,0],c
def limbs(K,V,J):
    """writes the chains, the eye and the pins into J"""
    g=G(V['side']);z0=g.Z[g.M].min();H=np.ptp(g.Z[g.M]);ln=g.b[1]-g.b[0];F=sorted(K['feet']);fr,hi,foot=LEGS[K.get('legs','paw')];up=K.get('stand')=='up'
    if K.get('horns'): # the head ends where the horns begin
        from photo import dehorn
        s_=V['side'];m_=s_.M;s_.M=dehorn(s_,m_,[[q['from'],q['to'],float(q.get('wide',.25*np.hypot(*(A(q['to'],float)-A(q['from'],float)))))] for q in K['horns']]);D_=g;g=G(s_);s_.M=m_
    gaps=[(a[1]+b[0])/2 for a,b in zip(F[:-1],F[1:])];hd=lambda k:A(K[k],float);no=lambda k:K.get(k) in(None,'none')
    if not gaps: gaps=[(F[0][0]+F[0][1])/2+.12*ln]
    # belly: lowest edge of the body between the legs
    B=[g.col(a,z0+.62*H) for a in np.concatenate([np.linspace(a[1]+.25*(b[0]-a[1]),b[0]-.25*(b[0]-a[1]),7) for a,b in zip(F[:-1],F[1:])] or [gaps])];B=[b for b in B if b and b[0]>z0+.1*H];zb=float(np.median([b[0] for b in B])) if B else z0+.4*H;L=[];mk=lambda n,t,on,P,**k:L.append(dict(name=n,type=t,**(dict(on=on) if on else {}),points=[r3(p) for p in P],**k))
    if up: # the front picture shows between the legs where the body ends
        gf=G(V['front']);cs=[gf.Z[:,i][gf.M[:,i]].min() for i in np.where(np.abs(gf.a)<.03*H)[0] if gf.M[:,i].any()];zb=float(np.clip(np.median(cs)-gf.Z[gf.M].min()+z0,z0+.04*H,z0+.62*H)) if cs else zb
    T=[trace(g,f,zb+.06*H,z0) for f in F];fl=T[0];bl=T[-1];mid=[np.mean(b) for b in B] or [z0+.7*H];dep=float(np.median([b[1]-b[0] for b in B])) if B else .5*H
    if up: # stands on two legs: the body runs from hip to neck
        hip=K.get('hip') or [at(T[0],zb)[0],zb+.1*H];P=g.path(hip,K['skull'],7);spine=P[:4];neck=P[4:];x=x_of(V,'front',z0,zb)
    else:
        root=K['tail_root'] if not no('tail_root') else [float(g.X[g.M].max())-.02*ln,zb+.6*dep];ys=at(fl,zb)[0];yh=at(bl,zb)[0];mz=lambda y:(lambda c:zb+.5*min(c[1]-zb,1.12*dep))(g.col(y,zb+.4*dep) or (zb,zb+dep));r=[x for x in g.row(zb+.38*dep) if x[0]<=ys<=x[1]];high=K['skull'][1]>zb+1.35*dep;ch=max(r[0][0] if r else ys-.3*dep,K['skull'][0]-(1e9 if high else 0));rear=min(root[0]-.12*dep,yh+.55*dep);y5=ch+.40*dep;y4=max(ys+.04*ln,y5+.12*ln)
        spine=[[rear,mz(rear)+.02*dep],[rear+(y4-rear)*.25,mz(rear+(y4-rear)*.25)],[rear+(y4-rear)*.6,mz(rear+(y4-rear)*.6)],[y4,mz(y4)],[y5,zb+.40*dep]]
        # neck: straight from the shoulders to the skull, then pushed to the middle
        s=hd('skull');a=A([max(.6*y5+.4*y4,s[0]+(.07*ln if not high else -.05*ln)),zb+.62*dep]);d=s-a;n=A([-d[1],d[0]])/max(np.hypot(*d),1e-6);neck=[a]
        for t in(.4,.72):
            p=a+d*t;e=[]
            for q in(1,-1):
                k=0
                while k<(.45 if not high else .9)*dep and g.on(*(p+n*q*k)): k+=g.p
                e.append(q*k)
            neck.append(p+n*np.clip(sum(e)/2,*((-.12*dep,.12*dep) if not high else (-.35*dep,.35*dep))))
        neck.append(s)
    mk('spine','spine',None,[[0,*p] for p in spine]);mk('neck','neck','spine',[[0,*p] for p in neck],blend=round(.35*dep,3))
    if not any(no(k) for k in HEAD[:6]):
        n_,li,mo,cn,e,s=[hd(k) for k in HEAD[:6]];hl=np.hypot(*(s-n_));hw=.0
        if (mo[0]-n_[0])>.62*(s[0]-n_[0]) and (no('mouth_x') or K['mouth_x']<.3*hl): mo=li+(mo-li)*.45*(s[0]-n_[0])/max(mo[0]-n_[0],1e-6) # a border between two colours, not the mouth: a mouth seldom opens so far back
        ml=lambda y:float(np.interp(y,[li[0],mo[0],mo[0]+.35*hl],[li[1],mo[1],mo[1]]));P=[s]
        for t in(.30,.55,.78):
            y=s[0]+(n_[0]-s[0])*t;c=g.col(y,max(ml(y)+.1*hl,min(e[1],n_[1]+.2*hl)));tp=c[1] if c else e[1];bt=ml(y) if y<mo[0]+.10*hl or not c else max(c[0],cn[1]-.20*hl);P.append(A([y,.5*(tp+bt)]))
        jw=K['mouth_x'] if not no('mouth_x') else .15*hl;c=g.col(n_[0]+.11*hl,ml(n_[0]+.11*hl)+.06*hl)
        if jw>=.3*hl and c: P.append(A([n_[0]+.11*hl,.5*(c[1]+ml(n_[0]+.11*hl))])) # a wide flat mouth: the upper lip is as high as in the picture
        else: P.append(n_+(.07*hl)*(s-n_)/hl)
        mk('head','head','neck',[[0,*p] for p in P],**(dict(least=[round(jw*1.04*math.sqrt(1-(.72*max(0,min(1,(mo[0]-p[0])/(mo[0]-n_[0]))))**2),3) for p in P]) if jw>=.3*hl else {}))
        Jp=[]
        for t in(0,.4,.75,1.):
            y=mo[0]+.22*hl+(cn[0]-mo[0]-.22*hl)*t;c=g.col(y,ml(y)-.03*hl);lo=max(c[0],cn[1]-.12*hl) if c else cn[1];hz=max(ml(y)-lo,.05*hl)/2*(.62 if t==0 else 1);Jp.append([0,y,max(ml(y)-hz+(.012 if jw<.3*hl else .035)*hl,(c[0]+1.3*hz) if c else -9e9),(.6 if t==0 else 1)*jw*(.95-.35*t if jw<.3*hl else math.sqrt(1-(.72*t)**2)),hz])
        if not up or K.get('jaw'): mk('jaw','jaw','head',Jp)
        if not no('ear_root') and not no('ear_tip'):
            a,b=hd('ear_root'),hd('ear_tip');d=b-a;l=np.hypot(*d);a=a-d*.18;x=K['ear_x'];w=.5*K['ear_width'];rd=w/max(l,1e-6)>.42;Pe=[[x*.9,*a,w*.85,w*.5],[x,*(a+d*.55),w*(1. if rd else .92),w*.36],[x*1.03,*(a+d*(.80 if rd else .95)),w*(.8 if rd else .45),w*.22]]
            from photo import ear_at
            zt=b[1]
            for z_ in np.arange(b[1]-.25*l,b[1]+.5*l,.02*l): zt=z_ if ear_at(V,x,z_) else zt # the front picture may be drawn a little taller
            T_=[(t_,ear_at(V,x,a[1]+(zt-a[1])*t_)) for t_ in(.55,.78,.95)];T_=[(t_,e_) for t_,e_ in T_ if e_ and .15*w<e_[1]<2.2*w]
            if len(T_)>=2: # the front picture shows how the ear narrows
                Pe=[[x*.9,*a,max(w*.85,T_[0][1][1]*.95),w*.5]]+[[e_[0],*(a+d*t_),max(e_[1]*.97,.12*w),max(.10*w,min(.36*w,.6*e_[1]))] for t_,e_ in T_]
            mk('ear','ear','head',Pe,mirror=True,blend=round(.35*w,4),fine=True)
    N=len(F)
    for i,(f,t) in enumerate(zip(F,T)):
        fore=i==0 and N>1 or (N>2 and i<N-1);nm='leg' if N==1 else 'front leg' if i==0 else 'hind leg' if i==N-1 else f'middle leg {i}' if N>3 else 'middle leg';xs=x_of(V,'front' if fore or up else 'back',z0,zb,stand=up) or x_of(V,'front',z0,zb);X=(lambda z:float(np.interp(z,*xs[:2]))) if xs else (lambda z:.1*ln);k=fr if fore else hi;zk=z0+k*(zb-z0)
        if not fore and not up and foot!='paw' or not fore and K.get('legs')=='paw': # the heel is where the leg lies furthest back
            m=(t[:,0]>z0+.38*(zb-z0))&(t[:,0]<z0+.85*(zb-z0));zk=float(.5*zk+.5*t[m][t[m][:,2].argmax(),0]) if m.any() else zk
        y3,w3=at(t,zk);yt,wt=at(t,z0+(.84 if fore else 1)*(zb-z0));ya,_=at(t,z0+.12*(zb-z0));toe=f[0]+.12*(f[1]-f[0]);ball=[X(z0),min(ya,toe+.6*(f[1]-f[0])),z0+.10*(zb-z0)];tp=[X(z0),toe,z0+.055*(zb-z0)]
        if up: P=[[X(zb)*.95,.6*yt+.4*hip[0],max(hip[1],zb+.03*H)],[X(z0+.5*(zb-z0)),at(t,z0+.5*(zb-z0))[0],z0+.5*(zb-z0)],[X(z0),ya,z0+.14*(zb-z0)],tp]
        elif fore: P=[[X(zb)*.72,yt+(.0 if N>2 and i>0 else -.02*ln),zb+.48*dep],[X(zb),yt+.10*wt,zb+.06*dep],[X(zk),y3,zk],ball,tp]
        else: P=[[X(zb)*.72,min(yt+.12*wt,spine[0][0]) if not up else yt,zb+.48*dep],[X(zb),yt-.12*wt,zb+.04*dep],[X(zk),y3,zk],ball,tp]
        if up and not no('eye'): J['eyeline']=r3(K['eye'])
        if up and not no('chin'): J['chinline']=round(float(K['chin'][1]),4)
        if up and not no('ear_root') and K.get('ear_x'): J['earroot']=round(float(K['ear_x'])*1.04,4)
        if up: # in the side picture it takes a step; the model stands with its feet under its hips
            dy=hip[0]-float(np.interp(z0+.35*(zb-z0),t[:,0],(t[:,1]+t[:,2])/2));dy=dy if abs(dy)>.07*H else 0.;J['stance']=[round(float(q_),4) for q_ in(dy,zb,min(f[0],t[:,1].min())-.02*H,max(f[1],t[:,2][t[:,0]<zb].max())+.03*H)];P=[[p_[0],p_[1]+dy,p_[2]] for p_ in P]
        if up and K.get('legs')=='flat': # shoe or flat foot: as high and as wide as in the pictures, blunt at the toe
            c=[g.col(f[0]+q_*(f[1]-f[0]),z0+.004*H) for q_ in(.12,.22,.32)];hf=float(np.median([k_[1]-k_[0] for k_ in c if k_])) if any(c) else .05*H;hf=min(hf,.10*H,.5*(f[1]-f[0]));wf=float(np.max([np.interp(z_,xs[0],xs[2]) for z_ in np.linspace(z0+.1*hf,z0+hf,6)])) if xs and len(xs)>2 else hf;xf=X(z0+.4*hf);dy=J.get('stance',[0])[0];P=P[:2]+[[xf,f[0]+.62*(f[1]-f[0])+dy,z0+.5*hf,.96*wf,.52*hf],[xf,f[0]+.5*hf+dy,z0+.47*hf,.86*wf,.47*hf]];foot='none'
        mk(nm,'leg','spine',P,mirror=True,foot=foot,**(dict(across=[0 if q_<(1 if up else 2) else round(float(np.interp(p_[2],xs[0],xs[2])),4) for q_,p_ in enumerate(P)]) if xs and len(xs)>2 else {}))
    if not no('tail_root') and not no('tail_tip'):
        a=hd('tail_root');P=g.path(a,K['tail_tip'],7,wall=a[0]-.012*ln);d=A(P[1])-A(P[0]);d=d/max(np.hypot(*d),1e-6);P[0]=list(.55*a+.45*A([spine[0][0],a[1]-.12*dep]));mk('tail','tail','spine',[[0,*p] for p in P])
    for q in K.get('limbs',[]): # anything else that grows: from one place to the other
        P=g.path(q['from'],q['to'],int(q.get('points',5)));x0,x1=(q.get('x',[0,0]) if isinstance(q.get('x',0),list) else [q['x']]*2);n=len(P);W=q.get('wide');mk(q['name'],q.get('type','tentacle'),(lambda o_:o_ if o_!='jaw' or any(l_['name']=='jaw' for l_ in L) else 'head')(q.get('on','spine')),[[x0+(x1-x0)*i/(n-1),*p]+([W*(1-.55*i/(n-1))]*2 if W else []) for i,p in enumerate(P)],mirror=bool(x0 or x1),**(dict(fine=True) if W and W<.02*ln else {}))
    keep={l['name']:l for l in J.get('limbs',[])}
    for l in L:
        o=keep.get(l['name'],{});l.update({k:v for k,v in o.items() if k not in l and k not in('points','foot')})
    J['limbs']=L;J['ears']=[r3(K['ear_root']),r3(K['ear_tip'])] if not no('ear_root') and not no('ear_tip') else None;J['pins']=[r3([K['mouth_x'],*K['mouth']])] if not no('mouth_x') and not no('mouth') else []
    if not no('eye') and not K.get('eye_width'): J['hard']=[d for d in J.get('hard',[]) if d['type']!='eye'] # width 0: the eye is only painted or a hollow
    elif not no('eye') and not no('eye_x'):
        old=next((d for d in J.get('hard',[]) if d['type']=='eye'),dict(name='eye',type='eye',mirror=True,on='head',colour='#5a3a18',pupil='round',white='#1c130c'));old.update(**({} if old.get('seen') else dict(colour=iris(V,K),seen=True)),at=r3([K['eye_x'],*K['eye']]),size=round(.56*K['eye_width'],4),deep=.80);J['hard']=[old]+[d for d in J.get('hard',[]) if d['type']!='eye']
    H_=[]
    for i,q in enumerate(K.get('horns',[])): # spikes, horns, tusks: stiff parts from root to tip
        x=q.get('x',0);x0,x1=x if isinstance(x,list) else (x,x);a,b=A(q['from'],float),A(q['to'],float);w=q.get('wide',.25*np.hypot(*(b-a)))/2;bw=q.get('bow',.12)*np.hypot(*(b-a));d=(b-a)/max(np.hypot(*(b-a)),1e-6);n=A([-d[1],d[0]]);P=[a-d*w*.9,a+(b-a)*.35+n*bw*.8,a+(b-a)*.7+n*bw*.8,b];H_.append(dict(name=q.get('name','horn')+f' {i+1}',type='horn',on=q.get('on',nearest(L,a)),mirror=bool(x0 or x1),points=[r3([x0+(x1-x0)*t,*p,w*s,w*s]) for t,p,s in zip((0,.35,.7,1),P,(1.05,.82,.45,.06))],colour=hue(V,a+(b-a)*.3),tip=hue(V,a+(b-a)*.8)))
    J['hard']=[d for d in J.get('hard',[]) if d['type']!='horn' or not d.get('marked')]+[dict(h,marked=True) for h in H_];J['hangs']=[[r3(q['from']),r3(q['to']),float(q.get('wide',.02))] for q in K.get('limbs',[]) if q.get('type') in('feeler','tentacle','hang') and q.get('from') and q.get('to') and abs(q['to'][1]-q['from'][1])>.8*abs(q['to'][0]-q['from'][0])];J['horned']=[[r3(q['from']),r3(q['to']),round(float(q.get('wide',.25*np.hypot(*(A(q['to'])-A(q['from']))))),3)] for q in K.get('horns',[])]
    return J
def nearest(L,a): return min((l for l in L if l['type'] in('spine','neck','head','tail')),key=lambda l:min(np.hypot(p[1]-a[0],p[2]-a[1]) for p in l['points']))['name']
def hx(c): return '#%02x%02x%02x'%tuple(int(255*float(x)) for x in np.clip(c,0,1))
def shrinkM(s):
    from photo import shrink
    if not hasattr(s,'inner'): s.inner=shrink(s.M,max(3,int(.003*s.w))).astype(np.float32)
    return s.inner
def hue(V,p):
    """the colour of the animal next to a place, never that of the ground behind it"""
    s=V.get('headside') if V.get('headside') and V['headside'].b[0]<p[0]<V['headside'].b[1]-.01 and V['headside'].b[2]<p[1]<V['headside'].b[3] else V['side'];I=shrinkM(s);ln=V['side'].b[1]-V['side'].b[0]
    for r in(.006,.010,.016,.025,.04):
        g=np.linspace(-1,1,15)*r*ln;X,Z=np.meshgrid(p[0]+g,p[1]+g);X,Z=X.ravel(),Z.ravel();k=(s.look(I,X,Z)>.9)&(X>s.b[0])&(X<s.b[1])&(Z>s.b[2])&(Z<s.b[3])
        if k.sum()>=20: break
    if not k.any(): return '#8a7a62'
    c=s.look(s.im,X[k],Z[k]);h=c.max(1)-c.min(1);return hx(np.median(c[h>=np.median(h)],0))
def iris(V,K):
    """the colour of the eye, from the large front picture"""
    P=V.get('headfront') or V['front'];r=.5*K['eye_width'];g=np.linspace(-.7,.7,31)*r;X,Z=np.meshgrid(K['eye_x']+g,K['eye'][1]+g);c=P.look(P.im,X.ravel(),Z.ravel());l=c.max(1);s=(c.max(1)-c.min(1))/np.maximum(l,.05);k=(l>.12)&(s>=np.percentile(s[l>.12],55)) if (l>.12).sum()>20 else l>=0;return hx(np.median(c[k],0)*1.15)
