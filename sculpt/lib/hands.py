"""a real human hand, posed joint by joint until its knuckles lie where the pictures show them. Carving a hand out of two outlines melts the fingers together and doubles the rings.
The Mac's own hand finder (Vision) gives 21 joints in each picture: front and back tell across and height, the side picture tells depth and height."""
import os,json,subprocess,numpy as np,bpy
HERE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_H={};F5='timrl'
def rot(v):
    t=np.linalg.norm(v)
    if t<1e-9: return np.eye(3)
    k=v/t;K=np.array([[0,-k[2],k[1]],[k[2],0,-k[0]],[-k[1],k[0],0]]);return np.eye(3)+np.sin(t)*K+(1-np.cos(t))*K@K
def seen(I,O,item,say):
    """the joints of the pictures in figure units: {(view, half): {joint: (across, up, sure)}}"""
    d=f'{I.d}/.keep/hand';os.makedirs(d,exist_ok=True);jobs=[]
    for v in('front','side','back'):
        P=[p for p in O['parts'].values() if p['item']==item and p['view']==v]
        if not P: continue
        im=I.img('dressed',v);h,w=im.shape[:2];o=im[...,:3]*im[...,3:]+.79*(1-im[...,3:]);a0,a1,b0,b1=I.box('dressed',v)
        for hf in(('L','R') if v!='side' else('S',)):
            Q=[p for p in P if hf=='S' or (sum(p['u'])/2>0)==(hf=='L')]
            if not Q: continue
            u0,u1,z0,z1=min(p['u'][0] for p in Q),max(p['u'][1] for p in Q),min(p['z'][0] for p in Q),max(p['z'][1] for p in Q);s=max(u1-u0,z1-z0)
            for n,(up,pad) in enumerate(((1.1,.45),(.7,.3),(1.8,.8),(.45,.6))):
                x0,x1=[int(np.clip((u-a0)/(a1-a0)*w,0,w)) for u in(u0-pad*s,u1+pad*s)];y0,y1=[int(np.clip((b1-z)/(b1-b0)*h,0,h)) for z in(z1+up*s,z0-pad*s)];c=o[y0:y1,x0:x1]
                if min(c.shape[:2])<8: continue
                k=max(1,int(round(700/max(c.shape[:2]))));c=np.repeat(np.repeat(c,k,0),k,1)
                if k>1: # soft, not blocky
                    for ax in(0,1): c=np.apply_along_axis(lambda q:np.convolve(np.pad(q,k,mode='edge'),np.ones(2*k+1)/(2*k+1),'valid'),ax,c)
                p=f'{d}/{v}{hf}{n}.png';b=bpy.data.images.new('h',c.shape[1],c.shape[0]);b.pixels.foreach_set(np.concatenate([c,np.ones((*c.shape[:2],1))],2)[::-1].astype(np.float32).ravel());b.filepath_raw=p;b.file_format='PNG';b.save();bpy.data.images.remove(b);jobs.append((p,v,hf,x0,y0,k,(a0,a1,b0,b1),w,h,(u0,u1,z0,z1)))
    import human as HM
    if jobs: HM.find('hand',[j[0] for j in jobs])
    R={}
    for p,v,hf,x0,y0,k,(a0,a1,b0,b1),w,h,(u0,u1,z0,z1) in jobs:
        try: J=json.load(open(p[:-4]+'.hand.json'))['hands']
        except Exception: continue
        for q in J:
            D={n:(a0+(x0+c[0]/k)/w*(a1-a0),b1-(y0+c[1]/k)/h*(b1-b0),c[2]) for n,c in q.items() if isinstance(c,list) and c[2]>.15};m=.12*max(u1-u0,z1-z0)
            D={n:c for n,c in D.items() if u0-m<c[0]<u1+m and z0-m<c[1]<z1+m*(4 if n=='wrist' else 1)}
            R.setdefault((v,hf),[]).append(D)
    out={}
    for key,L in R.items(): # several crops: the middle of what they say
        L=[D for D in L if len(D)>=5];o={}
        if not L: continue
        for n in {n for D in L for n in D}:
            c=np.array([D[n] for D in L if n in D]);m=np.median(c[:,:2],0);g=np.linalg.norm(c[:,:2]-m,axis=1)<.02
            if g.sum()*2<len(L) or not g.any(): continue
            o[n]=(*np.average(c[g,:2],axis=0,weights=c[g,2]),float(c[g,2].mean()*g.sum()/len(L)))
        out[key]=o
    say('  hands: '+', '.join(f"{v} {hf}: {len(o)} joints" for (v,hf),o in sorted(out.items())));return out
def rest(sex):
    import human as HM
    B=HM.person();o=np.array(B['woman' if sex=='woman' else 'man'],float);J={}
    for n,i in zip(B['joint_names'],B['joints']): J[str(n)]=o[i[i>=0]].mean(0)
    w=np.zeros((len(o),5,3));w[tuple(B['finger_at'].T)]=B['finger_w']
    return o,[a[a>=0].tolist() for a in B['body']],J,w
class Hand:
    """rest pose of the left hand and its joints; q: 3 turn, 3 place, 1 size, then for each finger bend, spread, twist, bend 2, bend 3, length"""
    def __init__(s,sex):
        s.o,s.F,s.J,s.w=rest(sex);J=s.J;s.W=J['wrist'];lat=J['l1']-J['i1'];lat/=np.linalg.norm(lat);s.ax=[]
        for f in F5:
            b=J[f+'2']-J[f+'1'];b/=np.linalg.norm(b)
            if f=='t': c=np.cross(b,J['t4']-J['t2']);c=c/np.linalg.norm(c) if np.linalg.norm(c)>.15*np.linalg.norm(J['t4']-J['t2']) else lat;a=c-b*(c@b)
            else: a=lat-b*(lat@b)
            a/=np.linalg.norm(a);n=np.cross(a,b);tip=J[f+'4']-J[f+'2'];s.ax.append([a*(1 if f=='t' else s.sign(a,b)),n,b])
    def sign(s,a,b): # bending goes towards the palm: the side on which the thumb hangs
        J=s.J;palm=np.cross(J['i1']-s.W,J['l1']-s.W);palm/=np.linalg.norm(palm);palm*=np.sign(palm@((J['t4']+J['t3'])/2-(J['i1']+J['m1'])/2)) or 1;s.palm=palm;return 1. if np.cross(a,b)@palm>0 else -1.
    def bones(s,q):
        R=rot(q[:3]);k=np.exp(q[6]);T=[]
        for i,f in enumerate(F5):
            e=q[7+6*i:13+6*i];a,n,b=s.ax[i];Q1=rot(a*e[0])@rot(n*e[1])@rot(b*e[2]);Q2=rot(a*e[3]);Q3=rot(a*e[4]);J1,J2,J3=[s.J[f+str(c)] for c in(1,2,3)];l=np.exp(e[5])
            M1=(Q1*l,J1-Q1@J1*l);M2=(M1[0]@Q2,M1[0]@(J2-Q2@J2)+M1[1]);M3=(M2[0]@Q3,M2[0]@(J3-Q3@J3)+M2[1]);T.append((M1,M2,M3))
        return R,k,np.array(q[3:6]),T
    def joints(s,q):
        R,k,t,T=s.bones(q);o={'wrist':t}
        for i,f in enumerate(F5):
            for j in(1,2,3,4): A,c=T[i][max(j-2,0)];o[f+str(j)]=k*R@(A@s.J[f+str(j)]+c-s.W)+t
        return o
    def verts(s,q,keep):
        R,k,t,T=s.bones(q);X=s.o[keep];w=s.w[keep];r=1-w.sum((1,2));Y=X*r[:,None]
        for i in range(5):
            for j in range(3): A,c=T[i][j];Y+=w[:,i,j][:,None]*(X@A.T+c)
        return (Y-s.W)@R.T*k+t
def pose(H,obs,start,say):
    """obs: [(joint, (axis across, value), up, sure)]"""
    names=[(n,ax,u,z,c) for n,ax,u,z,c in obs];pr=np.full(37,1e3);mu=np.zeros(37);pr[:6]=1e3
    pr[6]=.25
    for i in range(5):
        b=7+6*i;pr[b:b+6]=(.55,.16,.10,.5,.4,.10);mu[b:b+6]=(.25,0,0,.35,.25,0)
        if i==0: pr[b:b+6]=(.4,.4,.35,.35,.35,.12);mu[b:b+6]=0
    k0=start[6];mu[6]=k0
    def res(q):
        J=H.joints(q);r=[]
        for n,ax,u,z,c in names:
            g=np.sqrt(c)/.0045;d=np.array([J[n][ax]-u,J[n][2]-z])*g;m=np.linalg.norm(d);r+=list(d*(1. if m<3 else np.sqrt(6*m-9)/m)) # a joint that lies far off counts less
        for i in range(1,5): b=7+6*i;r.append((q[b+4]-.65*q[b+3])/.25);r.append(min(q[b+3]+.05,0)/.05);r.append(min(q[b+4]+.05,0)/.05)
        for i in range(1,4): r.append((q[7+6*i]-q[13+6*i])/.35)
        return np.r_[r,(q-mu)/pr]
    q=start.copy();r=res(q);e=r@r;l=1e-2
    for _ in range(80):
        A=np.stack([(res(q+np.eye(37)[i]*1e-5)-r)/1e-5 for i in range(37)],1);N=A.T@A;g=A.T@r;ok=False
        for _ in range(8):
            p=q-np.linalg.solve(N+l*np.diag(np.diag(N)),g);rp=res(p)
            if rp@rp<e: ok=True;break
            l*=4
        if not ok or e-rp@rp<1e-5*e: break
        q,r,e,l=p,rp,rp@rp,l*.3
    return q,e
def fit(I,O,item,half,sex='man',say=print):
    """verts and faces of one hand in figure units. Worked out as a left hand; a right hand is its mirror image"""
    key=(I.d,item,half)
    if key in _H: return _H[key]
    if (I.d,item) not in _H: _H[I.d,item]=seen(I,O,item,say)
    D=_H[I.d,item]
    if ('hand',sex) not in _H: _H['hand',sex]=Hand(sex)
    H=_H['hand',sex];m=1 if half=='L' else -1;obs=[]
    for v,hf,ax in(('front',half,0),('back',half,0),('side','S',1)):
        for n,(u,z,c) in D.get((v,hf),{}).items(): obs.append((n,ax,u*m if ax==0 else u,z,c*(.6 if v=='back' else 1.)))
    front=[o for o in obs if o[1]==0];side=[o for o in obs if o[1]==1]
    P_=[p for p in O['parts'].values() if p['item']==item and p['view']=='side']
    if len(front)>=14 and len(side)<6 and P_: # the finder does not see the hand from the side: its place in depth and its breadth from the coloured map, the bend of the fingers from what hands usually do
        a,b=min(p['u'][0] for p in P_),max(p['u'][1] for p in P_);zz={o[0]:o[3] for o in front};palm=[n for n in('i1','m1','r1','l1','i3','m3','r3','l3') if n in zz]
        obs=[o for o in obs if o[1]==0]+[(n,1,a+(b-a)*{'i':.30,'m':.46,'r':.62,'l':.80}[n[0]],zz[n],.03) for n in palm];side=[o for o in obs if o[1]==1]
    if len(front)<4 or len(side)<6: raise ValueError(f'"{item}": the pictures do not show the fingers clearly enough for a human hand ({len(front)} joints seen from the front, {len(side)} from the side). Write: hand')
    P=[p for p in O['parts'].values() if p['item']==item];z0,z1=min(p['z'][0] for p in P),max(p['z'][1] for p in P);J=H.J;L0=np.linalg.norm(J['m1']-J['wrist'])+np.linalg.norm(J['m4']-J['m1'])
    a={o[0]:o for o in side};b={o[0]:o for o in front};c0=np.array([np.mean([o[2] for o in front]),np.mean([o[2] for o in side]),np.mean([o[3] for o in side])]);k0=np.log(max((z1-z0),.05)*1.02/L0);best=None
    for yaw in(0,-.8,.8,-1.6,1.6):
        for pit in(0,.5):
            q=np.zeros(37);q[6]=k0;d=J['m1']-J['wrist'];d=d/np.linalg.norm(d);t=np.array([.15,0,-1.]);t/=np.linalg.norm(t);x=np.cross(d,t);sn=np.linalg.norm(x);R0=rot(x/max(sn,1e-9)*np.arctan2(sn,d@t));R=rot(np.array([0,0,yaw]))@rot(np.array([pit,0,0]))@R0
            an=np.arccos(np.clip((np.trace(R)-1)/2,-1,1));ax=np.array([R[2,1]-R[1,2],R[0,2]-R[2,0],R[1,0]-R[0,1]]);q[:3]=ax/max(np.linalg.norm(ax),1e-9)*an;jj=H.joints(q);cc=np.mean([jj[o[0]] for o in side],0);q[3:6]=c0-cc;q,e=pose(H,obs,q,say)
            if best is None or e<best[1]: best=(q,e)
    q,e=best;jj=H.joints(q);off=[np.hypot(jj[n][ax]-u,jj[n][2]-z) for n,ax,u,z,c in obs];say(f'  {item} {half}: a human hand, its {len(obs)} joints lie {np.median(off):.4f} beside the pictures (most {max(off):.3f}), size {np.exp(q[6]):.3f}')
    if np.median(off)>.055*np.linalg.norm(jj['m4']-jj['wrist']): raise ValueError(f'"{item}": the hands in the pictures are not built like a human hand (their joints lie {np.median(off):.3f} off). Write: hand')
    up=(H.o-H.W)@(J['m1']-H.W)/np.linalg.norm(J['m1']-H.W);L=np.linalg.norm(J['m1']-H.W);near=(np.linalg.norm(H.o-H.W,axis=1)<2.6*L)&(up>-.42*L);F=[f for f in H.F if near[f].all()]
    has=set(np.flatnonzero(H.w.sum((1,2))>.5)) # only what hangs together with the fingers, not the thigh beside them
    while True:
        g=[f for f in F if has&set(f)];n_=has|{i for f in g for i in f}
        if len(n_)==len(has): break
        has=n_
    F=[f for f in F if has&set(f)];use=sorted({i for f in F for i in f});im=np.full(len(H.o),-1);im[use]=np.arange(len(use));V=H.verts(q,np.array(use));F=[[int(im[i]) for i in f] for f in F];fw=H.w[use].sum((1,2))
    if m<0: V=V*[-1,1,1];F=[f[::-1] for f in F];jj={k_:x*[-1,1,1] for k_,x in jj.items()}
    V,d=thick(I,O,item,half,V,F,fw,jj);say(f'  {item} {half}: fingers {d[0]*1000:+.0f}, palm {d[1]*1000:+.0f} thousandths thicker, {d[2]:.0%} on the outline')
    V=sleeve(I,O,item,half,V,jj)
    _H[key]=(V,F,jj);_H[key+('w',)]=H.w[use].sum(2);return _H[key]
def sleeve(I,O,item,half,V,jj):
    """the wrist runs on into what sits above it (a cuff, a bracer, an arm), never out beside it"""
    wz=jj['wrist'][2];L=np.linalg.norm(jj['m1']-jj['wrist']);top=max([p['z'][1] for p in O['parts'].values() if p['item']==item and (p['view']=='side' or (sum(p['u'])>0)==(half=='L'))]+[wz]);h=min(wz+.45*L,top+.02);V=V.copy();V[:,2]=np.where(V[:,2]>top,top+.015*np.tanh((V[:,2]-top)/.05),V[:,2]);W=V.copy();far=[]
    for v,ax in(('front',0),('side',1)):
        best=None
        for p in O['parts'].values():
            if p['view']!=v or p['item']==item or not p['z'][0]<h<p['z'][1]: continue
            M=label(I,O,[p['item']],v)
            if M is None: return V
            g=np.arange(p['u'][0],p['u'][1],.001);m=M(g,np.full(len(g),h));c0=jj['wrist'][ax];k=np.flatnonzero(m)
            if len(k)<8: continue
            for r in np.split(k,np.flatnonzero(np.diff(k)>3)+1): # the piece of the row nearest to the wrist
                a,b=g[r[0]],g[r[-1]];d=max(a-c0,c0-b,0)
                if b-a>max(.01,.3*L) and d<.5*L and b-a<2.2*L and (best is None or d<best[0]): best=(d,a,b)
        own=label(I,O,[item],v);flare=False # a glove with a wide wrist: its own rim, not the arm that goes into it
        if own is not None and top>wz+.1*L:
            g=np.arange(jj['wrist'][ax]-1.2*L,jj['wrist'][ax]+1.2*L,.001);w_=[]
            for h2 in np.linspace(max(wz,top-.3*L),top-.08*L,5):
                k=np.flatnonzero(own(g,np.full(len(g),h2)))
                if len(k): r=min(np.split(k,np.flatnonzero(np.diff(k)>3)+1),key=lambda r:max(g[r[0]]-jj['wrist'][ax],jj['wrist'][ax]-g[r[-1]],0));w_.append((g[r[0]],g[r[-1]]))
            if len(w_)>=3:
                a,b=np.median(w_,0);rim=(min(q[0] for q in w_),max(q[1] for q in w_))
                if .35*L<b-a<2.2*L and (best is None or b-a>(1.02 if ax else .8)*(best[2]-best[1])): best=(0,a,b);flare=True
        if best is None: continue
        z0=wz-.25*L;h_=min(h,W[:,2].max());b_=W[:,2]>h_-.1*L
        lo,hi=W[b_,ax].min(),W[b_,ax].max()
        if flare: # its rim stands askew: like is measured with like, at the same heights as in the picture
            hs=np.linspace(max(wz,top-.3*L),top-.08*L,5);w_=[(W[k,ax].min(),W[k,ax].max()) for k in(np.abs(W[:,2]-h2)<.06*L for h2 in hs) if k.sum()>3]
            if w_: lo,hi=np.median(w_,0)
        t=np.clip((W[:,2]-z0)/(h_-z0),0,1.);s=t*t*(3-2*np.minimum(t,1));s=np.minimum(s,1.15);cc=(lo+hi)/2;tc=(best[1]+best[2])/2;k_=min(1,.86*(best[2]-best[1])/max(hi-lo,1e-6)) if not flare else float(np.clip((best[2]-best[1])/max(hi-lo,1e-6),.7,1.7));along=cc+(W[:,2]-h)*0
        print(f'  {item} {half} {v}: wrist {lo:.3f}..{hi:.3f} {"has its own wide rim" if flare else "goes into"} {best[1]:.3f}..{best[2]:.3f}',flush=True)
        V[:,ax]=W[:,ax]+s*(tc-cc)+np.minimum(s,1)*(k_-1)*(W[:,ax]-along)
        if flare: V[:,ax]=np.where(s>.3,np.clip(V[:,ax],rim[0]-.04*L-.5*L*np.maximum(1-s,0),rim[1]+.04*L+.5*L*np.maximum(1-s,0)),V[:,ax]);continue # no corner sticks out beyond the rim that is seen
        V[:,ax]=np.where(s>.3,np.clip(V[:,ax],best[1]+.22*(best[2]-best[1])-.5*L*(1-s),best[2]-.15*(best[2]-best[1])+.5*L*(1-s)),V[:,ax]) # nothing of it beside the cuff
    return V
def normals(V,F):
    N=np.zeros_like(V);F=np.array(F);a=np.cross(V[F[:,2]]-V[F[:,0]],V[F[:,3]]-V[F[:,1]])
    for c in range(4): np.add.at(N,F[:,c],a)
    return N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12)
def label(I,O,items,v):
    """where a picture shows these items: a function of (across, up)"""
    import pmap as PT
    p=f'{I.d}/map/{v}1.npy'
    if not os.path.exists(p): return None
    nm=[t[1] for t in PT.table(os.path.basename(I.d.rstrip('/'))) if t[0]==1];L=np.load(p);M=np.isin(L,[nm.index(i)+1 for i in items if i in nm]);a0,a1,b0,b1=I.box('dressed',v);h,w=M.shape
    return lambda u,z:M[np.clip(((b1-z)/(b1-b0)*h).astype(int),0,h-1),np.clip(((u-a0)/(a1-a0)*w).astype(int),0,w-1)]
def thick(I,O,item,half,V,F,fw,jj):
    """a slim or a heavy hand: the skin moves out or in until the outline is that of the pictures"""
    import pmap as PT
    T=PT.table(os.path.basename(I.d.rstrip('/')));on=[t[1] for t in T if 'on' in t[3].split() and item in t[3].split()[t[3].split().index('on')+1].split(',')];N=normals(V,F);Q=np.array(F);G=[]
    top=jj['wrist'][2]-.2*(jj['wrist'][2]-jj['m1'][2]);st=.003;sd=1 if half=='L' else -1
    for v,ax in(('front',0),('side',1)):
        M=label(I,O,[item]+on,v)
        if M is None: continue
        lo,hi=V[:,ax].min()-.03,V[:,ax].max()+.03;u,z=np.meshgrid(np.arange(lo,hi,st),np.arange(V[:,2].min()-.03,top,st));m=M(u,z)
        if m.sum()<30: continue
        G.append((ax,lo,z[0,0],m))
    gx=np.linspace(0,1,7);a,b=[x.ravel()[:,None,None] for x in np.meshgrid(gx,gx)]
    def score(df,dp):
        P=V+N*(dp+(df-dp)*fw)[:,None];c=[P[Q[:,i]] for i in range(4)];S=((1-a)*(1-b)*c[0]+a*(1-b)*c[1]+a*b*c[2]+(1-a)*b*c[3]).reshape(-1,3);r=[]
        for ax,lo,z0,m in G:
            x,y=((S[:,ax]-lo)/st+.5).astype(int),((S[:,2]-z0)/st+.5).astype(int);k=(x>=0)&(y>=0)&(x<m.shape[1])&(y<m.shape[0]);g=np.zeros(m.shape,bool);g[y[k],x[k]]=1;r.append((g&m).sum()/max((g|m).sum(),1))
        return np.mean(r)-3*abs(df-dp)
    if not G: return V,(0,0,0)
    s=np.linalg.norm(jj['m1']-jj['wrist']);D=np.linspace(-.04,.12,9)*s;e,df,dp=max((score(x,y),x,y) for x in D for y in D);return V+N*(dp+(df-dp)*fw)[:,None],(df,dp,e+3*abs(df-dp))
def bands(I,O,item,hand,half,sex,t,say=print):
    """finger rings: a true band round every finger on which the picture shows one"""
    import sdf as S
    fit(I,O,hand,half,sex,say);jj=_H[I.d,hand,half][2];B=[]
    for v,ax in(('side',1),('front',0),('back',0)):
        P=[p for p in O['parts'].values() if p['item']==item and p['view']==v and (ax==1 or (sum(p['u'])>0)==(half=='L'))];M=label(I,O,[item],v)
        if not P or M is None or B: continue
        for f in F5:
            for j in(1,2):
                a,b=jj[f+str(j)],jj[f+str(j+1)];g=np.linspace(-.1,1,120)[:,None];c=a+(b-a)*g;h=M(c[:,ax],c[:,2]);w_=np.linalg.norm(b-a)
                if h.sum()*1.1/120*w_<.006: continue
                k=np.flatnonzero(h);c_=(c[k[0]]+c[k[-1]])/2;b_=(b-a)/w_;V,_,_=_H[I.d,hand,half];x=V-c_;s=x@b_;near=(_H[I.d,hand,half,'w'][:,F5.index(f)]>.35)&(np.abs(s)<.45*w_);x=(x-s[:,None]*b_)[near];e1=np.cross(b_,[0,1,0]);e1/=np.linalg.norm(e1);e2=np.cross(b_,e1);X=np.c_[x@e1,x@e2]
                if len(X)<8: continue
                th=np.linspace(-np.pi,np.pi,37);D_=np.c_[np.cos(th),np.sin(th)];sup=np.quantile(X@D_.T,.93,axis=0);B.append((c_,b_,max((k[-1]-k[0])*1.1/120*w_/2,.005),w_,e1,e2,sup))
    if not B: raise ValueError(f'"{item}": no finger under it. Write: flat .006 on {hand}')
    say(f'  {item} {half}: {len(B)} bands')
    def g(p):
        p=np.asarray(p,np.float32);d=np.full(len(p),9.,np.float32);e=None
        for c,b,h,w,e1,e2,sup in B:
            x=p-c;s=x@b;r=np.linalg.norm(x-s[:,None]*b,axis=1);k=(np.abs(s)<h+.03)&(r<.05)
            if not k.any(): continue
            th=np.linspace(-np.pi,np.pi,37);X=np.c_[x[k]@e1,x[k]@e2];q=(X@np.c_[np.cos(th),np.sin(th)].T-sup).max(1) # the outline of this finger alone, as an oval
            d[k]=np.minimum(d[k],S.smax((np.abs(q-t/2+.001)-t/2-.001).astype(np.float32),(np.abs(s[k])-h).astype(np.float32),.003))
        return d
    C=np.array([b[0] for b in B]);return g,np.float32(C.min(0)-.05),np.float32(C.max(0)+.05)
def field(I,O,item,half,sex,voxel=.0016,say=print):
    import human as HM
    V,F,_=fit(I,O,item,half,sex,say);return HM.solid(V,F,voxel)
def surface(I,O,item,half,sex,level=2,say=print):
    """the skin itself, nails and all, with the open end closed"""
    import bmesh,human as HM
    V,F,_=fit(I,O,item,half,sex,say);me=bpy.data.meshes.new('h');me.from_pydata([tuple(x) for x in V],[],F);ob=bpy.data.objects.new('h',me);bpy.context.scene.collection.objects.link(ob);m=ob.modifiers.new('s','SUBSURF');m.levels=level
    dg=bpy.context.evaluated_depsgraph_get();b=bmesh.new();b.from_mesh(ob.evaluated_get(dg).to_mesh());HM.lid(b)
    b.normal_update();v=np.array([x.co[:] for x in b.verts],np.float32);n=np.array([x.normal[:] for x in b.verts],np.float32);f=np.array([[x.index for x in q.verts] for q in b.faces],np.int32);b.free();bpy.data.objects.remove(ob);return v,f,n
