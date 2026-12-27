# building kit: the pictures the helpers get, and what the kit can see by itself (no AI)
import os,json,math,subprocess,glob
import numpy as np
KIND='building';TASK_PICK='task-pick.txt'
F='/System/Library/Fonts/Supplemental/Arial.ttf';SIDE=dict(side='right side',left='left side',corner_front='corner\nfront',corner_back='corner\nback')
T=None # the tool itself, set by tool.py
NEAR=.03
def mk(*a): subprocess.run(['magick',*map(str,a)],check=True)
def shots(n,builds,fine=360):
    """every version from the same sides, at one scale and from one height: the height that fits the first of them"""
    I=T.info(n);V=I['views'];B=dict(T._builds(n));o={};D=T._asm(B[builds[0]]);v_,f_,*_=T.flat(D);bv=T.BVHTree.FromPolygons(v_.tolist(),f_);TL={v:T.tilt(I,v_,bv,v) for v in V if v!='top'};keep=T.tilt;T.tilt=lambda I,V,B,v:TL[v]
    try:
        for k in builds: o[k]=T.look(I,T._asm(B[k]),V,fine)[0]
    finally: T.tilt=keep
    return I,o
def same(rs,key):
    """put pictures of different builds on one canvas"""
    sx,sz=rs[0]['step'],rs[0]['step'];sg=1 if rs[0]['xs'][1]>rs[0]['xs'][0] else -1;x0=min(r['xs'][0]*sg for r in rs);z0=max(r['zs'][0] for r in rs);at=[(int(round((r['xs'][0]*sg-x0)/sx)),int(round((z0-r['zs'][0])/sz))) for r in rs];W=max(a+r['own'].shape[1] for (a,_),r in zip(at,rs));H=max(b+r['own'].shape[0] for (_,b),r in zip(at,rs));o=[]
    for (a,b),r,k in zip(at,rs,key): c=np.ones((H,W,3),np.float32);m=r[k];c[b:b+m.shape[0],a:a+m.shape[1]]=m;o.append(c)
    return o
def rows(R,labels,out,heads,cell,left=120):
    """R: rows of picture files"""
    W,H=cell;t=[]
    for i,(q,l) in enumerate(zip(R,labels)):
        c=[]
        for p in q: c+=['(',p,'-background','white','-alpha','remove','-filter','Catrom','-resize',f'{W-10}x{H-8}','-gravity','center','-extent',f'{W}x{H}','-bordercolor','#bbbbbb','-border','1',')']
        o=f'{out}.{i}.png';mk(*c,'+append','-gravity','west','-background','white','-splice',f'{left}x0','-font',F,'-pointsize','20','-annotate','+6+0',l,o);t.append(o)
    a=[]
    for i,h in enumerate(heads): a+=['-annotate',f'+{left+(W+2)*i+W//2-50}+6',h]
    mk(*t,'-append','-gravity','northwest','-background','white','-splice','0x34','-font',F,'-pointsize','24',*a,'-quality','90',out);[os.remove(p) for p in t];return out
def sides(I): return [v for v in('front','side','back','left') if v in I['views']] or I['views']
def rowviews(K,n): return [v for v in sides(T.info(n)) for _ in(0,1)]
def check(K,n,k,d):
    I,R=shots(n,[k]);R=R[k];rs=[];lb=[];tmp=[]
    for v in sides(I):
        for h in(0,1):
            q=[]
            for key in('pic','img'): a=R[v][key];H=int(a.shape[0]*.56);p=f'{d}/{v}{h}{key}.png';T.save(a[:H] if h==0 else a[-H:],p);q.append(p);tmp.append(p)
            rs.append(q);lb.append(f'{len(rs)}\n{SIDE.get(v,v)}\n{("upper","lower")[h]} half')
    o=[rows(rs[i:i+4],lb[i:i+4],f'{d}/page-{i//4+1}.jpg',('PICTURE','MODEL'),(630,436)) for i in range(0,len(rs),4)];[os.remove(p) for p in tmp];return o
def blind(K,n,a,b,d,swap):
    I,S=shots(n,[a,b]);X,Y=(b,a) if swap else (a,b);tmp=[];rs=[];lb=[];C=[]
    for v in I['views']:
        f=same([S[a][v],S[X][v],S[Y][v]],('pic','img','img'));q=[]
        for i,m in enumerate(f): p=f'{d}/{v}{i}.png';T.save(m,p);q.append(p);tmp.append(p)
        rs.append(q);lb.append(SIDE.get(v,v).replace(' ','\n'));D=abs(f[1]-f[2]).max(2);D=np.where(D>.08,D,0);H,W=D.shape;e=int(.24*max(H,W));Q=lambda D:np.pad(D.cumsum(0).cumsum(1),((1,0),(1,0)))
        for _ in range(3): # where do they differ most
            K_=Q(D);y,x=np.mgrid[0:max(1,H-e):max(1,e//8),0:max(1,W-e):max(1,e//8)];y1,x1=np.minimum(y+e,H),np.minimum(x+e,W);s=(K_[y1,x1]-K_[y,x1]-K_[y1,x]+K_[y,x])/e**2;i=np.unravel_index(s.argmax(),s.shape);C.append((float(s[i]),v,int(y[i]),int(x[i]),e,f));D[max(0,y[i]-e//4):y[i]+e+e//4,max(0,x[i]-e//4):x[i]+e+e//4]=0
    for v in I.get('corners',[]): # drawn at one scale for both
        q=[f'{d}/{v}{i}.png' for i in range(3)];a_=T.load(f'{T.folder(n)}/{v}.png');T.save(a_[...,:3]*a_[...,3:]+1-a_[...,3:],q[0]);B=dict(T._builds(n))
        for p,k in zip(q[1:],(X,Y)): T.corner(T._asm(B[k]),I,v,p,330)
        rs.append(q);lb.append(SIDE[v]);tmp+=q
    o=[rows(rs[i:i+4],lb[i:i+4],f'{d}/page-{i//4+1}.jpg',('PICTURE','A','B'),(430,400),90) for i in range(0,len(rs),4)][:2];cl=[];cb=[];cnt={}
    for s,v,y,x,e,f in sorted(C,key=lambda t:-t[0]):
        if s<.004 or cnt.get(v,0)>=2 or len(cl)>=6: continue
        cnt[v]=cnt.get(v,0)+1;q=[]
        for i,m in enumerate(f): p=f'{d}/z{len(cl)}{i}.png';T.save(m[y:y+e,x:x+e],p);q.append(p);tmp.append(p)
        cl.append(q);cb.append(f'place {len(cl)}\n{SIDE.get(v,v)}')
    if cl: o.append(rows(cl,cb,f'{d}/page-3.jpg',('PICTURE','A','B'),(340,340),100))
    [os.remove(p) for p in tmp];return o
# ---- what the kit sees by itself
def pieces(D):
    o=[]
    for n,ps in D.items():
        for P in ps:
            V=[];Fc=[];k=0
            for m in P.M.values():
                if m.V: v=np.concatenate(m.V);V.append(v);Fc+=[tuple(int(q)+k for q in f) for f in m.F];k+=len(v)
            if V: V=np.concatenate(V);o.append(dict(n=n,V=V,lo=V.min(0),hi=V.max(0),B=T.BVHTree.FromPolygons(V.tolist(),Fc)))
    return o
def thin(q,m=300): v=np.unique(q['V'].round(3),axis=0);return v[::max(1,len(v)//m)]
def touch(a,b):
    if (a['lo']-NEAR>b['hi']).any() or (b['lo']-NEAR>a['hi']).any(): return False
    if a['B'].overlap(b['B']): return True
    for p,q in((a,b),(b,a)):
        ok=((p['V']>=q['lo']-NEAR)&(p['V']<=q['hi']+NEAR)).all(1);v=np.unique(p['V'][ok].round(3),axis=0)
        for x in v[::max(1,len(v)//300)]:
            if q['B'].find_nearest(T.Vector(x),NEAR)[0] is not None: return True
        if len(v): # wholly inside a solid thing
            y=T.Vector(p['V'].mean(0));c=0
            while c<9:
                h=q['B'].ray_cast(y,T.Vector((0,0,1)))
                if h[0] is None: break
                c+=1;y=h[0]+T.Vector((0,0,1e-4))
            if c%2: return True
    return False
def hanging(Q):
    z=min(q['lo'][2] for q in Q);seen={i for i,q in enumerate(Q) if q['lo'][2]<z+.08}
    def grow(s,pool):
        s=list(s);g=set(s)
        while s:
            a=s.pop()
            for j in list(pool-g):
                if touch(Q[a],Q[j]): g.add(j);s.append(j)
        return g
    left=set(range(len(Q)))-grow(seen,set(range(len(Q))));o=[]
    while left:
        g=grow({min(left)},left);left-=g;b=9.
        for i in g:
            for j in range(len(Q)):
                if j in g or (Q[i]['lo']-b>Q[j]['hi']).any() or (Q[j]['lo']-b>Q[i]['hi']).any(): continue
                for p,q in((Q[i],Q[j]),(Q[j],Q[i])):
                    for x in thin(p):
                        h=q['B'].find_nearest(T.Vector(x),b)
                        if h[0] is not None: b=min(b,h[3])
        o.append((list(dict.fromkeys(Q[i]['n'] for i in g)),b))
    return o
ABOVE={'finial','chimney','flag','banner','hanging_banner','pole','weathervane'} # these belong on or above a roof
def through(Q,J):
    ty={p['name']:p for p in J['parts']};roof=lambda n:'roof' in ty.get(n,{}).get('type','') or ty.get(n,{}).get('type')=='lean_to';R=[q for q in Q if roof(q['n'])];b={}
    for r in R:
        for q in Q:
            if roof(q['n']) or (q['hi']<r['lo']).any() or (q['lo']>r['hi']).any() or ty.get(q['n'],{}).get('material')=='gold' or ty.get(q['n'],{}).get('type') in ABOVE or not q['B'].overlap(r['B']): continue
            v=q['V'][((q['V'][:,:2]>r['lo'][:2]+.03)&(q['V'][:,:2]<r['hi'][:2]-.03)).all(1)];up=low=0
            for x in v[::max(1,len(v)//400)]:
                h=r['B'].ray_cast(T.Vector((x[0],x[1],r['hi'][2]+1)),T.Vector((0,0,-1)))
                if h[0] is not None: up=max(up,x[2]-h[0].z);low=max(low,h[0].z-x[2])
            if up>.1 and low>.05: k=(q['n'],r['n']);b[k]=max(b.get(k,0),float(up))
    return b
def facts(K,n,k):
    d=f'{T.folder(n)}/facts-{k:03d}.json'
    if os.path.exists(d): return [tuple(q) for q in json.load(open(d))]
    f=dict(T._builds(n))[k];J=json.load(open(f));Q=pieces(T._asm(f));o=[]
    for g,b in hanging(Q):
        if b>.045: o.append((f'hang {g[0]}',f'"{g[0]}"'+(f' (with {len(g)-1} more: {", ".join(g[1:4])})' if len(g)>1 else '')+f' touches nothing. It hangs {b:.2f} away from the nearest thing'))
    for (p,r),b in sorted(through(Q,J).items(),key=lambda t:-t[1]): o.append((f'through {p} {r}',f'"{p}" sticks {b:.2f} out through the top of "{r}"'))
    json.dump(o,open(d,'w'));return o
