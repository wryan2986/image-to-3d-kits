"""Moves, scales and reshapes the pieces of figure.json until the model lies on its pictures. Runs without Blender (only Blender's own Python).

How: every number of the figure is a knob. The model is drawn as a map of which piece is in front, in every view. Along every border
of that map the picture is searched, straight across the border, for the place where the same border really is (this material on this side, that one
on the other, or simply a strong line). That gives thousands of small pulls. All knobs are then solved together, each held to its first value
by a soft spring; knobs that lie close together prefer to move together, and left prefers to move like right."""
import sys,os,json,time,types,copy,math,subprocess,struct,pickle,selectors,signal,traceback,faulthandler
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));sys.modules.setdefault('bpy',types.ModuleType('bpy')) # pictures_on wants it, we do not use that part
os.environ.setdefault('VECLIB_MAXIMUM_THREADS','1') # its threads hang after a fork
import numpy as np,sdf as S,make as K,pics as P
from pictures_on import alike,lab
from sdf import A,norm
HERE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));CORES=int(os.environ.get('FIT_CORES',6))
S.many=lambda f,p,n=16000: f(p) if len(p)<=n else np.concatenate([f(p[i:i+n]) for i in range(0,len(p),n)]) # threads do not survive a fork
VIEW={'front':(0,1,1),'back':(0,1,-1),'side':(1,0,-1)} # across, depth, sign of depth (small = near)
D3={'front':A([0,1,0]),'back':A([0,-1,0]),'side':A([-1,0,0])} # the way one looks
def say(*a): print('>>',*a,flush=True)
def pmap(f,L,big=None,again=2):
    """f on all of L, on several cores. The children see everything that is there now. What a child cannot finish is tried again in a new one"""
    n=len(L);k=min(CORES,n)
    if not n: return []
    # never in this process, not even one: the mesher starts threads that do not live on in later children
    o=sorted(range(n),key=lambda i:-big(L[i])) if big else list(range(n));jr,jw=os.pipe();os.set_blocking(jw,False)
    for i in o[:8000]: os.write(jw,struct.pack('i',i)) # everyone takes the next job from here
    os.close(jw);sys.stdout.flush();ch={}
    for _ in range(k):
        r,w=os.pipe();pid=os.fork()
        if pid==0:
            try:
                os.close(r);faulthandler.disable()
                with os.fdopen(w,'wb') as h:
                    while True:
                        q=os.read(jr,4)
                        if len(q)<4: break
                        i=struct.unpack('i',q)[0];d=pickle.dumps((i,f(L[i])),5);h.write(struct.pack('q',len(d)));h.write(d);h.flush()
            except BaseException: traceback.print_exc()
            finally: os._exit(0)
        os.close(w);ch[r]=[pid,bytearray()]
    os.close(jr);R=[None]*n;ok=[False]*n;S_=selectors.DefaultSelector();[S_.register(r,selectors.EVENT_READ) for r in ch];t0=time.time()
    while S_.get_map():
        E=S_.select(5)
        if not E and time.time()-t0>45: break # something hangs
        for e,_ in E:
            t0=time.time();d=os.read(e.fd,1<<20);B=ch[e.fd][1];B+=d
            if not d: S_.unregister(e.fd)
            while len(B)>=8:
                m=struct.unpack('q',B[:8])[0]
                if len(B)<8+m: break
                i,x=pickle.loads(bytes(B[8:8+m]));R[i]=x;ok[i]=True;del B[:8+m]
    for r,(pid,_) in ch.items():
        os.close(r)
        if S_.get_map(): os.kill(pid,signal.SIGKILL)
        os.waitpid(pid,0)
    S_.close();miss=[i for i in range(n) if not ok[i]]
    if miss and again:
        for i,x in zip(miss,pmap(f,[L[i] for i in miss],None,again-1)): R[i]=x
    elif miss: raise RuntimeError(f'{len(miss)} jobs did not finish')
    return R
# ---------------------------------------------------------------- the model
PICS=None # the pictures, for shapes that are cut out of them
KEEP={} # finished pieces, so that only what changed is made again
class Model:
    def __init__(s,js,fine=1.,dot=.0042):
        """builds all pieces and their (coarse) surface points"""
        s.js=js;F=s.F=K.Figure(js,PICS);F.pairs={q['name'] for q in js['pieces'] if q.get('mirror')};s.N=[];s.I={};s.bad=[];late=[];needed=set();ky={};used=set()
        for q in js['pieces']: needed|=set(deps(q))
        for bi,q in enumerate(js['pieces']):
            if q.get('off'): continue
            for sd in((0,1) if q.get('mirror') else (0,)):
                d=q if not sd else dict(q,name=q['name']+' R',shapes=[K.mirrored(c,F.pairs) for c in q['shapes']],**({'places':[[-a[0],*a[1:]] for a in q['places']]} if 'places' in q else {}))
                for m,e in enumerate(K.copies(d)):
                    n=d['name'] if not m else f'{d["name"]} {m+1}';i=dict(name=n,q=e,key=hash((json.dumps(e['shapes'],sort_keys=True),tuple(ky.get(x) for x in deps(e)))),base=bi,flip=bool(sd),copy=m,hidden=bool(q.get('hidden')),mat=q['material'],hair=any(c['type'] in('locks','tufts') for c in q['shapes']),U=None);s.N.append(i);s.I[n]=i
                    if i['hair'] and q['name'] not in needed: late.append(i);continue
                    i['key']=hash((json.dumps({a:b for a,b in e.items() if a!='paint' and(a!='material' or any('traced' in c for c in e['shapes']))},sort_keys=True),tuple(ky.get(x) for x in deps(e))));ky[n]=i['key']
                    try: i['U']=F.F[n]=KEEP[i['key'],'U'] if (i['key'],'U') in KEEP else F.build(e);KEEP[i['key'],'U']=i['U']
                    except Exception as x: s.bad.append((n,str(x)))
        def surf(i):
            U=i['U']
            if U is None:
                if not i['hair']: return None
                try: U=F.build(i['q'])
                except Exception: return None
            if i['hidden']: return None
            for W in F.F.values(): W.reach=min(W.reach,.05)
            z=float((U.hi-U.lo).max());h=min(.014,max(z/30,.0035))/fine;v,f=S.mesh(U,U.lo,U.hi,h)
            if not len(v): return None
            v,f,_=S.islands(v,f)
            n=S.grad(U,v,.003);d=[np.linalg.norm(n[f[:,a]]-n[f[:,b]],axis=1) for a,b in((0,1),(1,2))];bend=float(np.mean([np.minimum(x,.5).sum() for x in d])/math.sqrt(len(f)));return cover(v,f,dot),n if i['hair'] else None,v if i['hair'] else None,bend
        t_=(dot,fine);R0=[KEEP.get((i['key'],t_)) for i in s.N];L=[i for i,r in zip(s.N,R0) if r is None];R=pmap(surf,L,lambda i:40 if i['hair'] else len(i['q']['shapes']))
        for i,r in zip(L,R): KEEP[i['key'],t_]=r or 0
        for i in s.N: used|={(i['key'],t_),(i['key'],'U')}
        [KEEP.pop(k) for k in list(KEEP)[:-900] if k not in used]
        for i in s.N: r=KEEP[i['key'],t_];i['bend']=r[3] if r else 0.;i['pts']=r[0] if r else np.zeros((0,3),np.float32);i['hv'],i['hn']=(r[2],r[1]) if r else (None,None)
        s.lo=np.min([i['pts'].min(0) for i in s.N if len(i['pts'])],0);s.hi=np.max([i['pts'].max(0) for i in s.N if len(i['pts'])],0)
    def draw(s,view,box,px,only=None):
        """which piece is in front, and how deep, on a grid over box (a0,a1,b0,b1)"""
        a,d,g=VIEW[view];a0,a1,b0,b1=box;w,h=int(math.ceil((a1-a0)/px)),int(math.ceil((b1-b0)/px));Z=np.full(w*h,1<<40,np.int64)
        for k,i in enumerate(s.N):
            p=i['pts']
            if not len(p) or only is not None and k not in only: continue
            u=((p[:,a]-a0)/px).astype(np.int64);v=((p[:,2]-b0)/px).astype(np.int64);ok=(u>=0)&(u<w)&(v>=0)&(v<h);np.minimum.at(Z,u[ok]*h+v[ok],(((g*p[ok,d]+8)*1e5).astype(np.int64)<<12)|k)
        Z=Z.reshape(w,h);e=Z>=1<<40;
        near=Z.copy() # a dot that lies deep behind most of its neighbours is a gap between points
        nb=np.stack([np.pad(Z,1,constant_values=1<<40)[1+a:1+a+w,1+b:1+b+h] for a in(-1,0,1) for b in(-1,0,1) if a or b]);nb.sort(0);m=nb[4];g=(Z>>12)>(m>>12)+1500;Z=np.where(g,m,near);e=Z>=1<<40;I=np.where(e,-1,Z&4095).astype(int);T=np.where(e,9.,(Z>>12)/1e5-8);return I,T.astype(np.float32)
def deps(q):
    o=[]
    for c in q['shapes']:
        for k in('on','over'):
            v=c.get(k);o+=[] if v is None else [v] if isinstance(v,str) else list(v)
    return [n for n in o if n!='self']
def cover(v,f,st):
    """so many points on every face that no hole is left"""
    a,b,c,d=(v[f[:,i]] for i in range(4));e=max(np.linalg.norm(b-a,axis=1).max(),np.linalg.norm(d-a,axis=1).max()) if len(f) else 0;n=int(min(12,max(1,math.ceil(e/st))));o=[]
    for i in range(n):
        for j in range(n): s,t=(i+.5)/n,(j+.5)/n;o.append(a*(1-s)*(1-t)+b*s*(1-t)+c*s*t+d*(1-s)*t)
    return np.concatenate(o+[v]).astype(np.float32)
# ---------------------------------------------------------------- the pictures
def soft(a,n=1):
    for _ in range(n):
        for ax in(-2,-1):
            b=np.moveaxis(a,ax,0);c=np.concatenate([b[:1],b,b[-1:]]);a=np.moveaxis((c[:-2]+2*c[1:-1]+c[2:])/4,0,ax)
    return a
def peel(I,n=4):
    """takes off the thin white rim that cutting out leaves round a figure"""
    I=I.copy();X=lab(I[...,:3].reshape(-1,3)).reshape(*I.shape[:2],3);m=I[...,3]>.5;d=np.where(m,X[...,0],9.);k=d.copy()
    for _ in range(5): k=np.minimum.reduce([k]+[np.roll(k,s,a) for a in(0,1) for s in(1,-1)])
    pale=(X[...,0]>.72)&(np.hypot(X[...,1],X[...,2])<.035)&(k<X[...,0]-.12)
    for _ in range(n): e=m&~(np.roll(m,1,0)&np.roll(m,-1,0)&np.roll(m,1,1)&np.roll(m,-1,1));m=m&~(e&pale)
    I[...,3]=np.where(m,I[...,3],0);return I
class Shot:
    """one picture: colours, how well each dot fits each material, lines. at: small shift and scale of the picture, found by the fit"""
    def __init__(s,pc,st,v,mats,w):
        s.set,s.v,s.w=st,v,w;s.box=list(pc.box(st,v));I=peel(pc.img(st,v));s.al=np.clip(soft(I[...,3]),0,1);s.h,s.W=s.al.shape;s.at=np.zeros(3);s.px=(s.box[3]-s.box[2])/s.h;s.rgb=I[...,:3]*I[...,3:]+(1-I[...,3:])*.78
        X=lab(I[...,:3].reshape(-1,3)).reshape(s.h,s.W,3);s.in_=soft(I[...,3])>.9;s.bin=np.stack([np.clip((X[...,0]*20).astype(int),0,19),np.clip((X[...,1]+.2)*60,0,23).astype(int),np.clip((X[...,2]+.2)*60,0,23).astype(int)],-1)
        s.like0=np.stack([alike(I,m,m.get('match',.055)) for m in mats]);s.like(s.like0);X=np.where(I[...,3:]>.5,X,.8)*A([1.,2.,2.]);X=soft(np.moveaxis(X,2,0),1);gy,gx=np.gradient(X,axis=(1,2));gx=gx*np.sign(s.box[1]-s.box[0]);gy=-gy;s.T=soft(np.stack([(gx*gx).sum(0),(gx*gy).sum(0),(gy*gy).sum(0)]).astype(np.float32),1)
    def like(s,p): s.L=soft(np.clip(np.log(np.clip(p*s.in_,0,1)*.95+.05),-3,0),1).astype(np.float32)
    def at2(s,u,z):
        """figure place -> picture dot"""
        du,dz,k=s.at;c=(s.box[0]+s.box[1])/2;u=(u-du-c)/(1+k)+c;z=(z-dz)/(1+k) if s.set!='head' else (z-dz-s.box[2])/(1+k)+s.box[2];return (u-s.box[0])/(s.box[1]-s.box[0])*s.W-.5,(s.box[3]-z)/(s.box[3]-s.box[2])*s.h-.5
    def get(s,M,u,z,m=None,out=0.):
        """reads map M (or layer m of it) at places, between the dots"""
        x,y=s.at2(u,z);ok=(x>-1)&(x<s.W)&(y>-1)&(y<s.h);x=np.clip(x,0,s.W-1.001);y=np.clip(y,0,s.h-1.001);i,j=x.astype(int),y.astype(int);a,b=(x-i).astype(np.float32),(y-j).astype(np.float32)
        g=(lambda q,r:M[...,q,r]) if m is None else (lambda q,r:M[m,q,r]);r=(g(j,i)*(1-a)+g(j,i+1)*a)*(1-b)+(g(j+1,i)*(1-a)+g(j+1,i+1)*a)*b;return np.where(ok,r,out)
# ---------------------------------------------------------------- the knobs
WAY=dict(front=(0,0,-1),back=(0,0,1),left=(1,1,1),right=(1,1,-1),top=(2,0,1),under=(2,0,-1)) # which axis is meant first; which axis is not told, and its side
def knobs(M,wide=1.):
    """every number that may be turned: path in figure.json, place, direction, how far it may go"""
    o=[];js=M.js
    for bi,q in enumerate(js['pieces']):
        G=[i for i in M.N if i['base']==bi and not i['flip']]
        if q.get('off') or q.get('fit')=='no' or not G: continue
        pl=[i['pts'] for i in G if len(i['pts'])];lo,hi=(np.min([p.min(0) for p in pl],0),np.max([p.max(0) for p in pl],0)) if pl else (G[0]['U'].lo,G[0]['U'].hi) if G[0]['U'] is not None else (A([-.3]*3),A([.3]*3));mid=(lo+hi)/2;big=float((hi-lo).max())
        def add(path,pos,way,s,step=.003,kind='place',own=1.,sh=None,pr=()): o.append(dict(path=path,pr=pr,b=bi,pos=np.array(pos,float),way=np.array(way,float),s=s*wide if kind!='place' else 1.,step=step,kind=kind,own=own,sh=sh,big=big))
        def two(path,p,seen,sh):
            j,_,sg=WAY[seen];i=1 if seen in('left','right') else 0;w=2 if seen not in('top','under') else 1;z=mid.copy();k=3-i-w;z[k]=(hi if sg>0 else lo)[k];z[i],z[w]=p
            for a,ax in((0,i),(1,w)): add(path+(a,),z,np.eye(3)[ax],1,sh=sh)
        def three(path,p,sh):
            for a in range(3): add(path+(a,),p,np.eye(3)[a],1,sh=sh)
        def dots(path,Q,seen,sh):
            for n,p in enumerate(Q): two(path+(n,),p,seen,sh) if len(p)==2 else three(path+(n,),p,sh)
        def size(path,v,share,least,sh,step=None,pr=None):
            for n,x in enumerate(v) if isinstance(v,list) else [(None,v)]:
                if isinstance(x,(int,float)): add(path+(() if n is None else (n,)),mid,(0,0,0),abs(x)*share+least,step or max(.0008,min(.004,abs(x)*.05)),kind='size',sh=sh,pr=pr(n,x) if pr else ())
        def grow(c): # how a size follows when the space round it is stretched: (place, direction, weight) for each end
            t=c['type'];at=c.get('at');E=np.eye(3)
            if at is not None and len(at)==2: z=mid.copy();i=1 if c.get('seen') in('left','right') else 0;z[i],z[2]=at;at=z
            if t in('ball','box','stud') and at is not None: at=np.array(at,float);return dict(size=lambda n,x:[(at+E[a]*x/2*g,E[a],g/(1 if n is not None else 3)) for a in([n] if n is not None else range(3)) for g in(1,-1)])
            if t=='ring' and at is not None:
                at=np.array(at,float);X,Z=K.Figure.frame(None,norm(c.get('normal',[0,-1,0])));return dict(radius=lambda n,x:[(at+w*x*g,w,g/2/(1 if n is not None else 2)) for w in([(X,Z)[n]] if n in(0,1) else (X,Z)) for g in(1,-1)])
            if t in('tube','rope') and len(c['points'][0])==3:
                Q=np.array(c['points'],float)
                def r(n,x): m=len(c['r']) if isinstance(c['r'],list) else 1;p=np.array([np.interp(n/max(1,m-1) if n is not None else .5,np.linspace(0,1,len(Q)),Q[:,a]) for a in range(3)]);return [(p+E[a]*x*g,E[a],g/6) for a in range(3) for g in(1,-1)]
                return dict(r=r)
            return {}
        root=('pieces',bi)
        if 'places' in q: dots(root+('places',),q['places'],q['shapes'][0].get('seen','front'),None)
        for si,c in enumerate(q['shapes']):
            t=c['type'];n1=len(o)
            if 'traced' in c: continue # it lies on the picture already
            if c.get('op') in('cut','keep') and t in('ball','box') and np.max(c['size'])>.8*big: # a big knife only goes along with the piece
                if len(c['at'])==3:
                    for a in range(3): add(root+('shapes',si,'at',a),np.clip(np.array(c['at'],float),lo,hi),np.eye(3)[a],1,sh=si)
                continue
            r=root+('shapes',si);seen=c.get('seen','front')
            if 'at' in c and 'places' not in q and not(t=='plate'and c.get('on')): two(r+('at',),c['at'],seen,si) if len(c['at'])==2 else three(r+('at',),c['at'],si)
            if t=='blocks':
                for k in('from','to'): three(r+(k,),c[k],si)
            for k in('points','path'):
                if k in c: dots(r+(k,),c[k],seen,si)
            n0=len(o)
            for n,g in enumerate(c.get('guides',[])): dots(r+('guides',n),g,seen,si)
            for k in o[n0:]: k['own']=.0 if c.get('on') else .5
            for k,L in [(('outline',),c.get('outline',[]))]+[(('holes',n),h) for n,h in enumerate(c.get('holes',[]))]:
                if t=='plate' and not c.get('on'):
                    n_=norm(c.get('normal',[0,-1,0]));X,Z=K.Figure.frame(None,n_,c.get('up',[0,0,1]));at=np.array(c.get('at',[0,0,0]),float)
                    for n,p in enumerate(L):
                        for a,w in((0,X),(1,Z)): add(r+k+(n,a),at+X*p[0]+Z*p[1],w,1,sh=si)
                else: dots(r+k,L,seen,si)
            for n,g in enumerate(c.get('rings',[])):
                z,l,rr,f,b=g;x,y=(l+rr)/2,(f+b)/2
                for a,p,w in((0,(x,y,z),2),(1,(l,y,z),0),(2,(rr,y,z),0),(3,(x,f,z),1),(4,(x,b,z),1)): add(r+('rings',n,a),p,np.eye(3)[w],1,own=1. if a else .3,sh=si)
            if t=='wear':
                for ax,k in enumerate('xyz'):
                    if k in c:
                        for n in(0,1):
                            if lo[ax]-.08<c[k][n]<hi[ax]+.08: p=mid.copy();p[ax]=c[k][n];add(r+(k,n),p,np.eye(3)[ax],1,sh=si)
            for k,share,least in(('size',.13,.003),('r',.15,.0015),('radius',.13,.002),('thick',.10,.0008),('gap',.03,.0012),('lift',.03,.0012),('wide',.15,.002),('length',.12,.002),('high',.1,.002)):
                if k in c and not(t in('locks','tufts')): size(r+(k,),c[k],share,least,si,None,grow(c).get(k))
            if t=='tube' and 'flat' in c: size(r+('flat',),c['flat'],.0,.12,si,.02)
            if 'turn' in c:
                for a in range(3): add(r+('turn',a),mid,(0,0,0),6.,1.,kind='turn',sh=si)
            if t=='ring' and 'normal' in c and len(c['at'])==3:
                for a in range(3): add(r+('normal',a),mid,(0,0,0),.08,.02,kind='turn',sh=si)
            if 'tilt' in c: # turned as a whole: its numbers work in turned directions
                Rt=np.array(S.turnm(c['tilt']['turn']),float);ct=np.array(c['tilt']['at'],float)
                for k in o[n1:]: k['pos']=Rt@(k['pos']-ct)+ct;k['way']=Rt@k['way'];k['pr']=[(Rt@(x-ct)+ct,Rt@y,g) for x,y,g in k['pr']]
    return o
def look_up(js,path):
    for k in path[:-1]: js=js[k]
    return js,path[-1]
def twins(js,Kn):
    """pieces that share one line (two colours of one scarf): numbers that must stay the same"""
    g={};o=[]
    for b,q in enumerate(js['pieces']):
        for si,c in enumerate(q['shapes']):
            if 'points' in c and len(c['points'])>2: g.setdefault(json.dumps([c['points'],c.get('r'),c.get('on')]),[]).append((b,si))
    at={(k['path'][1],k['path'][3],k['path'][4:]):j for j,k in enumerate(Kn) if len(k['path'])>4 and k['path'][2]=='shapes'}
    for L in g.values():
        if len({b for b,_ in L})<2: continue
        for (b,si,rest),j in at.items():
            if (b,si)==L[0]:
                v=[at.get((x,y,rest)) for x,y in L]
                if None not in v: o.append(v)
    return o
def basis(M,Kn,J):
    """the ways the figure may change, as columns (numbers x ways), each as large as it is likely. Shared: space itself is bent softly, everything in it goes along.
    Own: a piece moves, turns, stretches; big plain ones also bend softly; ring bodies change softly along their height, cut-out cloth along its edge. Tells whose each way is (-1 shared)"""
    n=len(Kn);R=np.array([-1.,1,1]);J_=J['pieces'];b=np.array([k['b'] for k in Kn]);mir=np.array([bool(J_[i].get('mirror')) for i in b]);pr=[];ow=[];cf=[]
    for j,k in enumerate(Kn):
        for q,w,c in([(k['pos'],k['way'],1.)] if k['kind']=='place' else k['pr']): pr.append(np.r_[q,w]);ow.append(j);cf.append(c)
    pr=np.array(pr);ow=np.array(ow);cf=np.array(cf);P_,W=pr[:,:3],pr[:,3:];cols=[];own=[]
    def column(g,w,s,who,sym,m=None):
        """field g(place)*w; sym: split into the even and the uneven half"""
        i=slice(None) if m is None else m;f=g(P_[i])*(W[i]@w);h=g(P_[i]*R)*(W[i]@(w*R)) if sym else 0
        for v,s_ in [(f+h,s)]+([((f-h)*~mir[ow[i]],s*.3)] if sym else []):
            c=np.bincount(ow[i],v*cf[i]*s_,n)
            if np.abs(c).max()>1e-5: cols.append(c);own.append(who)
    V=np.concatenate([i['pts'][::max(1,len(i['pts'])//400)] for i in M.N if len(i['pts'])]);V=np.concatenate([V,V*R]);V=V[V[:,0]>=-1e-6]
    for l,s in((.5,.014),(.19,.012)):
        for c in np.unique(np.round(V/l),axis=0)*l:
            for w in np.eye(3): column(lambda p:np.exp(-((p-c)**2).sum(1)/(2*(l*.8)**2)),w,s*(1 if c[0]>1e-6 else .6),-1,True)
    for bi in np.unique(b):
        m=np.where(b[ow]==bi)[0];G=[i['pts'] for i in M.N if i['base']==bi and not i['flip'] and len(i['pts'])]
        if not len(m) or not G: continue
        G=np.concatenate(G);lo,hi=G.min(0),G.max(0);c=(lo+hi)/2;e=np.maximum((hi-lo)/2,.004);big=float(e.max());sym=not J_[bi].get('mirror') and abs(c[0])<.03
        for w in np.eye(3): column(lambda p:np.ones(len(p)),w,.013,bi,sym,m)
        for a in range(3):
            for i,w in enumerate(np.eye(3)): column(lambda p:(p[:,a]-c[a])/big,w,min(.010,.10*(e[a] if a==i else big)),bi,sym,m)
        if big>.11:
            l=big*.62;s_=min(.007,.05*big)*(1 if len(J_[bi]['shapes'])<7 else .3) # a face, or anything of many parts, stays one thing
            for q in np.unique(np.round((G[::max(1,len(G)//1500)]-c)/l),axis=0)*l+c:
                if sym and q[0]<-1e-6: continue
                for w in np.eye(3): column(lambda p:np.exp(-((p-q)**2).sum(1)/(2*(l*.8)**2)),w,s_,bi,sym,m)
        L={};rg={} # one after the other along a line: neighbours nearly alike
        for j in np.where(b==bi)[0]:
            k=Kn[j];pth=k['path'];pk=k['kind']=='place'
            if pth[2]=='probe': continue
            if pth[2]=='places': L.setdefault(('p',),[]).append((j,0.,0.))
            elif pk and pth[4]=='rings' and pth[6]>0: L.setdefault(('r',pth[3],pth[6]),[]).append((j,k['pos'][2],0))
            elif pk and pth[4] in('outline','holes'): d=look_up(J,pth)[0];L.setdefault(('o',str(J_[bi]['shapes'][pth[3]].get('seen')),pth[-1]),[]).append((j,d[0],d[1])) # rim and plate share their edge
            elif pk and pth[4] in('x','y','z'): L.setdefault(('w',),[]).append((j,0.,0.))
            elif not pk: L.setdefault(('s',str(pth[4])) if k['kind']=='size' and pth[4] in('r','size','radius') else ('t',),[]).append((j,0.,0.))
        for ky,v in L.items():
            j=np.array([x[0] for x in v]);q=np.array([x[1:] for x in v],float);d=np.sqrt(((q[:,None]-q[None])**2).sum(2))
            if ky[0]=='r': rg.setdefault(ky[1],{})[ky[2]]=(j,np.linalg.cholesky(np.exp(-(d/(.22*max(np.ptp(q[:,0]),.05)))**2/2)+np.eye(len(j))*1e-4)*.010);continue
            if ky[0] in('p','w'): B_=np.eye(len(j))*.006
            elif ky[0]=='o': B_=np.linalg.cholesky(np.exp(-d/.10)+np.eye(len(j))*1e-6)*min(.008,.09*big)
            elif ky[0]=='s': B_=np.array([[Kn[i]['s']] for i in j])*.4 # all sizes of one kind in a piece grow together
            else: B_=np.diag([Kn[i]['s']*.5 for i in j])
            for z in B_.T:
                c_=np.zeros(n);c_[j]=z
                if np.abs(z).max()>1e-6: cols.append(c_);own.append(bi)
        for si,D in rg.items(): # rings: left and right alike
            for x,y,g in((1,2,-1),(3,None,0),(4,None,0)):
                if x not in D: continue
                j,B_=D[x]
                for z in B_.T:
                    for f in((1,-1) if y and sym else (1,2) if y else (1,)):
                        c_=np.zeros(n);k=.35 if f==-1 else 1.
                        if f!=2: c_[j]=z*k
                        if y and (sym or f==2): c_[D[y][0]]=z*k*(g*f if sym else 1)
                        cols.append(c_);own.append(bi)
    B=np.array(cols).T;own=np.array(own)
    for v in twins(J,Kn): m=own>=0;B[np.ix_(v,m)]=B[np.ix_(v,m)].sum(0);B[np.ix_(v,~m)]=B[np.ix_(v,~m)].mean(0)
    return B,own
def mend(js,js0):
    """keeps the numbers sensible after a step"""
    for q,q0 in zip(js['pieces'],js0['pieces']):
        for c,c0 in zip(q['shapes'],q0['shapes']):
            if 'rings' in c:
                z=[g[0] for g in c['rings']];z0=[g[0] for g in c0['rings']];up=z0[-1]>z0[0]
                for i in range(1,len(z)): lim=.35*(z0[i]-z0[i-1]);z[i]=max(z[i],z[i-1]+lim) if up else min(z[i],z[i-1]+lim)
                for g,a in zip(c['rings'],z):
                    g[0]=a
                    for u,v in((1,2),(3,4)):
                        if g[v]-g[u]<.004: m=(g[u]+g[v])/2;g[u],g[v]=m-.002,m+.002
            if c['type']=='tube' and isinstance(c.get('flat'),(int,float)): c['flat']=min(max(c['flat'],.55*c0['flat']),max(1.15,c0['flat']*1.3))
            for k in('size','r','radius','thick','wide','length','high'):
                if k in c:
                    f=lambda x,y:x if not isinstance(x,(int,float)) else min(max(x,y*.84),y*1.19) if y>0 else x;c[k]=[f(x,y) for x,y in zip(c[k],c0[k])] if isinstance(c[k],list) else f(c[k],c0[k])
def margins(M):
    """how far each outline point of worn things lies outside (+) the outline of what they are worn on, and the way out"""
    o={}
    for b,q in enumerate(M.js['pieces']):
        i=next((i for i in M.N if i['base']==b and not i['flip'] and not i['copy']),None)
        if i is None or i['U'] is None: continue
        for si,c in enumerate(i['q']['shapes']):
            v=c.get('over')
            if c['type']!='wear' or 'traced' in c or v in(None,'self') or 'outline' not in c: continue
            L=[M.I[n]['U'] for n in([v] if isinstance(v,str) else v) if n in M.I and M.I[n]['U'] is not None]
            if not L: continue
            Q=np.array(c['outline'],float);j=dict(front=1,back=1,left=0,right=0,top=2,under=2)[c.get('seen','front')];u,w=[a for a in range(3) if a!=j]
            def far(P):
                r=[]
                for U in L: t=np.linspace(U.lo[j],U.hi[j],36);X=np.zeros((len(P),36,3),np.float32);X[...,u]=P[:,None,0];X[...,w]=P[:,None,1];X[...,j]=t;r.append(U(X.reshape(-1,3)).reshape(len(P),36).min(1))
                return np.min(r,0)
            g=np.stack([far(Q+[.003,0])-far(Q-[.003,0]),far(Q+[0,.003])-far(Q-[0,.003])],1);o[b,si]=(far(Q),g/np.maximum(np.linalg.norm(g,axis=1,keepdims=True),1e-9))
    return o
def clear(M,m0):
    """what is worn round something must stay round it: outline points that lay outside go outside again. Gives a new figure, or None"""
    js=None
    for k,(d,g) in margins(M).items():
        if k not in m0 or len(m0[k][0])!=len(d): continue
        a=m0[k][0];need=np.where(a>-.004,np.minimum(a,.03),-9)-d;m=need>.001
        if m.any():
            js=js or copy.deepcopy(M.js);O=js['pieces'][k[0]]['shapes'][k[1]]['outline']
            for n in np.where(m)[0]: O[n]=(np.array(O[n],float)+g[n]*min(need[n],.03)).tolist()
    return js
def add(js,Kn,x):
    js=copy.deepcopy(js)
    for k,v in zip(Kn,x):
        if v: d,i=look_up(js,k['path']);d[i]=d[i]+float(v)
    return js
# ---------------------------------------------------------------- borders of the model, and the same borders in the picture
def borders(M,sh,px,ids=None):
    """points on the borders between pieces as this view shows them: place, way out, whose, against what, and how the border moves when a piece's surface moves"""
    a,d,g=VIEW[sh.v];dr=D3[sh.v];b=sh.box;m=.05;bx=(min(b[:2])-m-abs(sh.at[0]),max(b[:2])+m+abs(sh.at[0]),b[2]-m,b[3]+m);I,T=M.draw(sh.v,bx,px,ids);O=[]
    for ax in(0,1):
        s0=(slice(None,-1),slice(None)) if ax==0 else (slice(None),slice(None,-1));s1=(slice(1,None),slice(None)) if ax==0 else (slice(None),slice(1,None));i,j,t,u=I[s0],I[s1],T[s0],T[s1];k=(i!=j)|(np.abs(t-u)>.035);x,y=np.where(k);nr=t[k]<=u[k];o=np.zeros((len(x),2));o[:,ax]=1;c=np.stack([bx[0]+(x+.5)*px,bx[2]+(y+.5)*px],1)
        O.append(np.c_[c+np.where(nr[:,None],0,o)*px,np.where(nr[:,None],o,-o),np.where(nr,i[k],j[k]),np.where(nr,j[k],i[k]),np.where(nr,t[k],u[k])])
    C=np.concatenate(O);C=C[C[:,4]>=0];cell=np.round(C[:,:2]/(2*px)).astype(int);_,ix=np.unique(np.c_[cell,C[:,4:6]],axis=0,return_index=True);C=C[np.sort(ix)];return I,T,bx,C
def refine(a):
    """exact place, way out and movement of borders, from the shape itself. One piece at a time"""
    M,sh,k,C=a;i=M.N[k];ax,d,g=VIEW[sh.v];dr=D3[sh.v];n=len(C);p=np.zeros((n,3),np.float32);p[:,ax]=C[:,0];p[:,2]=C[:,1];p[:,d]=g*C[:,6];o2=C[:,2:4].copy();U=i['U'];r=dict(p=p.copy(),n2=o2,a=np.full(n,-1.),q=p.copy(),b=np.zeros(n),ok=np.ones(n,bool))
    if U is None: # hair: the nearest surface point tells
        hv,hn=i['hv'],i['hn']
        for s in range(0,n,400): j=((p[s:s+400,None]-hv[None])**2).sum(2).argmin(1);r['q'][s:s+400]=hv[j];p[s:s+400]=hn[j]
        w=p[:,[ax,2]];l=np.linalg.norm(w,axis=1);r['nn']=p.copy();good=l>.45;r['n2']=np.where(good[:,None],w/np.maximum(l,.2)[:,None],o2);r['a']=-1/np.maximum(l,.45);return r
    t=np.array([-.012,-.006,0,.006,.012,.02,.03,.045],np.float32);side=np.zeros(n,bool)
    for it in range(3):
        F=np.stack([U(p+dr*x) for x in t]);j=F.argmin(0);f=F[j,np.arange(n)];jj=np.clip(j,1,len(t)-2);f0,f1,f2=(F[jj+e,np.arange(n)] for e in(-1,0,1));x0,x1,x2=t[jj-1],t[jj],t[jj+1] # lowest place along the look
        q=p+dr*t[j][:,None];G=grad(U,q);w=G[:,[ax,2]];l=np.linalg.norm(w,axis=1);side=(l>.5)&(np.abs(f)<.012);st=np.where(side,np.clip(-f/np.maximum(l,.5),-.006,.006),0);p[:,ax]+=st*w[:,0]/np.maximum(l,.3);p[:,2]+=st*w[:,1]/np.maximum(l,.3)
    r['q']=q;r['nn']=G;r['p'][:,ax]=p[:,ax];r['p'][:,2]=p[:,2];r['n2']=np.where(side[:,None],w/np.maximum(l,1e-3)[:,None],o2);r['a']=np.where(side,-1/np.maximum(l,.5),0.);back=(r['n2']*o2).sum(1)<-.2;r['ok']&=~back
    # where two surfaces run into each other
    m=np.where(~side&(C[:,5]>=0)&(C[:,5]!=k))[0];r['ok'][~side]=False;r['q2']=r['q'].copy();r['nn2']=G.copy()
    for o in np.unique(C[m,5]).astype(int):
        V=M.N[o]['U'];h=m[C[m,5]==o]
        if V is None: continue
        s=np.zeros((len(h),3),np.float32);s[:,ax]=C[h,0];s[:,2]=C[h,1];s[:,d]=g*C[h,6]
        for _ in range(3): s-=(V(s)*.5+U(s)*.5)[:,None]*norm(grad(U,s)+grad(V,s))
        gi,gj=grad(U,s),grad(V,s);ti,tj=gi@dr,gj@dr;ok=(ti<-.15)&(tj<-.15)&(np.abs(U(s))<.006)&(np.abs(V(s))<.006);H=-gi[:,[ax,2]]/np.minimum(ti,-.15)[:,None]+gj[:,[ax,2]]/np.minimum(tj,-.15)[:,None];l=np.linalg.norm(H,axis=1);ok&=l>.35;nn=H/np.maximum(l,.3)[:,None];ok&=(nn*o2[h]).sum(1)>.2
        r['p'][h]=s;r['q'][h]=s;r['nn'][h]=gi;r['q2'][h]=s;r['nn2'][h]=gj;r['n2'][h]=nn;r['a'][h]=1/np.minimum(ti,-.15)/np.maximum(l,.35);r['b'][h]=-1/np.minimum(tj,-.15)/np.maximum(l,.35);r['ok'][h]=ok
    return r
def grad(f,p,e=.0015):
    q=np.concatenate([p+e*A(w)*sg for w in np.eye(3) for sg in(1,-1)]);v=f(q).reshape(6,-1);return np.stack([(v[2*i]-v[2*i+1])/(2*e) for i in range(3)],1)
def search(sh,E,ma,mb,R,mean=None,tau=.02,step=.002):
    """looks across each border for the same border in the picture. Gives how good every offset is"""
    w=6;T=np.arange(-int(R/step),int(R/step)+1)*step;s=np.arange(-int(R/step)-w,int(R/step)+w+1)*step;u=E['u'][:,None]+s*E['n'][:,:1];z=E['z'][:,None]+s*E['n'][:,1:];n=len(u);bg=mb<0;al=sh.get(sh.al,u,z)*2-1
    q=np.where(bg[:,None],al*3,0);LA=sh.get(sh.L,u,z,np.broadcast_to(ma[:,None],u.shape),-3.);LB=sh.get(sh.L,u,z,np.broadcast_to(np.maximum(mb,0)[:,None],u.shape),-3.);q=np.where(bg[:,None],al*2.4+.2*(LA+1.5),np.where((ma==mb)[:,None],0,LA-LB));c=np.c_[np.zeros(n),np.cumsum(q,1)];N=len(T);i=np.arange(N)+w
    W=np.minimum(w,np.maximum(2,(E['thin']/step*.6).astype(int)))[:,None];ii=np.broadcast_to(i,(n,N));tk=lambda j:np.take_along_axis(c,j,1);reg=((tk(ii+1)-tk(ii+1-W))/W-(tk(ii+W)-tk(ii))/W)/6
    ts=sh.get(sh.T,u[:,w:-w],z[:,w:-w]);nx,nz=E['n'][:,:1],E['n'][:,1:];e=np.sqrt(np.maximum(ts[0]*nx*nx+2*ts[1]*nx*nz+ts[2]*nz*nz,0));e=e/(e+.05);sm=ma==mb;pure=np.min([LA[:,w+k:w+k+N] for k in(-5,-3,-1,1,3,5)],0)>-1.1;e=np.where(sm[:,None]&~pure,0,e);Q=reg*np.where(sm,0,1.)[:,None]+e*np.where(bg,.15,np.where(sm,.8,.35))[:,None];return T,Q,reg,e
def pulls(M,shots,Mi,stage):
    """all borders in all pictures and how far each one is off"""
    px=.005;L=[];J=[]
    for si,sh in enumerate(shots):
        ids=None
        if sh.set=='head': b=sh.box;ids={k for k,i in enumerate(M.N) if len(i['pts']) and i['pts'][:,2].min()>b[2]+.02 and np.abs(i['pts'][:,VIEW[sh.v][0]]-(b[0]+b[1])/2).max()<abs(b[1]-b[0])*.62}
        if ids is not None and not ids: continue
        I,T,bx,C=borders(M,sh,px,ids)
        if ids is not None: C=C[C[:,1]>sh.box[2]+.03]
        for k in np.unique(C[:,4]).astype(int):
            c=C[C[:,4]==k];cap=700
            if len(c)>cap: c=c[np.linspace(0,len(c)-1,cap).astype(int)]
            J.append((M,sh,k,c));L.append((si,k,c))
    R=pmap(refine,J,lambda a:len(a[3])*(1+len(a[0].N[a[2]]['q']['shapes'])));O=[]
    for (si,k,c),r in zip(L,R):
        sh=shots[si];ok=r['ok'];ax=VIEW[sh.v][0];n=int(ok.sum())
        if n<4: continue
        sz=np.ptp(M.N[k]['pts'],0);E=dict(u=r['p'][ok,ax].astype(float),z=r['p'][ok,2].astype(float),n=r['n2'][ok],thin=np.full(n,max(.004,min(sz[ax],sz[2]))));ot=c[ok,5].astype(int);ma=np.full(n,Mi[M.N[k]['mat']]);mb=np.array([-1 if o<0 else Mi[M.N[o]['mat']] for o in ot])
        T,Q,reg,e=search(sh,E,ma,mb,stage['R']);d2=(E['u'][:,None]-E['u'])**2+(E['z'][:,None]-E['z'])**2;w=np.exp(-d2/(2*.011**2))*((E['n']@E['n'].T)>.75)*(mb[:,None]==mb);w/=w.sum(1,keepdims=True);Q=w@Q;reg=w@reg;e=w@e;off=np.zeros(2)
        if stage['vote'] and n>8: # the piece as a whole: which shift suits most of its border
            g=np.arange(-stage['vote'],stage['vote']+1e-6,.004);X,Y=np.meshgrid(g,g,indexing='ij');sf=np.stack([X.ravel(),Y.ravel()],1);t=np.clip(np.round((E['n']@sf.T-T[0])/(T[1]-T[0])).astype(int),0,len(T)-1);v=Q[np.arange(n)[:,None],t].mean(0)-(sf**2).sum(1)/(2*.15**2);b=v.argmax();v0=v[len(v)//2]
            if v[b]>v0+.02: off=sf[b]
        mean=E['n']@off;P_=Q-((T-mean[:,None])/stage['tau'])**2*.10;b=P_.argmax(1);i=np.arange(n);bb=np.clip(b,1,len(T)-2);y0,y1,y2=P_[i,bb-1],P_[i,bb],P_[i,bb+1];t=T[bb]+np.clip((y0-y2)/(2*(y0-2*y1+y2)-1e-9),-.5,.5)*(T[1]-T[0]);sm=ma==mb
        cf=np.where(mb<0,np.clip((reg[i,b]-.25)/.3,0,1),np.where(sm,.55*np.clip((e[i,b]-.35)/.3,0,1),np.clip((reg[i,b]-.12)/.25,0,1)));cf=cf*((b>0)&(b<len(T)-1));dn=1/np.maximum((d2<.015**2).sum(1),1)*3
        O.append(dict(shot=si,k=k,other=ot,t=t,w=cf*np.minimum(dn,1)*sh.w,cf=cf,off=off,**E,q=r['q'][ok],nn=r['nn'][ok],a=r['a'][ok],b=r['b'][ok],q2=r.get('q2',r['q'])[ok],nn2=r.get('nn2',r['nn'])[ok]))
    D_={}
    for o in O: # how far each view wants each piece moved
        if o['w'].sum()<3: continue
        n=o['n'];l=np.array([.5*np.ptp(o['u'])+.01,.5*np.ptp(o['z'])+.01]);J_=np.c_[n,n[:,0]*(o['u']-o['u'].mean())/l[0],n[:,1]*(o['z']-o['z'].mean())/l[1]];W=J_*o['w'][:,None];x=np.linalg.solve(J_.T@W+np.eye(4)*.4,W.T@o['t']);D_[o['k'],shots[o['shot']].v]=x[:2],np.ptp(o['z'])
    for o in O:
        v=shots[o['shot']].v;a=D_.get((o['k'],'front'));b=D_.get((o['k'],v))
        if v=='front' or not a or not b: continue
        g=abs(a[0][1]-b[0][1]);lim=max(.008,.04*a[1])
        if g>lim: o['w']=o['w']*np.where(np.abs(o['n'][:,1])>.4,max(.05,(lim/g)**3),1.) # they disagree about its height: the front counts
    return O
# ---------------------------------------------------------------- how borders move when a knob is turned
R3=A([-1,1,1])
def swarm(q): return len(q['shapes'])>16 and all(c.get('on') and c['type'] in('tube','rope','ball','stud','ring') for c in q['shapes']) # stitches, studs: many small things lying on something, they only go along
def inner(M,b):
    """places on the skin of a piece where two of its shapes are near each other: (shape, other shape, places, how near the other is)"""
    G=[i for i in M.N if i['base']==b and not i['flip']]
    if not G or G[0]['hair'] or G[0]['U'] is None or not len(G[0]['pts']): return None
    i=G[0];own=[]
    for si,c in enumerate(i['q']['shapes']): own+=[(si,k) for k in range(2 if c.get('mirror') else 1)]
    U=i['U']
    if len(own)<2 or len(own)!=len(U.L): return None
    p=i['pts'];p=p[::max(1,len(p)//2500)];F=np.full((len(own),len(p)),9.,np.float32)
    for n,(f,op,k,lo,hi) in enumerate(U.L):
        m=((p>lo-.03)&(p<hi+.03)).all(1)
        if m.any(): F[n,m]=f(p[m])
    o=[]
    for a in range(len(own)):
        if own[a][1]: continue
        for c in range(len(own)):
            if own[c][1] or a==c: continue
            m=np.where((np.abs(F[a])<.004)&(np.abs(F[c])<.03))[0]
            if len(m)<2: continue
            q=p[m];d=np.abs(F[c][m]);j=[int(d.argmin())]
            for _ in range(5):
                e=np.min([((q-q[x])**2).sum(1) for x in j],0)
                if e.max()<.012**2: break
                j.append(int((e*np.exp(-d/.015)).argmax()))
            o.append((a,c,q[j],np.exp(-d[j]/.012)))
    return o
def U_L(N,b,n): i=next(i for i in N if i['base']==b and not i['flip']);return i['U'].L[n][0]
def slopes(M,Kn,O):
    """matrix: border points x knobs. Pieces lying on other pieces go with them"""
    base={};js=M.js;rows=0;St=[]
    for o in O: o['r0']=rows;rows+=len(o['t'])
    nm={i['name']:k for k,i in enumerate(M.N)};up=[set() for _ in js['pieces']];ix={q['name']:b for b,q in enumerate(js['pieces'])}
    for b,q in enumerate(js['pieces']):
        for n in deps(q):
            n=n[:-2] if n.endswith(' R') else n
            if n in ix: up[b]|={ix[n]}|up[ix[n]]
    use=[[] for _ in js['pieces']] # per piece: (rows, points, normals, factor, dir of look, how it hangs)
    for o in O:
        r=o['r0']+np.arange(len(o['t']))
        for inst,q,nn,a in [(np.full(len(r),o['k']),o['q'],o['nn'],o['a'])]+([(o['other'],o['q2'],o['nn2'],o['b'])] if (o['b']!=0).any() else []):
            for k in np.unique(inst):
                if k<0: continue
                m=(inst==k)&(a!=0);i=M.N[k];b=i['base']
                if not m.any(): continue
                fl=A([-1,1,1]) if i['flip'] else A([1,1,1]);use[b].append((r[m],q[m]*fl,nn[m]*fl,a[m],None,i['copy']))
                for u in up[b]:
                    c=i['q']['shapes'][0];flat=c['type'] in('stud','ball','ring','box','plate') and (len(c.get('at',[0,0]))==2 or 'places' in js['pieces'][b]);use[u].append((r[m],q[m]*(fl if js['pieces'][u].get('mirror') else 1),nn[m]*(fl if js['pieces'][u].get('mirror') else 1),a[m],K.DIR[c.get('seen','front')] if flat else 'layer',0))
    todo=[b for b in range(len(use)) if use[b]];KB=[[j for j,k in enumerate(Kn) if k['b']==b] for b in range(len(use))]
    def one(b):
        q=js['pieces'][b];G=[i for i in M.N if i['base']==b and not i['flip']];V=use[b];pts=np.concatenate([v[1] for v in V]).astype(np.float32);D=np.zeros((len(pts),len(KB[b])),np.float32);cp=np.concatenate([np.full(len(v[0]),v[5]) for v in V]);nn=np.concatenate([v[2] for v in V])
        IN=inner(M,b) if len(q['shapes'])>1 and not swarm(q) else None;RI=[np.zeros((len(x[2]),len(KB[b]))) for x in IN or []];NI=[]
        if IN:
            for a_,c_,x,_ in IN: ga,gc=(norm(grad(U_L(M.N,b,n),x)) for n in(a_,c_));NI.append((ga*gc).sum(1))
        if G[0]['hair'] or G[0]['U'] is None or swarm(q): # hair is bent along with its guide points
            ks=[Kn[j] for j in KB[b]];ps=np.stack([k['pos'] for k in ks]) if ks else np.zeros((0,3));wy=np.stack([k['way'] for k in ks]) if ks else ps;ok=np.array([k['kind']=='place' for k in ks]);w=np.exp(-((pts[:,None]-ps[None])**2).sum(2)/(2*(.04 if swarm(q) else .18*max(.05,ks[0]['big']))**2))*ok if ks else np.zeros((len(pts),0));w/=w.sum(1,keepdims=True)/3+1e-6;D=-(w*(nn@wy.T))
        else:
            U=G[0]['U'];many=len(U.L)>1
            def dist(f,k,lo,hi,p): # one shape as Union sees it
                far=np.linalg.norm(np.maximum(np.maximum(lo-p,p-hi),0),axis=1).astype(np.float32);m=far<max(U.reach,k*1.25+.01) if many else np.ones(len(p),bool)
                if m.any(): far[m]=f(p[m])
                return far
            def join(d,e,op,k): return S.smin(d,e,k) if op=='add' else S.smax(d,-e,k) if op=='cut' else S.smax(d,e,k) if op=='keep' else d+k*np.exp(-np.maximum(e,0)**2/(2*(.35*k+.004)**2)) if op=='groove' else d
            EF=[];P0=[np.full(len(pts),9.,np.float32)];NB={}
            for f,op,k,lo,hi in U.L: EF.append(dist(f,k,lo,hi,pts));P0.append(join(P0[-1],EF[-1],op,k).astype(np.float32))
            f0=P0[-1];own=[]
            for si,c in enumerate(q['shapes']): own+=[si]*(2 if c.get('mirror') else 1)
            keep=dict(M.F.F);M.F.now=q.get('material')
            def inn(n,f,st,jj): # how shape n's skin moves at the places it shares with others
                for r_,(a_,c_,x,_),dn in zip(RI,IN or [],NI):
                    if n in(a_,c_): d=np.clip((f(x)-U.L[n][0](x))/st,-4,4);r_[:,jj]+=d if n==c_ else -d*dn
            for jj,j in enumerate(KB[b]):
                k=Kn[j];pth=k['path']
                if pth[2]=='places': # a copy moves as it is
                    m=cp==pth[3];w=k['way'];sn=K.DIR[q['shapes'][0].get('seen','front')];v=A(w)
                    if deps(q) and len(q['places'][0])==2:
                        try: B=M.F.on(deps(q))[0];g=B_grad(B,np.median(pts[m],0)[None] if m.any() else pts[:1])[0];g=norm(g);s=A(sn);v=v-s*float(np.clip(g@v/(g@s if abs(g@s)>.3 else -.3),-1.5,1.5))
                        except Exception: pass
                    D[:,jj]=-(nn@v)*m;continue
                si=k['sh'];c=copy.deepcopy(q['shapes'][si]);dct,i=look_up(c,pth[4:]) if len(pth)>5 else (c,pth[4]);dct[i]=dct[i]+k['step']
                if 'places' in q: # work at the first copy, the others are the same
                    D[:,jj]=0;c['at']=list(q['places'][0]);use0=cp==0
                try:
                    w=[n for n,x in enumerate(own) if x==si];sf=K.Union();sf.L=[l for n,l in enumerate(U.L) if own[n]<si];sf.lo,sf.hi=U.lo,U.hi;M.F.F['self']=sf;nw={}
                    for n,d in zip(w,[c]+([K.mirrored(c)] if c.get('mirror') else [])): f,lo,hi=M.F.shape(d);_,op,kk,l0,h0=U.L[n];inn(n,f,k['step'],jj);nw[n]=(f,kk,np.minimum(lo-kk,l0),np.maximum(hi+kk,h0))
                    if si not in NB: # only border points near this shape can feel it
                        m=np.zeros(len(pts),bool)
                        for n in w: _,op,kk,l0,h0=U.L[n];r_=max(U.reach,kk*1.25+.01)+.02;m|=((pts>l0-r_)&(pts<h0+r_)).all(1)|(op=='keep')
                        NB[si]=np.where(m)[0]
                    ii=NB[si]
                    if not len(ii): continue
                    d=P0[w[0]][ii]
                    for n in range(w[0],len(U.L)):
                        if n in nw: f,kk,l0,h0=nw[n];e=dist(f,kk,l0,h0,pts[ii])
                        else: e=EF[n][ii]
                        d=join(d,e,U.L[n][1],U.L[n][2])
                    D[ii,jj]=np.clip((d-f0[ii])/k['step'],-4,4)
                    if 'places' in q: D[:,jj]*=cp==0
                    if 'places' in q:
                        z=D[cp==0,jj];D[:,jj]=np.median(z) if len(z) else 0 # sizes: same for all copies
                except Exception: pass
            M.F.F.clear();M.F.F.update(keep)
        s=0;R=[]
        for r,p,n,a,hang,_ in V:
            d=D[s:s+len(r)];s+=len(r)
            if hang is not None:
                U=G[0]['U']
                if U is None: continue
                g=norm(B_grad(U,p.astype(np.float32)))
                if isinstance(hang,str): d=d*np.clip(((n*g).sum(1)-.55)/.3,0,1)[:,None]
                else: h=A(hang);gd=np.minimum(g@h,-.35);d=d*((n@h)/gd)[:,None]*1. # slides along the look
            R.append((r,d*a[:,None]))
        return R,(np.concatenate(RI)*np.concatenate([x[3] for x in IN])[:,None] if IN else None)
    X=np.zeros((rows,len(Kn)),np.float32);M.rel=[]
    for b,(R,Z) in zip(todo,pmap(one,todo,lambda b:len(KB[b])*(1+len(js['pieces'][b]['shapes'])))):
        for r,d in R: X[np.ix_(r,KB[b])]+=d
        if Z is not None: M.rel.append((KB[b],Z))
    return X
def near(U,q,p):
    lo,hi,k=q;far=np.linalg.norm(np.maximum(np.maximum(lo-p,p-hi),0),axis=1);return far<max(U.reach,k*1.25+.01) if len(U.L)>1 else np.ones(len(p),bool)
def memo(e): return lambda p:e
B_grad=lambda U,p:S.grad(U,p,.003)
# ---------------------------------------------------------------- solving
def solve(Y0,O,shots,z,stiff,soft_=.005,c=.012,H=None):
    """all ways at once. z: how far each is used already; stiff: ways that did harm before are held harder"""
    n=Y0.shape[1];m=len(shots);t=np.concatenate([o['t'] for o in O]);w=np.concatenate([o['w'] for o in O]);hold=np.concatenate([np.full(len(o['t']),o['shot']<0) for o in O]);V=np.zeros((len(t),3*m))
    for o in O:
        if o['shot']<0: continue
        r=slice(o['r0'],o['r0']+len(o['t']));k=o['shot'];b=shots[k].box;V[r,3*k:3*k+3]=-np.c_[o['n'],o['n'][:,0]*(o['u']-(b[0]+b[1])/2)+o['n'][:,1]*o['z']]
    sv=np.concatenate([[.015,1e-5,1e-5] if s.v=='front' else [.015,.006,.010] for s in shots]);dv=np.concatenate([s.at for s in shots]);Y=np.c_[Y0/stiff,V*sv].astype(np.float32);ww=w.copy()
    HH=0
    if H is not None and len(H): h=np.c_[H/stiff,np.zeros((len(H),3*m))].astype(np.float32);HH=(h.T@h).astype(float)
    # ways that no border and no tie feels stay where they are
    ft=np.sqrt(np.einsum('ij,ij,i->j',Y,Y,w))/soft_;z0=np.r_[z*stiff,dv/sv];use=ft>.25;use[n:]=True
    if not np.isscalar(HH): use|=np.sqrt(np.diag(HH))>.25;HH=HH[np.ix_(use,use)]
    Y=Y[:,use];rhs=t+Y@z0[use]
    for _ in range(4): YW=Y*(ww/soft_**2)[:,None].astype(np.float32);q=np.linalg.solve((Y.T@YW).astype(float)+HH+np.eye(Y.shape[1]),YW.T@rhs);e=Y@q-rhs;ww=np.where(hold,w,w/(1+(e/c)**2))
    z0[use]=q;q=z0;return q[:n]/stiff,(q[n:]*sv).reshape(m,3),e
# ---------------------------------------------------------------- what touches stays touching
def touching(M):
    """pairs of pieces that meet, and places where they do: points of B's skin at A"""
    D={i['name']:set(deps(i['q'])) for i in M.N};hd=[k for k,i in enumerate(M.N) if len(i['pts']) and i['U'] is not None]
    def one(ab):
        a,b=ab;B_=M.N[b];p=B_['pts'];U=M.N[a]['U'];k=((p>U.lo-.004)&(p<U.hi+.004)).all(1)
        if k.sum()<3: return None
        p=p[k];p=p[::max(1,len(p)//2500)];d=U(p)
        if d.min()>.003: return None
        m=np.abs(d)<.007
        if m.sum()<3: m=d<np.quantile(d,.1)+1e-6
        cv=p[(d>-.028)&(d<-.0072)];p=p[m];q=[p[np.abs(U(p)).argmin()]]
        many=len(B_['q']['shapes']);many=many if many<=16 else 8 # every nail has its own place on its finger
        for _ in range(max(7,3*many-1)):
            d2=np.min([((p-x)**2).sum(1) for x in q],0);j=d2.argmax()
            if d2[j]>.02**2: q.append(p[j])
        if len(cv): # thinly covered by the other: must stay covered
            z=[cv[U(cv).argmax()]]
            for _ in range(9):
                d2=np.min([((cv-x)**2).sum(1) for x in z],0);j=d2.argmax()
                if d2[j]>.02**2: z.append(cv[j])
            q=q+z
        q=A(q);return q,U(q),B_['U'](q)
    L=[(a,b) for a in hd for b in hd if a!=b and M.N[a]['name'] not in D[M.N[b]['name']] and M.N[b]['name'] not in D[M.N[a]['name']] and (M.N[a]['U'].lo-.004<M.N[b]['U'].hi).all() and (M.N[b]['U'].lo-.004<M.N[a]['U'].hi).all()]
    return [(M.N[a]['name'],M.N[b]['name'],*r) for (a,b),r in zip(L,pmap(one,L)) if r]
def depth(M,T):
    """how deep each touching pair sits in each other now (minus = a gap)"""
    o={}
    for a,b,*_ in T:
        if a not in M.I or b not in M.I or not len(M.I[b]['pts']) or M.I[a]['U'] is None: continue
        p=M.I[b]['pts'];U=M.I[a]['U'];p=p[((p>U.lo-.03)&(p<U.hi+.03)).all(1)];o[a,b]=-float(U(p[::max(1,len(p)//3000)]).min()) if len(p) else -.03
    return o
def ties(M,T,go=None):
    """rows for solving: skin of A and skin of B at a touching place must go the same way. go: how far each place has been carried along with B"""
    O=[];ix={i['name']:k for k,i in enumerate(M.N)}
    for m,(a,b,q0,fa,fb) in enumerate(T):
        if a not in ix or b not in ix: continue
        UA,UB=M.N[ix[a]]['U'],M.N[ix[b]]['U']
        if UA is None or UB is None: continue
        q=q0.copy() if go is None else (q0+go[m]).astype(np.float32)
        for _ in range(3): q=q-(UB(q)-fb)[:,None]*norm(grad(UB,q)) # follow B's skin
        na,nb=grad(UA,q),grad(UB,q);n=len(q);ua=UA(q);cv=fa<-.007;out=ua>-.0035;O.append(dict(shot=-1,k=ix[a],other=np.full(n,ix[b]),t=np.where(cv,np.where(out,np.clip(-.0055-ua,-.02,0),0),np.clip(fa-ua,-.02,.02)),w=np.where(cv,np.where(out,1.6,.1),1.6*np.exp(-np.abs(fa)/.005)+.1),free=np.where(cv,0,.0025+.3*np.abs(fa)),q=q,nn=na,a=np.ones(n),q2=q,nn2=nb,b=np.zeros(n),at=m,n=np.zeros((n,2)),u=np.zeros(n),z=np.zeros(n)))
    return O
def finer(js,O,M,px):
    """what the numbers cannot say yet: which pieces differ left and right, and where a shape needs more points. Gives a list of changes"""
    ix={q['name']:b for b,q in enumerate(js['pieces'])};E={};D=[]
    for o in O:
        i=M.N[o['k']];w=o['w'];E.setdefault(i['base'],[]).append((i['flip'],w,o['t'],o['n'],o['u'],o['z'],o['shot']))
    odd=set();rough={b:max(np.quantile(np.abs(e[2][e[1]>.05]),.8) if (e[1]>.05).sum()>5 else 0 for e in L)/px for b,L in E.items()}
    for b,L in E.items():
        if not js['pieces'][b].get('mirror'): continue
        v=[]
        for sd in(False,True):
            Q=[(w,t,n*(np.array([-1,1]) if sd else 1),u*(-1 if sd else 1),z) for f,w,t,n,u,z,k in L if f==sd and k in M.flat]
            if not Q: break
            w,t,n,u,z=(np.concatenate(q) for q in zip(*Q));uc,zc=u.mean(),z.mean();J=np.c_[n[:,0],n[:,1],n[:,0]*(u-uc),n[:,1]*(z-zc),n[:,0]*(z-zc)-n[:,1]*(u-uc)]/.004;W=J*w[:,None];l=max(np.ptp(u),np.ptp(z),.02);x=np.linalg.solve(J.T@W+np.diag([1,1,l*l,l*l,l*l]),W.T@(t/.004));v.append((x,l,w.sum()))
        if len(v)==2 and min(v[0][2],v[1][2])>3:
            d=v[0][0]-v[1][0];l=v[0][1]
            if max(abs(d[0]),abs(d[1]),abs(d[2:]).max()*l*.5)>1.6*px: odd.add(b)
    dp={b:{ix[n[:-2] if n.endswith(' R') else n] for n in deps(q) if (n[:-2] if n.endswith(' R') else n) in ix} for b,q in enumerate(js['pieces'])};mir={b for b,q in enumerate(js['pieces']) if q.get('mirror')}
    while True: # things that lie on each other are parted together
        n={b for b in mir for c in odd if b in dp[c] or c in dp[b]}|odd
        if n==odd: break
        odd=n
    return odd,{b for b,r in rough.items() if r>1.5}
def part(js,js0,odd,rough):
    """makes those changes, in the figure and in its first version alike"""
    P_=[[],[]];pr={q['name'] for q in js['pieces'] if q.get('mirror')}
    for b,(q,q0) in enumerate(zip(js['pieces'],js0['pieces'])):
        q,q0=copy.deepcopy(q),copy.deepcopy(q0)
        if b in rough: [denser(c,c0) for c,c0 in zip(q['shapes'],q0['shapes'])]
        for o,z in zip(P_,(q,q0)):
            if b not in odd: o.append(z);continue
            r=copy.deepcopy(z);r['name']+=' R';r['shapes']=[K.mirrored(c,pr) for c in r['shapes']];r['flipped']=True
            if 'places' in r: r['places']=[[-a[0],*a[1:]] for a in r['places']]
            for y in(z,r): y.pop('mirror');o.append(y)
    return dict(js,pieces=P_[0]),dict(js0,pieces=P_[1])
def denser(c,c0):
    """more points on the same line, at the same spots in both"""
    t=c['type'];f=lambda Q:np.array(Q,float)
    if t in('wear','plate') and 'outline' in c and len(c['outline'])<40:
        Q,sm=f(c['outline']),c.get('smooth_outline') or c.get('smooth') and t=='plate';gap=max(.055,np.ptp(Q,axis=0).max()*.12);n=len(Q);k=[min(3,int(l/gap)) for l in np.linalg.norm(np.roll(Q,-1,0)-Q,axis=1)]
        for z in(c,c0):
            Q=f(z['outline']);o=[]
            for i in range(n):
                a,b=Q[i],Q[(i+1)%n];o.append(a.tolist())
                if k[i] and sm: o.append(((9*a+9*b-Q[i-1]-Q[(i+2)%n])/16).tolist())
                elif k[i]: o+=[(a+(b-a)*j/(k[i]+1)).tolist() for j in range(1,k[i]+1)]
            z['outline']=o
    if t=='rings' and len(c['rings'])<16:
        w=np.abs(np.diff(f(c['rings'])[:,0]))>.07
        for z in(c,c0):
            R=f(z['rings']);y=[]
            for a,b,k in zip(R[:-1,0],R[1:,0],w): y+=[a]+([(a+b)/2] if k else [])
            y=np.array(y+[R[-1,0]]);sg=1 if R[-1,0]>R[0,0] else -1;z['rings']=np.stack([y]+[S.curve(y*sg,R[:,0]*sg,R[:,i]) for i in range(1,5)],1).tolist()
    if t=='tube' and not c.get('closed') and 'part' not in c and 'knit' not in c and c.get('op','add')=='add':
        Q=f(c['points']);n=len(Q);fr=lambda z:(lambda r:r if len(r)==n else np.interp(np.linspace(0,1,n),np.linspace(0,1,len(r)),r))(np.atleast_1d(f(z.get('r',.01))));r=fr(c)
        if n<8 and Q.shape[1]==3 and not c.get('on') and r.max()>.025:
            w=[np.linalg.norm(Q[i+1]-Q[i])>max(.07,r[i],r[i+1]) for i in range(n-1)]
            for z in(c,c0):
                K_=np.c_[f(z['points']),fr(z)];o=[]
                for i in range(n-1):
                    a,b=K_[i],K_[i+1];o.append(a)
                    if w[i]: p=K_[i-1] if i else 2*a-b;q=K_[i+2] if i+2<n else 2*b-a;o.append((9*a+9*b-p-q)/16 if n>2 else (a+b)/2)
                o=np.array(o+[K_[-1]]);z['points']=o[:,:3].tolist();z['r']=np.maximum(o[:,3],.0008).tolist()
        if r.max()>.05 and 'flat' not in c: c['flat']=c0['flat']=1.
def cost(M,sh,px=.006):
    """how badly every dot fits: wrong material, or outside the picture, or picture without model"""
    b=sh.box;bx=(min(b[:2])-.05,max(b[:2])+.05,b[2]-.05,b[3]+.05);I,T=M.draw(sh.v,bx,px);h=I.shape;U,Z=np.meshgrid(bx[0]+(np.arange(h[0])+.5)*px,bx[2]+(np.arange(h[1])+.5)*px,indexing='ij');al=sh.get(sh.al,U,Z);m=np.array([sh.mi[i['mat']] for i in M.N]+[0])[I];L=sh.get(sh.L,U,Z,m,-3.);return np.where(I<0,al,np.where(al<.5,1-al*.5,-L/3*.6)),I
def learn(M,shots,mats):
    """the real colours of every material, from where the model has it now"""
    for sh in shots:
        if sh.set=='head': continue
        c,I=cost(M,sh);px=.006;b=sh.box;h=I.shape;U,Z=np.meshgrid(min(b[:2])-.05+(np.arange(h[0])+.5)*px,b[2]-.05+(np.arange(h[1])+.5)*px,indexing='ij');x,y=sh.at2(U,Z);x,y=np.round(x).astype(int),np.round(y).astype(int);ok=(x>=0)&(x<sh.W)&(y>=0)&(y<sh.h)&(I>=0);m=np.array([sh.mi[i['mat']] for i in M.N]+[-1])[I]
        er=ok.copy()
        for a in(0,1):
            for s in(1,-1,2,-2): er&=np.roll(m,s,a)==m
        ok=er;ok[ok]&=sh.in_[y[ok],x[ok]];yield sh,m[ok],sh.bin[y[ok],x[ok]]
def colours(M,shots,mats):
    n=len(mats);H=np.zeros((n,20,24,24))
    for sh,m,b in learn(M,shots,mats): np.add.at(H,(m,b[:,0],b[:,1],b[:,2]),1)
    for a in(1,2,3): H=(np.roll(H,1,a)+2*H+np.roll(H,-1,a))/4
    tot=H.sum((1,2,3));H=H/np.maximum(tot,1)[:,None,None,None];mx=H.max(0)+1e-5
    for sh in shots:
        b=sh.bin;p=np.stack([(H[k]/mx)[b[...,0],b[...,1],b[...,2]] for k in range(n)]);g=np.clip(tot/400,0,1)[:,None,None]*.65;sh.like(sh.like0*(1-g)+p*g)
def table(M,Kn,js): return np.array([(lambda d,i:d[i])(*look_up(js,k['path'])) for k in Kn],float)
STAGES=[dict(R=.09,vote=.08,tau=.03,far=1.6,own=.5,c=.02),dict(R=.06,vote=.05,tau=.025,far=1.3,own=.8,c=.016),dict(R=.045,vote=.03,tau=.02,far=1.,own=1.,c=.012),dict(R=.035,vote=.02,tau=.015,far=1.,own=1.,c=.010),dict(R=.03,vote=0,finer=1,tau=.012,far=1.,own=1.,c=.008),dict(R=.025,vote=0,tau=.010,far=1.,own=1.,c=.007),dict(R=.02,vote=0,tau=.010,far=1.,own=1.,c=.006)]
def pictures(pc,js):
    global PICS
    PICS=pc;I=pc.I['sets'];mats=list(js['materials']);main='dressed' if 'dressed' in I else 'body';L=[(main,v,w) for v,w in(('front',1.),('side',.6),('back',.7)) if v in I[main]];o=[Shot(pc,s,v,[js['materials'][m] for m in mats],w) for s,v,w in L];Mi={m:i for i,m in enumerate(mats)}
    for s in o: s.mi=Mi
    return o,Mi,mats
def fit(js,pc,only=None,talk=say,stages=STAGES):
    t0=time.time();first=copy.deepcopy(js);shots,Mi,mats=pictures(pc,js);M=Model(js);bend0={i['name']:i['bend'] for i in M.N};T=touching(M);deep0=depth(M,T);size0={i['name']:float(np.sort(np.ptp(i['pts'],0))[0]) if len(i['pts']) else 0. for i in M.N};score=lambda M:[cost(M,s) for s in shots]
    def ready(M,js): Kn=[k for k in knobs(M) if not only or js['pieces'][k['b']]['name'] in only];PK=[dict(path=('pieces',M.I[b]['base'],'probe'),b=M.I[b]['base'],pos=np.array(x*A([-1,1,1]) if M.I[b]['flip'] else x,float),way=np.eye(3)[a]*(-1 if a==0 and M.I[b]['flip'] else 1),kind='place',pr=(),s=1.,own=1.,sh=None,big=1.) for _,b,q,_,_ in T for x in q for a in range(3)];B,who=basis(M,Kn+PK,js);n=len(Kn);return Kn,B[:n],who,np.zeros(B.shape[1]),np.ones(B.shape[1]),B[n:]
    def went(z): d=(PB@z).reshape(-1,3);return np.split(d,np.cumsum([len(t[2]) for t in T])[:-1]) if T else []
    Kn,B,who,z,stiff,PB=ready(M,js);talk(f'  {len(Kn)} numbers, {B.shape[1]} ways to change, {len(M.N)} pieces, {len(T)} touching pairs, {time.time()-t0:.0f} s')
    def seen(M,S):
        o={}
        for si,(_,i) in enumerate(S):
            for k,c in zip(*np.unique(i[i>=0],return_counts=True)): o[si,M.N[k]['name']]=int(c)
        return o
    seen0=seen(M,score(M))
    def harm(N,S0,S1,d0):
        """pieces that got worse: dots, bumps or flattened relief, lost contact"""
        r={M.N[k]['base']:'dots' for k in worse(M,N,S0,S1)};lim=1.15
        for i in N.N:
            o=bend0.get(i['name']);old=M.I.get(i['name'],{}).get('bend',o)
            if o and i['bend'] and not i['hidden'] and (i['bend']/o>lim and i['bend']>old*1.01 or i['bend']/o<1/lim and i['bend']<old*.99): r[i['base']]='shape'
        for (a,b),d in depth(N,T).items():
            o=deep0[a,b];e=min(size0[a],size0[b]);w=max(o,0)*.5-.0015-d;v=d-o-max(.004,.35*e)
            if w>0 and d<d0.get((a,b),9)-1e-4 or v>0 and d>d0.get((a,b),-9)+1e-4: r[N.I[a]['base']]=r[N.I[b]['base']]='contact'
        v0,v1=seen(M,S0),seen(N,S1)
        for k,c in seen0.items(): # what could be seen must stay in sight
            if c>8 and v1.get(k,0)<.72*c and v1.get(k,0)<v0.get(k,0)*.97 and k[1] in N.I: r[N.I[k[1]]['base']]='gone'
        return r
    th0=table(M,Kn,js);out0=margins(M)
    for n,st in enumerate(stages):
        t1=time.time();colours(M,shots,mats)
        if st.get('finer'):
            O=pulls(M,shots,Mi,st);M.flat={k for k,q in enumerate(shots) if q.v!='side'};odd,rough=finer(js,O,M,shots[0].px)
            if only: odd=set();rough&={b for b,q in enumerate(js['pieces']) if q['name'] in only}
            nm=[js['pieces'][b]['name'] for b in odd];T=[(a,b,(q+g).astype(np.float32),x,y) for (a,b,q,x,y),g in zip(T,went(z))];js,first=part(js,first,odd,rough);M=Model(js);out0=margins(Model(first));Kn,B,who,z,stiff,PB=ready(M,js);stiff=stiff*1.4;th0=table(M,Kn,js);talk(f'  left and right on their own: {", ".join(nm) or "none"}; {len(Kn)} numbers')
        S0=score(M);now=tot(S0);ta=time.time();O=pulls(M,shots,Mi,st)+ties(M,T,went(z));tb=time.time();X=slopes(M,Kn,O);Y=X@B;t2=time.time()
        P3=np.split(PB.reshape(-1,3,B.shape[1]),np.cumsum([len(t[2]) for t in T])[:-1]) if T else []
        for o in O:
            if o['shot']<0: Y[o['r0']:o['r0']+len(o['t'])]+=np.einsum('na,naz->nz',o['nn'],P3[o['at']]) # B's skin is carried through A
        z1,at1,e=solve(Y,O,shots,z,stiff,c=st['c'],H=np.concatenate([Z@B[j] for j,Z in M.rel])/.0022 if M.rel else None);at0=[q.at.copy() for q in shots];tc=time.time();got=None;zt=z1;why={};d0=depth(M,T);kb=np.array([k['b'] for k in Kn]);still={b for b,q in enumerate(js['pieces']) if q.get('fit')=='move'};tr=0
        tie=np.concatenate([np.arange(o['r0'],o['r0']+len(o['t'])) for o in O if o['shot']<0]+[np.zeros(0,int)]).astype(int);tw=np.concatenate([o['w'] for o in O if o['shot']<0]+[np.zeros(0)])[:,None];Yt=Y[tie]/stiff*tw
        def make(zt,N=None):
            """the numbers for these ways; stiff pieces only move as they are. N: first draft, its lost contacts are put right"""
            if N is not None and len(tie):
                L=ties(N,T,went(zt));t=np.concatenate([o['t'] for o in L]);f=np.concatenate([o['free'] for o in L])
                if len(t)==len(tie): t=np.sign(t)*np.maximum(np.abs(t)-f,0);w=np.where(t!=0,1.,.25)[:,None];A_=Y[tie]/stiff*w;zt=zt+A_.T@np.linalg.solve(A_@A_.T+np.eye(len(tie))*.0015**2,t*w[:,0])/stiff
            x=th0+B@zt-now_
            for b in still:
                j=np.where(kb==b)[0];pk=[i for i in j if Kn[i]['kind']=='place'];w=np.array([Kn[i]['way'] for i in pk]);v=np.linalg.lstsq(w,x[pk],rcond=None)[0] if pk else 0;x[j]=0;x[pk]=w@v if pk else 0
            for v in tw: x[v]=x[v].mean()
            jn=add(js,Kn,x);mend(jn,first);Mn=Model(jn);j2=clear(Mn,out0)
            if j2: jn=j2;Mn=Model(jn)
            return zt,jn,Mn
        now_=table(M,Kn,js);tw=twins(js,Kn)
        log=[];last=n>=len(stages)-2
        for tr in range(3 if last else 2): # the whole step; then calmer for pieces that came to harm
            for q,v,a in zip(shots,at1,at0): q.at=v if tr<2 else (a+v)/2
            if tr==2: zt=(zt+z)/2
            zt,jn,Mn=make(zt);S1=score(Mn);new=tot(S1);h=harm(Mn,S0,S1,d0);bad=[b for b in h if h[b]!='dots'];gone=[b for b in h if h[b]=='gone'];g=new+.03*len(bad)+.3*len(gone);log+=[new,len(bad)]
            if new<now*1.005 and (got is None or g<got[0]): got=(g,jn,Mn,[q.at.copy() for q in shots],zt,new,len(bad))
            if not bad or not gone and got and (not last or tr) and new<now: break
            why.update(h);still|={b for b in h if h[b]=='shape'} if last else set();m=np.isin(who,list(h));stiff=np.where(m,stiff*1.4,stiff);zt=np.where(m,z+.5*(zt-z),zt);m=np.isin(who,gone);zt=np.where(m,z,zt);stiff=np.where(m,stiff*8,stiff)
        if got: # what would vanish keeps the numbers it had
            for _ in range(2):
                back=[b for b,k in harm(got[2],S0,score(got[2]),d0).items() if k=='gone' and got[1]['pieces'][b]!=js['pieces'][b]]
                if not back: break
                jb=copy.deepcopy(got[1])
                for b in back: jb['pieces'][b]=copy.deepcopy(js['pieces'][b])
                Mb=Model(jb);nb=tot(score(Mb));why.update({b:'gone' for b in back})
                if nb>now*1.005: got=None;break
                got=(got[0],jb,Mb,got[3],got[4],nb,got[6])
        if os.environ.get('FIT_LOG'): talk('   ',f'borders {tb-ta:.1f} slopes {t2-tb:.1f} solve {tc-t2:.1f} tries {time.time()-tc:.1f} s',[round(x,2) for x in log],{js['pieces'][b]['name']+':'+k for b,k in h.items() if k!='dots'})
        r=np.concatenate([o['t'] for o in O if o['shot']>=0]);w=np.concatenate([o['w'] for o in O if o['shot']>=0]);talk(f'  round {n+1}: {len(r)} border points, off {np.average(np.abs(r),weights=w)/shots[0].px:.2f} px, dots wrong {now:.2f} -> {got[5] if got else now:.2f}%, {got[6] if got else 0} hurt, tries {tr+1} ({t2-t1:.0f}+{time.time()-t2:.0f} s)'+''.join(f'; held for {k}: '+', '.join(js['pieces'][b]['name'] for b in why if why[b]==k) for k in('shape','contact','gone') if k in why.values()))
        if got:
            _,js,M,at,z,*_=got;th0=table(M,Kn,js)-B@z
            for q,a in zip(shots,at): q.at=a
        else:
            for q,a in zip(shots,at0): q.at=a
            talk('    not taken')
    return js,M,shots,Kn,table(M,Kn,js)-table(M,Kn,first),Mi,first
def tot(S_):
    """dots that do not fit, in percent of the figure"""
    return float(sum(c.sum() for c,_ in S_)/sum((i>=0).sum() for _,i in S_)*100)
def worse(M,N,S0,S1):
    g={}
    for (c0,i0),(c1,i1) in zip(S0,S1):
        d=c1-c0
        for I in(i0,i1):
            for k in np.unique(I):
                if k>=0: g[k]=g.get(k,0)+float(d[I==k].sum())/max(60.,(i0==k).sum())
    return [k for k,v in g.items() if v>.05]
# ---------------------------------------------------------------- measuring
def edge(m): e=m&~(np.roll(m,1,0)&np.roll(m,-1,0)&np.roll(m,1,1)&np.roll(m,-1,1));return np.stack(np.where(e),1)
def dist(a,b): return np.concatenate([np.sqrt(((a[i:i+500,None]-b[None])**2).sum(2).min(1)) for i in range(0,len(a),500)]) if len(a) and len(b) else np.zeros(1)
def measure(js,pc,shots,Mi):
    """against the pictures as they are (moved only by what was found for each view)"""
    M=Model(js,1.5,.0022);o={}
    for sh in shots:
        if sh.set=='head': continue
        px=sh.px;b=sh.box;bx=(min(b[:2])-.06,max(b[:2])+.06,b[2]-.06,b[3]+.06);I,T=M.draw(sh.v,bx,px);U,Z=np.meshgrid(bx[0]+(np.arange(I.shape[0])+.5)*px,bx[2]+(np.arange(I.shape[1])+.5)*px,indexing='ij');p=sh.get(sh.al,U,Z)>.5;m=I>=0;a,b_=edge(m),edge(p);d=np.r_[dist(a,b_),dist(b_,a)];o[sh.v]=dict(iou=float((m&p).sum()/(m|p).sum()),mean=float(d.mean()),p95=float(np.quantile(d,.95)),I=I,U=U,Z=Z,px=px)
    O=pulls(M,shots,Mi,dict(R=.04,vote=.036,tau=.03));pl={}
    for q in O:
        if shots[q['shot']].set=='head': continue
        v=shots[q['shot']].v;ok=q['cf']>.2;o[v].setdefault('in',[]).append(np.abs(q['t'][ok&(q['other']>=0)])/shots[q['shot']].px);n=M.N[q['k']]['name']
        if ok.sum()>=8: pl.setdefault(n,{})[v]=(q['off']/shots[q['shot']].px,float(np.abs(q['t'][ok]).mean()/shots[q['shot']].px))
    for v in o: z=np.concatenate(o[v].get('in',[np.zeros(1)]));o[v]['inner']=float(z.mean());o[v]['inner95']=float(np.quantile(z,.95)) if len(z) else 0.
    return o,pl,M
def drawing(m,shots,M):
    """the picture with the borders of the model on it"""
    R=[]
    for sh in shots:
        if sh.set=='head': continue
        q=m[sh.v];px=q['px']/1.5;b=sh.box;bx=(min(b[:2])-.06,max(b[:2])+.06,b[2]-.06,b[3]+.06);I,T=M.draw(sh.v,bx,px*1.0);U,Z=np.meshgrid(bx[0]+(np.arange(I.shape[0])+.5)*px,bx[2]+(np.arange(I.shape[1])+.5)*px,indexing='ij');c=np.stack([sh.get(np.ascontiguousarray(sh.rgb[...,i]),U,Z,out=.78) for i in range(3)],-1);e=np.zeros(I.shape,bool);e[1:]|=I[1:]!=I[:-1];e[:,1:]|=I[:,1:]!=I[:,:-1];ou=np.zeros_like(e);bg=I<0;ou[1:]|=bg[1:]!=bg[:-1];ou[:,1:]|=bg[:,1:]!=bg[:,:-1];c=c*.8+.2;c[e]=[0,.95,1.];c[ou]=[1.,0,.6];c=c.transpose(1,0,2)[::-1]
        if sh.v=='back': c=c[:,::-1]
        R.append(c)
    h=max(len(r) for r in R);return np.concatenate([np.pad(r,((0,h-len(r)),(0,0),(0,0)),constant_values=.78) for r in R],1)
def png(p,c): h,w=c.shape[:2];subprocess.run(['magick','-size',f'{w}x{h}','-depth','8','rgb:-','-quality','92',p],input=(np.clip(c,0,1)*255).astype(np.uint8).tobytes(),check=True)
def follow(js,js0,Kn):
    """colours painted on a piece go along with it"""
    for b,q in enumerate(js['pieces']):
        ks=[k for k in Kn if k['b']==b and k['kind']=='place']
        if not ks or not q.get('paint'): continue
        P_=np.stack([k['pos'] for k in ks]);d=np.array([(lambda a,i:a[i])(*look_up(js,k['path']))-(lambda a,i:a[i])(*look_up(js0,k['path'])) for k in ks]);W=np.stack([k['way'] for k in ks]);l=.12*max(.1,ks[0]['big']);mir=q.get('mirror')
        def go(p,ax):
            g=np.array([1. if a in ax else 0. for a in range(3)]);x=np.zeros(3);x[ax]=p;o=np.zeros(3)
            for i in ax:
                w=np.exp(-(((P_-x)*g)**2).sum(1)/(2*l*l))*np.abs(W[:,i])+1e-9*np.abs(W[:,i]);o[i]=(w*d*np.sign(W[:,i])).sum()/(w.sum()+1e-9)
            return [round(float(v+o[i]),4) for v,i in zip(p,ax)]
        for c in q['paint']:
            two=[1,2] if c.get('seen') in('left','right') else [0,2];f=lambda p:go(p,two if len(p)==2 else [0,1,2])
            if 'at' in c: c['at']=f(c['at'])
            for k in('line','outline'):
                if k in c: c[k]=[f(p) for p in c[k]]
def tidy(x): return [tidy(v) for v in x] if isinstance(x,(list,tuple)) else {k:tidy(v) for k,v in x.items()} if isinstance(x,dict) else round(x,4) if isinstance(x,float) else x
def shake(js,by=.03,seed=1,whole=False):
    """for testing: every number a little wrong. whole: the plain hard way, else small shapes are shaken less and pieces also as a whole"""
    g=np.random.default_rng(seed);M=Model(js);Kn=knobs(M);x=np.zeros(len(Kn));mv={}
    for j,k in enumerate(Kn):
        if k['kind']=='place':
            if whole: x[j]=g.uniform(-by,by)
            else: m=mv.setdefault(k['b'],g.uniform(-by,by,3));x[j]=(m@k['way'])*.7+g.uniform(-1,1)*min(by*.5,.10*k['big'])
        elif k['kind']=='size': v,i=look_up(js,k['path']);x[j]=g.uniform(-.12,.12)*v[i]
        else: x[j]=g.uniform(-1,1)*k['s']*.7
    o=add(js,Kn,x);mend(o,js);return tidy(o)
def main(a):
    """./fit NAME [piece,piece]"""
    n=a[0];d=f'{HERE}/work/{n}';t=time.time();js=json.load(open(d+'/figure.json'));pc=P.Pics(n);only=set(a[1].split(',')) if len(a)>1 and not a[1].startswith('--') else None
    if only:
        no=only-{q['name'] for q in js['pieces']}
        if no: say('STOP: no such piece:',', '.join(no));return
    shots,Mi,_=pictures(pc,js);m0,p0,M0=measure(js,pc,shots,Mi);[say(f'  WRONG: {x}: {y}') for x,y in M0.bad];B=drawing(m0,shots,M0);j2,M,sh2,Kn,dl,Mi,js0=fit(js,pc,only);j2=tidy(j2);follow(j2,js0,Kn);m1,p1,M1=measure(j2,pc,sh2,Mi);C=drawing(m1,sh2,M1);w=max(B.shape[1],C.shape[1]);png(d+'/fit.jpg',np.concatenate([B,C]))
    say('match with the pictures (px = one picture dot):');names={}
    for v in m0: x,y=m0[v],m1[v];say(f"  {v}: covers {x['iou']*100:.1f}% -> {y['iou']*100:.1f}%, outline off {x['mean']:.1f} -> {y['mean']:.1f} px (worst 5%: {x['p95']:.0f} -> {y['p95']:.0f}), lines inside off {x['inner']:.1f} -> {y['inner']:.1f} px")
    r=[]
    for k,q in p1.items():
        e=max(z[1] for z in q.values())
        if e>4: r.append((e,k,max(q,key=lambda v:q[v][1])))
    r.sort(reverse=True)
    if r: say('  still off: '+', '.join(f'{k} {e:.0f} px ({v})' for e,k,v in r[:12]))
    for k,q in p1.items(): # pictures that want different heights, or left-right, of the same thing
        for a_,b_,i in(('front','side',1),('front','back',0),('front','back',1)):
            if a_ in q and b_ in q and abs(q[a_][0][i]-q[b_][0][i])>6 and q[a_][0][i]*q[b_][0][i]<0: say(f'  the pictures disagree about "{k}": {a_} wants it {"higher" if q[a_][0][i]>q[b_][0][i] and i else "lower" if i else "elsewhere"} than {b_} ({abs(q[a_][0][i]-q[b_][0][i]):.0f} px apart). Took the middle')
    mv={}
    for k,x in zip(Kn,dl):
        if k['kind']=='place': mv.setdefault(k['b'],[]).append(abs(x))
    L=sorted(((float(np.mean(v)),j2['pieces'][b]['name']) for b,v in mv.items()),reverse=True);say('  moved most: '+', '.join(f'{n_} {v:.3f}' for v,n_ in L[:8]))
    j2['fit']={f'{s.set}-{s.v}':[round(float(x),4) for x in s.at] for s in sh2};json.dump(j2,open(d+'/figure-fitted.json','w'));json.dump(dict(before={v:{k:x for k,x in q.items() if isinstance(x,float)} for v,q in m0.items()},after={v:{k:x for k,x in q.items() if isinstance(x,float)} for v,q in m1.items()},pieces={k:{v:[*map(float,z[0]),z[1]] for v,z in q.items()} for k,q in p1.items()}),open(d+'/fit.json','w'),indent=1);say(f'{time.time()-t:.0f} s. Written: work/{n}/figure-fitted.json. Look at work/{n}/fit.jpg (above: before, below: after)')
if __name__=='__main__':
    if len(sys.argv)<2: say('./fit NAME [piece,piece]')
    else: main(sys.argv[1:])
