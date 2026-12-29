"""figure.json -> solid pieces. A piece is one closed thing of one material: a body, a pair of glasses, an apron, a rivet."""
import numpy as np, math, json, copy, time, hashlib, os
import sdf as S
from sdf import A,norm
class Bad(Exception): pass
CODE=''.join(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),f)).read() for f in('sdf.py','make.py','depth.py','human.py','pics.py','lids.py','anime.py','loops.py','locks.py','cloth.py','hands.py','bust.py'))+open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'pmap.py')).read().split('\ndef edge_on')[0];CODE=hashlib.md5(CODE.encode()).hexdigest()
DIR=dict(front=(0,1,0),back=(0,-1,0),left=(-1,0,0),right=(1,0,0),top=(0,0,-1),under=(0,0,1)) # the way one looks; left = the figure's own left = +x
def vec3(v): return [v]*3 if np.isscalar(v) else v
def alike_(a,b):
    """is it the same thing at (nearly) the same height in both pictures. Small things (a tooth) are often drawn a little higher or lower"""
    (a0,a1),(b0,b1)=a,b;h,g=a1-a0,b1-b0;return (min(a1,b1)-max(a0,b0))/(max(a1,b1)-min(a0,b0))>.3 or max(h,g)<.3 and .35<h/max(g,1e-6)<2.9 and abs(a0+a1-b0-b1)/2<.2
class Union:
    """shapes melted together one after the other"""
    reach=.03 # how far out its distance must be exact. What melts into it needs more than its melt, else the melted place gets a step
    def __init__(s): s.L=[];s.lo=None;s.hi=None
    def add(s,sh,op='add',k=0.):
        f,lo,hi=sh;s.L.append((f,op,k,A(lo)-k,A(hi)+k))
        if op=='add': s.lo=A(lo) if s.lo is None else np.minimum(s.lo,lo);s.hi=A(hi) if s.hi is None else np.maximum(s.hi,hi)
    def __call__(s,p):
        d=np.full(len(p),9.,np.float32)
        for f,op,k,lo,hi in s.L:
            far=np.linalg.norm(np.maximum(np.maximum(lo-p,p-hi),0),axis=1);near=far<max(s.reach,k*1.25+.01) if len(s.L)>1 else np.ones(len(p),bool) # exact only close by, else the distance to its box is good enough
            e=far.copy()
            if near.any(): e=e.astype(np.float32);e[near]=f(p[near])
            if op=='add': d=S.smin(d,e,k)
            elif op=='cut': d=S.smax(d,-e,k)
            elif op=='keep': d=S.smax(d,e,k)
            elif op=='groove': # a soft line pressed in, k = depth
                d=d+k*np.exp(-np.maximum(e,0)**2/(2*(.35*k+.004)**2))
        return d.astype(np.float32)
def mirrored(s,pairs=()):
    """the same thing on the other side"""
    s=copy.deepcopy(s);sd=s.get('seen') in('left','right');F=lambda p:list(p) if sd and len(p)==2 else [-p[0],*p[1:]] # seen from the side, the first number is y and stays
    for k in('on','over'): # what it lies on is mirrored too
        if isinstance(s.get(k),(str,list)) and pairs: s[k]=[n+' R' if n in pairs else n[:-2] if n.endswith(' R') else n for n in([s[k]] if isinstance(s[k],str) else s[k])]
    for k in('at','from','to','way'):
        if k in s: s[k]=F(s[k])
    for k in('points','outline','line','path'):
        if k in s: s[k]=[F(p) for p in s[k]]
    if 'guides' in s: s['guides']=[[F(p) for p in h] for h in s['guides']]
    if 'holes' in s: s['holes']=[[F(p) for p in h] for h in s['holes']]
    if 'turn' in s: a,b,c=s['turn'];s['turn']=[a,-b,-c]
    if 'tilt' in s: a,b,c=s['tilt']['turn'];s['tilt']=dict(turn=[a,-b,-c],at=F(s['tilt']['at']))
    if 'normal' in s: s['normal']=F(s['normal'])
    if s.get('up'): s['up']=F(s['up'])
    if 'rings' in s: s['rings']=[[r[0],-r[2],-r[1],r[3],r[4]] for r in s['rings']]
    if 'x' in s: s['x']=[-s['x'][1],-s['x'][0]]
    if 'traced' in s and (s['traced'].get('view')!='side' or 'part' in s['traced']): s['traced']['flip']=not s['traced'].get('flip')
    if s.get('type') in('slab','hull'): s['flip']=not s.get('flip')
    if s.get('type')=='measured' and 'of' in s: s['other']=not s.get('other')
    if s.get('seen') in('left','right'): s['seen']=dict(left='right',right='left')[s['seen']]
    if 'twist' in s: s['twist']=-s['twist']
    return s
class Figure:
    def __init__(s,js,pics=None): s.js=js;s.pics=pics;s.F={};s.P=[];s.err=[]
    # ---- finding places on what is there already
    def on(s,names,bare=False):
        L=[names] if isinstance(names,str) else names
        for n in L:
            if n not in s.F: raise Bad(f'"{n}" is not built yet. It must stand before this piece')
        G=[(getattr(s.F[n],'bare',None) or s.F[n]) if bare else s.F[n] for n in L];f=(lambda p:np.min([g(p) for g in G],0)) if len(G)>1 else G[0];return f,np.min([g.lo for g in G],0),np.max([g.hi for g in G],0)
    def land(s,names,at,seen='front'):
        """[across, up] seen from one side -> place on the surface, and the way it faces. [x,y,z] -> the nearest place"""
        f,lo,hi=s.on(names);at=np.atleast_2d(np.asarray(at,float))
        if at.shape[1]==3:
            p=A(at)
            for _ in range(24): p=p-f(p)[:,None]*S.grad(f,p)*.9
            return p,S.grad(f,p,.004)
        D=A(DIR[seen]);o=np.zeros((len(at),3),np.float32);i=1 if seen in('left','right') else 0;j=1 if seen in('top','under') else 2;o[:,i]=at[:,0];o[:,j]=at[:,1];o=o-D*(np.abs(np.r_[lo,hi]).max()+.5);p,ok=S.cast(f,o,np.tile(D,(len(o),1)))
        if not ok.all():
            b=np.where(~ok)[0]
            for q in b: # beside it: the nearest place of the outline
                r=A(at[q]);t=np.linspace(lo[1 if i==0 else 0],hi[1 if i==0 else 0],60) if j==2 else np.linspace(lo[2],hi[2],60);c=np.zeros((60,3),np.float32);c[:,i]=r[0];c[:,j]=r[1];c[:,3-i-j]=t;e=f(c);m=int(np.argmin(e));
                if e[m]>.12: raise Bad(f'the place {[round(float(z),3) for z in at[q]]} is not on "{names}" seen from the {seen}')
                p[q]=s.land(names,c[m][None])[0][0]
        return p,S.grad(f,p,.004)
    def frame(s,n,up=(0,0,1)):
        n=norm(n);u=A(up);u=u if abs(n@u)<.95 else A([0,-1,0]);Z=norm(u-n*(u@n));return norm(np.cross(Z,n)),Z # X to the right seen from outside
    def lineof(s,q):
        """the middle line of a tube, finely divided"""
        Q=q['points']
        if q.get('on') and (len(Q[0])==2 or q.get('hug')): p,n=s.land(q['on'],Q,q.get('seen','front'));l=q.get('lift',0.);Q=p+n*np.interp(np.linspace(0,1,len(Q)),np.linspace(0,1,len(np.atleast_1d(l))),np.atleast_1d(l))[:,None]
        return A(S.spline(np.asarray(Q,float),q.get('steps') or max(8,min(60,len(Q)*7)),q.get('closed',False)))
    # ---- one shape
    def shape(s,q):
        if 'tilt' in q: # any shape turned as a whole round a point: {turn:[..], at:[x,y,z]}
            c=A(q['tilt']['at']);R=S.turnm(q['tilt']['turn']);f,lo,hi=s.shape({k:v for k,v in q.items() if k!='tilt'});K=A([[x,y,z] for x in(lo[0],hi[0]) for y in(lo[1],hi[1]) for z in(lo[2],hi[2])]);K=(K-c)@R.T+c
            return (lambda p:f(A((p-c)@R+c))),A(K.min(0)),A(K.max(0))
        if 'of' in q: q=dict({k:v for k,v in q.items() if k!='of'},part=q['of'])
        elif 'part' in q: # only some stretches of a line: [[from,to],...] from 0 to 1
            f,lo,hi=s.shape({k:v for k,v in q.items() if k!='part'});C=s.lineof(q);L=np.linspace(0,1,len(C));TT=A(np.gradient(C,axis=0));TT=norm(TT);ln=float(np.linalg.norm(np.diff(C,axis=0),axis=1).sum())
            def g(p):
                i,t,d=S.nearest(p,C);a=L[i]*(1-t)+L[i+1]*t;m=np.full(len(p),9.,np.float32)
                for x,y in q['part']: m=np.minimum(m,np.maximum(x-a,a-y)*ln)
                return np.maximum(f(p),m)
            return g,lo,hi
        if 'knit' in q: # stitches: {wide: one column, high: one row, deep, way: along | round, columns}
            k=q['knit'];b={a:v for a,v in q.items() if a!='knit'};f,lo,hi=s.shape(b);dp=k.get('deep',k['wide']*.22)
            if q['type']=='rings':
                R=np.asarray(q['rings'],float);z=np.linspace(R[0,0],R[-1,0],200);W=np.stack([S.curve(z,R[:,0],R[:,i]) for i in range(1,5)],1);cx,cy=(W[:,0]+W[:,1])/2,(W[:,2]+W[:,3])/2;rx,ry=(W[:,1]-W[:,0])/2,(W[:,3]-W[:,2])/2;ar=np.r_[0,np.cumsum(np.hypot(np.diff(z),np.diff((rx+ry)/2)))];N=k.get('columns') or max(4,round(math.pi*float((rx+ry).max())/k['wide']))
                uv=lambda p:(np.arctan2((p[:,0]-np.interp(p[:,2],z,cx))/np.interp(p[:,2],z,rx),-(p[:,1]-np.interp(p[:,2],z,cy))/np.interp(p[:,2],z,ry))/(2*math.pi)*N,np.interp(p[:,2],z,ar)/k['high'])
            else:
                C=s.lineof(q);T_,S_,U_=S.frames(C,q.get('up'));L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))];r=float(np.max(q['r']));fl=float(np.max(q.get('flat',1.)));rd=k.get('way')=='round'
                if rd: nu=max(1,round(L[-1]/k['wide']));nv=max(3,round(2*math.pi*r*(1+fl)/2/k['high']))
                else: nv=max(1,round(L[-1]/k['high']));nu=k.get('columns') or max(3,round((2*r if fl<.6 else 2*math.pi*r)/k['wide']))
                def uv(p):
                    i,t,d=S.nearest(p,C);t_=t[:,None];w=p-(C[i]*(1-t_)+C[i+1]*t_);x=(w*(S_[i]*(1-t_)+S_[i+1]*t_)).sum(1);y=(w*(U_[i]*(1-t_)+U_[i+1]*t_)).sum(1);a=(L[i]*(1-t)+L[i+1]*t)/L[-1];o=(x/r/2+.5) if fl<.6 else np.arctan2(y/fl,x)/2/math.pi
                    return (a*nu,o*nv) if rd else (o*nu,a*nv)
            return S.knitted(f,lo,hi,uv,dp)
        t=q.get('type')
        if t=='rope':
            Q=q['points']
            if q.get('on'):
                sn=q.get('seen','front')
                if len(Q[0])==2 or q.get('hug'): p,n=s.land(q['on'],Q,sn);l=q.get('lift',0.);Q=p+n*np.interp(np.linspace(0,1,len(Q)),np.linspace(0,1,len(np.atleast_1d(l))),np.atleast_1d(l))[:,None]
            return S.rope(Q,q['r'],q.get('plies',3),q.get('pitch'),q.get('steps'),q.get('closed',False),q.get('phase',0.))
        if t=='ball':
            r=np.array(vec3(q['size']),float)/2;c=q['at'];R=S.turnm(q['turn']) if 'turn' in q else None
            if len(c)==2: p,n=s.land(q['on'],c,q.get('seen','front'));c=p[0]+n[0]*r[1]*(2*q.get('out',.5)-1)
            return S.ellipsoid(c,r,R)
        if t in('tube','wire'):
            Q=q['points'];r=q.get('r',.01)
            if q.get('on') and len(Q[0])==2 or q.get('on') and q.get('hug'): p,n=s.land(q['on'],Q,q.get('seen','front'));o=np.interp(np.linspace(0,1,len(Q)),np.linspace(0,1,len(np.atleast_1d(q.get('lift',0.)))),np.atleast_1d(q.get('lift',0.)));Q=p+n*o[:,None]
            return S.tube(Q,r,q.get('flat',1.),q.get('up'),q.get('steps'),q.get('closed',False),q.get('twist',0.),q.get('straight',False))
        if t=='glasses':
            import pmap as PT
            O_=json.load(open(s.pics.d+'/parts.json'))['parts'];mine=lambda v:[(a_,p_) for a_,p_ in O_.items() if p_['item']==q['part'] and p_['view']==v];big=lambda v:max(mine(v),key=lambda e:e[1]['area'])
            if not mine('front') or not mine('side'): raise Bad(f'"{q["part"]}": glasses must be on the front map and on the side map')
            whole_=lambda v:q['part']+'.'+v[0];ff=PT.field(s.pics,dict(part=whole_('front'),holes=True));fs=PT.field(s.pics,dict(part=whole_('side'),holes=True));F_=big('front')[1];S_=big('side')[1]
            def wire(f,u,z): # half the thickness of the wire: area by rim
                a_,b_=np.meshgrid(np.linspace(*u,500),np.linspace(*z,400));e=f(a_.ravel(),b_.ravel()).reshape(a_.shape);i_=e<0;d_=((u[1]-u[0])/500*(z[1]-z[0])/400)**.5;rim=(i_!=np.roll(i_,1,0)).sum()*(u[1]-u[0])/500+(i_!=np.roll(i_,1,1)).sum()*(z[1]-z[0])/400
                return float(np.clip(i_.sum()*(u[1]-u[0])/500*(z[1]-z[0])/400/max(rim*.785,1e-6),.006,.05))
            r=wire(ff,F_['u'],F_['z']);Y=np.linspace(*S_['u'],300);Z=np.linspace(*S_['z'],300);G=np.stack([fs(np.full(300,y),Z)<0 for y in Y]);H_=(F_['z'][1]-F_['z'][0]);tall=np.array([(Z[g].max()-Z[g].min()) if g.any() else 0. for g in G]);k_=np.flatnonzero(tall>.35*max(tall.max(),1e-6));yb=float(Y[k_.max()]) if len(k_) else float(Y[0]) # behind yb only the arm is left
            rows=[(Z[i],Y[np.flatnonzero(G[:,i])[0]],Y[np.flatnonzero(G[:,i]&(Y<=yb))[-1]]) for i in range(300) if (G[:,i]&(Y<=yb)).any()];rows=np.array(rows);mid=(rows[:,1]+rows[:,2])/2;kz,k0=np.polyfit(rows[:,0],mid,1);kz=float(np.clip(kz,-.35,.35));k0=float(np.median(mid-kz*rows[:,0]));ws=rows[:,2]-rows[:,1];zm=F_['z'][0]+H_/2;ws=float(np.median(ws[np.abs(rows[:,0]-zm)<H_*.2])) if (np.abs(rows[:,0]-zm)<H_*.2).any() else 0.
            xc=float(max(abs(F_['u'][0]),F_['u'][1]))*.55;ty=float(np.clip((ws-2*r)/H_,0,.45));yr=lambda z,x=None:k0+kz*z+(0. if x is None else ty*(np.sqrt(np.square(x)+.003)-xc)) # seen from the side the rims are ovals: that wide are they turned outwards
            f0,l0,h0_=s.on(q['on']);U=Union();a_=np.linspace(*F_['u'],160);b_=np.linspace(*F_['z'],90);XX,ZZ=np.meshgrid(a_,b_);w_=ff(XX.ravel(),ZZ.ravel())<0;X_,Z_=XX.ravel()[w_],ZZ.ravel()[w_] # so far forward that the rims clear the face
            C,ok=S.cast(f0,A(np.stack([X_,np.full(len(X_),l0[1]-.3),Z_],1)),np.tile(A([0,-1,0])*-1,(len(X_),1)));gap=np.where(ok,yr(Z_,X_)-(C[:,1]-r*1.1),-1.);push=float(np.clip(np.percentile(gap,90),0,.25));k0-=push
            rs=wire(fs,(yb,S_['u'][1]),S_['z']) if S_['u'][1]-yb>.05 else r
            def rims(p):
                e=ff(p[:,0],p[:,2]);h=r*np.sqrt(np.clip(1-(1-np.clip(-e/r,0,1))**2,0,1));return S.smax(e,np.abs(p[:,1]-yr(p[:,2],p[:,0]))-h,r*.3).astype(np.float32)
            yz=[yr(F_['z'][0]),yr(F_['z'][1])];U.add((rims,A([F_['u'][0]-.01,min(yz)-r-.01-ty*xc,F_['z'][0]-.01]),A([F_['u'][1]+.01,max(yz)+r+.01+ty*xc,F_['z'][1]+.01])))
            ya=np.array([y for y,g in zip(Y,G) if y>yb+.01 and g.any()])
            if len(ya)>4:
                za=np.array([Z[fs(np.full(300,y),Z)<0].mean() for y in ya]);xo=min(abs(F_['u'][0]),F_['u'][1])-r;y0=float(yr(za[0],xo));k_=ya>y0;ya,za=(ya[k_],za[k_]) if k_.sum()>4 else (ya,za);ys=np.r_[y0,ya];zs=np.r_[za[0],za]
                C,ok=S.cast(f0,A(np.stack([np.full(len(ys),h0_[0]+.3),ys,zs],1)),np.tile(A([-1,0,0]),(len(ys),1)));xs=np.maximum(np.where(ok,C[:,0]+rs*.8,0),xo*np.linspace(1,.9,len(ys)));n_=max(3,len(ys)//10)|1;xs=np.maximum(np.convolve(np.pad(xs,n_//2,mode='edge'),np.ones(n_)/n_,'valid'),xs-.004)
                P_=np.stack([xs,ys,zs],1);P_=np.concatenate([P_[:1],P_[1:-1:max(1,len(P_)//14)],P_[-1:]])
                for m_ in(1,-1):
                    B_=P_*[m_,1,1]
                    for p0,p1 in zip(B_[:-1],B_[1:]):
                        def rod(p,p0=p0,p1=p1): v_=p1-p0;t_=np.clip(((p-p0)@v_)/max(v_@v_,1e-9),0,1);return (np.linalg.norm(p-p0-t_[:,None]*v_,axis=1)-rs).astype(np.float32)
                        U.add((rod,A(np.minimum(p0,p1)-rs-.004),A(np.maximum(p0,p1)+rs+.004)))
            return U,U.lo,U.hi
        if t=='ring': # a round wire: middle, radius, wire thickness, which way it faces
            c=A(q['at']);
            if len(c)==2: p,n=s.land(q['on'],[c],q.get('seen','front'));c=p[0]+n[0]*q.get('lift',0.);N=n[0] if 'normal' not in q else A(q['normal'])
            else: N=A(q.get('normal',[0,-1,0]))
            X,Z=s.frame(N);R=vec3(q['radius'])[:2] if not np.isscalar(q['radius']) else [q['radius']]*2;a=np.arange(48)*math.pi/24;sq=q.get('square',2.);g=lambda v:np.sign(v)*np.abs(v)**(2/sq);P=c+np.outer(g(np.cos(a))*R[0],X)+np.outer(g(np.sin(a))*R[1],Z);w=S.turnm(q['turn']) if 'turn' in q else None
            if w is not None: P=(P-c)@w.T+c
            return S.tube(P,q['r'],q.get('flat',1.),norm(N) if q.get('flat',1.)!=1 else None,96,True)
        if t=='box':
            c=q['at'];R=S.turnm(q['turn']) if 'turn' in q else None
            if len(c)==2: p,n=s.land(q['on'],[c],q.get('seen','front'));X,Z=s.frame(n[0]);c=p[0]+n[0]*q.get('lift',q['size'][1]*.3);R0=A(np.stack([X,-n[0],Z],1));R=R0@R if R is not None else R0
            return S.box(c,q['size'],q.get('round',.004),R)
        if t=='blocks': return blocks(q)
        if t=='rings': return S.loft(q['rings'],q.get('square',2.))
        if t=='measured':
            if s.pics is None: raise Bad('no pictures to measure')
            R_=s.pics.rings(q);bu=None
            if q.get('bust'):
                import bust as BU
                try: bu=BU.measure(R_);R_=BU.rows(R_,bu)
                except ValueError as e: raise Bad(str(e))
            if q.get('rim'):
                import cloth as CL
                try: g=CL.body(s,q,R_)
                except ValueError as e: raise Bad(str(e))
                return BU.add(g,bu) if bu else g
            if bu: return BU.add(S.loft(R_,q.get('square',2.)),bu)
            if q.get('other'): R_=R_[:,[0,2,1,3,4]]*np.array([1,-1,-1,1,1])
            return S.loft(R_,q.get('square',2.))
        if t=='humanhand':
            import hands as HD
            return HD.field(s.pics,json.load(open(f'{s.pics.d}/parts.json')),q['item'],q['half'],q.get('sex','man'),say=lambda x:print(x,flush=True))
        if t=='fingerrings':
            import hands as HD
            return HD.bands(s.pics,json.load(open(f'{s.pics.d}/parts.json')),q['item'],q['hand'],q['half'],q.get('sex','man'),q['thick'],say=lambda x:print(x,flush=True))
        if t in('human','eyeballs'):
            import human as HM
            g=HM.field(s.pics,json.load(open(f'{s.pics.d}/parts.json')),q.get('sex','man'),q.get('beard',.02),say=lambda x:print(x,flush=True));return g[:3] if t=='human' else g[3]
        if t=='tucked': # the top of a leg goes up inside the body: nothing of it stands out there as a shelf with a ragged rim
            g,lo,hi=s.shape(dict(q['shape']))
            if q['into'] not in s.F: return g,lo,hi
            u=s.F[q['into']];z0=max(float(q['from']),float(u.lo[2])+.03) # below the end of the body there is nothing to hide in
            def f(p): p=np.asarray(p,np.float32);return S.smax(g(p),u(p)+.006-np.maximum(0,z0-p[:,2])*1.3,.02).astype(np.float32)
            return f,lo,hi
        if t=='joined': # same skin on both: it flows into the other piece with a hollow, as a leg into a belly. The hollow belongs to this piece, the rest of the other one stays hidden under itself
            g,lo,hi=s.shape(dict(q['shape']))
            if q['into'] not in s.F: return g,lo,hi
            u=s.F[q['into']];k=float(q['melt']);top=getattr(g,'top',None);tk=max(float(q['shape']['from']),float(u.lo[2])+.03) if q['shape'].get('type')=='tucked' else None # an arm flows into the body at the shoulder, not where it hangs beside the belly
            def f(p): # the other piece is asked only close to this one
                p=np.asarray(p,np.float32);a=np.asarray(g(p),np.float32);r=np.where(a>0,np.maximum(a-k*1.2,a*.45),a);n=(a>-1.5*k)&(a<2.2*k)
                if n.any():
                    b=a[n];c=np.maximum(S.smin(b,u(p[n])+.005,k),b-k*1.2)
                    if top is not None: w=np.clip((np.linalg.norm(p[n]-np.float32(top[0]),axis=1)-max(1.3*top[2],.25*top[1]))/(.25*top[1]),0,1);w=w*w*(3-2*w);c=c*(1-w)+r[n]*w
                    if tk is not None: c=np.maximum(c,u(p[n])+.005-np.maximum(0,tk-p[n][:,2])*1.3) # what was tucked in stays in, also after it flowed together
                    r[n]=c
                return r.astype(np.float32)
            return f,np.float32(lo)-k,np.float32(hi)+k
        if t=='footprint': # a sole: seen from the front and from the side it would be as wide as the toes and as long as the foot everywhere. It follows the boot above it
            g,lo,hi=s.shape(dict(q['shape']));B=[s.F[n] for n in q['under']];zt=float(q['top']);Z=np.linspace(zt+.004,zt+.09,7) if 'upto' not in q else np.linspace(.02,float(q['upto'])+.06,12);gr=float(q.get('out',.008))
            def f(p):
                p=np.asarray(p,np.float32);b=np.full(len(p),9.,np.float32)
                for z in Z:
                    r=p.copy();r[:,2]=z
                    for u in B: b=np.minimum(b,u(r))
                return S.smax(g(p),b-gr,.008).astype(np.float32)
            return f,lo,hi
        if t=='eyeball': # the balls that belong to the lids made in the piece it lies on
            import lids as LI
            n_=q['on'] if isinstance(q['on'],str) else q['on'][0]
            if n_ not in s.F or not getattr(s.F[n_],'eyes',{}).get(q['part']): raise Bad(f'"{n_}" has no lids for "{q["part"]}"')
            return LI.balls(s.F[n_].eyes[q['part']])
        if t=='loose':
            import locks as LK
            try: return LK.field(s.pics,json.load(open(f'{s.pics.d}/parts.json')),q['what'],say=lambda x:print(x,flush=True))
            except ValueError as e: raise Bad(str(e))
        if t=='anime':
            import anime as AN
            try: return AN.field(s.pics,json.load(open(f'{s.pics.d}/parts.json')),q['face'],say=lambda x:print(x,flush=True))
            except ValueError as e: raise Bad(str(e))
        if t=='loop':
            import loops as LO,json as J_
            if getattr(s.pics,'parts',None) is None: s.pics.parts=J_.load(open(s.pics.d+'/parts.json'))
            r_=LO.build(s,q)
            if r_ is None: # a wrongly coloured spot of the map: the piece is built without it
                print(f'  NOTE: the ring "{q.get("of") or q["part"]}" lies on nothing and is left out (a wrong spot in the map?)',flush=True);return None
            return r_
        if t in('bell','belltrim','hem','forearm','cuff','standing','within'):
            import cloth as CL
            try: return CL.hem(s,q) if t=='hem' else CL.cuff(s,q) if t=='cuff' else CL.standing(s,q) if t=='standing' else CL.within(s,q) if t=='within' else CL.forearm(s,q) if t=='forearm' else CL.shape(s,q)
            except ValueError as e: raise Bad(str(e))
        if t=='hang':
            import depth as DP
            return DP.hang(s.pics,q['front'],q['side'],q.get('thick',.02),bool(q.get('flip')),q.get('board',False))
        if t=='cutout':
            import depth as DP
            return DP.cutout(s.pics,q['front'],q['side'],q.get('rim',.4),bool(q.get('flip')),q.get('into'))
        if t in('rod','cage','disc','knob','coil','pot','balloon','beads'):
            import rods as RO
            try: return RO.build(s,q)
            except ValueError as e: raise Bad(str(e))
        if t=='turned':
            import depth as DP
            return DP.turned(s.pics,q['front'],q['side'],q.get('down',.12),q.get('up',0.))
        if t=='limb':
            import depth as DP
            return DP.limb(s.pics,q['front'],q['side'],q.get('up',0.),q.get('down',0.),bool(q.get('flip')),q.get('along'),q.get('into'),q.get('under'))
        if t=='droop':
            import depth as DP
            return DP.droop(s.pics,q['front'],q['side'],q.get('r',.055))
        if t=='lone':
            import depth as DP
            return DP.lone(s.pics,q['part'],bool(q.get('flip')))
        if t=='hull': # as wide as in the front picture and as deep as in the side picture, at every place. soft: how round the corners are, 0 to 1
            import pmap as PT
            if str(q['part']).split('.')[0]==str(q['side'] if isinstance(q['side'],str) else q['side'][0]).split('.')[0]:
                import depth as DP
                if DP.other(s.pics,q['part'],q['side']): return DP.lone(s.pics,q['part'],bool(q.get('flip')))
            fa,fb=dict(part=q['part'],mend=q.get('mend',.03)),dict(part=q['side'],mend=q.get('mend',.03));cm=dict(calm=150) if q.get('soft',.8)>=1 else {};a,b=PT.field(s.pics,dict(fa,**cm)),PT.field(s.pics,dict(fb,**cm));ca,cb=PT.across(s.pics,fa),PT.across(s.pics,fb);sg=-1. if q.get('flip') else 1.;pw=2.+(1-q.get('soft',.8))*8
            z0,z1=a.z;y0,y1=b.z;same=alike_((z0,z1),(y0,y1)) and q.get('match',True);zs=(lambda z:y0+(z-z0)/(z1-z0)*(y1-y0)) if same else (lambda z:z) # the side picture may show it a little higher or lower
            if not same: z0,z1=max(z0,y0),min(z1,y1)
            lo=np.array([min(a.u[0]*sg,a.u[1]*sg),b.u[0],z0]);hi=np.array([max(a.u[0]*sg,a.u[1]*sg),b.u[1],z1])
            blade=None;snout=q.get('snout')
            ball=q.get('soft',.8)>=1 and not q.get('flip')
            if ball: import depth as DP;eb=DP.core(s.pics,fb,.004,True)
            if snout: import depth as DP;ea,eb=DP.core(s.pics,fa,.004,True),DP.core(s.pics,fb,.004,True)
            if q.get('blade',str(q['part']).split('.')[0].rstrip('s') in('ear','horn_flap','fin','wing')) and a.u[0]*a.u[1]>0: # an ear is a leaf that sweeps outwards and back, not the block that both outlines allow
                import depth as DP
                ea,eb=DP.core(s.pics,fa,.004,True),DP.core(s.pics,fb,.004,True);so=1. if a.u[0]>0 else -1.
                def blade(x,z,y,Z): (e,h),(l,g)=ea(x,z),eb(y,Z);n_=np.sqrt(1/h**2+1/g**2);return np.abs(e*so/h-l/g)/n_-(.22*np.minimum(h,g)+.018)
            def f(p):
                x=p[:,0]*sg;Z=zs(p[:,2]);d=S.smax(a(x,p[:,2]),b(p[:,1],Z),.004);k=d<.02
                if blade and k.any(): d=np.array(d,np.float32);d[k]=S.smax(d[k],blade(x[k],p[k,2],p[k,1],Z[k]).astype(np.float32),.02)
                if k.any():
                    (u,h),(v,g)=ca(x[k],p[k,2]),cb(p[k,1],Z[k])
                    if ball: l_,g_=eb(p[k,1],Z[k]);v=np.where(l_>0,.5,1.)*np.abs(l_)/g_ # a ball of a nose grows out of the face: behind its middle it stays wide
                    r=((np.minimum(u,1.2)**pw+np.minimum(v,1.2)**pw)**(1/pw)-1)*np.minimum(h,g)*.8;d=np.array(d,np.float32);d[k]=np.maximum(d[k],r)
                if snout and k.any(): (e,h),(l,g)=ea(x[k],p[k,2]),eb(p[k,1],Z[k]);u_,v_=np.abs(e)/h,np.clip((g-l)/(2*g),0,1);d[k]=S.smax(d[k],(((u_**1.7+v_**1.7)**(1/1.7)-1)*np.minimum(h,g)*.8).astype(np.float32),.01) # widest where it leaves the face, narrow at its tip
                return d.astype(np.float32)
            return f,A(lo-.006),A(hi+.006)
        if t=='wrap': return s.wrap(q)
        if t=='mass': return s.mass(q)
        if t=='studs': # every separate small thing of an item, where the pictures show it: round ones become studs, others keep their outline
            import pmap as PT
            PT.mask(s.pics,q['part']+'.'+q.get('views','fsb')[0]) if False else None
            if getattr(s.pics,'parts',None) is None: s.pics.parts=json.load(open(s.pics.d+'/parts.json'))
            U=Union();hh=q['thick'];f0,l0,h0_=s.on(q['on']);gone=s.rods(q,U,f0)
            for vw,m in(('front',1),('back',1),('side',1),('side',-1)):
                if m<0 and not q.get('mirror_side',True) or vw=='side' and s.flat(q['on']): continue
                L=[(a,p) for a,p in s.pics.parts['parts'].items() if p['item']==q['part'] and p['view']==vw and a not in q.get('leave',[])]
                L=[(a,p) for a,p in L if a not in gone and not PT.edge_on(s.pics.parts,a)]
                if not L: continue
                d=A(dict(front=(0,-1,0),back=(0,1,0),side=(m,0,0))[vw]);i=1 if vw=='side' else 0;o=np.zeros((len(L),3),np.float32);o[:,i]=[p['mid'][0] for _,p in L];o[:,2]=[p['mid'][1] for _,p in L];o=o+d*(np.abs(np.r_[l0,h0_]).max()+.3);C,ok=S.cast(f0,A(o),np.tile(-d,(len(L),1)));N=S.grad(f0,C,.008)
                for (a,p),c,n,k in zip(L,C,N,ok):
                    if not k or n@d<q.get('facing',.4 if vw=='side' else .15): continue
                    w,h=p['u'][1]-p['u'][0],p['z'][1]-p['z'][0];X,Z=s.frame(n)
                    if max(w,h)<q.get('small',.045) and max(w,h)/min(w,h)<1.7 and p['full']>.6: r=(w+h)/4;U.add(S.ellipsoid(c+n*r*.12,[r,r*q.get('high',.75),r],A(np.stack([X,-n,Z],1))));continue
                    ff=PT.field(s.pics,dict(part=a,holes=True)) # a flat stiff thing (buckle) lying on the surface
                    def one(P,ff=ff,c=c,n=n,i=i,m=m):
                        e=ff(P[:,i],P[:,2]);t=(P-c)@n;hw=hh*(.35+.65*np.sqrt(np.clip(1-(1-np.clip(-e/min(hh*.8,ff.deep),0,1))**2,0,1)));return np.maximum(e,np.maximum(t-hw,-t-hh*.4)).astype(np.float32)
                    sp=(w+h)*.75;lo=np.minimum(c-sp,c+sp);hi=np.maximum(c-sp,c+sp);lo[i],hi[i]=p['u'];lo[2],hi[2]=p['z'];U.add((one,A(lo-.004),A(hi+.004)))
            if U.lo is None: raise Bad(f'no stud of "{q["part"]}" lies on {q["on"]}')
            return U,U.lo,U.hi
        if t=='slab': # the outline of a part from the pictures, given depth: {part, deep:[from,to]} along the way one looks. puff: rounded like a cushion over that width
            import pmap as PT
            f=PT.field(s.pics,q);v=f.view;i,j=(1,0) if v=='side' else (0,1);sg=-1. if q.get('flip') and i==0 else 1.;d0,d1=sorted(q['deep']);c=(d0+d1)/2;hw=(d1-d0)/2;pf=min(q.get('puff',0.),f.deep) if q.get('puff') else 0.;b=min(q.get('round',.004),hw*.9);al=PT.field(s.pics,dict(part=q['also'],mend=.02)) if q.get('also') else None;sj=-1. if q.get('flip') and j==0 else 1.
            def g(p):
                a=f(p[:,i]*sg,p[:,2]);h=hw
                if pf: e=np.clip(-a/pf,0,1);h=hw*np.sqrt(np.clip(1-(1-e)**2,0,1))*(1-q.get('edge',.15))+hw*q.get('edge',.15)
                if al is not None: # its outline from the other side as well, open towards the figure
                    m=sum(al.u)/2;u=p[:,j]*sj;u=np.maximum(u,m) if m>0 else np.minimum(u,m);a=S.smax(a,al(u,p[:,2]),b)
                return S.smax(a,np.abs(p[:,j]*sj-c)-h,b*2).astype(np.float32)
            lo=np.zeros(3);hi=np.zeros(3);U=sorted([f.u[0]*sg,f.u[1]*sg]);lo[i],hi[i]=U;D_=sorted([d0*sj,d1*sj]);lo[j],hi[j]=D_;lo[2],hi[2]=f.z;return g,A(lo-.006),A(hi+.006)
        if t=='plate':
            O=np.asarray(q['outline'],float);H=[np.asarray(h,float) for h in q.get('holes',[])]
            if q.get('on'):
                c=(O.min(0)+O.max(0))/2;p,n=s.land(q['on'],[c],q.get('seen','front'));N=norm(q['normal']) if 'normal' in q else n[0];D=A(DIR[q.get('seen','front')]);X,Z=s.frame(N);W=np.zeros((len(O),3));i=1 if q.get('seen') in('left','right') else 0;W[:,i]=O[:,0]-c[0];W[:,2]=O[:,1]-c[1];L=lambda V:np.stack([V@X/max(.3,abs(X[i])**2)*abs(X[i]) if False else V@X,V@Z],1);Hh=[]
                for h in H: w=np.zeros((len(h),3));w[:,i]=h[:,0]-c[0];w[:,2]=h[:,1]-c[1];Hh.append(L(w))
                return S.plate(L(W),p[0]+N*q.get('lift',q['thick']*.3),X,Z,q['thick'],q.get('round',.005),q.get('smooth',False),q.get('bend',0.),Hh)
            N=norm(q.get('normal',[0,-1,0]));X,Z=s.frame(N,q.get('up',[0,0,1]));return S.plate(O,q.get('at',[0,0,0]),X,Z,q['thick'],q.get('round',.005),q.get('smooth',False),q.get('bend',0.),H)
        if t=='star': # petals round a middle
            c=A(q['at']);N=norm(q.get('normal',[0,-1,0]));X,Z=s.frame(N);U=Union();a0=math.radians(q.get('start',90));n=q['count'];R=q['radius'];w=q['wide']
            for i in range(n): a=a0+i*2*math.pi/n;d=X*math.cos(a)+Z*math.sin(a);b=N*q.get('cup',0.);U.add(S.tube([c,c+d*R*.55+b*.4,c+d*(R-w*.5)+b],[w*.62,w*.6,w*.46]),k=w*q.get('melt',.5) if i else 0)
            U.add(S.ellipsoid(c,[w*.9]*3),k=w*.5);return U,U.lo,U.hi
        if t=='tufts': return s.tufts(q)
        if t=='stud': # a cut stone or nail head with flat sides
            if len(q['at'])==2 or q.get('on'): p,n=s.land(q['on'],[q['at']],q.get('seen','front'));c,N=p[0],n[0]
            else: c=A(q['at']);N=norm(q.get('normal',[0,-1,0]))
            X,Z=s.frame(N);R=q['size']/2;hh=q.get('high',R*.8);k=q.get('sides',8);an=np.arange(k)*2*math.pi/k+math.pi/k;D=A(np.outer(np.cos(an),X)+np.outer(np.sin(an),Z));sl=norm(D*hh+N*R)
            def f(p): w=p-c;return np.maximum(np.maximum((w@sl.T).max(1)-hh*R/math.hypot(hh,R),(w@D.T).max(1)-R*.93),-(w@N)-R*.5).astype(np.float32)
            return f,c-R*1.3-hh*.2,c+R*1.3+hh*.2
        if t=='strap': # a flat band along a line on a surface: wide, thick, lift
            P,n=s.land(q['on'],q['points'],q.get('seen','front'));C=A(S.spline(P,56,q.get('closed',False)));fs=s.on(q['on'])[0];no=norm(np.stack([np.interp(np.linspace(0,1,56),np.linspace(0,1,len(n)+(1 if q.get('closed') else 0)),np.r_[n[:,j],n[:1,j]] if q.get('closed') else n[:,j]) for j in range(3)],1))
            cl_=q.get('closed',False)
            def even(a,k): # the ends stay where they are
                for _ in range(k):
                    if cl_: a=a*.5+(np.roll(a,1,0)+np.roll(a,-1,0))*.25
                    else: a=a.copy();a[1:-1]=a[1:-1]*.5+(a[:-2]+a[2:])*.25
                return a
            no=norm(even(no,24)) # the edge of a sash or a ledge does not turn the band
            for _ in range(3): # always from outside: a coat is a thin shell, and its inside is as near as its outside
                tg=norm(np.gradient(C,axis=0));ac=norm(np.cross(tg,no));D_=C+no*.05;h=[]
                for e_ in(-.36,0.,.36):
                    E_=D_+ac*q['wide']*e_;t_=np.zeros(len(C),np.float32)
                    for _k in range(14): t_+=np.clip(fs(A(E_-no*t_[:,None])),-.01,.02)*.95
                    h.append(np.minimum(t_,.10)+(0. if e_==0 else .004)) # one side of it may sink in a little, not all of it
                t_=np.minimum(np.min(h,0),h[1]);t_=np.maximum(t_,h[1]-.03)
                for _k in range(12): t_=np.minimum(t_,even(t_,1)) # pulled tight: it bridges a hollow, it does not dive into it
                C=A(D_-no*t_[:,None]);C=A(even(C,1))
            nn=norm(even(norm(S.grad(fs,C,.02)+no*.6),8))
            C=C+nn*(q.get('lift',.004)+q['thick']/2);return S.band(C,nn,q['wide'],q['thick'],q.get('round',q['thick']*.35),q.get('stitch',0.))
        if t=='locks': return s.locks(q)
        if t=='curls': return s.curls(q)
        if t=='wear': return s.wear(q)
        raise Bad(f'there is no shape "{t}"')
    def curls(s,q):
        """snail-shell curls all over a form. on, size, count (spread evenly) or places [[x,y,z],...]; not: boxes [x0,x1,y0,y1,z0,z1] that stay free; clear: pieces to keep off; turns; high; strands"""
        g=np.random.default_rng(q.get('seed',1));f,lo,hi=s.on(q['on']);sz=q['size']
        if 'places' in q: P=A(q['places'])
        else:
            n=q['count'];i=np.arange(n)+.5;z=1-2*i/n;a=i*math.pi*(1+5**.5)+q.get('spin',0.);P=(lo+hi)/2+np.stack([np.cos(a)*np.sqrt(1-z*z),np.sin(a)*np.sqrt(1-z*z),z],1)*(hi-lo)/2
        P,N=s.land(q['on'],P);k=np.ones(len(P),bool)
        for b in q.get('not',[]): k&=~((P[:,0]>b[0])&(P[:,0]<b[1])&(P[:,1]>b[2])&(P[:,1]<b[3])&(P[:,2]>b[4])&(P[:,2]<b[5]))
        if 'clear' in q: k&=s.on(q['clear'])[0](A(P))>sz*.28
        U=Union();tn=q.get('turns',1.6);hg=q.get('high',.8);st=q.get('strands',7)
        def one(c,n,r,a0,d):
            X,Z=s.frame(n);B=A(np.stack([X,Z,n],1))
            def f1(p):
                w=(p-c)@B/r;e=w/A([1,1,hg]);l=np.linalg.norm(e,axis=1);rho=np.minimum(np.hypot(w[:,0],w[:,1]),1.2);ph=d*np.arctan2(w[:,1],w[:,0])+a0+tn*2*math.pi*np.sqrt(rho+.02);v=np.abs(np.sin(ph/2));fade=np.clip(rho*6,0,1)
                return ((l-1)*r*hg*.92+r*fade*(.17*(1-np.minimum(v*1.7,1))**1.5+.022*(1-np.abs(np.sin(ph*st/2))))).astype(np.float32)
            return f1,c-r*1.05,c+r*1.05
        for c,n in zip(P[k],N[k]): r=sz/2*g.uniform(.86,1.16);U.add(one(c+n*r*q.get('lift',.25),norm(n+A(g.normal(size=3))*.16),r,g.uniform(0,6.28),1 if g.random()<.5 else -1),k=sz*q.get('melt',.02))
        if U.lo is None: raise Bad('no curl is left: "not" or "clear" takes them all')
        return U,U.lo,U.hi
    def locks(s,q):
        """combed hair: guide lines, and count locks laid between them. "on": guides lie on that surface (then lift). ends: 0..1 how ragged the tips are"""
        g=np.random.default_rng(q.get('seed',1));G=[S.spline(np.asarray(k,float),12) for k in q['guides']]
        if q.get('on'):
            for i,k in enumerate(q['guides']):
                if len(k[0])==2: G[i]=S.spline(s.land(q['on'],k,q.get('seen','front'))[0],12)
        G=np.stack(G);n=q['count'];U=Union();W_=q['wide'];f=s.on(q['on'])[0] if q.get('on') else None;lay=q.get('layers',1);mid=G.reshape(-1,3).mean(0) if 'from' not in q else np.asarray(q['from'],float);prof=np.interp(np.linspace(0,1,12),[0,.15,.55,.85,1],q.get('shape',[.7,1,1,.6,.04]))
        for l in range(lay):
            for i in range(n):
                u=np.clip((i+.5*(l%2)+g.uniform(-.2,.2))/max(1,n-1),0,1)*(len(G)-1);a=min(int(u),len(G)-2);C=G[a]*(1-(u-a))+G[a+1]*(u-a);e=1-q.get('ends',.12)*g.uniform(0,1)-l*q.get('step',.12);t=np.linspace(0,e,12);C=np.stack([np.interp(t,np.linspace(0,1,12),C[:,j]) for j in range(3)],1)
                w=W_*g.uniform(.8,1.2)
                if f: P=A(C);[P:=P-f(P)[:,None]*S.grad(f,P,.004) for _ in range(3)];nn=S.grad(f,P,.02)
                else: P=A(C);T=norm(np.gradient(P,axis=0));o=P-A(mid);nn=norm(o-T*(o*T).sum(1,keepdims=True))
                P=P+nn*(q.get('lift',w*.15)+l*w*q.get('pile',.22)+g.uniform(0,.12)*w)[...,None] if np.ndim(q.get('lift',0)) else P+nn*(q.get('lift',w*.15)+l*w*q.get('pile',.22)+g.uniform(0,.12)*w)
                P=P+np.cross(nn,norm(np.gradient(P,axis=0)))*(np.sin(np.linspace(0,1,12)*3.1+g.uniform(0,6))*w*q.get('wave',.15))[:,None]
                if q.get('flick'): P=P+nn*(np.linspace(0,1,12)[:,None]**2.5*q['flick']*g.uniform(.3,1.2))
                U.add(S.lock(P,nn,w*prof/2,q.get('flat',.5)),k=q.get('melt',w*.06))
        return U,U.lo,U.hi
    def tufts(s,q):
        """locks of fur or hair with pointed ends, standing in rows along a line"""
        g=np.random.default_rng(q.get('seed',1));P=np.asarray(q['points'],float);n=q['count'];cl=q.get('closed',False);C=S.spline(P,n+(1 if cl else 0),cl)[:n];W=A(q.get('way',[0,0,-1]));mid=C.mean(0);U=Union();rows=q.get('rows',1);ln,wd=q['length'],q['wide'];ou=q.get('out',.25);T=np.gradient(C,axis=0) if not cl else (np.roll(C,-1,0)-np.roll(C,1,0));step=np.linalg.norm(np.diff(C,axis=0),axis=1).mean()
        for r in range(rows):
            for i in range(n):
                c=C[i]+T[i]/np.linalg.norm(T[i])*step*(.5*(r%2)+g.uniform(-.2,.2));o=norm(c-mid) if 'from' not in q else norm(c-A(q['from']));o=norm(o-W*(o@W));c=c-W*q.get('gap',ln*.4)*r+o*q.get('over',wd*.25)*r;L_=ln*g.uniform(.75,1.2);sd=np.cross(W,o)*g.uniform(-.3,.3)*L_
                w=wd*g.uniform(.8,1.15);U.add(S.tube([c-o*w*.3,c+W*L_*.45+o*ou*L_*.7,c+W*L_+o*ou*L_*q.get('hook',.6)+sd],[w*.42,w*.5,w*.03],q.get('flat',.55),o,14),k=q.get('melt',wd*.12))
        return U,U.lo,U.hi
    def mass(s,q):
        import pmap as PT,depth as DP
        it=q['part'];names=[q['on']] if isinstance(q['on'],str) else q['on'];ev=(2,5,11,23,11,5,2);f0,l0,h0=s.on(names)
        fa,fb=[dict(part=f'{it}.{v}',mend=.01) for v in 'fs'];a,b=PT.field(s.pics,fa),PT.field(s.pics,fb);ca,cb=[DP.core(s.pics,g) for g in(fa,fb)];pw=2.+(1-q.get('soft',.9))*8
        lo=np.array([a.u[0],b.u[0],max(a.z[0],b.z[0])]);hi=np.array([a.u[1],b.u[1],min(a.z[1],b.z[1])]);V=[];N=260
        T_=PT.table(s.pics.d.rstrip('/').split('/')[-1]);on_=PT.lies_on(T_);kd={t[1]:t[3].split()[0] for t in T_};nm=[t[1] for t in T_ if t[0]==1];cl={n[:-2] if n[-2:] in(' L',' R') else n for n in names}
        for _ in range(4): cl|={a_ for a_,l_ in on_.items() if set(l_)&cl and kd[a_] not in('solid','mass','plate') and a_!=it}
        def veil(v): # where that picture shows something that merely hides this one, it says nothing about it
            import os
            p_=f'{s.pics.d}/map/{v}1.npy'
            if not os.path.exists(p_): return lambda u,z:np.zeros(len(u),bool)
            Lb=np.load(p_);ht=lambda a_:max([p['z'][1]-p['z'][0] for p in s.pics.parts['parts'].values() if p['item']==a_] or [0]);M=(Lb>0)&~np.isin(Lb,[nm.index(a_)+1 for a_ in cl|{it}|{b_ for b_ in nm if ht(b_)<.3} if a_ in nm]);x0_,x1_,z0_,z1_=s.pics.box('dressed',v);return lambda u,z:M[np.clip(((z1_-z)/(z1_-z0_)*M.shape[0]).astype(int),0,M.shape[0]-1),np.clip(((u-x0_)/(x1_-x0_)*M.shape[1]).astype(int),0,M.shape[1]-1)]
        for vw,d in(('front',(0,-1,0)),('left',(1,0,0)),('right',(-1,0,0)),('back',(0,1,0))): # what is seen of it, and how far the pieces below come out there
            v='side' if vw in('left','right') else vw;L=[k for k,p in s.pics.parts['parts'].items() if p['item']==it and p['view']==v]
            if not L: continue
            i=1 if v=='side' else 0;d=A(d);see=PT.field(s.pics,dict(part=L,holes=True));l=np.minimum(l0,lo);h=np.maximum(h0,hi);U,Z_=np.meshgrid(np.linspace(l[i],h[i],N),np.linspace(l[2],h[2],N));o=np.zeros((N*N,3),np.float32);o[:,i]=U.ravel();o[:,2]=Z_.ravel();o+=d*(np.abs(np.r_[l0,h0]).max()+.3)
            C,ok=S.cast(f0,o,np.tile(-d,(N*N,1)));D=np.where(ok,C@d,0.).reshape(N,N).astype(np.float32);K=ok.reshape(N,N);K0=K
            for _ in range(N): # beside the pieces: as far out as at their rim
                if K.all(): break
                for r,ax in((1,0),(-1,0),(1,1),(-1,1)): k=~K&np.roll(K,r,ax);D[k]=np.roll(D,r,ax)[k];K=K|k
            V.append((vw,d,i,see,D,l,h,K0,veil(v)))
        def out(p,W_): # above 0 where the picture shows something else and p stands before it
            vw,d,i,see,D,l,h,K0,vl=W_;x=np.clip((p[:,i]-l[i])/(h[i]-l[i])*(N-1),0,N-1.01);y=np.clip((p[:,2]-l[2])/(h[2]-l[2])*(N-1),0,N-1.01);x0,y0=x.astype(int),y.astype(int);u,w=x-x0,y-y0
            e=(D[y0,x0]*(1-u)+D[y0,x0+1]*u)*(1-w)+(D[y0+1,x0]*(1-u)+D[y0+1,x0+1]*u)*w;return np.where(vl(p[:,i],p[:,2]),-.05,see(p[:,i],p[:,2])),p@d-e,K0[y0,x0]
        if q.get('strands'):
            import hairlocks as ST
            def loose(p): # single curls at the rim: as thick as they are wide
                w=.05*np.sin(p[:,2]*11)+.03*np.sin(p[:,2]*27+1);(u,h),(v,g)=ca(p[:,0]+w,p[:,2]),cb(p[:,1]+w,p[:,2]);a_v,b_v=a(p[:,0],p[:,2]),b(p[:,1],p[:,2]);ra,rb=[np.clip(-q_,0,.02)*1.1+.007 for q_ in(a_v,b_v)];return np.maximum(S.smax(a_v,b_v,.02),np.minimum(v-ra,u-rb)).astype(np.float32) # not in one straight seam
            g_,lo_,hi_=ST.build(s,dict(q,body=sorted(cl)),V,out,lo,hi,q.get('soft',.9),loose,say=lambda x:print(x,flush=True));tp=lambda n_:max([p['z'][1] for p in s.pics.parts['parts'].values() if p['item']==n_] or [-9]);it_=lambda n_:n_[:-2] if n_[-2:] in(' L',' R') else n_
            skull=[n_ for n_ in names if tp(it_(n_))<tp(it)];hat_=[n_ for n_ in names if n_ not in skull and kd.get(it_(n_)) in('round','turned','solid')];Q=[]
            if not skull or not hat_ or not s.pics.d.rstrip('/').endswith('_head'): return g_,lo_,hi_
            for v in('front','side'): # between the locks and the rim of a hat no bare skull looks out: above the skin that a picture shows there is a thin coat of hair, also up under the hat
                p_=f'{s.pics.d}/map/{v}1.npy'
                if not __import__('os').path.exists(p_): return g_,lo_,hi_
                Lb=np.load(p_);sk=np.isin(Lb,[nm.index(n_)+1 for n_ in nm if n_ in {it_(k_) for k_ in skull} or kd[n_]=='paint' or skull[0] in on_.get(n_,[]) and n_ not in(it,*map(it_,hat_)) and kd[n_]!='mass']);x0_,x1_,z0_,z1_=s.pics.box('dressed',v);h_=sk.shape[0];Q.append((np.where(sk.any(0),z1_-sk.argmax(0)/h_*(z1_-z0_),z0_),x0_,x1_))
            fs,ls,hs=s.on(skull)
            def with_cap(p):
                r=np.asarray(g_(p),np.float32);c0,c1=[np.take(t_,np.clip(((p[:,i_]-a_)/(b_-a_)*len(t_)).astype(int),0,len(t_)-1))-p[:,2] for (t_,a_,b_),i_ in zip(Q,(0,1))];c=np.maximum(c1,c0-np.maximum(0,p[:,1]-float(ls[1]+hs[1])/2)*8).astype(np.float32)+.012;k=c<.03 # behind the middle the front picture says nothing
                if k.any(): r=r.copy();r[k]=np.minimum(r[k],S.smax(fs(p[k])-.02,c[k],.015))
                return r
            return with_cap,np.minimum(lo_,ls-.03),np.maximum(hi_,hs+.03)
        def f(p):
            a_v,b_v=a(p[:,0],p[:,2]),b(p[:,1],p[:,2]);r=S.smax(a_v,b_v,.02);k=r<.02
            if k.any():
                P_=p[k];(u,h),(v,g)=ca(P_[:,0],P_[:,2]),cb(P_[:,1],P_[:,2]);e=np.array(r[k],np.float32);E_=(((u/h)**pw+(v/g)**pw)**(1/pw)-1)*np.minimum(h,g)*.8;ra,rb=[np.clip(-q_[k],0,.04)*1.2+.01 for q_ in(a_v,b_v)];e=np.maximum(e,np.minimum(E_,np.minimum(v-ra,u-rb)));F_=None # loose locks at the rim are as thick as they are wide, not walls
                for W_ in V:
                    s_,t_,hit=out(P_,W_);c=np.minimum(s_,t_+.014)
                    if W_[0]=='front': F_=np.where(hit,np.maximum(np.maximum(s_,-(t_+.03)),t_-.05),1.) # a lock on the skin, not a wall in front of it
                    elif F_ is not None and W_[0]=='right': c=np.minimum(c,F_) # the side picture shows the other side: what the front shows here stays
                    e=S.smax(e,c,.004)
                r=np.array(r,np.float32);r[k]=e
            if cap: r=np.minimum(r,cap(p))
            return r.astype(np.float32)
        cap=None;prt=s.pics.parts['parts'].values();top=lambda n_:max([p['z'][1] for p in prt if p['item']==n_] or [-9]);hats=[n_ for n_ in nm if kd[n_] in('turned','round','cutout','pot','solid','raised','flat','plate','mass','bell','board','hang') and n_!=it and n_ not in names and top(n_)>top(it)-.02]
        if not hats and s.pics.d.rstrip('/').endswith('_head'): # the skull never looks out between the hair and what stands on it (candles, horns): where no picture shows skin that high, there is hair
            Q=[]
            for v in('front','side'):
                p_=f'{s.pics.d}/map/{v}1.npy'
                if not __import__('os').path.exists(p_): break
                Lb=np.load(p_);sk=np.isin(Lb,[nm.index(n_)+1 for n_ in nm if n_ in names or kd[n_]=='paint' or n_ in('ears','ear')]);x0_,x1_,z0_,z1_=s.pics.box('dressed',v);h_=sk.shape[0];Q.append((np.where(sk.any(0),z1_-sk.argmax(0)/h_*(z1_-z0_),z0_),x0_,x1_))
            if len(Q)==2 and h0[2]>max(q_[0].max() for q_ in Q)+.02:
                def cap(p):
                    c=np.maximum(*[np.take(t_,np.clip(((p[:,i_]-a_)/(b_-a_)*len(t_)).astype(int),0,len(t_)-1))-p[:,2] for (t_,a_,b_),i_ in zip(Q,(0,1))]).astype(np.float32)+.01;r=np.maximum(c,h0[2]-.35*(h0[2]-l0[2])-p[:,2]);k=r<.03
                    if k.any(): r[k]=S.smax(f0(p[k])-.016,r[k],.02)
                    return r
                hi=np.maximum(hi,h0+.02);lo=np.array([min(lo[0],l0[0]-.02),min(lo[1],l0[1]-.02),lo[2]])
        return f,A(lo-.006),A(hi+.006)
    def flat(s,names): return any(c.get('type')=='cutout' for n in ([names] if isinstance(names,str) else names) if n in s.F for c in (getattr(s.F[n],'q',None) or {}).get('shapes',[]))
    def wrap(s,q):
        """a layer on other pieces whose outline comes from all pictures together: at every place those pictures count that look straight at it and can see it"""
        import pmap as PT
        g,t=q.get('gap',.002),q['thick'];names=[q['on']] if isinstance(q['on'],str) else q['on'];b=min(t*.45,.012)
        for n in names:
            if n in s.F: s.F[n].reach=max(s.F[n].reach,g+t+.045)
        f0,lo,hi=s.on(names,q.get('bare',False));V=[];flat=s.flat(names) and any(q['views'].get(v_) for v_ in('front','back'));ymid=float(lo[1]+hi[1])/2;on=q.get('items') or sorted({n[:-2] if n[-2:] in(' L',' R') else n for n in names}|{i_ for n in names if n in s.F for i_ in (getattr(s.F[n],'q',None) or {}).get('item','').split(',') if i_})
        dr=float(q.get('drape',0.)) # soft cloth laid over several things: it bridges the step between them, and its border is one calm line even where the pictures disagree
        if dr and len(names)>1:
            G_=[s.F[n] for n in names if n in s.F]
            def f0(p):
                d=G_[0](p)
                for h in G_[1:]: d=S.smin(d,h(p),dr)
                return d
        for vw,parts in q['views'].items(): # front, back, left, right -> its parts
            v='side' if vw in('left','right') else vw;F=PT.field(s.pics,dict(part=parts,holes=q.get('holes',False),mend=q.get('mend',.02),past=[*on,q['part']])) if parts else None;S_=PT.sight(s.pics,v,[*on,q['part']],True);V.append((dict(left=1,right=-1).get(vw,0),A(dict(front=(0,-1,0),back=(0,1,0),left=(1,0,0),right=(-1,0,0))[vw]),1 if v=='side' else 0,F,S_))
        def face(p,d_):
            n=S.grad(f0,p,.022);l_=np.linalg.norm(n,axis=1,keepdims=True)+1e-6;p=p-n/l_*np.clip(d_-g-t,-.1,.1)[:,None].astype(np.float32) # asked at the layer's own surface: else the answer jumps beside it, and the mesh gets holes
            if flat: # on a flat figure (cutout) the front picture tells the front half, the back picture the back half, right over the rim: the side picture of a flat thing shows only its edge
                ff,fb=(next((F for sd,d,i,F,_ in V if F and not i and d[1]*m_>0),None) for m_ in(-1,1));e=np.full(len(p),.12,np.float32)
                for F,k_ in((ff,p[:,1]<=ymid),(fb,p[:,1]>ymid)):
                    if F and k_.any(): e[k_]=np.minimum(F(p[k_,0],p[k_,2]),.12)
                return e
            n=np.c_[n[:,:2],n[:,2]*.25];n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-6;w0=np.zeros(len(p),np.float32);a0=np.zeros(len(p),np.float32);w1=w0.copy();a1=a0.copy()
            seen=np.zeros(len(p),np.float32) # how well a side picture sees this place: under an arm it does not
            for sd,d,i,F,S_ in V:
                if i: seen=np.maximum(seen,np.clip((n@d)*5,0,1)*S_(p[:,i],p[:,2]).astype(np.float32)*(np.clip(p[:,0]*sd/.03+1.,0,1) if sd else 1.))
            for sd,d,i,F,S_ in V:
                w=np.clip(n@d-.05,0,1)**3
                if not i and d[1]<0: w=w*3. # where two pictures disagree the front one counts
                if sd: w=w*np.clip(p[:,0]*sd/.03+1.,0,1) # the inner side of a leg or arm is seen by nobody from the side
                e=np.minimum(F(p[:,i],p[:,2]),.12) if F else np.full(len(p),.12,np.float32)
                if F and not i and any(v_[2] for v_ in V): # out at the flank, where no side picture helps, the outline of the front picture says 'just at the edge' and the layer tears: a little further in it knows
                    m_=(e<.015)&(np.abs(n[:,0])>.5)&(seen<.9)
                    if m_.any(): e=np.array(e);e[m_]=np.minimum(e[m_],e[m_]*seen[m_]+np.minimum(F(p[m_,0]-np.sign(n[m_,0])*.03,p[m_,2]),.12)*(1-seen[m_]))
                k=(w if i else np.maximum(w,.003*(n@d>-.25)))*S_(p[:,i],p[:,2]);w0+=k;a0+=k*e;w1+=w;a1+=w*e
            ok=w0>1e-3;e=np.where(ok,a0/np.maximum(w0,1e-6),np.where(w1>1e-4,a1/np.maximum(w1,1e-6),.12));u=[F(p[:,0],p[:,2]) for _,_,i,F,_ in V if F and not i]
            return (np.maximum(e,np.minimum.reduce(u)-.02-lax*np.clip((np.abs(n[:,0])-.6)/.3,0,1)) if u else e).astype(np.float32) # seen from the front or the back it is never wider than there
        lax=.1 if s.pics.d.rstrip('/').endswith('_head') and any(F and i for _,_,i,F,_ in V) else 0. # on the side of a head (sideburns) the side picture tells, the front one sees only the edge
        eyes_=None
        if getattr(s.pics,'openings',None) and q['part'] not in s.pics.openings: # nothing that lies on the skin hangs into an open eye
            import lids as LI
            eyes_=LI.free(s.pics)
        pf=q.get('puff',0.);ed=q.get('edge',float(np.clip(.007/max(t,1e-6),.2,1.))) # an edge thinner than that is lost between two dots
        def f(p):
            d=f0(p);r=np.maximum(d-g-t,-t-.01-d);k=r<.075 # its outline counts well beyond itself, because other layers may lie on it
            if k.any():
                dk=d[k];tt=t
                if dr:
                    pk=p[k];c=np.zeros(len(pk),np.float32);near=np.zeros(len(pk),bool);c0=face(pk,dk);c[:]=c0;near=np.abs(c0)<dr*1.6
                    if near.any():
                        a=c0[near]*2
                        for o_ in((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1),(.7,0,.7),(-.7,0,.7),(.7,0,-.7),(-.7,0,-.7)): P_=pk[near]+A(o_)*dr*.6;a=a+face(P_,f0(P_))
                        c[near]=a/12
                else: c=face(p[k],dk)
                if eyes_: c=S.smax(c,eyes_(p[k]),.004)
                if pf: e=np.clip(-c/pf,0,1);tt=t*(ed+(1-ed)*np.sqrt(np.clip(1-(1-e)**2,0,1)))
                r[k]=S.smax(np.maximum(dk-g-tt,-t*.6-dk),c,b*2 if not pf else b)
            return r.astype(np.float32)
        e=g+t+.01;lo,hi=lo-e,hi+e;Z=[F.z for _,_,_,F,_ in V if F]
        if not Z: raise Bad(f'"{q["part"]}" is on none of the maps')
        lo[2]=max(lo[2],min(z[0] for z in Z)-.012);hi[2]=min(hi[2],max(z[1] for z in Z)+.012);return f,lo,hi
    def wear(s,q):
        """a layer lying on other pieces: cloth, leather, a strap, plate armour. Follows the body and has real edges.
        gap: how far off the body, thick: how thick, smooth: how much it bridges hollows. Cut out by any of: z, x, y, outline (seen), path (strap)"""
        g,t=q.get('gap',.01),q['thick']
        for n in([q['over']] if isinstance(q['over'],str) else q['over']):
            if n in s.F: s.F[n].reach=max(s.F[n].reach,g+t+q.get('flare',0)+q.get('smooth',0.)*.3+.045)
        f0,lo,hi=s.on(q['over']);m=q.get('smooth',0.);names=[q['over']] if isinstance(q['over'],str) else q['over'];G=[s.F[n] for n in names]
        def base(p):
            if not m: return f0(p)
            d=G[0](p)
            for h in G[1:]: d=S.smin(d,h(p),m)
            return d
        b=q.get('round',min(t*.45,.012));cuts=[]
        if 'z' in q: z0,z1=q['z'];cuts.append(lambda p:np.maximum(z0-p[:,2],p[:,2]-z1))
        if 'x' in q: x0,x1=q['x'];cuts.append(lambda p:np.maximum(x0-p[:,0],p[:,0]-x1))
        if 'y' in q: y0,y1=q['y'];cuts.append(lambda p:np.maximum(y0-p[:,1],p[:,1]-y1))
        e=g+t+.01;lo,hi=lo-e,hi+e
        if 'outline' in q:
            seen=q.get('seen','front');i=1 if seen in('left','right') else 0;pf,a,c_=S.poly2(q['outline'],q.get('smooth_outline',False));Hf=[S.poly2(h,q.get('smooth_outline',False))[0] for h in q.get('holes',[])]
            def cut(p):
                w=p[:,[i,2]];d=pf(w)
                for h in Hf: d=np.maximum(d,-h(w))
                return d
            cuts.append(cut);lo[i]=max(lo[i],a[0]-.01);hi[i]=min(hi[i],c_[0]+.01);lo[2]=max(lo[2],a[1]-.01);hi[2]=min(hi[2],c_[1]+.01)
            if not q.get('through') and 'y' not in q and seen in('front','back'):
                ym=q.get('half',float((lo[1]+hi[1])/2));sg=1 if seen=='front' else -1;cuts.append(lambda p:sg*(p[:,1]-ym))
        if 'traced' in q: # cut to the shape the picture shows
            if s.pics is None: raise Bad('no pictures to trace')
            import pics as PI
            tq=q['traced'];tf=PI.trace(s.pics,tq,s.js['materials'],s.now);ti=1 if tq.get('view')=='side' else 0;fl_=-1. if tq.get('flip') and ti==0 else 1.;face=lambda p:tf(np.stack([p[:,ti]*fl_,p[:,2]],1));cuts.append(face)
            if 'part' in tq:
                import pmap as PT
                ff=PT.field(s.pics,tq);uu=sorted([ff.u[0]*fl_,ff.u[1]*fl_]);lo[ti]=max(lo[ti],uu[0]-.01);hi[ti]=min(hi[ti],uu[1]+.01);lo[2]=max(lo[2],ff.z[0]-.01);hi[2]=min(hi[2],ff.z[1]+.01);puff=min(q.get('puff',0.),ff.deep)
                if not q.get('through'):
                    oj=1-ti;om=q.get('half',float((lo[oj]+hi[oj])/2));osg=dict(front=1,back=-1,side=-1)[ff.view] if not(tq.get('flip') and ti==1) else 1;cuts.append(lambda p:osg*(p[:,oj]-om))
                fc=q.get('facing')
                if fc: # only where the surface looks towards this picture
                    dv=np.zeros(3,np.float32);dv[1-ti]=-osg;cuts.append(lambda p:((fc-S.grad(f0,p,.006)@dv)*.06).astype(np.float32))
        if 'path' in q:
            P=np.asarray(q['path'],float)
            if P.shape[1]==2: P=s.land(q['over'],P,q.get('seen','front'))[0]
            else:
                P=s.land(q['over'],P)[0]
            cl=q.get('closed',False)
            for _ in range(3): C=A(S.spline(P,72,cl));C=C-(base(C)[:,None])*S.grad(base,C);P=C[::3] if not cl else C[:-1:3]
            w=q['wide']/2;C=A(S.spline(P,80,cl));cuts.append(lambda p:S.nearest(p,C)[2]-np.sqrt(w*w+(g+t)**2)*1.);lo,hi=np.maximum(lo,C.min(0)-w-e),np.minimum(hi,C.max(0)+w+e)
        if 'z' in q: lo[2]=max(lo[2],q['z'][0]-.01);hi[2]=min(hi[2],q['z'][1]+.01)
        folds=q.get('folds');puff=locals().get('puff',0.);face=locals().get('face')
        def f(p):
            d=base(p);o=0.
            if folds: # soft pleats: count round the body, depth, and where they begin
                a=np.arctan2(p[:,0]-folds.get('x',0.),-(p[:,1]-folds.get('y',0.)));z=p[:,2];zt,zb=folds.get('from',hi[2]),folds.get('to',lo[2]);w=np.clip((zt-z)/(zt-zb+1e-6),0,1)**folds.get('grow',1.);o=folds['deep']*w*(np.sin(a*folds['count']+folds.get('wave',.6)*np.sin(z*9+a*2))*.7+.3*np.sin(a*folds['count']*2.3+1.7))
            fl=q.get('flare',0.)
            if fl: z=p[:,2];o=o+fl*np.clip((q.get('flare_from',hi[2])-z)/(q.get('flare_from',hi[2])-lo[2]+1e-6),0,1)**1.5
            if puff: e=np.clip(-face(p)/puff,0,1);tt=t*(q.get('edge',.2)+(1-q.get('edge',.2))*np.sqrt(np.clip(1-(1-e)**2,0,1)));r=np.maximum(d-(g+o)-tt,g+o-d)
            else: r=np.abs(d-(g+o)-t/2)-t/2
            for c in cuts: r=S.smax(r,c(p),b*2)
            return r
        if face and 'part' in q['traced']: # outside its outline there is nothing to work out
            g_=f
            def f(p):
                r=face(p);k=r<.018+b*2
                if k.any(): r=np.array(r,np.float32);r[k]=g_(p[k])
                return r.astype(np.float32)
        return f,lo,hi
    # ---- one piece
    def src(s,q):
        """what a traced piece depends on besides its numbers"""
        t=[h['traced'] for h in q.get('shapes',[]) if 'traced' in h];pt=[h for h in q.get('shapes',[]) if 'of' in h and h['type'] in('slab','measured','hull','studs','wrap','lids','eyeball') or 'part' in h.get('traced',{})]
        if any(h.get('type') in('lids','eyeball') for h in pt) and s.pics is not None: import lids as LI;return [os.path.getmtime(s.pics.d+'/parts.json'),LI.CODE]
        if pt and s.pics is not None: return [os.path.getmtime(s.pics.d+'/parts.json'),q.get('material') if t else 0]
        if not t or s.pics is None: return 0
        return [[os.path.getmtime(f"{s.pics.d}/{k.get('picture','dressed')}/{k.get('view','front')}.png"),s.pics.box(k.get('picture','dressed'),k.get('view','front'))] for k in t]+[q.get('material'),{k:[m.get(c) for c in('colour','dark','light')] for k,m in s.js['materials'].items()}]
    def key(s,q):
        """changes when the piece, or anything it lies on, changes"""
        dep=[]
        for c in q['shapes']:
            for k in('on','over'):
                if isinstance(c.get(k),(str,list)): dep+=[s.F[n].key for n in([c[k]] if isinstance(c[k],str) else c[k]) if n in s.F and n!='self']
        return hashlib.md5(json.dumps([{k:v for k,v in q.items() if k not in('paint','material','name')},dep,CODE,s.src(q)],sort_keys=True).encode()).hexdigest()
    def rods(s,q,U,f0):
        """whiskers, quills, long pins: thin things that the front and the side picture both show, as many here as there. They stand free: across from the front picture, depth from the side picture"""
        import pmap as PT
        P_=[(a,p) for a,p in s.pics.parts['parts'].items() if p['item']==q['part'] and a not in q.get('leave',[])];b_=s.pics.box('dressed','front');px=abs(b_[3]-b_[2])/PT.PIX;long=lambda p:max(p['u'][1]-p['u'][0],p['z'][1]-p['z'][0])>.12 and p['area']*px*px<.2*max(p['u'][1]-p['u'][0],p['z'][1]-p['z'][0])**2
        S_=sorted([a for a,p in P_ if p['view']=='side' and long(p)],key=lambda a:-s.pics.parts['parts'][a]['mid'][1]);gone=set()
        def line(a,n=12): # its middle line, from the inner (front) end outwards, and how thick it is
            M,v=PT.mask(s.pics,a);a0,a1,b0,b1=s.pics.box('dressed',v);h,w=M.shape;y,x=np.nonzero(M);X=np.stack([a0+(x+.5)*(a1-a0)/w,b1-(y+.5)*(b1-b0)/h],1).astype(float);c=X.mean(0);d=np.linalg.svd(X[::max(1,len(X)//4000)]-c,full_matrices=False)[2][0];t=(X-c)@d;g=np.linspace(t.min(),t.max(),n+1);L=np.array([X[(t>=i)&(t<=j)].mean(0) for i,j in zip(g[:-1],g[1:])]);L[0]+=(L[0]-L[1])*.4;L[-1]+=(L[-1]-L[-2])*.4
            k=abs(L[0,0])>abs(L[-1,0]) if v=='front' else L[0,0]>L[-1,0]
            return L[::-1] if k else L,len(X)*abs((a1-a0)*(b1-b0))/(w*h)/np.linalg.norm(np.diff(L,axis=0),axis=1).sum()/2
        for sd in(1,-1):
            F_=sorted([a for a,p in P_ if p['view']=='front' and long(p) and p['mid'][0]*sd>0],key=lambda a:-s.pics.parts['parts'][a]['mid'][1])
            if not F_ or len(F_)!=len(S_): continue
            for a,b in zip(F_,S_):
                (A_,r),(B_,_)=line(a),line(b);Q=np.stack([A_[:,0],B_[:,0],A_[:,1]],1);C,ok=S.cast(f0,A([[Q[0,0],-2.5,Q[0,2]]]),A([[0,1,0]]))
                if ok[0]: Q[:,1]+=(C[0,1]+.01-Q[0,1])*np.linspace(1,0,len(Q))**2 # its root sits in the skin
                R_=r*np.r_[np.full(len(Q)-3,1.),.92,.8,.6];Q=np.r_[Q[:1]+[0,.03,0],Q];U.add(S.tube(Q,np.r_[r,R_]));gone|={a,b}
        return gone
    def bent(s,U):
        """the face goes through the places that the front and the side picture both show"""
        import depth as D,pmap as PT
        P=D.places(s.pics.d,lambda v:s.pics.box('dressed',v),lambda K,A_:PT.nearest_label(K,A_,60));r=D.bend(U,U.lo,U.hi,P,lambda t:print('  '+t,flush=True)) if len(P) else None
        if r is None: return U
        V=Union();V.reach=U.reach;V.add(r);return V
    def build(s,q):
        s.now=q.get('material')
        U=Union();sh=q['shapes'];U.reach=max(U.reach,1.7*max([float(c.get('melt',q.get('melt',0.)) or 0) for c in sh[1:]]+[0.]));bare=None;bent=not(s.pics is not None and os.path.exists(f'{s.pics.d}/parts.json') and s.pics.d.rstrip('/').endswith('_head') and str(q.get('item','')).split(',')[0]=='face' and q.get('bend',True))
        for i,c in enumerate(sh):
            k=c.get('melt',q.get('melt',0.));op=c.get('op','add')
            if not bent and i and c.get('type') in('hull','lids'): U=s.bent(U);bent=True
            if c.get('type')=='lids': # sockets and lids in what the piece is so far
                import lids as LI
                E_=LI.fit(s.pics,c['of'],U,U.lo,U.hi,lambda t:print('>> '+t,flush=True),**{a:b for a,b in c.items() if a in('flat','size','lid')});V=Union();V.reach=U.reach;V.add(LI.socket(U,U.lo,U.hi,E_));V.eyes=dict(getattr(U,'eyes',{}),**{c['of']:E_});U=V;continue
            if bare is None and i and c.get('type')=='hull' and op=='add': bare=copy.copy(U);bare.L=list(U.L) # the piece without what stands out of it (a face without its nose)
            s.F['self']=copy.copy(U);s.F['self'].L=list(U.L) # "on": "self" = what this piece is so far
            for d in [c]+([mirrored(c)] if c.get('mirror') else []):
                h_=s.shape(d)
                if h_ is not None: U.add(h_,op,k)
        if U.lo is None: raise Bad('has no shape')
        if getattr(U,'eyes',None) and sh[-1].get('type')!='lids':
            import lids as LI
            for E_ in U.eyes.values(): U.add(LI.clear(s.pics,E_),'cut',.004)
        if not bent: U=s.bent(U)
        U.bare=bare;U.proud=[s.shape(c) for c in sh if c.get('type')=='hull'] if bare is not None else [];free=[] # solid things that the side picture shows a little higher or lower than the front picture: its outline does not count there
        if s.pics is not None and getattr(s.pics,'parts',None):
            import pmap as PT
            for c in sh:
                if c.get('type')!='hull' or not (c.get('of') or c.get('part')): continue
                a_=PT.field(s.pics,dict(part=c.get('of') or c['part'],mend=c.get('mend',.03))).z;b_=PT.field(s.pics,dict(part=c['side'],mend=c.get('mend',.03))).z
                if alike_(a_,b_) and max(abs(a_[0]-b_[0]),abs(a_[1]-b_[1]))>.02: free.append(s.shape(c)[0])
        if q.get('item') and q.get('outline',s.js.get('outline',True)) and s.pics is not None and getattr(s.pics,'parts',None): # nothing may stick out of the outline the pictures show
            import pmap as PT
            F=PT.field(s.pics,dict(all='front',calm=3));G=PT.field(s.pics,dict(all='side',calm=3)) if 'side' in s.pics.I['sets']['dressed'] else None;m=q.get('over_outline',.002)
            def rim(p):
                d=F(p[:,0],p[:,2])
                if not G: return (d-m).astype(np.float32)
                e=G(p[:,1],p[:,2])
                for h_ in free: e=np.minimum(e,np.maximum(h_(p),-.05))
                return (np.maximum(d,e)-m).astype(np.float32)
            lo,hi=U.lo,U.hi;U.add((rim,A([-9]*3),A([9]*3)),'keep',.004);U.lo,U.hi=lo,hi
        return U
    def all(s,say=print):
        s.pairs={q['name'] for q in s.js['pieces'] if q.get('mirror')}
        for q in s.js['pieces']:
            if q.get('off'): continue
            for i,d in enumerate([q]+([dict(q,name=q['name']+' R',shapes=[mirrored(c,s.pairs) for c in q['shapes']],flipped=True,**({'places':[[-a[0],*a[1:]] for a in q['places']]} if 'places' in q else {}))] if q.get('mirror') else [])):
                try:
                    for m,e in enumerate(copies(d)):
                        t=time.time();U=s.build(e);n=d['name'] if not m else f'{d["name"]} {m+1}';s.F[n]=U;U.q=e;U.name=n;U.key=s.key(e);e.get('hidden') or s.P.append(U)
                except Bad as e: s.err.append(f'"{d["name"]}": {e}')
                except KeyError as e: s.err.append(f'"{d["name"]}": {e} is missing')
                except (IndexError,ValueError,ZeroDivisionError,np.linalg.LinAlgError) as e: import traceback;traceback.print_exc();s.err.append(f'"{d["name"]}" could not be made and is left out ({str(e)[:120]}). Look at this item in map/parts-*.jpg: a stray spot (drop NAME.f2) or an item that no picture shows whole')
        return s
    def every(s):
        """distance to the whole figure"""
        def f(p):
            d=np.full(len(p),9.,np.float32)
            for U in s.P:
                far=np.linalg.norm(np.maximum(np.maximum(U.lo-p,p-U.hi),0),axis=1);k=far<np.minimum(d,.5)
                if k.any(): d[k]=np.minimum(d[k],U(p[k]))
            return d
        return f
def blocks(q):
    """a box made of cubes with bevelled edges and seams between them. from, to: two opposite corners; count: cubes across, deep, high (or lines: {x:[..],y:[..],z:[..]} = where the seams are); round: the bevel; turn; lean: [x,y] = how far the top is moved against the bottom"""
    a,b=np.minimum(q['from'],q['to']).astype(float),np.maximum(q['from'],q['to']).astype(float);c=(a+b)/2;cell=q.get('cell',.0628);n=q.get('count') or [max(1,round(float(w)/cell)) for w in b-a];r=q.get('round',.006);R=S.turnm(q['turn']) if 'turn' in q else None;le=np.r_[q.get('lean',[0,0]),0.];le[0]*=1. if q['from'][0]<=q['to'][0] else -1.;h=b[2]-a[2]
    E=[np.asarray(sorted([a[i],*(q.get('lines',{}).get('xyz'[i]) or np.linspace(a[i],b[i],n[i]+1)[1:-1]),b[i]]),float)-c[i] for i in range(3)]
    if q['from'][0]>q['to'][0] and q.get('lines',{}).get('x'): raise Bad('blocks with lines in x cannot be mirrored: give count')
    def f(p):
        w=p-c
        if R is not None: w=w@R
        w=w-np.outer(w[:,2]/h,le);d=np.empty_like(w)
        for i in range(3): e=E[i];k=np.clip(np.searchsorted(e,w[:,i])-1,0,len(e)-2);d[:,i]=np.abs(w[:,i]-(e[k]+e[k+1])/2)-(e[k+1]-e[k])/2-np.where(np.abs(w[:,i])<max(-e[0],e[-1])-(e[1]-e[0])*.4,.0004,0)+r
        return (np.minimum(d.max(1),0)+np.linalg.norm(np.maximum(d,0),axis=1)-r).astype(np.float32)
    m=np.linalg.norm(b-a)/2+np.abs(le).max() if R is not None else (b-a)/2+np.abs(le);return f,A(c-m-.004),A(c+m+.004)
def copies(q):
    """the same piece at more places: "places": [[x,z],...] on a surface"""
    if 'places' not in q: return [q]
    o=[]
    for a in q['places']:
        d=copy.deepcopy(q);del d['places']
        for c in d['shapes']: c['at']=list(a)
        o.append(d)
    return o
