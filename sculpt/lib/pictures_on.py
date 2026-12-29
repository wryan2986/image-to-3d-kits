"""The picture's own paint on the pieces. Each piece takes only picture dots that look like its own material, so a neighbour can never smear onto it.
Every piece is first shifted to where the picture has it; how far that was is told, so a wrong place can be put right."""
import os,json
import json,numpy as np
try: import bpy
except ImportError: bpy=None # only cutting and measuring then
import sdf as S
from sdf import A,norm
DEPTH=1. # how much hollows darken the picture's paint (figure.json: depth)
SEE=dict(front=(0,-1,0),back=(0,1,0),side=(1,0,0))
def srgb(h): return np.array([int(h[i:i+2],16) for i in(1,3,5)])/255
def tolin(c): return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def lab(c):
    l=tolin(np.clip(c,0,1));m=np.array([[.4122,.5363,.0515],[.2119,.6807,.1074],[.0883,.2817,.6300]]);q=np.cbrt(np.maximum(l@m.T,0));return q@np.array([[.2105,.7936,-.0041],[1.978,-2.4286,.4506],[.026,.7828,-.8087]]).T
def away(X,m):
    """how far each colour (n,3 in Lab) is from this material's dark - colour - light"""
    c0=srgb(m['colour']);dk=srgb(m['dark']) if m.get('dark') else c0*.45;lt=srgb(m['light']) if m.get('light') else np.minimum(c0*1.35+.05,1);K=lab(np.array([dk,c0,lt]));w=np.array([.55,1.6,1.6]);d=np.full(len(X),9.)
    for a,b in((K[0],K[1]),(K[1],K[2])):
        ab=(b-a)*w;t=np.clip(((X-a)*w@ab)/(ab@ab+1e-9),0,1.15);d=np.minimum(d,np.linalg.norm((X-a)*w-t[:,None]*ab,axis=1))
    return d
def alike(img,m,tol,others=(),where=()):
    """0..1 for every dot of a picture (h,w,4): could it be this material? others: materials it is not, if they fit a dot better the dot is theirs"""
    X=lab(img[...,:3].reshape(-1,3));d=away(X,m);a=np.clip((tol*1.5-d)/(tol*.7),0,1);mid=lab(srgb(m['colour'])[None])[0];w=np.array([.55,1.6,1.6])
    O=[(o,g) for o,g in zip(others,where or [None]*len(others)) if np.linalg.norm((lab(srgb(o['colour'])[None])[0]-mid)*w)>.075]
    if O: e=np.min([np.where(g.ravel(),away(X,o),9.) if g is not None else away(X,o) for o,g in O],0);a=np.maximum(a*np.clip((e-d)/.02+1.,0,1),np.clip((e-d)/.03,0,1)*np.clip((tol*2.8-d)/tol,0,1))
    return a.reshape(img.shape[:2])*(img[...,3]>.6)
def heal(c,a,levels=5):
    """smooth colours over the dots that do not count, from the good ones around them; also tells how near good ones are (0..1)"""
    if levels==0 or min(a.shape)<8:
        k=max(a.sum(),1e-6);return np.where(a[...,None]>1e-3,c,(c*a[...,None]).sum((0,1))/k),a
    H,W=a.shape;h,w=H//2*2,W//2*2;q=a[:h,:w].reshape(h//2,2,w//2,2);A2=q.mean((1,3));C2=(c[:h,:w]*a[:h,:w,None]).reshape(h//2,2,w//2,2,3).sum((1,3))/np.maximum(q.sum((1,3)),1e-6)[...,None]
    C2,N2=heal(C2,np.clip(A2*2,0,1),levels-1);up=lambda z:blur(np.pad(np.repeat(np.repeat(z,2,0),2,1),((0,H-h),(0,W-w))+((0,0),)*(z.ndim-2),mode='edge'),1)
    U,n=up(C2),up(N2);return c*a[...,None]+U*(1-a[...,None]),np.maximum(a,n*.93)
def blur(a,n=1):
    for _ in range(n):
        for ax in(0,1): a=(np.roll(a,1,ax)+a*2+np.roll(a,-1,ax))/4
    return a
def fill(c,a,n=14):
    """good colours grow outward over the dots that do not count"""
    w=(a>.5).astype(np.float32);o=c*w[...,None];k=w.copy()
    for _ in range(n):
        so=sum(np.roll(o,s,x) for s in(1,-1) for x in(0,1));sk=sum(np.roll(k,s,x) for s in(1,-1) for x in(0,1));new=(k<.5)&(sk>0);o[new]=so[new]/sk[new][:,None];k[new]=1
    return np.where(k[...,None]>.5,o,c)
class Paint:
    def __init__(s,pics,js,pieces,faces=None):
        """pieces: [(name, v, n, material)] of all solids, to know what hides what"""
        s.p=pics;s.js=js;s.im={};s.al={};s.sum={};s.px=.008*js.get('scale',2.)/2;V=np.concatenate([q[1] for q in pieces]);s.lo=V.min(0)-.05;s.sh=np.ceil((V.max(0)+.05-s.lo)/s.px).astype(int)+2;s.z={}
        for k,d,i in(('front',(0,-1,0),0),('back',(0,1,0),0),('left',(1,0,0),1),('right',(-1,0,0),1)):
            B=np.full((s.sh[i],s.sh[2]),-9.,np.float32);u=((V[:,i]-s.lo[i])/s.px).astype(int);w=((V[:,2]-s.lo[2])/s.px).astype(int);np.maximum.at(B,(u,w),V@A(d));C=B.copy()
            for a in(-1,0,1):
                for b in(-1,0,1): C=np.maximum(C,np.roll(np.roll(B,a,0),b,1))
            s.z[k]=(C,A(d),i)
        s.bvh=None
        if faces: # what hides what, exactly
            from mathutils.bvhtree import BVHTree
            n0=0;T=[]
            for q,f in zip(pieces,faces): f=np.asarray(f);T+=(f+n0).tolist();n0+=len(q[1])
            s.bvh=BVHTree.FromPolygons(V.astype(float).tolist(),T)
        s.foot={} # where in each view a material can be at all, with a margin
        for q in pieces:
            for i in(0,1):
                g=s.foot.setdefault((q[3],i),np.zeros((s.sh[i],s.sh[2]),bool));g[((q[1][:,i]-s.lo[i])/s.px).astype(int),((q[1][:,2]-s.lo[2])/s.px).astype(int)]=1
        for k,g in s.foot.items():
            for _ in range(5): g=g|np.roll(g,1,0)|np.roll(g,-1,0)|np.roll(g,1,1)|np.roll(g,-1,1)
            s.foot[k]=g
    def where(s,st,v,mk,shape):
        l,r,b,t=s.p.I['sets'][st][v];i=1 if v=='side' else 0;g=s.foot[mk,i];h,w=shape;a=((l+(np.arange(w)+.5)/w*(r-l)-s.lo[i])/s.px).astype(int);c=((b+(np.arange(h)+.5)/h*(t-b)-s.lo[2])/s.px).astype(int);oa=(a>=0)&(a<g.shape[0]);oc=(c>=0)&(c<g.shape[1]);return g[np.clip(a,0,g.shape[0]-1)][:,np.clip(c,0,g.shape[1]-1)].T&oa[None]&oc[:,None]
    def seen(s,v,n,k,lo=.12):
        if s.bvh is not None:
            d=s.z[k][1];f=n@d;w=np.clip((f-lo)/.3,0,1);g=np.flatnonzero(w>0);o=(v[g]+n[g]*.0015+d*.0015).astype(float).tolist();D=tuple(float(x) for x in d);c=s.bvh.ray_cast
            hit=np.array([h if (h:=c(a,D)[3]) is not None else 9. for a in o]);w[g[hit<9.]]=0;return w
        B,d,i=s.z[k];u=((v[:,i]-s.lo[i])/s.px).astype(int);w=((v[:,2]-s.lo[2])/s.px).astype(int);f=n@d;return np.clip((.016+1.6*s.px*np.minimum(np.sqrt(1-np.clip(f,.2,1)**2)/np.clip(f,.2,1),4)-(B[u,w]-v@d))/.012,0,1)*np.clip((f-.20)/.35,0,1)
    def pic(s,st,v):
        if (st,v) not in s.im:
            i=bpy.data.images.load(f'{s.p.d}/{st}/{v}.png');w,h=i.size;q=np.empty(w*h*4,np.float32);i.pixels.foreach_get(q);s.im[st,v]=q.reshape(h,w,4)
        return s.im[st,v]
    def key(s,st,v,mk,it=None):
        if (st,v,mk,it) not in s.al:
            m=s.js['materials'][mk];I=s.pic(st,v);used={p['material'] for p in s.js['pieces'] if not p.get('hidden')};a=s.label(st,v,it,I) if it and st in('dressed','animeclean') else alike(I,m,m.get('match',.055),[s.js['materials'][k] for k in used if k!=mk and (k,0) in s.foot],[s.where(st,v,k,I.shape[:2]) for k in used if k!=mk and (k,0) in s.foot]) if not m.get('all') else (I[...,3]>.6).astype(np.float32);e=max(1,int(m.get('trim',1.)*I.shape[0]/(s.p.I['sets'][st][v][3]-s.p.I['sets'][st][v][2])*.0022*s.js.get('scale',2.)/2));ins=(I[...,3]>.9).astype(np.float32)
            if it: e=2 if s.p.d.rstrip('/').endswith('_head') else 4 if any(p.get('item')==it and p['shapes'][0].get('type') in('belltrim','hem','cuff','bell') for p in s.js['pieces']) else 1 # a band with a measured rim never lies on the picture to the dot
            for _ in range(e+(0 if it else 2)): ins=np.minimum.reduce([ins]+[np.roll(ins,k,x) for k in(1,-1) for x in(0,1)]) # the light rim of the cut-out never counts
            a=a*ins;eyes=None
            if it and st=='dressed' and s.p.d.rstrip('/').endswith('_head'):
                if v=='front' and getattr(s.p,'openings',None):
                    import lids as LI
                    own=it if it in s.p.openings else None;eyes=LI.lash(s.p,*a.shape,own)[::-1]
                    if own: I_,a=LI.behind(s.p,I[::-1],a[::-1],own);I,a=I_[::-1],a[::-1]
                a=s.foreign(I,a,I.shape[0]/abs(s.p.I['sets'][st][v][3]-s.p.I['sets'][st][v][2]),eyes)
            r=a
            for _ in range(e): r=np.minimum.reduce([r]+[np.roll(r,k,x) for k in(1,-1) for x in(0,1)]) # rims mix with the neighbour's colour
            if eyes is not None: r=np.where(eyes,np.maximum(r,a),r)
            g=blur(np.minimum(a,np.clip(blur(r,e+1)*3,0,1)),1);c,near=heal(I[...,:3],g);a=np.clip((near-.45)*2.6,0,1);o=bpy.data.images.new(f'{st}-{v}-{mk}',I.shape[1],I.shape[0],alpha=True);o.alpha_mode='CHANNEL_PACKED';o.pixels.foreach_set(np.dstack([c,a]).astype(np.float32).ravel());o.pack();s.al[st,v,mk,it]=(o,a,c)
        return s.al[st,v,mk,it]
    def foreign(s,I,a,px,keep=None):
        """the maps are right to a few dots only: along the rim of an item, dots that look like the neighbour (hair of a beard on a nose) are left out"""
        n=max(2,int(.008*px));M=a>.5;r=M
        for i in range(n): r=np.logical_and.reduce([r]+[np.roll(r,k,x) for k in(1,-1) for x in(0,1)])
        if r.sum()<.3*max(M.sum(),1): return a
        c,_=heal(I[...,:3],r.astype(np.float32));d=np.abs(I[...,:3]-c)@np.float32([.4,.4,.2]);bad=M&~r&(d>.09)
        if keep is not None: bad&=~keep
        for _ in range(2): bad=bad|np.roll(bad,1,0)|np.roll(bad,-1,0)|np.roll(bad,1,1)|np.roll(bad,-1,1)
        return a*(~(bad&~r&(True if keep is None else ~keep)))
    def label(s,st,v,it,I):
        """exactly the dots of this item, from the parts map"""
        import pmap as PT
        if getattr(s.p,'parts',None) is None: s.p.parts=json.load(open(s.p.d+'/parts.json'))
        has=[q for q in it.split(',') if any(p['item']==q and p['view']==v for p in s.p.parts['parts'].values())] # a nose is not on the back picture, the head it sits on is
        if v=='front' and any(p.get('item')==it and any(c.get('type')=='human' for c in p['shapes']) for p in s.js['pieces']): has+=[q for q in {p['item'] for p in s.js['pieces'] if any(c.get('type')=='eyeballs' for c in p['shapes']) or p.get('item')=='brows'}] # the corners of the eyes are flesh, but on the picture they belong to the eyes
        has+=[z for p in s.js['pieces'] if p.get('item')==it for z in p.get('printed',[]) if z not in has and any(q['item']==z and q['view']==v for q in s.p.parts['parts'].values())] # what is printed on it
        kin=set() # pieces that flow into each other have the same skin: where the map draws the line between leg and belly says nothing about the paint
        for p in s.js['pieces']:
            for c in p['shapes']:
                if c.get('type')!='joined': continue
                q=next((x.get('item') for x in s.js['pieces'] if x['name']==c['into']),None);leg=c['shape'].get('type')=='tucked'
                if q and p.get('item')==it: kin|=set(q.split(','))
                if q==it and leg: kin|=set((p.get('item') or '').split(','))
        has+=[z for z in kin if z and z not in has and any(q['item']==z and q['view']==v for q in s.p.parts['parts'].values())]
        if not has: return np.zeros(I.shape[:2],np.float32)
        try: M=PT.mask(s.p,[f'{q}.{v[0]}' for q in has],holes=True)[0][::-1]
        except ValueError: return np.zeros(I.shape[:2],np.float32)
        if v=='front' and getattr(s.p,'openings',None): # the lids are built along the exact edge of the eyes: paint ends there too
            import lids as LI
            M=LI.edged(s.p,M[::-1],has)[::-1]
        gn=[p for p in s.p.parts.get('gone',{}).values() if p['view']==v and p.get('map',1)==1 and p['item'] in {t[1] for t in PT.table(os.path.basename(s.p.d.rstrip('/'))) if t[0]==1 and t[1]!='rest'}]
        if gn: # a thing left out of this picture (drop NAME.b1) has thrown a shadow on what is behind it: that is not its paint either
            L=np.load(f'{s.p.d}/map/{v}1.npy');G=np.zeros(L.shape,bool)
            for p in gn:
                for r in PT.runs(L==p['label']):
                    if [int(r[0][0]),int(r[0][1])]==p['seed']:
                        for y,b,c in r: G[y,b:c]=True
            if G.sum()>.0008*G.size:
                k=max(2,L.shape[0]//110);C=np.cumsum(np.pad(G.astype(np.int32),((0,0),(k+1,k))),1);G=(C[:,2*k+1:]-C[:,:-2*k-1])>0;C=np.cumsum(np.pad(G.astype(np.int32),((4*k+1,k),(0,0))),0);G=(C[5*k+1:]-C[:-5*k-1])>0 # k dots to the sides and up, four times as far down
                if G.shape==M.shape and (M[::-1]*~G).sum()>.4*M.sum(): M=M*~G[::-1]
        h,w=I.shape[:2];return M[np.ix_(((np.arange(h)+.5)*M.shape[0]/h).astype(int),((np.arange(w)+.5)*M.shape[1]/w).astype(int))].astype(np.float32)
    def sample(s,a,u,w):
        h,W=a.shape[:2];x=np.clip((u*W).astype(int),0,W-1);y=np.clip((w*h).astype(int),0,h-1);r=a[y,x];ok=(u>=0)&(u<1)&(w>=0)&(w<1);return r*(ok if r.ndim==1 else ok[:,None])
    def piece(s,U,v,n,C,say,quads=None):
        q=U.q;mk=q['material'];m=s.js['materials'][mk]
        if q.get('picture')==False or m.get('picture')==False: return None
        I=s.p.I['sets'];st=q.get('picture');small=m.get('own') and not st # little hard things keep their own clean colour
        m_trim=float(m.get('trim',1.))
        def soft(w):
            if quads is None: return w
            cut=1+int(round((m_trim-1)*2.5)) if m_trim>1 else 1
            if s.bvh is not None:
                for k in range(2): m=w[quads].mean(1);c=np.bincount(quads.ravel(),minlength=len(w));w=np.minimum(np.bincount(quads.ravel(),np.repeat(m,quads.shape[1]),minlength=len(w))/np.maximum(c,1),w*1.6)
                return w
            for k in range(5+cut):
                m=w[quads].min(1) if k<cut else w[quads].mean(1);o=np.full(len(w),9.) if k<cut else np.zeros(len(w))
                if k<cut: np.minimum.at(o,quads.ravel(),np.repeat(m,4));w=np.where(o<9,o,w)
                else: c=np.bincount(quads.ravel(),minlength=len(w));w=np.bincount(quads.ravel(),np.repeat(m,4),minlength=len(w))/np.maximum(c,1)
            return w
        if not isinstance(st,str):
            st='dressed' if 'dressed' in I else 'body';h=I.get('head',{}).get('front')
            if h and v[:,2].min()>h[2]+(h[3]-h[2])*.02 and np.ptp(v[:,0])<abs(h[1]-h[0])*1.1:
                u=v[(s.seen(v,n,'front')>.3)];b=I['head']['front'];ok=len(u)<30 or s.sample(s.key('head','front',mk)[1],(u[:,0]-b[0])/(b[1]-b[0]),(u[:,2]-b[2])/(b[3]-b[2])).mean()>.35 # is it on that sheet at all? (a hat often is not)
                if ok: st='head'
        nose=on_=None;zone=None;s.nx=n[:,0]
        if getattr(U,'bare',None) is not None and s.p.d.rstrip('/').endswith('_head'):
            nose=np.clip((U.bare(v)-.002)/.004,0,1);on_=nose*np.clip((.012-np.min([np.where(((v>lo-.02)&(v<hi+.02)).all(1),f(v),.1) for f,lo,hi in U.proud],0))/.008,0,1) # on_: on the nose itself, not where it runs out into the cheek
        if getattr(U,'eyes',None):
            import lids as LI
            zone=LI.zone(s.p,U.eyes,v)
            if getattr(U,'bare',None) is not None: k_=1-np.clip((U.bare(v)-.004)/.006,0,1);zone=(zone[0]*k_,zone[1]*k_[:,None]) # not the nose beside it
        out={};W=np.zeros((len(v),3),np.float32);got=np.zeros((len(v),3));gw=np.zeros(len(v));tell=[]
        for j,(vw,ks) in enumerate((('front',['front']),('side',['left','right']),('back',['back']))):
            if vw not in I[st] or vw not in q.get('views',('front','side','back')): continue # "views": which pictures paint this piece
            w=np.max([s.seen(v,n,k,.02 if q.get('item') else .12) for k in ks],0)
            w=soft(w)*(.9 if vw=='side' else 1)
            i=1 if vw=='side' else 0;l,r,b,t=I[st][vw];im,al,co=s.key(st,vw,mk,q.get('item'));g=np.where(w>.25)[0];off=np.zeros(2)
            exact=vw=='front' and bool(getattr(s.p,'openings',None)) and (zone is not None or q.get('item') in s.p.openings) # eyes and lids are built from this very picture: nothing is moved
            if len(g)>30:
                g=g[::max(1,len(g)//3000)];x,z=v[g,i],v[g,2];sc=s.js.get('scale',2.)/2;best=-9;base=float(s.sample(al,(x-l)/(r-l),(z-b)/(t-b)).mean())
                for rg,sp in((.008,.004),) if q.get('item') else ((.03,.010),(.008,.004)):
                    c0=off.copy()
                    for dx in np.arange(-rg,rg+1e-6,sp)*sc:
                        for dz in np.arange(-rg,rg+1e-6,sp)*sc:
                            o=c0+[dx,dz];f=float(s.sample(al,(x+o[0]-l)/(r-l),(z+o[1]-b)/(t-b)).mean())-3.*np.hypot(*o)/sc
                            if f>best+1e-4: best,off=f,o
                fit=best+3.*np.hypot(*off)/sc
                if fit<base+.05 or exact: off=np.zeros(2);fit=base
                if np.hypot(*off)>.012*sc: tell.append(f'{vw}: move {"x" if i==0 else "y"} {off[0]:+.3f}, z {off[1]:+.3f}')
                elif fit<.45: tell.append(f'{vw}: only {fit*100:.0f}% of the picture there looks like "{mk}"')
                if fit<.25: w=w*0
            X_=np.stack([v[:,i]+off[0],v[:,2]+off[1]],1);vis=w>.3
            if q.get('item') and vis.sum()>200 and not exact: # the piece is a little larger or smaller than in this picture, because another picture shows it so: the paint is stretched to it
                y_,x_=np.nonzero(al>.6);xf=l+(x_+.5)/al.shape[1]*(r-l);zf=b+(y_+.5)/al.shape[0]*(t-b);sd=1 if U.name.endswith(' L') else -1 if U.name.endswith(' R') else 0
                if sd and i==0: k_=xf*sd>0;xf,zf=xf[k_],zf[k_]
                if len(xf)>300:
                    P0,P1=np.quantile(X_[vis],[.01,.99],0);Q0,Q1=np.quantile(np.stack([xf,zf],1),[.01,.99],0);k_=(Q1-Q0)/np.maximum(P1-P0,1e-6);Y_=Q0+(X_-P0)*k_
                    if (np.abs(np.log(np.maximum(k_,1e-6)))<.3).all() and np.abs(np.r_[Q0-P0,Q1-P1]).max()>.012:
                        f0_=s.sample(al,(X_[vis,0]-l)/(r-l),(X_[vis,1]-b)/(t-b)).mean();f1_=s.sample(al,(Y_[vis,0]-l)/(r-l),(Y_[vis,1]-b)/(t-b)).mean()
                        if f1_>f0_+.04: X_=Y_;tell.append(f'{vw}: paint stretched {k_[0]:.2f} x {k_[1]:.2f}')
            if nose is not None: X_=X_+s.within(U,vw,X_,on_)
            if zone is not None: # lids and the skin next to them are painted by the front picture alone, also where they turn away from it
                if vw=='front': X_=X_+zone[1];w=np.maximum(w,zone[0])
            uv=np.stack([(X_[:,0]-l)/(r-l),(X_[:,1]-b)/(t-b)],1).astype(np.float32);out[vw]=(im,uv);W[:,j]=w;a=s.sample(al,uv[:,0],uv[:,1])*w;got+=tolin(s.sample(co,uv[:,0],uv[:,1]))*a[:,None];gw+=a
        if on_ is not None and 'front' in out and 'side' in out: h_=s.hid*np.clip(W[:,1]*s.sample(s.key(st,'side',mk,q['item'])[1],*out['side'][1].T)*4-.4,0,1);W[:,0]*=1-h_;zone=None if zone is None else (zone[0]*(1-h_),zone[1])
        blank=getattr(s,'back',0);s.hid=s.back=0
        if tell: say(f'  {U.name}: '+'; '.join(tell))
        if q.get('item') and 'front' in out and q.get('picture')!='animeclean': # the same item is a little lighter or redder in one picture than in the other: all take the tone of the front one
            smp=lambda vw:(s.sample(s.key(st,vw,mk,q['item'])[1],*out[vw][1].T),tolin(s.sample(s.key(st,vw,mk,q['item'])[2],*out[vw][1].T)))
            af,cf=smp('front')
            for j,vw in((1,'side'),(2,'back')):
                if vw not in out: continue
                ao,co_=smp(vw);k=(W[:,0]>.3)&(W[:,j]>.3)&(af>.6)&(ao>.6)
                if k.sum()<80: continue
                gain=np.clip((cf[k].mean(0)+.004)/(co_[k].mean(0)+.004),.72,1.4)**.85;out[vw]=(*out[vw],gain);a=ao*W[:,j];got+=co_*a[:,None]*(gain-1)
        if q.get('item') and len(out)>1: # two pictures never agree to the dot: one of them leads at every place, the front one first
            two=1. if ',' in q['item'] or np.abs(v[:,0]).min()<.03 or v[:,0].min()*v[:,0].max()>0 else 2.
            big={vw:float((s.sample(s.key(st,vw,mk,q['item'])[1],*np.random.default_rng(3).random((2,20000)))>.6).mean())*abs((I[st][vw][1]-I[st][vw][0])*(I[st][vw][3]-I[st][vw][2]))/(two if vw!='side' else 1.) for vw in out}
            H=np.zeros_like(W) # only a picture that really shows the item at this place may lead there, else its filler colour comes out
            for j,vw in enumerate(('front','side','back')):
                if vw in out: H[:,j]=np.clip(s.sample(s.key(st,vw,mk,q['item'])[1],out[vw][1][:,0],out[vw][1][:,1])*1.6-.4,0,1)
            Hs=H[:,1].copy();H=W*H;k_=H.max(1)>.03;W=np.where(k_[:,None],H,W);own=s.owner(U,v,n,W,big);W=own[0]
            if U.name[-2:] in(' L',' R') and 'side' in out: # the inside of a hand, an arm or a leg is in no picture: it takes the paint of its outside, not a plain colour
                W[:,1]=np.maximum(W[:,1],(1-np.clip(W.max(1)/.15,0,1))*Hs)
            X=W*np.float32([1.15,1.,1.05] if ',' in q['item'] else [1.,1.4,1.] if big.get('side',0)>1.25*max(big.get('front',0),big.get('back',0)) else [1.3,1.,1.05]) # a face is painted from the front well round to the cheeks; a shoulder plate from the side, which shows most of it
            X=X*np.clip(np.stack([-n[:,1],np.abs(n[:,0]),n[:,1]],1),.05,1) # and the one that looks at it most squarely
            cover=np.minimum(W.max(1,keepdims=True)*(30. if q['shapes'][0].get('type')=='human' else 3. if ',' in q['item'] else 1.),1.);W=s.meet(X,out,n,own[2],zone,quads,lambda vw:s.detail(st,vw,mk,q['item']))
            if q.get('printed'): W=s.stamps(q,st,mk,out,W,cover,say)
            s.doubled(U,own,W,H,out,mk,say,st)
        elif str(q.get('picture')).startswith('animelocks') and len(out)>1: R_=np.stack([.35+.65*np.clip(s.sample(np.load(s.p.d+'/'+q['picture']+'/'+x+'.npy'),*out[x][1].T),0,1) if x in out else np.ones(len(W)) for x in('front','side','back')],1);X=(W*R_*np.float32([1.2,1.,1.05]))**10;W=X/np.maximum(X.sum(1,keepdims=True),1e-9)*W.max(1,keepdims=True) # drawn locks: two pictures laid over each other would show double lines
        if q.get('item') and len(out)>1 and not small: q.get('picture')=='animeclean' or s.even(out,W,v,lambda vw:(s.sample(s.key(st,vw,mk,q['item'])[1],*out[vw][1].T),tolin(s.sample(s.key(st,vw,mk,q['item'])[2],*out[vw][1].T))));W=np.where(W>0,np.maximum(W,1e-9)**.25,0)*cover # the shader takes the fourth power
        if np.ndim(blank): W=W*np.where(blank>0,.2*np.clip(1-blank,0,1),1.)[:,None]**.25;W[blank>.98]=0;got=got*(1-blank)[:,None];gw=gw*(1-blank) # its own colour, in the tone of the skin around it
        s.last=(W,out)
        filled=False
        if q.get('item') and not small and out and quads is not None and q['shapes'][0].get('type')!='human': # where no picture shows the piece, the paint beside it runs on: no plain patch with a torn edge
            w4=np.zeros(len(v));c4=np.zeros((len(v),3))
            for j,vw in enumerate(('front','side','back')):
                if vw not in out: continue
                a_=s.sample(s.key(st,vw,mk,q['item'])[1],*out[vw][1].T)*W[:,j]**4;w4+=a_;c4+=tolin(s.sample(s.key(st,vw,mk,q['item'])[2],*out[vw][1].T))*(out[vw][2] if len(out[vw])>2 else 1.)*a_[:,None]
            on_=w4>.35;j=np.flatnonzero(~on_)
            if on_.sum()>60 and len(j):
                i=np.flatnonzero(on_);i=i[np.random.default_rng(1).permutation(len(i))[:2500]];P_=c4/np.maximum(w4,1e-6)[:,None];sg=2*(.05*s.js.get('scale',2.)/2)**2;F_=P_.copy()
                for a in range(0,len(j),8000): J=j[a:a+8000];p_,q_=v[J].astype(np.float32),v[i].astype(np.float32);d=np.maximum((p_**2).sum(1)[:,None]+(q_**2).sum(1)[None]-2*p_@q_.T,0);w_=np.exp(-(d-d.min(1,keepdims=True))/sg);F_[J]=(w_@P_[i].astype(np.float32))/w_.sum(1,keepdims=True)
                Q_=quads.ravel();nq=quads.shape[1];n_=np.maximum(np.bincount(Q_,minlength=len(v)),1)
                for _ in range(12):
                    m_=F_[quads].mean(1)
                    for k in range(3): F_[j,k]=(np.bincount(Q_,np.repeat(m_[:,k],nq),minlength=len(v))/n_)[j]
                L_=C[:,:3]@np.float32([.3,.6,.1]);r_=np.clip(L_/max(float(np.median(L_)),1e-4),.8,1.15);C[j,:3]=(F_*r_[:,None])[j];filled=True
        if small: W[:]=0;return out,W,mk
        g=gw>.2;K=s.sum.setdefault(mk,[np.zeros(3),np.zeros(3),0.]) # colour is matched for the whole material, not piece by piece
        if g.sum()>60 and (~g).any() and not filled: # where no picture shows the piece, its own colour takes on the tone of the paint nearby
            i=np.where(g)[0];i=i[np.random.default_rng(1).permutation(len(i))[:500]];ra=np.log((got[i]/gw[i][:,None]+.004)/(C[i][:,:3]+.004));me=np.median(ra,0);ra=np.clip(ra,me-.5,me+.5);j=np.where(~g|(gw<.9))[0];sg=2*(.05*s.js.get('scale',2.)/2)**2
            for a in range(0,len(j),20000): J=j[a:a+20000];d=((v[J][:,None]-v[i][None])**2).sum(2);w_=np.exp(-(d-d.min(1,keepdims=True))/sg);C[J,:3]*=np.exp((w_@ra)/w_.sum(1,keepdims=True)).astype(np.float32)
            np.clip(C[:,:3],0,4,out=C[:,:3])
        if g.sum()>20: K[0]+=(got[g]/gw[g][:,None]).sum(0);K[1]+=C[g][:,:3].sum(0);K[2]+=g.sum()
        k=None if g.sum()>60 else mk
        return out,W,k
    def owner(s,U,v,n,W,big):
        """every part of a face (nose, ear, tusk) is painted by one picture. Another one only fills in what that picture cannot see: else both paint a whole nose, side by side"""
        q=U.q;R=[]
        if not s.p.d.rstrip('/').endswith('_head'): return W,R,W
        J=dict(front=0,side=1,back=2);look=np.stack([-n[:,1],np.abs(n[:,0]),n[:,1]],1);W0=W;W=W.copy()
        if getattr(U,'bare',None) is not None: R=[('nose' if 'nose' in q['item'] else 'what stands out of '+q['item'].split(',')[0],U.bare(v)>.006,0)]
        elif any(c.get('type')=='hull' for c in q['shapes']) and ',' not in q['item']: R=[(q['item'],np.ones(len(v),bool),J[max(big,key=lambda k:big[k])])]
        if q['shapes'][0].get('type')=='human': # eyes, nose and mouth are the front picture's
            import human as HM
            if s.p.d in HM.INFO:
                f=HM.INFO[s.p.d];pd=f['pd'];x0,x1,z0,z1=f['nose'];ss=lambda t:(lambda t:t*t*(3-2*t))(np.clip(t,0,1));far=1-ss((v[:,1]-min(f['want'])-.5*pd)/(.35*pd))
                e=np.maximum(np.maximum(x0-v[:,0],v[:,0]-x1),np.maximum(z0-.7*pd-v[:,2],v[:,2]-z1-.3*pd));r=(1-ss((e+.02*pd)/(.22*pd)))*far # 1 in the middle, 0 a little way off: no line round it
                for c,_ in f['eyes']:
                    o_=np.where((v[:,0]-c[0])*np.sign(c[0]-(x0+x1)/2)>0,.62,.42);d=np.sqrt(((v[:,0]-c[0])/(o_*pd))**2+((v[:,2]-c[2])/(np.where(v[:,2]<c[2],.40,.24)*pd))**2); # outwards and below further: the bag under the eye and the crow's feet of the side picture lie elsewhere, two of each look like a dimple
                    r=np.maximum(r,1-ss((d-.65)/.6))
                W[:,0]=np.maximum(W[:,0],.05*r) # creases beside the nostrils and under the lids: hardly seen from the front, but no other picture knows them better
                for k in(1,2): W[:,k]*=1-r
                R=[('nose',(r>.6)&(v[:,2]<z1),0)]
                return W,R,W
        if s.js.get('one_owner',True):
            for _,r,j in R:
                sees=r&(W[:,j]>.05);f=np.clip((.32-look[:,j])/.2,0,1)
                for k in range(3):
                    if k!=j: W[sees,k]*=f[sees]
        return W,R,W0
    def within(s,U,vw,X,g,rim=.005):
        """a nose that melts into the face: its paint is taken from a little inside its outline, never from the line where the picture shows what lies behind it"""
        import pmap as PT
        o=np.zeros_like(X)
        for c in U.q['shapes']:
            if c.get('type')!='hull' or not c.get('of') or vw=='back': continue
            try: f=PT.field(s.p,dict(part=c['of'] if vw=='front' else c['side'],mend=.01))
            except ValueError: continue
            h=.003;Y=X
            if vw=='front': s.hid=np.maximum(getattr(s,'hid',0),(lambda d:np.maximum(np.clip((.004-d)/.008,0,1)*np.clip((np.abs(s.nx)-.15)/.2,0,1),S.A(np.clip(1-d/.04,0,1))**2*np.clip((np.abs(s.nx)-.3)/.3,0,1)))(f(X[:,0],X[:,1]))*(1-g))
            if vw=='front' and c.get('soft',.8)>=1: s.back=np.maximum(getattr(s,'back',0),np.clip((.024-f(X[:,0],X[:,1]))/.032,0,1)*(1-g)) # behind a ball of a nose: no picture shows it well
            for _ in range(2): d=f(Y[:,0],Y[:,1]);G=np.stack([f(Y[:,0]+h,Y[:,1])-f(Y[:,0]-h,Y[:,1]),f(Y[:,0],Y[:,1]+h)-f(Y[:,0],Y[:,1]-h)],1)/(2*h);G/=np.maximum(np.linalg.norm(G,axis=1),.3)[:,None];Y=Y-G*np.clip(d+rim,0,.03)[:,None]
            o+=(Y-X)*g[:,None]
        return o
    def stamps(s,q,st,mk,out,W,cover,say):
        """printed stars, dots, letters: every one is painted whole by ONE picture. Two pictures that show it at slightly different places would print it twice"""
        import pmap as PT
        J=dict(front=0,side=1,back=2);T=[t for t in PT.table(os.path.basename(s.p.d.rstrip('/'))) if t[0]==1];ids=[i for i,t in enumerate(T,1) if t[1] in q['printed']];taken=np.zeros(len(W),bool);W=W.copy();free=W.copy()
        for vw in('front','side','back'):
            p=f'{s.p.d}/map/{vw}1.npy'
            if vw not in out or not os.path.exists(p): continue
            im,a,co=s.key(st,vw,mk,q['item']);h,w=a.shape[:2];L=np.load(p);M=np.isin(L,ids);M=M[((np.arange(h)[::-1]+.5)*L.shape[0]/h).astype(int)][:,((np.arange(w)+.5)*L.shape[1]/w).astype(int)];r=max(2,int(.007*h/2))
            for _ in range(r): M=M|np.roll(M,1,0)|np.roll(M,-1,0)|np.roll(M,1,1)|np.roll(M,-1,1)
            uv=out[vw][1];x,y=np.clip((uv[:,0]*w).astype(int),0,w-1),np.clip((uv[:,1]*h).astype(int),0,h-1);ide=np.zeros((h,w),np.int32);R=[z for z in PT.runs(M)];big_=0
            if not s.p.d.rstrip('/').endswith('_head'): # ruffles, stripes and borders that run over a large part of it are no stamps: they stay in every picture
                wide=lambda z:max(z[-1][0]-z[0][0],max(q_[2] for q_ in z)-min(q_[1] for q_ in z))>.18*h;big_=len(R);R=[z for z in R if not wide(z)];big_-=len(R)
            for k,z in enumerate(R,1):
                for y_,b_,c_ in z: ide[y_,b_:c_]=k
            on=ide[y,x];on[(uv<0).any(1)|(uv>=1).any(1)]=0;gone=np.zeros(len(R)+1,bool);lead=free.argmax(1)==J[vw];j=J[vw];see=free[:,j]>0
            for k in range(1,len(R)+1):
                m=on==k
                if m.sum()<8: continue
                n_=m&see&(free.max(1)>0);led=(n_&lead&~taken).sum()/max(n_.sum(),1)
                if led>=.5: g=n_&~taken;W[g]=0;W[g,j]=1.;taken|=g
                else: gone[k]=True
            if gone.any(): # not printed here: the plain cloth round it closes the place
                B=gone[ide]&(a>.05);c=co.copy();c_,_=heal(c,(a*~B).astype(np.float32));c[B]=c_[B];s.al[st,vw,mk,q['item']]=(im,a,c);im.pixels.foreach_set(np.dstack([c,a]).astype(np.float32).ravel());im.update();im.pack()
            say(f'  printed on {q["item"]}: {len(R)-int(gone.sum())} of {len(R)} from the {vw} picture'+(f', {big_} large ones stay in every picture' if big_ else ''))
        return W
    def detail(s,st,vw,mk,it):
        """0..1 for every dot of a picture: is something drawn here (a nostril, a line, a rim), or only a calm surface"""
        k=('D',st,vw,mk,it)
        if k not in s.al:
            c=s.key(st,vw,mk,it)[2];g=(c@np.float32([.3,.59,.11])).astype(np.float32);b=s.p.I['sets'][st][vw];px=g.shape[0]/abs(b[3]-b[2])
            def box(a,r):
                for ax in(0,1): q=np.cumsum(np.pad(a,[(r+1,r) if x==ax else (0,0) for x in(0,1)],mode='edge'),ax,dtype=np.float64);n_=a.shape[ax];a=((np.take(q,np.arange(2*r+1,2*r+1+n_),ax)-np.take(q,np.arange(n_),ax))/(2*r+1)).astype(np.float32)
                return a
            e=box(np.abs(box(g,max(1,int(.004*px)))-box(g,int(.03*px))),int(.014*px));s.al[k]=np.clip((e-.018)/.03,0,1)
        return s.al[k]
    def meet(s,X,out,n,W0,zone,quads,detail):
        """how much each picture paints at every place. Where something is drawn one picture leads and the change is sharp; on calm skin the two run into each other over a wide band, so that no line shows"""
        J=dict(front=0,side=1,back=2);one=lambda Q:Q/np.maximum(Q.sum(1,keepdims=True),1e-30);hard=one((X/np.maximum(X.max(1,keepdims=True),1e-9))**24)
        if quads is None: return hard
        look=np.stack([-n[:,1],np.abs(n[:,0]),n[:,1]],1);soft=one(np.minimum(W0,1.)*np.clip((look-.10)/.75,0,1)**1.6+1e-9*hard);busy=np.zeros(len(X),np.float32)
        for vw in out: busy=np.maximum(busy,np.where(soft[:,J[vw]]>.03,s.sample(detail(vw),*out[vw][1].T),0))
        def calm(a,k,top=False):
            c=np.maximum(np.bincount(quads.ravel(),minlength=len(a)),1)
            for _ in range(k):
                m=a[quads].max(1) if top else a[quads].mean(1);b=np.bincount(quads.ravel(),np.repeat(m,quads.shape[1]),minlength=len(a))/c;a=np.maximum(a,b) if top else b
            return a
        busy=np.clip(calm(calm(busy,3,True),10),0,1)[:,None];W=hard*busy+soft*(1-busy)
        return one(np.stack([calm(W[:,j],4) for j in range(3)],1)*(X.max(1,keepdims=True)>0)+1e-12*hard).astype(np.float32) if zone is None or 'front' not in out else (lambda W,z:W*(1-z)+np.float32([1,0,0])*z)(one(np.stack([calm(W[:,j],4) for j in range(3)],1)*(X.max(1,keepdims=True)>0)+1e-12*hard).astype(np.float32),zone[0][:,None])
    def doubled(s,U,own,W,H,out,mk,say,st):
        """tells of parts that two pictures paint side by side although they do not show the same thing there: a nose with four nostrils"""
        J=dict(front=0,side=1,back=2)
        for name,r,j in own[1]:
            a=[k for k in out if J[k]==j]
            for b in out:
                if not a or b==a[0] or r.sum()<150: continue
                k=J[b];led=float((r&(W[:,k]>W[:,j])&(H[:,j]>.12)).sum()/max(1,(r&(W.max(1)>.1)).sum()));m=r&(H[:,j]>.12)&(H[:,k]>.12)
                if m.sum()<100: continue
                L=[np.sqrt(np.clip(s.sample(s.key(st,x,mk,U.q['item'])[2],*out[x][1][m].T),0,1))@np.float32([.3,.6,.1]) for x in(a[0],b)];sd=min(float(x.std()) for x in L);c=float(np.corrcoef(*L)[0,1]) if sd>1e-4 else 1.
                s.told=getattr(s,'told',[])+[(U.name,name,a[0],b,round(led,3),round(c,2),round(sd,3))]
                if led>.33 and c<.8 and sd>.03: say(f'  DOUBLE: {U.name}: {name} is painted twice, by the {a[0]} and by the {b} picture, and they do not meet ({led*100:.0f}% of it, likeness {c:.2f})')
    def even(s,out,W,v,smp):
        """where the paint of two pictures meets, both go half way to each other's tone, and back to their own a little further on: no seam"""
        sc=s.js.get('scale',2.)/2*(2.5 if s.p.d.rstrip('/').endswith('_head') else 1.);J=dict(front=0,side=1,back=2);S={vw:smp(vw) for vw in out};G={vw:np.zeros((len(v),3),np.float32) for vw in out};rg=np.random.default_rng(2)
        for a,b in(('front','side'),('side','back'),('front','back')):
            if a not in out or b not in out: continue
            wa,wb=W[:,J[a]],W[:,J[b]];k=np.flatnonzero((wa>.08)&(wb>.08)&(S[a][0]>.6)&(S[b][0]>.6))
            if len(k)<40: continue
            k=rg.permutation(k)[:900];ga,gb=[out[x][2] if len(out[x])>2 else np.ones(3) for x in(a,b)];r=np.log((S[a][1][k]*ga+.004)/(S[b][1][k]*gb+.004));md=np.median(r,0);r=np.clip(np.clip(r,md-.3,md+.3),-.7,.7) # a line that only one of them shows here says nothing about the tone
            for x,sg in((a,-.5),(b,.5)):
                j=np.flatnonzero(W[:,J[x]]>.01)
                c_=v[k].mean(0);vk=(v[k]-c_).astype(np.float32);n2=(vk**2).sum(1);r32=r.astype(np.float32);near_=G[x]
                def bite(i):
                    Q=j[i:i+20000];q_=(v[Q]-c_).astype(np.float32);d=np.maximum((q_**2).sum(1)[:,None]+n2[None]-2*q_@vk.T,0);m=d.min(1,keepdims=True);w=np.exp(-(d-m)/np.float32(2*(.035*sc)**2));near_[Q]+=(sg*(w@r32)/w.sum(1,keepdims=True)*np.exp(-m/(.10*sc)**2)).astype(np.float32)
                list(__import__('sdf').POOL.map(bite,range(0,len(j),20000)))
        for vw in out: g=np.asarray(out[vw][2] if len(out[vw])>2 else np.ones(3));out[vw]=(out[vw][0],out[vw][1],(g[None]*np.exp(G[vw])).astype(np.float32))
    def tint(s,mk):
        if mk is None: return np.ones(3) # toned on the spot already
        K=s.sum.get(mk);return np.clip(K[0]/np.maximum(K[1],1e-3),.4,2.2) if K and K[2]>200 else np.ones(3)
def dress(o,mt,R,st,k):
    """gives one piece its own copy of the material, with the pictures in it"""
    out,W,_=R;me=o.data;M=mt.copy();me.materials[0]=M;N=M.node_tree.nodes;L=M.node_tree.links;B=next(n for n in N if n.type=='BSDF_PRINCIPLED');B.inputs['Specular IOR Level'].default_value*=1. if B.inputs['Metallic'].default_value>.3 else .6
    for x in N:
        if x.type=='MIX_SHADER' and any(l.from_node.type=='EMISSION' for l in x.inputs[2].links): x.inputs[0].default_value=max(x.inputs[0].default_value,.68)
    src=B.inputs['Base Color'].links[0].from_socket;tg=[l.to_socket for l in src.links if l.to_node.type in('BSDF_PRINCIPLED','EMISSION')]
    a=me.attributes.new('Pw','FLOAT_VECTOR','POINT');a.data.foreach_set('vector',W.ravel());pw=N.new('ShaderNodeAttribute');pw.attribute_name='Pw';sp=N.new('ShaderNodeSeparateXYZ');L.new(pw.outputs['Vector'],sp.inputs[0]);sumc=sumw=None
    def mth(op,*x):
        n=N.new('ShaderNodeMath');n.operation=op
        for i,v in enumerate(x): (L.new(v,n.inputs[i]) if hasattr(v,'node') else setattr(n.inputs[i],'default_value',v))
        return n.outputs[0]
    def vm(op,a,b,sc=None):
        n=N.new('ShaderNodeVectorMath');n.operation=op;L.new(a,n.inputs[0])
        if op=='SCALE': L.new(b,n.inputs[3])
        else: L.new(b,n.inputs[1])
        return n.outputs[0]
    def tone(c,g,vw):
        if not g: return c
        n=N.new('ShaderNodeVectorMath');n.operation='MULTIPLY';L.new(c,n.inputs[0])
        if np.ndim(g[0])==2: q=me.attributes.new('G'+vw,'FLOAT_VECTOR','POINT');q.data.foreach_set('vector',np.asarray(g[0],np.float32).ravel());at=N.new('ShaderNodeAttribute');at.attribute_name='G'+vw;L.new(at.outputs['Vector'],n.inputs[1])
        else: n.inputs[1].default_value=[float(x) for x in g[0]]
        return n.outputs[0]
    for j,vw in enumerate(('front','side','back')):
        if vw not in out or W[:,j].max()<.02: continue
        im,uv,*gn=out[vw];q=me.attributes.new('P'+vw,'FLOAT2','POINT');q.data.foreach_set('vector',uv.ravel());at=N.new('ShaderNodeAttribute');at.attribute_name='P'+vw;t=N.new('ShaderNodeTexImage');t.image=im;t.extension='EXTEND';L.new(at.outputs['Vector'],t.inputs[0]);w=mth('MULTIPLY',mth('POWER',sp.outputs[j],4.),t.outputs['Alpha']);c=vm('SCALE',tone(t.outputs['Color'],gn,vw),w);sumc=c if sumc is None else vm('ADD',sumc,c);sumw=w if sumw is None else mth('ADD',sumw,w)
    kc=N.new('ShaderNodeVectorMath');kc.operation='MULTIPLY';L.new(src,kc.inputs[0]);kc.inputs[1].default_value=[float(x) for x in k];fin=kc.outputs[0]
    if sumc is not None:
        c=vm('SCALE',sumc,mth('DIVIDE',1.,mth('MAXIMUM',sumw,1e-5)));at=N.new('ShaderNodeAttribute');at.attribute_name='Col';c=vm('SCALE',c,mth('ADD',1-.85*DEPTH,mth('MULTIPLY',at.outputs['Alpha'],.85*DEPTH)));mx=N.new('ShaderNodeMix');mx.data_type='RGBA';mx.clamp_result=False;f=mth('MULTIPLY',mth('MINIMUM',mth('MULTIPLY',sumw,5.),1.),st);L.new(f,mx.inputs[0]);L.new(fin,mx.inputs[6]);L.new(c,mx.inputs[7]);fin=mx.outputs[2]
    for t in tg: L.new(fin,t)
