"""an anime face: a smooth clean head with one small pointed nose, a pointed chin, large eyes that lie behind real lids, solid lashes with their wing and thin ink lines for mouth and nose.
Front picture: outline of the cheeks and the chin, place of eyes, lashes, mouth. Side picture: the profile, the jaw line, where the ears sit, how far the outer corner of the eye lies back.
Every level of the head is one round slice; the eye corners tell how pointed the slices are (an anime face is a wedge, a human one an oval)."""
import os,json,numpy as np
sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1))
def blur1(a,s):
    n=max(1,int(3*s));k=np.exp(-.5*(np.arange(-n,n+1)/max(s,1e-6))**2);k/=k.sum();return np.convolve(np.pad(a,n,mode='edge'),k,'valid')
def soft2(M,n):
    M=M.astype(np.float32)
    for _ in range(n):
        for ax in(0,1): M=(np.roll(M,1,ax)+2*M+np.roll(M,-1,ax))/4
    return M
def grow(M,r):
    """a mask made larger (r>0) or smaller (r<0) by r dots, round"""
    if r<0: return ~grow(~M,-r)
    for i in range(int(r)):
        N=M|np.roll(M,1,0)|np.roll(M,-1,0)|np.roll(M,1,1)|np.roll(M,-1,1)
        if i%2: N|=np.roll(np.roll(M,1,0),1,1)|np.roll(np.roll(M,1,0),-1,1)|np.roll(np.roll(M,-1,0),1,1)|np.roll(np.roll(M,-1,0),-1,1)
        M=N
    return M
def hull(K):
    """only the points on the upper rim of a line of points"""
    o=[]
    for q in K:
        while len(o)>1 and (o[-1][0]-o[-2][0])*(q[1]-o[-2][1])-(o[-1][1]-o[-2][1])*(q[0]-o[-2][0])>=0: o.pop()
        o.append(tuple(q))
    return o
class Map2:
    """a picture mask as a smooth distance in figure sizes: f(x,z), inside negative"""
    def __init__(s,S,box,R=60,level=.5):
        s.a0,s.a1,s.b0,s.b1=box;h,w=S.shape;s.px=(s.b1-s.b0)/h;s.sx=(s.a1-s.a0)/w;C=S>level;s.any=bool(C.any())
        if not s.any: return
        y=np.flatnonzero(C.any(1));x=np.flatnonzero(C.any(0));s.y0,s.x0=y[0]-R,x[0]-R;B=np.zeros((y[-1]-y[0]+1+2*R,x[-1]-x[0]+1+2*R),np.float32);ys=np.arange(s.y0,s.y0+B.shape[0]);xs=np.arange(s.x0,s.x0+B.shape[1]);oy=(ys>=0)&(ys<h);ox=(xs>=0)&(xs<w);B[np.ix_(oy,ox)]=S[np.ix_(ys[oy],xs[ox])]
        def edt(X):
            g=np.where(X,0,1e3).astype(np.float32)
            for i in range(1,len(g)): g[i]=np.minimum(g[i],g[i-1]+1)
            for i in range(len(g)-2,-1,-1): g[i]=np.minimum(g[i],g[i+1]+1)
            g=g*g;o=g.copy()
            for k in range(1,R): o[:,k:]=np.minimum(o[:,k:],g[:,:-k]+k*k);o[:,:-k]=np.minimum(o[:,:-k],g[:,k:]+k*k)
            return np.sqrt(np.minimum(o,R*R))
        C=B>level;F=np.where(C,-(edt(~C)-.5),edt(C)-.5);gy,gx=np.gradient(B);G=np.hypot(gx,gy);k=(np.abs(F)<1.3)&(G>.06);F=np.where(k,np.clip((level-B)/np.maximum(G,.06),-1.5,1.5),F);s.F=(soft2(F,1)*s.px).astype(np.float32);s.u=sorted([s.a0+s.sx*x[0],s.a0+s.sx*(x[-1]+1)]);s.z=[s.b1-s.px*(y[-1]+1),s.b1-s.px*y[0]]
    def __call__(s,u,z):
        X=(np.asarray(u,np.float32)-s.a0)/s.sx-.5-s.x0;Y=(s.b1-np.asarray(z,np.float32))/s.px-.5-s.y0;X=np.clip(X,0,s.F.shape[1]-1.01);Y=np.clip(Y,0,s.F.shape[0]-1.01);i=X.astype(int);j=Y.astype(int);a=X-i;b=Y-j;F=s.F
        return (F[j,i]*(1-a)+F[j,i+1]*a)*(1-b)+(F[j+1,i]*(1-a)+F[j+1,i+1]*a)*b
def lie(K):
    """lines through known places (z,value) without overshoot, straight on beyond the ends"""
    import sdf as S
    K=np.array(sorted(K),float);k=np.r_[True,np.diff(K[:,0])>1e-4];K=K[k];return lambda z:np.asarray(S.curve(np.clip(z,K[0,0],K[-1,0]),K[:,0],K[:,1]))
class Head:
    def __init__(s,I,O,say=print):
        import pmap as PT,sdf as S
        s.I=I;s.O=O;s.say=say;n=os.path.basename(I.d.rstrip('/'));T=[t for t in PT.table(n) if t[0]==1];s.T=T;num={t[1]:i for i,t in enumerate(T,1)};kd={t[1]:t[3].split() for t in T};of=lambda *k:[num[i] for i,w in kd.items() if w[0] in k]
        L={v:np.load(f'{I.d}/map/{v}1.npy').astype(np.int16) for v in('front','side','back') if os.path.exists(f'{I.d}/map/{v}1.npy')};B={v:I.box('dressed',v) for v in L};s.L,s.B=L,B
        face=of('anime');eye=of('animeeyes');lash=of('lashes');hair=of('mass','animehair');onf=[num[i] for i,w in kd.items() if w[0] in('raised','flat','paint') and 'on' in w and any(num.get(q) in face for q in w[w.index('on')+1].split(','))];ear=[i for k,i in num.items() if 'ear' in k and 'ring' not in k and 'beard' not in k];neck=[i for k,i in num.items() if 'neck' in k and kd[k][0]!='raised'];s.no=dict(face=face,eye=eye,lash=lash,hair=hair,ear=ear,neck=neck)
        if not eye: raise ValueError('an anime face needs a line for the eyes: eyes | eye | animeeyes on face | ...')
        F,D=L['front'],L['side'];h,w=F.shape;a0,a1,b0,b1=B['front'];s.X=a0+(np.arange(w)+.5)*(a1-a0)/w;s.Z=b1-(np.arange(h)+.5)*(b1-b0)/h;s.px=(b1-b0)/h
        dh,dw=D.shape;c0,c1,d0,d1=B['side'];Yv=c0+(np.arange(dw)+.5)*(c1-c0)/dw;Zs=d1-(np.arange(dh)+.5)*(d1-d0)/dh
        Ef=np.isin(F,eye);yy,xx=np.nonzero(Ef);xl,xr=s.X[xx][s.X[xx]<0],s.X[xx][s.X[xx]>0]
        sk=np.isin(F,face+eye+lash+onf);chin=np.flatnonzero(np.isin(F,face).sum(1)>3)[-1];zc=s.Z[chin]
        cx=s.X[np.flatnonzero(np.isin(F[chin-3],face))].mean() # the tip of the chin and the middle between the eyes: the middle of the face
        ex=(np.median(xl)+np.median(xr))/2 if len(xl)>50 and len(xr)>50 else cx;s.xc=xc=float(.5*(cx+ex)) if abs(cx-ex)<.03 else float(ex);ez0,ez1=np.quantile(s.Z[yy],[.02,.98]);s.ez=(ez0,ez1)
        # ---- front: half the width at every height
        W=[];low=[]
        for y in range(h):
            r=np.flatnonzero(sk[y])
            if len(r)<4 or s.Z[y]>ez1+.05: continue
            for x,q in((r[0],-1),(r[-1],1)):
                e=x+q*3;nb=F[y,e] if 0<=e<w else 0;u=q*(s.X[x]+q*s.px/2-xc)
                (low if nb in hair or nb not in [0]+ear+neck else W).append((s.Z[y],u))
        W=np.array(W);low=np.array(low) if low else np.zeros((0,2));ed=np.arange(zc,ez1,.02);K=[(zc-.001,.004)]
        for a,b in zip(ed[:-1],ed[1:]):
            q=W[(W[:,0]>=a)&(W[:,0]<b),1];q2=low[(low[:,0]>=a)&(low[:,0]<b),1]
            if len(q)>=8: m=np.median(q[q>.8*q.max()]) if len(q) else 0;K.append(((a+b)/2,m))
        er=[p for p in O['parts'].values() if num.get(p['item']) in ear and p['view']=='front' and p['area']>200];er_s=[p for p in O['parts'].values() if num.get(p['item']) in ear and p['view']=='side']
        zt=K[-1][0] if len(K)>1 else zc;ex_=np.median([min(abs(p['u'][0]-xc),abs(p['u'][1]-xc)) for p in er if p['z'][1]>ez0-.1] or [0]) # the ears sit on the side of the head
        wide=max(ex_,K[-1][1]*1.02,low[:,1].max()*1.01 if len(low) else 0)
        K=[k for k in K if k[0]<ez0-.02 or k[1]>.93*wide];K.append(((ez0+ez1)/2+.02,wide));s.wide=wide
        # ---- hair: the skull lies inside it
        hf=np.isin(F,hair);hs=np.isin(D,hair)
        def core(M,r): g=grow(grow(M,-r),r)&M;return g if g.sum()>.4*M.sum() else M
        r=int(.03/s.px);hf,hs=core(hf|sk,r),core(hs|np.isin(D,face+eye+lash+onf+ear),r);tk=.1
        for t in T:
            if t[3].split()[0] in('mass','animehair'): tk=next((float(x) for x in t[3].split() if x.replace('.','',1).isdigit()),.1)
        zz=s.Z[np.flatnonzero(hf[:,max(0,int((xc-a0)/(a1-a0)*w)-8):int((xc-a0)/(a1-a0)*w)+8].any(1))];top=float(min(zz.max(),Zs[np.flatnonzero(hs.any(1))].max()))-tk*.75;s.top=top
        zw=ez1+(top-ez1)*.35;hw=[np.ptp(s.X[np.flatnonzero(hf[y])])/2 for y in np.flatnonzero(np.abs(s.Z-zw)<.06) if hf[y].any()];ws=min(max(wide*.98,min(np.median(hw)-tk*.8,wide*1.12)) if hw else wide,wide*1.12)
        for f in(0.,.3,.55,.75,.88,.96,1.): K.append((zw+(top-zw)*f,max(ws*np.sqrt(max(1-f**2.4,0)),.004)))
        K=np.array(sorted(K));w_=lie(hull(K));wz=np.linspace(zc,top,600);ww=w_(wz);wq=blur1(ww,12);ww=ww+(wq-ww)*sm(zc,zc+.07,wz)*sm(0,.12,top-wz);s.w=lambda z:np.interp(z,wz,ww) # a cheek line has no dents
        # ---- side: the profile
        zs_=Zs[np.flatnonzero(np.isin(D,face).sum(1)>3)[-1]];n0=Zs[int(np.argmin([Yv[np.flatnonzero(q)[0]] if q.any() else 9 for q in np.isin(D,face)&(Zs<ez0)[:,None]]))];Zs=Zs+(zc-zs_)*(1-sm(zs_,n0,Zs));say(f'  chin of the side picture moved by {zc-zs_:+.3f}') # chin on chin
        P=[];J=[];fs=np.isin(D,face);fa=np.isin(D,face+eye+lash+onf)
        for y in range(dh):
            r=np.flatnonzero(D[y])
            if len(r) and fs[y,r[0]+2]: P.append((Zs[y],Yv[r[0]]-abs(Yv[1]-Yv[0])/2))
        P=np.array(P)[::-1];P=P[np.r_[True,np.abs(np.diff(P[:,1]))<.05]];P=P[P[:,0]<ez1+.02] # upwards
        zb,yb_=P[-1];pz=np.arange(P[0,0],zb,.002);py=blur1(np.interp(pz,P[:,0],P[:,1]),1.)
        i=int(np.argmin(np.where((pz>zc+.25*(ez0-zc)),py,9)));s.tip=(float(pz[i]),float(py[i]));j=i
        while j>2 and py[j-3:j].mean()>=py[j]-.0002 and pz[i]-pz[j]<.4*(ez0-zc): j-=1 # below the nose: where the line turns forward again
        s.sub=(float(pz[j]),float(py[j]));bz,by=float(pz[-1]),float(py[-1])
        # the jaw line: lowest skin at every place from front to back
        for x in range(0,dw,3):
            r=np.flatnonzero(fs[:,x])
            if len(r) and r[-1]+4<dh and (D[r[-1]+4,x] in neck+[0]) and Zs[r[-1]]<s.sub[0]: J.append((Yv[x],Zs[r[-1]]))
        J=np.array(sorted(J)) if J else np.array([[P[0,1]+.03,zc]]);k=int(np.argmin(J[:,1]));J=J[k:]
        eb=[p for p in er_s];ey0,ez_=(min(p['u'][0] for p in eb),min(p['z'][0] for p in eb)) if eb else (J[-1,0]+.3,ez0-.2);s.ear=(ey0,ez_)
        q=[Yv[np.flatnonzero(fs[y])[-1]] for y in range(dh) if zc+.1<Zs[y]<ez_ and fs[y].any()];ej=max(ey0,(max(q)-.02) if q else ey0) # a round cheek can reach further back than the front of the ear
        G=[(J[0,1],J[0,0])]
        for y,z in J:
            if z>G[-1][0]+.01 and y>G[-1][1]: G.append((z,y))
        G=[g for g in G if g[0]<ez_-.02 and g[1]<ej-.03]+[(max(ez_,G[0][0]+.1)+.04,ej+.015),(ez1,ej+.03),(top,ej+.05)];u_=lie(G);uz=np.linspace(zc,top,500);uy=blur1(u_(uz),8);s.under=lambda z:np.interp(z,uz,uy) # the middle line below the chin
        yc=float(np.interp(zc+.03,P[:,0],P[:,1]))+.02;s.yw=lambda z:np.where(np.asarray(z)<(ez0+ez1)/2,ey0+.03-(ey0+.03-yc)*np.maximum(1-np.clip(s.w(z)/s.w((ez0+ez1)/2),0,1)**1.6,0)**(1/1.6),ey0+.03) # the rim of the jaw, seen from below: a U from ear to ear
        hb=np.array([(Zs[y],Yv[np.flatnonzero(hs[y])[-1]]) for y in np.flatnonzero(hs.any(1))]);back=np.quantile(hb[(hb[:,0]>ez0)&(hb[:,0]<top),1],.8)-tk;back=max(back,ej+.3)
        yfr=min(by,min([Yv[np.flatnonzero(fa[y])[0]] for y in range(dh) if Zs[y]>ez1+.03 and fa[y].any()] or [by+.03])-.03);s.fore=yfr;zf=ez1+.3*(top-ez1) # the forehead
        Q=[(z,y) for z,y in zip(pz[::4],py[::4]) if not s.sub[0]+.004<z<bz-.01]
        db=.05*wide/.54;Q=[(z,y+db*sm(s.tip[0],max(ez0,s.tip[0]+.1),z)) for z,y in Q if z<=s.sub[0]+.004];zn=min(max(ez0,s.tip[0]+.10),ez1-.03);bn=float(np.interp(zn,pz,py));Q+=[(s.tip[0]*.6+zn*.4,bn*.5+s.sub[1]*.5+db*.7),(zn,bn+db),(ez1,by+db*.9),(ez1+.10,by*.6+yfr*.4+db*.4),(zf,yfr)];mid=(yfr+back)/2
        for f in(.35,.6,.8,.92,1.): Q.append((zf+(top-zf)*f,mid-(mid-yfr)*np.sqrt(max(1-f**2.3,0))))
        s.yf0=lie(Q);s.pz,s.py=pz,py;s.bz=bz;m_=lie([(z,y) for z,y in zip(pz[::4],py[::4])]+[((ez0+ez1)/2,by*.7+yfr*.3+.030),(ez1+.09,by*.4+yfr*.6+.012),(zf,yfr)]);s.mz=np.linspace(zc,zf,400);s.my=m_(s.mz);q_=blur1(s.my,9);s.my=s.my+(q_-s.my)*sm(s.tip[0]+.03,s.tip[0]+.09,s.mz) # the profile in the middle, bridge of the nose and all
        A_=[(zc,None)];c=.05;s.yb=lambda z:np.maximum(s.yw(z)+.03,s.under(z)+.004)+(np.where(z<zf,back,mid+(back-mid)*np.sqrt(np.clip(1-((z-zf)/(top-zf))**2.3,0,1)))-np.maximum(s.yw(z)+.03,s.under(z)+.004))*sm(ez_-.05,ez_+.25,z)
        # ---- how pointed the slices are: the outer corners of the eye and the lash are seen in both pictures
        E=[]
        for no in(eye,lash):
            f_=[p for p in O['parts'].values() if num.get(p['item']) in no and p['view']=='front' and p['area']>100];s_=[p for p in O['parts'].values() if num.get(p['item']) in no and p['view']=='side' and p['area']>100]
            if not f_ or not s_: continue
            q=max(s_,key=lambda p:p['area']);x=np.median([max(abs(p['u'][0]-xc),abs(p['u'][1]-xc)) for p in f_]);z=sum(q['z'])/2;U=x/s.w(z);V=(s.yw(z)-q['u'][1])/(s.yw(z)-s.yf0(z))
            if not(.2<U<.97 and .05<V<.99): continue
            t=np.linspace(1.15,3.5,300);e=U**t+V**t-1;E.append(float(t[np.argmin(np.abs(e))]))
        pe=float(np.clip(np.mean(E),1.35,2.3)) if E else 1.75;s.p=lie([(zc,2.),(zc+.35*(ez0-zc),(pe+2.)/2),(ez0,pe),(ez1,pe),(zf,(pe+2.1)/2),(top,2.1)]);s.zc=zc
        say(f'  anime face: middle {xc:+.3f}, half width {wide:.3f}, chin {zc:.3f}, nose tip at height {s.tip[0]:.3f} depth {s.tip[1]:.3f}, below it {s.sub[0]:.3f}, forehead {yfr:.3f}, ears from {ey0:.3f}, skull {top:.3f} high back to {back:.3f}, slices {pe:.2f} (2 = oval, less = pointed)')
        s.masks();s.surface()
    def pic(s):
        """the front picture on the grid of the map"""
        return even_(s.I.img('dressed','front')[...,:3],*s.L['front'].shape)
    def flip(s,M):
        w=M.shape[1];x=2*s.xc-s.X;a0,a1=s.B['front'][:2];c=np.round((x-a0)/(a1-a0)*w-.5).astype(int);o=M[:,np.clip(c,0,w-1)].copy();o[:,(c<0)|(c>=w)]=0;return o
    def masks(s):
        """opening of the eyes, lashes and ink lines, with what hair hides taken from the other side"""
        import pictures_on as PO
        F=s.L['front'];n=s.no;C=s.pic();lum=PO.lab(C.reshape(-1,3))[:,0].reshape(F.shape).astype(np.float32);sk=np.isin(F,n['face']);s.skin=float(np.median(lum[sk]));hid=~np.isin(F,n['face']+n['eye']+n['lash'])&(F>0)
        E=np.isin(F,n['eye']);La=np.isin(F,n['lash']);dark=np.clip((s.skin-lum)/s.skin,0,1);kk=dark[La];lv=max(.22,float(np.quantile(kk,.8))*.5) if len(kk) else .4;s.lv=lv
        r_=max(1,int(.012/s.px));K=np.where(grow(La,1)&~grow(np.isin(F,n['hair']),r_),dark,0) # the ink line round a strand of hair is no lash
        # the whole eye, by its colours: what is white or coloured and not skin, round the eye of the map
        X=PO.lab(C.reshape(-1,3)).reshape(C.shape);sx=np.median(X[sk],0);ew=X[E];ew=np.median(ew[ew[:,0]>np.quantile(ew[:,0],.7)],0);ws=np.array([.7,1.6,1.6]);t=((X-sx)*ws@((ew-sx)*ws))/max(float((((ew-sx)*ws)**2).sum()),1e-6);far=int(.05*s.wide/.54/s.px)
        cand=np.isin(F,n['face']+n['eye']+n['lash'])&grow(E,far)&((t>.5)&(dark<.3)|E)
        g=grow(E,2)
        for _ in range(3*far):
            q=grow(g,1)&cand|g
            if (q==g).all(): break
            g=q
        E=grow(grow(g&cand|E,4),-4);E=grow(grow(E,-3),3)
        lf=lambda M,q:M[:,s.X*q>s.xc*q].sum();uneven=min(lf(E|La,1),lf(E|La,-1))<.85*max(lf(E|La,1),lf(E|La,-1)) # one eye is partly behind hair
        hd=hid&~grow(~hid,2);mir=lambda M,w:np.where(hd,np.maximum(M,s.flip(M)*w),M) if uneven else M
        ink_=(La|grow(La,2)&~E)&(dark>lv*.5);bad=~E|grow(ink_,1)&~(E&~grow(La,2));cl=C.copy();ok=~bad
        if uneven: fl=s.flip(ok)&hd;cl[fl]=s.flip(cl)[fl];ok=ok|fl
        E=mir(E.astype(np.float32),1.);s.E=Map2(soft2(E,4),s.B['front']);s.K=Map2(soft2(mir(K/max(lv,1e-3)*.5,1.),1),s.B['front'])
        s.eyepic=PO.fill(cl.astype(np.float32),ok.astype(np.float32),int(.07/s.px)) # the eye without the lash over it, so that nothing dark shows beside the lash when the head turns
        # ink lines on bare skin: mouth, nose, the fold of the lid
        in_=grow(sk,-int(.012/s.px));loc=soft2(np.where(in_,dark,0),40)/np.maximum(soft2(in_,40),1e-3);d=np.where(in_,np.clip(dark-loc,0,1),0);M=d>.10
        import pmap as PT
        keep=np.zeros_like(M);cols=[]
        for r in PT.runs(M):
            N=sum(b-a for _,a,b in r);H=(max(q[0] for q in r)-r[0][0]+1);W=max(q[2] for q in r)-min(q[1] for q in r)
            if N<8 or max(H,W)*s.px<.018 or N>.35*H*W and min(H,W)*s.px>.03: continue
            for y,a,b in r: keep[y,a:b]=True
            cols.append((N,max(H,W)*s.px))
        s.M=Map2(soft2(np.where(grow(keep,2),d,0)/.2,0),s.B['front'],R=24);k=keep&(d>.18)
        # shading that is drawn on the skin (blush, a cel shadow) stays, everything else is one clean colour
        base=np.median(C[sk],0);bl=grow(keep,int(.008/s.px))|~grow(sk,-int(.010/s.px));cc=PO.fill(C.astype(np.float32),(~bl).astype(np.float32),int(.09/s.px));df=np.linalg.norm((PO.lab(cc.reshape(-1,3)).reshape(cc.shape)-sx)*np.array([1.,1.6,1.6]),axis=2);sh=(df>.028)&grow(sk,int(.012/s.px));sh=grow(grow(sh,-3),3);big=np.zeros_like(sh)
        nh=grow(np.isin(F,n['hair']),int(.02/s.px)) # the shadow of a lock of hair is no paint: the lock is a solid and may move
        for r in PT.runs(sh):
            N=sum(b-a for _,a,b in r)
            if N*s.px**2>.0012 and sum(int(nh[y,a:b].sum()) for y,a,b in r)<.3*N:
                for y,a,b in r: big[y,a:b]=True
        w_=soft2(big,3)[...,None];s.skinpic=base*(1-w_)+np.where(big[...,None],cc,base)*w_;s.shaded=float(big.sum()/max(sk.sum(),1))
        s.ink=np.median(C[k],0) if k.sum()>20 else np.array([.35,.2,.2]);s.lashcol=np.median(C[La&(dark>lv)],0) if (La&(dark>lv)).any() else np.array([.1,.08,.12]);s.skincol=np.median(C[sk],0);s.say(f'  ink lines on the face: {len(cols)}; lashes darker than {lv:.2f}')
    def front(s,x,z,nose=True):
        """how far forward the skin is at a place of the front picture"""
        z=np.clip(z,s.zc,s.top);w=np.maximum(s.w(z),.004);u=np.clip(np.abs(x-s.xc)/w,0,1);p=s.p(z);e=.07;ue=np.clip((np.sqrt(u*u+e*e)-e)/(np.sqrt(1+e*e)-e),0,1);v=np.clip(1-ue**p,0,1)**(1/p);y=s.yw(z)-(s.yw(z)-s.yf0(z))*v
        if nose:
            d=np.interp(z,s.mz,s.my-s.yf0(s.mz),left=0,right=0);d=np.minimum(d,.02);t,sb=s.tip[0],s.sub[0];S=s.wide/.54*np.interp(z,[sb-.02,sb,t,s.ez[0],s.ez[1],s.ez[1]+.15],[.10,.060,.034,.045,.055,.12]);a=np.abs(x-s.xc);c=.006;y=y+d*np.exp(-(np.sqrt(a*a+c*c)-c)/S)*(1-sm(.6,1,u))
            r=.016*np.exp(-np.maximum(s.E(x,z),0)/(.09*s.wide)) if s.E.any else 0;y=y+r*(1-sm(.8,1,u)) # shallow sockets
        return y
    def surface(s):
        import openvdb as V,sdf as S
        nz=420;t=np.linspace(0,1,nz);z=s.zc+(s.top-s.zc)*(t-.10*np.sin(2*np.pi*t)/(2*np.pi)*1.);a=np.linspace(-np.pi/2,np.pi/2,301);u=np.sin(a);R=[]
        ab=np.linspace(np.pi/2,3*np.pi/2,122)[1:-1]
        for q in z:
            w=float(s.w(q));x=s.xc+w*u;yf=s.front(x,np.full(len(x),q));yw,yb=float(s.yw(q)),float(s.yb(q));xb=s.xc+w*np.sin(ab);yb_=yw+(yb-yw)*np.abs(np.cos(ab))**.9;R.append(np.r_[np.c_[x,yf,np.full(len(x),q)],np.c_[xb,yb_,np.full(len(xb),q)]])
        P=np.concatenate(R);m=len(R[0]);i=np.arange(nz-1)[:,None]*m;j=np.arange(m)[None];j2=(j+1)%m;q=np.stack([i+j,i+j2,i+m+j2,i+m+j],-1).reshape(-1,4);n=len(P);P=np.r_[P,[R[0].mean(0)-[0,0,.002]],[R[-1].mean(0)+[0,0,.004]]];j=j[0];j2=j2[0];T=np.r_[q[:,[0,1,2]],q[:,[0,2,3]],np.c_[np.full(m,n),j2,j],np.c_[np.full(m,n+1),(nz-1)*m+j,(nz-1)*m+j2]].astype(np.uint32)
        vx=.004;g=V.FloatGrid.createLevelSetFromPolygons(P.astype(np.float32),triangles=T,transform=V.createLinearTransform(voxelSize=vx),halfWidth=14.);lo=np.floor(P.min(0)/vx).astype(int)-16;hi=np.ceil(P.max(0)/vx).astype(int)+16;D=np.empty(hi-lo,np.float32);g.copyToArray(D,ijk=tuple(int(x) for x in lo));s.lo,s.hi=P.min(0)-.01,P.max(0)+.01
        def f(p):
            q=np.asarray(p,np.float32)/vx-lo;c=np.clip(q,0,np.array(D.shape)-1.001);i=c.astype(int);t=c-i;r=0
            for a in(0,1):
                for b in(0,1):
                    for e in(0,1): r=r+D[i[:,0]+a,i[:,1]+b,i[:,2]+e]*(t[:,0] if a else 1-t[:,0])*(t[:,1] if b else 1-t[:,1])*(t[:,2] if e else 1-t[:,2])
            return (r+np.linalg.norm(q-c,axis=1)*vx).astype(np.float32)
        s.f=f
        # the skin as a height field with its slope, for what lies on it
        xs=np.linspace(-1.02,1.02,360)*s.wide*1.13+s.xc;zs=np.linspace(s.zc,min(s.ez[1]+.5,s.top),420);G=np.stack([s.front(xs,np.full(len(xs),q)) for q in zs]);gz,gx=np.gradient(G,zs[1]-zs[0],xs[1]-xs[0]);sl=np.minimum(np.sqrt(1+gx**2+gz**2),4.)
        def at(A_):
            def h(x,z):
                X=np.clip((x-xs[0])/(xs[1]-xs[0]),0,len(xs)-1.01);Y=np.clip((z-zs[0])/(zs[1]-zs[0]),0,len(zs)-1.01);i,j=X.astype(int),Y.astype(int);a,b=X-i,Y-j;return (A_[j,i]*(1-a)+A_[j,i+1]*a)*(1-b)+(A_[j+1,i]*(1-a)+A_[j+1,i+1]*a)*b
            return h
        s.Y,s.sl=at(G),at(sl)
    # ---- the pieces
    def skinpiece(s):
        import sdf as S
        hair=any(t[3].split()[0]=='animehair' for t in s.T)
        if hair: s.hair()
        nk=None;q=[]
        for v in('front','side'):
            K=np.isin(s.L[v],s.no['neck']);b=s.B[v]
            if K.sum()<50: break
            h_,w_=K.shape;y=np.flatnonzero(K.any(1));n_=K.sum(1);full=np.flatnonzero(n_>.93*np.quantile(n_[y],.6));i=full[0];x=np.flatnonzero(K[min(i+3,h_-1)]);q.append((b[3]-(i+.5)*(b[3]-b[2])/h_,b[0]+x[0]*(b[1]-b[0])/w_,b[0]+(x[-1]+1)*(b[1]-b[0])/w_))
        if len(q)==2: z0=min(q[0][0],q[1][0])-.04;nk=(z0,min(s.ez[0],z0+.45),q[0][1]+.012,q[0][2]-.012,q[1][1]+.012,q[1][2]-.012)
        def f(p):
            p=np.asarray(p,np.float32);d=s.f(p);k=np.flatnonzero((d<.05)&(p[:,1]<s.yw(p[:,2])-.02)&(p[:,2]<s.ez[1]+.15))
            if len(k) and s.E.any: d[k]=S.smax(d[k],-np.maximum(s.E(p[k,0],p[k,2])-.001,(p[k,1]-s.Y(p[k,0],p[k,2])-.11)/s.sl(p[k,0],p[k,2])).astype(np.float32),.004)
            if hair:
                k=np.flatnonzero((d<.05)&(p[:,2]>s.ez[0]-.45));bk=sm(s.yw(p[k,2])-.02,s.yw(p[k,2])+.10,p[k,1])*.35
                if len(k): d[k]=S.smax(d[k],s.form(p[k])+.05-.5*(1-np.maximum(sm(s.yw(p[k,2])-.30,s.yw(p[k,2])-.05,p[k,1]),sm(s.ez[1]+.20,s.ez[1]+.40,p[k,2])))-.4*(1-sm(s.ez[0]-.1-bk,s.ez[0]+.12-bk,p[k,2])),.01)
            if nk is not None: # the neck goes on up into the head, also where hair would hide it
                z0,z1,x0,x1,y0,y1=nk;t=np.clip((p[:,2]-z0)/.25,0,1)*.03;a,b=(x1-x0)/2-t,(y1-y0)/2-t;x,y=p[:,0]-(x0+x1)/2,p[:,1]-(y0+y1)/2;q=np.hypot(x/a,y/b);e=np.maximum(np.hypot(x,y)*(1-1/np.maximum(q,1e-3)),np.maximum(z0-p[:,2],p[:,2]-z1));e=np.where(q<1e-3,np.maximum(-min(a.min(),b.min()),np.maximum(z0-p[:,2],p[:,2]-z1)),e);d=np.minimum(d,e)
            return d.astype(np.float32)
        lo,hi=np.float32(s.lo),np.float32(s.hi)
        if nk is not None: lo=np.minimum(lo,np.float32([nk[2],nk[4],nk[0]])-.01);hi=np.maximum(hi,np.float32([nk[3],nk[5],nk[1]])+.01)
        return f,lo,hi
    def eyes(s):
        """the eye: a gently curved surface behind the opening"""
        def f(p):
            x,z=p[:,0],p[:,2];y=(p[:,1]-s.Y(x,z))/s.sl(x,z);return np.maximum(s.E(x,z)-.03,np.maximum(.022-y,y-.05)).astype(np.float32)
        return f,np.float32([s.E.u[0]-.04,s.lo[1],s.E.z[0]-.04]),np.float32([s.E.u[1]+.04,s.yw(s.ez[1])+.05,s.E.z[1]+.04])
    def lashes(s):
        """a thick solid line that stands forward of the lid, tapering to the point of its wing"""
        import sdf as S
        def f(p):
            x,z=p[:,0],p[:,2];e=s.K(x,z);y=(p[:,1]-s.Y(x,z))/s.sl(x,z);t=.004+.020*np.sqrt(np.clip(-e/.018,0,1));return S.smax(e,np.maximum(-t-y,y-.026),.003).astype(np.float32)
        return f,np.float32([s.K.u[0]-.01,s.lo[1]-.03,s.K.z[0]-.01]),np.float32([s.K.u[1]+.01,s.yw(s.ez[1])+.05,s.K.z[1]+.01])
    def lines(s):
        def f(p):
            x,z=p[:,0],p[:,2];e=s.M(x,z);y=(p[:,1]-s.Y(x,z))/s.sl(x,z);return np.maximum(e,np.maximum(-.0022-y,y-.012)).astype(np.float32)
        if not s.M.any: return None
        return f,np.float32([s.M.u[0]-.01,s.lo[1]-.02,s.M.z[0]-.01]),np.float32([s.M.u[1]+.01,s.yw(s.ez[1])+.05,s.M.z[1]+.01])
    def brows(s):
        import sdf as S
        num={t[1]:i for i,t in enumerate(s.T,1)};M=np.isin(s.L['front'],[i for k,i in num.items() if 'brow' in k])
        if M.sum()<20: raise ValueError('the brows are not on the front map')
        M=grow(grow(M,7),-7);M=grow(grow(M,-2),2);m=Map2(soft2(M,3),s.B['front'])
        def f(p):
            x,z=p[:,0],p[:,2];e=m(x,z);y=(p[:,1]-s.Y(x,z))/s.sl(x,z);t=.002+.008*np.sqrt(np.clip(-e/.014,0,1));return S.smax(e,np.maximum(-t-y,y-.02),.002).astype(np.float32)
        return f,np.float32([m.u[0]-.01,s.lo[1]-.03,m.z[0]-.01]),np.float32([m.u[1]+.01,s.yw(s.ez[1])+.05,m.z[1]+.01])
    # ---- ears and hair
    def ears(s):
        """each ear: the outline of the side picture on a leaf that leaves the head in front and stands off behind, as far as the front picture shows it"""
        import sdf as S
        O=s.O;num={t[1]:i for i,t in enumerate(s.T,1)};M=np.isin(s.L['side'],s.no['ear'])
        if M.sum()<50: raise ValueError('the ears are not on the side map')
        M=closed_(M);r=int(.02/s.px);M=grow(grow(M,-r),r)&M;m=Map2(soft2(M,4),s.B['side']);out=[max(abs(p['u'][0]-s.xc),abs(p['u'][1]-s.xc)) for p in O['parts'].values() if num.get(p['item']) in s.no['ear'] and p['view']=='front' and p['area']>200];y0,y1=m.u;z0,z1=m.z;out=float(np.median(sorted(out)[-2:])) if out else s.wide*1.15
        def f(p):
            x=np.abs(p[:,0]-s.xc);y,z=p[:,1],p[:,2];e=m(y,z);t=np.clip((y-y0)/(y1-y0),0,1);w=s.w(np.clip(z,s.ez[0],None));X=w-.02+(out-w+.02)*t**.75;rim=.016*np.exp(-((e+.022)/.014)**2);bowl=.020*np.clip(-(e+.03)/.05,0,1);h=X+rim-bowl;th=.022+.05*(1-t);return S.smax(e,np.maximum(x-h,h-th-x)*.8,.012).astype(np.float32)
        a=out+.05;return f,np.float32([s.xc-a,y0-.02,z0-.02]),np.float32([s.xc+a,y1+.02,z1+.02])
    def hair(s,th=.07):
        """drawn hair: a smooth form as large as the hair in all pictures; every picture cuts the locks out of the side of it that it looks at. Locks that stand off (one on top, tips) are strands of their own"""
        import sdf as S
        import pmap as PT
        n=s.no;on_=[i for i,t in enumerate(s.T,1) if 'brow' in t[1] or i in n['eye']+n['lash']] # a brow that shows through the hair cuts no slot into it
        def behind(L): K=np.where(np.isin(L,on_),0,L);return PT.nearest_label(K,L>0,80)
        V={v:(behind(s.L[v]),s.B[v]) for v in s.L};H={v:np.isin(L,n['hair']) for v,(L,_) in V.items()};bare=[i for i,t in enumerate(s.T,1) if i in n['face']+n['eye']+n['lash'] or 'neck' in t[1] or t[3].split()[0] in('raised','flat','paint') and i not in n['hair']]
        r=int(.045/s.px);G=lambda M,r=r:grow(grow(M,-r),r)&M;on=[i for i,t in enumerate(s.T,1) if i in bare+n['ear'] and 'neck' not in t[1]];co={v:G(closed_(M|np.isin(V[v][0],on)),int((.075 if v=='front' else .045)/s.px)) for v,M in H.items()}
        ax=lambda v:(V[v][1][0]+(np.arange(H[v].shape[1])+.5)*(V[v][1][1]-V[v][1][0])/H[v].shape[1],V[v][1][3]-(np.arange(H[v].shape[0])+.5)*(V[v][1][3]-V[v][1][2])/H[v].shape[0])
        zs=np.linspace(0,2,401)
        def edges(v,M):
            u,z=ax(v);o=np.full((len(zs),2),np.nan)
            for i,q in enumerate(zs):
                y=int(np.argmin(np.abs(z-q)));x=np.flatnonzero(M[y])
                if len(x) and abs(z[y]-q)<.01: a=u[x];o[i]=a.min(),a.max()
            return o
        F,D=edges('front',co['front']&H['front']),edges('side',co['side']&H['side']);okf,okd=np.isfinite(F[:,0]),np.isfinite(D[:,0]);tz=zs[min(np.flatnonzero(okf)[-1],np.flatnonzero(okd)[-1])];lowz=min(zs[np.flatnonzero(okf)[0]],zs[np.flatnonzero(okd)[0]])
        k=zs<=tz;Z=zs[k];F,D=F[k],D[k];mid=(s.ez[0]+s.ez[1])/2
        def run(a,sg,frm,st=.0012): # upwards as seen; below 'frm' it never comes in again
            a=np.interp(Z,Z[np.isfinite(a)],a[np.isfinite(a)]);i=int(np.argmin(np.abs(Z-frm)))
            for j in range(i-1,-1,-1): a[j]=max(a[j]*sg,a[j+1]*sg-st)*sg
            return a
        l,r_=run(F[:,0],-1,mid),run(F[:,1],1,mid);yf=run(D[:,0],-1,s.ez[1]+.1);yb=run(D[:,1],1,mid);nz=s.ez[0]-.15;i_=int(np.argmin(np.abs(Z-nz)));yn=run(D[:,1],1,nz,.006);yb=np.where(Z<nz,yn-yn[i_]+yb[i_],yb);yb=yb+(blur1(yb,14)-yb)*(1-sm(nz-.05,nz+.1,Z));yf=np.minimum(yf,np.interp(Z,np.linspace(0,s.top,50),s.yf0(np.linspace(0,s.top,50)))-.035)
        calm=lambda a:a+(blur1(a,9)-a)*sm(0,.12,tz-Z);l,r_,yf,yb=[calm(a) for a in(l,r_,yf,yb)];l=np.minimum(l,np.where(Z<s.top,s.xc-s.w(Z)-.02,9));r_=np.maximum(r_,np.where(Z<s.top,s.xc+s.w(Z)+.02,-9))
        # closed on top by a dome, open below
        zt=max(zs[np.flatnonzero(okf)[-1]],zs[np.flatnonzero(okd)[-1]])+.012;kc=Z<=tz-.10;Zc=Z[kc][-1];a_=zt-Zc;l,r_,yf,yb=[a[kc] for a in(l,r_,yf,yb)];Z=Z[kc];t=np.linspace(0,1,28)[1:]
        def ex(lo_,hi_): # each closes in the oval that goes on from where its rim leans already
            W=(hi_-lo_)/2;m=float(np.clip(-(W[-1]-W[-25])/(Z[-1]-Z[-25])/W[-1]*a_,0,.47));s0=m/(1-m);e=np.sqrt(np.maximum(1-(s0+(1-s0)*t)**2,1e-4)/(1-s0*s0));c=(lo_[-1]+hi_[-1])/2;return [np.r_[q[0],q,c+(q[-1]-c)*e] for q in(lo_,hi_)]
        Zd=np.r_[-.1,Z,Zc+a_*t];A=np.stack(ex(l,r_)+ex(yf,yb),1);cx,cy=(A[:,0]+A[:,1])/2,(A[:,2]+A[:,3])/2;hx,hy=(A[:,1]-A[:,0])/2,(A[:,3]-A[:,2])/2;sl=1/np.sqrt(1+np.maximum(np.abs(np.gradient(hx,Zd)),np.abs(np.gradient(hy,Zd)))**2);P_=2-(2-np.minimum(s.p(np.clip(Zd,s.zc,s.top))+.15,2))*(1-sm(s.ez[1]+.05,s.ez[1]+.3,Zd)) # beside the face the hair lies as close as the face is pointed
        def form(p):
            z=np.clip(p[:,2],Zd[0],Zd[-1]);q=lambda a:np.interp(z,Zd,a);x,y=p[:,0]-q(cx),p[:,1]-q(cy);n_=np.where(y<0,q(P_),2.);k=((np.abs(x)/q(hx))**n_+(np.abs(y)/q(hy))**n_)**(1/n_);R=np.hypot(x,y);d=np.where(k>1e-3,R*(1-1/np.maximum(k,1e-3)),-np.minimum(q(hx),q(hy)))*q(sl);d=np.maximum(d,-np.minimum(q(hx),q(hy)));h=np.maximum(Zd[0]-p[:,2],p[:,2]-Zd[-1]);return np.where(h>0,np.sqrt(np.maximum(d,0)**2+h*h),np.maximum(d,-(Zd[-1]-p[:,2])-1e-3 if False else d)).astype(np.float32)
        lo,hi=np.float32([A[:,0].min(),A[:,2].min(),-.0]),np.float32([A[:,1].max(),A[:,3].max(),Zd[-1]]);s.form=form;cut={}
        # single thin locks that hang over the forehead or before the face are tubes of their own, not slots in the form
        import locks as LK
        thin={};gone={v:np.zeros_like(H[v]) for v in('front','side') if v in H}
        SL,g_=LK.sidelocks(H,{v:V[v][0] for v in gone},ax,s.px,n['hair'],s.wide,s.xc,s.ear[0])
        for v in g_: gone[v]|=g_[v]
        for v in gone:
            u_,z_=ax(v);px=s.px;H_=H[v]&~gone[v];wide_=G(H_,max(2,int(.030/px)));Lb=V[v][0];o=[];mk=lambda a,b:(np.clip(((u_[-1]-u_[0])**-1*(a-u_[0])*(len(u_)-1)).round().astype(int),0,len(u_)-1),np.clip(((z_[0]-b)/px).round().astype(int),0,len(z_)-1))
            for C,r_n in LK.paths(H_&~grow(wide_,1),wide_,u_,z_,px,.13,True):
                w_=C[:,2]+.018;a,c=mk(C[:,0]-w_,C[:,1]);b,_=mk(C[:,0]+w_,C[:,1]);A1,B1=Lb[c,a],Lb[c,b];free=~np.isin(A1,n['hair'])&~np.isin(B1,n['hair']);bare_=np.isin(A1,bare)|np.isin(B1,bare)
                if free.mean()<.6 or C[0,1]<C[-1,1] or C[:,1].min()>s.ez[1]+.45: continue
                if (bare_.mean()<.5 or abs(C[:,0].mean()-s.xc)>.8*s.wide if v=='front' else C[-1,1]>s.ez[1]+.2 or (C[:,0].mean()>np.interp(C[:,1].mean(),Zd,cy)-.3*np.interp(C[:,1].mean(),Zd,hy))): continue
                o.append(C)
                for y,a,b in r_n: gone[v][y,a:b]=True
            thin[v]=o
        for v,(L,b) in V.items():
            kc_=int(.010/s.px);Hv=H[v]&~gone[v] if v in gone else H[v];Hc=grow(grow(Hv,kc_),-kc_);Hc=G(Hc,kc_);M=Hc|((L>0)&~np.isin(L,bare+(n['ear'] if v!='back' else []))&grow(closed_(H[v]),r)&~(grow(gone[v],2) if v in gone else False));cut[v]=Map2(soft2(M,4),b)
        sil={v:Map2(soft2(closed_(s.L[v]>0),2),V[v][1]) for v in('front','side') if v in V}
        dirs=[('front',np.float32([0,-1,0]),0),('back',np.float32([0,1,0]),0),('side',None,1)]
        def g(p):
            d=form(p);o=np.array(np.maximum(d,-d-th),np.float32);k=np.flatnonzero(o<.05)
            if len(k):
                P=p[k];N=S.grad(form,P,.01);top=np.clip(N[:,2],0,1)**2;w=np.zeros(len(k));a=np.zeros(len(k));N2=N.copy();N2[:,2]=0;N2/=np.linalg.norm(N2,axis=1,keepdims=True)+1e-6
                as_=sm(.0,.04,cut['front'](2*s.xc-P[:,0],P[:,2]))*(cut['front'](P[:,0],P[:,2])<0)*(P[:,0]<s.xc) if 'front' in cut else 0. # a parting: the side that no side picture shows has hair where the other has none
                for v,q,i in dirs:
                    if v not in cut: continue
                    c=np.clip((N2@q) if q is not None else np.abs(N2[:,0])*.9,0,1)**8*(1.6 if v=='front' else 1.)*(1-as_ if v=='side' else 1.)+1e-9;a+=c*np.clip(cut[v](P[:,i],P[:,2]),-.08,.08);w+=c
                e=a/w;
                for v,q,i in dirs: # where a picture shows skin well beside any hair, no hair stands before it
                    if v!='back' and v in cut: e=np.maximum(e,np.clip(cut[v](P[:,i],P[:,2]),-.2,.2)-.045-.4*sm(*((.25,.75) if v=='front' else (.0,.5)),N2[:,1])-(.4*as_ if v=='side' else 0.))
                for v,i in(('front',0),('side',1)): # background in a picture: no hair there, so its lower edge gets the drawn curls
                    if v in sil: e=np.maximum(e,np.clip(sil[v](P[:,i],P[:,2]),-.2,.2))
                e=np.minimum(e,.2-.24*sm(Zc-.04,Zc+.02,P[:,2]));e=e*(1-top)-.05*top;h=np.clip(-e/.035,0,1);b=.028*(1-np.sqrt(np.clip(1-(1-h)**2,0,1)));q=np.maximum(d[k]+b,-d[k]-th);o[k]=S.smax(q,e,.006)
            return o
        U=[(g,lo-.01,hi+.01)];soft=set()
        # strands that stand off the form
        taken={v:np.zeros_like(M) for v,M in H.items()}
        def strands(v):
            import pmap as PT
            u,z=ax(v);R=H[v]&~grow(co[v],3);o=[]
            for q in PT.runs(R):
                N=sum(b-a for _,a,b in q);
                if N*s.px**2<.0035: continue
                M=np.zeros_like(R)
                for y,a,b in q: M[y,a:b]=True
                yy=[y for y,_,_ in q];y0,y1=max(min(yy)-4,0),max(yy)+5;xx=np.flatnonzero(M.any(0));x0,x1=max(xx[0]-4,0),xx[-1]+5;m=M[y0:y1,x0:x1];g_=m&grow(co[v],8)[y0:y1,x0:x1]
                if not g_.any(): continue
                st=max(2,int(.018/s.px));C=[];seen=g_.copy();f=g_
                while True:
                    nw=seen
                    for _ in range(st): nw=grow(nw,1)&m
                    new=nw&~seen
                    if not new.any(): break
                    j,i=np.nonzero(new);C.append((u[x0+i].mean(),z[y0+j].mean(),len(i)/st*s.px/2));seen=nw
                if len(C)>=4:
                    o.append(np.array(C))
                    if max(c[1] for c in C)>=tz-.02: taken[v]|=M
            return o
        A_,B_=strands('front'),strands('side') if 'side' in H else [];used=set();T=[]
        for a in A_:
            best=None
            for i,b in enumerate(B_):
                if i in used or a[:,1].max()<tz or b[:,1].max()<tz: continue # only what stands up on top is surely the same strand in both
                q=(min(a[:,1].max(),b[:,1].max())-max(a[:,1].min(),b[:,1].min()))/max(np.ptp(a[:,1]),np.ptp(b[:,1]))
                if q>.5 and (best is None or q>best[0]): best=(q,i)
            if a[:,1].max()<tz-.02: continue # the leaves show it
            t=np.linspace(0,1,14);ip=lambda c,j:np.interp(t,np.linspace(0,1,len(c)),c[:,j])
            if best: used.add(best[1]);b=B_[best[1]];P=np.stack([ip(a,0),ip(b,0),(ip(a,1)+ip(b,1))/2],1);rr=np.minimum(ip(a,2),ip(b,2))
            else: z_=ip(a,1);zq=np.clip(z_,Z[0],tz-.02);P=np.stack([ip(a,0),np.interp(zq,Zd,cy),z_],1);rr=ip(a,2)
            rr=np.minimum(rr,.09);rr[-3:]*=[.75,.5,.12];T.append((P,np.maximum(rr,.003)))
        for i,b in enumerate(B_):
            if i in used or b[:,1].max()<tz: continue
            t=np.linspace(0,1,14);ip=lambda c,j:np.interp(t,np.linspace(0,1,len(c)),c[:,j]);P=np.stack([np.full(14,s.xc),ip(b,0),ip(b,1)],1);rr=np.minimum(ip(b,2),.09);rr[-3:]*=[.75,.5,.12];T.append((P,np.maximum(rr,.003)))
        rim_=lambda M:grow(M&~G(M,int(.055/s.px)),int(.035/s.px))&M;own={v:Map2(soft2(rim_(grow(grow(H[v]&~gone[v]&~grow(taken[v],2),2),-2)),2),V[v][1]) for v in gone}
        # tips and curls that stick out at the rim: flat leaves, as thick as they are wide, cut out of the picture that shows them
        def leaf(v,ang):
            c_,s_=np.cos(ang),np.sin(ang)
            def h(p):
                z=np.clip(p[:,2],Zd[0],Zd[-1]);x,y=p[:,0]-np.interp(z,Zd,cx),p[:,1]-np.interp(z,Zd,cy);d=form(p)
                if v=='front': e=own[v](p[:,0],p[:,2]);q=np.abs(y)
                elif ang==0: e=own[v](p[:,1],p[:,2]);q=np.abs(x)+9*np.maximum(-y-.55*np.interp(z,Zd,hy),0)*(p[:,2]<tz-.1)
                else: e=own[v](np.interp(z,Zd,cy+hy)+d,p[:,2]);q=np.abs(x*c_-y*s_)+9*np.maximum(-(x*s_+y*c_),0)
                t=.008+.085*np.sqrt(np.clip(-e/.07,0,1));w=dict(front='side',side='front')[v];e=np.maximum(e,sil[w](p[:,1 if w=='side' else 0],p[:,2])-.01) if w in sil else e;e=e+(9*np.maximum(p[:,2]-Zc+.05,0) if ang else 0);return S.smax(S.smax(e,q-t,.008),np.maximum(-d-.025,d-.30),.008).astype(np.float32)
            return h
        for v,ang in(('front',0.),('side',0.),('side',.75),('side',-.75)):
            if v in own: soft.add(len(U));U.append((leaf(v,ang),np.float32([lo[0]-.3,lo[1]-.3,0]),np.float32([hi[0]+.3,hi[1]+.3,hi[2]+.3])))
        for P,rr in T:
            q=P[:1].astype(np.float32)
            for _ in range(12): q=q-S.grad(form,q,.01)*(form(q)+.045)[:,None]*.8 # its root sits in the hair
            if np.linalg.norm(q[0]-P[0])>.12 and P[:,2].max()<tz: continue
            if P[:,2].max()<tz and form(P.astype(np.float32)).max()<.07: continue # a small curl at the rim is not worth a hook
            P=np.r_[q,P];rr=np.r_[rr[0],rr];U.append(S.tube(P,rr,.55 if rr.max()>.03 else 1.))
        def clear(P,r): # pushed out of the skin where it would lie in it
            P=P.astype(np.float32)
            if not hasattr(s,'f'): return P
            for _ in range(12):
                d=s.f(P);P=P+S.grad(s.f,P,.01)*np.maximum(r+.014-d,0)[:,None];P[:,0]+=np.where(d<-.04,.03*np.sign(P[:,0]-s.xc),0) # deep inside the field is flat: sideways out
            return P
        def lead(P,r): # a hanging lock: from inside the form to its tip, never in the face
            q=(P[:1]+np.float32([[0,0,.13],[0,0,.05]])).astype(np.float32) # its root lies higher up, where the hair is whole
            for _ in range(12): q=q-S.grad(form,q,.01)*(form(q)+np.float32([.03,.012]))[:,None]*.8
            return np.r_[q,P],np.r_[r[0],r[0],r]
        sd=sorted(thin.get('side',[]),key=lambda c:c[:,0].min());fr=sorted(thin.get('front',[]),key=lambda c:abs(c[:,0].mean()-s.xc));t=np.linspace(0,1,16)
        for i,a in enumerate(fr):
            ip=lambda c,j:np.interp(t,np.linspace(0,1,len(c)),c[:,j]);x,z=ip(a,0),ip(a,1);r=ip(a,2)*np.interp(t,[0,.7,1],[1,.9,.12]);fy=s.front(x,z)-.055-r;y0=float(np.interp(z[0],Zd,cy-hy))+.01
            if sd: b=sd[min(i*len(sd)//max(len(fr),1),len(sd)-1)];y=np.interp(z[::-1],b[::-1,1],b[::-1,0])[::-1];y=y+(y0-y)*(1-sm(0,.35,t))
            else: y=y0+(fy-.05-y0)*sm(0,1,t)
            P,r=lead(np.stack([x,np.minimum(y,fy),z],1),r);P[2:]=np.stack([blur1(P[2:,j],1.3) for j in range(3)],1);U.append(S.tube(P,np.maximum(r,.003),.75))
        for q in LK.gathers(s)+SL:
            if len(q)==2: P=clear(*q);P[1:-1]=(P[:-2]+2*P[1:-1]+P[2:])/4;P,r=lead(P,q[1]);q=S.tube(P,np.maximum(r,.006),.75)
            U.append(q)
        s.say(f'  hair: a form {lowz:.2f} to {tz:.2f} high, {len(T)} strands that stand off, {len(fr)} single locks over the face, {len(SL)} beside it')
        def f(p):
            d=None
            for i_,(h,a,b) in enumerate(U):
                far=np.linalg.norm(np.maximum(np.maximum(a-p,p-b),0),axis=1);k=far<.05;e=np.array(far,np.float32)+.0
                if k.any(): e[k]=h(p[k])
                d=e if d is None else S.smin(d,e,.028 if i_ in soft else .01)
            return d.astype(np.float32)
        return f,np.float32(np.min([a for _,a,_ in U],0)),np.float32(np.max([b for _,_,b in U],0))
def even_(im,h,w):
    """a picture at another size, without steps"""
    H,W=im.shape[:2];y=np.clip((np.arange(h)+.5)*H/h-.5,0,H-1.01);x=np.clip((np.arange(w)+.5)*W/w-.5,0,W-1.01);i,j=y.astype(int),x.astype(int);t=(y-i)[:,None,None];u=(x-j)[None,:,None];g=lambda a,b:im[np.ix_(a,b)].astype(np.float32);return (g(i,j)*(1-u)+g(i,j+1)*u)*(1-t)+(g(i+1,j)*(1-u)+g(i+1,j+1)*u)*t
def closed_(M):
    import pmap as PT
    return PT.closed(M)
_H={}
def head(I,O,say=print):
    if I.d not in _H: _H[I.d]=Head(I,O,say)
    return _H[I.d]
def eyepicture(I,O):
    """writes the cleaned picture of the eyes as a picture set of its own: work/NAME/animeeyes/front.png"""
    import pics as P
    h=head(I,O,lambda *a:None);d=f'{I.d}/animeeyes';os.makedirs(d,exist_ok=True);c=np.clip(h.eyepic,0,1);P.save(d+'/front.png',np.dstack([c,np.ones(c.shape[:2])]));p=f'{I.d}/figure-pictures.json';J=json.load(open(p));J['sets']['animeeyes']=dict(front=list(I.box('dressed','front')));d=f'{I.d}/animeskin';os.makedirs(d,exist_ok=True);c=np.clip(h.skinpic,0,1);P.save(d+'/front.png',np.dstack([c,np.ones(c.shape[:2])]));J['sets']['animeskin']=J['sets']['animeeyes'];json.dump(J,open(p,'w'),indent=1)
def cleaned(I,O):
    """the pictures without the ink outlines at the rim of every item, as a picture set of its own (animeclean): the model draws its own outlines, painted ones would stand beside them"""
    import pics as P,pictures_on as PO
    d=f'{I.d}/animeclean';os.makedirs(d,exist_ok=True);p=f'{I.d}/figure-pictures.json';J=json.load(open(p));J['sets']['animeclean']={};TB=[t for t in __import__('pmap').table(os.path.basename(I.d.rstrip('/'))) if t[0]==1];hr={i:'animelocks'+('' if t[3].split()[0]=='animehair' else '-'+t[1]) for i,t in enumerate(TB,1) if t[3].split()[0] in('animehair','locks','ribbon','ornament')};fc=[i for i,t in enumerate([t for t in __import__('pmap').table(os.path.basename(I.d.rstrip('/'))) if t[0]==1],1) if t[3].split()[0]=='anime' or 'neck' in t[1]]
    for q in hr.values(): J['sets'][q]={};os.makedirs(f'{I.d}/{q}',exist_ok=True)
    iw_=__import__('pmap').inked(os.path.basename(I.d.rstrip('/')))
    for v in('front','side','back'):
        q=f'{I.d}/map/{v}1.npy'
        if not os.path.exists(q) or v not in J['sets']['dressed']: continue
        L=np.load(q).astype(np.int16);im=I.img('dressed',v);h,w=L.shape;H,W=im.shape[:2];c=even_(im,h,w);b=I.box('dressed',v);px=(b[3]-b[2])/h;lum=PO.lab(c[...,:3].reshape(-1,3))[:,0].reshape(h,w);r=int(max(.016,2.3*iw_)/px);o=c[...,:3].copy();Gd={q:np.zeros(L.shape,bool) for q in hr.values()}
        pt_=np.isin(L,[i for i,t in enumerate(TB,1) if t[3].split()[0]=='paint'])
        if pt_.any(): # the holes in a drawn mouth or eye belong to it
            from rods import blobs as bl_
            for b_ in bl_(~grow(pt_,2),20):
                if not (b_[0].any() or b_[-1].any() or b_[:,0].any() or b_[:,-1].any()) and b_.mean()<.03: pt_|=grow(b_,3)
        for i in np.unique(L):
            if not i or i<=len(TB) and TB[i-1][3].split()[0]=='paint': continue # what is only drawn on it keeps its lines
            M=L==i;y=np.flatnonzero(M.any(1));x=np.flatnonzero(M.any(0));k=np.s_[max(y[0]-2,0):y[-1]+3,max(x[0]-2,0):x[-1]+3];m=M[k];rim=m&~grow(m,-r);l=lum[k];bad=rim&(l<.86*np.median(l[m]));bad=grow(bad,2)&rim
            if i in hr: g_=c[k][...,1]-np.maximum(c[k][...,0],c[k][...,2]);bad|=grow(g_>max(float(np.median(g_[m])),0)+.10,4)&m # green of the background that shines through between the locks
            ok=m&~bad
            if ok.sum()<50: continue
            f=PO.fill(np.where(ok[...,None],c[k][...,:3],0),ok.astype(np.float32),70);o[k]=np.where((m&~pt_[k])[...,None],f,o[k])
            if i in hr:
                sk_=np.isin(L,fc);near=np.zeros(m.shape,bool)
                if sk_.sum()>50 and TB[i-1][3].split()[0]!='ornament': lb=PO.lab(c[k][...,:3].reshape(-1,3)).reshape(*m.shape,3);q=lb[...,1:];a=np.median(PO.lab(c[sk_][:,:3])[:,1:],0);b_=np.median(q[ok],0);near=np.linalg.norm(q-a,axis=2)<.5*np.linalg.norm(q-b_,axis=2);near&=np.abs(lb[...,0]-np.median(PO.lab(c[sk_][:,:3])[:,0]))<.12 # by its hue, pale hair is as light as skin; and by its lightness, brown ink has the hue of skin
                Gd[hr[i]][k]|=ok&grow(m,-3)&~grow(near,2)
        P.save(f'{d}/{v}.png',np.dstack([np.clip(o,0,1),np.where(L>0,1.,0.)]));J['sets']['animeclean'][v]=list(b)
        for sn,good in Gd.items():
          if good.any(): # the hair alone, grown over everything else: no skin colour on a tip, no ribbon painted on the hair behind it
              a=(grow(good,-2)&(lum>.8*np.median(lum[good]))&(lum<1.07*np.median(lum[good])))[::4,::4];f=PO.fill(np.where(a[...,None],o[::4,::4],0),a.astype(np.float32),max(a.shape));f=np.dstack([soft2(f[...,q],14) for q in range(3)]);np.save(f'{I.d}/{sn}/{v}.npy',soft2(grow(grow(good,9),-9),6).astype(np.float32));P.save(f'{I.d}/{sn}/{v}.png',np.dstack([np.clip(np.where(good[...,None],o,even_(f,h,w)),0,1),np.ones(L.shape)]));J['sets'][sn][v]=list(b)
    json.dump(J,open(p,'w'),indent=1)
def field(I,O,part,say=print):
    h=head(I,O,say);r=dict(face=h.skinpiece,eyes=h.eyes,lashes=h.lashes,lines=h.lines,brows=h.brows,ears=h.ears,hair=h.hair)[part]()
    if r is None: raise ValueError('no ink lines on this face')
    return r
