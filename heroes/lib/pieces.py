# a person given as a body and loose pieces: every worn piece is laid over the painted body like clothes on a paper doll.
# writes <name>-5.png (the dressed sheet the rest of the kit measures on), <name>-5x3.png (the same, three times as sharp) and <name>-6.png (all pieces side by side, for things cut out)
import numpy as np,json,os,glob,shutil,ref
from skin2 import fblur,sample
from poses import save,backdrop
K=3
WORDS=dict(trunk=('chest','breast','torso','cuirass','vest','shirt','jacket','coat','mail','bodice','armor','armour','robe','dress','tunic','collar','cape','mantle'),hips=('skirt','belt','hip','tasset','kilt','trouser','pants','shorts'),arms=('bracer','glove','gauntlet','sleeve','arm','wrist','cuff'),legs=('boot','shoe','greave','shin','leg','knee','sandal'),head=('helm','hat','hood','crown','circlet','mask','cap'))
class Bad(Exception): pass
def folder(h): return f'{ref.ROOT}/refs/{h}/pieces'
def names(h): return sorted({os.path.basename(p).rsplit('-',1)[0] for p in glob.glob(folder(h)+'/*-front.png')})
def has(h): return os.path.isdir(folder(h))
_C={}
def picture(h,n,v):
    """one piece: colours, how solid each pixel is, and the box round it"""
    k=(h,n,v)
    if k not in _C:
        p=f'{folder(h)}/{n}-{v}.png'
        if not os.path.exists(p): p=f'{folder(h)}/{n}-front.png'
        I=ref.load(p);M=ref.clean(ref.mask(I));a=np.clip(fblur(M.astype(np.float32),1.4)*2-1.0,0,1);y,x=np.where(M.any(1))[0],np.where(M.any(0))[0]
        # colour of the edge is carried outward, so no grey studio light shines round the piece
        w=(fblur(M.astype(np.float32),2.)>.97).astype(np.float32);r=np.zeros_like(I)
        for sg in(24,8,3): ww=fblur(w,sg)[...,None];q=np.clip(ww*5,0,1);r=r*(1-q)+fblur(I*w[...,None],sg)/np.maximum(ww,1e-3)*q
        _C[k]=(np.where(w[...,None]>.5,I,r),a,(int(x[0]),int(y[0]),int(x[-1])+1,int(y[-1])+1))
    return _C[k]
def figure(h):
    """joints and outline of the undressed front, side and back figure"""
    I=ref.sheet(h,4);M=ref.mask(I);bs=sorted(ref.lm(h,4)['bodies'],key=lambda b:np.median([v[0] for v in b.values()]));cx=[np.median([v[0] for v in b.values()]) for b in bs];col=ref.blur(M.sum(0)[None].astype(np.float32),2)[0];c=[0]+[int(a+np.argmin(col[int(a):int(b)])) for a,b in zip(cx[:-1],cx[1:])]+[I.shape[1]];O={}
    for i,v in enumerate(('front','side','back')):
        m=np.zeros(M.shape,bool);m[:,c[i]:c[i+1]]=ref.clean(M[:,c[i]:c[i+1]]);J={k.replace('_joint',''):np.array(q[:2],float) for k,q in bs[i].items()};O[v]=dict(m=m,J=J,x=(c[i],c[i+1]),c=float(J['neck_1'][0]))
    return I,O
def pairs(J,k):
    """the joint on the left of the picture"""
    q=[J[s+k] for s in('left_','right_') if s+k in J];return min(q,key=lambda p:p[0]) if q else None
def snug(h,d,v,F):
    """slides, turns and widens a first place until the piece covers the limb and sticks out little"""
    I,a,(x0,y0,x1,y1)=holes(h,d,v);q=d[v];A,B=np.array(q['top'],float),np.array(q['bottom'],float);w=float(q['width']);P=(A+B)/2;r=int(np.linalg.norm(B-A)*.62+w*.6);X0,Y0=max(0,int(P[0]-r)),max(0,int(P[1]-r));Y,X=np.mgrid[Y0:min(1024,int(P[1]+r)),X0:int(P[0]+r)];M=F['m'][Y,X]&(X<F['c']);a=fblur(a,3.)
    def cost(p):
        A_,B_=A+[p[0],0],B+[p[1],0];w_=w*p[2];l=np.linalg.norm(B_-A_);u=(B_-A_)/l;n=np.array([u[1],-u[0]]);s=((X+.5-A_[0])*u[0]+(Y+.5-A_[1])*u[1])/l;t=((X+.5-A_[0])*n[0]+(Y+.5-A_[1])*n[1])/w_;px=(x0+x1)/2+t*(x1-x0);py=y0+s*(y1-y0);C=sample(a,px,py)[...,0]*((px>0)&(px<a.shape[1])&(py>0)&(py<a.shape[0]))>.5;z=M&(s>.06)&(s<(.86 if d['on']=='legs' else .94))&(np.abs(t)<1.1);return (z&~C).sum()+.45*(C&~M).sum()
    best=[0.,0.,1.];b=cost(best)
    for st in((6,.06),(3,.03),(1,.01)):
        for _ in range(12):
            g=b
            for k,e in((0,st[0]),(0,-st[0]),(1,st[0]),(1,-st[0]),(2,st[1]),(2,-st[1])):
                p=list(best);p[k]+=e
                if not .85<=p[2]<=1.3: continue
                c=cost(p)
                if c<b-1: best,b=p,c
            if b==g: break
    d[v]=dict(top=[round(float(A[0]+best[0])),round(float(A[1]))],bottom=[round(float(B[0]+best[1])),round(float(B[1]))],width=round(w*best[2]))
def guess(h):
    """a first place for every piece, from its name and the joints of the body"""
    I,O=figure(h);L=[]
    for n in names(h):
        on=next((k for k,w in WORDS.items() if any(q in n.lower() for q in w)),None)
        if on is None: continue
        d=dict(piece=n,on=on)
        if on in('arms','legs'): d['pair']=True
        for v in('front','back'):
            F=O[v];J=F['J'];x0,y0,x1,y1=picture(h,n,v)[2];asp=(y1-y0)/(x1-x0);sw=abs(J['left_shoulder_1'][0]-J['right_shoulder_1'][0]);nk=J['neck_1'];hy=J['root'][1];g=np.where(F['m'].any(1))[0][-1]
            if on=='trunk': w=1.66*sw;a,b=np.array([nk[0],nk[1]-.22*sw]),None;l=w*asp*.82;b=a+[0,l]
            elif on=='hips': r=np.where(F['m'][int(hy+.2*sw)])[0];r=r[np.abs(r-J['root'][0])<1.1*sw];w=1.14*(r[-1]-r[0]);a=np.array([(r[0]+r[-1])/2,hy-.42*sw]);b=a+[0,w*asp*.85]
            elif on=='arms': e,q=pairs(J,'forearm'),pairs(J,'hand');a=e;b=q+(q-e)*.06;w=np.linalg.norm(b-a)/asp
            elif on=='legs': q,f=pairs(J,'leg'),pairs(J,'foot');low=not any(z in n.lower() for z in('greave','shin','knee'));b=np.array([f[0],g+1 if low else f[1]]);l=min((g-q[1])*1.15,(b[1]-q[1])*1.12);a=np.array([q[0],b[1]-l]);w=l/asp
            else: w=.62*sw;a=np.array([J['head'][0],np.where(F['m'].any(1))[0][0]-4.]);b=a+[0,w*asp]
            d[v]=dict(top=[round(float(z)) for z in a],bottom=[round(float(z)) for z in b],width=round(float(w)))
        if on in('arms','legs'):
            for v in('front','back'): snug(h,d,v,O[v])
        L.append(d)
    order=('legs','hips','trunk','arms','head');return sorted(L,key=lambda d:order.index(d['on']))
def check(h,W):
    E=[];N=names(h);num=lambda v:isinstance(v,(int,float)) and not isinstance(v,bool);pt=lambda p:isinstance(p,list) and len(p)==2 and all(num(q) for q in p)
    if not isinstance(W,list): return ['"wear" must be a list']
    for i,d in enumerate(W):
        w=f'"wear" line {i+1}'
        if not isinstance(d,dict) or d.get('piece') not in N: E.append(f'{w}: "piece" must be one of: {", ".join(N)}');continue
        w=f'"wear" {d["piece"]}'
        if d.get('on') not in WORDS: E.append(f'{w}: "on" must be one of: {", ".join(WORDS)}')
        if d.get('openings','cut') not in('cut','keep'): E.append(f'{w}: "openings" must be cut or keep')
        for k in d:
            if k not in('piece','on','pair','front','back','openings','holes_front','holes_back','note'): E.append(f'{w} cannot have "{k}"')
        for v in('front','back'):
            q=d.get(v)
            if q is None and v=='back': continue
            if not(isinstance(q,dict) and pt(q.get('top')) and pt(q.get('bottom')) and num(q.get('width')) and q['width']>4): E.append(f'{w}: "{v}" must look like {{"top": [x, y], "bottom": [x, y], "width": 120}}');continue
            if np.hypot(q['top'][0]-q['bottom'][0],q['top'][1]-q['bottom'][1])<8: E.append(f'{w}: in "{v}" the top and the bottom are the same place')
            H=d.get('holes_'+v)
            if H is not None and not(isinstance(H,list) and all(isinstance(P,list) and len(P)>2 and all(pt(p) for p in P) for P in H)): E.append(f'{w}: "holes_{v}" must be a list of shapes, and each shape a list of at least 3 points: [[[x, y], [x, y], [x, y]]]')
    return E
_O={}
def openings(h,n,v):
    """where one looks into the piece: the dark inside at the neck, waist, arms or hem, with the far rim beyond it. 1 where it is cut away"""
    if (h,n,v) in _O: return _O[(h,n,v)]
    I,a,(x0,y0,x1,y1)=picture(h,n,v);q=4;L=fblur(I.mean(2),1.5)[::q,::q];S=(a[::q,::q]>.5);D=S&(L<.205);D=ref.blur(D.astype(np.float32),1.)>.80;H=(y1-y0)/q;W=(x1-x0)/q;out=np.zeros(S.shape,bool);FOUND=[];seen_=np.zeros(S.shape,bool)
    for y,x in zip(*np.where(D)):
        if seen_[y,x]: continue
        st=[(y,x)];seen_[y,x]=1;P=[]
        while st:
            b,c=st.pop();P.append((b,c))
            for e,f in((b+1,c),(b-1,c),(b,c+1),(b,c-1)):
                if 0<=e<D.shape[0] and 0<=f<D.shape[1] and D[e,f] and not seen_[e,f]: seen_[e,f]=1;st.append((e,f))
        P=np.array(P);k=np.zeros(S.shape,np.float32);k[P[:,0],P[:,1]]=1;P=np.argwhere((ref.blur(k,1.)>.18)&S&(L<.23));w=np.ptp(P[:,1])+1 if len(P) else 0
        if len(P)<.004*S.sum() or w<.10*W: continue
        cs=np.unique(P[:,1]);up=[];dn=[]
        for c in cs: r=P[P[:,1]==c][:,0];k=np.where(S[:,c])[0];up.append((S[:r.min(),c]).sum());dn.append((S[r.max()+1:,c]).sum())
        up,dn=np.median(up),np.median(dn)
        if min(up,dn)>.10*H: continue # a dark patch in the middle is part of the piece
        FOUND.append((up<=dn,P))
    for top in(True,False): # the near rim, column by column; short gaps between two dark patches are bridged
        E={}
        for t,P in FOUND:
            if t==top:
                for c in np.unique(P[:,1]): r=P[P[:,1]==c][:,0];E.setdefault(int(c),[]).append(r.max() if top else r.min())
        if not E: continue
        cs=np.array(sorted(E));e=np.array([max(E[c]) if top else min(E[c]) for c in cs],float);m_=max(3,int(.09*W));cc=np.arange(cs[0]-m_,cs[-1]+m_+1);ee=np.interp(cc,cs,e);gap=np.array([np.abs(cs-c).min() for c in cc])
        for c,y,g in zip(cc,ee,gap):
            if not 0<=c<S.shape[1] or (g>.06*W and cs[0]<=c<=cs[-1]): continue
            y=int(round(y));k=(S[:y,c] if top else S[y+1:,c]);u=[r for t,P in FOUND if t==top for r in P[np.abs(P[:,1]-c)<=2][:,0]]
            beyond=(S[:min(u),c].sum() if top else S[max(u)+1:,c].sum()) if u else k.sum()
            if beyond>.16*H: # something else of the piece lies beyond: take away only the dark itself
                if u: out[max(min(u)-1,0):max(u)+2,c]=1
            elif top: out[:y+2,c]=1
            else: out[max(y-1,0):,c]=1
    # a dark scrap left standing between two cut places (a seam or a lighter spot on the far inside) goes too, down to the near rim
    K_=S&~out;Z=[]
    for y in range(S.shape[0]):
        c=np.where(out[y])[0]
        for i,j in zip(c[:-1],c[1:]):
            if 1<j-i<=.22*W and K_[y,i+1:j].all() and np.median(L[y,i+1:j])<.27: Z+=[(y,x) for x in range(i+1,j)]
    if Z:
        top_=max(b for b,_ in Z)+.16*H;n_=0;lim=2*len(Z);st=list(Z)
        for b,c in Z: out[b,c]=1
        while st and n_<lim:
            b,c=st.pop(0)
            for e,f in((b+1,c),(b,c+1),(b,c-1)):
                if 0<=e<S.shape[0] and 0<=f<S.shape[1] and e<top_ and S[e,f] and not out[e,f] and L[e,f]<.27: out[e,f]=1;n_+=1;st.append((e,f))
    if out.any(): # crumbs the cut leaves loose
        R=S&~out;seen_[:]=False
        for y,x in zip(*np.where(R)):
            if seen_[y,x]: continue
            st=[(y,x)];seen_[y,x]=1;P=[]
            while st:
                b,c=st.pop();P.append((b,c))
                for e in(b-1,b,b+1):
                    for f in(c-1,c,c+1):
                        if 0<=e<R.shape[0] and 0<=f<R.shape[1] and R[e,f] and not seen_[e,f]: seen_[e,f]=1;st.append((e,f))
            if len(P)<.004*S.sum():
                for b,c in P: out[max(b-1,0):b+2,max(c-1,0):c+2]=1
    Y,X=np.mgrid[0:a.shape[0],0:a.shape[1]].astype(np.float32);m=sample(fblur(out.astype(np.float32),.8),(X+.5)/q-.5,(Y+.5)/q-.5)[...,0];_O[(h,n,v)]=np.clip(m*4-1.5,0,1);return _O[(h,n,v)]
def holes(h,d,v):
    from dress import pip
    I,a,bx=picture(h,d['piece'],v);a=a.copy()
    if d.get('openings','cut')=='cut': a*=1-openings(h,d['piece'],v)
    for P in d.get('holes_'+v) or []:
        Y,X=np.mgrid[0:a.shape[0],0:a.shape[1]];m=pip([tuple(p) for p in P],X.ravel()+.5,Y.ravel()+.5).reshape(a.shape);a*=1-np.clip(fblur(m.astype(np.float32),1.2),0,1)
    return I,a,bx
def lay(h,d,v,at,shape,flip=None,src=None):
    """colours and solidity of a placed piece on the sheet, K times enlarged. flip: x of the middle line, for the other one of a pair"""
    I,a,(x0,y0,x1,y1)=src or holes(h,d,v);A,B=np.array(at['top'],float),np.array(at['bottom'],float);l=np.linalg.norm(B-A);u=(B-A)/l;p=np.array([u[1],-u[0]]);w=float(at['width']);C=np.array([A+p*s*w*.6+u*t*l for s in(-1,1) for t in(-.06,1.06)]);lo,hi=C.min(0),C.max(0)
    if flip is not None: lo[0],hi[0]=2*flip-hi[0],2*flip-lo[0]
    X0,Y0=max(0,int(lo[0]*K)),max(0,int(lo[1]*K));X1,Y1=min(shape[1]*K,int(hi[0]*K)+2),min(shape[0]*K,int(hi[1]*K)+2)
    if X1<=X0 or Y1<=Y0: raise Bad(f'"{d["piece"]}" lies outside the picture')
    Y,X=np.mgrid[Y0:Y1,X0:X1].astype(np.float32);x,y=(X+.5)/K,(Y+.5)/K
    if flip is not None: x=2*flip-x
    q=(x-A[0])*u[0]+(y-A[1])*u[1];r=(x-A[0])*p[0]+(y-A[1])*p[1];px=(x0+x1)/2+r/w*(x1-x0);py=y0+q/l*(y1-y0);ok=(px>0)&(px<I.shape[1]-1)&(py>0)&(py<I.shape[0]-1);s=max((x1-x0)/w,(y1-y0)/l)/K # source pixels for one target pixel
    if s>1.3: I,a=fblur(I,s*.35),fblur(a,s*.35)
    return (slice(Y0,Y1),slice(X0,X1)),sample(I,px-.5,py-.5),np.where(ok,sample(a,px-.5,py-.5)[...,0],0)
def around(h,d,O,at,O4,hair,shape):
    """the side view nobody painted: the front and back pictures rolled round the body"""
    F,S=O['front'],O['side'];J=S['J'];sg=1 if J['head'][0]>=S['J']['neck_1'][0] else -1 # which way the figure looks
    pc=[holes(h,d,v) for v in('front','back')];y0,y1=at['front']['top'][1],at['front']['bottom'][1];ofs=float(np.where(S['m'].any(1))[0][-1]-np.where(F['m'].any(1))[0][-1]);H=int((y1-y0)*K);m=S['m']&~hair;ys=y0+(np.arange(H)+.5)/K
    e=[]
    for y in ys: r=np.where(m[int(np.clip(y+ofs*np.clip((y-300)/600,0,1),0,m.shape[0]-1))])[0];e.append((r[0],r[-1]+1) if len(r)>4 else (np.nan,np.nan))
    e=np.array(e,float);g=~np.isnan(e[:,0]);i=np.arange(H)
    if not g.any(): return None
    e=np.stack([np.interp(i,i[g],e[g,k]) for k in(0,1)],1);ker=np.hanning(31);ker/=ker.sum();e=np.stack([np.convolve(np.pad(e[:,k],15,'edge'),ker,'valid') for k in(0,1)],1)
    out=np.zeros((shape[0]*K,shape[1]*K,3),np.float32);al=np.zeros(out.shape[:2],np.float32);pair=d.get('pair')
    for j in range(H):
        row=int((y0+ofs*np.clip((ys[j]-300)/600,0,1))*K)+j
        if not 0<=row<al.shape[0]: continue
        A,B=e[j];q=[];t=(j+.5)/H;c=at['front']['top'][0]+(at['front']['bottom'][0]-at['front']['top'][0])*t;rf=F['m'][int(np.clip(ys[j],0,shape[0]-1))];x=int(np.clip(c,0,shape[1]-1));l=x
        while l>0 and rf[l]: l-=1
        r=x
        while r<shape[1]-1 and rf[r]: r+=1
        if not pair: # both thighs count as one body
            h_=at['front']['width']/2;k=np.where(rf[max(0,int(c-h_)):int(c+h_)])[0]
            if len(k)>4: l,r=k[0],k[-1]
        hw=max((r-l)/2,4);over=0
        for (I,a,(bx0,by0,bx1,by1)) in pc:
            s=a[int(by0+t*(by1-by0-1))];k=np.where(s>.5)[0]
            if len(k)<3: q.append(None);continue
            q.append((I[int(by0+t*(by1-by0-1))],s,k[0],k[-1]));over=max(over,((k[-1]-k[0])/(bx1-bx0)*at['front']['width'])/2-hw)
        if not any(q): continue
        over=float(np.clip(over,2,12 if d['on']=='trunk' else 34));A,B=A-over,B+over;X=np.arange(max(0,int(A*K)),min(al.shape[1],int(B*K)+1));z=np.clip(((X+.5)/K-(A+B)/2)/((B-A)/2),-1,1)*sg # +1 front edge, -1 back edge
        sn=np.sqrt(1-z*z)
        for z_,(I_) in((z>=0,q[0] or q[1]),(z<0,q[1] or q[0])):
            I,s,k0,k1=I_;x=(k0+k1)/2+sn[z_]*(k1-k0)/2*.96;i_=np.clip(x.astype(int),0,len(s)-1);out[row,X[z_]]=I[i_];al[row,X[z_]]=1.
    return out,fblur(al,1.2)
def bare(I,O,cov):
    """undergarments that a worn piece mostly covers are painted over with skin, so that no strap shows beside it"""
    mx,mn=I.max(2),I.min(2);out=I.copy();sat=(mx-mn)/np.maximum(mx,.01)
    for v in('front','side','back'):
        F=O[v];nk,hy=F['J']['neck_1'][1],F['J']['root'][1];yy=np.arange(I.shape[0])[:,None];u=F['m']&(sat<.34)&(mx>.40);e_=fblur(u.astype(np.float32),3.)>.62;u=u&(fblur(e_.astype(np.float32),3.)>.10) # cloth, not the thin grey rim of the figure
        for a,b in((nk-20,(nk+hy)/2+10),((nk+hy)/2+10,hy+130)):
            z=u&(yy>a)&(yy<b)
            if z.sum()<200 or (v!='side' and (z&cov).sum()<.55*z.sum()) or (v=='side' and not cov[(yy[:,0]>a)&(yy[:,0]<b)][:,F['x'][0]:F['x'][1]].any()): continue
            z=fblur(z.astype(np.float32),2.)>.12;w=(F['m']&~z&(sat>.36)&(sat<.60)&(mx>.45)).astype(np.float32);acc=np.zeros_like(I)
            for sg in(40,14,5): ww=fblur(w,sg)[...,None];k=np.clip(ww*6,0,1);acc=acc*(1-k)+fblur(I*w[...,None],sg)/np.maximum(ww,1e-3)*k
            k=np.clip(fblur((z&F['m']).astype(np.float32),1.)*1.4,0,1)[...,None];out=out*(1-k)+acc*k
    return out
def contour(M):
    """the edge of the biggest patch as a list of points going round"""
    M=np.pad(ref.clean(M),1);y,x=np.where(M)
    if not len(y): return None
    p=(int(y[0]),int(x[y==y[0]].min()));s=p;d=6;P=[];N=[(0,1),(1,1),(1,0),(1,-1),(0,-1),(-1,-1),(-1,0),(-1,1)]
    for _ in range(40000):
        P.append((p[1]-.5,p[0]-.5))
        for k in range(8):
            q=(d+6+k)%8 if len(P)>1 else k
            a=(p[0]+N[q][0],p[1]+N[q][1])
            if M[a]: p,d=a,q;break
        else: break
        if p==s and len(P)>3: break
    P=np.array(P)
    def rdp(Q,e):
        if len(Q)<3: return Q
        a,b=Q[0],Q[-1];u=b-a;l=np.hypot(*u);D=np.abs(u[0]*(Q[:,1]-a[1])-u[1]*(Q[:,0]-a[0]))/l if l>1e-6 else np.hypot(*(Q-a).T);i=int(D.argmax())
        return np.array([a,b]) if D[i]<=e else np.r_[rdp(Q[:i+1],e)[:-1],rdp(Q[i:],e)]
    h=len(P)//2;Q=np.r_[rdp(P[:h+1],1.3)[:-1],rdp(np.r_[P[h:],P[:1]],1.3)[:-1]];return [[round(float(a),1),round(float(b),1)] for a,b in Q]
def dress(h,W):
    """lays every piece of "wear" on the body, first to last"""
    I,O=figure(h);H,Wd=I.shape[:2];lays=[];cov=np.zeros((H,Wd),bool);out={};hc=I[int(np.where(O['back']['m'].any(1))[0][0])+30][O['back']['m'][int(np.where(O['back']['m'].any(1))[0][0])+30]];hc=np.median(hc,0);hair=np.linalg.norm(I-hc,axis=-1)<.24;sat=(I.max(2)-I.min(2))/np.maximum(I.max(2),.01);hair&=sat>.5
    for d in W:
        at={'front':d['front'],'back':d.get('back') or None};b={}
        if at['back'] is None: q=d['front'];f=lambda p:[O['back']['c']-(p[0]-O['front']['c'])*(-1 if d.get('pair') else 1),p[1]];at['back']=dict(top=f(q['top']),bottom=f(q['bottom']),width=q['width'])
        if d.get('pair') and d.get('back') is None: # left of the picture in both views
            at['back']['top'][0]=O['back']['c']-abs(at['back']['top'][0]-O['back']['c']);at['back']['bottom'][0]=O['back']['c']-abs(at['back']['bottom'][0]-O['back']['c'])
        for v in('front','back'):
            c=O[v]['c'];m=np.zeros((H,Wd),bool)
            for fl in([None,c] if d.get('pair') else [None]):
                sl,C,a=lay(h,d,v,at[v],(H,Wd),fl);lays.append((sl,C,a));t=np.zeros((H*K,Wd*K),np.float32);t[sl]=a;t=t.reshape(H,K,Wd,K).mean((1,3))>.5;cov|=t
                if fl is None: m=t
            b[v]=contour(m) if m.any() else None
        out[d['piece']]=dict(at=at,front=b['front'],back=b['back'],pair=bool(d.get('pair')),on=d.get('on'))
        if d['on']=='arms': # the arm hangs in front in the side view
            J=O['side']['J'];sd=min(('left_','right_'),key=lambda s:abs(J[s+'forearm'][1]-pairs(O['front']['J'],'forearm')[1]) if s+'forearm' in J and s+'hand' in J else 9e9);e,q=J[sd+'forearm'],J[sd+'hand'];fe,fq=pairs(O['front']['J'],'forearm'),pairs(O['front']['J'],'hand');l=np.linalg.norm(fq-fe);u=(fq-fe)/l;pr=lambda p:float((np.array(p)-fe)@u/l);s=lambda p:[float(z) for z in e+(q-e)*pr(p)];lays.append(lay(h,d,'front',dict(top=s(at['front']['top']),bottom=s(at['front']['bottom']),width=at['front']['width']),(H,Wd)))
        elif d['on']!='head':
            r=around(h,d,O,at,I,hair,(H,Wd))
            if r: lays.append(((slice(0,H*K),slice(0,Wd*K)),*r));cov|=r[1].reshape(H,K,Wd,K).mean((1,3))>.5
    B=bare(I,O,cov);Y,X=np.mgrid[0:H*K,0:Wd*K].astype(np.float32);big=sample(B,(X+.5)/K-.5,(Y+.5)/K-.5).astype(np.float32);al=np.zeros((H*K,Wd*K),np.float32)
    for sl,C,a in lays: big[sl]=big[sl]*(1-a[...,None])+C*a[...,None];al[sl]=np.maximum(al[sl],a)
    R=f'{ref.ROOT}/refs/{h}/{h}';save(big,R+'-5x3.png');save(np.repeat(al[...,None],3,2),R+'-5a3.png');save(big.reshape(H,K,Wd,K,3).mean((1,3)),R+'-5.png');kk=al.reshape(H,K,Wd,K).mean((1,3))>.5;kk|=O['front']['m']|O['side']['m']|O['back']['m'];save(np.repeat(kk[...,None].astype(np.float32),3,2),R+'-5k.png');shutil.copy(R+'-4.json',R+'-5.json');json.dump(out,open(f'{folder(h)}/placed.json','w'));return out
def props(h):
    """all pieces side by side on one sheet: front and back of each. returns where they lie"""
    N=names(h);h_=460;x=y=20;L=[];W=2300
    for n in N:
        b=[picture(h,n,v)[2] for v in('front','back')];k=min(h_/max(q[3]-q[1] for q in b),420/max(q[2]-q[0] for q in b));w=[(q[2]-q[0])*k for q in b]
        if x+sum(w)+40>W: x=20;y+=h_+30
        for v,q,z in zip(('front','back'),b,w): L.append((n,v,q,k,x,y));x+=int(z)+26
    H=y+h_+30;bg=np.full((H,W,3),(.78,.79,.81),np.float32);R={}
    for n,v,q,k,x,y in L:
        I,a,_=picture(h,n,v);w_,t_=int(round((q[2]-q[0])*k)),int(round((q[3]-q[1])*k));Y,X=np.mgrid[-4:t_+4,-4:w_+4].astype(np.float32);s=1/k;J,b=(fblur(I,s*.35),fblur(a,s*.35)) if s>1.2 else (I,a);C=sample(J,q[0]+(X+.5)*s-.5,q[1]+(Y+.5)*s-.5);m=sample(b,q[0]+(X+.5)*s-.5,q[1]+(Y+.5)*s-.5);sl=(slice(y-4,y+t_+4),slice(x-4,x+w_+4));bg[sl]=bg[sl]*(1-m)+C*m;R.setdefault(n,{})[v]=[x-3,y-3,x+w_+3,y+t_+3]
    save(bg,f'{ref.ROOT}/refs/{h}/{h}-6.png');json.dump(R,open(f'{folder(h)}/props.json','w'));return R
def fill(h,parts):
    """a part that names a piece gets its outline, rows, lines or box from where that piece lies"""
    if not has(h) or not isinstance(parts,list): return parts,[]
    P=json.load(open(f'{folder(h)}/placed.json'));B=json.load(open(f'{folder(h)}/props.json'));out=[];E=[]
    for d in parts:
        n=d.get('piece') if isinstance(d,dict) else None
        if n is None: out.append(d);continue
        d=dict(d);t=d.get('type');w=f'"{d.get("name")}"'
        if t=='held':
            if n not in B: E.append(f'{w}: "piece" must be one of: {", ".join(B)}');continue
            d.setdefault('from_props',B[n]['front']);d['_back']=B[n]['back'];out.append(d);continue
        if n not in P: E.append(f'{w}: "piece" must be a piece that is in "wear": {", ".join(P)}');continue
        p=P[n]
        if t in('fitted','skirt','panel','fur'):
            if not d.get('front') and not d.get('back'):
                for v in('front','back'):
                    if p[v]: d[v]=p[v]
                d['outline']='pair' if p['pair'] else 'whole'
            if t=='skirt':
                from garments import ring
                for v in('front','back'):
                    if d.get(v) is p[v] and p[v]: d[v]=[list(q) for q in ring(p[v])]
                q=np.array(p['front']);d.setdefault('rows',[float(q[:,1].min()),float(q[:,1].max())]);L=[]
                ys=np.linspace(q[:,1].min()+1,q[:,1].max()-1,40)
                for y in ys:
                    xs=[a[0]+(b[0]-a[0])*(y-a[1])/(b[1]-a[1]) for a,b in zip(q,np.roll(q,-1,0)) if (a[1]>y)!=(b[1]>y)]
                    if xs: L.append((min(xs),max(xs),float(y)))
                i=int(np.argmax([b-a for a,b,_ in L]));L=L[:i+1]+[(L[i][0],L[i][1],y) for *_,y in L[i+1:]] # the hem falls straight below its widest row
                if len(L)>1: d.setdefault('left_edge',[[a,y] for a,_,y in L]);d.setdefault('right_edge',[[b,y] for _,b,y in L])
        elif t in('sleeves','gloves'):
            a=p['at']['front'];A,B_=np.array(a['top'],float),np.array(a['bottom'],float);u=B_-A;l=np.linalg.norm(u);u/=l;q=np.array([u[1],-u[0]])*a['width']*.42
            for k,c in(('top_edge',A+u*l*.05),('bottom_edge',B_-u*l*.05)):
                if t=='sleeves' or k=='top_edge': d.setdefault(k,[[float(z) for z in c-q],[float(z) for z in c+q]])
        elif t in('boots',):
            from garments import ring
            d['_ring']=[ring(p[v] or p['front'],bottom=False,far=30) for v in('front','back')];d.setdefault('top',int(round(np.array(p['front'])[:,1].min()+6)))
        elif t=='trousers': q=np.array(p['front']);d.setdefault('top',int(q[:,1].min()));d.setdefault('bottom',int(q[:,1].max()))
        else: E.append(f'{w} ({t}) cannot have "piece"');continue
        out.append(d)
    return out,E
