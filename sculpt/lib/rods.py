"""Long round things (handle, spout, wire arm, pipe, tail, antenna, branch), cages of wire (whisk, bird cage, lantern), round discs (lid, button, coin), balls (bead, knob) and coils (spring, wrapped wire).
Everything is measured in the parts maps: where a thing runs, how thick it is, of how many wires it is made. How deep it lies is read off the other picture; where nothing shows it, it runs
smoothly between the places where it is fastened to what it lies on."""
import os,json,hashlib,numpy as np
import sdf as S
KINDS=('rod','cage','disc','ball','coil','balloon','beads')
A=lambda x:np.asarray(x,np.float32)
CODE=hashlib.md5(open(os.path.abspath(__file__),'rb').read()+open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'balloon.py'),'rb').read()+open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'beads.py'),'rb').read()).hexdigest()
# ---- small tools for yes/no pictures
def edt(X):
    """distance of every dot to the nearest dot of X"""
    g=np.where(X,0,1e4).astype(np.float32);h,w=g.shape
    for i in range(1,h): g[i]=np.minimum(g[i],g[i-1]+1)
    for i in range(h-2,-1,-1): g[i]=np.minimum(g[i],g[i+1]+1)
    g=g*g;o=g.copy();far=float(np.sqrt(o.max()))
    for k in range(1,w):
        if k>far: break
        o[:,k:]=np.minimum(o[:,k:],g[:,:-k]+k*k);o[:,:-k]=np.minimum(o[:,:-k],g[:,k:]+k*k)
        if k%16==0: far=float(np.sqrt(o.max()))
    return np.sqrt(o)
def thin(M):
    """the middle line of an area, one dot wide (Zhang and Suen)"""
    M=np.pad(M,1).astype(np.uint8)
    while True:
        ch=False
        for st in(0,1):
            P=[np.roll(M,s,(0,1)) for s in((1,0),(1,-1),(0,-1),(-1,-1),(-1,0),(-1,1),(0,1),(1,1))] # N NE E SE S SW W NW
            B=sum(P);C=sum(((P[i]==0)&(P[(i+1)%8]==1)).astype(np.uint8) for i in range(8));n,e,s,w=P[0],P[2],P[4],P[6]
            k=(M==1)&(B>=2)&(B<=6)&(C==1)&((n*e*s==0)&(e*s*w==0) if st==0 else (n*e*w==0)&(n*s*w==0))
            if k.any(): M[k]=0;ch=True
        if not ch: return M[1:-1,1:-1]>0
def blobs(M,least=1):
    """the connected areas, the largest first"""
    import pmap as PT
    o=[]
    for r in sorted(PT.runs(M),key=lambda r:-sum(c-b for _,b,c in r)):
        if sum(c-b for _,b,c in r)<least: break
        Q=np.zeros_like(M)
        for y,b,c in r: Q[y,b:c]=True
        o.append(Q)
    return o
def plug(M):
    """slits between parallel wires are closed, real openings (the hole of a handle) stay open"""
    N=np.pad(~M,1,constant_values=True);H=blobs(N);out=next(h for h in H if h[0,0]);F=~out;D=edt(~F);o=np.pad(M,1)
    for h in H:
        if h[0,0]: continue
        g=edt(~h)[h].max()
        if g<.36*D[h].max(): o|=h
    return o[1:-1,1:-1]
def smooth(v,s):
    """a calm line; s: how many places wide"""
    if s<.3 or len(v)<4: return v
    n=min(int(3*s)+1,len(v)-1);k=np.exp(-.5*(np.arange(-n,n+1)/s)**2);k/=k.sum();return np.convolve(np.r_[2*v[0]-v[n:0:-1],v,2*v[-1]-v[-2:-n-2:-1]],k,'valid')
def middle(v,n):
    q=np.pad(v,n,mode='edge');return np.median(np.lib.stride_tricks.sliding_window_view(q,2*n+1),1)
def paths(K,D,soft=None):
    """a middle line one dot wide -> lines from end to end: [[dots], begins at a free end, ends at a free end]. Short spurs at the corners of thick ends go. soft: places where a thing meets another one, there longer spurs go too"""
    P=[tuple(q) for q in np.argwhere(K)];on=set(P);nb={}
    for y,x in P:
        l=[(y+a,x+b) for a,b in((-1,0),(1,0),(0,-1),(0,1)) if (y+a,x+b) in on]
        for a in(-1,1):
            for b in(-1,1):
                if (y+a,x+b) in on and (y+a,x) not in on and (y,x+b) not in on: l.append((y+a,x+b))
        nb[y,x]=l
    E=[];node={p for p in P if len(nb[p])!=2};done=set()
    def walk(a,b):
        L=[a,b]
        while L[-1] not in node:
            n=[q for q in nb[L[-1]] if q!=L[-2]]
            if not n: break
            L.append(n[0])
            if L[-1]==L[0]: break
        return L
    for a in sorted(node):
        for b in nb[a]:
            if (a,b) in done: continue
            L=walk(a,b);done|={(L[0],L[1]),(L[-1],L[-2])};E.append(L)
    seen={p for L in E for p in L}|node
    for p in P: # closed rings without any end
        if p in seen: continue
        node.add(p);L=walk(p,nb[p][0]);seen|=set(L);E.append(L)
    def deg(): 
        d={}
        for L in E:
            for p in(L[0],L[-1]): d[p]=d.get(p,0)+1
        return d
    while True:
        d=deg();cut=[L for L in E if (d[L[0]]==1)!=(d[L[-1]]==1) and (lambda j,t:len(L)*1.15+D[t]<(3.4 if soft is not None and soft[t] else 1.7)*D[j]+3)(*((L[-1],L[0]) if d[L[0]]==1 else (L[0],L[-1])))]
        if cut and len(cut)<len(E): E=[L for L in E if not any(L is c for c in cut)]
        d=deg();m=next((p for p in d if d[p]==2 and sum(p in(L[0],L[-1]) for L in E)==2),None);changed=bool(cut)
        while m is not None:
            a,b=[L for L in E if m in(L[0],L[-1])];E=[L for L in E if L is not a and L is not b];a=a if a[-1]==m else a[::-1];b=b if b[0]==m else b[::-1];E.append(a+b[1:]);changed=True;d=deg();m=next((p for p in d if d[p]==2 and sum(p in(L[0],L[-1]) for L in E)==2),None)
        if not changed: break
    out=[];E.sort(key=lambda L:-len(L));d=deg()
    way=lambda L,n=14:(np.array(L[min(n,len(L)-1)])-np.array(L[0]))/max(np.linalg.norm(np.array(L[min(n,len(L)-1)])-np.array(L[0])),1e-6)
    while E: # the longest piece, continued as straight as possible at every fork
        L=E.pop(0)
        for _ in(0,1):
            while L[0]!=L[-1]:
                c=[(float(way(L[::-1])@way(q if q[0]==L[-1] else q[::-1])),i) for i,q in enumerate(E) if L[-1] in(q[0],q[-1]) and q[0]!=q[-1]]
                if not c or min(c)[0]>-.35: break
                q=E.pop(min(c)[1]);L=L+(q if q[0]==L[-1] else q[::-1])[1:]
            L=L[::-1]
        if len(L)>3: out.append((L,d.get(L[0],1)==1,d.get(L[-1],1)==1))
    return out
# ---- the maps
class View:
    """one parts map: which item is where. at(u,z): the item there (0 nothing); mask(item)"""
    def __init__(s,I,v,g=1):
        import pmap as PT
        s.I=I;s.v=v;s.g=g;s.T=PT.table(os.path.basename(I.d.rstrip('/')));s.L=np.load(f'{I.d}/map/{v}{g}.npy').astype(np.int16);s.box=I.box('dressed',v);s.h,s.w=s.L.shape;s.px=abs(s.box[3]-s.box[2])/s.h;s.sx=(s.box[1]-s.box[0])/s.w;s.num={t[1]:i for i,t in enumerate([t for t in s.T if t[0]==g],1)}
        O=I.__dict__.setdefault('parts',None) or json.load(open(I.d+'/parts.json'));I.parts=O
        for p in O.get('gone',{}).values(): # parts that were dropped
            if p['view']==v and p['map']==g:
                for r in PT.runs(s.L==p['label']):
                    if [int(r[0][0]),int(r[0][1])]==list(p['seed']):
                        for y,b,c in r: s.L[y,b:c]=0
    def col(s,u): return (np.asarray(u)-s.box[0])/s.sx-.5
    def row(s,z): return (s.box[3]-np.asarray(z))/s.px-.5
    def u(s,x): return s.box[0]+(np.asarray(x)+.5)*s.sx
    def z(s,y): return s.box[3]-(np.asarray(y)+.5)*s.px
    def ij(s,u,z): return np.clip(np.round(s.row(z)).astype(int),0,s.h-1),np.clip(np.round(s.col(u)).astype(int),0,s.w-1)
    def mask(s,it):
        """where the item is seen, and where only something thin lies on it (a wire wound round it, a stripe)"""
        import pmap as PT
        if it not in s.num: return np.zeros(s.L.shape,bool)
        k=('rodmask',s.v,it)
        if k not in s.I.c:
            M=s.L==s.num[it];K={t[1]:t[3].split() for t in s.T};up=[s.num[a] for a,l in PT.lies_on(s.T).items() if it in l and a in s.num and K[a][0] in('coil','beads','raised','flat','paint','studs','plate')];w=PT.whole(s.I,f'{it}.{s.v[0]}') if up else None;s.I.c[k]=M|(w[0]&np.isin(s.L,up)) if w is not None else M
        return s.I.c[k]
def views(I):
    """the parts maps of the group that is worked on just now (I.rodg: 1, or 2 for what stands below a line --- in parts.txt)"""
    g=getattr(I,'rodg',1);k=('rodviews',g)
    if k not in I.c: I.c[k]={v:View(I,v,g) for v in('front','side','back') if v in I.I['sets']['dressed'] and os.path.exists(f'{I.d}/map/{v}{g}.npy')}
    return I.c[k]
def group(I,it):
    import pmap as PT
    return next((t[0] for t in PT.table(os.path.basename(I.d.rstrip('/'))) if t[1]==it),1)
def under(V,it):
    """what an item lies on, and what that lies on"""
    import pmap as PT
    L=PT.lies_on(V.T);o=set();t=list(L.get(it,[]))
    while t: a=t.pop();a in o or (o.add(a),t.extend(L.get(a,[])))
    return o
def half_(V,M,half):
    if not half: return M
    x=V.u(np.arange(V.w));return M&((x>0) if half=='L' else (x<0))[None]
def light(I,V):
    """brightness of the picture at every dot of the map, 0 outside the figure"""
    k=('lum',V.v)
    if k not in I.c: im=I.img('dressed',V.v);q=im[np.ix_(((np.arange(V.h)+.5)*im.shape[0]/V.h).astype(int),((np.arange(V.w)+.5)*im.shape[1]/V.w).astype(int))];I.c[k]=((q[...,:3]@np.float32([.3,.59,.11]))*(q[...,3]>.5)).astype(np.float32)
    return I.c[k]
# ---- rods
def lines(I,it,v,half=''):
    """the middle lines of an item in one picture: [dict(P: places (across, up), r: half its width there, ends: how each end is)]"""
    V=views(I)[v];key=('rodlines',it,v,half)
    if key in I.c: return I.c[key]
    I.c[key]=[];M0=half_(V,V.mask(it),half)
    if v!='side' and not half: # five candles that have melted together at the top: every flame has its own candle
        import pmap as PT_
        L_=PT_.lies_on(V.T);kd_={t[1]:t[3].split()[0] for t in V.T};X_=sorted(float(l['P'][l['P'][:,1].argmin(),0]) for a,o in L_.items() if it in o and kd_.get(a)=='rod' for l in lines(I,a,v) if l['len']>.03)
        if len(X_)>1:
            for a,b in zip(X_[:-1],X_[1:]):
                if b-a>.06: c=int(round(float(V.col((a+b)/2))));M0=M0.copy();M0[:,max(c-1,0):c+2]=False
    B=[b for b in blobs(M0,12)]
    if not B: return []
    import pmap as PT
    big=B[0].sum();M0=np.any([b for b in B if b.sum()>.004*big],0);on=under(V,it);y,x=np.nonzero(M0);med=float(M0.sum()/max(np.ptp(y)+np.ptp(x),1)/2)
    R=int(max(.045/V.px,med*1.3));pad=R+6;y0,y1,x0,x1=max(y.min()-pad,0),min(y.max()+pad+1,V.h),max(x.min()-pad,0),min(x.max()+pad+1,V.w);M=np.pad(M0[y0:y1,x0:x1],pad);L=np.pad(V.L[y0:y1,x0:x1],pad);y0-=pad;x0-=pad
    other=(L>0)&~M&~np.isin(L,[V.num[a] for a in on if a in V.num]) # an arm that crosses a handle: the handle goes on behind it
    near=edt(M)<=R;F=M|(other&near&(edt(~near)>R)) if other.any() else M
    thinner=np.isin(L,[V.num[t_[1]] for t_ in V.T if t_[1] in V.num and t_[3].split()[0]=='rod' and t_[1]!=it])
    if thinner.any() and edt(~M).max()>.13*max(np.ptp(y),np.ptp(x)): F=F|(thinner&PT.hullfill(M)&(edt(M)<=edt((L==0)|(L>0)&~thinner&~M))) # a wire that runs across a thick spout
    gp=max(1.5,.45*med);F=F|(edt(~(edt(F)<=gp))>gp)&(M|(L==0));F=plug(F);out=[]
    for b in blobs(F,30):
        if (b&M).sum()<.03*M.sum(): continue
        yy,xx=np.nonzero(b);mg=min(pad,int(1.7*med))+2;q=np.s_[max(yy.min()-mg,0):yy.max()+mg+1,max(xx.min()-mg,0):xx.max()+mg+1];Q=np.pad(b[q],2);oy,ox=q[0].start-2+y0,q[1].start-2+x0;D=edt(~Q);sl=lambda X:np.pad(X[q],2);oc=np.isin(L,[V.num[a] for a in on if a in V.num]);hid=sl(F&~M&(L>0));K=thin(Q);fat=np.quantile(D[K],.9)>.14*max(np.ptp(yy),np.ptp(xx));G=paths(K,D,None if fat else sl(edt(oc)<=max(6.,.8*med) if oc.any() else oc)|hid)
        inside=lambda P:(lambda i,j:Q[np.clip(i,0,Q.shape[0]-1),np.clip(j,0,Q.shape[1]-1)])(np.round(P[...,0]).astype(int),np.round(P[...,1]).astype(int))
        ky,kx=np.nonzero(K);st_=max(1,len(ky)//1500);area=dict(oc=np.pad(oc[q],2),Q=Q,ox=ox,oy=oy,K=np.stack([ky,kx],1)[::st_].astype(np.float32),R=D[ky,kx][::st_])
        for L_,e0,e1 in G:
            P=np.array(L_,float);dm=float(np.median(D[tuple(P.astype(int).T)]))
            if len(P)*1.2<2.2*dm and len(G)>1: continue
            closed=L_[0]==L_[-1]
            if not closed and not fat: # at a thick end the line runs off into a corner: it is taken back to where it is still in the middle, and goes on straight from there
                for e,free in((0,e0),(1,e1)):
                    if not free: continue
                    X=P if e==0 else P[::-1];dd=np.r_[0,np.cumsum(np.linalg.norm(np.diff(X,axis=0),axis=1))];k=np.flatnonzero(dd<1.6*D[tuple(X.astype(int).T)]+1);k=int(k[-1]) if len(k) else 0;k=min(k,int(.4*len(X)));X=X[k:];P=X if e==0 else X[::-1]
            s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];n=int(np.clip(s[-1]/2.5,8,260));P=np.stack([np.interp(np.linspace(0,s[-1],n),s,smooth(P[:,k],min(max(dm*.35,1.5),len(P)/8))) for k in(0,1)],1);st=s[-1]/(n-1)
            r0=np.array([D[tuple(np.clip(np.round(p).astype(int),0,np.array(D.shape)-1))] for p in P]);r=r0.copy()
            for _ in(0,1): # square to the line, from rim to rim
                T=np.gradient(P,axis=0);T/=np.linalg.norm(T,axis=1)[:,None]+1e-9;N=np.stack([-T[:,1],T[:,0]],1);g=np.arange(0,np.ceil(2.4*r0.max())+2,.5);a=[]
                for sg in(1,-1): k=inside(P[:,None]+sg*N[:,None]*g[None,:,None]);a.append(np.where(k.all(1),g[-1],g[np.argmin(k,1)]))
                ok=(a[0]<(1.4 if fat else 1.9)*r0+2)&(a[1]<(1.4 if fat else 1.9)*r0+2);r=np.where(ok,(a[0]+a[1])/2,r0);sh=np.where(ok,(a[0]-a[1])/2,0.);P=P+N*smooth(middle(np.clip(sh,-r0*.6,r0*.6),2),1.5)[:,None]
            hd=np.array([np.mean([hid[tuple(np.clip(np.round(p+m_*h_*w_).astype(int),0,np.array(hid.shape)-1))] for w_ in np.linspace(-.9,.9,9)]) for p,m_,h_ in zip(P,N,r)])>.2
            if hd.any() and (~hd).sum()>5: k=np.arange(len(r));r=np.interp(k,k[~hd],r[~hd]) # behind something: as thick as before and after it
            r=middle(r,2);ends=[]
            for e,free in((0,e0),(-1,e1)): # how it ends: round, cut off straight, or fastened to something
                if closed or not free: ends.append(dict(kind='fork' if not closed else 'closed',to=[]));continue
                k=max(2,int(min(1.2*dm/st,n*.2)));t=P[e]-P[k if e==0 else -1-k];t/=np.linalg.norm(t)+1e-9;g=np.arange(0,3*dm+8,.5);i=inside(P[e]+t*g[:,None]);l=g[int(np.argmin(i))] if not i.all() else 0.;w=np.array([-t[1],t[0]]);c=P[e]+t*l*.7;a=sum(next((x for x in g if not inside(c+sg*w*x)),g[-1]) for sg in(1,-1))/2;re=float(np.median(r[:4] if e==0 else r[-4:]));blunt=a>.80*re
                tip=P[e]+t*l;R_=max(3.,.35*re);gy,gx=np.mgrid[-R_:R_+1,-R_:R_+1];ab=np.stack([tip[0]+t[0]*R_*.6+gy.ravel()+oy,tip[1]+t[1]*R_*.6+gx.ravel()+ox],1).round().astype(int);ab=ab[(ab[:,0]>=0)&(ab[:,0]<V.h)&(ab[:,1]>=0)&(ab[:,1]<V.w)];lb=V.L[ab[:,0],ab[:,1]] if len(ab) else np.zeros(1);me=V.num[it];to=[a_ for a_,i_ in V.num.items() if i_!=me and (lb==i_).mean()>.22]
                go=l if blunt or to else max(l-re,0.)
                if go>.5: m=max(1,int(round(go/st)));X=P[e]+t*np.linspace(go/m,go,m)[:,None];wd=[]
                if go>.5:
                    for c in X:
                        z_=[next((x for x in g if not inside(c-t*.8+sg*w*x)),9e9) for sg in(1,-1)];wd.append(sum(z_)/2 if max(z_)<1.6*re else re)
                    wd=np.minimum(np.maximum(wd,re*.75),re*1.6)
                    P,r=(np.r_[X[::-1],P],np.r_[wd[::-1],r]) if e==0 else (np.r_[P,X],np.r_[r,wd])
                ends.append(dict(kind='flat' if blunt else 'round',to=to))
            r=middle(r,1);U=np.stack([V.u(P[:,1]+ox),V.z(P[:,0]+oy)],1);out.append(dict(area=area,fat=bool(fat),P=U,r=r*V.px,ends=ends,closed=closed,len=float(np.linalg.norm(np.diff(U,axis=0),axis=1).sum())))
    out.sort(key=lambda q:-q['len']);I.c[key]=out;return out
def wires(I,V,q):
    """is it a bundle of wires lying side by side? For every place along the line: how many bright ridges lie next to each other. -> (number of wires, yes/no for every place)"""
    P,r=q['P'],q['r'];n=len(P);T=np.gradient(P,axis=0);T/=np.linalg.norm(T,axis=1)[:,None]+1e-9;N=np.stack([-T[:,1],T[:,0]],1);u=np.linspace(-1,1,45);X=P[:,None]+N[:,None]*(u[None]*r[:,None])[...,None];K=light(I,V);i,j=V.ij(X[...,0],X[...,1]);Y=K[i,j];st=q['len']/max(n-1,1);w=max(2,int(.014/st*max(1.,np.median(r)/.03)))
    c=np.cumsum(np.pad(Y,((w+1,w),(0,0)),mode='edge'),0);Y=(c[2*w+1:]-c[:-2*w-1])/(2*w+1);cnt=np.ones(n,int)
    for k in range(n):
        y=np.convolve(np.pad(Y[k],1,mode='edge'),[.25,.5,.25],'valid');pk=[a for a in range(1,44) if y[a]>=y[a-1] and y[a]>y[a+1]];keep=[]
        for a in pk: # a ridge counts when there is a clear dark line between it and the one before
            if keep:
                v=y[keep[-1]:a+1].min()
                if v>.80*min(y[keep[-1]],y[a]):
                    if y[a]>y[keep[-1]]: keep[-1]=a
                    continue
            keep.append(a)
        cnt[k]=max(len(keep),1)
    b=(cnt>=2)&~((r>1.25*np.median(r))&(np.minimum(np.arange(n),np.arange(n)[::-1])*st<3*np.median(r)));m=max(3,int(.02/st));b=middle(b.astype(float),m)>.5
    see=(((V.L[i,j]==0)&(np.abs(u)<.7)[None]).sum(1)>1)[b].mean() if b.any() else 0. # does one see through between them? Two bright lines alone may be the shine on one round thing
    if see<.06 and (np.quantile(cnt[b],.75)<3 or b.mean()<.6 if b.any() else True): b[:]=False
    for o in(np.arange(n),np.arange(n)[::-1]): # a ball or a bolt at the end: thick, then a neck
        q_=o[:max(3,int(4*np.median(r)/st))];p_=int(np.argmax(r[q_]));e_=o[p_:p_+max(3,int(2.5*np.median(r)/st))];j=int(np.argmin(r[e_]))
        if r[q_[p_]]>1.3*r[e_[j]] and r[q_[p_]]>1.02*np.median(r) and p_+j<.4*n: b[o[:p_+j+1]]=False
    if b.sum()*st<max(5*np.median(r),.08): return 1,np.zeros(n,bool)
    N_=int(np.clip(round(float(np.quantile(cnt[b],.75))),2,9));return N_,b
def seen_best(I,it,half=''):
    """the picture that shows the long thing best"""
    W=views(I);s={v:sum(q['len'] for q in lines(I,it,v,half if v!='side' else '')) for v in W};f=s.get('front',0.);b=s.get('back',0.);d=s.get('side',0.);v='front' if f>=.8*b else 'back'
    return v if max(f,b)>=(.45 if half else .7)*d else 'side' # the side picture shows both arms, one before the other
def neighbours(V,M,skip=()):
    G=M.copy()
    for a in(2,2,2): G=G|np.roll(G,a,0)|np.roll(G,-a,0)|np.roll(G,a,1)|np.roll(G,-a,1)
    c=np.bincount(V.L[G&~M],minlength=len(V.num)+1);return {a for a,i in V.num.items() if c[i]>25 and a not in skip}
def deep(s,I,it,half,v,q,names):
    """how deep every place of a line lies: read off the other picture, held where it is fastened, smooth in between"""
    W=views(I);V=W[v];front=v!='side';w='side' if front else ('front' if 'front' in W else 'back');P,r=q['P'],q['r'];n=len(P);sg=-1. if v=='back' else 1. # sg: which way is near
    f0=lo=hi=None
    if names: f0,lo,hi=s.on(names)
    O=W.get(w);on=under(V,it);me=V.num[it];z=P[:,1];r_=np.maximum(r,.008);s_=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
    if O is None and f0 is None: return np.zeros(n),1.
    a,b=(lo[1 if front else 0],hi[1 if front else 0]) if f0 is not None else (0.,0.)
    if O is not None: X_=O.u(np.arange(O.w)[(O.L>0).any(0)]);a,b=min(a,X_.min()),max(b,X_.max())
    Y=np.linspace(a-.06,b+.06,170);m=len(Y);U=np.full((n,m),.4);ratio=1.
    if O is not None:
        S_=O.mask(it);oth=[]
        twin=False
        if front and half: # which pieces in the side picture are the other arm: they touch something that only the other arm touches
            mine,theirs=[neighbours(V,half_(V,V.mask(it),h),on) for h in(half,'R' if half=='L' else 'L')]
            for B in blobs(S_,20):
                t=neighbours(O,B,on)
                if t&(theirs-mine) and not t&(mine-theirs): S_=S_&~B;oth.append(1)
        if front and half=='R' and S_.any(): # the side picture is drawn from the left: what it shows free in front of the body is the left one
            for B in blobs(S_,20):
                t=neighbours(O,B,on);mineR=neighbours(V,half_(V,V.mask(it),'R'),on);hid=neighbours(O,B)&on
                if hid and not t&mineR: S_=S_&~B
            if not S_.any():
                E=[(lambda a,b:[a.min(),a.max(),b.min(),b.max()])(np.abs(V.u(np.nonzero(h_)[1])),V.z(np.nonzero(h_)[0])) for h_ in(half_(V,V.mask(it),'L'),half_(V,V.mask(it),'R'))]
                if np.abs(np.subtract(*E)).max()<.09: S_=O.mask(it);twin=True
        if not front and half: S_=half_(O,S_,half)
        far={}
        for a_,i_ in V.num.items(): # how far towards the eye of the other picture every item reaches at each height
            M=V.L==i_;x=V.u(np.arange(V.w))
            if front: k=M.any(1);e=np.full(V.h,-9.);e[k]=np.where(M,x[None],-9.).max(1)[k]
            else: k=M.any(1);e=np.full(V.h,-9.);e[k]=np.where(M,-x[None],-9.).max(1)[k]
            g=int(.02/V.px);far[i_]=np.max([np.roll(e,t) for t in(-g,0,g)],0)
        i,j=O.ij(np.broadcast_to(Y,(n,m)),np.broadcast_to(z[:,None],(n,m)));L=O.L[i,j];inS=S_[i,j];pos=(np.abs(P[:,0]) if twin else P[:,0]) if front else -P[:,0];rw=np.clip(np.round(V.row(z)).astype(int),0,V.h-1);can=np.zeros((n,len(V.num)+1),bool)
        for i_ in V.num.values(): can[:,i_]=far[i_][rw]>pos-.3*r_ if i_!=me else False
        hide=can[np.arange(n)[:,None],L];C=np.where(L==0,1.2,np.where(hide,np.where(inS.any(1),.8,.28)[:,None],.8))
        D=edt(~(S_|((O.L>0)&~S_&~np.isin(O.L,[O.num[a_] for a_ in on if a_ in O.num])) if (pos>0).mean()>.5 or not front else O.L>0))*O.px;d=np.where(inS,D[i,j],0);C=np.where(inS,.45*np.clip(1-d/np.minimum(r_[:,None],np.maximum(d.max(1,keepdims=True),1e-4)),0,1),C)
        for e,E in((0,q['ends'][0]),(-1,q['ends'][1])): # at its end it goes on into the next thing: there the place of that one counts
            nx=[O.num[a_] for a_ in E['to'] if a_ in O.num and a_ not in on]
            if nx and not np.isin(L[np.abs(s_-s_[e])<2.5*r_],nx).any(): # the two pictures show that thing at other heights: it still says how deep
                T_=np.isin(O.L,nx);bl=[b_ for b_ in blobs(T_,20) if b_.sum()>.2*T_.sum()]
                if len(bl)==1:
                    zz=O.z(np.nonzero(T_.any(1))[0]);uu=O.u(np.nonzero(T_.any(0))[0])
                    if max(zz.min()-z[e],z[e]-zz.max(),0)<.2: k=np.abs(s_-s_[e])<max(2.5*r_[e],.03);C[k]=.9*np.clip(np.abs(Y-(uu.min()+uu.max())/2)/.12,0,1);continue
            if nx: k=np.abs(s_-s_[e])<2.5*r_;B=np.isin(L,nx);D2=edt(~np.isin(O.L,nx))*O.px;C=np.where(k[:,None]&B,.3*np.clip(1-D2[i,j]/r_[:,None],0,1),C)
        if front and not names and v=='front' and 'back' in W and len(lines(I,it,v,half))>=3 and W['back'].mask(it).any() and S_.any(): # many strands that hang down free: one that the front and the back picture both show hangs beside the figure, where most of them are in the side picture, not before it
            K_=W['back'];bi,bj=K_.ij(P[:,0],z);bm=edt(~K_.mask(it))*K_.px<1.5*float(np.median(r_))
            seen_=bm[bi,bj] if bm.shape==K_.L.shape else np.zeros(n,bool)
            if seen_.mean()>.4: xs=O.u(np.nonzero(S_)[1]);y0_=float(np.quantile(xs,.3));C=C+.7*np.clip((y0_-.02-Y)/.08,0,1)[None]
        U=C
        # how thick it is in the other direction, where that can be seen free from rim to rim
        Tn=np.gradient(P,axis=0);Tn/=np.linalg.norm(Tn,axis=1)[:,None]+1e-9;rr=[];rk=[]
        for k in range(n):
            if abs(Tn[k,1])<.75 or not inS[k].any(): continue
            c=np.flatnonzero(S_[i[k,0]]);g=np.split(c,np.flatnonzero(np.diff(c)>1)+1);g=max(g,key=len);x0,x1=O.L[i[k,0],max(g[0]-3,0)],O.L[i[k,0],min(g[-1]+3,O.w-1)]
            if all(x==0 or not can[k,x] for x in(x0,x1)): rr.append(len(g)*O.px/2/r_[k]);rk.append(k)
        if len(rr)>.12*n and not (f0 is not None and q.get('many')): ratio=float(np.clip(np.median(rr),.6,1.8));ratio=1. if .8<ratio<1.2 else ratio
        if len(rr)>.5*n and not q.get('many'): q['rs']=np.clip(smooth(middle(np.interp(np.arange(n),rk,rr),3),n/40),.3,1.9) # a spoon: flat here and round there
        q['side_ratio']=float(np.median(rr)) if len(rr)>4 else None
    if front:
        lo_,hi_=P.min(0)-.03,P.max(0)+.03;G=[u for n_,u in s.F.items() if n_!='self' and u.lo is not None and getattr(u,'q',{}).get('item') not in(None,it,*on) and it not in under(V,u.q['item']) and u.lo[0]<hi_[0] and u.hi[0]>lo_[0] and u.lo[2]<hi_[1] and u.hi[2]>lo_[1]]
        if G: # another thing that is there already: this one is seen in front of it, or is hidden by it
            X=np.zeros((n*m,3),np.float32);X[:,1]=np.tile(Y,n);X[:,0]=np.repeat(P[:,0],m);X[:,2]=np.repeat(z,m);HH=[g(X).reshape(n,m) for g in G]
            for g,h_ in zip(G,HH): # it goes into a cuff that sits on the piece it is fastened to: there it need not lie in front of it
                if {o_ for c_ in g.q.values() if isinstance(c_,list) for d_ in c_ if isinstance(d_,dict) and d_.get('on') for o_ in np.atleast_1d(d_['on'])}&set(np.atleast_1d(names)):
                    for e,E in((0,q['ends'][0]),(-1,q['ends'][1])):
                        if E["to"]: h_[np.abs(s_-s_[e])<max(5*r_[e],5*r_.max(),.12)]=9.
            H=np.min(HH,0);i,j=V.ij(P[:,0],P[:,1]);mine=V.L[i,j]==me;H=(H if sg>0 else H[:,::-1]);H=np.minimum.accumulate(H,1);H=H if sg>0 else H[:,::-1];U=U+np.where((H<.8*r_[:,None])&mine[:,None],1.6,0)
    if f0 is not None: # seen from the front it lies before the piece, not inside it; its ends reach into it
        G=np.zeros((n*m,3),np.float32);G[:,1 if front else 0]=np.tile(Y,n);G[:,0 if front else 1]=np.repeat(P[:,0],m);G[:,2]=np.repeat(z,m);F=f0(G).reshape(n,m)
        Q=F
        if front: H=np.minimum.accumulate(Q if sg>0 else Q[:,::-1],1);H=H if sg>0 else H[:,::-1]
        else: H=np.minimum.accumulate(Q[:,::-1],1)[:,::-1]
        U=U+np.where(H<-.45*r_[:,None],1.,0)
        for e,E in((0,q['ends'][0]),(-1,q['ends'][1])):
            if q.get('fat'): E['in']=False
            elif E['to'] and set(E['to'])&on or E['kind']!='fork' and F[e].min()<.6*r_[e]: E['in']=True;k=np.abs(s_-s_[e])<1.*r_;U[k]=np.where(L[k]==0,.6,0.)+(H[k]<-.45*r_[k][:,None])*.8 if O is not None else 0.;U[e]=U[e]+8*np.clip(np.abs(F[e]+.1*r_[e])/.12,0,1)
            else: E['in']=False
    lam=.04;ds=np.maximum(np.diff(s_),1e-5);cost=U[0]*ds[0];back=np.zeros((n,m),int);dy=(Y[:,None]-Y[None])**2
    for k in range(1,n): t=cost[None]+lam*dy/ds[k-1]*1.;back[k]=t.argmin(1);cost=t.min(1)+U[k]*ds[k-1]
    if s.__dict__.get('tell'): print(it,half,v,{k_:round(float((inS.any(1)*ds.mean()).sum()),3) for k_ in(0,)},'to',[E['to'] for E in q['ends']],[E.get('in') for E in q['ends']],'blobs',[len(np.nonzero(b)[0]) for b in blobs(S_,20)] if O is not None else 0)
    e=int(cost.argmin());o=[e]
    for k in range(n-1,0,-1): e=int(back[k,e]);o.append(e)
    y=Y[np.array(o[::-1])]
    if q.get('fat') and n>8: # a thick spout does not wriggle; where it touches what it stands on, it stands in it
        w=np.maximum(r_,.3*r_.max())*(1. if O is None else np.where(inS.any(1),1.,.2));w=w/w.sum();a_,b_=s_,y;ar=q['area']
        if f0 is not None and front:
            k=(edt(ar['oc'])<=2)&ar['Q'];i_,j_=np.nonzero(k)
            if len(i_)>8:
                s1=max(1,len(i_)//40);i_,j_=i_[::s1],j_[::s1];x_,z_=V.u(j_+ar['ox']),V.z(i_+ar['oy']);G=np.zeros((len(x_)*m,3),np.float32);G[:,0]=np.repeat(x_,m);G[:,1]=np.tile(Y,len(x_));G[:,2]=np.repeat(z_,m);Fc=f0(G).reshape(-1,m);l_=((P[None]-np.stack([x_,z_],1)[:,None])**2).sum(2).argmin(1);y0=np.polyval(np.polyfit(s_,y,1,w=w),s_)[l_];rm=.25*float(r_.max());yc=[]
                for F_,y_ in zip(Fc,y0): g=np.flatnonzero(F_<=rm);yc.append(Y[g[np.abs(Y[g]-y_).argmin()]] if len(g) else Y[F_.argmin()])
                a_,b_,w=np.r_[s_,s_[l_]],np.r_[y,yc],np.r_[w,np.full(len(yc),2./len(yc))]
        y=np.polyval(np.polyfit(a_,b_,1,w=np.sqrt(w)),s_)
    st=s_[-1]/max(n-1,1);y1=smooth(middle(y,2),max(1.5,1.5*float(np.median(r_))/st))
    for e in(0,-1): # where it is fastened it stays fastened
        if q['ends'][e].get('in'): y1=y1+(y[e]-y1[e])*np.exp(-(np.abs(s_-s_[e])/(2.5*r_[e]))**2)
    return y1,ratio
def fit_rod(s,q):
    """everything that is known about a rod: its lines in space with thickness, ends and wires"""
    I=s.pics;it,half=q['item'],q.get('half','');v=q.get('view') or seen_best(I,it,half);V=views(I)[v];names=q.get('on') or [];out=[];front=v!='side'
    for l in lines(I,it,v,half if front else ''):
        n_,b=wires(I,V,l);n_=int(q.get('wires') or n_)
        if q.get('wires') and not b.any(): b[:]=n_>1
        l['many']=n_>1;y,ra=deep(s,I,it,half,v,l,names);C=np.stack([l['P'][:,0],y,l['P'][:,1]] if front else [y,l['P'][:,0],l['P'][:,1]],1);out.append(dict(rs=l.get('rs'),area=l['area'],fat=l['fat'],C=C,r=l['r'].copy(),ends=l['ends'],n=n_,b=b if n_>1 else b&False,ratio=ra,side=l.get('side_ratio'),v=v,len=l['len'],closed=l['closed']))
    top_=lambda Q,L_:[o for o in Q if L_(o)>=max(L_(e) for e in Q if e['area'] is o['area'])-1e-9]
    if front and not half and len({id(o['area']) for o in out})>=3: # several separate rods: a short stub at the foot of one belongs to the thing below
        big=top_(out,lambda o:o['len']);out=[o for o in out if any(o is e for e in big) or o['len']>.4*max(e['len'] for e in big if e['area'] is o['area'])]
    if front and 3<=len(out)<=9 and not half and 'side' in views(I) and len({id(o['area']) for o in out})==len(out): # spikes, candles, feathers: the side picture shows the same ones, known again by their heights
        import itertools
        Sd=top_(lines(I,it,'side',''),lambda l:l['len'])
        if len(Sd)==len(out):
            e=lambda P,j:np.sort(P[[0,-1],j])[::-1];c_=np.array([[np.abs(e(o['C'],2)-e(l['P'],1)).sum() for l in Sd] for o in out]);n_=len(out);best=min(itertools.permutations(range(n_)),key=lambda p:sum(c_[i,p[i]] for i in range(n_)))
            fit_=max(c_[i,best[i]] for i in range(n_))<.22
        elif len(Sd)>1: # the side picture shows some of them one behind the other: each one takes the place of the one that stands at its height
            e=lambda P,j:np.sort(P[[0,-1],j])[::-1];c_=np.array([[np.abs(e(o['C'],2)-e(l['P'],1)).sum() for l in Sd] for o in out]);n_=len(out);best=c_.argmin(1);fit_=np.median(c_.min(1))<.16
        else: fit_=False
        if fit_:
            if 1:
                for i,o in enumerate(out):
                    P_=Sd[best[i]]['P'];P_=P_[np.argsort(P_[:,1])];C=o['C'];z0,z1=np.sort(C[[0,-1],2]);t=(C[:,2]-z0)/max(z1-z0,1e-6);C[:,1]=np.interp(P_[0,1]+t*(P_[-1,1]-P_[0,1]),P_[:,1],P_[:,0])
    if front and not half: # what stands on it (flames on candles) is known one by one: every one of these stands right below its own
        import pmap as PT
        L_=PT.lies_on(V.T);kd_={t[1]:t[3].split()[0] for t in V.T}
        for ch in [a for a,l in L_.items() if it in l and kd_.get(a)=='rod']:
            H_=[(o['C'][o['C'][:,2].argmin()],o['r'].max()) for o in fit_rod(s,dict(item=ch,on=[],view=v,wires=1))]
            for ar in {id(o['area']):o['area'] for o in out}.values():
                m=[o for o in out if o['area'] is ar];X=np.concatenate([o['C'] for o in m]);zt=X[:,2].max();c=[(abs(h[0]-X[np.argmin(np.hypot(X[:,0]-h[0],X[:,2]-h[2])),0])+abs(h[2]-zt),h) for h,_ in H_ if X[:,0].min()-.12<h[0]<X[:,0].max()+.12 and -.1<h[2]-zt<.25]
                if not c: continue
                y_=min(c,key=lambda e:e[0])[1][1]
                for o in m: o['C'][:,1]=y_
    for a in out:
        m=[o for o in out if o['area'] is a['area'] and o['fat']]
        if a['fat'] and a is not m[0]: c,ax=([0,2],1) if front else ([1,2],0);a['C'][:,ax]=m[0]['C'][((a['C'][:,None,c]-m[0]['C'][None][...,c])**2).sum(2).argmin(1),ax]
    for a in out: # a side branch begins in the line it grows out of
        for e in(0,-1):
            if a['ends'][e]['kind']!='fork' or a['fat']: continue
            c=[(np.linalg.norm((o['C']-a['C'][e])[:,[0,2] if front else [1,2]],axis=1).min(),i) for i,o in enumerate(out) if o is not a]
            if not c: continue
            o=out[min(c)[1]];k=int(np.argmin(np.linalg.norm((o['C']-a['C'][e])[:,[0,2] if front else [1,2]],axis=1)));ax=1 if front else 0;dy=o['C'][k,ax]-a['C'][e,ax]
            if o['len']>=a['len']: t=np.linspace(1,0,len(a['C'])) if e==0 else np.linspace(0,1,len(a['C']));a['C'][:,ax]+=dy*t**2;a['C'][e]=o['C'][k]
    for a in out: # a short stub that touches nothing has no depth of its own: it lies as deep as the long line beside it
        L_=[o for o in out if o is not a and o['len']>4*a['len']]
        if a['fat'] or not L_ or any(E['to'] for E in a['ends']): continue
        ax=1 if front else 0;c=[0,2] if front else [1,2];O_=np.concatenate([o['C'] for o in L_]);d=((a['C'][:,None][...,c]-O_[None][...,c])**2).sum(2)
        if d.min()<(6*max(float(o['r'].max()) for o in L_))**2: a['C'][:,ax]=O_[np.unravel_index(d.argmin(),d.shape)[1],ax]
    return out
def tube(C,r,ends=('round','round'),ratio=1.,view=(0,-1,0)):
    """a line in space with a thickness; ends: round or flat; ratio: how much deeper than wide"""
    C=A(C);r=A(np.maximum(r,.0012));T=S.norm(np.gradient(C,axis=0));t0,t1=-T[0],T[-1];vw=A(view)
    def f(p):
        i,t,d=S.nearest(p,C);R=r[i]*(1-t)+r[i+1]*t;q=p-(C[i]*(1-t[:,None])+C[i+1]*t[:,None]);o=d-R
        if ratio!=1.:
            Tn=S.norm(T[i]*(1-t[:,None])+T[i+1]*t[:,None]);X=S.norm(np.cross(Tn,vw));Y=np.cross(X,Tn);x,y,z=(q*X).sum(1),(q*Y).sum(1),(q*Tn).sum(1);b=R*ratio;k0=np.sqrt((x/R)**2+(y/b)**2+(z/R)**2);k1=np.sqrt((x/R**2)**2+(y/b**2)**2+(z/R**2)**2);o=np.where(k0<1e-4,-np.minimum(R,b),k0*(k0-1)/np.maximum(k1,1e-9))
        for g,c,w in((ends[0],C[0],t0),(ends[1],C[-1],t1)):
            if g=='flat': # cut off square
                a=(p-c)@w;k=((i==0)&(t<=0) if w is t0 else (i==len(C)-2)&(t>=1))|(a>-R*.25)&(np.linalg.norm(p-c,axis=1)<2*R)
                if k.any(): h=np.sqrt(np.maximum((q[k]**2).sum(1)-np.square((q[k]@w)*((a[k]>0))),0));o[k]=np.maximum(np.where(a[k]>0,h-R[k],o[k]),a[k]) if ratio==1. else np.maximum(o[k],a[k])
        return o.astype(np.float32)
    e=float(r.max()*max(ratio,1.))+.004;return f,C.min(0)-e,C.max(0)+e
def swell(V,ar,lines,front,f0=None):
    """a solid thing with the very outline that the map shows, round in section. lines: its middle lines in space, they tell how deep it lies"""
    Q=ar['Q'];pd=12;fat=any(l.get('fat') for l in lines)
    into=None
    if fat and f0 is not None:
        Rx=float(ar['R'].max());into=edt(Q)*V.px;E_=Q.copy();to_=[(E_|np.roll(E_,1,x)|np.roll(E_,-1,x))&ar['oc']&~E_ for x in(0,1)];dr=0 if to_[0].sum()>1.5*to_[1].sum() else 1
        for _ in range(int(Rx)): E_=E_|((np.roll(E_,1,dr)|np.roll(E_,-1,dr))&ar['oc'])
        Q=E_ # a thick spout goes on into what it stands on
    if fat: big=max(float(l['r'].max()) for l in lines);lines=[l for l in lines if l['len']>1.9*big] or lines[:1] # short lines into the corners say nothing about depth
    cuts=[]
    for l in lines: # an end that is cut off square: it does not get round there, it goes on straight and is cut
        for e in(0,1):
            E=l['ends'][e]
            if E['kind'] not in('flat','round') or l['closed']: continue
            T2=np.stack([l['C'][:,0 if front else 1],l['C'][:,2]],1);T2=T2 if e==0 else T2[::-1];k_=min(len(T2)-1,max(4,int(.12*len(T2))));re=float(np.median((l['r'] if e==0 else l['r'][::-1])[2:k_+3]));w=T2[0]-T2[k_];w=w/(np.linalg.norm(w)+1e-9);q0=T2[k_]+w*np.arange(0,np.linalg.norm(T2[0]-T2[k_])+3*re,V.px)[:,None]
            isin=lambda X:(lambda i,j:Q[np.clip(i,0,Q.shape[0]-1),np.clip(j,0,Q.shape[1]-1)]&(i>=0)&(j>=0)&(i<Q.shape[0])&(j<Q.shape[1]))(np.round(V.row(X[...,1])-ar['oy']).astype(int),np.round(V.col(X[...,0])-ar['ox']).astype(int))
            k=isin(q0);tip=q0[int(np.argmin(k))-1 if not k.all() else -1];g1,g2=np.meshgrid(np.linspace(-.5,-.06,8)*re,np.linspace(-.88,.88,15)*re);box=tip+g1[...,None]*w+g2[...,None]*np.array([w[1],-w[0]]);out_=tip+(g1[...,None]+.6*re)*w*1.+g2[...,None]*1.35*np.array([w[1],-w[0]])
            if isin(box).mean()>.94 and isin(out_).mean()<.15: cuts.append((tip,w,re,.25*re if E['to'] else 0.)) # the corners are filled too: really square
    if cuts: pd+=int(1.6*max(c_[2] for c_ in cuts)/V.px)
    Q=np.pad(Q,pd);
    for a_,w,re,_ in cuts:
        i,j=np.mgrid[0:Q.shape[0],0:Q.shape[1]];x_,z_=V.u(j+ar['ox']-pd)-a_[0],V.z(i+ar['oy']-pd)-a_[1];s_=x_*w[0]+z_*w[1];Q=Q|((s_>-.6*re)&(s_<1.4*re)&(np.abs(x_*w[1]-z_*w[0])<re))
    if into is not None: into=np.pad(into,pd,mode='edge')
    oy,ox=ar['oy']-pd,ar['ox']-pd;px=V.px;D=edt(~Q)-edt(Q);D=np.where(D>0,D-.5,D+.5);h,w=Q.shape
    for _ in(0,1): D=(np.roll(D,1,0)+2*D+np.roll(D,-1,0))/4;D=(np.roll(D,1,1)+2*D+np.roll(D,-1,1))/4
    st=3;gy,gx=np.arange(0,h,st),np.arange(0,w,st);G=np.stack(np.meshgrid(gy,gx,indexing='ij'),-1).reshape(-1,2).astype(np.float32);K=ar['K']+pd;R=ar['R']
    for a_,g_,re,_ in cuts:
        kx,kz=V.u(K[:,1]+ox)-a_[0],V.z(K[:,0]+oy)-a_[1];k=(kx*g_[0]+kz*g_[1]>-1.2*re)&(np.abs(kx*g_[1]-kz*g_[0])<1.7*re);q_=a_+np.linspace(-1.2,1.4,14)[:,None]*re*g_;K=np.r_[K[~k],np.stack([V.row(q_[:,1])-oy,V.col(q_[:,0])-ox],1)].astype(np.float32);R=np.r_[R[~k],np.full(14,re/px)]
    B=np.empty(len(G),int)
    for s in range(0,len(G),6000): g=G[s:s+6000];B[s:s+6000]=(((g[:,None]-K[None])**2).sum(2)-R[None]**2).argmin(1) # the ball inside the outline to which a place belongs
    c=0 if front else 1;P=np.concatenate([np.stack([V.row(l['C'][:,2])-oy,V.col(l['C'][:,c])-ox],1) for l in lines]);Yv=np.concatenate([l['C'][:,1-c] for l in lines]);T=np.concatenate([(lambda C:np.abs(np.gradient(C[:,1-c]))/(np.linalg.norm(np.gradient(C[:,[c,2]],axis=0),axis=1)+1e-9))(l['C']) for l in lines]);near=((K[:,None]-P[None])**2).sum(2).argmin(1)
    Rl=np.concatenate([l['r'] for l in lines]);R=np.maximum(R,.95*np.minimum(Rl[near]/px,3*R+2)) # in the corners of an end it is as deep as beside them
    def pic(v,n): 
        X=v[B].reshape(len(gy),len(gx)).astype(np.float32)
        for _ in range(n): X=np.pad(X,1,mode='edge');X=(X[:-2,1:-1]+X[2:,1:-1]+X[1:-1,:-2]+X[1:-1,2:]+2*X[1:-1,1:-1])/6
        return X
    Rm=pic(R*px,40 if fat else 8);Ym=pic(Yv[near],60 if fat else 5);Cs=pic(1/np.sqrt(1+np.minimum(T[near],2.)**2)/np.concatenate([l['rs'] if l.get('rs') is not None else np.full(len(l['C']),l['ratio']) for l in lines])[near],4)
    if into is not None: # how far it is from there to the piece: the pictures do not always agree
        i,j=np.nonzero((into>0)&(into<3*V.px)&Q);X_=np.zeros((len(i),3),np.float32);X_[:,c]=V.u(j+ox);X_[:,2]=V.z(i+oy);X_[:,1-c]=Ym[np.minimum(i//st,Ym.shape[0]-1),np.minimum(j//st,Ym.shape[1]-1)];gap=float(np.clip(np.quantile(f0(X_),.8)+.05*Rx*V.px,.08*Rx*V.px,1.*Rx*V.px)) if len(i) else .45*Rx*V.px
    def at(X,y,x,s): 
        y,x=np.clip(y/s,0,X.shape[0]-1.001),np.clip(x/s,0,X.shape[1]-1.001);i,j=y.astype(int),x.astype(int);a,b=y-i,x-j;return X[i,j]*(1-a)*(1-b)+X[i+1,j]*a*(1-b)+X[i,j+1]*(1-a)*b+X[i+1,j+1]*a*b
    def f(p):
        y,x=V.row(p[:,2])-oy,V.col(p[:,c])-ox;d=at(D,y,x,1)*px;o=np.maximum(np.maximum(-y,y-h+1),np.maximum(-x,x-w+1));d=d-np.maximum(o,0)*px;r_=at(Rm,y,x,st);u=np.maximum(r_-d,0);cs=at(Cs,y,x,st);v=(p[:,1-c]-at(Ym,y,x,st))*cs;e=np.where(d<r_,np.sqrt(u*u+v*v)-r_,np.abs(v)-r_)/np.maximum(cs,1)
        if into is not None: w_=at(into,y,x,1);k=w_>V.px;e[k]=np.maximum(e[k],np.minimum(f0(A(p[k]))-np.maximum(gap*(1-w_[k]/(.8*Rx*V.px)),-.004),w_[k]))
        for a_,g_,re,l_ in cuts: x_,z_=p[:,c]-a_[0],p[:,2]-a_[1];s_=x_*g_[0]+z_*g_[1];k=(s_>-.5*re)&(np.abs(x_*g_[1]-z_*g_[0])<1.7*re)&(s_<2.2*re);e[k]=np.maximum(e[k],s_[k]-l_)
        return e.astype(np.float32)
    y,x=np.nonzero(Q);e=.004;m=float(Rm.max())*max([float(np.max(l['rs'])) if l.get('rs') is not None else l['ratio'] for l in lines]+[1.])*2.3+e;a0,a1=np.sort([V.u(x.min()+ox),V.u(x.max()+ox)]);lo,hi=np.zeros(3),np.zeros(3);lo[c],hi[c]=a0-e,a1+e;lo[2],hi[2]=V.z(y.max()+oy)-e,V.z(y.min()+oy)+e;lo[1-c],hi[1-c]=Yv.min()-m,Yv.max()+m;return f,A(lo),A(hi)
def foot(s,q,l,e,f0):
    """a round plate where a handle is fastened: only when the other picture shows it wider there than the handle"""
    O=views(s.pics).get('side' if l['v']!='side' else 'front');it=q['item']
    if O is None or not O.mask(it).any(): return None
    c=l['C'][0 if e==0 else -1];r=float(np.median(l['r']));M=O.mask(it);ax=1 if l['v']!='side' else 0;i,j=O.ij(c[ax],c[2]);w=int(2.2*r/O.px);y0,x0=max(i-w,0),max(j-w,0);W=M[y0:i+w+1,x0:j+w+1]
    if not W.any(): return None
    D=edt(~np.pad(W,1))[1:-1,1:-1]*O.px;k=np.unravel_index(D.argmax(),D.shape);R=float(D[k])
    if not 1.2*r<R<2.6*r: return None
    p=c.copy();p[ax]=O.u(x0+k[1]);p[2]=O.z(y0+k[0]);X=A(p[None])
    for _ in range(6): g=S.grad(f0,X,.006);g=g/np.maximum(np.linalg.norm(g,axis=1),1e-6)[:,None];X=X-g*f0(X)[:,None]
    n=S.norm(S.grad(f0,X,.02))[0];p=X[0];h=.45*r
    def f(x): w=x-p;a=w@n;return ((lambda k0,k1:k0*(k0-1)/np.maximum(k1,1e-9))(np.sqrt(((w-a[:,None]*n)**2).sum(1)/R**2+(a/h)**2),np.sqrt(((w-a[:,None]*n)**2).sum(1)/R**4+(a/h**2)**2))).astype(np.float32)
    return f,A(p-R-.004),A(p+R+.004)
def slim(C,r,b,most=.0035):
    """fewer points where a line is nearly straight"""
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))];n=int(np.clip(s[-1]/max(most,.18*float(np.median(r))),6,150))+1
    if n>=len(C): return C,r,b
    t=np.linspace(0,s[-1],n);return np.stack([np.interp(t,s,C[:,k]) for k in range(3)],1),np.interp(t,s,r),np.interp(t,s,b.astype(float))>.5
def build_rod(s,q):
    from make import Union
    U=Union();L=fit_rod(s,q);f0=s.on(q['on'])[0] if q.get('on') else None
    if not L: raise ValueError(f'"{q["item"]}" is on none of the maps')
    whole=set()
    for l in L:
        C,r,b=l['C'],l['r'],l['b'];front=l['v']!='side';look=(0,-1 if l['v']!='back' else 1,0) if front else (1,0,0);kinds=[e['kind'] for e in l['ends']]
        for e in(0,1): # an end that is fastened goes on into the piece
            E=l['ends'][e]
            if f0 is None or not E.get('in') or l['fat']: continue
            j=0 if e==0 else -1;k=min(4,len(C)-1);w=S.norm(A(C[j]-C[k if e==0 else -1-k]));g=S.grad(f0,A(C[j][None]),.01)[0];w=S.norm(w-1.2*g);X=C[j]+np.outer(np.linspace(.3,1.,3)*max(1.1*float(r[j]),.012),w)
            if float(f0(A(C[j][None]))[0])<-1.2*r[j]: continue
            if not b.any() and not l['closed']:
                U.add(tube(np.r_[[C[j]],X],np.full(4,.96*float(np.median(r[:6] if e==0 else r[-6:]))),('round','round'),l['ratio'],look),k=.004 if U.lo is not None else 0.);ft=foot(s,q,l,e,f0)
                if ft: U.add(ft,k=.3*float(np.median(r)))
                continue
            C,r,b=(np.r_[X[::-1],C],np.r_[np.full(3,r[0]),r],np.r_[[b[0]]*3,b]) if e==0 else (np.r_[C,X],np.r_[r,np.full(3,r[-1])],np.r_[b,[b[-1]]*3]);kinds[e]='round'
        if not b.any() and any(o['b'].any() for o in L if o['area'] is l['area']):
            if l['len']>4*float(np.median(r)): U.add(tube(C,np.minimum(r,.5*max(float(o['r'].max()) for o in L)),kinds,1.,look))
            continue
        if not b.any():
            i=id(l['area'])
            if i in whole: continue
            whole.add(i);same=[o for o in L if o['area'] is l['area'] and not o['b'].any()];U.add(swell(views(s.pics)[l['v']],l['area'],same,front,f0),k=.004 if U.lo is not None else 0.);hollow(s,q,l,C,r,kinds,U);continue
        C,r,b=slim(C,r,b)
        if l['closed']: kinds=['round','round']
        g=np.split(np.arange(len(b)),np.flatnonzero(np.diff(b.astype(int)))+1);T=S.norm(np.gradient(C,axis=0));X=S.norm(np.cross(T,A(look)));Y=np.cross(X,T);n=l['n'];ra=l['side'] or .55;ra=float(np.clip(ra,.3,1.));u=(2*np.arange(n)+1)/n-1;rw=.94/n
        flat=ra<1.7/n or n<3;W=[(a,0.) for a in u] if flat else [(a,-c) for a,c in zip(u,np.sqrt(np.maximum(1-u**2,0))*(ra-rw))]+[(a,c) for a,c in list(zip(u,np.sqrt(np.maximum(1-u**2,0))*(ra-rw)))[1:-1]]
        for k in g:
            if not b[k[0]]: # a ball, a clamp, a sleeve: one solid piece
                if len(k)==1: k=np.r_[max(k[0]-1,0),k[0],min(k[0]+1,len(b)-1)];k=np.unique(k)
                U.add(tube(C[k],r[k],(kinds[0] if k[0]==0 else 'flat',kinds[1] if k[-1]==len(b)-1 else 'flat'),1.,look));continue
            m=max(1,int(float(np.median(r[k]))/max(np.linalg.norm(np.diff(C,axis=0),axis=1).mean(),1e-6)*.6));k=np.arange(max(k[0]-m,0),min(k[-1]+m+1,len(b)));w=np.interp(k,np.flatnonzero(b),r[b]);w=smooth(w,2.)
            for a,c in W: U.add(tube(C[k]+X[k]*(a*w)[:,None]-Y[k]*(c*w)[:,None],np.full(len(k),float(np.median(w)))*rw))
    if U.lo is None: raise ValueError(f'"{q["item"]}": no line was found in it')
    return U,U.lo,U.hi
def hollow(s,q,l,C,r,kinds,U):
    """a spout or a pipe is open where the picture shows it dark inside at its end"""
    if l['fat']: return
    I=s.pics;V=views(I)[l['v']];K=light(I,V);ax=1 if l['v']=='side' else 0
    lum=lambda P:K[V.ij(P[:,ax],P[:,2])];m=float(np.median(lum(C)))
    for e in(0,1):
        if kinds[e]!='flat' or l['ends'][e]['to']: continue
        j=0 if e==0 else len(C)-1;d=1 if e==0 else -1;k=[j+d*i for i in range(min(len(C)//3,40)) if np.linalg.norm(C[j+d*i]-C[j])<1.1*r[j]]
        if len(k)<2 or r[j]<.018: continue
        dark=np.quantile(lum(C[k]),.3)
        if dark>.5*m: continue
        D=[j+d*i for i in range(len(C)) if np.linalg.norm(C[j+d*i]-C[j])<2.6*r[j]][:max(3,len(C)//2)];w=S.norm(A(C[j]-C[k[-1]]));P=np.r_[[C[j]+w*r[j]*.8],C[D]];U.add(tube(P,np.r_[r[j],r[D]].clip(0,float(np.median(r[D])))*.76,('flat','round')),'cut',.004)
# ---- cages
def shafts(V,M):
    """axis of a cage in one picture: along (0..1) -> middle, half width"""
    F=blobs(~np.pad(M,1))[0:];o=next(b for b in F if b[0,0]);F=~o[1:-1,1:-1];y,x=np.nonzero(F);X=np.stack([V.u(x),V.z(y)],1);c=X.mean(0);d=np.linalg.svd(X[::max(1,len(X)//20000)]-c,full_matrices=False)[2][0];d=d*(-1 if d[1]>0 else 1);best=None
    for g in np.radians(np.arange(-14,14.1,1.)):
        e=np.array([d[0]*np.cos(g)-d[1]*np.sin(g),d[0]*np.sin(g)+d[1]*np.cos(g)]);p=np.array([-e[1],e[0]]);t=(X-c)@e;a=(X-c)@p;lo,hi=t.min(),t.max();n=80;i=np.clip(((t-lo)/(hi-lo)*n).astype(int),0,n-1);A_,B_=np.full(n,np.inf),np.full(n,-np.inf);np.minimum.at(A_,i,a);np.maximum.at(B_,i,a);m=(A_+B_)/2;w=(B_-A_)/2+V.px/2;m=np.where(np.isfinite(m),m,0);w=np.where(np.isfinite(w),w,0);v=float(np.average((m-np.average(m,weights=w))**2,weights=w))
        if best is None or v<best[0]: best=(v,e,p,lo,hi,smooth(m,3.),smooth(middle(w,2),1.2))
    return dict(c=c,e=best[1],p=best[2],lo=best[3],hi=best[4],m=best[5],w=best[6],F=F)
def fit_cage(s,q):
    I=s.pics;it,half=q['item'],q.get('half','');W=views(I);v=max([k for k in W if W[k].mask(it).any()],key=lambda k:half_(W[k],W[k].mask(it),half if k!='side' else '').sum()*(1.15 if k=='front' else 1.),default=None)
    if v is None: raise ValueError(f'"{it}" is on none of the maps')
    if v=='back' and W['front'].mask(it).any(): v='front'
    V=W[v];M=half_(V,V.mask(it),half if v!='side' else '');M=np.any([b for b in blobs(M,20) if b.sum()>.02*M.sum()],0);G=shafts(V,M);n=80;t=(np.arange(n)+.5)/n;w_=('side' if v!='side' else 'front');O=W.get(w_);M2=O.mask(it) if O is not None else None;H=None
    if M2 is not None and M2.any(): H=shafts(O,M2)
    Lm=light(I,V);kk=np.flatnonzero((t>.3)&(t<.85));kk=kk[np.argsort(-G['w'][kk])[:26]]
    def cross(V_,G_,M_): # the wires that are crossed on the way from rim to rim at the widest places
        o=[]
        for k in kk:
            u=np.linspace(-1,1,161);P=G_['c']+G_['e']*(G_['lo']+(k+.5)/n*(G_['hi']-G_['lo']))+G_['p']*(G_['m'][k]+u*G_['w'][k])[:,None];i,j=V_.ij(P[:,0],P[:,1]);o.append(M_[i,j])
        return np.array(o)
    X=cross(V,G,M);cnt=[int((np.diff(np.r_[0,a.astype(int),0])==1).sum()) for a in X];N0=int(round(np.quantile(cnt,.8)));wm=float(np.median(G['w'][kk]));L=np.concatenate([(np.flatnonzero(d==-1)-np.flatnonzero(d==1)) for d in[np.diff(np.r_[0,a.astype(int),0]) for a in X]]);rw=float(np.clip(np.quantile(L,.35)*wm/80/2,.0032,.2*wm));best=None;Z=cross(O,H,M2) if H is not None else None
    for m in([int(q['wires'])] if q.get('wires') else range(max(N0-1,3),max(N0+4,5))): # how many wires, and how the cage is turned: as the pictures show it
        for ph in np.linspace(0,2*np.pi/m,15,endpoint=False):
            a=ph+2*np.pi*np.arange(m)/m;e=0
            for K,c,ww in((X,np.cos(a),wm),(Z,np.sin(a),float(np.median(H['w'][kk])) if H is not None else 1.)):
                if K is None: continue
                g=np.linspace(-1,1,161);on=(np.abs(g[:,None]-c[None]*(1-rw/ww))<rw/ww*1.15).any(1);e+=float(((K>0)&on).sum(1).mean()/np.maximum(((K>0)|on).sum(1),1).mean())
            e-=.012*abs(m-N0)
            if best is None or e>best[0]: best=(e,m,ph)
    k=np.linspace(0,1,n);w=np.maximum(G['w']-rw,.3*rw);P=G['c']+G['e']*(G['lo']+t*(G['hi']-G['lo']))[:,None]+G['p']*G['m'][:,None]
    if H is not None: # the same heights in the other picture
        Q=H['c']+H['e']*(H['lo']+t*(H['hi']-H['lo']))[:,None]+H['p']*H['m'][:,None];tt=(P[:,1]-P[:,1].min())/max(np.ptp(P[:,1]),1e-6);tq=(Q[:,1]-Q[:,1].min())/max(np.ptp(Q[:,1]),1e-6);i=np.argsort(tq);y=np.interp(tt,tq[i],Q[i,0]) if np.ptp(P[:,1])>.4*np.ptp(P[:,0]) else np.full(n,float(Q[:,0].mean()));ra=float(np.clip(np.quantile(H['w'],.95)/max(np.quantile(G['w'],.95),1e-6),.6,1.6));ra=1. if .88<ra<1.12 else ra
    else:
        y=np.zeros(n);ra=1.
        if q.get('on'): f0,lo,hi=s.on(q['on']);g=np.linspace(lo[1],hi[1],80);z_=np.tile(P[:1],(80,1));y[:]=g[int(np.argmin(f0(A(np.stack([z_[:,0],g,z_[:,1]],1)))))]
    C=np.stack([P[:,0],y,P[:,1]] if v!='side' else [y,P[:,0],P[:,1]],1);cov=[] # where it is closed all across: rings, a floor, a lid
    for j in range(n): u=np.linspace(-.94,.94,121);p=G['c']+G['e']*(G['lo']+t[j]*(G['hi']-G['lo']))+G['p']*(G['m'][j]+u*G['w'][j])[:,None];i,k_=V.ij(p[:,0],p[:,1]);cov.append(M[i,k_].mean())
    return dict(C=C,w=w,rw=rw,n=best[1],ph=best[2],ratio=ra,cov=np.array(cov),v=v,len=G['hi']-G['lo'],like=best[0])
def build_cage(s,q):
    from make import Union
    g=fit_cage(s,q);C,w,rw,n=A(g['C']),g['w'],g['rw'],g['n'];look=A((0,-1,0) if g['v']!='side' else (1,0,0));T=S.norm(np.gradient(C,axis=0));X=S.norm(np.cross(T,look));Y=np.cross(X,T);U=Union();k=len(C);solid=(g['cov']>.9)&(2*w>1.25*n*2*rw);print(f'  {q["item"]}: a cage of {n} wires, each {2*rw:.4f} thick',flush=True)
    tip0,tip1=C[0]-T[0]*rw*3,C[-1]
    for j in range(n):
        a=g['ph']+2*np.pi*j/n;c,s_=np.cos(a)*np.sign(X[0,0] or 1),np.sin(a);P=C+X*(c*w)[:,None]+Y*(s_*w*g['ratio'])[:,None];P=np.r_[[tip0+(P[0]-C[0])*.8],P,[tip1+T[-1]*rw*-.2]];P=A(S.spline(P[::2] if len(P)>40 else P,90));U.add(tube(P,np.full(len(P),rw)))
    for z in np.split(np.arange(k),np.flatnonzero(np.diff(solid.astype(int)))+1):
        if not solid[z[0]]: continue
        th=len(z)*g['len']/k;m=z[len(z)//2]
        if th<6*rw and w[m]>2*th: a=np.linspace(0,2*np.pi,49);U.add(tube(C[m]+X[m]*(np.cos(a)*w[m])[:,None]+Y[m]*(np.sin(a)*w[m]*g['ratio'])[:,None],np.full(49,max(th/2,rw))))
        else: z=np.arange(max(z[0]-1,0),min(z[-1]+2,k));U.add(tube(C[z],w[z]+rw,('flat','flat'),g['ratio'],look))
    return U,U.lo,U.hi
# ---- discs and balls
def turn_(a,b): return np.array([np.sin(a)*np.cos(b),-np.cos(a)*np.cos(b),np.sin(b)]) # which way a disc looks: a to the left, b upwards
def shadow(u,z,p,ax,m=5):
    """does the disc p=(x,y,z,a,b,R,h) cover this dot of a picture? ax: the axis one looks along"""
    n=turn_(p[3],p[4]);i=1-ax;nd=n[ax] if abs(n[ax])>.04 else .04;c=(p[i],p[2]);o=np.full(np.shape(u),9.)
    for t in np.linspace(-.5,.5,m)*p[6]: x,y=u-c[0]-t*n[i],z-c[1]-t*n[2];d=-(n[i]*x+n[2]*y)/nd;o=np.minimum(o,x*x+y*y+d*d)
    return np.sqrt(o)/p[5]
def fit_discs(s,q):
    """all discs of an item at once, because in the side picture one lies before the other"""
    from loops import search
    I=s.pics;it=q['item'];key=('discs',it,json.dumps(q.get('on')))
    if key in I.c: return I.c[key]
    W=views(I);V=W['front'];f0,lo,hi=s.on(q['on']);O=W.get('side');B=blobs(V.mask(it));B=[b for b in B if b.sum()>max(40,.06*B[0].sum())] if B else [];on=under(V,it);above=[a for a in V.num if it in under(V,a)];D=[];M=[]
    if not B: raise ValueError(f'"{it}" is not on the front map')
    for b in B:
        import pmap as PT
        for a in above: b=b|(V.mask(a)&PT.hullfill(b))
        b=PT.closed(b);r=max(2,int(.02*np.sqrt(b.sum())));g=edt(~b)>r;b=edt(g)<=r if g.any() else b;y,x=np.nonzero(b);u,z=V.u(x),V.z(y);c=np.array([u.mean(),z.mean()]);R=max(np.ptp(u),np.ptp(z))/2;G=np.stack(np.meshgrid(c[0]+np.linspace(-.6,.6,7)*R,c[1]+np.linspace(-.6,.6,7)*R),-1).reshape(-1,2);P,ok=S.cast(f0,A(np.stack([G[:,0],np.full(49,lo[1]-.2),G[:,1]],1)),np.tile(A([0,1,0]),(49,1)))
        if ok.sum()<8:
            print(f'  NOTE: a disc of "{it}" at {c[0]:+.2f} {c[1]:.2f} lies on nothing and is left out',flush=True);continue
        pl=np.linalg.lstsq(np.c_[G,np.ones(49)][ok],P[ok,1],rcond=None)[0];n=-np.array([-pl[0],1.,-pl[1]]);n/=np.linalg.norm(n);y=float(pl[0]*c[0]+pl[1]*c[1]+pl[2]);a,b_=np.arctan2(n[0],-n[1]),np.arcsin(np.clip(n[2],-1,1));h=.28*R;D.append(np.array([c[0]+n[0]*h/2,y+n[1]*h/2,c[1]+n[2]*h/2,a,b_,R,h]));M.append(b)
    if not D: raise ValueError(f'no disc of "{it}" lies on anything')
    side=O is not None and O.mask(it).any()
    if side: Ms=O.mask(it);Mx=np.isin(O.L,[O.num[a] for a in above if a in O.num]);y,x=np.nonzero(Ms|Mx);p=int(.12*max(np.ptp(y),np.ptp(x)))+3;ys,xs=np.arange(max(y.min()-p,0),min(y.max()+p,O.h)),np.arange(max(x.min()-p,0),min(x.max()+p,O.w));st=max(1,int(max(len(ys),len(xs))/75));ys,xs=ys[::st],xs[::st];SU,SZ=np.meshgrid(O.u(xs),O.z(ys));sm,sx,sb=Ms[np.ix_(ys,xs)],Mx[np.ix_(ys,xs)],O.L[np.ix_(ys,xs)]==0
    soft=lambda d,k=14.:1/(1+np.exp(np.clip((d-1)*k,-30,30)))
    N0=[d.copy() for d in D];up=np.zeros(len(D)) # up: how much higher the side picture shows it
    for rd in range(3):
        for i,(p,b) in enumerate(zip(D,M)):
            y,x=np.nonzero(b);e=int(.1*np.ptp(x))+3;ys_,xs_=np.arange(max(y.min()-e,0),min(y.max()+e,V.h)),np.arange(max(x.min()-e,0),min(x.max()+e,V.w));st=max(1,int(max(len(ys_),len(xs_))/48));ys_,xs_=ys_[::st],xs_[::st];FU,FZ=np.meshgrid(V.u(xs_),V.z(ys_));fm=b[np.ix_(ys_,xs_)].astype(float);p0=D[i].copy();oth=None
            if side: oth=[(shadow(SU,SZ-up[j],o,0),o[0]) for j,o in enumerate(D) if j!=i];cov=np.max([soft(o) for o,_ in oth],0) if oth else np.zeros(SU.shape)
            def loss(t):
                w=p0+t[:7]*np.array([p0[5],p0[5],p0[5],1.,1.,p0[5],p0[5]]);sh=up[i]+t[7]*p0[5]
                if w[5]<.02*p0[5] or not .06*w[5]<w[6]<1.2*w[5] or max(abs(w[3]),abs(w[4]))>1.45: return 9.
                a=soft(shadow(FU,FZ,w,1));l=4*float(np.abs(a-fm).sum()/max(fm.sum(),1))
                if side:
                    c=soft(shadow(SU,SZ-sh,w,0));near=w[0]>0;bad=c*(sb if not near else ~(sm|sx));l+=1.*float(bad.sum()+((1-np.maximum(c,cov))*sm).sum())/max(sm.sum()/len(D),1)
                return l+.10*float(((w[3:5]-N0[i][3:5])**2).sum())+.3*(sh/p0[5])**2+.3*np.log(w[6]/N0[i][6])**2 # it lies flat on what is below it, as far as the pictures allow
            best=min((search(loss,np.array([0,0,0,a_,b_,0,0,0.]),np.array([.05,.12,.05,.2,.2,.06,.12,.05]),300 if rd<2 else 600) for a_,b_ in(((0,0),(.3,0),(-.3,0),(0,.25)) if rd==0 else ((0,0),))),key=lambda o:o[1])[0];D[i]=p0+best[:7]*np.array([p0[5],p0[5],p0[5],1.,1.,p0[5],p0[5]]);up[i]+=best[7]*p0[5]
    K=light(I,V);out=[]
    for p in D: # a raised rim: a clear line all the way round, not far inside the edge
        n=turn_(p[3],p[4]);x=S.norm(np.cross(A([0,0,1]),A(n)));z=np.cross(n,x);a=np.linspace(0,2*np.pi,90,endpoint=False)
        for _ in range(3): d=float(f0(A(p[:3]+n*p[6]*.4+(np.outer(np.cos(a),x)+np.outer(np.sin(a),z))*p[5])).min())-.15*p[6];p[:3]-=n*np.clip(d,-.3*p[6],0) # its rim does not sink in anywhere
        g=np.linspace(.5,.97,48);c=p[:3]+n*p[6]/2;L=np.array([K[V.ij(*(c+(np.outer(np.cos(a),x)+np.outer(np.sin(a),z))*r*p[5])[:,[0,2]].T)] for r in g]);e=np.median(np.abs(np.gradient(smooth_(L),axis=0)),1);k=int(np.argmax(e[6:42]))+6;out.append((p,float(g[k]) if e[k]>1.7*np.median(e)+.004 else 0.))
    I.c[key]=out;return out
def smooth_(L): return (np.roll(L,1,0)+2*L+np.roll(L,-1,0))/4
def build_disc(s,q):
    from make import Union
    U=Union();half=q.get('half','')
    for p,rim in fit_discs(s,q):
        if half and (p[0]>0)!=(half=='L'): continue
        n=A(turn_(p[3],p[4]));c=A(p[:3]);R,h=float(p[5]),float(p[6]);rd=min(.32*h,.1*R);print(f'  {q["item"]}: a disc {2*R:.3f} wide and {h:.3f} thick, turned {np.degrees(p[3]):+.0f} and tilted {np.degrees(p[4]):+.0f} degrees'+(f', rim from {rim:.2f}' if rim else ''),flush=True)
        def f(x,n=n,c=c,R=R,h=h,rd=rd,rim=rim):
            w=x-c;a=w@n;r=np.linalg.norm(w-a[:,None]*n,axis=1);u,v=r-R+rd,np.abs(a)-h/2+rd;d=np.hypot(np.maximum(u,0),np.maximum(v,0))+np.minimum(np.maximum(u,v),0)-rd
            if rim: d=S.smax(d,-np.maximum(r-R*rim,h/2-.22*h-a),rd*.7)
            return d.astype(np.float32)
        e=np.sqrt(np.maximum(1-n**2,0))*R+h/2+.004;U.add((f,c-e,c+e))
    if U.lo is None: raise ValueError(f'no disc of "{q["item"]}" on this side')
    return U,U.lo,U.hi
def build_ball(s,q):
    from make import Union
    I=s.pics;it,half=q['item'],q.get('half','');W=views(I);V=W['front'];O=W.get('side');U=Union();f0,lo,hi=s.on(q['on']) if q.get('on') else (None,None,None);v='front'
    if not V.mask(it).any(): raise ValueError(f'"{it}" is not on the front map')
    B=blobs(half_(V,V.mask(it),half));B=[b for b in B if b.sum()>.08*B[0].sum()]
    for b in B:
        y,x=np.nonzero(b);x0,x1,z0,z1=V.u(x.min()),V.u(x.max()),V.z(y.max()),V.z(y.min());r=(x1-x0+z1-z0)/4+V.px/2;c=[(x0+x1)/2,0.,(z0+z1)/2]
        if f0 is not None: P,ok=S.cast(f0,A([[c[0],lo[1]-.3,c[2]]]),A([[0,1,0]]));y0=float(P[0,1]) if ok[0] else None
        else: y0=0.
        if y0 is None: # nothing lies behind it (the pommel below a fist): as deep as the side picture shows it, else level with what it sits on
            y0=float(lo[1]+hi[1])/2+.35*r
            if O is not None and O.mask(it).any():
                S_=[(abs(float(O.z(np.nonzero(b_)[0]).mean())-c[2]),float(O.u(np.nonzero(b_)[1]).mean())) for b_ in blobs(O.mask(it)) if b_.sum()>.2*(np.pi*r*r/V.px**2)]
                if S_ and min(S_)[0]<1.2*r: y0=min(S_)[1]+.35*r
        Y=np.linspace(y0-.95*r,y0+.9*r,56);e=.12*np.abs(Y-(y0-.35*r))/r
        if O is not None and O.mask(it).any():
            a=np.linspace(-1,1,15);gx,gz=np.meshgrid(a,a);k=gx**2+gz**2<.95;gx,gz=gx[k]*r,gz[k]*r;me=O.num[it];top=[O.num[a_] for a_ in under(V,it) if a_ in O.num]
            for j,yy in enumerate(Y): l=O.L[O.ij(yy+gx,c[2]+gz)];e[j]+=(l==0).mean()*2+(np.isin(l,top).mean()*(1. if c[0]>0 else .15))-(l==me).mean()
        c[1]=float(Y[int(np.argmin(e))]);U.add(S.ellipsoid(c,[r]*3))
    return U,U.lo,U.hi
def build_coil(s,q):
    """a wire wound round something, a spring: rings side by side. Their number is counted in the picture"""
    from make import Union
    I=s.pics;it,half=q['item'],q.get('half','');W=views(I);v='front' if W['front'].mask(it).any() else 'side';V=W[v];K=light(I,V);O=W.get('side' if v=='front' else 'front');U=Union();f0,lo,hi=s.on(q['on']) if q.get('on') else (None,None,None);B=blobs(half_(V,V.mask(it),half if v=='front' else ''));B=[b for b in B if b.sum()>.15*B[0].sum()] if B else []
    if not B: raise ValueError(f'"{it}" is on none of the maps')
    for b in B:
        import pmap as PT
        b=PT.closed(b);y,x=np.nonzero(b);X=np.stack([V.u(x),V.z(y)],1);c=X.mean(0);k=K[y,x];best=None
        for th in np.radians(np.arange(-90,90,3.)): # across the wires light and dark change most
            d=np.array([np.sin(th),np.cos(th)]);t=(X-c)@d;n=max(12,int(np.ptp(t)/V.px/1.5));i=np.clip(((t-t.min())/(np.ptp(t)+1e-9)*n).astype(int),0,n-1);m=np.bincount(i,minlength=n);p=np.bincount(i,k,minlength=n)/np.maximum(m,1);p=p[2:-2];s_=np.std(p-smooth(p,max(2.,n/9)))
            if best is None or s_>best[0]: best=(s_,d,p,t.min(),t.max())
        _,d,p,t0,t1=best;p=np.convolve(np.pad(p,1,mode='edge'),[.25,.5,.25],'valid');pk=[]
        for j in range(1,len(p)-1):
            if p[j]>=p[j-1] and p[j]>p[j+1]:
                if pk and p[pk[-1]:j+1].min()>.86*min(p[pk[-1]],p[j]): pk[-1]=j if p[j]>p[pk[-1]] else pk[-1]
                else: pk.append(j)
        n=int(q.get('wires') or max(len(pk),1));e=np.array([-d[1],d[0]]);o=(X-c)@e;w=float(np.ptp(np.quantile(o,[.01,.99]))/2);r=(t1-t0)/n/2;y_=0.
        if O is not None and O.mask(it).any(): yy,xx=np.nonzero(O.mask(it));z=O.z(yy);k_=np.abs(z-c[1])<.7*(t1-t0);y_=float((lambda u:(u.min()+u.max())/2)(O.u(xx[k_] if k_.sum()>20 else xx)));dw=float(np.ptp(O.u(xx[k_] if k_.sum()>20 else xx))/2)
        else: dw=w
        dw=float(np.clip(dw,.7*w,1.4*w));c3=lambda u:np.array([u[0],y_,u[1]] if v=='front' else [y_,u[0],u[1]]);D=A(c3(d)-c3([0,0]));E=A(c3(e)-c3([0,0]));G=S.norm(np.cross(D,E));a=np.linspace(0,2*np.pi,41);print(f'  {it}: {n} turns of wire {2*r:.3f} thick',flush=True)
        for j in range(n): m=c3(c)+D*(t0+(2*j+1)*r);P=m+np.outer(np.cos(a),E)*(w-r)+np.outer(np.sin(a),G)*(dw-r)+np.outer(np.linspace(-.5,.5,41),D)*r*.5;U.add(tube(P,np.full(41,r*.97)))
    return U,U.lo,U.hi
def build(s,q):
    if getattr(s.pics,'parts',None) is None: s.pics.parts=json.load(open(s.pics.d+'/parts.json'))
    was=getattr(s.pics,'rodg',1);s.pics.rodg=group(s.pics,q['item'])
    try: return build_(s,q)
    finally: s.pics.rodg=was
def build_(s,q):
    if q['type']=='balloon':
        import balloon as BA
        return BA.build(s,q)
    if q['type']=='beads':
        import beads as BD
        return BD.build(s,q)
    return dict(rod=build_rod,cage=build_cage,disc=build_disc,pot=build_pot,knob=build_ball,coil=build_coil)[q['type']](s,q)
def draft(I,O,it,k,halves,on,num):
    was=getattr(I,'rodg',1);I.rodg=group(I,it)
    try: return draft_(I,O,it,k,halves,on,num)
    finally: I.rodg=was
def draft_(I,O,it,k,halves,on,num):
    """the lines of make.py for one item of these kinds"""
    o=[];cnt=num
    if num and num>=3 and 'front' in views(I) and len([b for b in blobs(views(I)['front'].mask(it),40)])>=num: num=0 # that many separate rods, not that many wires in one
    if not num and 'front' in views(I) and len(blobs(views(I)['front'].mask(it),40))>=3 and len(halves)<2: num=1 # spikes, candles, quills: each is one solid rod
    w=f',wires={int(num)}' if num and num>=1 else ''
    for a,b in halves:
        if k=='rod': L=lines(I,it,seen_best(I,it,a),a if seen_best(I,it,a)!='side' else '');V=views(I)[seen_best(I,it,a)];r=min([float(np.median(l['r']))/(max(wires(I,V,l)[0],1)) for l in L[:3]] or [.01])
        elif k=='cage': r=.006
        elif k=='coil': r=.012
        elif k=='beads':
            import beads as BD
            r=BD.thick(I,it,views(I),a) or .01;r=float(np.clip(num if num and num<.06 else r,.0045,.05));o.append(f"pc('{it}{b}','{it}',[beads('{it}',{on!r}{f',half={a!r}' if a else ''},r={round(r,4)})],item='{it}',outline=False,step={round(float(np.clip(r*.3,.0014,.004)),4)})");continue
        elif k=='balloon': o.append(f"pc('{it}{b}','{it}',[balloon('{it}',{on!r}{f',half={a!r}' if a else ''}{f',n={int(cnt)}' if cnt and cnt>=2 else ''})],item='{it}',step=.0035)");continue
        else: r=.03
        o.append(f"pc('{it}{b}','{it}',[{k if k!='ball' else 'knob'}('{it}',{on!r}{f',half={a!r}' if a else ''}{w})],item='{it}',outline=False,step={round(float(np.clip(r*.4,.0016,.0045)),4)})")
    return o
# ---- pots
def build_pot(s,q):
    """a thing made on a lathe that stands upright (pot, bowl, bell, bottle, teapot body): the front picture gives its outline, the side picture how deep it is; what stands on it leaves no trace"""
    import pmap as PT
    I=s.pics;it=q['item'];W=views(I);H=.0025;big=PT.whole(I,it+'.f');P={}
    if big is None: raise ValueError(f'"{it}" is not on the front map')
    for v,k in(('front','f'),('side','s'),('back','b')):
        w=PT.whole(I,f'{it}.{k}')
        if w is None or v not in W: continue
        V=W[v];M=blobs(PT.closed(w[0]))[0];y=np.flatnonzero(M.any(1));z=V.z(y);u=V.u(np.arange(V.w));a=np.where(M[y],u[None],9e9).min(1)-abs(V.sx)/2;b=np.where(M[y],u[None],-9e9).max(1)+abs(V.sx)/2;i=np.argsort(z);P[v]=(z[i],a[i],b[i])
    z0,z1=P['front'][0][[0,-1]];Z=np.arange(z0,z1+H/2,H);n=len(Z);get=lambda v:(np.interp(Z,P[v][0],P[v][1]),np.interp(Z,P[v][0],P[v][2]));a,b=get('front');w=(b-a)/2;mx=float(np.median(((a+b)/2)[w>.5*w.max()]));E_=[mx-a,b-mx]
    ra=np.ones(n);my=np.zeros(n);k=max(3,int(.03*n));w=np.minimum(*E_)
    if 'side' in P:
        c,d=get('side');h=(d-c)/2;ok=(Z>P['side'][0][0]+.02)&(Z<P['side'][0][-1]-.02)&(w>.3*w.max());t=np.arange(n)
        if ok.sum()>10:
            q0=float(np.median((h/w)[ok]));e_=int(.02*n);O_=np.stack([h/np.maximum(np.roll(w,j),1e-3) for j in range(-e_,e_+1)]);rr=np.take_along_axis(O_,np.abs(np.log(np.maximum(O_,1e-3)/q0)).argmin(0)[None],0)[0];r=np.interp(t,t[ok],rr[ok]);ra=smooth(middle(r,3*k),k*2.5);m=(c+d)/2;f=np.polyfit(Z[ok],m[ok],1)
            for _ in range(4): e=np.abs(m-np.polyval(f,Z));g=ok&(e<=np.quantile(e[ok],.6)+1e-6);f=np.polyfit(Z[g],m[g],1)
            my=np.polyval(f,Z);print(f'  {it}: a pot {2*w.max():.3f} wide and {2*(w*ra).max():.3f} deep, leans {np.degrees(np.arctan(f[0])):+.0f} degrees',flush=True)
    if 'back' in P: c,d=get('back');m=float(np.median(((c+d)/2)[w>.5*w.max()]));E_+=[m-c,d-m]
    if 'side' in P: c,d=get('side');E_+=[(my-c)/ra,(d-my)/ra]
    bad=np.abs(E_[0]-E_[1])>.03*w.max();bad=smooth(np.convolve(bad,np.ones(9),'same')>0,8.);w=(E_[0]+E_[1])/2*(1-bad)+smooth(middle(np.median(E_,0),3*k),k*2.)*bad # where left and right are not alike something stood before its rim: there all pictures are asked
    w=smooth(middle(w,2),1.);pd=30;R=int(w.max()/H)+pd;pl=[(0.,0.)]+[(w[0],0.)]
    for i in range(1,n-1): # the outline as a line without needless corners
        if abs(w[i]-pl[-1][0])>.0035 or i-pl[-1][1]>8: pl.append((w[i],float(i)))
    pl+=[(w[-1],n-1.),(0.,n-1.)];L_=A([[x,k*H,0] for x,k in pl]);gz,gr=np.meshgrid((np.arange(-pd,n+pd))*H,(np.arange(-pd,R)+.5)*H,indexing='ij');D=S.nearest(A(np.stack([np.abs(gr),gz,0*gz],-1).reshape(-1,3)),L_)[2].reshape(gz.shape);D=np.where((np.abs(gr)<np.interp(gz/H,np.arange(n),w))&(gz>0)&(gz<(n-1)*H),-D,D)
    def f(p):
        t=(p[:,2]-z0)/H;ti=np.clip(t,0,n-1);r=np.interp(ti,np.arange(n),ra);y=(p[:,1]-np.interp(ti,np.arange(n),my));rho=np.hypot(p[:,0]-mx,y/r);i=np.clip(t+pd,0,D.shape[0]-1.001);j=np.clip(rho/H-.5+pd,0,D.shape[1]-1.001);i0,j0=i.astype(int),j.astype(int);u,v=i-i0,j-j0;d=D[i0,j0]*(1-u)*(1-v)+D[i0+1,j0]*u*(1-v)+D[i0,j0+1]*(1-u)*v+D[i0+1,j0+1]*u*v;far=np.maximum(rho/H-.5+pd-(D.shape[1]-1),0)+np.maximum(np.maximum(-(t+pd),t+pd-D.shape[0]+1),0);d=d+far*H;c=np.abs(p[:,0]-mx)/np.maximum(rho,1e-6);return (d*np.minimum(1.,c+(1-c)*r)).astype(np.float32)
    dp=float((w*ra).max())+abs(my-my.mean()).max()+.01;return f,A([mx-w.max()-.01,my.mean()-dp,z0-.01]),A([mx+w.max()+.01,my.mean()+dp,z1+.01])
# ---- straps
def join_runs(R,gap=.13):
    """pieces of one band that a buckle, a hand or a belt cuts through become one line again"""
    R=[(np.array(p,float),r) for p,r in R];go=True
    while go and len(R)>1:
        go=False;best=None
        for i in range(len(R)):
            for j in range(len(R)):
                if i==j: continue
                for a in(0,1):
                    for b in(0,1):
                        A_=R[i][0][::-1] if a else R[i][0];B_=R[j][0][::-1] if b else R[j][0];d=B_[0]-A_[-1];l=np.linalg.norm(d);k=lambda P,e:(lambda q:q/(np.linalg.norm(q)+1e-9))(P[-1]-P[max(-len(P),-9)] if e else P[min(len(P)-1,8)]-P[0])
                        ta,tb=k(A_,1),k(B_,0);u=d/(l+1e-9)
                        if l<gap and ta@tb>.8 and (l<.012 or (u@ta>.8 and u@tb>.8)) and max(R[i][1],R[j][1])<2.2*min(R[i][1],R[j][1]) and (best is None or l<best[0]): best=(l,i,j,A_,B_)
        if best: _,i,j,A_,B_=best;n=(np.concatenate([A_,B_]),(R[i][1]*len(A_)+R[j][1]*len(B_))/(len(A_)+len(B_)));R=[r for k_,r in enumerate(R) if k_ not in(i,j)]+[n];go=True
    return R
def straps(I,it,thick,on,skip=()):
    """`raised N strap on X`: long bands of one width, laid along their middle line as true straps with clean edges. The shapes for make.py as text, or [] when the map shows no band"""
    o=[];W=views(I)
    for v in('front','back'):
        if v not in W: continue
        R=[(l['P'],float(np.median(l['r']))) for l in lines(I,it,v) if l['len']>.035];R=[q for q in R if q[1]>.45*max(p[1] for p in R)] # scraps between other things are no band
        for P,r in join_runs(R):
            s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
            if s[-1]<max(.09,3.2*r): continue
            n=int(np.clip(s[-1]/.06,3,14));g=np.linspace(0,s[-1],n);Q=np.stack([np.interp(g,s,smooth(P[:,k],min(3.,len(P)/8))) for k in(0,1)],1)
            o.append(f"strap({on!r},{[[round(float(x),3),round(float(z),3)] for x,z in Q]},{round(2*r,4)},{thick},seen={v!r},lift=.002)")
    return o
def coat_edges(I,it,inner,opened=None,wide=.036,thick=.012):
    """`round coat`: a coat that stands open over a shirt. The shirt is painted on the trunk; along the border the coat gets a raised front edge, as pictures show it. opened: the skirt of the coat, the edges run on over the sash to its front edges. The shapes for make.py as text"""
    p=f'{I.d}/map/under-front.npz'
    if not os.path.exists(p): return []
    Z=dict(np.load(p));inn=[q for q in inner if q in Z]
    if not inn: return []
    M=np.any([Z[q] for q in inn],0);b=I.box('dressed','front');h,w=M.shape;U=b[0]+(np.arange(w)+.5)/w*(b[1]-b[0]);H=b[3]-(np.arange(h)+.5)/h*(b[3]-b[2]);C=Z.get(it);o=[]
    V_=views(I)['front'];vis=np.any([V_.mask(q) for q in inn if q in V_.num],0);ys=np.flatnonzero((M.sum(1)>3)&(vis.sum(1)>3)) if vis.shape==M.shape else np.flatnonzero(M.sum(1)>3) # only where one sees into it
    if len(ys)<30: return []
    S=views(I)['front'].mask(opened) if opened else None
    for sg in(1,-1):
        P=[]
        for y in ys:
            x=np.flatnonzero(M[y]);e=x[-1] if (U[-1]-U[0])*sg>0 else x[0];d=1 if (U[-1]-U[0])*sg>0 else -1;j=min(max(e+4*d,0),w-1)
            if abs(U[e])<.35 and (C is None or C[y,j]): P.append((U[e],H[y]))
        P=np.array(P)
        if len(P)<30 or np.ptp(P[:,1])<.1: continue
        P=P[np.argsort(-P[:,1])];x=middle(P[:,0],9);t=np.linspace(P[0,1]-.004,P[-1,1]+.004,7);z=P[:,1][::-1];xs=np.interp(t,z,smooth(x,min(12.,len(x)/8))[::-1]);Q=[[float(a)+sg*wide*.35,float(c)] for a,c in zip(xs,t)]
        if S is not None and S.any():
            r=[y for y in np.flatnonzero(S.any(1)) if (S[y]&(U*sg>0)).any()];r=r[max(2,len(r)//50):max(6,len(r)//6)]
            if r:
                g=[np.min(np.abs(U[S[y]&(U*sg>0)])) for y in r];zt=float(H[r[0]]);x1=sg*(float(np.median(g))+wide*.35)
                if 0<Q[-1][1]-zt<.35 and abs(x1-Q[-1][0])<.16: Q+=[[Q[-1][0]*.6+x1*.4,Q[-1][1]*.6+zt*.4],[x1,zt-.004]]
        o.append((it if S is None else None,f"{[[round(a,3),round(c,3)] for a,c in Q]},{wide},{thick},lift=.001"))
    return [q for _,q in o]
