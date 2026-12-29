"""What lies in front of what, taken from the parts maps: where a picture shows item Q, nothing else may stand before Q.
Small things that sank in (studs, rings, buckles) come out first; then everything that pokes through is pushed in behind the item the picture shows there."""
import numpy as np
VIEWS=dict(front=(1,1,0,0),back=(1,-1,0,0),side=(0,-1,1,0),right=(0,1,1,1)) # depth axis, its sign (small = near), axis across, mirrored
def parts_of(f,n):
    """number of the connected part of every vertex"""
    l=np.arange(n)
    while 1:
        m=l[f].min(1);k=l.copy()
        for j in range(f.shape[1]): np.minimum.at(k,f[:,j],m)
        k=k[k]
        if (k==l).all(): return np.unique(l,return_inverse=True)[1]
        l=k
def ease(g,V,E,slope=.8,most=40,smooth=3):
    """a dot that is pushed in takes its neighbours along, a little less with every step: a soft hollow instead of a torn rim"""
    a,b=E[:,0],E[:,1];l=np.linalg.norm(V[a]-V[b],axis=1)*slope;g=g.copy()
    for _ in range(most):
        k=(g[a]>l+1e-5)|(g[b]>l+1e-5)
        if not k.any(): break
        x,y,w=a[k],b[k],l[k];n=g.copy();np.maximum.at(n,y,g[x]-w);np.maximum.at(n,x,g[y]-w)
        if np.abs(n-g).max()<2e-4: break
        g=n
    k=(g[a]>0)|(g[b]>0);x,y=a[k],b[k]
    if len(x):
        c=np.bincount(x,minlength=len(g))+np.bincount(y,minlength=len(g))
        for _ in range(smooth): m=(np.bincount(x,g[y],len(g))+np.bincount(y,g[x],len(g)))/np.maximum(c,1);g=np.where(c>0,np.maximum(.5*g+.5*m,g*.9),g)
    return g
def settle(pics,js,U_,R,say=lambda *a:0,F=None):
    import pmap as PT
    T=PT.table(pics.n if hasattr(pics,'n') else pics.d.rstrip('/').split('/')[-2 if pics.d.rstrip('/').endswith('pictures') else -1]);kind={t[1]:t[3].split() for t in T};sc=js.get('scale',2.)/2;px=.003*sc;far=.09*sc
    X=[(i,U.q['item'].split(',')) for i,(U,r) in enumerate(zip(U_,R)) if r and U.q.get('item')]
    X=[(i,l) for i,l in X if 'strands' not in kind.get(l[0],())] # hanging locks were cut to the pictures already; sorting them would tear the locks and the neck
    if not X: return R
    own=lambda i,v:not U_[i].q.get('views') or ('side' if v=='right' else v) in U_[i].q['views'] # an emblem made once for the front and once for the side: each speaks for its own picture
    R=[None if r is None else (np.array(r[0],float),*r[1:]) for r in R];lo=np.min([r[0].min(0) for r in R if r],0)-.02-1.5*far;hi=np.max([r[0].max(0) for r in R if r],0)+.02+1.5*far;sh=np.ceil((hi-lo)/px).astype(int)+2;nz=sh[2]
    num={t[1]:i for i,t in enumerate([t for t in T if t[0]==1],1)};items=sorted({a for _,l in X for a in l});lab={};raw={}
    for v in('front','back','side'):
        G=None;p_=f'{pics.d}/map/{v}1.npy'
        if not __import__('os').path.exists(p_): continue
        ids=np.load(p_)
        for k,a in enumerate(items):
            M=ids==num[a] if a in num else None
            if M is None or not M.any(): continue
            b=pics.box('dressed',v)
            ax=VIEWS[v][2];na=sh[ax];u=((lo[ax]+(np.arange(na)+.5)*px-b[0])/(b[1]-b[0])*M.shape[1]).astype(int);w=((b[3]-(lo[2]+(np.arange(nz)+.5)*px))/(b[3]-b[2])*M.shape[0]).astype(int);ok=np.outer((u>=0)&(u<M.shape[1]),(w>=0)&(w<M.shape[0]))
            g=M[np.clip(w,0,M.shape[0]-1)][:,np.clip(u,0,M.shape[1]-1)].T&ok
            if G is None: G=np.full((na,nz),-1,np.int16)
            G[g]=k
        if G is not None:
            E=G.copy() # one dot in from every border: there the maps are not exact
            for ax in(0,1):
                for s in(1,-1): E[np.roll(G,s,ax)!=G]=-1
            lab[v]=E;raw[v]=G
    if not lab: return R
    one={}
    for p in js.get('pieces',[]): one.setdefault(p.get('item',''),set()).update(p.get('printed',[])) # pieces that flow into each other (a leg into the belly) are not sorted against each other: that would tear the join
    for q in js.get('pieces',[]):
        for c in q.get('shapes',[]):
            if c.get('type')=='joined':
                i_=next((p.get('item','').split(',') for p in js['pieces'] if p['name']==c['into']),[])
                for a in q.get('item','').split(','):
                    for b in i_: one.setdefault(a,set()).add(b);one.setdefault(b,set()).add(a)
    hand={i for i,_ in X if U_[i].q.get('hand')} # shaped by hand in extra.py: they stay where they were put, the others make room
    def points(i):
        v,f=R[i][0],np.asarray(R[i][1]);v=np.clip(v,lo+px,hi-px);return np.concatenate([v,v[f].mean(1)]+[(v[f[:,j]]+v[f[:,j-1]])/2 for j in range(f.shape[1])])
    def depth(P,vw):
        ax,s,ac,mi=VIEWS[vw];D=np.full((sh[ac],nz),9.);np.minimum.at(D,(((P[:,ac]-lo[ac])/px).astype(int),((P[:,2]-lo[2])/px).astype(int)),P[:,ax]*s);C=D.copy()
        for a in(-1,0,1):
            for b in(-1,0,1): C=np.minimum(C,np.roll(np.roll(D,a,0),b,1))
        return np.where(D<9,D,C)
    views=[v for v in VIEWS if ('side' if v=='right' else v) in lab];L=lambda v:lab['side' if v=='right' else v];Dp={(i,v):depth(p,v) for i,_ in X for p in [points(i)] for v in views};out=0
    big=sc*(2.5 if pics.d.rstrip('/').endswith('_head') else 1.);far=far*big/sc
    for i,l in X: # small things come out
        tooth=kind.get(l[0],['?'])[0]=='solid' and np.ptp(R[i][0],0).max()<.3*sc # a tusk, a horn: half the way, the rest the skin gives way
        if i in hand or len(l)>1 or kind.get(l[0],['?'])[0] not in('studs','plate') and not tooth: continue
        V,f=R[i][0],np.asarray(R[i][1]);c=parts_of(f,len(V));k=items.index(l[0]);ch=0
        for m in range(c.max()+1):
            g=c==m;best=None
            for v in views[:2] if tooth else views:
                ax,s,ac,_=VIEWS[v];D=depth(V[g],v);H=(D<9)&(raw['side' if v=='right' else v]==k);n=int(H.sum())
                if n>12 and (best is None or n>best[0]):
                    O=np.min([Dp[j,v][H] for j,_ in X if j!=i],0) if len(X)>1 else np.full(n,9.);best=(n,v,D[H]-O)
            if best is None: continue
            need=best[2];need=need[(need<far)&(need>-far)]
            if len(need)<8 or (need>-.001).mean()<.2: continue
            s_=(float(np.quantile(need,.85))+.004*sc)*(.45 if tooth else 1.)
            if s_>0: ax,s,_,_=VIEWS[best[1]];V[g,ax]-=s*s_;ch+=1
        if ch:
            out+=ch
            for v in views: Dp[i,v]=depth(points(i),v)
    n_=0;ok={} # dots that some picture shows as they are stay where they are
    for i,l in X:
        V=np.clip(R[i][0],lo+px,hi-px);g=np.zeros(len(V),bool);k=[items.index(a) for a in l]
        for v in views:
            ax,s,ac,_=VIEWS[v];a=((V[:,ac]-lo[ac])/px).astype(int);b=((V[:,2]-lo[2])/px).astype(int);O=np.min([Dp[j,v] for j,_ in X],0);g|=np.isin(L(v)[a,b],k)&(V[:,ax]*s<O[a,b]+.012*sc)
        ok[i]=g
    E_={}
    def edges_(i):
        if i not in E_: f=np.asarray(R[i][1]);n_v=len(R[i][0]);e=np.sort(np.concatenate([np.stack([f[:,j],f[:,j-1]],1) for j in range(f.shape[1])]),1).astype(np.int64);e=np.unique(e[:,0]*n_v+e[:,1]);e=np.stack([e//n_v,e%n_v],1);E_[i]=e[e[:,0]!=e[:,1]]
        return E_[i]
    def soft(i,g,m,a): # how far every dot goes in. A layer (strap, leaf, cuff) never sinks more than a third of its thickness where a picture shows it
        layer=kind.get(a,['?'])[0] in('flat','raised','paint');t=next((float(x) for x in kind.get(a,['?'])[1:] if x.replace('.','',1).isdigit()),.01)
        e=ease(g,R[i][0],edges_(i),*((1.5,40,1) if layer else ()))
        return np.where(m,np.maximum(e,g),np.minimum(e,.33*t)) if layer else e
    head_=pics.d.rstrip('/').endswith('_head');tall=lambda a:max([np.ptp(R[i][0][:,2]) for i,l in X if a in l] or [0]);kd=lambda a:kind.get(a,['?'])[0]
    for v in views: # then what pokes through goes in
        ax,s,ac,_=VIEWS[v];lb=raw['side' if v=='right' else v];Q=np.full(lb.shape,9.)
        for i,l in X:
            m=np.isin(lb,[items.index(a) for a in l if not head_ or kd(a)=='mass' or kd(a)=='solid' and (ac or tall(a)<.3*sc)])
            if head_ and kd(l[0])=='mass': # an eyelash has the colour of the hair: thin bits say nothing
                for _ in range(5): m=m&np.roll(m,1,0)&np.roll(m,-1,0)&np.roll(m,1,1)&np.roll(m,-1,1)
                for _ in range(4): m=m|np.roll(m,1,0)|np.roll(m,-1,0)|np.roll(m,1,1)|np.roll(m,-1,1)
                m&=np.isin(lb,[items.index(a) for a in l])
            if own(i,v): Q=np.where(m,np.minimum(Q,Dp[i,v]),Q)
        N_=Q.copy()
        for a_ in(-1,0,1):
            for b_ in(-1,0,1): N_=np.minimum(N_,np.roll(np.roll(Q,a_,0),b_,1))
        Q=np.where((Q>=9)&(lb>=0),N_,Q)
        D2=np.where(Q<9,Q,-9.) # behind the deepest dot close by, else the coarser net shows through between two dots
        for ax_ in(0,1): D2=np.maximum(D2,np.maximum(np.roll(D2,1,ax_),np.roll(D2,-1,ax_)))
        D2=np.where(Q<9,np.minimum(D2,Q+.03*sc),9.)
        O_=np.min([np.where(np.isin(lb,[items.index(a) for a in l]),9.,Dp[i,v]) for i,l in X],0);lim=(.045 if ac else .06)*big if head_ else (.03 if ac else .06)*big;far_=Q-O_>lim # too much stands before it there: then all stay as they are
        for i,l in X:
            if i in hand: continue
            if U_[i].q['shapes'][0].get('type') in('bell','belltrim','hem','forearm','cuff','humanhand','fingerrings') or kind.get(l[0],['?'])[0] in('open','lining') and 'on' not in kind[l[0]] or kind.get(l[0],['?'])[0]=='lining': continue # thin walls with a measured rim stay as they are, the others give way
            if kind.get(l[0],['?'])[0] in('studs','plate','ring','glasses','rod','cage','disc','ball','coil','beads') or head_ and kind.get(l[0],['?'])[0] in('flat','raised','paint','lidded'): continue # in a face skin, eyes and brows lie too close to be sorted
            mine=np.isin(lb,[items.index(x) for x in {*l,*(b_ for a_ in l for b_ in one.get(a_,()))} if x in items]) # at the item's own border the map is not exact to the dot
            for ax_ in(0,1): mine=mine|np.roll(mine,1,ax_)|np.roll(mine,-1,ax_)
            V=R[i][0];a=np.clip(((V[:,ac]-lo[ac])/px).astype(int),0,lb.shape[0]-1);b=np.clip(((V[:,2]-lo[2])/px).astype(int),0,nz-1);q=Q[a,b];d=V[:,ax]*s;m=(R[i][2][:,ax]*s<-.3)&(q<9)&(lb[a,b]>=0)&~mine[a,b]&(d<q+.004*sc)&(q-d<lim)&~far_[a,b]&(~ok[i]|(ac==0)|(q-d<.012*big))
            if m.any(): g_=np.zeros(len(V));g_[m]=np.maximum(D2[a,b][m]+.006*sc-d[m],0);V[:,ax]+=soft(i,g_,m,l[0])*s;n_+=int(m.sum());Dp[i,v]=None
        for i,l in X: # the other views see it as it is now
            if Dp[i,v] is None:
                p=points(i)
                for w in views: Dp[i,w]=depth(p,w)
    def tuck(V,deep=.08,E=None):
        """the same for dots of another figure that sits on this one (a head in its collar)"""
        V=V.copy();n=0;aw_={t[1] for t in T if 'away' in t[3].split()} # where the picture shows the head itself, nothing of it is behind the neck that this figure lends it
        for v in views[:2]:
            ax,s,ac,_=VIEWS[v];lb=L(v);Q=np.full(lb.shape,9.)
            for i,l in [x for x in X if own(x[0],v)]: Q=np.where(np.isin(lb,[items.index(a) for a in l if a not in aw_]),np.minimum(Q,Dp[i,v]),Q)
            a=((V[:,ac]-lo[ac])/px).astype(int);b=((V[:,2]-lo[2])/px).astype(int);g=(a>=0)&(a<lb.shape[0])&(b>=0)&(b<nz);q=np.where(g,Q[np.clip(a,0,lb.shape[0]-1),np.clip(b,0,nz-1)],9.);d=V[:,ax]*s;H=raw[v]<0
            for _ in range(6): H=H|np.roll(H,1,0)|np.roll(H,-1,0)|np.roll(H,1,1)|np.roll(H,-1,1)
            lim=np.where(H[np.clip(a,0,lb.shape[0]-1),np.clip(b,0,nz-1)],.012,deep)*sc;m=(q<9)&(d<q+.003*sc)&(q-d<lim);g=np.zeros(len(V));g[m]=(q[m]+.003*sc-d[m])
            if E is not None and m.any(): g=np.maximum(ease(g,V,E,1.5),g) # the rim of what is pushed in runs out softly, else it is torn to shreds
            V[:,ax]+=g*s;n+=int(m.sum())
        return V,n
    def give(H,V,E,deep=.12):
        """the other way round: where a picture shows the head (chin, beard), the collar goes behind it. H: dots of the head, V, E: dots and edges of a piece of this figure"""
        V=V.copy();n=0;aw=[i for i,t in enumerate([t for t in T if t[0]==1],1) if 'away' in t[3].split()]
        for v in [z for z in views if not VIEWS[z][2]]: # front and back only
            p_=f"{pics.d}/map/{'side' if v=='right' else v}1.npy"
            if not aw or not __import__('os').path.exists(p_): continue
            M=np.isin(np.load(p_),aw);b=pics.box('dressed','side' if v=='right' else v);ax,s,ac,mi=VIEWS[v]
            def at(P): u=((P[:,ac]-b[0])/(b[1]-b[0])*M.shape[1]).astype(int);w=((b[3]-P[:,2])/(b[3]-b[2])*M.shape[0]).astype(int);k=(u>=0)&(u<M.shape[1])&(w>=0)&(w<M.shape[0]);return M[np.clip(w,0,M.shape[0]-1),np.clip(u,0,M.shape[1]-1)]&k
            h=H[(H[:,ac]>lo[ac])&(H[:,ac]<hi[ac])&(H[:,2]>lo[2])&(H[:,2]<hi[2])]
            if not len(h): continue
            D=np.full((sh[ac],nz),9.);np.minimum.at(D,(((h[:,ac]-lo[ac])/px).astype(int),((h[:,2]-lo[2])/px).astype(int)),h[:,ax]*s)
            for _ in range(2):
                for a_ in(0,1): D=np.minimum(D,np.minimum(np.roll(D,1,a_),np.roll(D,-1,a_)))
            a=((V[:,ac]-lo[ac])/px).astype(int);c=((V[:,2]-lo[2])/px).astype(int);q=D[np.clip(a,0,sh[ac]-1),np.clip(c,0,nz-1)];d=V[:,ax]*s;m=(q<9)&(d<q+.02*sc)&(q-d<deep*sc)&at(V)
            if m.any(): g=np.zeros(len(V));g[m]=q[m]+.02*sc-d[m];V[:,ax]+=np.maximum(ease(g,V,E,1.5),g)*s;n+=int(m.sum())
        return V,n
    if F is not None: F.tuck=tuck;F.give=give
    say(f'  {out} small things brought out, {n_} dots pushed in behind what the pictures show')
    return [None if r is None else (r[0].astype(np.float32),*r[1:]) for r in R]
