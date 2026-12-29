"""parts maps: pictures where every item has one flat colour. They tell the exact outline of every item in every view.
work/NAME/parts.txt, one item a line:   name | like | kind | what it is     (--- starts a second map, 22 items each)"""
import numpy as np, os, json, subprocess, sys
import pics as P
PAL=[('red','#FF0000'),('yellow','#FFFF00'),('blue','#0000FF'),('cyan','#00FFFF'),('magenta','#FF00FF'),('green','#00C000'),('orange','#FF8000'),('purple','#6000A0'),('brown','#804000'),('pink','#FFB0C0'),('grey','#808080'),('black','#000000'),('lime','#80FF00'),('teal','#008080'),('dark green','#004020'),('sky blue','#80B0FF'),('navy blue','#000070'),('salmon','#FF7070'),('olive','#808000'),('violet','#B070FF'),('dark red','#800000'),('mint','#90FFC0')]
VIEWS=('front','side','back');PIX=1400 # rows of a label picture
def table(n):
    """[(map number, name, like, kind, words, colour name, hex)]"""
    p=f'{P.HERE}/work/{n}/parts.txt';o=[];k=1;i=0
    if not os.path.exists(p): raise ValueError(f'write work/{n}/parts.txt first')
    for l in open(p):
        l=l.strip()
        if not l or l[0]=='#': continue
        if l.startswith('---'): k+=1;i=0;continue
        if l.startswith(('drop ','fix ')) or l.split()[0]=='inked': continue
        w=[x.strip() for x in l.split('|')]
        if len(w)!=4: raise ValueError(f'this line of parts.txt needs 4 fields with | between them: {l}')
        if w[2].split()[:1]==['cutout']: w[2]='round cut'+w[2][6:] # a cookie, a paper shape: a body with a flat front
        if w[2].split()[:1]==['board']: w[2]='solid board'+w[2][5:] # a shield, a blade: stiff and thin
        w_=w[2].split()
        if w_[:2]==['human','hand']: w[2]='hand human'+w[2][10:] # five real fingers, posed
        if w_[:1]==['bell']: w[2]='round bell'+w[2][4:] # cloth that ends open: treated like a body until it is built
        if w_[:1]==['trim']: # a band along an edge: it lies on things like any layer
            if 'on' not in w_: raise ValueError(f'"{w[0]}": write what the trim runs along, e.g.  trim .012 on robe')
            w[2]='raised trim '+w[2][4:].strip()
        if w[2].split()[:1]==['strands']: w[2]='mass strands'+w[2][7:] # hair whose outline ends in locks
        if w[2].startswith('grown '): w[2]=w[2][6:]+' grown' # one with the piece it is on, without an edge
        if i>=len(PAL): raise ValueError('more than 22 items in one map: put a line --- between them')
        if any(q[1]==w[0] for q in o): raise ValueError(f'two items are called "{w[0]}"')
        o.append((k,*w,*PAL[i]));i+=1
    return coloured(n,o)
def coloured(n,o):
    """a map that is drawn keeps its colours: an item is known again by its words, wherever it stands in the list now"""
    out=[]
    for k in sorted({q[0] for q in o}):
        old={}
        try:
            for l in open(f'{P.HERE}/work/{n}/map/front{k}.drawn'):
                m=__import__('re').match(r'- (.*): (.+) (#[0-9A-F]{6})$',l.strip())
                if m: old[m[1]]=(m[2],m[3])
        except OSError: pass
        L=[q for q in o if q[0]==k];used={old[q[4]][1] for q in L if q[4] in old};free=[c for c in PAL if c[1] not in used]
        if old or not os.path.exists(f'{P.HERE}/work/{n}/map/front{k}.png'): said=' '.join(q[4] for q in L).lower().split();free.sort(key=lambda c:any(c[0].split()[-1]==w.strip('.,;:()') for w in said)) # a yellow lid painted in with 'yellow' for something else gets mixed up: colours named in the list come last
        free=iter(free)
        out+=[(*q[:5],*(old[q[4]] if q[4] in old else next(free))) for q in L]
    return out
def inked(n):
    """a line `inked .012` in parts.txt (or in that of its head): everything is drawn with a thick outline. How wide, or 0"""
    for m,f_ in((n,1.),(n+'_head',.42),(n.replace('_head',''),1/.42)):
        p=f'{P.HERE}/work/{m}/parts.txt'
        for l in open(p) if os.path.exists(p) else []:
            w=l.split()
            if w[:1]==['inked']: return round(f_*(float(w[1]) if len(w)>1 else .012),4)
    return 0
def dropped(n): return [x for l in open(f'{P.HERE}/work/{n}/parts.txt') if l.startswith('drop ') for x in l.split()[1:]]
def fixes(n):
    """fix VIEW ACROSS UP ITEM: the spot of colour at this place belongs to that item"""
    o=[]
    for l in open(f'{P.HERE}/work/{n}/parts.txt'):
        if l.startswith('fix '):
            w=l.split()
            try: o.append((w[1],float(w[2]),float(w[3]),w[4]))
            except (IndexError,ValueError): raise ValueError(f'write it like this: fix back 0 1.14 straps   (view, across, up, item), not: {l.strip()}')
            if w[1] not in VIEWS: raise ValueError(f'"fix": the view must be front, side or back, not {w[1]}')
    return o
def prompt(n,k):
    L=[q for q in table(n) if q[0]==k];s='\n'.join(f'- {w}: {c} {h}' for _,a,b,kd,w,c,h in L)
    return f"""Turn picture 1 into a flat colour-by-number parts map of the same picture. Same size, same framing, same position: every edge stays at exactly the same place, as if you filled the areas of picture 1 with a paint bucket. No shading, no texture, no outlines, no gradients, no text: every area is one single flat colour with hard edges. Use only these colours, one for each kind of item:
{s}
{'- everything else on the figure: light grey #D8D8D8' if k>1 else ''}
- background: white #FFFFFF
Small things such as rivets, buttons and buckles keep their exact place and shape. An item that is not visible in this view is left out: never add anything.
"""
def ends(r,a0,a1,W):
    """where the upper and the lower end of a part are, and how wide it is in between"""
    y=np.array([q[0] for q in r]);a=np.array([q[1] for q in r]);b=np.array([q[2] for q in r]);t=(y-y.min())/max(1,np.ptp(y));g=lambda k:round(float(a0+(a1-a0)*((a[k]+b[k])/2*(b[k]-a[k])).sum()/(b[k]-a[k]).sum()/W),4)
    m=(t>.35)&(t<.62);m=m if m.any() else t>=0;w=[b[m&(y==q)].max()-a[m&(y==q)].min() for q in np.unique(y[m])];return dict(top=g(t<=.08),low=g(t>=.9),wide=round(float(abs(a1-a0)*np.median(w)/W),4))
def runs(M):
    """connected areas of a yes/no picture: [(row, from, to)] for each"""
    par=[];R=[];last=[]
    def find(a):
        while par[a]!=a: par[a]=par[par[a]];a=par[a]
        return a
    for y in range(M.shape[0]):
        d=np.flatnonzero(np.diff(np.r_[0,M[y].astype(np.int8),0]));cur=[]
        for a,b in zip(d[::2],d[1::2]):
            i=len(R);R.append((y,a,b));par.append(i)
            for j in last:
                if R[j][1]<=b and R[j][2]>=a: par[find(j)]=find(i)
            cur.append(i)
        last=cur
    o={}
    for i,r in enumerate(R): o.setdefault(find(i),[]).append(r)
    return list(o.values())
def nearest_label(L,todo,steps):
    """fill the open dots from their neighbours"""
    for _ in range(steps):
        t=todo&(L==0)
        if not t.any(): break
        N=L.copy()
        for ax,s in((0,1),(0,-1),(1,1),(1,-1)):
            q=np.roll(L,s,ax);k=t&(N==0)&(q>0);N[k]=q[k]
        L=N
    return L
def centre(n,I,O,t):
    """the middle of the BODY is the middle of the figure, not the middle of the picture: a sword on one side and a shield on the other are not equally wide"""
    if n.endswith('_head'): return False
    T=[q for q in table(n) if q[0]==1];S=I.I['sets']['dressed'];sh={}
    for v in('front','back'):
        if v not in S: continue
        o=[]
        for q in T:
            w=q[3].split();a=[p for p in O['parts'].values() if p['item']==q[1] and p['view']==v]
            if not a: continue
            big=max(p['area'] for p in a);a=[p for p in a if p['area']>.3*big]
            if w[0]=='legs' or w[:2]==['away','round'] or w[0]=='round' and len(a)==1: u0,u1=min(p['u'][0] for p in a),max(p['u'][1] for p in a);o.append(((u0+u1)/2,3. if w[0]!='round' else (u1-u0)*3))
        o.sort()
        if len(o)<2: continue
        c=max((x for x,_ in o),key=lambda x:sum(w for y,w in o if abs(y-x)<.025));k=[(y,w) for y,w in o if abs(y-c)<.025]
        if sum(w for _,w in k)<.6*sum(w for _,w in o) or len(k)<2: continue
        sh[v]=sum(y*w for y,w in k)/sum(w for _,w in k)
    if 'front' not in sh or abs(sh['front'])<.02: return False
    p=f'{I.d}/figure-pictures.json';J=json.load(open(p))
    for v in('front','back'):
        if v in S:
            for B in(J['sets']['dressed'],S): B[v]=[B[v][0]-sh.get(v,sh['front']),B[v][1]-sh.get(v,sh['front']),*B[v][2:]]
    json.dump(J,open(p,'w'),indent=1);t.append(f"the body stood {sh['front']:+.3f} beside the middle: moved, all numbers across are new (REDO of make.py and of ./kit seat, if they were there)");return True
def level(n,O):
    """the side and back pictures often stand a little higher or lower than the front picture, more at one height than at another. Says how each must be stretched up and down so that the same items stand at the same heights"""
    K=np.linspace(0,2,13);o={}
    for v in('side','back'):
        a=[]
        for it in O['items']:
            f=[p for p in O['parts'].values() if p['item']==it and p['view']=='front'];s=[p for p in O['parts'].values() if p['item']==it and p['view']==v]
            if not f or not s: continue
            alone=n.endswith('_head') and len(s)==1 and len(f) in(1,2) # there is only one of it: surely the same thing, also when it stands clearly higher or lower
            for q in f:
                for r in s:
                    ov=min(q['z'][1],r['z'][1])-max(q['z'][0],r['z'][0]);un=max(q['z'][1],r['z'][1])-min(q['z'][0],r['z'][0])
                    hq,hr=q['z'][1]-q['z'][0],r['z'][1]-r['z'][0]
                    if min(hq,hr)>.045 and max(hq,hr)/min(hq,hr)<(1.35 if alone else 1.2) and ov/un>(-.3 if alone else .3): a+=[(r['z'][i],q['z'][i]-r['z'][i],min(q['area'],r['area'])**.5) for i in(0,1)]
        if len(a)<6: continue
        a=np.array(a);B=np.stack([np.interp(a[:,0],K,np.eye(13)[i]) for i in range(13)],1);D=np.diff(np.eye(13),2,axis=0);w=a[:,2]/a[:,2].mean();u=w.copy();g=np.zeros(13);e0=np.zeros((2,13));e0[0,0]=e0[1,-1]=1
        for _ in range(30): g=np.linalg.solve(B.T@(B*u[:,None])+D.T@D*len(a)*.05+e0.T@e0*len(a)*2,B.T@(u*a[:,1]));u=w/np.maximum(np.abs(B@g-a[:,1]),.004)*.004
        o[v]=[round(float(q),4) for q in g]
    return o
def stretch(im,g):
    """rows moved: height z goes to z+g(z)"""
    h=im.shape[0];K=np.linspace(0,2,13);z=np.linspace(0,2,400);to=np.maximum.accumulate(z+np.interp(z,K,g));t=2-(np.arange(h)+.5)*2/h;src=np.interp(t,to,z);r=np.clip((2-src)/2*h-.5,0,h-1.001);i=r.astype(int);f=(r-i).astype(np.float32)
    if im.ndim==2: return im[np.round(r).astype(int)]
    f=f[:,None,None];return im[i]*(1-f)+im[i+1]*f
def read(n,say=print):
    """twice: the first time finds out how the pictures stand to each other"""
    d=f'{P.HERE}/work/{n}';I=P.Pics(n)
    for v in('side','back'): # always start from the untouched picture
        if v in I.I['sets']['dressed']:
            q=f'{d}/dressed/{v}.png';u=f'{d}/dressed/{v}-as-drawn.png'
            if not os.path.exists(u): P.save(u,P.load(q))
            I.c['dressed',v]=P.load(u)
    O,t=read1(n,I);t0=[];mr=misread(O,t0);keep=[]
    for a,b in mr: # a speck must really lie inside the other item
        q=O['parts'][a];Lb=np.load(f"{d}/map/{q['view']}{q['map']}.npy");R_=next(r for r in runs(Lb==q['label']) if any(y==q['seed'][0] and x0<=q['seed'][1]<x1 for y,x0,x1 in r));to=next((p['label'] for p in O['parts'].values() if p['item']==b and p['map']==q['map']),None)
        ot={O['parts'][e]['label'] for e,_ in mr};nb=[Lb[y,x] for y,x0,x1 in R_ for x in(max(x0-5,0),min(x1+4,Lb.shape[1]-1))]
        if q['view']=='back' and q['area']>2e4 or np.mean([v==to or v in ot for v in nb])>.6: keep.append((a,b))
    mr=keep;t+=[l for l in t0 if any(l.startswith(a+' ') for a,_ in mr)]
    if mr:
        at=[]
        for a,b in mr: # a place that surely lies in this spot: the middle of its longest row
            q=O['parts'][a];Lb=np.load(f"{d}/map/{q['view']}{q['map']}.npy");bx=I.box('dressed',q['view']);R_=next(r for r in runs(Lb==q['label']) if any(y==q['seed'][0] and x0<=q['seed'][1]<x1 for y,x0,x1 in r));y,x0,x1=max(r_ for r_ in R_ if r_[2]-r_[1]==max(e[2]-e[1] for e in R_));at.append((q['view'],bx[0]+(bx[1]-bx[0])*((x0+x1)//2+.5)/Lb.shape[1],bx[3]-(bx[3]-bx[2])*(y+.5)/Lb.shape[0],b))
        O,t2=read1(n,I,None,at);t+=t2
    else: at=[]
    if centre(n,I,O,t): O,t2=read1(n,I,None,at) if at else read1(n,I)
    g=level(n,O)
    if 1:
        for v,k in g.items(): I.c['dressed',v]=stretch(I.c['dressed',v],k);P.save(f'{d}/dressed/{v}.png',I.c['dressed',v])
        O,_=read1(n,I,g,[(v,u,z+(float(np.interp(z,np.linspace(0,2,13),g[v])) if v in g else 0),b) for v,u,z,b in at]);peel(n,I,O);t.append('heights levelled to the front picture: '+', '.join(f'{v} up to {max(map(abs,k)):.3f}' for v,k in g.items()))
        O['level']=g
        if n.endswith('_head'):
            for it in O['items']:
                f=[p for p in O['parts'].values() if p['item']==it and p['view']=='front'];s_=[p for p in O['parts'].values() if p['item']==it and p['view']=='side']
                if len(f) in(1,2) and len(s_)==1 and it not in('face','neck','hair') and max(abs(f[0]['z'][i]-s_[0]['z'][i]) for i in(0,1))>.16 and abs(f[0]['mid'][1]-s_[0]['mid'][1])>.15: t.append(f"WRONG: {it} stands {s_[0]['mid'][1]-f[0]['mid'][1]:+.2f} higher in the side picture than in the front picture: the head is tilted there. REDO=side ./headsheet (as before), then REDO=side ./map {n}")
        P.grids(n,['dressed'])
    json.dump(O,open(f'{d}/parts.json','w'),indent=1);draw(n,I,O,sorted({q[0] for q in table(n)}));return O,t
def snap(L,img,A,R=4,rounds=3,rest=0):
    """the borders between items move onto the colour edges of the picture: every dot near a border votes with the dots round it that have its colour"""
    import pictures_on as PO
    X=(PO.lab(img.reshape(-1,3))*np.array([.8,1.5,1.5])).reshape(img.shape).astype(np.float32);n=int(L.max())+1;L=L.astype(np.int64);G=[]
    for i in range(n): # what colours each item has as a whole: the middle of its areas counts, its rim is not sure yet
        q=L==i;c_=q&np.roll(q,2,0)&np.roll(q,-2,0)&np.roll(q,2,1)&np.roll(q,-2,1);c_=c_ if c_.sum()>200 else q;z=X[c_] if i and c_.any() else np.full((1,3),9.,np.float32);m=np.median(z,0);G.append((m,np.clip(np.median(np.abs(z-m),0)*1.48,.03,.12)))
    for _ in range(rounds):
        e=np.zeros(L.shape,bool)
        for ax in(0,1): d=L!=np.roll(L,1,ax);e|=d|np.roll(d,-1,ax)
        for _ in range(R-1): e=e|np.roll(e,1,0)|np.roll(e,-1,0)|np.roll(e,1,1)|np.roll(e,-1,1)
        e&=A;e[:R]=e[-R:]=0;e[:,:R]=e[:,-R:]=0;y,x=np.nonzero(e)
        if not len(y): break
        V=np.zeros((len(y),n),np.float32);c=X[y,x];k=np.arange(len(y))
        for dy in range(-R,R+1):
            for dx in range(-R,R+1):
                r=dy*dy+dx*dx
                if r>R*R+1: continue
                V[k,L[y+dy,x+dx]]+=np.exp(-((X[y+dy,x+dx]-c)**2).sum(1)/(2*.05**2)-r/(2*2.6**2))
        for i,(m,sd) in enumerate(G): V[:,i]*=.25 if i and i==rest else np.exp(-np.minimum((((c-m)/sd)**2).sum(1),12)/2.2) if i else 0 # the rest has all colours: it wins only where nothing else fits
        b=V.argmax(1);L=L.copy();L[y,x]=np.where(V.max(1)>1e-6,b,L[y,x])
    return L.astype(np.int16)
RIM={}
def misread(O,tell):
    """the map often gives one item the colour of another in one view: such spots are put right where the other views leave no doubt. Gives [(part, item it belongs to)]"""
    P_=O['parts'];o=[];ov=lambda p,q:(min(p['z'][1],q['z'][1])-max(p['z'][0],q['z'][0]))/max(1e-6,max(p['z'][1],q['z'][1])-min(p['z'][0],q['z'][0]))
    away=lambda it:'away' in O['items'][it]['kind'].split()
    for a,p in P_.items():
        it=p['item'];mine=[q for b,q in P_.items() if q['item']==it and q['view']!=p['view']];top=max(q['area'] for q in P_.values() if q['item']==it)
        if p['view']=='back' and mine and max(ov(p,q) for q in mine)<.45: # far taller than the item is anywhere else, and just as tall as another one that is missing here
            c=[(ov(p,q),q['item']) for q in P_.values() if q['view']=='side' and q['item']!=it and not any(r['item']==q['item'] and r['view']=='back' for r in P_.values())]
            if c and max(c)[0]>.75: o.append((a,max(c)[1]));continue
        if not away(it) and p['area']<.3*top: # a speck far up on a head that is built on its own (a pupil in the colour of the shoes)
            big=[q for q in P_.values() if q['item']==it and q['area']>=.3*top];m=p['mid']
            if big and min(max(q['z'][0]-m[1],m[1]-q['z'][1]) for q in big)>.3:
                c=[(q['area'],q['item']) for q in P_.values() if q['view']==p['view'] and away(q['item']) and q['area']>8*p['area'] and q['u'][0]<m[0]<q['u'][1] and q['z'][0]<m[1]<q['z'][1]]
                if c: o.append((a,min(c)[1]))
    c_={a for a,_ in o} # an item that has other small parts at the same height (rings on a strap) is really there
    o=[(a,b) for a,b in o if P_[a]['view']=='back' and P_[a]['area']>2e4 or not any(q['item']==P_[a]['item'] and e not in c_ and q['z'][0]-.05<P_[a]['mid'][1]<q['z'][1]+.05 for e,q in P_.items())]
    for a,b in o: tell.append(f'{a} looks like {b}: taken as {b}')
    return o
def read1(n,I,lev=None,more=()):
    T=table(n);d=f'{P.HERE}/work/{n}';O=dict(parts={},items={q[1]:dict(like=q[2],kind=q[3],colour=q[6],map=q[0]) for q in T});tell=[]
    maps=sorted({q[0] for q in T});names=[q[1] for q in T]
    for v in VIEWS:
        if v not in I.I['sets']['dressed']: continue
        a=(P.load(f'{d}/dressed/{v}-as-drawn.png') if v!='front' else I.img('dressed',v))[...,3]>.5;h,w=a.shape;H=PIX;W=round(w*H/h);yy=((np.arange(H)+.5)*h/H).astype(int);xx=((np.arange(W)+.5)*w/W).astype(int);A=a[np.ix_(yy,xx)]
        for k in maps:
            p=f'{d}/map/{v}{k}.png'
            if not os.path.exists(p): tell.append(f'map/{v}{k}.png is missing');continue
            m=P.load(p)[...,:3];S=[q for q in T if q[0]==k];C=np.array([[int(q[6][i:i+2],16)/255 for i in(1,3,5)] for q in S]+[[1,1,1]]+([[.847]*3] if k>1 else []))
            D=np.stack([np.abs(m-c).max(2) for c in C],2);j=D.argmin(2);ok=D.min(2)<.22;lab=np.where(ok&(j<len(S)),j+1,0);on=np.abs(m-1).max(2)>.2 if k==1 else np.abs(m-1).max(2)>.1
            y=np.where(on.sum(1)>2)[0];x=np.where(on.sum(0)>2)[0];b=[y[0],y[-1]+1,x[0],x[-1]+1];best=None
            def look(b): r=np.clip(b[0]+(np.arange(H)+.5)*(b[1]-b[0])/H,0,m.shape[0]-1).astype(int);c=np.clip(b[2]+(np.arange(W)+.5)*(b[3]-b[2])/W,0,m.shape[1]-1).astype(int);return np.ix_(r,c)
            def same(b): q=on[look(b)][::3,::3];z=A[::3,::3];return (q&z).sum()/max(1,(q|z).sum())
            best=same(b)
            for st in(6,3,1): # move the four sides until the outlines agree best
                for _ in range(6):
                    b0=list(b)
                    for i in range(4):
                        for s in(-st,st):
                            t=list(b);t[i]+=s;e=same(t)
                            if e>best: best,b=e,t
                    if b==b0: break
            L=lab[look(b)].astype(np.int16)
            if lev and v in lev: L=stretch(L,lev[v])
            # colours mixed at an edge look like a third one: only keep what is there two dots wide
            keep=np.zeros_like(L)
            for i in range(1,len(S)+1):
                q=L==i;e=q&np.roll(q,1,0)&np.roll(q,-1,0)&np.roll(q,1,1)&np.roll(q,-1,1);g=e|np.roll(e,1,0)|np.roll(e,-1,0)|np.roll(e,1,1)|np.roll(e,-1,1);keep[q&g]=i
            A_=I.img('dressed',v)[...,3][np.ix_(yy,xx)]>.5 if lev and v in lev else A;L=np.where(A_,keep,0);L=nearest_label(L,A_,14 if k==1 else 2);r_=next((i for i,q in enumerate(S,1) if q[1]=='rest'),0)
            if r_: L=np.where((L==0)&A_,r_,L).astype(L.dtype) # grey is 'everything else' too
            if v=='front' or lev: L=snap(L,I.img('dressed',v)[np.ix_(yy,xx)][...,:3],A_,rest=r_)
            for v_,u_,z_,it_ in fixes(n)+list(more):
                j_=next((i for i,q in enumerate(S,1) if q[1]==it_),None)
                if v_!=v or j_ is None: continue
                bx=I.box('dressed',v);py=int((bx[3]-z_)/(bx[3]-bx[2])*L.shape[0]);px_=int((u_-bx[0])/(bx[1]-bx[0])*L.shape[1])
                if not(0<=py<L.shape[0] and 0<=px_<L.shape[1]) or L[py,px_]==0: tell.append(f'WRONG: fix {v} {u_} {z_}: there is no item at this place');continue
                if L[py,px_]==j_: continue
                for r in runs(L==L[py,px_]):
                    if any(y_==py and b_<=px_<c_ for y_,b_,c_ in r):
                        for y_,b_,c_ in r: L[y_,b_:c_]=j_
            L=heads(L,S,v,tell);L=strays(inner(L,S),S,v,tell)
            np.save(f'{d}/map/{v}{k}.npy',L.astype(np.uint8))
            tell.append(f'{v} map {k}: outline {best*100:.1f}% the same as the picture'+('' if best>.95 else '   <- too different: draw it again (REDO='+v+' ./map '+n+')'))
            a0,a1,b0,b1=I.box('dressed',v)
            Bg=~I_alpha(I,v,L.shape) if v!='front' else ~A
            for i,q in enumerate(S,1):
                G=[]
                for r in runs(L==i):
                    N=sum(c-b_ for _,b_,c in r)
                    if N<14: continue
                    edge=sum(int(Bg[y_,max(b_-3,0)])+int(Bg[y_,min(c_+2,L.shape[1]-1)]) for y_,b_,c_ in r);RIM[v,i,int(r[0][0]),int(r[0][1])]=round(edge/(2*len(r)),2)
                    y0,y1=r[0][0],max(z[0] for z in r)+1;x0=min(z[1] for z in r);x1=max(z[2] for z in r);U=sorted([a0+(a1-a0)*x0/W,a0+(a1-a0)*x1/W]);Z=[b1-(b1-b0)*y1/H,b1-(b1-b0)*y0/H];G.append((N,U,Z,r))
                if not G: continue
                big=max(g[0] for g in G);G=sorted([g for g in G if g[0]>max(14,big*.004)],key=lambda g:-g[0])
                for c,(N,U,Z,r) in enumerate(G,1): mx=float(sum((b_+c_)/2*(c_-b_) for _,b_,c_ in r)/N);my=float(sum((y_+.5)*(c_-b_) for y_,b_,c_ in r)/N);O['parts'][f'{q[1]}.{v[0]}{c}']=dict(item=q[1],view=v,label=i,map=k,seed=[int(r[0][0]),int(r[0][1])],u=[round(float(t),4) for t in U],z=[round(float(t),4) for t in Z],mid=[round(float(a0+(a1-a0)*mx/W),4),round(float(b1-(b1-b0)*my/H),4)],full=round(N/((r and (max(z[0] for z in r)+1-r[0][0])*(max(z[2] for z in r)-min(z[1] for z in r)))),2),area=int(N),ends=ends(r,a0,a1,W))
    for a in dropped(n):
        for b in [b for b in O['parts'] if b==a or b.startswith(a) and b[len(a):].isdigit() and not a[-1].isdigit()]: O.setdefault('gone',{})[b]=O['parts'].pop(b)
    for v in VIEWS: # how much of its rim borders on the background
        for a,p in O['parts'].items():
            if p['view']!=v or p['map']!=1: continue
            p['rim']=RIM.get((v,p['label'],*p['seed']),0.)
    # what in the side picture belongs to what in the front picture
    for a,p in O['parts'].items():
        if p['view']=='side': continue
        c=[(min(p['z'][1],s['z'][1])-max(p['z'][0],s['z'][0]))/(max(p['z'][1],s['z'][1])-min(p['z'][0],s['z'][0])) for s in O['parts'].values() if s['view']=='side' and s['item']==p['item']];K=[b for b,s in O['parts'].items() if s['view']=='side' and s['item']==p['item']]
        if c and max(c)>.3:
            m=max(c);J=[k for k,e in zip(K,c) if e>m-.12];yb=lambda k:sum(O['parts'][k]['u'])/2;j=min(J,key=yb) if p['view']=='front' else max(J,key=yb);p['side']=j;p['y']=O['parts'][j]['u'];p['match']=round(m,2)
    for it,e in O['items'].items():
        w=e['kind'].split();vs={p['view'] for p in O['parts'].values() if p['item']==it}
        if n.endswith('_head') and w and w[0]=='solid' and vs and 'side' not in vs: tell.append(f'LOOK: {it} is on the front or back map but not on the side map. Is it really a thing of its own, or the end of something else (the arms of glasses)? If so, take its line out')
    return O,tell
def draw(n,I,O,maps):
    d=f'{P.HERE}/work/{n}/map';T=table(n);from tool import font
    for k in maps:
        im=[]
        for v in VIEWS:
            if not os.path.exists(f'{d}/{v}{k}.npy'): continue
            L=np.load(f'{d}/{v}{k}.npy');S=[q for q in T if q[0]==k];C=np.array([[.79]*3]+[[int(q[6][i:i+2],16)/255 for i in(1,3,5)] for q in S]);J=C[L]*.55+.4;h,w=L.shape;a0,a1,b0,b1=I.box('dressed',v);dr=[]
            for a,p in O['parts'].items():
                if p['view']==v and p['map']==k: x=(p['mid'][0]-a0)/(a1-a0)*w;y=(b1-p['mid'][1])/(b1-b0)*h;dr+=['-annotate',f'+{max(0,int(x)-6*len(a)//2)}+{int(y)+5}',a]
            q=f'{d}/parts-{v}{k}.jpg';subprocess.run(['magick','-size',f'{w}x{h}','-depth','8','rgb:-',*font(),'-pointsize','13','-stroke','#ffffffd0','-strokewidth','3',*dr,'-stroke','none','-fill','#000000',*dr,'-quality','92',q],input=(np.clip(J,0,1)*255).astype(np.uint8).tobytes(),check=True);im.append(q)
def mask(I,name,below=(),holes=False,mend=0.,under=False):
    """yes/no picture of one part, with the places filled where other parts lie on it"""
    O=I.__dict__.setdefault('parts',None) or json.load(open(I.d+'/parts.json'));I.parts=O
    def one(a):
        if a not in O['parts']: raise ValueError(f'there is no part "{a}". See map/parts-*.jpg')
        p=O['parts'][a];L=I.c.setdefault(('L',p['view'],p['map']),None)
        if L is None: L=I.c['L',p['view'],p['map']]=np.load(f"{I.d}/map/{p['view']}{p['map']}.npy")
        M=np.zeros(L.shape,bool)
        k=('R',p['view'],p['map'],p['label'])
        if k not in I.c: I.c[k]=runs(L==p['label'])
        for r in I.c[k]:
            if (r[0][0],r[0][1])==tuple(p['seed']): 
                for y,b,c in r: M[y,b:c]=True
        return M,p
    def many(a): # name.f
        if under:
            q=whole(I,a)
            if q: return q[0],dict(view=q[2])
        return many_(a)
    def many_(a): # name.f = all of them in the front view
        if a in O['parts']: return one(a)
        sd=0
        if a[-1:] in 'LR' and a[-3:-1] in('.f','.b'): sd=1 if a[-1]=='L' else -1;a=a[:-1] # name.fL = those on the figure's own left
        K=[k for k in O['parts'] if k.startswith(a) and k[len(a):].isdigit() and (not sd or sum(O['parts'][k]['u'])*sd>0)]
        if not K: raise ValueError(f'there is no part "{a}". See map/parts-*.jpg')
        Q=[one(k) for k in K];return np.any([m for m,_ in Q],0),Q[0][1]
    N=[name] if isinstance(name,str) else list(name);Q=[many(a) for a in N];M=np.any([m for m,_ in Q],0);p=Q[0][1]
    for b in below: M=M|many(b)[0]
    if not holes: # what lies on it and is closed in
        for r in runs(~M):
            if under and sum(c-b for _,b,c in r)>150: continue # a real hole: what lies on it is filled already
            if r[0][0]==0 or max(z[0] for z in r)==M.shape[0]-1 or min(z[1] for z in r)==0 or max(z[2] for z in r)==M.shape[1]: continue
            for y,b,c in r: M[y,b:c]=True
    if mend and not holes: # bites taken out by things that lie on it are filled, never beyond the figure
        R=max(1,int((min(mend,.008) if under else mend)*M.shape[0]/2));a=I.img('dressed',p['view'])[...,3];h,w=M.shape;A=a[np.ix_(((np.arange(h)+.5)*a.shape[0]/h).astype(int),((np.arange(w)+.5)*a.shape[1]/w).astype(int))]>.5
        def grow(X,n):
            for i in range(n): X=X|np.roll(X,1,0)|np.roll(X,-1,0)|np.roll(X,1,1)|np.roll(X,-1,1) if i%2 else X|np.roll(X,1,0)|np.roll(X,-1,0)|np.roll(X,1,1)|np.roll(X,-1,1)|np.roll(np.roll(X,1,0),1,1)|np.roll(np.roll(X,1,0),-1,1)|np.roll(np.roll(X,-1,0),1,1)|np.roll(np.roll(X,-1,0),-1,1)
            return X
        Z=np.pad(M,R+1);Z=~grow(~grow(Z,R),R);M=M|(Z[R+1:-R-1,R+1:-R-1]&A)
    return M,p['view']
def inner(L,S):
    """white teeth inside a painted mouth, the white of a drawn eye: places without a colour that lie wholly inside a `paint` item belong to it"""
    pt=[i for i,q in enumerate(S,1) if q[3].split()[0]=='paint']
    if not pt or not np.isin(L,pt).any(): return L
    L=L.copy()
    for r in runs(L==0):
        y0,y1=r[0][0],max(q[0] for q in r);x0,x1=min(q[1] for q in r),max(q[2] for q in r)
        if y0<3 or x0<3 or y1>L.shape[0]-4 or x1>L.shape[1]-4 or sum(c-b for _,b,c in r)>.02*L.size: continue
        e=np.concatenate([[L[y,b-2],L[y,min(c+1,L.shape[1]-1)]] for y,b,c in r]);e=e[e>0]
        if len(e) and np.isin(e,pt).mean()>.8:
            k=int(np.bincount(e[np.isin(e,pt)]).argmax())
            for y,b,c in r: L[y,b:c]=k
    return L
def strays(L,S,v,tell):
    """a gold star on the shield that got the colour of the star on the chest: a thin item that touches nothing it is said to lie on, and lies on one other item, belongs to that one"""
    N=[q[1] for q in S];w=[q[3].split() for q in S];on=[k[k.index('on')+1].split(',') if 'on' in k else [] for k in w];L=L.copy();got={};body=[i for i,k in enumerate(w,1) if k[0] not in('flat','raised','paint','studs','plate','ring','disc','ball') and 'away' not in k]
    for i,k in enumerate(w,1):
        if k[0] not in('flat','raised','paint','studs') or not on[i-1] or 'away' in k: continue
        R=[]
        for r in runs(L==i):
            m=np.zeros(L.shape,bool)
            for y,b,c in r: m[y,b:c]=True
            y0,y1=max(r[0][0]-4,0),max(q[0] for q in r)+5;x0,x1=max(min(q[1] for q in r)-4,0),max(q[2] for q in r)+4;k_=np.s_[y0:y1,x0:x1];g=m[k_]
            for _ in range(3): g=g|np.roll(g,1,0)|np.roll(g,-1,0)|np.roll(g,1,1)|np.roll(g,-1,1)
            e=L[k_][g&~m[k_]];e=e[(e>0)&(e!=i)];R.append((r,e))
        ok=[len(e)>0 and np.isin(e,[N.index(q)+1 for q in on[i-1] if q in N]).mean()>.05 for r,e in R]
        if not any(ok): continue
        al=sum(sum(c-b for _,b,c in r) for r,_ in R)
        for (r,e),o in zip(R,ok):
            if o or len(e)<12: continue
            z=int(np.bincount(e).argmax())
            if sum(c-b for _,b,c in r)>.3*min(al,(L==z).sum()): continue # a big piece is no stray spot
            if z in body and (e==z).mean()>.7:
                for y,b,c in r: L[y,b:c]=z
                got[N[i-1],N[z-1]]=got.get((N[i-1],N[z-1]),0)+1
    ey=[i for i,k in enumerate(w,1) if k[0] in('eyeballs','lidded')] # a dark eyelid that got the colour of the hair: small, loose, and it touches the eye
    for i,k in enumerate(w,1):
        if not ey or k[0] not in('mass','raised') or 'away' in k: continue
        R=runs(L==i);A=[sum(c-b for _,b,c in r) for r in R];big=max(A,default=0)
        for r,a_ in zip(R,A):
            if a_>.08*big or a_<12: continue
            m=np.zeros(L.shape,bool)
            for y,b,c in r: m[y,b:c]=True
            y0,y1=max(r[0][0]-4,0),max(q[0] for q in r)+5;x0,x1=max(min(q[1] for q in r)-4,0),max(q[2] for q in r)+4;k_=np.s_[y0:y1,x0:x1];g=m[k_]
            for _ in range(3): g=g|np.roll(g,1,0)|np.roll(g,-1,0)|np.roll(g,1,1)|np.roll(g,-1,1)
            e=L[k_][g&~m[k_]];e=e[(e>0)&(e!=i)];q=e[np.isin(e,body)&~np.isin(e,ey)]
            if len(e)<12 or np.isin(e,ey).mean()<.05 or len(q)<.4*len(e): continue
            z=int(np.bincount(q).argmax())
            for y,b,c in r: L[y,b:c]=z
            got[N[i-1],N[z-1]]=got.get((N[i-1],N[z-1]),0)+1
    if got: tell.append(f'{v}: '+', '.join(f'{c} spots of "{a}" lie on "{b}", they belong to it now' for (a,b),c in got.items()))
    return L
def heads(L,S,v,tell):
    """icing, straps or lines of the body that the painter of the map drew on over the head: where only the head lies on both sides of them, they belong to the head"""
    kd=[q[3].split() for q in S];aw=[i for i,w in enumerate(kd,1) if 'away' in w];la=[i for i,w in enumerate(kd,1) if 'away' not in w and w[0] in('flat','raised','paint','studs')]
    if not aw: return L
    n=max(6,int(.02*L.shape[0]));A0=np.isin(L,aw) # spots of the face that got the colour of a body item (black eyes = the black arm): alone inside the head, touching nothing of the body
    if A0.any():
        big0=max(runs(A0),key=lambda r:sum(c-b for _,b,c in r));y0,y1=min(q[0] for q in big0),max(q[0] for q in big0);x0,x1=min(q[1] for q in big0),max(q[2] for q in big0);HB=max(aw,key=lambda i:(L==i).sum());got=0;L=L.copy();body=(L>0)&~A0
        for r in runs(body):
            yy=[q[0] for q in r];xx0,xx1=min(q[1] for q in r),max(q[2] for q in r);a_=sum(c-b for _,b,c in r)
            if a_<12 or min(yy)<y0-2 or max(yy)>y1+2 or xx0<x0-2 or xx1>x1+2 or a_>.35*sum(c-b for _,b,c in big0): continue
            j0,j1,i0,i1=max(min(yy)-n,0),max(yy)+n+1,max(xx0-n,0),xx1+n;near=A0[j0:j1,i0:i1].sum()
            if near<.15*(j1-j0)*(i1-i0): continue
            for y_,b_,c_ in r: L[y_,b_:c_]=HB
            got+=a_
        if got: tell.append(f'{v}: {got} dots inside the head that had the colour of a body item given to the head')
    if not la: return L
    def fat(m):
        for ax in(0,1):
            c=np.cumsum(np.pad(m.astype(np.int32),[(n+1,n) if a==ax else (0,0) for a in(0,1)]),ax);m=(np.take(c,np.arange(2*n+1,c.shape[ax]),ax)-np.take(c,np.arange(0,c.shape[ax]-2*n-1),ax))>0
        return m
    A=np.isin(L,aw);B=(L>0)&~A&~np.isin(L,la);M=np.isin(L,la)&~fat(B)
    def way(ax,s): # is there head within reach in this direction
        c=np.cumsum(np.pad(A.astype(np.int32),[(1,0) if x==ax else (0,0) for x in(0,1)]),ax);N=A.shape[ax];i=np.arange(N);lo,hi=(np.maximum(i-2*n,0),i) if s<0 else (i,np.minimum(i+2*n,N));return np.take(c,hi,ax)>np.take(c,lo,ax)
    M&=(way(1,-1)&way(1,1))|(way(0,-1)&way(0,1))
    if M.sum()<200: return L
    big=max(aw,key=lambda i:(L==i).sum());O_=L.copy();todo=M.copy()
    for _ in range(3*n): # every dot takes the head item next to it
        if not todo.any(): break
        for ax,s in((0,1),(0,-1),(1,1),(1,-1)): N=np.roll(O_,s,ax);k=todo&np.isin(N,aw);O_[k]=N[k];todo&=~k
    O_[todo]=big;tell.append(f'{v}: {int(M.sum())} dots of a layer over the head given to the head');return O_
def beside(I,v,items,limbs=False):
    """where this picture shows a body part (arm, hand, plate) that merely hangs in front of these items: what they look like there nobody sees"""
    p_=f'{I.d}/map/{v}1.npy'
    if not os.path.exists(p_): return None
    T=[t for t in table(os.path.basename(I.d)) if t[0]==1];K={t[1]:t[3].split() for t in T};out={a for a,k in K.items() if k[0] in(('round','legs','hand') if limbs else ('round','legs','solid','hand','turned','rod','cage','pot')) and a not in items and not(limbs and 'away' in k)}
    for _ in range(4): out|={a for a,k in K.items() if a not in items and 'on' in k and set(k[k.index('on')+1].split(','))<=out} # and what lies on it: a bracer on the arm
    return np.isin(np.load(p_),[i for i,t in enumerate(T,1) if t[1] in out])
def field(I,q,R=64):
    """signed distance to the rim of a part, in figure sizes, for points (across, up)"""
    key=('F',json.dumps(q,sort_keys=True))
    if key in I.c: return I.c[key]
    if q.get('all'): v=q['all'];y_=I.box('dressed',v);M=I_alpha(I,v,(1400,round(1400*abs(y_[1]-y_[0])/(y_[3]-y_[2]))))
    else: M,v=mask(I,q['part'],q.get('below',()),q.get('holes',False),q.get('mend',0.),not q.get('holes',False))
    if q.get('past'): # the outline of the figure is no edge of the layer: it goes on round the back there
        A_=I_alpha(I,v,M.shape);M=M.copy();b_=beside(I,v,q['past']) if isinstance(q['past'],list) else None
        if b_ is not None and b_.shape==M.shape: A_=A_&~b_
        n_=int(.04*M.shape[0]/2)
        b2_=beside(I,v,q['past'],True) if b_ is not None else None
        if b2_ is not None and b2_.shape==M.shape: A_=A_|(b_&~b2_)
        N_=A_.copy() # the drawn outline is a few dots wide: it is stepped over
        for r_ in(1,2,3,4,5): N_&=np.roll(A_,r_,1)&np.roll(A_,-r_,1)
        for s_ in(1,-1):
            c_=M&A_
            for k_ in range(n_): c_=np.roll(c_,s_,1)&(~A_|(k_<4)&~N_);M|=c_
    if not M.any(): raise ValueError(f'"{q.get("part","")}": nothing of it is left on the {v} map, other items hide it wholly. Take its line out, or say in its text where it can be seen')
    a0,a1,b0,b1=I.box('dressed',v);h,w=M.shape;px=(b1-b0)/h;y=np.where(M.any(1))[0];x=np.where(M.any(0))[0];y0,y1,x0,x1=y[0]-R,y[-1]+R+1,x[0]-R,x[-1]+R+1;B=np.zeros((y1-y0,x1-x0),bool);B[R:-R,R:-R]=M[y[0]:y[-1]+1,x[0]:x[-1]+1]
    s=B.astype(np.float32)
    for _ in range(int(q.get('calm',1 if q.get('holes') else 2))):
        for ax in(0,1): s=(np.roll(s,1,ax)+2*s+np.roll(s,-1,ax))/4
    def edt(X): # distance of every dot to the nearest dot of X
        g=np.where(X,0,1e3).astype(np.float32)
        for i in range(1,g.shape[0]): g[i]=np.minimum(g[i],g[i-1]+1)
        for i in range(g.shape[0]-2,-1,-1): g[i]=np.minimum(g[i],g[i+1]+1)
        g=g*g;o=g.copy()
        for k in range(1,R): o[:,k:]=np.minimum(o[:,k:],g[:,:-k]+k*k);o[:,:-k]=np.minimum(o[:,:-k],g[:,k:]+k*k)
        return np.sqrt(np.minimum(o,R*R))
    C=s>.5;F=np.where(C,-(edt(~C)-.5),edt(C)-.5);near=np.abs(F)<1.6;F=np.where(near,(.5-s)*2.2,F)
    for ax in(0,1): F=(np.roll(F,1,ax)+2*F+np.roll(F,-1,ax))/4
    F=(F*px-q.get('grow',0.)).astype(np.float32);sx=(a1-a0)/w
    def f(u,z):
        X=np.clip((u-a0)/sx-.5-x0,0,F.shape[1]-1.01);Y=np.clip((b1-z)/px-.5-y0,0,F.shape[0]-1.01);i=X.astype(int);j=Y.astype(int);s_=X-i;t=Y-j;return (F[j,i]*(1-s_)+F[j,i+1]*s_)*(1-t)+(F[j+1,i]*(1-s_)+F[j+1,i+1]*s_)*t
    U=sorted([a0+sx*x[0],a0+sx*(x[-1]+1)]);f.view=v;f.u=U;f.z=[b1-px*(y[-1]+1),b1-px*y[0]];f.deep=float(-F.min());I.c[key]=f;return f
def across(I,q):
    """for every place inside a part: the middle and the half width of the part at that height there, as two smooth maps. Tells how far out one is in a round cross-section"""
    key=('C',json.dumps(q,sort_keys=True))
    if key in I.c: return I.c[key]
    M,v=mask(I,q['part'],(),False,q.get('mend',0.),True);a0,a1,b0,b1=I.box('dressed',v);h,w=M.shape;sx=(a1-a0)/w;C=np.zeros(M.shape,np.float32);H=C.copy()
    for y in np.flatnonzero(M.any(1)):
        d=np.diff(np.r_[0,M[y].astype(np.int8),0]);a=np.flatnonzero(d==1);b=np.flatnonzero(d==-1)
        for i,j in zip(a,b): C[y,i:j]=(i+j)/2;H[y,i:j]=(j-i)/2
    W=M.astype(np.float32);C*=W;H*=W
    for r in(1,2,3,4,3,2,1): # calm from row to row, and a little beyond the rim
        n=np.roll(W,r,0)+W+np.roll(W,-r,0);k=np.maximum(n,1);C,H=[np.where(n>0,(np.roll(Q,r,0)+Q+np.roll(Q,-r,0))/k,0) for Q in(C,H)];W=(n>0).astype(np.float32)
    for r in(1,2,4):
        for s_ in(r,-r): o=(W==0)&(np.roll(W,s_,1)>0);C=np.where(o,np.roll(C,s_,1),C);H=np.where(o,np.roll(H,s_,1),H);W=np.where(o,1,W)
    for r in q.get('even',()): # curls and locks do not change how deep the whole is from row to row
        n=np.roll(W,r,0)+W+np.roll(W,-r,0);k=np.maximum(n,1);C,H=[np.where(n>0,(np.roll(Q,r,0)*np.roll(W,r,0)+Q*W+np.roll(Q,-r,0)*np.roll(W,-r,0))/k,0) for Q in(C,H)];W=(n>0).astype(np.float32)
    H=np.maximum(H,1.5)
    def f(u,z):
        X=np.clip((u-a0)/sx-.5,0,w-1.01);Y=np.clip((b1-z)/(b1-b0)*h-.5,0,h-1.01);i=np.round(X).astype(int);j=Y.astype(int);t=Y-j;ok0=W[j,i]>0;ok1=W[j+1,i]>0;t=np.where(ok0&ok1,t,np.where(ok1,1.,0.));c=C[j,i]*(1-t)+C[j+1,i]*t;k=np.maximum(H[j,i]*(1-t)+H[j+1,i]*t,1.5);return np.where(ok0|ok1,np.abs(X+.5-c)/k,1.),k*abs(sx)
    I.c[key]=f;return f
def neck_(n,O,T):
    """the neck of the head figure, if its list says that others bring it: (across, back, from, to, half its width) on the whole figure"""
    d=f'{P.HERE}/work/{n}_head'
    try: S_=json.load(open(d+'/figure-pictures.json'))['seat'];Q=json.load(open(d+'/parts.json'))['parts'];K=table(f'{n}_head')
    except(OSError,KeyError,ValueError): return None
    it=next((t[1] for t in K if t[1]=='neck' and 'away' in t[3].split()),None);f,s=[max((p for p in Q.values() if p['item']==it and p['view']==v),key=lambda p:p['area'],default=None) for v in('front','side')]
    if it is None or f is None: return None
    a,k=S_['at'],S_['scale'];r=.9*k*(f['u'][1]-f['u'][0])/2;y=a[1]+(k*sum(s['u'])/2 if s else 0.);tr=[t[1] for t in T if t[3].split()[0]=='round' and 'away' not in t[3].split()];zt=max([p['z'][1] for p in O['parts'].values() if p['item'] in tr and p['view']=='front' and p['u'][0]<0<p['u'][1]] or [a[2]-.1]);return [round(float(x),4) for x in(a[0]+k*sum(f['u'])/2,y,min(zt,a[2])-.03,a[2]+k*(f['z'][0]+.8*(f['z'][1]-f['z'][0])),r)]
def trunk_(I,it):
    """is it a body in the middle of the whole figure, with a pair of arms or sleeves beside it"""
    k_=('trunk',it)
    if k_ not in I.c:
        T_={t[1]:t[3].split() for t in table(os.path.basename(I.d)) if t[0]==1};P_=list(I.parts['parts'].values());sd=lambda a:{float(np.sign(sum(p['u']))) for p in P_ if p['item']==a and p['view']!='side' and p['u'][0]*p['u'][1]>-.0004}
        w=T_.get(it,['']);big=max([p for p in P_ if p['item']==it and p['view']=='front'],key=lambda p:p['area'],default=None);I.c[k_]=not os.path.basename(I.d.rstrip('/')).endswith('_head') and w[0]=='round' and 'away' not in w and big is not None and big['u'][0]*big['u'][1]<0 and abs(sum(big['u']))<.35*(big['u'][1]-big['u'][0]) and any(v[0] in('round','hand') and 'away' not in v and a!=it and sd(a)>={-1.,1.} for a,v in T_.items())
    return I.c[k_]
def farside(I,it):
    """in the side picture: what of an arm, a hand, a sleeve peeps out beyond this item and never lies over it. It is the far one, BEHIND the item, and hides nothing of it"""
    k_=('farside',it)
    if k_ in I.c: return I.c[k_]
    T_=[t for t in table(os.path.basename(I.d)) if t[0]==1];L=np.load(f'{I.d}/map/side1.npy');nm=[t[1] for t in T_];R=np.zeros(L.shape,bool);I.c[k_]=R
    if it not in nm or not trunk_(I,it): return R
    own=L==nm.index(it)+1;P_=I.parts['parts'].values();ys=np.flatnonzero(own.any(1));lo=np.full(L.shape[0],-1);hi=lo.copy()
    for y in ys: x=np.flatnonzero(own[y]);lo[y],hi[y]=x[0],x[-1]
    n_=int(.012*L.shape[0]/2)
    for i,t in enumerate(T_,1):
        w=t[3].split()
        if t[1]==it or w[0] not in('round','hand','human','solid','legs') or 'away' in w or not {np.sign(sum(p['u'])) for p in P_ if p['item']==t[1] and p['view']!='side' and p['u'][0]*p['u'][1]>-.0004}>={-1.,1.}: continue # only what there is a left and a right one of
        C=runs(L==i);big=max((sum(c-b for _,b,c in r) for r in C),default=0)
        for r in C:
            q=[(y,b,c) for y,b,c in r if lo[y]>=0]
            if len(q)<4 or len(C)<2: continue
            f_=np.mean([c<=lo[y]+n_ for y,b,c in q]);b_=np.mean([b>=hi[y]-n_ for y,b,c in q])
            if f_>.95: # all of it lies in front of the item. The near arm has a piece of its own that lies over it or behind
                for y,b,c in r: R[y,b:c]=True
    return R
def spans(I,q,z,view,weights=False):
    """from-to of a part at heights z. Only edges that border on the background (or on a part named in "over") count; the rest is open"""
    a=q['part'] if view=='front' else q['side'];M,v=mask(I,a,q.get('below',()),under=True);U_=whole(I,a) if isinstance(a,str) else None;a0,a1,b0,b1=I.box('dressed',v);h,w=M.shape;A=np.zeros(M.shape,bool)
    for k in {p['map'] for p in I.parts['parts'].values()}: A|=I.img('dressed',v)[...,3][np.ix_(((np.arange(h)+.5)*I.img('dressed',v).shape[0]/h).astype(int),((np.arange(w)+.5)*I.img('dressed',v).shape[1]/w).astype(int))]>.5;break
    for b in q.get('over',()): A&=~mask(I,b)[0] if (b in I.parts['parts'] and I.parts['parts'][b]['view']==v) else True
    o=np.full((len(z),2),np.nan);loose=np.full((len(z),2),np.nan)
    front_=in_=None;FA=farside(I,a.split('.')[0]) if v=='side' and isinstance(a,str) else None
    if v=='side' and isinstance(a,str): # which items stand further out than this one, seen from the side
        it=a.split('.')[0];far_={}
        for p in I.parts['parts'].values():
            if p['view']=='front': far_[p['item']]=max(far_.get(p['item'],0),abs(p['u'][0]),abs(p['u'][1]))
        T_=table(os.path.basename(I.d));nm=[t[1] for t in T_ if t[0]==1];on_=lies_on(T_);Lb=np.load(f'{I.d}/map/side1.npy');kd_={t[1]:t[3].split() for t in T_};in_=lambda j:0<j<=len(nm) and kd_[nm[j-1]][0]=='away' and 'round' in kd_[nm[j-1]];front_=lambda j:0<j<=len(nm) and nm[j-1]!=it and it not in on_[nm[j-1]] and not any(it in on_.get(x,[]) for x in on_.get(nm[j-1],[])) and far_.get(it,0)>far_.get(nm[j-1],0)+.04
    W0=I.c['U',v][a.split('.')[0]] if U_ and ('U',v) in I.c else M;CT=I.c['U',v].get(a.split('.')[0]+'|c') if U_ and ('U',v) in I.c else None
    own=np.zeros((len(z),2),bool);inner=np.full((len(z),2),np.nan);cov=np.zeros((len(z),2),bool);wt=np.ones((len(z),2));far=max(5,int(.04/abs(a1-a0)*w));thin=.012
    for i,t in enumerate(z):
        r=int((b1-t)/(b1-b0)*h)
        if not 0<=r<h: continue
        x=np.flatnonzero(M[r]);lm=q.get('x') if view=='front' else None
        if lm: uu=a0+(x+.5)/w*(a1-a0);x=x[(uu>=lm[0])&(uu<=lm[1])]
        if not len(x): continue
        for k,(e,s) in enumerate(((x[0],-1),(x[-1],1))):
            u=a0+(e+.5+s*.5)/w*(a1-a0);dirn=np.sign(a1-a0)*s;loose[i,k]=u
            if lm and min(abs(u-lm[0]),abs(u-lm[1]))<.004: o[i,k]=u;continue
            tk=float(U_[1][r,e]) if U_ else 0.
            if CT is not None and CT[r,min(max(e+s*3,0),w-1)]: o[i,k]=u;wt[i,k]=1. if tk==0 else .5;own[i,k]=True;continue # a horn or a pompom begins here: this is where the hat ends
            if tk!=tk: # something that stands off hides the edge; what is seen of it further in is the least it can be
                y_=x if k==0 else x[::-1];y_=y_[np.isfinite(U_[1][r,y_])]
                cn_=e+s*np.arange(1,max(5,int(.09/abs(a1-a0)*w)));cn_=cn_[(cn_>=0)&(cn_<w)];cov[i,k]=len(cn_)==0 or (~A[r,cn_]).any() # its rim is near the rim of the figure: the outline is known, only covered
                if len(y_): inner[i,k]=a0+(y_[0]+.5+s*.5)/w*(a1-a0)
                continue
            if tk>0:
                wt[i,k]=.15;n_=e+s*max(4,int(tk/abs(a1-a0)*w))
                if view=='side' and 0<=n_<w and A[r,min(max(e+s*4,0),w-1)] and not W0[r,min(max(e+s*4,0),w-1)]: u-=dirn*tk;loose[i,k]=u # beside a neighbour the layer still has to be taken off
            e0=e
            while 0<=e0+s<w and W0[r,e0+s]: e0+=s # the edge was already moved in below the layer: what counts is what the layer borders on
            c=e0+s*np.arange(1,far+1);c=c[(c>=0)&(c<w)];bg=np.flatnonzero(~A[r,c]);d=(bg[0] if len(bg) else (len(c) if len(c)<far else 9e9))*abs(a1-a0)/w
            if d<.004: o[i,k]=u;own[i,k]=True # its own edge against the background
            elif FA is not None and FA[r,min(max(e0+s*2,0),w-1):min(max(e0+s*2,0),w-1)+1].any(): o[i,k]=u;own[i,k]=True # the far arm behind it
            elif front_ is not None and r<h and 0<=e+s<w and front_(int(Lb[r,min(max(e0+s*2,0),w-1)])): o[i,k]=u # seen from the side it stands before its neighbour: this is its own edge
            elif in_ is not None and in_(int(Lb[r,min(max(e0+s*2,0),w-1)])): o[i,k]=u;wt[i,k]=.6;own[i,k]=True # a collar round a neck: the neck is inside it
            elif d<.04: o[i,k]=u+dirn*max(0.,d-thin);wt[i,k]=.1 # something thin lies over the edge
            elif CT is not None and view=='front' and tk==0 and (a.split('.')[0]+'|b') in I.c['U',v]: o[i,k]=u;wt[i,k]=.8;own[i,k]=True # under a bell hat the jaw stands before the hair: that border is its own edge, as sure as the skull above it
            elif view=='front' and lm is None: o[i,k]=u+dirn*(.012 if tk==0 else 0);wt[i,k]=.2 if tk==0 else .08 # it touches a neighbour there
    if a1<a0: o=o[:,::-1];loose=loose[:,::-1];wt=wt[:,::-1];own=own[:,::-1];inner=inner[:,::-1];cov=cov[:,::-1]
    wd=np.nan_to_num(np.abs(loose[:,1]-loose[:,0]));m_=max(1,int(.06/max(1e-6,abs(z[-1]-z[0])/(len(z)-1))));pk=np.array([wd[max(0,i-m_):i+m_+1].max() for i in range(len(z))]);sl_=wd<.72*pk # a sliver at the end of an area, where a neighbour covers the rest: its edges say nothing
    for k_ in(0,1): o[sl_&(wt[:,k_]<1)&~own[:,k_],k_]=np.nan
    o0=o.copy();st=max(1,round(.010/max(1e-6,abs(z[-1]-z[0])/(len(z)-1))));bad=~np.isfinite(o)&np.isfinite(loose) # beside a thing that stands off the edge is not to be trusted either
    for k_ in range(1,min(st,3)+1): o[k_:][bad[:-k_]]=np.nan;o[:-k_][bad[k_:]]=np.nan
    for k in(0,1): # at the ends there is nothing beyond to go by
        g_=np.flatnonzero(np.isfinite(o[:,k]))
        if len(g_):
            e_=np.r_[np.arange(0,g_[0]),np.arange(g_[-1]+1,len(z))];e_=e_[np.isfinite(inner[e_,k])];rf=np.array([g_[np.argmin(np.abs(g_-x_))] for x_ in e_],int);wd=np.abs(inner[e_,1]-inner[e_,0]);wr=np.nanmax(np.abs(o0[:,1]-o0[:,0])) if np.isfinite(o0).all(1).any() else 0;e_=e_[~(wd<wr*.45)&np.isfinite(wd)] if len(e_) else e_;o[e_,k]=inner[e_,k];wt[e_,k]=.12
    for k in(0,1): # hidden everywhere: then the border to the neighbour is the best there is
        if np.isfinite(o[:,k]).sum()<max(6,len(z)*.15): o[:,k]=np.where(np.isfinite(o0[:,k]),o0[:,k],np.where(np.isfinite(inner[:,k]),inner[:,k],loose[:,k]));w_=np.abs(loose[:,1]-loose[:,0]);wt[:,k]=np.where(w_>.86*np.nanpercentile(w_,85),.3,.02) if np.isfinite(w_).sum()>8 else .3 # the rows where the most of it shows count
        elif view=='side' and isinstance(q['part'],str) and not q.get('x') and trunk_(I,q['part'].split('.')[0]) and (~np.isfinite(o[:,k])&~cov[:,k]&np.isfinite(loose[:,1-k])).mean()>.2 and (np.isfinite(o[:,1-k])|cov[:,1-k]).mean()>.3: # an arm hides one edge over a long stretch: there it is about as deep as it is wide, and calm
            fr=spans(I,dict(q),z,'front');wd=fr[:,1]-fr[:,0];g_=np.isfinite(wd)
            if g_.sum()<6: continue
            wd=np.interp(z,np.asarray(z)[g_],wd[g_]) if z[-1]>z[0] else np.interp(-np.asarray(z),-np.asarray(z)[g_],wd[g_]);ot=np.where(np.isfinite(o[:,1-k]),o[:,1-k],loose[:,1-k]);sg=1 if k else -1;h_=~np.isfinite(o[:,k])&~cov[:,k]&np.isfinite(ot);kn=np.isfinite(o[:,0])&np.isfinite(o[:,1]);ra=float(np.clip(np.median((o[kn,1]-o[kn,0])/np.maximum(wd[kn],1e-4)),.7,.95)) if kn.sum()>3 else .85
            wd=.45*wd+.55*np.median(wd[h_]);n_=max(1,int(.05/max(1e-6,abs(z[-1]-z[0])/(len(z)-1))));sm_=lambda y_:np.convolve(np.pad(y_,n_,'edge'),np.ones(2*n_+1)/(2*n_+1),'valid')
            c_=~np.isfinite(o[:,1-k])&cov[:,1-k]&np.isfinite(loose[:,1-k]);o[c_,1-k]=loose[c_,1-k]+sg*.012;wt[c_,1-k]=.3 # what a cape or a collar covers there: the body lies just inside it
            i_=np.flatnonzero(np.isfinite(ot));ot=sm_(np.interp(np.arange(len(z)),i_,ot[i_]));es_=ot+sg*ra*sm_(wd);j_=np.flatnonzero(np.isfinite(o[:,k]));es_=es_+sm_(np.interp(np.arange(len(z)),j_,(o[:,k]-es_)[j_])) if len(j_)>2 else es_;o[h_,k]=es_[h_];wt[h_,k]=.3;continue
        else: continue
        if view=='side' and isinstance(q['part'],str): # an arm hides it at every height: it can go on behind the arm as far as the figure does, but not deeper than a body of that width
            fr=spans(I,dict(q,x=q.get('x')),z,'front');wd=fr[:,1]-fr[:,0];sg=1 if k else -1;gs_=np.full(len(z),np.nan)
            for i,t in enumerate(z):
                r=int((b1-t)/(b1-b0)*h)
                if not 0<=r<h or not np.isfinite(loose[i,1-k]) or not np.isfinite(wd[i]): continue
                g_=np.flatnonzero(A[r]);
                if not len(g_): continue
                e_=sorted((a0+(g_[0]+.5)/w*(a1-a0),a0+(g_[-1]+.5)/w*(a1-a0)))[k];ot=o0[i,1-k] if np.isfinite(o0[i,1-k]) else loose[i,1-k];lim=ot+sg*.95*wd[i];e_=min(e_-.004,lim) if k else max(e_+.004,lim)
                if (e_-o[i,k])*sg>0: gs_[i]=e_
            j_=np.flatnonzero(np.isfinite(gs_));m_=max(2,int(.05/max(1e-6,abs(z[-1]-z[0])/(len(z)-1))))
            if len(j_): # a calm line, not every bump of the arm
                f_=np.interp(np.arange(len(z)),j_,gs_[j_]);f_=np.array([np.median(f_[max(0,i-m_):i+m_+1]) for i in range(len(z))]);f_=np.array([f_[max(0,i-m_):i+m_+1].mean() for i in range(len(z))]);o[j_,k]=f_[j_]
    if view=='side' and isinstance(q['part'],str) and not q.get('x') and len(z)>8: # the upper end of a skirt under a bodice: only a sliver of it peeps out behind. Its border to the bodice is no edge of the skirt
        z_=np.asarray(z,float);W_=o[:,1]-o[:,0];it=a.split('.')[0];F_=whole(I,it+'.f');fb=I.box('dressed','front');Fm=None if F_ is None else F_[0]
        def mid_(t): # in front something else covers its middle there, while it shows left and right of that
            if Fm is None or it.endswith('_head'): return False
            r=int((fb[3]-t)/(fb[3]-fb[2])*Fm.shape[0])
            if not 0<=r<Fm.shape[0]: return True
            x=fb[0]+(np.flatnonzero(Fm[r])+.5)/Fm.shape[1]*(fb[1]-fb[0]);return len(x)==0 or (x.min()<-.05 and x.max()>.05 and not (np.abs(x)<.03).any())
        k0=Fm is not None and any(p['item']==it and p['view']=='front' and p['u'][0]<-.1 and p['u'][1]>.1 for p in I.parts['parts'].values())
        for i in np.flatnonzero(z_>z_.max()-.2) if k0 else []:
            if not mid_(z_[i]): continue
            k_=(z_<z_[i]-.03)&(z_<z_.max()-.12)&(z_>z_[i]-.28)&np.isfinite(W_)
            if np.isfinite(W_[i]) and k_.sum()>4 and not own[i].all() and W_[i]<.55*np.median(W_[k_]): o[i,~own[i]]=np.nan
    return (o,wt) if weights else o
def lies_on(T):
    k={t[1]:t[3].split() for t in T};return {it:(w[w.index('on')+1].split(',') if 'on' in w else []) for it,w in k.items()}
def order_(T):
    L=lies_on(T);o=[];todo=[t[1] for t in T]
    for it,l in L.items():
        for q in l:
            if q not in L: raise ValueError(f'"{it}" lies on "{q}", but no item has that name')
    while todo:
        r=[t for t in todo if all(q in o for q in L[t])]
        if not r: raise ValueError('these items lie on each other in a circle: '+', '.join(todo))
        r.sort(key=lambda t:0 if not L[t] else 1);o.append(r[0]);todo.remove(r[0])
    return o
THICK=dict(flat=.012,raised=.03,studs=.006,mass=.1,paint=0.)
def peel(n,I,O):
    """takes the items off one after the other, the uppermost first, and fills what was below. under-VIEW.npz: for every item its whole area and how thick things lie on it (nan = stands off, unknown)"""
    T=table(n);L_=lies_on(T);L_.update({t[1]:[] for t in T if 'grown' in t[3].split() and t[3].split()[0] in('round','legs')});d=I.d+'/map';num={t[1]:i for i,t in enumerate([t for t in T if t[0]==1],1)};SK=None
    for v in VIEWS:
        if not os.path.exists(f'{d}/{v}1.npy'): continue
        L=np.load(f'{d}/{v}1.npy').astype(np.int16);Z={}
        for a,p in list(O.get('gone',{}).items()): # dropped parts belong to what is round them
            if p['view']==v:
                for r in runs(L==p['label']):
                    if [int(r[0][0]),int(r[0][1])]==p['seed']:
                        for y,b,c in r: L[y,b:c]=0
        L=nearest_label(L,I_alpha(I,v,L.shape),200);Lseen=L.copy();ST={num[t[1]] for t in T if t[1] in num and t[3].split()[0]=='solid'};D=np.zeros(L.shape,np.float32)
        LIM=None;seen_=None;ms=[t for t in T if t[3].split()[0]=='mass' and t[1] in num]
        if ms and v!='side': # a head between thick hair is as wide as it is seen, not as wide as the hair
            st=[num[t[1]] for t in T if t[1] in num and t[3].split()[0] in('mass','solid','ring','glasses','plate','studs')];core=(L>0)&~np.isin(L,st)
            for t in ms: # a hat over long hair says nothing about how wide the head is
                if 'strands' in t[3]:
                    ch_=set(L_[t[1]])
                    for _ in range(4): ch_|={a_ for a_,l_ in L_.items() if set(l_)&ch_ and a_!=t[1]}
                    core&=np.isin(L,[num[a_] for a_ in ch_ if a_ in num and next(t_[3] for t_ in T if t_[1]==a_).split()[0]!='turned'])
            LIM=np.zeros(L.shape,bool);ys=np.flatnonzero(core.sum(1)>12)
            if len(ys):
                b_=I.box('dressed',v);dot=abs(b_[3]-b_[2])/L.shape[0];X_=np.arange(L.shape[1]);mid=0;lo_=np.full(L.shape[0],1e9);hi_=np.full(L.shape[0],-1e9)
                for y in ys: x=np.flatnonzero(core[y]);lo_[y],hi_[y]=x[0],x[-1]
                if any('strands' in t[3] for t in ms): # where a beard hides chin and neck, they run on from the cheeks to the neck, not out to the tips of the hair
                    no_=np.setdiff1d(np.arange(ys[0],ys[-1]+1),ys);lo_[no_],hi_[no_]=np.interp(no_,ys,lo_[ys]),np.interp(no_,ys,hi_[ys])
                y0_,y1_=ys[0],ys[-1];seen_=(0,y1_);wide=y0_+int(np.argmax((hi_-lo_)[y0_:y0_+int(.75/dot)]));c_=(lo_[wide]+hi_[wide])/2;w_=(hi_[wide]-lo_[wide])/2;mt=[t for t in ms if (L==num[t[1]]).any()];tk=max(next((float(x) for x in t[3].split() if x.replace('.','',1).isdigit()),.1) for t in mt) if mt else .1;top=min([np.flatnonzero((L==num[t[1]]).any(1))[0] for t in mt] or [y0_])+1.6*tk/dot # from the widest place up the skull closes in a curve below the hair
                hx=core|np.isin(L,[num[t[1]] for t in mt])
                for y in range(L.shape[0]):
                    if y<wide: e=w_*np.sqrt(max(1-((wide-y)/max(wide-top,1))**2.6,0)) if y>top else -1;LIM[y]=(X_>=c_-e)&(X_<=c_+e)
                    if y<wide and hx[y].any(): h_=np.flatnonzero(hx[y]);LIM[y]&=(X_>=h_[0]+tk/dot)&(X_<=h_[-1]-tk/dot) # and stays inside the hair
                    else: LIM[y]=True
                    if lo_[y]<1e9: LIM[y]=(LIM[y] if y<wide else False)|(X_>=lo_[y])&(X_<=hi_[y])
        HF={};CUT={}
        for it in [t for t in reversed(order_(T)) if t in num]:
            M=L==num[it];Z[it]=M;Z[it+'|t']=np.where(M,D,0).astype(np.float16);on=[num[q] for q in L_[it] if q in num]
            if not on or not M.any(): continue
            w=next(t for t in T if t[1]==it)[3].split()
            if w[0]=='mass': on=[q for q in on if q not in ST] or on # ears end where they are seen to end
            t=next((float(x) for x in w[1:] if x.replace('.','',1).isdigit()),None);t=(t or THICK[w[0]]) if w[0] in('flat','raised','mass','paint') or w[0]=='studs' and (t or 0)<.015 else np.nan
            if w[0] in('raised','flat') and v!='side': # a strap over coat, shirt and sash: behind it goes on what is beside it at that place, also what only lies on the same ground
                od_=order_(T);cl_=set(L_[it])
                for _ in range(3): cl_|={a_ for a_ in od_[:od_.index(it)] if a_ not in cl_ and a_ in num and L_[a_] and set(L_[a_])<=cl_ and next(t_[3] for t_ in T if t_[1]==a_).split()[0] in('paint','flat','raised')}
                on=[num[q] for q in od_ if q in cl_ and q in num]
            K=np.where(np.isin(L,on),L,0);F=M.copy();y=np.flatnonzero(M.any(1));x=np.flatnonzero(M.any(0));q=np.s_[max(y[0]-2,0):y[-1]+3,max(x[0]-2,0):x[-1]+3];K=K[q];F=F[q];G=nearest_label(K,F,400)
            if w[0]=='mass': # curls that hang over a hat: the hat goes on behind them, but never lower than it is seen
                kd_={num[t_[1]]:t_[3].split() for t_ in T if t_[1] in num and t_[2]!=next(r_[2] for r_ in T if r_[1]==it) and (L==num[t_[1]]).any()};tall=lambda i_:max([p['z'][1]-p['z'][0] for p in O['parts'].values() if num.get(p['item'])==i_ and p['view']=='front' and p['u'][0]<0<p['u'][1]] or [0]);hats=[i_ for i_,k_ in kd_.items() if k_[0] in('solid','round') and 'grown' not in k_ and i_ not in on and i_!=num[it] and tall(i_)>=.3]
                if hats:
                    K2=np.where(np.isin(L,on+hats),L,0)[q];G2=nearest_label(K2,F,400)
                    for i_ in hats: low_=np.flatnonzero((L==i_).any(1))[-1]-q[0].start;rw=np.arange(F.shape[0])[:,None];cw=np.flatnonzero((L==i_)[max(low_+q[0].start-60,0):low_+q[0].start+1].any(0));cx_=np.arange(F.shape[1])[None]+q[1].start;g_=(G2==i_)&(rw<=low_)&(cx_>=cw[0])&(cx_<=cw[-1]);G=np.where(g_,i_,G);e_=HF.setdefault(i_,np.zeros(L.shape,bool));e_[q]|=g_&F
            B=L[q].copy();B[F]=np.where(LIM[q],G,0)[F] if LIM is not None and w[0] in('mass','solid') else G[F];off_=F&~hullfill(np.isin(K,on))
            if w[0] in('plate','ring','glasses','hang','board',*RO.KINDS) or w[0] in('solid','ball','disc') and off_.sum()>.35*F.sum() and not {num[t[1]] for t in ms if t[1] in num}&set(on): 
                B[off_]=0;e_=CUT.setdefault(on[0],np.zeros(L.shape,bool)) if len(on)==1 and w[0] in('solid','ball','disc') else None # a horn on a hat, a pompom: the hat ends where it is seen to end
                if e_ is not None: e_[q]|=off_
            L=L.copy();L[q]=B
            if v=='side' and w[0]=='solid': # what sticks out of the outline (a nose, a snout) hides nothing in front: the line of what it sits on goes straight on behind it
                fg=(L>0)|M;ys_=np.flatnonzero(M.any(1));H0=L.shape[0]
                for end in(0,1):
                    first=lambda y,A_:(np.flatnonzero(A_[y])[[0,-1][end]] if A_[y].any() else None);out=[y for y in ys_ if M[y,first(y,fg)]]
                    if len(out)<.4*len(ys_): continue
                    base=np.isin(Lseen,on)&~M;bare_=lambda y:0<=y<H0 and fg[y].any() and base[y,first(y,fg)] # the nearest places above and below where it is seen itself at the rim
                    ya=next((y for y in range(out[0]-4,max(out[0]-int(.2*H0),0),-1) if bare_(y)),None);yb=next((y for y in range(out[-1]+4,min(out[-1]+int(.2*H0),H0)) if bare_(y)),None);xa,xb=(None if y is None else first(y,fg) for y in(ya,yb));ya=out[0]-4 if ya is None else ya;yb=out[-1]+4 if yb is None else yb
                    if xa is None and xb is None: continue
                    xa=xb if xa is None else xa;xb=xa if xb is None else xb;X_i=np.arange(L.shape[1])
                    for y in range(max(ya,0),min(yb,H0)):
                        e_=xa+(xb-xa)*(y-ya)/(yb-ya);fr_=np.cumsum(base[y])==0 if end==0 else np.cumsum(base[y][::-1])[::-1]==0;L[y,fr_&(M[y]|np.isin(L[y],on)&~base[y])&((X_i<e_) if end==0 else (X_i>e_))]=0
            T_=np.full(L.shape,t,np.float32)
            if LIM is not None and w[0] in('mass','solid') and seen_: T_[seen_[0]:seen_[1]+1]=0. # there its rim is seen
            for t_ in ms: # a ponytail stands off behind the hair: the hair does not go on inside it
                if w[0]=='solid' and num[t_[1]] in on:
                    k_=num[t_[1]];X0=hullfill((L==k_)&~M)
                    for _ in range(int(.02*L.shape[0]/2)): X0=X0|np.roll(X0,1,0)|np.roll(X0,-1,0)|np.roll(X0,1,1)|np.roll(X0,-1,1) # but touches it
                    L[M&(L==k_)&~X0]=0
            D=np.where(M,D+T_,D)
        for t_ in T:
            if num.get(t_[1]) in HF and t_[1] in Z: Z[t_[1]]=Z[t_[1]]|HF[num[t_[1]]]
        if v=='front': # what a solid thing hides behind nearer things is guessed from its outline
            yy={}
            for q in O['parts'].values():
                if q['view']=='side': yy.setdefault(q['item'],[]).append((q['area'],sum(q['u'])/2))
            yy={k_:sum(a_*b_ for a_,b_ in l_)/sum(a_ for a_,_ in l_) for k_,l_ in yy.items()};L0=np.load(f'{d}/{v}1.npy')
            for t in T:
                if t[3].split()[0]=='solid' and t[1] in yy and t[1] in Z and sum(1 for q in O['parts'].values() if q['item']==t[1] and q['view']=='front')==1:
                    near=[num[k_] for k_ in yy if k_ in num and yy[k_]<yy[t[1]]-.06];NR=np.isin(L0,near);m_=Z[t[1]]|(hullfill(Z[t[1]])&NR);b_=I.box('dressed',v);sz=[q['z'] for q in O['parts'].values() if q['item']==t[1] and q['view']=='side'];row=lambda z_:int(np.clip((b_[3]-z_)/(b_[3]-b_[2])*m_.shape[0],0,m_.shape[0]-1));ys_=np.flatnonzero(m_.any(1));lowest=row(min(q[0] for q in sz)) # what goes on lower behind nearer things keeps its width
                    x_=np.flatnonzero(m_[max(ys_[-1]-8,ys_[0]):ys_[-1]+1].any(0))
                    if lowest>ys_[-1]+4: m_[ys_[-1]:lowest+1,x_[0]:x_[-1]+1]|=NR[ys_[-1]:lowest+1,x_[0]:x_[-1]+1]
                    Z[t[1]]=m_
        L0=np.load(f'{d}/{v}1.npy')
        for t in T: # thick hair goes on behind the face and the ears that are seen between it
            if t[3].split()[0]=='mass' and t[1] in Z and Z[t[1]].any():
                tp=lambda M_:np.flatnonzero(M_.any(1))[0];over=[num[q[1]] for q in T if q[1] in num and q[1]!=t[1] and q[3].split()[0] in('solid','turned','round') and (L0==num[q[1]]).any() and tp(L0==num[q[1]])<tp(L0==num[t[1]])-.04*L0.shape[0]] # but not in front of a hat that rises out of it
                Z[t[1]]=Z[t[1]]|(hullfill(Z[t[1]])&(L0>0)&~np.isin(L0,over))
        for t_ in T:
            if num.get(t_[1]) in HF and t_[1] in Z: Z[t_[1]]=closed(Z[t_[1]])
        if v=='side': # the trunk goes on straight up inside a head that is a figure of its own, it does not step back under the chin
            aw=[num[t_[1]] for t_ in T if t_[1] in num and t_[3].split()[0]=='away' and 'round' in t_[3].split()];top=np.flatnonzero(np.isin(L0,aw).any(1)) if aw else []
            if len(top):
                yb=top[-1]
                for t_ in T:
                    if t_[3].split()[0]!='round' or t_[1] not in Z or not Z[t_[1]].any(): continue
                    M_=Z[t_[1]];ys=np.flatnonzero(M_.any(1))
                    if not ys[0]<yb<ys[-1]-20: continue
                    r=np.flatnonzero(M_[min(yb+4,ys[-1])])
                    if not len(r): continue
                    x0=r[0]
                    for y in range(yb+4,ys[0]-1,-1):
                        q_=np.flatnonzero(M_[y])
                        if len(q_) and x0<q_[-1]: M_[y,int(x0):q_[-1]+1]=True
                        x0+=.35 # a little inside the head
                    Z[t_[1]]=M_
        SKC={}
        for t_ in T if n.endswith('_head') and LIM is None else (): # a head under a hat one looks into (a bell): as wide as it is seen, never as wide as the hat, and the skull closes in a curve inside it
            f_=t_[1];k_=t_[3].split()
            if k_[0] not in('round','human','anime') or f_ not in Z or 'on' in k_ or not Z[f_].any() or v=='back' or not any('bell' in q[3].split() and f_ in L_[q[1]] for q in T if q[1] in L_): continue
            own=np.isin(L0,[num[f_]]+[num[q[1]] for q in T if q[1] in num and f_ in L_[q[1]]+([f_] if 'grown' in q[3].split() and f'on {f_}' in q[3] else []) and q[3].split()[-1]!='away' and (q[3].split()[0] in('lidded','eyeballs','paint','flat','raised') or 'grown' in q[3].split() or v!='front' and q[3].split()[0]=='solid' and (L0==num[q[1]]).sum()<.25*(L0==num[f_]).sum())]);ys=np.flatnonzero(own.sum(1)>4)
            if len(ys)<20: continue
            b_=I.box('dressed',v);dot=abs(b_[3]-b_[2])/L0.shape[0];lo_=np.full(L0.shape[0],np.nan);hi_=lo_.copy()
            for y in ys: x=np.flatnonzero(own[y]);lo_[y],hi_[y]=x[0],x[-1]
            sz_=np.flatnonzero((L0==num[f_]).any(1));half_=ys[(ys<(sz_[0]+sz_[-1])/2+.1*np.ptp(sz_))];wide=int(half_[np.argmax((hi_-lo_)[half_])]) if len(half_) else int(ys[0])
            if v=='front': w_=(hi_[wide]-lo_[wide])/2*dot;SK=(w_,b_[3]-(wide+.5)*dot+1.35*w_)
            elif not SK: continue
            crown=(b_[3]-SK[1])/dot;l0,h0=lo_[wide],hi_[wide]
            if v=='side': h0=max(h0,l0+2.7*SK[0]/dot)
            X_=np.arange(L0.shape[1]);R2=np.zeros(L0.shape,bool)
            for y in range(max(int(crown),0),ys[-1]+1):
                if y<=wide: e=np.sqrt(max(1-((wide-y)/max(wide-crown,1))**2.4,0));c_=(l0+h0)/2;l_,h_=c_-e*(h0-l0)/2,c_+e*(h0-l0)/2
                else: l_,h_=np.interp(y,ys,lo_[ys]),np.interp(y,ys,hi_[ys])
                if v=='side' and y>wide: h_=max(h_,h0-(y-wide)*(h0-h_)/max(.75*SK[0]/dot,1)) # the back of the head runs down to the neck
                if v=='side' and y<=wide: # the brow is where the face is seen; only above that the skull curves back freely
                    yt=ys[0]+max(4,int(.04*len(ys)));lt=float(np.median(lo_[ys[(ys>=yt)&(ys<yt+9)]])) if ((ys>=yt)&(ys<yt+9)).any() else l0
                    l_=float(np.interp(y,ys,lo_[ys])) if y>=yt else lt+((lt+h0)/2-lt)*(1-np.sqrt(max(1-((yt-y)/max(yt-crown,1))**2.4,0)))
                R2[y]=(X_>=l_)&(X_<=h_)
            Z[f_]=closed((R2&(L0>0))|(own&Z[f_]))
            hb_=[num[q[1]] for q in T if q[1] in num and 'bell' in q[3].split() and f_ in L_[q[1]]];SKC={f_:np.isin(L0,hb_)&~Z[f_]} # against the hat this outline is the real one
        if v!='side' and not n.endswith('_head'): # an arm half hidden by a scarf, a bag, a shield is not as wide as what hides it: the other arm, mirrored, shows how wide
            b_=I.box('dressed',v);w_=L0.shape[1];u_=b_[0]+(np.arange(w_)+.5)/w_*(b_[1]-b_[0]);j_=((-u_-b_[0])/(b_[1]-b_[0])*w_).astype(int);in_=(j_>=0)&(j_<w_);gr=max(2,int(.016/abs((b_[1]-b_[0])/w_)))
            for t_ in T:
                if t_[1] not in Z or t_[1] not in num or t_[3].split()[0] not in('round','solid','hand') or 'bust' in t_[3] or 'away' in t_[3].split(): continue
                M_=Z[t_[1]];se=L0==num[t_[1]];mid=np.abs(u_)<.04
                if not se.any() or M_[:,mid].any(): continue
                mir=np.zeros_like(M_);mir[:,in_]=M_[:,j_[in_]];mir=RO.edt(mir)<=gr
                for sd in(u_>0,u_<0):
                    s_=se&sd[None];h_=M_&~se&sd[None]
                    if s_.sum()<200 or h_.sum()<.1*s_.sum() or (s_&mir).sum()<.8*s_.sum(): continue # held in another way than the other arm
                    bad=h_&~mir
                    if bad.sum()>.04*s_.sum(): M_=M_&~bad;print(f'  {t_[1]}: what hides it in the {v} picture is wider than the other side, cut to match',flush=True)
                Z[t_[1]]=M_
        for t_ in T: # a few stray dots far from the thing itself would stretch it
            M_=Z.get(t_[1])
            if M_ is None or not M_.any() or t_[3].split()[0] in('studs','strands','mass','paint','rod','cage','coil','beads'): continue
            R_=runs(M_);sz_=[sum(c-b for _,b,c in r) for r in R_];top_=max(sz_)
            if len(R_)>1:
                M_=M_.copy()
                bx=lambda r:(r[0][0],r[-1][0],min(b for _,b,_c in r),max(c for *_b,c in r));big_=[bx(r) for r,z_ in zip(R_,sz_) if z_>.2*top_];dt_=1.02*L0.shape[0]/2.;limb_=t_[3].split()[0] in('round','legs','hand') or t_[3].startswith('human hand')
                off_=lambda r:(lambda q:min(max(b_[0]-q[1],q[0]-b_[1],b_[2]-q[3],q[2]-b_[3],0) for b_ in big_))(bx(r))/dt_ # how far it lies from the thing itself
                for r,z_ in zip(R_,sz_):
                    if z_<.004*top_ or limb_ and z_<.03*top_ and off_(r)>.03:
                        for y,b,c in r: M_[y,b:c]=False
                Z[t_[1]]=M_
        for a_,p_ in list(O['parts'].items()): # a speck that was swept away is no part any more
            if p_['view']==v and p_['map']==1 and p_['item'] in Z and Z[p_['item']].any() and any(q_['item']==p_['item'] and q_['view']==v and b_!=a_ and q_['area']>50*p_['area'] for b_,q_ in O['parts'].items()):
                for r in runs(Lseen==p_['label']):
                    if [int(r[0][0]),int(r[0][1])]==p_['seed']:
                        if not any(Z[p_['item']][y,b:c].any() for y,b,c in r): O['parts'].pop(a_)
                        break
        for t_ in T:
            if num.get(t_[1]) in CUT and t_[1] in Z: Z[t_[1]+'|c']=CUT[num[t_[1]]]
            elif t_[1] in SKC and t_[1] in Z: Z[t_[1]+'|c']=SKC[t_[1]];Z[t_[1]+'|b']=np.ones((1,1),bool)
        for g_ in sorted({t[0] for t in T if t[0]>1}): # what a second map shows by itself: its area as it is seen, small gaps closed
            p2=f'{d}/{v}{g_}.npy'
            if not os.path.exists(p2): continue
            L2=np.load(p2)
            if L2.shape!=Lseen.shape: continue
            for i_,t in enumerate([t for t in T if t[0]==g_],1):
                if t[1] in Z or t[3].split()[0] not in('round','legs','bell','hand','solid') or not (L2==i_).any(): continue
                Z[t[1]]=closed(L2==i_);Z[t[1]+'|t']=np.zeros(L2.shape,D.dtype)
        if not n.endswith('_head'): # an arm or a sleeve under a cape ends at the shoulder, a little above where it is last seen: it does not fill the cape up to the neck
            for c_ in T:
                w_=c_[3].split()
                if 'bell' not in w_ or 'on' not in w_: continue
                for b_ in L_.get(c_[1],[]):
                    if b_ not in num or b_ not in Z or next(q for q in T if q[1]==b_)[3].split()[0]!='round': continue
                    F_=np.load(f'{d}/front1.npy');i_,j_=np.nonzero(F_==num[b_]);bx=I.box('dressed','front')
                    if len(i_)<50: continue
                    u_=bx[0]+(j_+.5)/F_.shape[1]*(bx[1]-bx[0]);bv=I.box('dressed',v)
                    if (np.abs(u_)<.05).mean()>.01 or not((u_<0).mean()>.1 and (u_>0).mean()>.1): continue # it lies in the middle: a body, no pair of arms
                    zt_=bx[3]-(i_.min()+.5)/F_.shape[0]*(bx[3]-bx[2])+.035;r_=int((bv[3]-zt_)/(bv[3]-bv[2])*Z[b_].shape[0])
                    if r_>0 and Z[b_][:r_].any(): Z[b_]=Z[b_].copy();Z[b_][:r_]=False
        np.savez_compressed(f'{d}/under-{v}.npz',**Z)
    if not n.endswith('_head') and all(os.path.exists(f'{d}/under-{v}.npz') for v in('front','back')): # an arm wholly behind a shield: the front picture shows only the other one, the back picture has both
        f_,k_=[dict(np.load(f'{d}/under-{v}.npz')) for v in('front','back')];new=False
        for t in T:
            if t[3].split()[0] not in('round','solid','hand') or 'on' in t[3].split() or t[1] not in k_: continue
            only_=not any(p['item']==t[1] and p['view'] in('front','side') for p in O['parts'].values()) and k_[t[1]].any()
            if t[1] not in f_:
                if not only_: continue
                sh=next(iter(f_.values())).shape;f_[t[1]]=np.zeros(sh,bool);f_[t[1]+'|t']=np.zeros(sh,np.float32)
            A_,N_=f_[t[1]],k_[t[1]];a,b=I.box('dressed','front'),I.box('dressed','back');h,w=A_.shape;hb,wb=N_.shape;x=a[0]+(np.arange(w)+.5)/w*(a[1]-a[0]);xb=b[0]+(np.arange(wb)+.5)/wb*(b[1]-b[0])
            if only_ and not A_.any(): # seen in the back picture alone: the hand that holds a shield
                z=a[3]-(np.arange(h)+.5)/h*(a[3]-a[2]);A_=N_[np.ix_(np.clip(((b[3]-z)/(b[3]-b[2])*hb).astype(int),0,hb-1),np.clip(((x-b[0])/(b[1]-b[0])*wb).astype(int),0,wb-1))];f_[t[1]]=A_;new=True;continue
            for sg in(1,-1):
                S_,O_=xb*sg>.04,xb*sg<-.04;nb=N_[:,S_].sum()
                if A_[:,x*sg>0].sum()>.05*max(A_[:,x*sg<0].sum(),1) or not nb or N_[:,np.abs(xb)<.04].sum()>.1*nb or not .4<nb/max(N_[:,O_].sum(),1)<2.5: continue
                z=a[3]-(np.arange(h)+.5)/h*(a[3]-a[2]);i=np.clip(((x-b[0])/(b[1]-b[0])*wb).astype(int),0,wb-1);j=np.clip(((b[3]-z)/(b[3]-b[2])*hb).astype(int),0,hb-1)
                A_=A_|(N_[np.ix_(j,i)]&(x*sg>.04)[None]);f_[t[1]]=A_;new=True
        if new: np.savez_compressed(f'{d}/under-front.npz',**f_)
    for t in T: # thick hair that hangs lower behind the neck than the front picture shows
        if t[3].split()[0]!='mass' or not all(os.path.exists(f'{d}/under-{v}.npz') for v in('front','back')): continue
        f_,k_=[dict(np.load(f'{d}/under-{v}.npz')) for v in('front','back')]
        if t[1] not in f_ or t[1] not in k_: continue
        for A_,B_,v,o_ in((f_,k_,'front','back'),(k_,f_,'back','front')):
            L0=np.load(f'{d}/{v}1.npy');M=A_[t[1]];N_=B_[t[1]];a,b=I.box('dressed',v),I.box('dressed',o_);h,w=M.shape;x=a[0]+(np.arange(w)+.5)/w*(a[1]-a[0]);z=a[3]-(np.arange(h)+.5)/h*(a[3]-a[2]);i=((x-b[0])/(b[1]-b[0])*N_.shape[1]).astype(int);j=((b[3]-z)/(b[3]-b[2])*N_.shape[0]).astype(int);ok=((i>=0)&(i<N_.shape[1]))[None]&((j>=0)&(j<N_.shape[0]))[:,None]
            A_[t[1]]=M|(N_[np.ix_(np.clip(j,0,N_.shape[0]-1),np.clip(i,0,N_.shape[1]-1))]&ok&(L0>0))
        np.savez_compressed(f'{d}/under-front.npz',**f_);np.savez_compressed(f'{d}/under-back.npz',**k_)
def I_alpha(I,v,sh):
    a=I.img('dressed',v)[...,3];h,w=sh;return a[np.ix_(((np.arange(h)+.5)*a.shape[0]/h).astype(int),((np.arange(w)+.5)*a.shape[1]/w).astype(int))]>.5
def inset(M,D,px,A=None):
    """the body below a layer: its outline moved in by the thickness of what lies on it, all round, so that a skull under hair stays round"""
    t=np.nan_to_num(D);E=np.pad(M,1);B=M&~(E[:-2,1:-1]&E[2:,1:-1]&E[1:-1,:-2]&E[1:-1,2:]);o=M.copy()
    if A is not None: # only where it borders on the background: beside an arm nobody sees where it ends
        N=~A
        for r in(1,2,2): N=N|np.roll(N,r,0)|np.roll(N,-r,0)|np.roll(N,r,1)|np.roll(N,-r,1)
        B&=N
    for v in np.unique(np.round(t[B],2)):
        r=int(round(v/px))
        if v<.004 or r<1: continue
        S_=B&(np.round(t,2)==v);y,x=np.where(S_);c=np.zeros(M.shape,np.float32);yy,xx=np.mgrid[-r:r+1,-r:r+1];K_=(yy*yy+xx*xx<=r*r).astype(np.float32);sh=(M.shape[0]+2*r,M.shape[1]+2*r);H=np.fft.irfft2(np.fft.rfft2(S_.astype(np.float32),sh)*np.fft.rfft2(K_,sh),sh)[r:r+M.shape[0],r:r+M.shape[1]];o&=~(H>.5)
    o|=M&(D==0) # bare skin beside the layer is where it is seen
    return o if o.sum()>M.sum()*.25 else M
def closed(M):
    """holes that do not reach the outside are filled"""
    o=np.zeros((M.shape[0]+2,M.shape[1]+2),bool);o[0]=o[-1]=True;o[:,0]=o[:,-1]=True;f=np.pad(~M,1,constant_values=True)
    while True:
        n0=int(o.sum())
        for ax in(0,1):
            for r in(1,-1):
                for _ in range(8): o|=np.roll(o,r,ax)&f
        if int(o.sum())==n0: return M|~o[1:-1,1:-1]
def hullfill(M):
    """the convex area round a mask"""
    P_=[]
    for y in np.flatnonzero(M.any(1)): x=np.flatnonzero(M[y]);P_+=[(int(x[0]),int(y)),(int(x[-1]),int(y))]
    P_=sorted(set(P_));cr=lambda o,a,b:(a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0]);o=np.zeros_like(M)
    if len(P_)<3: return M
    def half(Q):
        h=[]
        for q in Q:
            while len(h)>1 and cr(h[-2],h[-1],q)<=0: h.pop()
            h.append(q)
        return h[:-1]
    H=half(P_)+half(P_[::-1]);lo=np.full(M.shape[0],1e9);hi=np.full(M.shape[0],-1e9)
    for a,b in zip(H,H[1:]+H[:1]):
        k=abs(b[1]-a[1])+1
        for i in range(k): y=a[1]+(b[1]-a[1])*i//max(k-1,1);x=a[0]+(b[0]-a[0])*i/max(k-1,1);lo[y]=min(lo[y],x);hi[y]=max(hi[y],x)
    X=np.arange(M.shape[1])[None];return (X>=lo[:,None])&(X<=hi[:,None])
def whole(I,name):
    """item.f, item.fL ...: the whole area of an item, also where things lie on it"""
    a,_,k=name.partition('.')
    if not k or k[-1].isdigit(): return None
    v=dict(f='front',s='side',b='back')[k[0]];p=f'{I.d}/map/under-{v}.npz'
    if not os.path.exists(p): return None
    Z=I.c.setdefault(('U',v),None) or I.c.__setitem__(('U',v),dict(np.load(p))) or I.c['U',v]
    if a not in Z or not Z[a].any(): return None
    M,D=Z[a],Z[a+'|t'];q_=('I',v,a)
    if q_ not in I.c: b=I.box('dressed',v);I.c[q_]=inset(M,D,abs(b[3]-b[2])/M.shape[0],I_alpha(I,v,M.shape))
    M=I.c[q_]
    if k[1:] in('L','R'): a0,a1=I.box('dressed',v)[:2];x=a0+(np.arange(M.shape[1])+.5)/M.shape[1]*(a1-a0);M=M&((x>0) if k[1:]=='L' else (x<0))[None]
    return M,D,v
def sight(I,v,items,rim=False):
    """1 where this picture shows one of these items, 0 where something else hides them"""
    k=('S',v,tuple(items),rim)
    if k not in I.c:
        Q=[whole(I,f'{i}.{v[0]}') for i in items];Q=[q[0] for q in Q if q];M=np.any(Q,0) if Q else np.zeros((4,4),bool);p_=f'{I.d}/map/{v}1.npy'
        if Q and os.path.exists(p_): # what stands off in front of them hides them
            T=[t for t in table(os.path.basename(I.d)) if t[0]==1];L=np.load(p_);H=np.isin(L,[i for i,t in enumerate(T,1) if t[3].split()[0] in('solid','plate','hand','ring','glasses',*RO.KINDS) and t[1] not in items]);own=whole(I,f'{items[-1]}.{v[0]}');M=M&~(H&~own[0] if own else H)
        if rim and Q:
            b_=beside(I,v,items)
            if b_ is not None and b_.shape==M.shape:
                M=M&~b_
                if v!='side': # round the rim of the body the front and the back still have their say
                    o_=M.copy();A_=~I_alpha(I,v,M.shape)|b_;N_=A_.copy()
                    for r_ in(1,2,3,4,5): N_|=np.roll(A_,r_,1)|np.roll(A_,-r_,1)
                    for s_ in(1,-1):
                        c_=M
                        for _ in range(int(.04*M.shape[0]/2)): c_=np.roll(c_,s_,1)&N_;o_|=c_
                    M=o_
        M=M.astype(np.float32)
        for _ in range(3):
            for ax in(0,1): M=(np.roll(M,1,ax)+2*M+np.roll(M,-1,ax))/4
        I.c[k]=M
    M=I.c[k];a0,a1,b0,b1=I.box('dressed',v);h,w=M.shape
    return lambda u,z:np.where((u>min(a0,a1))&(u<max(a0,a1)),M[np.clip(((b1-z)/(b1-b0)*h).astype(int),0,h-1),np.clip(((u-a0)/(a1-a0)*w).astype(int),0,w-1)],0.)
from pairs import twins
import rods as RO
def edge_on(O,a,also=False):
    """is this the narrow side of something another picture shows better: it stands at the rim of the figure here, and not there"""
    Q=O['parts'];p=Q[a]
    if a in twins(O): return True
    if p.get('rim',0)<.12: return False
    for q in Q.values():
        if q['item']!=p['item'] or (q['view']=='side')==(p['view']=='side'): continue
        m=(min(p['z'][1],q['z'][1])-max(p['z'][0],q['z'][0]))/(max(p['z'][1],q['z'][1])-min(p['z'][0],q['z'][0]))
        if m>.45 and q.get('rim',0)<.12: return True
    return False
def groups(O):
    """for every item: has it a left and a right half, or is it one thing"""
    o={}
    for it in O['items']:
        f=[p for p in O['parts'].values() if p['item']==it and p['view']!='side'];big=max([p['area'] for p in f],default=0);f=[p for p in f if p['area']>big*.12];l=any(p['u'][0]>-.01 for p in f);r=any(p['u'][1]<.01 for p in f);mid=any(p['u'][0]<-.012 and p['u'][1]>.012 for p in f);o[it]='pair' if l and r and not mid else 'left' if l and not mid else 'right' if r and not mid else 'one'
    return o
def ballish(I,name):
    """how much of an ellipse an item fills in one picture, 1 = it is one"""
    try: M=mask(I,name,(),False,.01)[0]
    except ValueError: return 0.
    y,x=np.nonzero(M);h,w=np.ptp(y)+1,np.ptp(x)+1;Y,X=np.mgrid[:h,:w];E=((X+.5)/w*2-1)**2+((Y+.5)/h*2-1)**2<1;Q=M[y.min():y.max()+1,x.min():x.max()+1];return float((E&Q).sum()/(E|Q).sum())
def hexa(c): return '#'+''.join(f'{int(round(float(np.clip(q,0,1))*255)):02X}' for q in c)
def colours(I,it,O):
    """middle, dark and light tone of an item in the pictures"""
    k_=('colours',it)+tuple(sorted(a for a,p in O['parts'].items() if p['item']==it))
    if k_ not in I.c: I.c[k_]=colours_(I,it,O)
    return I.c[k_]
def colours_(I,it,O):
    X=[]
    for v in VIEWS:
        k=[a for a,p in O['parts'].items() if p['item']==it and p['view']==v]
        if not k: continue
        M=mask(I,k,holes=True)[0];im=I.img('dressed',v);h,w=M.shape;c=im[np.ix_(((np.arange(h)+.5)*im.shape[0]/h).astype(int),((np.arange(w)+.5)*im.shape[1]/w).astype(int))];X.append(c[M&(c[...,3]>.9)][:,:3])
    X=[x_ for x_ in X if len(x_)];X=np.concatenate(X) if X else np.full((1,3),.5);l=X@[.3,.59,.11];q=np.quantile(l,[.08,.3,.7,.95]);t=lambda a,b:np.median(X[(l>=a)&(l<=b)],0);return hexa(t(q[1],q[2])),hexa(t(-1,q[0])),hexa(t(q[3],9))
def clothes(I,O,T,kinds,lies,G):
    """what ends open: {bell: (its trim, None)}, {trim: ('bell' or 'hem', what it runs along)}, {hands that come out of a bell sleeve: the sleeve}"""
    import cloth as CL
    B={};R={};H={};has=lambda it,v:any(p['item']==it and p['view']==v for p in O['parts'].values());on_=lambda x:[q for q in kinds if kinds[q][0] in('raised','flat') and x in lies[q] and q in G]
    for it,k in kinds.items():
        if 'bell' not in k: continue
        if not has(it,'front'): continue
        c=[q for q in on_(it) if 'trim' in kinds[q]] or [q for q in on_(it) if kinds[q][0]=='raised' and lies[q]==[it]]
        ring=[q for q in c if G[it]=='pair' and (CL.seen_into(I,q,'front',1) or CL.seen_into(I,q,'front',-1))]
        if ring: c=ring
        elif G[it]=='pair' and has(it,'back') and has(it,'side') and any(G.get(q)=='one' for q in lies[it]) and not any(p['item']==it and p['view']=='back' and p['u'][0]<.03 and p['u'][1]>-.03 for p in O['parts'].values()): # a cape covers the middle of the back, two sleeves never do
            k.remove('bell');print(f'  "{it}": two sleeves, their openings can not be seen into: built as closed round sleeves with the trim as a cuff');continue
        elif G[it]=='pair' and not any(G.get(q)=='one' for q in lies[it]): # a cape that a beard cuts in two is one thing: it lies on the trunk
            raise ValueError(f'"{it}" is a bell, a wide sleeve one looks into, but no trim runs round its opening in the maps. Add a line for the band at its end:  cuffs | cloth | trim .012 on {it} | the band round the opening of both sleeves   (then ./map). Is there no opening to look into? Then the kind of "{it}" is: round')
        elif not has(it,'side'): raise ValueError(f'"{it}" is a bell, but the side map does not show it. Write: raised .03 on X')
        B[it]=(c[0] if c else None,'pair' if ring else 'one')
        if c: R[c[0]]=('bell',it)
        if ring:
            for q in kinds:
                if kinds[q][0]=='hand' and G.get(q)=='pair': H[q]=it
    for it,k in kinds.items():
        if it in R or it not in G or k[0]!='raised' or 'away' in k: continue
        x=lies[it][0] if lies[it] else None;good=x in kinds and x in G and G[x]=='one' and kinds[x][0]=='round' and not {'bell','cut','away'}&set(kinds[x]) and len(lies[it])==1 and has(it,'side') and has(x,'side')
        big_=lambda q,v:(lambda l:[p for p in l if p['area']>.15*max(e['area'] for e in l)])([p for p in O['parts'].values() if p['item']==q and p['view']==v] or [dict(area=0)]) if has(q,v) else [];z=lambda q,v:[p['z'] for p in big_(q,v)];u=lambda q,v:[p['u'] for p in big_(q,v)] # specks say nothing
        def low(v): # it is the lower end of the thing, as wide as the thing is there
            a,b=z(it,v),z(x,v)
            if not a or not b: return False
            wide=lambda q:max(e[1] for e in u(q,v))-min(e[0] for e in u(q,v));return max(e[1] for e in a)<min(e[0] for e in b)+.45*(max(e[1] for e in b)-min(e[0] for e in b)) and min(e[0] for e in a)<sorted(e[0] for e in b)[0]+.05 and wide(it)>.8*wide(x)
        if good and low('front') and low('side') and not any(l=='hem' and y==x for l,y in R.values()): R[it]=('hem',x)
        elif 'trim' in k and good and not low('front'): R[it]=('belt',x)
        elif 'trim' in k and G[it]=='pair' and x in G and G[x]=='pair' and kinds[x][0]=='round': R[it]=('cuff',x)
        elif 'trim' in k: raise ValueError(f'"{it}" is a trim on "{x}", but it does not run round the lower end of one thing in the front and the side map. Anything else that lies on it: raised {next((q for q in k if q.replace(".","",1).isdigit()),".012")} on {x}. Round the opening of a wide sleeve: make the sleeve a bell')
    for it,k in kinds.items(): # said, not done: the list is yours
        if it in G and k[0]=='round' and 'bell' not in k and G[it]=='pair':
            c=[q for q in on_(it) if kinds[q][0]=='raised' and sum(CL.seen_into(I,q,v,s) for v,s in(('front',1),('front',-1),('side',0)))>1]
            if c: print(f'  LOOK: one sees into the open end of "{it}" ("{c[0]}" is a ring there). A wide sleeve: write the kind  bell  for "{it}" and  trim .012 on {it}  for "{c[0]}"')
    return B,R,H
def draft(n):
    """a first make.py with every item in its place"""
    I=P.Pics(n);O=json.load(open(I.d+'/parts.json'));T=table(n);G=groups(O);has=lambda it,v:any(p['item']==it and p['view']==v for p in O['parts'].values());o=["import sys;sys.path.insert(0,'lib')","from words import *",'# every item is measured from the pictures. Change numbers here, add pieces, run it again','']
    AN_={t[1]:t[3].split()[0] for t in T if t[3].split()[0] in('anime','animeeyes','lashes','animebrows','animehair','locks','ribbon','ornament')}
    if not AN_ and os.path.exists(f'{P.HERE}/work/{n}_head/parts.txt') and any(t[3].split()[0]=='anime' for t in table(n+'_head')): AN_={'':'body'} # the body of a drawn head is drawn too
    for _,it,like,kind,words,_,_ in T:
        a,b,c=colours(I,it,O)
        if AN_.get(it) in('anime','lashes','animebrows'): # drawn skin is one clean flat colour, lines and lashes too
            import anime as AN
            h_=AN.head(I,O,lambda *x:None);q_=a if AN_[it]=='animebrows' else hexa(h_.skincol if AN_[it]=='anime' else h_.lashcol);o.append(f"mat({it!r:12},{like!r:10},{q_!r},{q_!r},{q_!r},{'all=True' if AN_[it]=='anime' else 'picture=False'})")
            if AN_[it]=='anime': q_=hexa(h_.ink);o.append(f"mat({it+' lines'!r:12},'plain',{q_!r},{q_!r},{q_!r},picture=False)")
        elif AN_.get(it) in('animehair','locks','ribbon','ornament'): o.append(f"mat({it!r:12},{like!r:10},{a!r},{a!r},{a!r},all=True)")
        elif it in AN_: o.append(f"mat({it!r:12},{like!r:10},'#F6EEEC','#F6EEEC','#F6EEEC',all=True)")
        else: o.append(f"mat({it!r:12},{like!r:10},{a!r},{b!r},{c!r})")
    o.append('');kinds={t[1]:t[3].split() for t in T};lies={it:(k[k.index('on')+1].split(',') if 'on' in k else []) for it,k in kinds.items()};ROUND=('round','legs')
    order=[t for t in order_(T) if t in G]
    seen_f={p['item'] for p in O['parts'].values() if p['view']!='side'}
    for it in [t for t in order if t not in seen_f]: print(f'  WRONG: no picture from the front or the back shows any "{it}" in the maps, it is left out. New in parts.txt? Run ./map {n}. Never visible from there? Take the line out')
    order=[t for t in order if t in seen_f]
    W={t[1]:t for t in T}
    def beyond(it,part,up): # does another body come above or below it: then it goes a little way into that one
        Z=whole(I,part);M=Z[0];xs=np.flatnonzero(M.any(0))[::3];c=0;A=I_alpha(I,'front',M.shape)
        for x in xs: y=np.flatnonzero(M[:,x]);r=(y[0]-6 if up else y[-1]+6);c+=0<=r<M.shape[0] and A[r,x]
        if c<=len(xs)*.4: return 0.
        L0=np.load(f'{I.d}/map/front1.npy');nm=[t[1] for t in T if t[0]==1];N=np.isin(L0,[i for i,q in enumerate(nm,1) if q!=it and q in kinds and kinds[q][0] in ROUND]);cy=np.flatnonzero(M.any(1));yy=np.arange(M.shape[0])[:,None];N=N&((yy<cy.mean()) if up else (yy>cy.mean()));r=max(3,int(.012*M.shape[0]/2))
        def fat(m):
            for ax in(0,1):
                a_=np.cumsum(np.pad(m.astype(np.int32),[(r+1,r) if k==ax else (0,0) for k in(0,1)]),ax);m=(np.take(a_,np.arange(2*r+1,a_.shape[ax]),ax)-np.take(a_,np.arange(0,a_.shape[ax]-2*r-1),ax))>0
            return m
        if it not in nm: return .03 # listed in a second map
        me=M&(L0==nm.index(it)+1);B_=np.argwhere(me&fat(N))
        if len(B_)<40: return .03
        side_=B_[:,1]>M.shape[1]/2;B_=B_[side_] if side_.mean()>=.5 else B_[~side_] # of two halves one is enough
        c_=B_.mean(0);t_=np.linalg.svd(B_-c_,full_matrices=False)[2][0];n_=np.array([-t_[1],t_[0]]);ln=np.ptp((B_-c_)@t_)
        def broad(m): q_=np.argwhere(m)-c_;a_=q_@t_;a_=a_[(np.abs(q_@n_)<2.5*r)&(np.abs(a_)<ln)];return np.ptp(np.quantile(a_,[.01,.99])) if len(a_)>40 else 0.
        a_,b_=broad(me),broad(N);return 0. if b_ and a_>b_*1.05 else .03 # the wider one ends where it is seen to end, the narrower one goes on inside it
    def rise(it): # the side picture shows it going on higher, behind something the front picture shows
        z=lambda v:max([p['z'][1] for p in O['parts'].values() if p['item']==it and p['view']==v],default=None);a,b=z('front'),z('side');return round(min(b-a,.4),3) if a and b and b-a>.05 and not any(it in l_ and kinds[k_][0] in('raised','mass','flat') for k_,l_ in lies.items()) else 0.
    def ones_(it):
        Q=[(a,p_) for a,p_ in O['parts'].items() if p_['item']==it];S_=sorted([(sum(p_['z']),a) for a,p_ in Q if p_['view']=='side'],reverse=True)
        for neg in(False,True):
            F_=sorted([(sum(p_['z']),a) for a,p_ in Q if p_['view']=='front' and (sum(p_['u'])<0)==neg],reverse=True)
            if len(F_)>1 and len(F_)==len(S_) and all(abs(x[0]-y[0])<.3 for x,y in zip(F_,S_)): return neg,[(x[1],y[1]) for x,y in zip(F_,S_)]
    def sole_(it,o): # the boots or feet above it
        top=lambda q:[p_['z'] for p_ in O['parts'].values() if p_['item']==q and p_['view']=='front'];zt=max(z[1] for z in top(it));b=[q for q in kinds if q!=it and kinds[q][0] in('round','solid') and top(q) and min(z[0] for z in top(q))<zt+.06 and max(z[1] for z in top(q))>zt+.03]
        return [z for q in b for z in(q+' L',q+' R',q) if any(l.startswith(f"pc('{z}'") for l in o)]
    def heel_(it,o):
        F_=[p_ for p_ in O['parts'].values() if p_['item']==it and p_['view']=='front'];S_=[p_ for p_ in O['parts'].values() if p_['item']==it and p_['view']=='side']
        if n.endswith('_head') or not F_ or not S_ or min(p_['z'][0] for p_ in S_)>.03: return False
        big=max(p_['area'] for p_ in F_);zf=max(p_['z'][1] for p_ in F_ if p_['area']>.3*big);zs=max(p_['z'][1] for p_ in S_);return zs<.3 and zs>zf+.045 and zs>1.7*zf and bool(sole_(it,o))
    def sides_(it,a): # one arm hangs in front, the other behind a shield: which spots of the side picture are this arm. None: they cannot be told apart, or need not be
        F_=lambda h:[p_['z'] for p_ in O['parts'].values() if p_['item']==it and p_['view']=='front' and (sum(p_['u'])>0)==(h=='L')];S_={k_:p_ for k_,p_ in O['parts'].items() if p_['item']==it and p_['view']=='side'}
        if len(S_)<2 or not F_('L') or not F_('R'): return None
        in_=lambda z,h:max((min(z[1],y[1])-max(z[0],y[0]) for y in F_(h)),default=0)/max(z[1]-z[0],1e-6);d={k_:in_(p_['z'],'L')-in_(p_['z'],'R') for k_,p_ in S_.items()};L_,R_=[k_ for k_ in d if d[k_]>.5],[k_ for k_ in d if d[k_]<-.5]
        big=max(p_['area'] for p_ in S_.values())
        if not any(S_[k_]['area']>.5*big for k_ in L_+R_): return None
        me,no=(L_,R_) if a=='L' else (R_,L_)
        return me or [k_ for k_ in d if k_ not in no] or None
    def along_(it,a): # what else belongs to this arm: what lies on it, and what it goes on into at both ends
        F_=lambda q:[p_ for p_ in O['parts'].values() if p_['item']==q and p_['view']=='front' and (sum(p_['u'])>0)==(a=='L')];me=F_(it);r=[]
        if not me: return r
        z0,z1=min(p_['z'][0] for p_ in me),max(p_['z'][1] for p_ in me);x0,x1=min(min(map(abs,p_['u'])) for p_ in me),max(max(map(abs,p_['u'])) for p_ in me)
        for q in kinds:
            if q==it or G[q]!='pair' or kinds[q][0] not in('round','hand','raised','flat') or not F_(q): continue
            big=max(F_(q),key=lambda p_:p_['area']);y0,y1=big['z'];mx=abs(sum(big['u']))/2
            if it in lies[q] and big['area']>.15*max(p_['area'] for p_ in me) or kinds[q][0] in('round','hand') and y0<z1+.05 and y1>z0-.05 and x0-.12<mx<x1+.12 and not(y0<.3): r.append(q)
        return r
    def grown(it): # what is one with it
        r=[]
        def snout_(g_): # a nose: about as deep as it is wide, not a disc
            w_=lambda v:max([p_['u'][1]-p_['u'][0] for p_ in O['parts'].values() if p_['item']==g_ and p_['view']==v] or [0]);rd=[ballish(I,g_+v) for v in('.f','.s')];return ',soft=1' if n.endswith('_head') and min(rd)>.9 else ',snout=True' if n.endswith('_head') and w_('side') and w_('front')<1.5*w_('side') else ''
        for g_ in order:
            if 'grown' in kinds[g_] and lies[g_][0]==it:
                k_=kinds[g_][0];n_=next((float(x) for x in kinds[g_][1:] if x.replace('.','',1).isdigit()),.03 if k_ in ROUND else .06);u_=max(beyond(g_,g_+'.f',True),rise(g_));r.append((g_,f"body('{g_}.f'{f',up={u_}' if u_ else ''}{',behind=True' if rise(g_) else ''}{',down=.03' if beyond(g_,g_+'.f',False) else ''},melt={n_})" if k_ in ROUND else f"solid('{g_}.f',melt={n_}{snout_(g_)})" if k_=='solid' else ''));r+=grown(g_)
        return r
    BELL,TRIM,HOLD=clothes(I,O,T,kinds,lies,G);OVER={}
    for h_,(k_,x_) in TRIM.items(): # a band that runs down over the hem lies on the hem too
        if k_!='hem' or x_ not in order or h_ not in order: continue
        order.remove(h_);order.insert(order.index(x_)+1,h_);zt_=max(p['z'][1] for p in O['parts'].values() if p['item']==h_ and p['view']=='front' and p['area']>.15*max(q['area'] for q in O['parts'].values() if q['item']==h_ and q['view']=='front'))
        for q in order:
            if q!=h_ and lies[q]==[x_] and kinds[q][0] in('raised','flat') and 'trim' not in kinds[q] and any(p['item']==q and p['view'] in('front','back') and p['z'][0]<zt_-.02 for p in O['parts'].values()): OVER.setdefault(q,[]).append(h_)
    def over_legs(it): # a jacket or a jumper that simply ends over the trousers: its hem is one clean line all round, not level steps
        hd_=n.endswith('_head')
        if hd_: # a hat or a cap that ends over hair and face: its brim may slant, and nothing of it hangs down beside the eyes
            T1=[t[1] for t in T if t[0]==1]
            if kinds[it][0]!='round' or it not in T1 or 'cut' in kinds[it] or W[it][2] in('skin','hair','fur') or any(k_[0]=='turned' for k_ in kinds.values()): return False
            lg=[q for q in T1 if q!=it and (W[q][2] in('skin','hair','fur') or kinds[q][0] in('mass','strands','human') or kinds[q][0]=='round' and it not in lies[q])]
            for v,least in(('front',.7),('side',.6)):
                p_=f'{I.d}/map/{v}1.npy'
                if not os.path.exists(p_): return False
                L=np.load(p_);M=L==T1.index(it)+1;x=np.flatnonzero(M.sum(0)>4)
                if len(x)<20: return False
                y=L.shape[0]-1-M[::-1][:,x].argmax(0);e_=L[np.minimum(y+4,L.shape[0]-1),x]
                if np.isin(e_,[T1.index(q)+1 for q in lg]).mean()<least: return False
            return True
        if kinds[it][0]!='round' or 'cut' in kinds[it] or W[it][2] not in('cloth','cotton','felt','knit','leather') or lies[it]: return False
        rgb=lambda q:np.array([int(colours(I,q,O)[0][i:i+2],16) for i in(1,3,5)])/255.;T1=[t[1] for t in T if t[0]==1];lg=[q for q in kinds if kinds[q][0]=='legs' and q in T1 and (W[q][2]!=W[it][2] or np.abs(rgb(q)-rgb(it)).max()>=.16)]
        if not lg or it not in T1: return False
        for v,least in(('front',.55),('side',.4)):
            p_=f'{I.d}/map/{v}1.npy'
            if not os.path.exists(p_): return False
            L=np.load(p_);M=L==T1.index(it)+1;x=np.flatnonzero(M.sum(0)>4)
            if len(x)<20: return False
            y=L.shape[0]-1-M[::-1][:,x].argmax(0);k=np.isin(L[np.minimum(y+4,L.shape[0]-1),x],[T1.index(q)+1 for q in lg])
            if k.mean()<least: return False
        return True
    def rim_(it,a): # its lower end is an edge with a band along it
        h=next((q for q,(k_,x_) in TRIM.items() if k_=='hem' and x_==it),None)
        if not h and not a and over_legs(it): return f",open_of='{it}',rim='{it}',more=[]"
        if not h or a: return ''
        return f",open_of='{it}',rim='{h}',more={[q for q in kinds if it in lies[q] and q!=h and kinds[q][0] in('raised','flat')]!r}"
    for it in order:
        if it=='rest': continue # 'everything else' of a second map is no thing of its own
        if it in BELL or it in TRIM or it in HOLD: o.append(f'# {W[it][4]}')
        if it in BELL:
            tr,two_=BELL[it];o+=[f"pc('{it}{b}','{it}',[bell('{it}',{tr!r},{h_!r},under={lies[it]!r})],item='{it}',outline=False,step=.004)" for h_,b in ((('L',' L'),('R',' R')) if two_=='pair' else (('',''),))];continue
        if it in TRIM:
            k_,x_=TRIM[it]
            if k_=='cuff': o+=[f"pc('{it}{b}','{it}',[cuff('{it}',{[x_]!r},'{h_}',{next((float(x) for x in kinds[it] if x.replace('.','',1).isdigit()),.016)})],item='{it}',outline=False,step=.004)" for h_,b in(('L',' L'),('R',' R'))];continue
            nu=next((float(x) for x in kinds[it] if x.replace('.','',1).isdigit()),.012)
            o+=[f"pc('{it}','{it}',[hem('{x_}',{nu}{',belt='+repr(it) if k_=='belt' else ''})],item='{it}',outline=False,step=.004)"] if k_ in('hem','belt') else [f"pc('{it}{b}','{it}',[belltrim('{x_}','{it}',{round(max(nu*.6,.005),4)},{h_!r},under={lies[x_]!r})],item='{it}',outline=False,step=.004)" for h_,b in ((('L',' L'),('R',' R')) if BELL[x_][1]=='pair' else (('',''),))]
            continue
        if it in HOLD:
            o+=[f"pc('{it}{b}','{it}',[forearm(solid('{it}.f{h_}'),{HOLD[it]!r},{BELL[HOLD[it]][0]!r},{h_!r})],item='{it}',outline=False,step=.004)" for h_,b in(('L',' L'),('R',' R'))];continue
        if kinds[it][0]=='away': # the head figure brings it; what of the neck lies below that stays here
            hp=f'{P.HERE}/work/{n}_head/figure-pictures.json';zh=json.load(open(hp)).get('seat',{}).get('at',[0,0,9])[2] if os.path.exists(hp) else 9;zq_=[(k_,p) for k_,p in O['parts'].items() if p['item']==it and p['view']=='front'];far_=[k_ for k_,p in zq_ if min(abs(p['u'][0]),abs(p['u'][1]))>.2 and p['u'][0]*p['u'][1]>0 and p['z'][1]<zh-.05 and p['area']>300];zz_=[p['z'][0] for k_,p in zq_ if k_ not in far_] # a neck is in the middle
            if far_ and zh<3: print(f'  WRONG: {", ".join(far_)} has the colour of "{it}" but lies far from the head (hands? feet?). Give it a line of its own in parts.txt, e.g.  hands | skin | hand | both hands without the cuffs   and run ./map {n}')
            hn_=neck_(n,O,T) if 'round' in kinds[it] and 'on' not in kinds[it] and zh<3 else None # the head figure left its neck away and a collar covers it here: then it is missing
            if hn_ and not(zz_ and min(zz_)<zh): o+=[f'# the neck under the collar',f"pc('{it}','{it}',[tube([[{hn_[0]},{hn_[1]},{hn_[2]}],[{hn_[0]},{hn_[1]},{hn_[3]}]],{hn_[4]})],item='{it}',outline=False)"];continue
            if 'round' in kinds[it] and zz_ and min(zz_)<zh<3:
                try: I.rings(dict(part=f'{it}.f',side=f'{it}.s' if any(p['item']==it and p['view']=='side' for p in O['parts'].values()) else None,z=[round(min(zz_)-.03,3),round(zh+.012,3)],calm=3.,picture='dressed'))
                except ValueError: continue # a collar hides all of the neck below the head figure
                o+=[f'# {W[it][4]}: the part below the head figure',f"pc('{it}','{it}',[body('{it}.f',z=[{round(min(zz_)-.03,3)},{round(zh+.012,3)}])],item='{it}')"]
            continue
        if 'grown' in kinds[it]: continue
        k,*w=kinds[it];fr=",views=['front']" if 'front' in w else '';on=lies[it];num=next((float(x) for x in w if x.replace('.','',1).isdigit()),None);g=G[it];o.append(f'# {W[it][4]}')
        if k in('flat','raised') and not n.endswith('_head'): # a layer runs on where the layer under it ends: it also lies on what that one lies on
            on=list(on)
            for q in on:
                if kinds[q][0] in('flat','raised'): on+=[z for z in lies.get(q,()) if z not in on and z!=it]
        un_=[t[1] for t in T if t[1]!=it and kinds[t[1]][0] in('flat','raised') and lies[t[1]]==[it] and 'away' not in kinds[t[1]]] if k in('flat','raised') and not n.endswith('_head') else [];UN=f',under={un_!r}' if un_ else ''
        if k=='ball': on=on+[x for q in on if kinds[q][0]=='beads' for x in lies[q] if x not in on] # the big pearl of a string sits in a gap of the string: what the string lies on carries it
        if k in RO.KINDS: on=[q for q in on if 'away' not in kinds[q]] # what the head figure brings is not here to lie on: it hangs free
        ON=[z for q in on for z in ([q+' L',q+' R'] if (G[q]=='pair' and kinds[q][0] in('round','solid','hand',*RO.KINDS)) else [q])]
        ON=[z for q in ON for z in ([q+' L',q+' R'] if not any(l.startswith(f"pc('{q}'") for l in o) and any(l.startswith(f"pc('{q} L'") for l in o) and any(l.startswith(f"pc('{q} R'") for l in o) else [q])] # a pair of cuffs is made as two pieces
        ON=[z for z in ON if any(l.startswith(f"pc('{z}'") for l in o)] or ON # what the head figure brings is no piece here
        ON=ON+OVER.get(it,[])
        halves=[('L',' L'),('R',' R')] if g=='pair' else [('','')]
        skin=lambda q,b_:next((z for z in(f'{q}{b_}',q) if any(l.startswith(f"pc('{z}'") for l in o)),None) # its piece, if it is there already
        rgb_=lambda q:np.array([int(colours(I,q,O)[0][i:i+2],16) for i in(1,3,5)])/255.
        same=[q for q in kinds if q!=it and W[q][2]==W[it][2] and (W[it][2]=='skin' or np.abs(rgb_(q)-rgb_(it)).max()<.16) and kinds[q][0]=='round' and 'away' not in kinds[q]];mid_=[q for q in same if any(p['item']==q and p['view']=='front' and p['u'][0]<-.05<.05<p['u'][1] for p in O['parts'].values())] # trunk with the same skin
        def up_(it): # the head that stands on it hides its upper end
            z=lambda q:[p['z'] for p in O['parts'].values() if p['item']==q and p['view']=='front'];me=z(it);H=[q for q in kinds if 'away' in kinds[q] and kinds[q][1:2]!=['on'] and q!=it and me and z(q) and max(a_[1] for a_ in me)-.02<max(a_[1] for a_ in z(q)) and min(a_[0] for a_ in z(q))<max(a_[1] for a_ in me)+.03 and min(a_[0] for a_ in me)<min(a_[0] for a_ in z(q))]
            return f",into='{H[0]}.f'" if H else ''
        if 'board' in w and not all(any(q['item']==it and q['view']==v_ for q in O['parts'].values()) for v_ in('front','side')): w=[x for x in w if x!='board']
        if k=='pot' and len(halves)>1: k='solid' # two of them, left and right
        if k in('round','solid') and heel_(it,o): # a high heel, an arched sole: only the side picture shows it. Its outline there, as wide as the boot above it
            zt_=max(p_['z'][1] for p_ in O['parts'].values() if p_['item']==it and p_['view']=='side');bx=[z for z in sole_(it,o)]
            for a,b in halves:
                bt=[z for z in bx if z.endswith(b) or z[-2:] not in(' L',' R')];us=[u for p_ in O['parts'].values() if p_['view']=='front' and p_['item'] in {z[:-2] if z[-2:] in(' L',' R') else z for z in bt} and p_['z'][0]<zt_ for u in p_['u'] if not a or (sum(p_['u'])>0)==(a=='L')]
                o.append(f"pc('{it}{b}','{it}',[heel('{it}.s',[{round(min(us)-.02,3)},{round(max(us)+.02,3)}],{bt!r},{round(zt_,3)})],item='{it}',step=.0035)")
            continue
        if k=='round' and 'cut' in w: o+=[f"pc('{it}{b}','{it}',[cutout('{it}.f{a}'{up_(it)})],item='{it}',step=.004)" for a,b in halves]
        elif k in ROUND:
            if k=='legs': # one thing above the crotch, two below it
                M=whole(I,f'{it}.f')[0];a0,a1,b0,b1=I.box('dressed','front');h_,w_=M.shape;cx=int((0-a0)/(a1-a0)*w_);ys=np.flatnonzero(M.any(1));A_=I_alpha(I,'front',M.shape);mid=A_[:,max(cx-2,0):cx+3].any(1);cr=ys[0]+int(np.argmax(~mid[ys[0]:ys[-1]])) if (~mid[ys[0]:ys[-1]]).any() else ys[-1];in_=np.flatnonzero(M[:,max(cx-2,0):cx+3].any(1));cr=min(cr,in_[-1]+1) if len(in_) and ys[-1]-in_[-1]>.25*len(ys) else cr;zc=round(float(b1-(b1-b0)*cr/h_),3);zt,zb=round(float(b1-(b1-b0)*ys[0]/h_),3),round(float(b1-(b1-b0)*(ys[-1]+1)/h_),3);f=f'{it}.f';u=beyond(it,f,True);d=beyond(it,f,False);sm=f',calm={num}' if num else ''
                bd=[t[1] for t in T if t[1]!=it and kinds[t[1]][0]=='round' and any(l.startswith(f"pc('{t[1]}'") for l in o) and any(p['item']==t[1] and p['view']=='front' and p['u'][0]<0<p['u'][1] and p['z'][0]<zt<p['z'][1] for p in O['parts'].values())];tb=f"body('{f}',z=[{round(zc+.02,3)},{zt}],up={max(u,.1)},round_end=True,down=.05{sm})";jo=bd and bd[0] in mid_;jn=(lambda x:f"join_to({x},'{bd[0]}')") if jo else (lambda x:x);tb=f"tuck({tb},'{bd[0]}',{round(zt-.45*(zt-zb),3)})" if bd else tb;tb=jn(tb) if jo else tb # the top goes up inside the body
                lg=','.join(jn(f"body('{f}',x={x_},z=[{zb},{round(zc+.10,3)}],down={d}{sm})") for x_ in('[0,.7]','[-.7,0]'))
                if jo and zc+.10>zt: lg=','.join(jn(f"tuck(body('{f}',x={x_},z=[{zb},{round(max(zt,zc+.03),3)}],up=.06,round_end=True,down={d}{sm}),'{bd[0]}',{round(zt-.012,3)})") for x_ in('[0,.7]','[-.7,0]')) # short legs: no ledge round the hips
                ow=[q for q in kinds if kinds[q][0]=='open' and not lies[q]] # under the skirt of a coat
                if ow: wi=lambda x:f"within({x},'{ow[0]}')";tb=wi(tb);lg=','.join(wi(jn(f"body('{f}',x={x_},z=[{zb},{round(zc+.10,3)}],down={d}{sm})")) for x_ in('[0,.7]','[-.7,0]'))
                o.append(f"pc('{it}','{it}',[{tb},{lg}],melt=.08,item='{it}')");continue
            for a,b in halves:
                f=f'{it}.f'+('' if k=='legs' else a);u=max(beyond(it,f,True),rise(it));d=beyond(it,f,False);gr=grown(it)
                ld=[(g_,f"lids('{g_}')") for g_ in order if kinds[g_][0]=='lidded' and lies[g_][:1]==[it]];gr=[g_ for g_ in gr if g_[1].startswith('body(')]+ld+[g_ for g_ in gr if not g_[1].startswith('body(')] if ld else gr # sockets and lids come before the nose
                sd_=max((a_ for a_,p_ in O['parts'].items() if p_['item']==it and p_['view']=='side'),key=lambda a_:O['parts'][a_]['area'],default=None)
                if a and sd_: # a leg of several pieces one above the other (corks between caps): all of them count, not the largest one alone
                    q_=[p_ for p_ in O['parts'].values() if p_['item']==it and p_['view']=='side' and p_['area']>.3*O['parts'][sd_]['area']];f_=[p_ for p_ in O['parts'].values() if p_['item']==it and p_['view']=='front' and (sum(p_['u'])>0)==(a=='L') and p_['area']>.3*O['parts'][sd_]['area']]
                    if len(q_)>1 and len(f_)>1 and all(min(x_['z'][1],y_['z'][1])<max(x_['z'][0],y_['z'][0])+.01 for i_,x_ in enumerate(q_) for y_ in q_[:i_]) and max(sum(p_['u'])/2 for p_ in q_)-min(sum(p_['u'])/2 for p_ in q_)<.08: sd_=f'{it}.s'
                if a and k=='round' and sd_ and not n.endswith('_head'): # a pair that leans: arms, sleeves
                    import depth as DP
                    wf_,ws_=max((DP.way(I,f'{it}.f{h_}') for h_,_ in halves),key=lambda e:min(e[3],2.5)),DP.way(I,sd_);so_=sides_(it,a);droop_=False
                    if not so_ and a=='R': # the side picture shows the right one too, behind the body, held out to the front: that is the one that tells its depth
                        for tr_ in [q for q in kinds if kinds[q][0]=='round' and q!=it and 'away' not in kinds[q]]:
                            FA_=farside(I,tr_);fa_=[x_ for x_,p in O['parts'].items() if p['item']==it and p['view']=='side' and p['map']==1 and FA_[min(p['seed'][0],FA_.shape[0]-1),min(p['seed'][1],FA_.shape[1]-1)]]
                            if fa_:
                                fa_=max(fa_,key=lambda x_:O['parts'][x_]['area']);p=O['parts'][fa_];fr_=[q for q in O['parts'].values() if q['item']==it and q['view']=='front' and sum(q['u'])<0]
                                if fr_ and p['area']>.2*O['parts'][sd_]['area'] and p['z'][1]-p['z'][0]>.5*(max(q['z'][1] for q in fr_)-min(q['z'][0] for q in fr_)): so_=fa_;z0_,z1_=min(q['z'][0] for q in fr_),max(q['z'][1] for q in fr_);droop_=any(kinds[q['item']][0] in('hand','human') and q['item']!=it and q['view']=='front' and sum(q['u'])<0 and q['area']>300 and sum(q['z'])/2>z0_+.6*(z1_-z0_) for q in O['parts'].values() if q['item'] in kinds) # the hand is held up, the cloth hangs far below it
                                break
                    in_=[q for q in along_(it,a) if kinds[q][0]=='hand' and W[q][2]==W[it][2] or kinds[q][0]=='round' and any(p['item']==q and r_['item']==it and p['view']==r_['view']=='front' and sum(p['z'])>sum(r_['z']) for p in O['parts'].values() for r_ in O['parts'].values())];in_=f',into={in_!r}' if in_ else ''
                    cu_=[q for q in kinds if q!=it and kinds[q][0] in('raised','flat') and lies.get(q)==[it]];un_=f',under={cu_!r}' if cu_ else ''
                    li_=f"limb('{f}',{so_ or sd_!r},up={max(u,.02)},down={max(d,.04)},along={along_(it,a)!r}{in_}{un_})";tr_=skin(mid_[0],'') if mid_ else None;li_=f"droop('{f}','{so_}')" if droop_ else li_;li_=f"join_to({li_},'{tr_}')" if tr_ else li_
                    if max(wf_[2],ws_[2] if ws_[3]>1.25 else 0)>14 and wf_[2]<65 and wf_[3]>1.2 and min(p_['z'][0] for p_ in O['parts'].values() if p_['item']==it)>.12: o.append(f"pc('{it}{b}','{it}',[{li_}{''.join(','+g_[1] for g_ in gr if g_[1])}],item='{','.join([it]+[g_[0] for g_ in gr])}',step=.004)");continue
                if not a and k=='round' and any(kinds[q][0]=='turned' for q in kinds): # the crown of a hat goes down to its brim at every place
                    import cloth as CL
                    cr_=CL.crown(I,it)
                    if cr_: num_=f',calm={num}' if num else '';o.append(f"pc('{it}','{it}',[standing(body('{f}'{f',up={u}' if u else ''}{num_}),'{cr_[0]}',{round(cr_[1],3)})],item='{it}',step=.004)");continue
                o.append(f"pc('{it}{b}','{it}',[body('{f}'"+(',bust=True' if 'bust' in w and k=='round' and not a else '')+(f",x=[{0 if a=='L' else -.7},{.7 if a=='L' else 0}]" if k=='legs' else '')+(f',up={u}' if u else '')+(f',down={d}' if d else '')+(f',calm={num}' if num else '')+rim_(it,a)+f"){''.join(','+g_[1] for g_ in gr if g_[1])}],item='{','.join([it]+[g_[0] for g_ in gr if g_ not in ld])}',step={'.0035' if ld or max(p_['z'][1]-p_['z'][0] for p_ in O['parts'].values() if p_['item']==it)<.42 else '.005'})")
        elif k=='human': # a real human head fitted to the pictures; nose, lips, ears and neck belong to it: 'grown paint on' it
            bd_=.0 if not any(kinds[x][0] in('raised','mass') and 'beard' in x for x in kinds) else .025
            o.append(f"pc('{it}','{it}',[human('{'woman' if 'woman' in kinds[it] else 'man'}',beard={bd_}){'' if any(k_[0]=='eyeballs' for k_ in kinds.values()) else ',eyeballs()'}],item='{','.join([it]+[g_[0] for g_ in grown(it)])}',step=.004,bend=False)")
        elif k in RO.KINDS: o+=RO.draft(I,O,it,k,halves,ON,num)
        elif k=='pot' and len(halves)<2: o.append(f"pc('{it}','{it}',[pot('{it}')],item='{it}',outline=False{',bend=False' if it=='face' else ''},step=.004)")
        elif k=='turned':
            for a_,b in halves:
                u_=beyond(it,f'{it}.f{a_}',True) and .09;q_=[p_ for p_ in O['parts'].values() if p_['item']==it and p_['view'] in('front','side')];wide_=bool(q_) and all(p_['u'][1]-p_['u'][0]>1.6*(p_['z'][1]-p_['z'][0]) for p_ in q_ if p_['area']>=.5*max(e['area'] for e in q_ if e['view']==p_['view']))
                o+=[f"pc('{it}{b}','{it}',[turned('{it}.f{a_}'{f',up={u_}' if u_ else ''})],item='{it}'{',outline=False' if wide_ else ''}{',bend=False' if it=='face' else ''},step=.004)"]
        elif k=='anime': o+=[f"pc('{it}','{it}',[anime()],picture='animeskin',views=['front'],step=.004,bend=False,outline=False)",f"pc('{it} lines','{it} lines',[anime('lines')],step=.0016,outline=False)"]
        elif k=='animeeyes': import anime as AN;AN.eyepicture(I,O);o.append(f"pc('{it}','{it}',[anime('eyes')],picture='animeeyes',views=['front'],step=.004,outline=False)")
        elif k in('animeears','animehair'): vw_=",views=['side']" if k=='animeears' else '';im_=f",item='{it}'" if k=='animeears' else ",picture='animelocks'";o.append(f"pc('{it}','{it}',[anime('{k[5:]}')]{im_}{vw_},step=.004,outline=False)")
        elif k in('locks','ribbon','ornament'): o.append(f"pc('{it}','{it}',[loose('{it}')],picture='animelocks-{it}',step=.004,outline=False)")
        elif k=='open': o.append(f"pc('{it}','{it}',[loose('{it}')],item='{it}'{'' if on else ',outline=False'},step=.004)")
        elif k=='lining': o.append(f"pc('{it}','{it}',[loose('{it}')],step=.004,outline=False)")
        elif k=='animebrows': o.append(f"pc('{it}','{it}',[anime('brows')],step=.0022,outline=False)")
        elif k=='lashes': o.append(f"pc('{it}','{it}',[anime('lashes')],step=.0022,outline=False)")
        elif k=='eyeballs': o.append(f"pc('{it}','{it}',[eyeballs()],item='{it}',views=['front'],step=.004)")
        elif k=='lidded': o.append(f"pc('{it}','{it}',[eyeball('{it}',{ON[0]!r})],item='{it}',views=['front'],step=.0035)")
        elif k=='glasses': o.append(f"pc('{it}','{it}',glasses('{it}',{ON!r}),item='{it}',outline=False,step=.0024)")
        elif k=='solid' and on and not any(q['item']==it and q['view']=='side' for q in O['parts'].values()): o.append(f"pc('{it}','{it}',layer({ON!r},'{it}',{num or .02},puff=.016,views='fb'),item='{it}',step=.004)") # not seen from the side: lies on what is below
        elif k=='solid' and not n.endswith('_head') and (lambda c:c and min(p_['z'][0] for p_ in c)<.03 and max(p_['z'][1] for p_ in c)<.2)([p_ for p_ in O['parts'].values() if p_['item']==it and p_['view']=='front']) and sole_(it,o):
            zt_=max(p_['z'][1] for p_ in O['parts'].values() if p_['item']==it and p_['view']=='front')
            sd_=[p_ for x_,p_ in O['parts'].items() if p_['item']==it and p_['view']=='side' and p_['map']==1];hl_=max([p_['z'][1] for p_ in sd_] or [0]);un_=lambda b:[z for z in sole_(it,o) if z.endswith(b) or z[-2:] not in(' L',' R')]
            if len(halves)==2 and len(sd_)==1 and hl_>1.35*zt_ and hl_<.2: # its heel is higher than the front picture can show
                s_=next(x_ for x_,p_ in O['parts'].items() if p_ is sd_[0]);fr_=lambda a:[u for p_ in O['parts'].values() if p_['item']==it and p_['view'] in('front','back') for u in p_['u'] if (sum(p_['u'])>0)==(a=='L')]
                o+=[f"pc('{it}{b}','{it}',[heel('{s_}',{[round(min(fr_(a))-.01,3),round(max(fr_(a))+.01,3)]},{un_(b)!r},{round(hl_,3)})],item='{it}',step=.004)" for a,b in halves];continue
            o+=[f"pc('{it}{b}','{it}',[sole(solid('{it}.f{a}'),{[z for z in sole_(it,o) if z.endswith(b) or z[-2:] not in(' L',' R')]!r},{round(zt_,3)})],item='{it}',step=.004)" for a,b in halves]
        elif k=='solid' and not on and not any(q['item']==it and q['view'] in('front','side') for q in O['parts'].values()) and any(q['item']==it for q in O['parts'].values()): o.append(f"pc('{it}','{it}',[cushion('{it}.f')],item='{it}',step=.004)") # seen from behind alone
        elif k=='solid' and not on and not any(q['item']==it and q['view']=='side' for q in O['parts'].values()): raise ValueError(f'"{it}" is not seen in the side picture, so nobody knows how far forward it sits. Say in parts.txt what it lies on: {it} | ... | solid on THE THING BEHIND IT')
        elif k=='solid' and g=='pair' and ones_(it): # several of them on each side (claws): each one from its own place in both pictures, else every front one is crossed with every side one
            m_,q_=ones_(it);o+=[f"pc('{it}{b}','{it}',[{','.join(f'dict(solid({x!r},{y!r}){chr(44)}{e})' for x,y in q_)}],item='{it}',step=.004)" for b,e in((' L','flip=True' if m_ else 'flip=False'),(' R','flip=False' if m_ else 'flip=True'))]
        elif 'board' in w: o.append(f"pc('{it}','{it}',[hang('{it}.f',thick={num or .03},board=True)],item='{it}',step=.003)")
        elif k=='hand' and 'human' in w and g=='pair': sx_='woman' if any('woman' in q_ for q_ in kinds.values()) or 'woman' in w else 'man';o+=[f"pc('{it} {b_}','{it}',[human_hand('{it}','{b_}'{'' if sx_=='man' else chr(44)+'sex='+repr(sx_)})],item='{it}',step=.003)" for b_ in 'LR']
        elif k in('solid','hand'):
            ar_=lambda b_:next((skin(q,b_) for q in same if k=='hand' and G[q]=='pair' and q not in mid_ and skin(q,b_) and any(abs(p['z'][0]-r_['z'][1])<.06 for p in O['parts'].values() for r_ in O['parts'].values() if p['item']==q and r_['item']==it and p['view']==r_['view']=='front')),None)
            def ha_(a,b,sd): h_=f"solid('{it}.f{a}'{sd})";return f"join_to({h_},'{ar_(b)}',.03)" if ar_(b) else h_
            my=lambda i_:(lambda c:sum(c)/len(c) if c else 0.)([sum(q['u'])/2 for q in O['parts'].values() if q['item']==i_ and q['view']=='side']);behind=bool(on) and my(it)>my(on[0])+.06;sd=(lambda c:f",'{it}.s1'" if g=='pair' and c('front')==2 and c('side')>1 else '')(lambda v:sum(1 for q in O['parts'].values() if q['item']==it and q['view']==v));o+=[f"pc('{it}{b}','{it}',[{ha_(a,b,sd)}],item='{it}',step=.004)" for a,b in halves]
        elif k=='hang':
            vw_='f' if any(p_['item']==it and p_['view']=='front' for p_ in O['parts'].values()) else 'b';o.append(f"pc('{it}','{it}',[hang('{it}.{vw_}',thick={num or .02})],item='{it}',step=.004)")
        elif k in('flat','raised','ring') and on and 'human' in kinds[on[0]] and kinds[on[0]][0]=='hand' and G[on[0]]=='pair' and (lambda P_,H_:P_ and max(p['z'][1]-p['z'][0] for p in P_)<.07 and max(p['z'][1] for p in P_)<max(p['z'][1] for p in H_)-.3*(max(p['z'][1] for p in H_)-min(p['z'][0] for p in H_)))([p for p in O['parts'].values() if p['item']==it],[p for p in O['parts'].values() if p['item']==on[0]]): # rings on the fingers of a human hand
            sx_='woman' if any('woman' in q_ for q_ in kinds.values()) else 'man';o+=[f"pc('{it} {b_}','{it}',[finger_rings('{it}','{on[0]}','{b_}',{min(num or .006,.012)}{'' if sx_=='man' else chr(44)+'sex='+repr(sx_)})],item='{it}',step=.0022)" for b_ in 'LR' if any(p['item']==it and (p['view']=='side' or (sum(p['u'])>0)==(b_=='L')) for p in O['parts'].values())]
        elif k in('flat','raised') and 'strap' in w: # a true band along its middle line, with clean edges
            st_=RO.straps(I,it,num or .012,ON)
            if not st_: raise ValueError(f'"{it}": the front and the back map show no long band. Leave out the word: strap')
            o.append(f"pc('{it}','{it}',[{','.join(st_)}],item='{it}',outline=False,step=.003)")
        elif k in('flat','raised') and 'both' in w: # seen straight on in two pictures: one lies in front, one on the side
            sk_=[a_ for a_,p_ in O['parts'].items() if p_['item']==it and p_['view']=='side' and (p_.get('rim',0)>.12 or p_['z'][1]-p_['z'][0]<.03 or a_ in twins(O))];sd_=[a_ for a_,p_ in O['parts'].items() if p_['item']==it and p_['view']=='side' and a_ not in sk_] # the same leaf in both pictures is one leaf
            for vw_,nm_ in(('f',it),('s',it+' side'))[:2 if sd_ else 1]: o.append(f"pc('{nm_}','{it}',layer({ON!r},'{it}',{num or .012}{',puff='+str(round(num*.8,3)) if k=='raised' and num else ''},views='{vw_}'{',skip='+repr(sk_) if vw_=='s' and sk_ else ''}),item='{it}',views=['{'front' if vw_=='f' else 'side'}'],step=.004)")
        elif k=='paint' and 'grown' not in w and not(n.endswith('_head') and any(ON[0] in lies[x] and ('grown' in kinds[x] or kinds[x][0] in('lidded','eyeballs','solid','glasses','anime','animeeyes','lashes','raised','flat')) for x in order)) and any(f"item='{q}'" in l for q in ON for l in o): # printed on: no piece at all, the paint of what it is printed on goes on over it
            o[:]=[l.replace(f"item='{q}'",f"item='{q}',printed={[it]!r}",1) if l.startswith('pc(') and f"item='{q}'" in l and 'printed=' not in l else l.replace("printed=[",f"printed=[{it!r}, ",1) if l.startswith('pc(') and f"item='{q}'" in l else l for l in o for q in [ON[0]]]
        elif k in('flat','raised','paint'):
            CU_=",views=['front','back']" if any('cut' in kinds[g_] for g_ in lies[it]) and k!='paint' else '' # on a flat figure the side picture does not paint the layer: it would print its knot or its line a second time
            FR_=",views='f'" if fr else '';o.append(f"pc('{it}','{it}',layer({ON!r},'{it}',{num or (.012 if k=='flat' else .004 if k=='paint' else .03)}{UN}{',drape=.03' if 'drape' in w else ''}{',puff='+str(round((num or .03)*(1.8 if n.endswith('_head') and W[it][2]=='hair' and not fr and 'front' not in w else .8),3)) if k=='raised' else ''}{FR_}{',bare=True' if n.endswith('_head') and 'on' in w and any(kinds[g_][0]=='solid' and 'grown' in kinds[g_] for o_ in lies[it] for g_ in order if lies[g_][:1]==[o_]) else ''}),item='{it}'{fr or CU_},step=.004)")
        elif k=='mass':
            import re # a hat or helmet that is built already: hair never stands in front of it where the picture shows the hat
            for x_ in re.findall(r"^pc\('([^']+)'",'\n'.join(o),re.M):
                b_=re.sub(' [LR]$','',x_)
                if x_ not in ON and kinds.get(b_,['?'])[0] in('round','solid') and max([q['z'][1]-q['z'][0] for q in O['parts'].values() if q['item']==b_] or [0])>=.3: ON=ON+[x_]
            o.append(f"pc('{it}','{it}',[mass('{it}',{ON!r}{(',strands=True'+(',fold=1.' if W[it][2] in ('plain','paper') else '')) if 'strands' in w else ''})],item='{it}',step=.004)")
        elif k=='ring': o.append(f"pc('{it}','{it}',hoops('{it}'),item='{it}',step=.003)")
        elif k=='plate':
            import loops as LO
            Q_={a_:p for a_,p in O['parts'].items() if p['item']==it};tw=twins(O);wd=lambda p:p['u'][1]-p['u'][0];lp=[];gone=[]
            def fits_(q):
                try: return LO.fits(I,q,T)
                except (IndexError,ValueError,ZeroDivisionError,np.linalg.LinAlgError): print(f'  NOTE: {q} is no closed loop that can be measured. If it is a wrong spot in the map: drop {q}',flush=True);return None
            for a_,b_ in LO.halves(Q_):
                ft=fits_(a_+'+'+b_)
                if ft: lp.append(f"loop('{a_}+{b_}',{ON!r},{ft})");gone+=[a_,b_];print(f'  {a_}+{b_}: the two sides of one closed loop {2*ft[2]:.3f} x {2*ft[3]:.3f}, bar {2*ft[6]:.3f}')
            for a_,p in Q_.items():
                if a_ in tw or a_ in gone: continue
                ov=[(b_,q) for b_,q in Q_.items() if (q['view']=='side')!=(p['view']=='side') and (min(p['z'][1],q['z'][1])-max(p['z'][0],q['z'][0]))/(max(p['z'][1],q['z'][1])-min(p['z'][0],q['z'][0]))>.6]
                if any(wd(q)*.7>wd(p) for _,q in ov): continue # another picture shows it better
                ft=fits_(a_)
                if not ft: continue
                sd_=[1,-1] if p['view']=='side' and sum(1 for _,q in ov if q['view']=='front')!=1 else [1 if p['view']!='side' or sum(ov and next(q for _,q in ov if q['view']=='front')['u'] or [1])>0 else -1]
                lp+=[f"loop('{a_}',{ON!r},{ft}{',flip=True' if s_<0 else ''})" for s_ in sd_];gone.append(a_)
                print(f'  {a_}: a closed loop {2*ft[2]:.3f} x {2*ft[3]:.3f}, bar {2*ft[6]:.3f}')
            for g_ in [z for z in gone if Q_[z]['view']!='side']: # the same ring seen from the side is no second one
                gone+=[b_ for b_,q in Q_.items() if q['view']=='side' and b_ not in gone and (sum(q['u'])<0)==(Q_[g_]['view']=='front') and (min(Q_[g_]['z'][1],q['z'][1])-max(Q_[g_]['z'][0],q['z'][0]))>.3*(q['z'][1]-q['z'][0])]
            o.append(f"pc('{it}','{it}',"+(f"[{','.join(lp)}]+" if lp else '')+f"plates({ON!r},'{it}',{num or .02}{f',skip={gone!r}' if gone else ''}),item='{it}'{',outline=False' if lp else ''},step=.0022)")
        elif k=='studs' and any(p['item']==it and p['view']=='front' and any(q_['item'] in on and q_['view']=='front' and p['u'][1]-p['u'][0]>.8*(q_['u'][1]-q_['u'][0]) and min(p['u'][1],q_['u'][1])-max(p['u'][0],q_['u'][0])>.7*(q_['u'][1]-q_['u'][0]) and p['z'][1]-p['z'][0]<.6*(p['u'][1]-p['u'][0]) for q_ in O['parts'].values()) for p in O['parts'].values()): raise ValueError(f'"{it}" goes all the way round "{on[0]}", as wide as it is: that is no stud. A band: raised {num or .02} on {on[0]}. A string of pearls or beads: raised {num or .02} on {on[0]} too (the picture paints the pearls), and the few large ones that hang free: an item of their own, ball on {on[0]}')
        elif k=='studs': o.append(f"pc('{it}','{it}',studs({ON!r},'{it}',{num or .008}),item='{it}',step=.0022)")
        else: raise ValueError(f'"{it}": there is no kind "{k}". Kinds: hang on X (cloth that hangs free), board (shield, blade, sign: stiff and thin), cutout, round, turned (hat, bottle), pot (pot, bowl, bell, teapot body: upright, made on a lathe), rod (handle, spout, wire arm, pipe, tail), cage (whisk, bird cage), disc on X (round lid, button), ball on X (bead, knob), coil on X (wound wire, spring), legs, solid, hand, flat on X, raised on X, bell (wide sleeve one looks into, shoulder cape), trim on X (band along the end of X: hem, trim of a bell, stiff cuff), mass on X (thick smooth hair or fur), strands on X (wavy hair with loose ends, long beards with pointed locks), plate on X, studs on X, ring on X (hangs free), glasses on X, lidded on X (eyes with lids), paint on X; for a drawn (anime) head: anime, animeeyes on face, lashes on face, animebrows on face, animeears on face, animehair on face; for loose things on a drawn head: locks on hair (ponytail, bun), ribbon on X, ornament on X; for cloth that hangs open: open (skirt of a coat, cloak), lining on X')
    for it in [q for q in order if kinds[q][0]=='away' and q in W]: # bare skin of the chest that goes on into the neck of the head figure: up there the picture's own neck is its paint, no guess
        for i_,l in enumerate(o):
            m_=__import__("re").search(r"printed=\[([^\]]*)\]",l) if l.startswith('pc(') else None
            if m_ and 'mass' not in kinds[it] and any(W[q][2]==W[it][2] for q in __import__('re').findall(r"'([^']+)'",m_[1]) if q in W): o[i_]=l.replace('printed=[',f'printed=[{it!r}, ',1)
    for it in [q for q in order if 'coat' in kinds[q] and kinds[q][0]=='round']: # the front edges of an open coat
        inn_=[q for q in order if kinds[q][0]=='paint' and it in lies[q]];op_=next((q for q in order if kinds[q][0]=='open'),None);sa_=[q for q in order if kinds[q][0] in('raised','flat') and it in lies[q] and 'strap' not in kinds[q] and any(p['item']==q and p['view']=='front' and p['u'][0]<-.03 and p['u'][1]>.03 for p in O['parts'].values())]
        ed_=RO.coat_edges(I,it,inn_,op_)
        if not ed_: print(f'  WRONG: "{it}" is a coat, but nothing is painted on it. Give the shirt and the bare chest under it a line each: paint on {it}')
        for i_,e_ in enumerate(ed_): o.append(f"pc('{it} edge{i_+1}','{it}',[strap({[it]+sa_!r},{e_})],step=.003)")
    o+=['',*([f"join('{n}_head')"] if os.path.exists(f'{P.HERE}/work/{n}_head/figure.json') else []),*(['generated()',open(f'{P.HERE}/work/{n}/extra.py').read()] if os.path.exists(f'{P.HERE}/work/{n}/extra.py') else []),'save(depth=.3)' if not AN_ else "save(depth=.3,glow=.75,ink=dict(wide=.005,colour='#1E1828',**{'not':["+','.join(repr(z) for i_,k_ in AN_.items() if k_ in('animeeyes','lashes','anime') for z in ([i_+' lines'] if k_=='anime' else [i_]))+"]}))",''];
    if not AN_ and inked(n):
        import anime as AN
        o[-2]=f"save(depth=.3,glow=.6,ink=dict(wide={inked(n)},colour='#141114'))";AN.cleaned(I,O);o=[l[:-1]+",picture='animeclean')" if l.startswith("pc('") and ",item='" in l and 'picture=' not in l else l for l in o]
    if AN_: # drawn style: painted without the outlines of the picture, the model draws its own
        import anime as AN
        AN.cleaned(I,O);o=[l[:-1]+",picture='animeclean')" if l.startswith("pc('") and ",item='" in l and 'picture=' not in l else l for l in o]
    return '\n'.join(o)
