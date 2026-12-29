"""The pictures of a figure, all in the same numbers. Cutting out and lining up is done by the figures kit; here are the grids, the measuring and the comparing."""
import os,json,sys,importlib.util,subprocess,numpy as np
import sdf as S
HERE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));ROOT=os.path.dirname(HERE);FK=ROOT+'/figures/easy'
def figkit():
    """the figures kit, working in our own folder"""
    if 'figkit' in sys.modules: return sys.modules['figkit']
    av=sys.argv;sys.argv=['x','--'];s=importlib.util.spec_from_file_location('figkit',FK+'/lib/tool.py');m=importlib.util.module_from_spec(s);sys.modules['figkit']=m;p=list(sys.path);s.loader.exec_module(m);sys.path[:]=p;sys.argv=av;m.EASY=HERE;m.T.EASY=HERE;return m
def load(p):
    g=subprocess.run(['magick','identify','-format','%w %h',p],capture_output=True,text=True).stdout.split();W,H=int(g[0]),int(g[1]);return np.frombuffer(subprocess.run(['magick',p,'-depth','8','rgba:-'],capture_output=True).stdout,np.uint8).reshape(H,W,4).astype(np.float32)/255
class Pics:
    def __init__(s,n):
        s.d=f'{HERE}/work/{n}';s.I=json.load(open(s.d+'/figure-pictures.json'));s.c={}
    def img(s,k,v):
        if (k,v) not in s.c: s.c[k,v]=load(f'{s.d}/{k}/{v}.png')
        return s.c[k,v]
    def mask(s,k,v): return s.img(k,v)[...,3]>.5
    def box(s,k,v): return s.I['sets'][k][v]
    def span(s,k,v,z,lim=None):
        a0,a1,b0,b1=s.box(k,v);M=s.mask(k,v);h,w=M.shape;o=np.full((len(z),2),np.nan)
        for i,t in enumerate(z):
            r=(b1-t)/(b1-b0)*h
            if not 0<=r<h: continue
            x=a0+(np.where(M[int(r)])[0]+.5)/w*(a1-a0)
            if lim is not None:
                x=x[(x>=min(lim))&(x<=max(lim))]
                if len(x)>1: # only the widest unbroken stretch: a hand beside the leg does not count
                    b=np.where(np.diff(np.sort(x))>abs(a1-a0)/w*2.5)[0];x=max(np.split(np.sort(x),b+1),key=len)
            if len(x): o[i]=x.min(),x.max()
        return o
    def rings(s,q):
        """a round body measured in the front and the side picture. skip/skip_side: heights where something else sticks out"""
        k=q.get('picture','body')
        if 'part' in q:
            import pmap as PT
            M,vw=PT.mask(s,q['part'],under=True);y=np.where(M.any(1))[0];b=s.box('dressed',vw);h=M.shape[0];q.setdefault('z',[b[3]-(b[3]-b[2])*(y[-1]+1)/h,b[3]-(b[3]-b[2])*y[0]/h]);q.setdefault('side',None);zi,zj=q['z'];U_=PT.whole(s,q['part']) if isinstance(q['part'],str) else None
            if U_ and 'up' in q or U_ and 'down' in q: # a layer lies over its end (hair on a skull): the body ends that much earlier
                for key,rows in(('up',y[:4]),('down',y[-4:])):
                    if q.get(key) and not (key=='up' and (q.get('behind') or q.get('round_end'))): # behind: it goes on up there, unseen from the front
                        t_=np.concatenate([U_[1][r][M[r]] for r in rows]).astype(float);t_=float(np.median(np.nan_to_num(t_)))
                        if t_>.004: q[key]=0.
            q['z']=[zi-q.get('down',0.),zj+q.get('up',0.)]
        z0,z1=q['z'];dome={};ball=q.get('calm',6.)>300 and 'part' in q # a smooth ball or dome: its upper half is one clean curve
        def twin(V): # one thing in the middle: a hidden edge is like the one on the other side
            b=np.isfinite(V).all(1)
            if q.get('x') or b.sum()<9: return V
            c_=float(np.median(V[b].mean(1)))
            if abs(c_)<.08:
                for a_,b_ in((0,1),(1,0)): h_=~np.isfinite(V[:,a_])&np.isfinite(V[:,b_]);V[h_,a_]=2*c_-V[h_,b_]
            return V
        def curve(V,Wt=None,c0=None):
            """the ellipse through all edge dots that can be trusted, left and right each for itself; it replaces the upper half and whatever is hidden below"""
            zc_=zc;W_=np.ones(V.shape) if Wt is None else Wt;zz_=np.repeat(zc_[:,None],2,1);g=np.isfinite(V)&(W_>.5)&(zz_>zc_.min()+.15*np.ptp(zc_))
            if g.sum()<12: g=np.isfinite(V)&(W_>.12)
            if g.sum()<12: return V,None
            x,t=V[g],zz_[g];M_=np.c_[x,np.ones(len(x)),t,t*t];w=np.ones(len(x))
            for _ in range(12):
                k=np.linalg.lstsq(M_*w[:,None],x*x*w,rcond=None)[0] if c0 is None else np.r_[2*c0,np.linalg.lstsq(M_[:,1:]*w[:,None],(x*x-2*c0*x)*w,rcond=None)[0]];r_=np.abs(x*x-M_@k);w=1/(1+(r_/(np.median(r_)*2.5+1e-5))**2)
            c_=k[0]/2;pl=np.array([k[3],k[2],k[1]+c_*c_]);y_=np.sqrt(np.clip(np.polyval(pl,zc_),1e-6,None));mid=-pl[1]/(2*pl[0]) if pl[0]<0 else None
            if mid is None or not zc_.min()<mid<zc_.max(): return V,None
            V=V.copy()
            for a_,s_ in((0,-1),(1,1)): u_=(zc_>mid)|~np.isfinite(V[:,a_])|(W_[:,a_]<.5)&(zc_>mid-.7*(zc_.max()-mid));V[u_,a_]=c_+s_*y_[u_]
            return V,pl
        if 'part' in q and not q.get('x0'): # where only things that stand off are seen, it ends
            cm=None # one thing in the middle of the figure is the same left and right
            if not q.get('x') and ball: x_=np.where(M.any(0))[0];cm=float(b[0]+(b[1]-b[0])*(x_[0]+x_[-1]+1)/2/M.shape[1]);cm=cm if abs(cm)<.04 else None
            zz=np.linspace(zi+.001,zj-.001,90);E_,Ew=PT.spans(s,q,zz,'front',True);E_[Ew==.12]=np.nan;E_=twin(E_);ok=np.isfinite(E_).any(1);both=np.isfinite(E_).all(1)
            if not ball: # its own middle is in plain sight there, only both its edges lie under something: it goes on
                U2=PT.whole(s,q['part']) if isinstance(q['part'],str) else None
                if U2:
                    for i_,z_ in enumerate(zz):
                        r_=min(max(int((b[3]-z_)/(b[3]-b[2])*M.shape[0]),0),M.shape[0]-1);n_=(M[r_]&(U2[1][r_]==0)).sum()
                        if n_>.3*max(1,M[r_].sum()) or n_>.12*M.any(0).sum(): ok[i_]=True
            if ok.sum()>8:
                for k_,hid in((1,not ok[-1]),(0,not ok[0])):
                    if not hid or k_ and (q.get('behind') or q.get('round_end')): continue
                    ze=zz[ok][-1 if k_ else 0];lim=zj if k_ else zi;sg=1 if k_ else -1;z_=ze+sg*.03
                    if both.sum()>12: # a dome closes the way it was closing
                        i_=np.flatnonzero(both);i_=i_[-max(8,len(i_)//2):] if k_ else i_[:max(8,len(i_)//2)];w_=(E_[i_,1]-E_[i_,0])/2;pl=np.polyfit(zz[i_],w_**2,2);rt=[float(r.real) for r in np.roots(pl) if abs(r.imag)<1e-6 and (r.real-ze)*sg>0]
                        if ball and k_: zc=zz;pl_=curve(E_,Ew,cm)[1];pl=pl if pl_ is None else pl_;rt=[float(r.real) for r in np.roots(pl) if abs(r.imag)<1e-6 and r.real>ze]
                        if rt and (np.polyval(pl,ze)<.75*w_.max()**2 or ball and k_):
                            r_=min(rt,key=lambda r:abs(r-ze))
                            if ball and k_: z_=min(r_,lim);lim=z_+1
                            if (r_-lim)*sg<.0 and not ball: z_=r_;dome[k_]=pl
                    if k_: zj=z_ if ball else ze;z1=z_
                    else: zi=ze;z0=z_
        z=np.linspace(z0,z1,70);e=(z1-z0)*.004;zz=np.clip(z,z0+e,z1-e);F,Fw=PT.spans(s,q,zz,'front',True) if 'part' in q else ( s.span(k,'front',zz,q.get('x')),None);Bw=None;B=(PT.spans(s,q,zz,'side') if q['side'] else np.full((70,2),np.nan)) if 'part' in q and not q.get('y') else np.tile(np.float64(q['y']),(70,1)) if 'part' in q else s.span(k,'side',zz,q.get('y')) if 'side' in s.I['sets'][k] else np.full((70,2),np.nan);bad=lambda V,sk: [V.__setitem__((z>a)&(z<b),np.nan) for a,b in sk or []];bad(F,q.get('skip'))
        if 'part' in q:
            if q['side'] and not q.get('y'): Bw=PT.spans(s,q,zz,'side',True)[1]
            pf_=None
            if ball: zc=z;F,pf_=curve(F,Fw,cm);Bv=PT.spans(s,q,zz,'side',True)[1] if q['side'] else np.ones(B.shape);g_=np.isfinite(B)&(Bv>.5)
            if ball and pf_ is not None and g_.sum(0).min()<18 and g_.sum()>8: # one side is hidden in the side picture: as deep as it is wide, set by the edge that is seen
                y_=np.sqrt(np.clip(np.polyval(pf_,z),1e-6,None));c_=float(np.median(np.r_[(B[:,0]+y_)[g_[:,0]],(B[:,1]-y_)[g_[:,1]]]));B=np.where(g_&(z<-pf_[1]/(2*pf_[0]))[:,None],B,np.c_[c_-y_,c_+y_])
            elif ball: B=curve(B,Bv)[0]
            if ball: dome={}
            both=np.isfinite(F).all(1)
            if not q.get('x') and both.sum()>8: # one thing in the middle: a hidden edge is like the one on the other side
                c_=float(np.median(F[both].mean(1)))
                if abs(c_)<.08:
                    for a_,b_ in((0,1),(1,0)): h_=~np.isfinite(F[:,a_])&np.isfinite(F[:,b_]);F[h_,a_]=2*c_-F[h_,b_]
        if q.get('behind') and Bw is not None and np.isfinite(B[:,0]).sum()>4: # a neck behind a beard or a jaw: where something lies before its front edge, it goes on as far forward as it is seen further down
            for i in range(int(np.flatnonzero(np.isfinite(B[:,0]))[0])+1,70):
                if not np.isfinite(B[i,0]) or Bw[i,0]<.5 and B[i,0]>B[i-1,0]: B[i,0]=B[i-1,0];Bw[i,0]=1.
        for i,key in((0,'skip_front_edge'),(1,'skip_back_edge')):
            for a,b in q.get(key,[]): B[(z>a)&(z<b),i]=np.nan
        bad(B,q.get('skip_side'))
        def fill(y,wy=None,lam=q.get('calm',6.)):
            ok=np.isfinite(y)
            if ok.sum()<4: raise ValueError(f'hardly anything to measure at these heights ({q.get("part","")}, z {q["z"]}, {int(ok.sum())} rows)')
            D=np.diff(np.eye(70),2,axis=0);i=np.arange(70);W=np.diag(np.where(ok,1. if wy is None else wy,1e-5));ends=(i<i[ok][0])|(i>i[ok][-1]);W[ends,ends]=.02;return np.linalg.solve(W+lam*D.T@D*.05,W@np.interp(i,i[ok],y[ok]))
        def sure(V,W_):
            """both edges of a round thing. Where a strap, fur or a neighbour lies over an edge, that row shows the strap and not the thing: carry on calmly from the rows that do show it, never further out than what covers it"""
            if W_ is None or ball or 'part' not in q: return [fill(V[:,i],None if W_ is None else W_[:,i]) for i in(0,1)]
            r=[];dz_=(z[-1]-z[0])/69;wd=np.nanmedian(np.abs(V[:,1]-V[:,0])) if np.isfinite(V).all(1).any() else .1
            for i,sg in((0,-1),(1,1)):
                y,w=V[:,i],W_[:,i];g=np.isfinite(y)&(w>.25)
                if g.sum()<10: r.append(fill(y,w));continue
                t=fill(y,np.where(w>.25,w,w*4e-4));h=np.isfinite(y)&(w<=.25);lo_=fill(y,w,max(q.get('calm',6.),(.014/dz_)**4/.05 if h.mean()>.08 else 0.));t=fill(y,np.where(w>.25,w,w*4e-4),max(q.get('calm',6.),(.014/dz_)**4/.05));d=np.clip((t-lo_)*sg,-.22*wd,np.where(w<.05,.35*wd,.004));d=np.where(h|~np.isfinite(y),d,np.clip(d,-.01*wd-.002,.002)) # + is outwards
                k_=np.exp(-.5*(np.arange(-6,7)/2.)**2);k_/=k_.sum();r.append(lo_+sg*np.convolve(np.pad(d,6,mode='edge'),k_,'valid'))
            return r
        x0,x1=sure(F,Fw)
        if q.get('even',False if 'part' in q else True) and not q.get('x'): w=(x1-x0)/2;x0,x1=-w,w
        kb=np.flatnonzero(np.isfinite(B).all(1))
        if 'part' in q and len(kb)>5 and not ball: # above and below the last place where the depth is seen it gets less deep as it gets narrower
            if Bw is None: Bw=np.ones(B.shape)
            for e_,R_ in((kb[0],range(kb[0]-1,-1,-1)),(kb[-1],range(kb[-1]+1,70))):
                we=x1[e_]-x0[e_];de=B[e_,1]-B[e_,0];ce=B[e_].mean()
                for i_ in R_:
                    d_=de*min(1.,max(.05,(x1[i_]-x0[i_])/max(we,1e-4)));n0,n1=np.isfinite(B[i_])
                    if n0 and n1: continue
                    if n0: B[i_,1]=min(B[i_,0]+d_,max(B[e_,1],B[i_,0]+.01));Bw[i_,1]=.3
                    elif n1: B[i_,0]=max(B[i_,1]-d_,min(B[e_,0],B[i_,1]-.01));Bw[i_,0]=.3
                    else: # both hidden: it goes on inside what was there before
                        j_=i_+1 if i_<e_ else i_-1;l_,h_=B[j_];c_=(l_+h_)/2;d_=min(d_,h_-l_);c_=min(max(ce,l_+d_/2),h_-d_/2);B[i_]=c_-d_/2,c_+d_/2;Bw[i_]=.1
        if np.isfinite(B).sum()>10: y0,y1=sure(B,Bw)
        else: y0,y1=x0,x1
        g=q.get('grow',0.);R=np.c_[z,x0-g,x1+g,y0-g,y1+g]
        if 'part' in q: # where it goes on inside its neighbour it gets narrower
            for k,lim,far in((0,zi,z<zi-1e-6),(1,zj,z>zj+1e-6)):
                if not far.any(): continue
                e=np.flatnonzero(~far)[0 if k==0 else -1];o=slice(e,e+6) if k==0 else slice(e-5,e+1)
                for a,b in((1,2),(3,4)):
                    if k and q.get('behind') and a==3: continue # the side picture shows how deep it is there
                    c=(R[e,a]+R[e,b])/2;w=(R[e,b]-R[e,a])/2
                    if k and q.get('round_end'): wn=w*np.sqrt(np.clip(1-(np.abs(z-z[e])[far]/np.abs(z-z[e]).max()/1.02)**2,.0004,1));R[far,a]=c-wn;R[far,b]=c+wn;continue # it closes like a dome inside what sits on it
                    sl=np.polyfit(np.abs(z[o]-z[e]),(R[o,b]-R[o,a])/2,1)[0];t=np.abs(z-z[e])[far];wn=np.maximum(w-np.minimum(.006,t)-t*(.15 if k and q.get('behind') else max(.25,sl)),w*.3) if k not in dome else np.maximum(w*np.sqrt(np.clip(np.polyval(dome[k],z[far])/np.polyval(dome[k],z[e]),0,1)),.004);R[far,a]=c-wn;R[far,b]=c+wn
        lo,hi=np.minimum(R[:,1::2],R[:,2::2]),np.maximum(R[:,1::2],R[:,2::2]);R[:,1::2],R[:,2::2]=np.minimum(lo,hi-.004),hi;return R
def trace(P,q,mats,mk):
    """the exact outline of a flat thing, taken from the picture: where the picture has this material. Gives distance to its rim for points (across, up): minus inside.
    q: {picture: dressed, view: front, colour: material (own one if left out), also: [materials that count as it], grow: .001, calm: 1}"""
    import pictures_on as PO
    if 'part' in q: import pmap as PT;g=PT.field(P,q);return lambda p:g(p[:,0],p[:,1])
    st=q.get('picture','dressed');v=q.get('view','front');I=P.img(st,v);a0,a1,b0,b1=P.box(st,v);h,w=I.shape[:2];z=2 if h<1100 else 1;k=(st,v,json.dumps(q,sort_keys=True),mk)
    P.tr=getattr(P,'tr',{})
    if k in P.tr: F=P.tr[k]
    else:
        X=PO.lab(I[...,:3].reshape(-1,3));own=[q.get('colour',mk),*q.get('also',[])];d=np.min([PO.away(X,mats[c]) for c in own],0);o=[PO.away(X,m) for c,m in mats.items() if c not in own and np.linalg.norm(PO.lab(PO.srgb(m['colour'])[None])-PO.lab(PO.srgb(mats[own[0]]['colour'])[None]))>.04];e=np.min(o,0) if o else np.full(len(X),9.)
        s=np.clip((e-d)*14+.5,0,1)*np.clip((q.get('match',.12)-d)*20+.5,0,1);s=s.reshape(h,w)*I[...,3]
        if z==2: s=np.repeat(np.repeat(s,2,0),2,1);s=PO.blur(s,2)
        s=PO.blur(s,int(q.get('calm',1)));M=s>.5;px=(b1-b0)/h/z;R=9;F=np.where(M,-R*1.,R*1.) # distance in dots, up to R
        for dy in range(-R,R+1):
            for dx in range(-R,R+1):
                r=np.hypot(dx,dy)
                if 0<r<=R: T=np.roll(np.roll(M,dy,0),dx,1);F=np.where(M,np.where(~T,np.maximum(F,-r+.5),F),np.where(T,np.minimum(F,r-.5),F))
        F=PO.blur(F.astype(np.float32),2)*px-q.get('grow',.0012);P.tr[k]=F
    H,W=F.shape
    def f(p):
        x=np.clip((p[:,0]-a0)/(a1-a0)*W-.5,0,W-1.01);y=np.clip((b1-p[:,1])/(b1-b0)*H-.5,0,H-1.01);i=x.astype(int);j=y.astype(int);s=x-i;t=y-j;return (F[j,i]*(1-s)+F[j,i+1]*s)*(1-t)+(F[j+1,i]*(1-s)+F[j+1,i+1]*s)*t
    return f
def fitted(P,js):
    """the small shift and scale the fitter found for each picture"""
    for k,(du,dz,g) in (js.get('fit') or {}).items():
        st,v=k.rsplit('-',1)
        if v in P.I['sets'].get(st,{}): a,b,l,h=P.I['sets'][st][v];c=(a+b)/2;o=l if st=='head' else 0.;P.I['sets'][st][v]=[(a-c)*(1+g)+c+du,(b-c)*(1+g)+c+du,(l-o)*(1+g)+o+dz,(h-o)*(1+g)+o+dz]
    return P
NAME={'left side':'side','right side':'side'}
def new(n,src,say,Stop):
    """cut all sheets into views. The dressed sheet decides the numbers: feet at 0, top at 2 (or "height"). Everything else is found again in it"""
    K=figkit();T,AL=K.T,sys.modules['align'];d=f'{HERE}/work/{n}';os.makedirs(d,exist_ok=True);P=json.load(open(src+'/plan.json'));pic=lambda k:f'{src}/pictures/{k}.png';HT=float(P.get('tall',2.));V={};N={};bad=[]
    sheets=[(k,['front','side','back']) for k in('dressed','head','body','hair')]+[(q['file'],[NAME.get(v,v) for v in q.get('views',['front','back'])]) for q in P.get('pieces',[])]
    for k,vs in sheets:
        if not os.path.exists(pic(k)): continue
        try: V[k]=dict(zip(vs,K.cutout(pic(k),len(vs))));N[k]=vs
        except K.Stop as e: bad.append(f'{k}: {e}')
    if 'dressed' not in V: raise Stop('dressed.png is missing')
    big='dressed';box={};u=HT/V[big]['front'][0].shape[0]
    def put(k,v,cx,z0,s): h,w=V[k][v][0].shape[:2];g=-1 if v=='back' else 1;box.setdefault(k,{})[v]=[cx-g*w*s/2,cx+g*w*s/2,z0,z0+h*s]
    def axis(im): # middle of the feet and head
        m=im[...,3]>.5;h=len(m);c=[np.mean(np.where(r)[0][[0,-1]]) for r in m[int(h*.03):int(h*.16)] if r.any()];return float(np.median(c))
    for v in V[big]:
        im=V[big][v][0];h,w=im.shape[:2];s=HT/h;c=axis(im);g=-1 if v=='back' else 1
        if v=='side': # the middle of the legs is 0
            m=im[...,3]>.5;r=[np.where(q)[0] for q in m[int(h*.72):int(h*.85)] if q.any()];c=float(np.mean([(q.min()+q.max())/2 for q in r]))
        put(big,v,g*(w/2-c)*s,0.,s)
    D=V[big]['front'][0];fits={}
    def match(im,share,top=1.,rows=(.1,.9),cols=(.15,.85)):
        """where is the middle part of this picture in the dressed front view? share: how tall it may be there"""
        A_=D[:int(len(D)*top)];h,w=im.shape[:2];b=(int(h*rows[0]),int(h*rows[1]),int(w*cols[0]),int(w*cols[1]));ss=[q*D.shape[0]/h for q in np.geomspace(share[0],share[1],30)];r=AL.find(im,b,A_,ss,small=min(len(A_),300))
        return (r,b) if len(r)>1 else None
    for k in V:
        if k in(big,'hair'): continue
        q=next((q for q in P.get('pieces',[]) if q['file']==k),{});im=V[k]['front' if 'front' in V[k] else N[k][0]][0];best=None
        tries=[((.12,.62),.62,(.25,.8),(.2,.8)),((.12,.62),.62,(.35,.7),(.28,.72))] if k=='head' else [((.7,1.35),.5,(.05,.2),(.42,.58))] if k=='body' else [((.05,1.) if not q.get('big') else (.3,1.),1.,(.12,.88),(.15,.85)),((.05,1.) if not q.get('big') else (.3,1.),1.,(.3,.7),(.25,.75))]
        for t in tries:
            m=match(im,*t)
            if m and (best is None or m[0][0]>best[0][0]): best=m
        s0=HT/2/im.shape[0]
        if best and best[0][0]>.3:
            (f,sc,y,x,*_),b=best;s=u*sc;fx=box[big]['front'];cx=fx[0]+x*u+(im.shape[1]/2-b[2])*s;top=fx[3]-y*u+b[0]*s;fits[k]=f
        else: s,cx,top,f=s0,0.,HT,0.;fits[k]=0.
        if k in('head','body') and abs(cx)<.12*HT: cx=0. if k=='body' else cx
        for v in V[k]:
            h,w=V[k][v][0].shape[:2]
            if v=='side' and k in('head','body') : # tip of the nose at the same place as when dressed
                m=V[big]['side'][0][...,3]>.5;bs=box[big]['side'];z0,z1=top-im.shape[0]*s,top;r=[np.where(l)[0].min() for i,l in enumerate(m[:int(len(m)*.4)]) if l.any() and z0<bs[3]-i*u<z1];m2=V[k][v][0][...,3]>.5;lim=int(len(m2)*(.3 if k=='body' else .75));r2=min(np.where(l)[0].min() for l in m2[:lim] if l.any());lo=bs[0]+(min(r) if r else 0)*u;c=lo-r2*s+w*s/2
            else: c=cx if v!='side' else (box[big]['side'][0]+box[big]['side'][1])/2
            put(k,v,c,top-h*s,s)
    if 'hair' in V and 'head' in box: # drawn in the same place as on the head sheet
        for v in V['hair']:
            if v not in V['head']: continue
            f=box['head'][v];h1,w1=V['head'][v][0].shape[:2];k=(f[1]-f[0])/w1;x=f[0]+(V['hair'][v][1]-V['head'][v][1])*k;h,w=V['hair'][v][0].shape[:2];z=f[3]-(V['hair'][v][2]-V['head'][v][2])*abs(k);box.setdefault('hair',{})[v]=[x,x+w*k,z-h*abs(k),z]
    for k in V:
        os.makedirs(f'{d}/{k}',exist_ok=True)
        for v,c in V[k].items():
            if k in box and v in box[k]: T.save(c[0],f'{d}/{k}/{v}.png')
    I=dict(name=n,who=P.get('who',''),sets={k:{v:[round(float(z),4) for z in b] for v,b in q.items()} for k,q in box.items()},fits={k:round(v,2) for k,v in fits.items()},pieces=[k for k in N if k not in('dressed','head','body','hair')]);json.dump(I,open(d+'/figure-pictures.json','w'),indent=1);grids(n,list(box))
    say(f'{n}: {HT:.2f} tall. All sheets use the same numbers now')
    for k,f in fits.items(): b=box[k].get('front') or next(iter(box[k].values()));say(f'  {k}: '+(f'found on the dressed figure, x {min(b[:2]):.2f} to {max(b[:2]):.2f}, z {b[2]:.2f} to {b[3]:.2f}, sure {f*100:.0f}%' if f else 'NOT found')+('' if f>.6 else '  <- check it on the dressed grid. Wrong? ./kit place '+n+' '+k+' LEFT RIGHT TOP'))
    [say('  BAD SHEET',b) for b in bad]
def grids(n,sets):
    T=figkit().T;p=f'{HERE}/work/{n}';I=json.load(open(p+'/figure-pictures.json'))
    for s in sets:
        for v,b in I['sets'][s].items():
            J=dict(name=f'{n}/{s}',box=I['sets'][s],views=list(I['sets'][s]));w=max(abs(b[1]-b[0]),b[3]-b[2]);e=.04*w;g=1 if b[1]>b[0] else -1;T.grid(J,J['name'],v,(b[0]-g*e,b[1]+g*e),(b[2]-e,b[3]+e),.02 if w<.45 else .05 if w<1.1 else .1,'grid-'+v,1100);os.replace(f'{p}/{s}/grid-{v}.png',f'{p}/grid-{s}-{v}.png')
def place(n,s,l,r,top):
    p=f'{HERE}/work/{n}/figure-pictures.json';I=json.load(open(p));q=I['sets'][s];f=q.get('front') or next(iter(q.values()));k=(r-l)/abs(f[1]-f[0]);cx=(l+r)/2
    for v,b in q.items():
        w,h=(b[1]-b[0])*k,(b[3]-b[2])*k;c=cx if v!='side' else (b[0]+b[1])/2;b[:]=[c-w/2,c+w/2,top-h,top]
    json.dump(I,open(p,'w'),indent=1);grids(n,[s])
def gap(X,g):
    """narrow openings between wires: green mixed with the wire at its rim, but the greenest dots in the middle have the hue of the background (green eyes have a hue of their own)"""
    e=X[:,1]-np.maximum(X[:,0],X[:,2]);c=np.median(X[e>=np.quantile(e,.6)],0);h,k=c/max(float(c.sum()),1e-6),g/g.sum();d=1/3-k;t=float((h-k)@d/(d@d)) # t: how much grey is mixed in
    return bool(-.1<t<.8 and np.abs(h-k-t*d).max()<.03 and .85<c.sum()/g.sum()<1.25)
def loop(X,g,rows,area):
    """a small slit between locks of hair: green mixed with brown or yellow hair, so that its hue moves away from green, never towards it. An eye is far bigger, or greener"""
    if len(X)>.0025*area or len(X)/rows>.03*area**.5: return False
    e=X[:,1]-np.maximum(X[:,0],X[:,2]);c=np.median(X[e>=np.quantile(e,.9)],0);d=c/max(float(c.sum()),1e-6)-g/g.sum()
    return bool(c[1]>.8*g[1] and d[1]<.02 and d[0]>-.03 and c[1]-max(c[0],c[2])>.12)
def keyed(p):
    """a picture on plain green: cut out, green light taken off the edges"""
    I=load(p)[...,:3];h,w=I.shape[:2];e=np.concatenate([I[:8].reshape(-1,3),I[-8:].reshape(-1,3),I[:,:8].reshape(-1,3),I[:,-8:].reshape(-1,3)]);g=np.median(e,0)
    ex=lambda c:c[...,1]-np.maximum(c[...,0],c[...,2]);a=np.clip(1-(ex(I)-.03)/(ex(g[None])[0]-.07),0,1);C=np.where(a[...,None]>.05,(I-g*(1-a[...,None]))/np.maximum(a[...,None],.05),0);m=np.maximum(C[...,0],C[...,2]);C[...,1]=np.where(a<.999,np.minimum(C[...,1],m),C[...,1]);
    import pmap as PT # something green inside the figure (green eyes) is no background: the background is one flat colour
    for r in PT.runs(ex(I)>.03):
        ys=[q[0] for q in r];x0,x1=min(q[1] for q in r),max(q[2] for q in r)
        if min(ys)==0 or max(ys)==h-1 or x0==0 or x1==w or len(r)<8: continue
        X=np.concatenate([I[y,p_:q_] for y,p_,q_ in r])
        if (np.abs(X-g).max(1)<.06).mean()<.5 and not gap(X,g) and not loop(X,g,len({q[0] for q in r}),h*w):
            for y,p_,q_ in r: C[y,p_:q_]=I[y,p_:q_];a[y,p_:q_]=1.
    O=np.dstack([np.clip(C,0,1),a]).astype(np.float32);m=a>.5;y=np.where(m.sum(1)>2)[0];x=np.where(m.sum(0)>2)[0];b=(max(y[0]-1,0),min(y[-1]+2,h),max(x[0]-1,0),min(x[-1]+2,w));return O[b[0]:b[1],b[2]:b[3]]
def save(p,im): h,w=im.shape[:2];os.makedirs(os.path.dirname(p),exist_ok=True);subprocess.run(['magick','-size',f'{w}x{h}','-depth','8','rgba:-',p],input=(np.clip(im,0,1)*255+.5).astype(np.uint8).tobytes(),check=True)
def fresh(d,v,im):
    """a new picture of a view replaces the old one, and what was worked out from the old one goes"""
    save(f'{d}/dressed/{v}.png',im);u=f'{d}/dressed/{v}-as-drawn.png'
    if os.path.exists(u): os.remove(u)
def reach(b,v,z0,z1,shape):
    """how far down the items marked `away` go in this picture, as a share of its height, and which dots are theirs"""
    n=os.path.basename(b)
    try:
        import pmap as PT
        T=[t for t in PT.table(n) if t[0]==1];L=np.load(f'{b}/map/{v}1.npy');M=np.isin(L,[i for i,t in enumerate(T,1) if 'away' in t[3].split()])
    except (ValueError,OSError): return 0.,None
    r=np.flatnonzero(M.sum(1)>.004*M.shape[1])
    if not len(r): return 0.,None
    h,w=shape[:2];return (r[-1]+1)/M.shape[0],M[((np.arange(h)+.5)*M.shape[0]/h).astype(int)][:,((np.arange(w)+.5)*M.shape[1]/w).astype(int)]
def seat(n,say=print):
    """finds the place of the big head pictures (work/NAME_head) on the figure, view by view, and gives them all the same scale. The head then stands from 0 to 2 in its own numbers"""
    b=f'{HERE}/work/{n}';d=b+'_head';IB=json.load(open(b+'/figure-pictures.json'))['sets']['dressed'];R={};G=np.float32([0,1,0]);fl=lambda q:q[...,:3]*q[...,3:]+(1-q[...,3:])*G
    for v in('front','side','back'):
        A=load(f'{b}/dressed/{v}.png');l,r,z0,z1=IB[v];im=keyed(f'{d}/large/{v}.png');fresh(d,v,im);u=(z1-z0)/A.shape[0];share,aw=reach(b,v,z0,z1,A.shape);top=int(A.shape[0]*max(.5,min(.95,share+.05)));z=max(1,top//330);a=fl(A[:top:z,::z])
        if share>.5 and aw is not None: a=np.where(aw[:top:z,::z,None],a,G) # a long beard or a big hat reaches far down over the body: only the head's own colours in the map count
        best=None;S0=np.geomspace(.12,1.1,60)
        for it in range(3):
            for sc in S0:
                k=sc/z;hh,ww=int(im.shape[0]*k),int(im.shape[1]*k)
                if hh<30 or ww<30 or hh>a.shape[0]*1.05: continue
                q4=im[np.minimum(((np.arange(hh)+.5)/k).astype(int),im.shape[0]-1)][:,np.minimum(((np.arange(ww)+.5)/k).astype(int),im.shape[1]-1)];M=(q4[...,3]>.5).astype(np.float32);q=q4[...,:3];H_,W_=a.shape[0]+hh,a.shape[1]+ww;f=lambda X:np.fft.rfft2(X,(H_,W_));FM=np.conj(f(M));e=0;X2=0 # only where the head is: what stands round it on the body does not count
                for c in range(3): e=e+np.fft.irfft2(f(a[...,c])*np.conj(f(q[...,c]*M)),(H_,W_))
                X2=np.fft.irfft2(f((a**2).sum(2))*FM,(H_,W_));N=max(M.sum(),1);E=(X2-2*e+(q**2*M[...,None]).sum())/N;out=1-np.fft.irfft2(f(np.ones(a.shape[:2]))*FM,(H_,W_))/N;E=E+out*1.;E[a.shape[0]-hh//2:]=9
                g=fl(np.pad(q4,((2,2),(2,2),(0,0))));j=np.unravel_index(np.argmin(E),E.shape);y,x=j[0]-(H_ if j[0]>H_*.8 else 0),j[1]-(W_ if j[1]>W_-ww//2 else 0)
                # outline: the head's top and sides against the background must be there too
                y0,x0=max(y,0),max(x,0);P=a[y0:y+hh,x0:x+ww];Q_=fl(q4)[y0-y:y0-y+P.shape[0],x0-x:x0-x+P.shape[1]];h6=int(P.shape[0]*.6)
                if h6<10: continue
                s_=float(E[j])+float(((P[:h6]-Q_[:h6])**2).sum(2).mean())
                if best is None or s_<best[0]: best=(s_,sc,y*z,x*z)
            S0=best[1]*np.linspace(.96,1.04,17) if it==0 else best[1]*np.linspace(.992,1.008,9)
        e,sc,y,x=best;g=np.sign(r-l);R[v]=[l+g*x*u,l+g*(x+im.shape[1]*sc)*u,z1-(y+im.shape[0]*sc)*u,z1-y*u];say(f'  {v}: size {sc:.3f}, error {e:.4f}, heights {R[v][2]:.3f} to {R[v][3]:.3f}')
    hs={v:q[3]-q[2] for v,q in R.items()};md=sorted(hs.values())[1]
    for v,h_ in hs.items():
        if abs(h_/md-1)>.3: say(f'  WRONG: the {v} head picture does not fit on the figure (it may show another view, or another head). Look at large/all.jpg, then: REDO={v} ./headsheet {n} Z')
    f_,q=R['front'],R['side'] # both show the head from top to bottom: then they are equally high
    if abs((q[3]-q[2])/(f_[3]-f_[2])-1)<.16: g=(f_[3]-f_[2])/(q[3]-q[2]);c=(q[0]+q[1])/2;R['side']=[c+(q[0]-c)*g,c+(q[1]-c)*g,f_[2],f_[3]]
    zb=min(q[2] for q in R.values());zt=max(q[3] for q in R.values());k=2/(zt-zb);cy=(R['side'][0]+R['side'][1])/2;B={v:[(q[0]-(cy if v=='side' else 0))*k,(q[1]-(cy if v=='side' else 0))*k,(q[2]-zb)*k,(q[3]-zb)*k] for v,q in R.items()}
    json.dump(dict(name=n+'_head',sets=dict(dressed=B),seat=dict(scale=1/k,at=[0.,float(cy),float(zb)])),open(d+'/figure-pictures.json','w'),indent=1,default=float);grids(n+'_head',['dressed'])
def big(n,D,H,tall=2.,mid=None):
    """large pictures, one view each, on plain green. D and H: {view: file}, whole figure and head. They replace those sheets"""
    d=f'{HERE}/work/{n}';p=d+'/figure-pictures.json';I=json.load(open(p)) if os.path.exists(p) else dict(name=n,sets={});V={v:keyed(f) for v,f in D.items()};B={}
    for v,im in V.items():
        h,w=im.shape[:2];s=tall/h;m=im[...,3]>.5;g=-1 if v=='back' else 1;r=[np.where(q)[0] for q in (m[int(h*.86):int(h*.97)] if v!='side' else m[int(h*.72):int(h*.85)]) if q.any()];c=float(np.mean([(q.min()+q.max())/2 for q in r]))
        if mid and v in mid: c=mid[v]*w
        B[v]=[-g*c*s,g*(w-c)*s,0.,tall];fresh(d,v,im)
    I['sets']['dressed']=B
    if H:
        R={}
        for v,f in H.items(): # where is it on the whole figure: the scale and place where the colours agree best
            im=keyed(f);A=V[v];u=tall/A.shape[0];z=max(1,A.shape[0]//420);a=A[::z,::z];fl=lambda q:np.dstack([q[...,:3]*q[...,3:]+(1-q[...,3:])*np.float32([0,1,0])]);a=fl(a);best=None;S0=np.geomspace(.25,1.1,34)
            for it in range(2):
                for sc in S0:
                    k=sc/z;hh,ww=int(im.shape[0]*k),int(im.shape[1]*k)
                    if hh<40 or ww<40: continue
                    q=fl(im[(np.arange(hh)/k).astype(int)][:,(np.arange(ww)/k).astype(int)]);hh=min(hh,int(a.shape[0]*.45));q=q[:int(hh*.9)];H_,W_=a.shape[0]+q.shape[0],a.shape[1]+q.shape[1];e=0
                    for c in range(3):
                        X=np.pad(a[...,c]-1.*(c==1),((0,H_-a.shape[0]),(0,W_-a.shape[1])));Y=q[...,c]-1.*(c==1);e=e+np.fft.irfft2(np.fft.rfft2(X)*np.conj(np.fft.rfft2(Y,(H_,W_))),(H_,W_))
                    nq=np.sum((q-np.float32([0,1,0]))**2);X2=np.pad(((a-np.float32([0,1,0]))**2).sum(2),((0,H_-a.shape[0]),(0,W_-a.shape[1])));N=np.fft.irfft2(np.fft.rfft2(X2)*np.conj(np.fft.rfft2(np.ones(q.shape[:2]),(H_,W_))),(H_,W_));Q=2*e/(nq+N+1e-3);Q[int(a.shape[0]*.2):-int(a.shape[0]*.05)]=-1;j=np.unravel_index(np.argmax(Q),Q.shape)
                    if best is None or Q[j]>best[0]: best=(float(Q[j]),sc,(j[0]-(H_ if j[0]>H_/2 else 0))*z,(j[1]-(W_ if j[1]>W_/2 else 0))*z)
                S0=best[1]*np.linspace(.97,1.03,13)
            f_,sc,y,x=best;g=-1 if v=='back' else 1;l=B[v][0]+g*x*u;R[v]=[l,l+g*im.shape[1]*sc*u,tall-y*u-im.shape[0]*sc*u,tall-y*u];save(f'{d}/head/{v}.png',im);print(f'  head {v}: same as the whole figure {f_*100:.0f}%, size {sc:.3f}')
        I['sets']['head']=R
    json.dump(I,open(p,'w'),indent=1);grids(n,['dressed']+(['head'] if H else []))
