import re,sys,os,json,math,time,subprocess,shutil,pickle,hashlib
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy,numpy as np,sdf as S,make as K,tool as Tl,look as L,pics as P,export as X,bones as B,moves as M,moves_look as Lk,review as Rv
HERE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));A_=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
class Stop(Exception): pass
def say(*a): print('>>',*a,flush=True)
D=lambda n:f'{HERE}/work/rig_{n}'
def armpit(js):
    """rig.armpit [[x,z] top,[x,z] bottom]: the line between arm and body, seen from the front, where they touch in the picture. A thin cut there, so that the arm can leave the body"""
    L=js.get('rig',{}).get('armpit')
    if L:
        (x0,z0),(x1,z1)=L;q=next((q for q in js['pieces'] if re.match('body|torso|trunk',q['name'])),js['pieces'][0]);l=float(np.hypot(x1-x0,z1-z0));w=float(np.degrees(np.arctan2(x1-x0,z0-z1)));c=[(x0+x1)/2,0,(z0+z1)/2]
        q['shapes']=q['shapes']+[dict(type='box',at=c,size=[.014*js.get('scale',2.)/2,1.2*js.get('scale',2.)/2,l],turn=[0,-w,0],op='cut',round=.003,melt=0,mirror=True)];q['armpit']=L
    return js
def read(n):
    p=D(n)+'/figure.json'
    if not os.path.exists(p): raise Stop(f'first: ./move new {n}')
    return armpit(json.load(open(p)))
def new(a):
    """./move new NAME: takes over the finished figure from work/NAME. Again later: takes the newest shape, keeps the bones you wrote"""
    n=a[0];s=f'{HERE}/work/{n}';d=D(n);os.makedirs(d,exist_ok=True)
    if not os.path.exists(s+'/figure.json'): raise Stop(f'there is no work/{n}/figure.json')
    js=json.load(open(s+'/figure.json'))
    if os.path.exists(d+'/figure.json'):
        old=json.load(open(d+'/figure.json'))
        if 'rig' in old: js['rig']=old['rig']
    json.dump(js,open(d+'/figure.json','w'),indent=1)
    if os.path.exists(s+'/figure-pictures.json'):
        shutil.copy(s+'/figure-pictures.json',d)
        for k in json.load(open(s+'/figure-pictures.json'))['sets']:
            if os.path.isdir(f'{s}/{k}'): shutil.copytree(f'{s}/{k}',f'{d}/{k}',dirs_exist_ok=True)
    say(f'work/rig_{n} is ready. Next: ./move mesh {n}')
def pics(n):
    """the pictures and the parts map lie with the figure itself"""
    return P.Pics(n if os.path.exists(f'{HERE}/work/{n}/figure-pictures.json') else 'rig_'+n)
class Sub:
    """a piece of a joined figure (a head built on its own), at its place on this one"""
    def __init__(s,U,j,name,mat): s.U,s.k,s.a=U,float(j['scale']),np.array(j['at'],np.float32);s.lo,s.hi=np.asarray(U.lo)*s.k+s.a,np.asarray(U.hi)*s.k+s.a;s.q=dict(U.q,material=mat);s.name=name;s.key=getattr(U,'key',name);s.reach=.03
    def __call__(s,p): return np.asarray(s.U(((np.asarray(p)-s.a)/s.k).astype(np.float32)),np.float32)*s.k
ONE=dict(sleeves='sleeve',arms='arm',forearms='forearm',hands='hand',gloves='glove',cuffs='cuff',boots='boot',shoes='shoe',feet='foot',soles='sole',legs='leg',bracers='bracer',shoulders='shoulder')
COAT=re.compile('skirt|robe|dress|coat|gown|kilt|hem|tabard|tunic|lining|apron|hauberk|mail|gambeson|kaftan')
def rigged(n,js,F):
    """figures with a parts map: the joined head becomes part of the figure, every piece gets the name the bones know, and what the parts list lays "on" something rests on it"""
    if not getattr(F.pics,'parts',None): return js,F
    import pmap as PT;T={t[1]:t[3] for t in PT.table(n)};sc=js.get('scale',2.)/2;names={}
    for U in F.P:
        w=U.name.split(' ');b=ONE.get(w[0],w[0]) if w[-1] in 'LR' else w[0];names[U.name]=' '.join([b,*[x for x in w[1:] if x!='L']]).replace(' edge','edge')
    def rests(it,side=None,seen=()):
        m=re.search(r'\bon ([\w,]+)',T.get(it,''));o=[]
        for x in m.group(1).split(',') if m else []:
            g=[names[U.name] for U in F.P if (side is None or not names[U.name].endswith(' R') and ' '+'L' not in U.name or names[U.name].endswith(' R')==side) and U.q.get('item')==x or U.name.split(' ')[0]==x]
            o+=g if g else rests(x,side,(*seen,x)) if x not in seen else []
        return o
    for U in F.P: # first read, then rename
        it=U.q.get('item') or U.name.split(' ')[0];me=names[U.name];q=U.q=dict(U.q);on=[x for x in dict.fromkeys(rests(it,U.name.endswith(' R') if U.name[-2:] in(' L',' R') else None)) if x!=me]
        if ' edge' in U.name: on=[me.split('edge')[0].split(' ')[0]]
        d=np.asarray(U.hi)-np.asarray(U.lo)
        if COAT.search(it) and T.get(it,'').split(' ')[0] not in('paint','flat','raised','trim') and U.lo[0]<0<U.hi[0] and d[0]>.3*sc and U.hi[2]<1.35*sc and U.lo[2]<.85*sc: q['moves']='skirt';on=[]
        q['rests']=on
    of={names[U.name]:U for U in F.P}
    def loops(a,b,d=0): return a==b or d<9 and any(loops(x,b,d+1) for x in of[a].q['rests'] if x in of)
    for me,U in of.items(): U.q['rests']=[x for x in U.q['rests'] if not loops(x,me)] # two things that lie on each other: the first one gives way
    js=dict(js,person=any(j['scale']*2<.2*js.get('scale',2.) for j,_ in F.joined.values()));P0=list(F.P);F.F={k:v for k,v in F.F.items() if v not in P0} if not P0 else {k:v for k,v in F.F.items() if all(v is not U for U in P0)}
    for U in P0: U.name=names[U.name];F.F[U.name]=U
    F.map={}
    for jn,(j,G) in getattr(F,'joined',{}).items():
        js=dict(js,materials={**js['materials'],**{jn+'.'+k:v for k,v in G.js['materials'].items()}});face=next((U.name for U in G.P if re.match('head|face|skull|helmet|mask',U.name)),G.P[0].name);new=lambda x:x if x not in F.F else x+'top';fn=new(face);S_=[]
        for U in G.P:
            nm=fn if U.name==face else new(U.name.replace(' L',''));V=Sub(U,j,nm,jn+'.'+U.q['material'])
            V.q['rests']=[fn] if U.name!=face else []
            V.q.pop('moves',None);S_.append(V);F.map[jn,U.name]=V
        for V in S_: F.F[V.name]=V;F.P.append(V)
    return js,F
def solids(n,js,F):
    """the finished pieces, the joined head with them"""
    O,k=L.objects(F,None,keep=D(n)+'/.keep')
    if getattr(F,'joined',None):
        F.box=[np.min([U.lo for U in F.P],0),np.max([U.hi for U in F.P],0)];J_=Tl.joined(js,F,None,False,list(O),{k_:G for k_,(j,G) in F.joined.items()})
    else: J_=[]
    return O,J_
def paired(F,O,J_):
    """after rigged(): the joined pieces under their new names"""
    if not J_: return O
    G={id(U):V for V in F.map.values() for U in [V.U]};return O+[(G[id(U)],o) for U,o in J_]
def figure(n):
    js=read(n);F=K.Figure(js,P.fitted(pics(n),js) if os.path.exists(D(n)+'/figure-pictures.json') else None).all();F.joined={}
    for j in js.get('joins',[]):
        q=dict(Tl.read(j['name']));q.get('ink') and q.update(ink=dict(q['ink'],wide=(js['ink']['wide'] if js.get('ink') and q.get('glow')==js.get('glow')==.6 else .0022)/j['scale']));F.joined[j['name']]=(j,K.Figure(q,P.fitted(P.Pics(j['name']),q)).all())
    for U in F.P: # thin cloth with a pressed seam gets holes unless the grid is finer than the cloth
        t=[c.get('thick',.02) for c in U.q['shapes'] if c.get('type')=='wear' and c.get('op','add')=='add']
        if t and min(t)<.016: h=min(t)/3;U.q=dict(U.q,step=min(U.q.get('step',9.),max(.0024,h)));U.key=f"{U.key} {h:.4f}"
    return js,F
def mesh(a):
    """./move mesh NAME [quick]: the light mesh (and the full one) with their own pictures. quick: without pictures, only to try movements"""
    n=a[0];q='quick' in a;t=time.time();bpy.ops.wm.read_factory_settings(use_empty=True);js,F=figure(n)
    if q: js.pop('pictures',None)
    O,J_=solids(n,js,F);k=sum(len(o.data.polygons) for _,o in O+J_);say(f'{len(O)+len(J_)} pieces, {k*2} faces, {time.time()-t:.0f} s');[say('  WRONG:',e) for e in F.err];js,F=rigged(n,js,F);O=paired(F,O,J_);sc=js.get('scale',2.);rg=js.get('rig',{});gone=set()
    for v,num,size in(('light',int(rg.get('faces',50000)),4096),('full',int(rg.get('full_faces',300000)),4096)):
        if q and v=='full' or ('light' in a and v=='full'): continue
        R=X.lighten(F,O,num,rg.get('head_from',sc*.78),[]);[r['v'].__imul__(np.array([.985,.985,1],np.float32)) for r in R if r['name'].split(' ')[0]=='lining'];tex=f'{D(n)}/{v}'
        if not q: X.bake(O,R,[1.9 if r['v'][:,2].mean()>rg.get('head_from',sc*.78) else 1. for r in R],size,tex,say,js.get('light')=='flat')
        elif os.path.exists(tex+'-colour.png'): os.remove(tex+'-colour.png')
        X.save(f'{D(n)}/{v}.npz',R);say(f'{v}: {sum(len(r["f"]) for r in R)} faces, {time.time()-t:.0f} s')
def hairs(F,js,D_):
    """long hair finds its own row of bones"""
    sc=js.get('scale',2.)/2;own=js.get('rig',{}).get('pieces',{});hd=[U for U in F.P if B.like(js,U) not in B.HAIRY+B.HARD and not B.supports(U.q)];f=lambda p:np.min([U(p) for U in hd],0)
    for U in F.P:
        if (B.like(js,U) not in B.HAIRY and not B.TAILS.search(U.name)) or own.get(U.name) in('worn','rigid') : continue
        g=f
        if B.TAILS.search(U.name): # a tail of hair hangs from the head, whatever it hangs beside
            hh=[V for V in F.P if V is not U and (re.match('head|cap$|hairform',V.name) or V.name in B.supports(U.q))];g=(lambda p,hh=hh:np.min([V(p) for V in hh],0)) if hh else f
        P_=B.Hair.find(U,g,sc)
        if P_:
            a=np.array(P_[0][:3]);on=min((d for d in D_ if d['type'] in('head','neck','spine')),key=lambda d:np.min(np.linalg.norm(np.array([p[:3] for p in d['points']])-a,axis=1)));say(f'  {U.name} swings by itself: {len(P_)-1} bones on the {on["name"]}');D_.append(dict(name='hair '+U.name,type='hang',on=on['name'],points=P_,of=U.name,spring=js.get('rig',{}).get('spring',1.6)))
def tune(n):
    """the settings of this character: work/rig_NAME/moves.json"""
    p=D(n)+'/moves.json'
    try: return json.load(open(p)) if os.path.exists(p) else {}
    except ValueError as e: raise Stop(f'work/rig_{n}/moves.json is not valid JSON: {e}')
class Body:
    """figure + bones + weights + mover. The bones and weights are kept in a file, so the second start is quick"""
    def __init__(s,n,rest='light',fresh=False):
        s.n=n;t=time.time();s.js=read(n);p=D(n)+f'/{rest}.npz';c=D(n)+'/.body.pkl';s._F=None
        if not os.path.exists(p): raise Stop(f'first: ./move mesh {n}')
        key=s.key0=s.key(p);s.P=X.load(p);s.V=np.concatenate([q['v'] for q in s.P]);bpy.ops.wm.read_factory_settings(use_empty=True);k=None
        if os.path.exists(c) and not fresh:
            try: k=pickle.load(open(c,'rb'))
            except Exception: k=None
        if k and k['key']==key: s.J,s.sk,s.raw,s.bones,s.half,s.kind,s.full=(k[q] for q in('J','sk','raw','bones','half','kind','full'))
        else:
            js_,F=figure(n);s.js,F=rigged(n,js_,F);s._F=F;s.J,D_=B.figure(F,s.js,say);hairs(F,s.js,D_);s.sk=B.Skeleton(D_);s.bind=B.Binding(F,s.js,s.sk,say);W=s.bind.all(s.P,say);s.half=B.Halves(s.sk);T=len(s.sk.all());s.raw=np.pad(W,((0,0),(0,T-W.shape[1])));s.bones=B.Few(s.bind);s.kind=dict(s.bind.kind);s.full=None;s.keep(c,key)
        s.sk.rig.L[0].d['move']=s.js.get('rig',{}).get('style','plain');s.half.fit(s.sk);T=len(s.sk.all());s.W=s.half.share(s.raw,T);s.k,s.w=B.top4(s.W);s.m=M.Mover(s.sk,s.bones,s.js,s.V,s.raw,tune(n));s.m.half=s.half;s.m.total=T;s.a=np.array([b.a for b in s.sk.all()]);say(f'{len(s.sk.all())} bones, {len(s.V)} points, {time.time()-t:.0f} s')
    def key(s,p):
        q=dict(s.js);q['rig']={k:v for k,v in q.get('rig',{}).items() if k not in('style','styles','moves','light_pixels','faces','full_faces')};h=hashlib.md5(json.dumps(q,sort_keys=True).encode());h.update(open(p,'rb').read());h.update(open(B.__file__,'rb').read());return h.hexdigest()
    def keep(s,c,key): pickle.dump(dict(key=key,J=s.J,sk=s.sk,raw=s.raw,bones=s.bones,half=s.half,kind=s.kind,full=s.full),open(c,'wb'));s.saved=(c,key)
    def weights_full(s,P_):
        """weights of the full mesh: they need the sculpture itself"""
        p=D(s.n)+'/full.npz';st=os.path.getmtime(p)
        if s.full is None or s.full[0]!=st:
            if s._F is None: b=Body(s.n,fresh=True);s.bind,s._F=b.bind,b._F
            s.full=(st,s.bind.all(P_,lambda *a:None).astype(np.float32));s.keep(D(s.n)+'/.body.pkl',s.key0)
        return s.full[1]
    def skin(s,R_,p):
        o=np.zeros_like(s.V,float)
        for i in range(4): k=s.k[:,i];o+=s.w[:,i:i+1]*(np.einsum('nij,nj->ni',R_[k],s.V-s.a[k])+p[k])
        return o
def textures(n,v='light'):
    p=f'{D(n)}/{v}';return {k:f'{p}-{k}.png' for k in('colour','normal','surface')} if os.path.exists(p+'-colour.png') else None
def joints(a):
    """./move bones NAME: shows where the joints are. Wrong ones: write them in figure.json under "rig" """
    n=a[0];b=Body(n);S_=Lk.Show(b.js,b.P,12);S_.floor.hide_render=True;lo,hi=b.V.min(0),b.V.max(0);c=(lo+hi)/2;size=float((hi-lo).max())*1.08;o=[]
    N=[(k,np.array(v,float)) for k,v in b.J.items() if k in B.JOINTS]
    for v,az,sd in(('front',0,False),('side',90,True)): p=f'{D(n)}/shots/b-{v}.png';os.makedirs(D(n)+'/shots',exist_ok=True);S_.shot(p,az,c,size,1000,0,.95);Lk.bonespic(p,p,b.sk.B+[x for x in b.sk.X if x.name.startswith('skirt')],c,size,1000,.95,sd,N);o.append(p)
    subprocess.run(['magick',*o,'+append','-quality','90',D(n)+'/bones.jpg'],check=True);say('joints: '+json.dumps({k:np.round(v,3).tolist() for k,v in N}));say(f'look at work/rig_{n}/bones.jpg')
VIEW=dict(front=0,left=90,back=180,right=-90,quarter=35,quarter2=-35,behind=145,behind2=-145)
def pose(a):
    """./move pose NAME "t pose,a pose" front,quarter [x,y,z size]"""
    n=a[0];b=Body(n);S_=Lk.Show(b.js,b.P,24,textures(n));R_=[];T_=[];cl=[float(q) for q in a[3].split(',')] if len(a)>3 else None;os.makedirs(D(n)+'/shots',exist_ok=True)
    for i,q in enumerate(a[1].split(',')):
        nm,_,fr=q.partition('@')
        if nm in M.POSES or nm in('picture','t pose','a pose'): Ro,po=b.m.pose(nm);k=0
        else: Ro,po,inf=b.m.clip(nm);k=int(float(fr or 0)*(len(Ro)-1))
        v=b.skin(Ro[k],po[k]);S_.put(v);lo,hi=v.min(0),v.max(0);c=(lo+hi)/2 if not cl else cl[:3];size=float((hi-lo).max())*1.06 if not cl else cl[3];r=[];t=[]
        for w in(a[2] if len(a)>2 else 'front,quarter,left').split(','): r.append(S_.shot(f'{D(n)}/shots/p{i}-{w}.png',VIEW[w] if w in VIEW else float(w),c,size,620 if not cl else 760,6 if not cl else 8,1.));t.append(f'{q} {w}')
        R_.append(r);T_.append(t)
    Lk.sheet(R_,D(n)+'/pose.jpg',T_);say(f'look at work/rig_{n}/pose.jpg')
def film(a):
    """./move film NAME walk,jump left,quarter [pictures] [x,y,z,size]: a row of pictures from a movement"""
    n=a[0];b=Body(n);S_=Lk.Show(b.js,b.P,10,textures(n));N=int(a[3]) if len(a)>3 else 8;cl=[float(q) for q in a[4].split(',')] if len(a)>4 else None;R_=[];T_=[];os.makedirs(D(n)+'/shots',exist_ok=True)
    for i,q in enumerate(a[1].split(',')):
        Ro,po,inf=b.m.clip(q);K_=[int(round(j*(len(Ro)-(0 if inf['loop'] else 1))/(N if inf['loop'] else N-1))) for j in range(N)];VV=[b.skin(Ro[k],po[k]) for k in K_];lo,hi=np.min([v.min(0) for v in VV],0),np.max([v.max(0) for v in VV],0);lo[2]=min(lo[2],0);c=(lo+hi)/2 if not cl else cl[:3];size=float((hi-lo)[2]*1.05) if not cl else cl[3];asp=min(1.3,max(.7,float(max((hi-lo)[:2])/(hi-lo)[2]))) if not cl else 1.
        for w in a[2].split(','):
            r=[]
            for j,v in enumerate(VV): S_.put(v);r.append(S_.shot(f'{D(n)}/shots/f{i}-{w}-{j}.png',VIEW[w],c,size,380,4,asp))
            R_.append(r);T_.append([f'{q} {w}']+[f'{k/60:.2f} s' for k in K_[1:]])
    Lk.sheet(R_,D(n)+'/film.jpg',T_);say(f'look at work/rig_{n}/film.jpg')
def strip(a):
    """./move strip NAME walk,run: one large sheet for every move, from the side, the front and a quarter view"""
    n=a[0];b=Body(n);t=time.time();o=Rv.strips(b,D(n),a[1].split(',') if len(a)>1 else moves_of(b.js),textures(n),a[2] if len(a)>2 else D(n)+'/strips');say(f'{time.time()-t:.0f} s');[say('look at '+os.path.relpath(p,HERE)) for p in o]
def measure_(a):
    """./move measure NAME walk,run: faults in numbers, for whoever works on the kit. faults: close pictures of the worst. numbers: all numbers"""
    b=Body(a[0]);t=time.time();m=Rv.Measure(b);C=[(q,*b.m.clip(q)) for q in(a[1].split(',') if len(a)>1 and a[1]!='all' else moves_of(b.js))];F,St=Rv.report(m,C);F=sorted([f for f in F if f.size>=1],key=lambda f:-f.size);[say('  %.1f '%f.size+l) for f,l in zip(F,Rv.lines(F))]
    if 'numbers' in a:
        for k,v in St.items(): say(f'  {k}: '+', '.join(f'{x} {y:.3g}' for x,y in v.items()))
    if 'faults' in a: say('look at '+str(Rv.closeups(b,D(a[0]),F,C,textures(a[0]),D(a[0])+'/faults.jpg')))
    say(f'{time.time()-t:.0f} s, {len(F)} faults, sum {Rv.score(F):.1f}')
def review(a):
    """./move review NAME [walk,run]: measures every move, tries out better settings, makes the pictures to look at. At most three rounds. yes: takes over the advice that was tried out. again: from the start"""
    n=a[0];b=Body(n);q=[x for x in a[1:] if x not in('again','quick','yes')]
    b.every=moves_of(b.js)
    try: Rv.review(b,D(n),q[0].split(',') if q else moves_of(b.js),textures(n),D(n)+'/moves.json',M.Wk,say,'again' in a,'quick' not in a,'yes' in a)
    except ValueError as e: raise Stop(e)
def moves_of(js):
    rg=js.get('rig',{});o=['idle','walk','run','jump','attack','wave','roar'];o+=[q for q in rg.get('moves',[]) if q not in o];sty=rg.get('styles',['brute','soldier','old','waddle']);own=rg.get('style');return o+[f'walk:{q}' for q in sty if q!=own and q in M.gaits.TWO]
def check(b,clips,say=say):
    """do the feet stand still on the floor, and do they stay above it"""
    foot={};V=b.V;W=b.raw;res={};g0=float(V[:,2].min());e=.004*b.m.sc
    for l in b.sk.rig.legs:
        ids=[q.id for q in b.sk.B if (q.limb is l and q.i>=2) or (q.limb is not l and q.parent is not None and q.parent.limb is l)];g=np.where((W[:,ids].sum(1)>.8)&(V[:,2]<g0+.02*b.m.sc))[0]
        if len(g): foot[l.name]=g[::max(1,len(g)//300)]
    kv=(b.V,b.k,b.w);say(f'  the soles are at {g0:+.3f} in the picture; feet with points under them: {len(foot)}')
    for nm,Ro,po,i in clips:
        N=len(Ro);v=float(i.get('speed',0) or 0);D_=[];low=9.;P2={}
        for n,g in foot.items():
            b.V,b.k,b.w=kv[0][g],kv[1][g],kv[2][g];P_=np.array([b.skin(Ro[k],po[k]) for k in range(N)]);P2[n]=P_;low=min(low,P_[...,2].min()-g0)
        b.V,b.k,b.w=kv;fl=[P_[k][...,2].min() for P_ in P2.values() for k in range(N)];fl=g0
        for n,P_ in P2.items():
            nx=np.roll(P_,-1,0) if i['loop'] else np.r_[P_[1:],P_[-1:]];d=(nx-P_)[...,:2]*60;t=(P_[...,2]<fl+e)&(nx[...,2]<fl+e)
            for k in range(N):
                if t[k].sum()>2: D_.append(np.median(d[k][t[k]],0))
        D_=np.array(D_ or np.zeros((0,2)))
        if len(D_) and v: pass
        sl=np.linalg.norm(D_-[0,v],axis=1) if len(D_) else np.array([np.nan]);air=1-len(D_)/(N*max(1,len(foot)));res[nm]=(sl.mean(),low);say(f'  {nm}: {N/60:.2f} s, speed {v:.3f}, feet on the floor {100*(1-air):.0f}% of the time, slide {sl.mean():.3f} a second (worst {np.quantile(sl,.95):.3f}), lowest point {low:+.3f}')
    return res
def checks(a):
    """./move check NAME walk,run: feet in numbers"""
    b=Body(a[0]);check(b,[(q,*b.m.clip(q)) for q in (a[1].split(',') if len(a)>1 else moves_of(b.js))])
def inked(b,P_,off):
    q=b.js.get('ink')
    if not q: return None
    no=set(q.get('not',[]));w=np.zeros(off[-1]);f=[]
    for r,o in zip(P_,off):
        if r['name'].split(' R')[0] in no or r['material'] in no: continue
        w[o:o+len(r['v'])]=min(q.get('wide',.002),float(np.ptp(r['v'],axis=0).max())*.045);f.append(r['f']+o)
    return dict(f=np.concatenate(f),wide=w,colour=[float(x) for x in L.lin(q.get('colour','#1c1626'))]) if f else None
def finish(a):
    """./move finish NAME: writes the files for games (light and full) with all moves, and shows them in the viewer"""
    n=a[0];b=Body(n);nm=moves_of(b.js);C=[];t=time.time()
    for q in nm:
        try: C.append((q,*b.m.clip(q)))
        except KeyError as e: say(f'  no move called {e}')
    check(b,C);say(f'{len(C)} moves, {time.time()-t:.0f} s');out=f'{HERE}/viewer/out/{n}';os.makedirs(out,exist_ok=True);K_=[]
    for q in('t pose','a pose',*M.POSES): Ro,po=b.m.pose(q);K_.append((q,np.repeat(Ro[:1],2,0),np.repeat(po[:1],2,0)))
    for q,Ro,po,i in C: ix=np.arange(0,len(Ro),2);ix=np.r_[ix,0] if i['loop'] else np.r_[ix,len(Ro)-1] if ix[-1]!=len(Ro)-1 else ix;K_.append((q,Ro[ix],po[ix]))
    al=b.sk.all();inf=dict(name=n,title=b.js.get('title',n),poses=['picture','t pose','a pose',*M.POSES],style=b.js.get('rig',{}).get('style',''),clips=[dict(name=q,speed=float(i.get('speed',0) or 0),loop=bool(i['loop'])) for q,_,_,i in C],size=float(np.ptp(b.V,axis=0).max()),files={},ground=float(b.V[:,2].min()));flat=b.js.get('glow',.5) if b.js.get('light')=='flat' else 0.
    for v,px in(('light',int(b.js.get('rig',{}).get('light_pixels',4096))),('full',4096)):
        p=f'{D(n)}/{v}.npz';tx=textures(n,v)
        if not os.path.exists(p) or not tx: say(f'  no {v} version yet: ./move mesh {n}');continue
        P_=X.load(p)
        if v=='light': k,w=b.k,b.w
        else: W_=b.weights_full(P_);k,w=B.top4(b.half.share(np.pad(W_,((0,0),(0,len(al)-W_.shape[1]))),len(al)))
        T_={}
        T_['surface']=f'{D(n)}/shots/{v}-surface.png';subprocess.run(['magick',tx['surface'],'-resize','1024x1024','(','+clone','-channel','R','-separate','+channel',')','-alpha','off','-compose','CopyOpacity','-composite','PNG32:'+T_['surface']],check=True) # how strongly it shines goes into the fourth channel
        for c in('colour','normal'): T_[c]=f'{D(n)}/shots/{v}-{c}.jpg';subprocess.run(['magick',tx[c],'-filter','Lanczos','-resize',f'{px}x{px}','-sampling-factor','4:4:4','-quality','93',T_[c]],check=True)
        off=np.cumsum([0]+[len(r['v']) for r in P_]);F_=np.concatenate([r['f']+o for r,o in zip(P_,off)]);cat=lambda c:np.concatenate([r[c] for r in P_]);ink=inked(b,P_,off);sz=X.glb(f'{out}/{v}.glb',n,al,cat('v').astype(float),cat('n').astype(float),cat('uv'),F_,k,w,T_,K_,flat,ink=ink);inf['files'][v]=dict(line=len(ink['f']) if ink else 0,faces=len(F_),points=len(cat('v')),bones=len(al),mb=round(sz/1e6,1));say(f'  {v}: {len(F_)} triangles{" and "+str(len(ink["f"]))+" for the drawn line" if ink else ""}, {len(cat("v"))} points, {len(al)} bones, {sz/1e6:.1f} MB: viewer/out/{n}/{v}.glb')
    json.dump(inf,open(out+'/info.json','w'),indent=1);L_=[json.load(open(f'{HERE}/viewer/out/{q}/info.json')) for q in sorted(os.listdir(HERE+'/viewer/out')) if os.path.exists(f'{HERE}/viewer/out/{q}/info.json')];json.dump([dict(name=q['name'],title=q['title']) for q in L_],open(HERE+'/viewer/out/list.json','w'));say(f'see http://localhost:8127/?{n}')
def measure(t,p):
    a,b=P.load(t),P.load(p);h,w=min(a.shape[0],b.shape[0]),min(a.shape[1],b.shape[1]);a,b=a[:h,:w],b[:h,:w];m,k=a[...,3]>.6,b[...,3]>.5;e=m.copy()
    for ax in(0,1): e&=np.roll(m,1,ax)&np.roll(m,-1,ax)
    g=e&k;d=(b-a)[g][:,:3];gy=lambda x:np.where(x[...,3]>.5,x[...,:3].mean(-1),0);hf=lambda y:np.abs(y-(np.roll(y,1,0)+np.roll(y,-1,0)+np.roll(y,1,1)+np.roll(y,-1,1))/4)[g].mean()*255
    return 100*(m&k).sum()/(m|k).sum(),100*(1-((e&~k).sum()+(k&~m).sum())/m.sum()),np.abs(d).mean()*255,hf(gy(a)),hf(gy(b))
def compare(a):
    """./move compare NAME: the finished files beside the pictures and beside the sculpture, in numbers"""
    n=a[0];bpy.ops.wm.read_factory_settings(use_empty=True);js,F=figure(n);O,J_=solids(n,js,F);O=O+J_;sd=D(n)+'/shots';os.makedirs(sd,exist_ok=True);I=P.fitted(pics(n),js);L.studio(js,32);Sc=bpy.context.scene;Sc.render.film_transparent=True;Sc.render.image_settings.color_mode='RGBA';cols={}
    st='dressed' if 'dressed' in I.I['sets'] else 'body';vs=[v for v in('front','side','back') if v in I.I['sets'][st]];g0=[o for _,o in O];rows={v:[] for v in vs}
    def shoot(tag):
        for v in vs:
            a0,a1,b0,b1=I.box(st,v);H=(b1-b0)*1.06;asp=abs(a1-a0)*1.06/H;cx,cz=(a0+a1)/2,(b0+b1)/2;p=f'{sd}/g-{tag}-{v}.png';L.photo(p,dict(front=0,side=90,back=180)[v],(cx,0,cz) if v!='side' else (0,cx,cz),H,900,0,asp);t=f'{sd}/g-ref-{v}.png';subprocess.run(['magick',f'{D(n)}/{st}/{v}.png','-background','none','-resize',f'x{int(900/1.06)}','-gravity','center','-extent',f'{int(900*asp)}x900',t],check=True);rows[v].append(p)
            iou,ol,cd,h0,h1=measure(t,p);say(f'  {tag} {v}: overlap with the picture "{st}" {iou:.1f}%, outline {ol:.1f}%, colour off by {cd:.1f} of 255, fineness {h1:.1f} (picture {h0:.1f})')
            if tag!='sculpture': iou,ol,cd,h0,h1=measure(f'{sd}/g-sculpture-{v}.png',p);say(f'     against the sculpture: overlap {iou:.2f}%, colour off by {cd:.1f}, fineness {h1:.1f} (sculpture {h0:.1f})')
    shoot('sculpture');[setattr(o,'hide_render',True) for o in list(g0)+[o for o in bpy.data.objects if o.name.startswith('ink ')]]
    for v in('full','light'):
        f=f'{HERE}/viewer/out/{n}/{v}.glb'
        if not os.path.exists(f): continue
        old=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=f);nw=[o for o in bpy.data.objects if o not in old]
        for o in nw:
            if o.type=='ARMATURE': o.data.pose_position='REST';o.hide_render=True
            elif o.type=='MESH' and not o.find_armature(): o.hide_render=True
        for m in [m for m in bpy.data.materials if m.name.startswith('ink') and m.name!='inkline']: # Blender shows both sides: use the kit's own line
            for o in nw:
                if o.type=='MESH':
                    for sl in o.material_slots:
                        if sl.material==m and 'inkline' in bpy.data.materials: sl.material=bpy.data.materials['inkline']
        shoot(v);[bpy.data.objects.remove(o) for o in nw]
    R_=[[f'{sd}/g-ref-{v}.png']+rows[v] for v in vs];Lk.sheet(R_,D(n)+'/compare.jpg',[['picture','sculpture','full','light']]*len(vs));say(f'look at work/rig_{n}/compare.jpg')
CMD=dict(review=review,measure=measure_,strip=strip,new=new,mesh=mesh,bones=joints,pose=pose,film=film,check=checks,finish=finish,compare=compare)
if __name__=='__main__':
    try:
        if not A_ or A_[0] not in CMD: raise Stop('commands: '+' '.join(CMD))
        CMD[A_[0]](A_[1:])
    except Stop as e: say('STOP:',e)
    except Exception as e: import traceback;traceback.print_exc();say('STOP: the tool itself failed:',e)
