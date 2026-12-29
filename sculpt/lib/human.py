"""a realistic person's face: a real human head (lids, sockets, nostrils, lips, ears) warped onto the pictures, with round eyeballs behind the lids.
Carving a face out of outlines gives flat eyes and a doubled nose; people see that at once. Front picture: where everything sits. Side picture: the profile and the ears."""
import os,sys,json,subprocess,numpy as np,bpy
HERE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));HERO=os.path.join(os.path.dirname(HERE),'heroes')
KEYS=dict(nose=.9,olips=1.,lbrow=.6,rbrow=.6,contour=.7,lup=1.,llo=1.,rup=1.,rlo=1.)
sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1))
class TPS:
    def __init__(s,a,b,lam=.0):
        s.a=np.asarray(a,float);n=len(a);P=np.c_[np.ones(n),s.a];L=np.zeros((n+3,n+3));L[:n,:n]=s.k(s.a)+lam*np.eye(n);L[:n,n:]=P;L[n:,:n]=P.T;s.w=np.linalg.lstsq(L,np.r_[np.asarray(b,float),np.zeros((3,2))],rcond=None)[0]
    def k(s,p): r=((p[:,None]-s.a[None])**2).sum(-1);return .5*r*np.log(r+1e-9)
    def __call__(s,p): return s.k(p)@s.w[:-3]+np.c_[np.ones(len(p)),p]@s.w[-3:]
def points(I,n):
    """face points of the front picture in figure units"""
    p=f'{I.d}/.keep/face.png';os.makedirs(f'{I.d}/.keep',exist_ok=True);im=I.img('dressed','front');h,w=im.shape[:2];o=im[...,:3]*im[...,3:]+.79*(1-im[...,3:])
    b=bpy.data.images.new('f',w,h);b.pixels.foreach_set(np.concatenate([o,np.ones((h,w,1))],2)[::-1].astype(np.float32).ravel());b.filepath_raw=p;b.file_format='PNG';b.save()
    F=find('face',[p])[0]['faces']
    if not F: raise ValueError('no human face found in the front picture')
    a0,a1,b0,b1=I.box('dressed','front');return {k:np.array([(a0+x/w*(a1-a0),b1-y/h*(b1-b0)) for x,y in v]) for k,v in F[0].items() if isinstance(v,list)}
def lids(I,O):
    """the edges of the lids, from the eyes' own colour on the map"""
    import pmap as PT
    R={}
    for a,p in O['parts'].items():
        if p['item']!='eyes' or p['view']!='front': continue
        M,_=PT.mask(I,a,(),False,0.,True);a0,a1,b0,b1=I.box('dressed','front');h,w=M.shape
        for s in 'lr':
            x=np.flatnonzero(M.any(0));u=a0+(x+.5)/w*(a1-a0);x=x[(u<0)==(s=='l')]
            if len(x)<8: continue
            g=np.linspace(x[0],x[-1],11).round().astype(int);t=[];o=[]
            for c in g: y=np.flatnonzero(M[:,c]) if M[:,c].any() else np.array([h//2]);t.append(b1-y[0]/h*(b1-b0));o.append(b1-(y[-1]+1)/h*(b1-b0))
            q=a0+(g+.5)/w*(a1-a0);f=lambda v:np.convolve(np.pad(v,1,mode='edge'),[.25,.5,.25],'valid')
            R[s+'up'],R[s+'lo']=np.stack([q,f(t)],1),np.stack([q,f(o)],1)
    return R
def base(sex):
    """the head everything starts from: verts, faces of skin and eyeballs, face anchors"""
    B=person();o=B['woman' if sex=='woman' else 'man'];J=json.loads(str(B['anchors']));AN={k:([i for a in J[k] for i in a['v']],np.array([w for a in J[k] for w in a['w']]),np.repeat(np.arange(len(J[k])),[len(a['v']) for a in J[k]])) for k in KEYS}
    return np.array(o,float),[a[a>=0].tolist() for a in B['body']],{q:B['eye_'+q].tolist() for q in 'rl'},AN
_P={}
def person():
    """base/person.npz: a plain man and a plain woman on the CC0 body of MakeHuman/MPFB (see base/README.md)"""
    if not _P: _P.update(np.load(f'{HERE}/base/person.npz'))
    return _P
def find(what,files):
    """the points of faces ('face') or hands ('hand') in pictures. On a Mac its own finder, elsewhere Google MediaPipe (./finder/setup.sh, once)"""
    end='.json' if what=='face' else '.hand.json';env=os.environ.get('KIT_FINDER') or next((q for q in(f'{HERE}/finder/env/Scripts/python.exe',f'{HERE}/finder/env/bin/python') if os.path.exists(q)),None)
    if sys.platform=='darwin' and not os.environ.get('KIT_FINDER'): c=[f'{HERE}/lib/'+('landmarks' if what=='face' else 'handpoints')]
    elif env: c=[env,f'{HERE}/finder/finder.py',what,f'{HERE}/finder']
    else: raise ValueError(f'the finder of {what}s is not set up on this computer. Once: ./finder/setup.sh')
    for p in files:
        if os.path.exists(p[:-4]+end): os.remove(p[:-4]+end) # never an answer of last time
    r=subprocess.run([*c,*files],capture_output=True,text=True);R=[json.load(open(p[:-4]+end)) if os.path.exists(p[:-4]+end) else None for p in files]
    if files and not any(R): raise ValueError(f'the finder of {what}s failed: '+(r.stderr or r.stdout)[-300:].strip().replace('\n',' '))
    return R
def fit(I,O,sex='man',beard=.02,say=print):
    o,F,E,AN=base(sex);ap=lambda k:(lambda i,w,g:np.stack([np.bincount(g,o[i,c]*w) for c in range(3)],1))(*AN[k]);body=np.zeros(len(o),bool);body[sorted({i for a in F for i in a})]=1
    D=points(I,None);L=lids(I,O);D.update({k:v for k,v in L.items()});T={k:np.array(D[k]) for k in KEYS}
    ce={s:(T[s+'up'].mean(0)+T[s+'lo'].mean(0))/2 for s in 'lr'};pd=abs(ce['r'][0]-ce['l'][0]);em=(ce['l']+ce['r'])/2;bc={s:o[E[s]].mean(0) for s in 'lr'};k=pd/abs(bc['r'][0]-bc['l'][0]);bm=(bc['l']+bc['r'])/2
    o=(o-bm)*k+[em[0],0,em[1]]
    # the beard stands on the skin: the skin lies further in
    lowr=sm(0,.5*pd,em[1]-.75*pd-T['contour'][:,1])[:,None];c=np.array([em[0],em[1]-.6*pd]);d=c-T['contour'];T['contour']=T['contour']+d/np.linalg.norm(d,axis=1)[:,None]*beard*lowr
    # the profile of the side picture, without the beard
    import pmap as PT
    A_=I.img('dressed','side')[...,3]>.5;a0,a1,b0,b1=I.box('dressed','side');h,w=A_.shape;Ls=np.load(f'{I.d}/map/side1.npy') if os.path.exists(f'{I.d}/map/side1.npy') else None
    num={O['parts'][a]['item']:None for a in O['parts']};bm_=None
    for a,p in O['parts'].items():
        if p['view']=='side' and p['item']=='beard': M,_=PT.mask(I,a,(),False,0.,True);M=M[np.ix_((np.arange(h)*M.shape[0]/h).astype(int),(np.arange(w)*M.shape[1]/w).astype(int))];bm_=M if bm_ is None else bm_|M
    zz=np.linspace(em[1]+.75*pd,T['contour'][:,1].min()+.03*pd,70);want=[]
    SK_=None;T_=PT.table(os.path.basename(I.d.rstrip('/')))
    if Ls is not None: # only the face itself has the profile, not a brim or a lock that hangs before it
        nm_=[t[1] for t in T_ if t[0]==1];on_=PT.lies_on(T_);fc=[t[1] for t in T_ if t[3].split()[0]=='human'];mine={q for q in nm_ if q in fc or q in('eyes','beard','brows') or 'grown' in next(t[3] for t in T_ if t[1]==q).split() and set(on_[q])&set(fc)}
        SK_=np.isin(Ls,[nm_.index(q)+1 for q in mine]);SK_=SK_[np.ix_((np.arange(h)*Ls.shape[0]/h).astype(int),(np.arange(w)*Ls.shape[1]/w).astype(int))]&A_
    for z in zz:
        y=min(int((b1-z)/(b1-b0)*h),h-1);x=np.flatnonzero(A_[y])
        if SK_ is not None:
            f_=np.flatnonzero(SK_[y]);d_=int(.02*pd/abs(a1-a0)*w)+2
            if not len(f_) or A_[y,max(f_[0]-3*d_,0):max(f_[0]-d_,0)].mean()>.5 if len(f_) and f_[0]>3*d_ else not len(f_): want.append(np.nan);continue # something hangs before it here
            x=f_
        if not len(x): want.append(np.nan);continue
        x=x[0];want.append(a0+x/w*(a1-a0)+(beard if bm_ is not None and bm_[y,x:x+6].any() else 0))
    want=np.array(want,float);ok_=np.isfinite(want);HID=~ok_
    if ok_.sum()<12: raise ValueError('the side picture does not show the profile of the face')
    want=np.interp(np.arange(len(want)),np.flatnonzero(ok_),want[ok_])
    want=np.convolve(np.pad(want,2,mode='edge'),[.1,.2,.4,.2,.1],'valid')
    from mathutils.bvhtree import BVHTree
    def edge(): t=BVHTree.FromPolygons([tuple(x) for x in o],F);r=[t.ray_cast((em[0]+.001,-9.,z),(0,1,0))[0] for z in zz];return np.array([q[1] if q else np.nan for q in r])
    o[:,1]+=np.nanmedian(np.where(HID,np.nan,want-edge())[:30 if (~HID[:30]).sum()>5 else 70]);fix=np.array([em+np.array(q)*pd for q in((-1.5,1.3),(-.8,1.6),(0,1.7),(.8,1.6),(1.5,1.3),(-1.6,-3.2),(0,-3.3),(1.6,-3.2),(-1.7,.4),(1.7,.4))])
    TT=np.concatenate([T[q] for q in KEYS]);wt=np.concatenate([np.full(len(T[q]),KEYS[q]) for q in KEYS])[:,None]
    for it in range(7):
        P=np.concatenate([ap(q) for q in KEYS]);e=np.linalg.norm(P[:,[0,2]]-TT,axis=1);i=0;R={}
        for q in KEYS: R[q]=round(float(e[i:i+len(T[q])].mean()/pd*100),1);i+=len(T[q])
        cur=edge();dy=np.nan_to_num(want-cur);dy=np.interp(np.arange(len(dy)),np.flatnonzero(~HID),dy[~HID]) # where it is hidden the base head's own profile goes on
        if it in(0,6): say(f'  face round {it}: points off by {R} % of the eye distance, profile by {np.abs(dy).mean():.3f}, at most {np.abs(dy).max():.3f}')
        if it==6: break
        if it in(0,1): # jaw and skull behind the cheeks get narrower or wider together with the face, else a step is left behind the jaw
            i_=sum(len(T[q]) for q in list(KEYS)[:list(KEYS).index('contour')]);pc_,tc_=P[i_:i_+len(T['contour']),:][:,[0,2]],T['contour'];zb_=np.linspace(tc_[:,1].min()+.25*pd,tc_[:,1].max(),12)
            hw_=lambda C:np.mean([np.interp(zb_,*(lambda e:(e[:,1],np.abs(e[:,0]-em[0])))(C[(C[:,0]-em[0])*q_>0][np.argsort(C[(C[:,0]-em[0])*q_>0][:,1])])) for q_ in(1,-1)],0);g_=np.clip(np.convolve(np.pad(hw_(tc_)/hw_(pc_),2,mode='edge'),np.ones(5)/5,'valid'),.7,1.3);g_=1+np.sign(g_-1)*np.maximum(np.abs(g_-1)-.06,0)
            o[:,0]=em[0]+(o[:,0]-em[0])*(1+(np.interp(o[:,2],zb_,g_)-1)*sm(.5*pd,1.5*pd,o[:,1]-P[:,1].min()))
        W=TPS(np.r_[P[:,[0,2]],fix],np.r_[P[:,[0,2]]+(TT-P[:,[0,2]])*wt*.95,fix],.0008);ear=o[:,1]-P[:,1].min();fr=1-sm(1.3*pd,2.1*pd,ear);m=np.abs(o[:,2]-em[1])<3.4*pd;q=o[m][:,[0,2]];o[np.flatnonzero(m)[:,None],[0,2]]=q+(W(q)-q)*fr[m][:,None]
        dy=np.clip(np.convolve(np.pad(dy,1,mode='edge'),[.25,.5,.25],'valid'),-.3*pd,.3*pd);sg=np.interp(o[:,2],[T['contour'][:,1].min(),T['olips'][:,1].mean(),T['nose'][:,1].min(),T['nose'][:,1].min()+.25*pd,em[1],em[1]+.4*pd],np.array([.55,.5,.26,.17,.16,.5])*pd)
        n_=max(3,int(.45*pd/abs(zz[1]-zz[0])))|1;K_=np.hanning(n_+2)[1:-1];K_/=K_.sum();low=np.convolve(np.pad(dy,n_//2,mode='edge'),K_,'valid');hi_=dy-low # the broad shape spreads over the cheeks, lips and chin stay in the middle: else they run round the face as folds
        o[:,1]+=(np.interp(o[:,2],zz[::-1],low[::-1])*np.exp(-.5*((o[:,0]-em[0])/sg)**2)+np.interp(o[:,2],zz[::-1],hi_[::-1])*np.exp(-.5*((o[:,0]-em[0])/np.minimum(sg,.24*pd))**2))*.8*(1-sm(.6*pd,1.3*pd,o[:,1]-want.min()))
    # the wings of the nose: as wide as the nose is on the map, else cheek is painted on them
    nz=[p for p in O['parts'].values() if p['item']=='nose' and p['view']=='front']
    if nz:
        q0=max(nz,key=lambda p:p['area']);zn=q0['z'][0]+.13*pd
        def wing(sg):
            t=BVHTree.FromPolygons([tuple(x) for x in o],F);x=np.linspace(.12*pd,.5*pd,77);y=[]
            for u in x:
                h_=[t.ray_cast((em[0]+sg*u,-9.,zn+k*pd),(0,1,0))[0] for k in(-.03,0,.03)];y.append(np.mean([p_[1] for p_ in h_ if p_] or [np.nan]))
            return x[np.nanargmax(np.gradient(np.convolve(np.pad(y,2,mode='edge'),np.ones(5)/5,'valid'),x))]
        for sg in(1,-1):
            to=abs((q0['u'][1] if sg>0 else q0['u'][0])-em[0]);w0=wing(sg)
            for _ in range(3):
                w1=wing(sg);u=(o[:,0]-em[0])*sg;k_=np.clip(to/w1,.7,1.3);m_=sm(0,1,u/w1)*(1-sm(1.0,2.0,u/w1))*(1-sm(.25,.6,np.abs(o[:,2]-zn)/pd))*(o[:,1]<want.min()+.75*pd)*(u>0);o[:,0]+=sg*(k_-1)*w1*m_
            say(f'  nose wing {sg}: {w0:.3f} -> {wing(sg):.3f}, the picture says {to:.3f}')
    # ears: where the side picture shows them
    s_=[p for p in O['parts'].values() if p['item']=='ears' and p['view']=='side'];f_=[p for p in O['parts'].values() if p['item']=='ears' and p['view']=='front']
    if s_ and f_:
        s0=max(s_,key=lambda p:p['area']);yb,zb=s0['u'],s0['z'];hw=np.abs(o[body&(np.abs(o[:,2]-em[1]-.9*pd)<.12*pd)][:,0]).max();ez_=np.mean(zb)
        for q in(1,-1): # the ear is what stands out sideways at its height
            x=o[:,0]*q;reg=body&(np.abs(o[:,2]-em[1]+.45*pd)<1.1*pd)&(np.abs(o[:,1]-o[body&(np.abs(o[:,2]-em[1])<.3*pd)&(x>0)][x[body&(np.abs(o[:,2]-em[1])<.3*pd)&(x>0)].argmax(),1])<.6*pd);e=reg&(x>x[reg].max()-.22*pd)
            y0,y1=np.quantile(o[e,1],[.02,.98]);z0,z1=np.quantile(o[e,2],[.02,.98]);fx=[p['u'] for p in f_ if sum(p['u'])*q>0];xm=max(map(abs,fx[0])) if fx else x[e].max()
            d_=np.sqrt(((o[:,1]-(y0+y1)/2)/(y1-y0))**2+((o[:,2]-(z0+z1)/2)/(z1-z0))**2);w=(1-sm(.62,1.5,d_))*sm(.1*pd,.7*pd,x)*body
            ny=np.mean(yb)+(np.clip(o[:,1],y0-.3*(y1-y0),y1+.3*(y1-y0))-(y0+y1)/2)*(yb[1]-yb[0])/(y1-y0);nz=np.mean(zb)+(np.clip(o[:,2],z0-.3*(z1-z0),z1+.3*(z1-z0))-(z0+z1)/2)*(zb[1]-zb[0])/(z1-z0)
            say(f'  ear {q}: {y0:.2f}..{y1:.2f} high {z0:.2f}..{z1:.2f} -> {yb[0]:.2f}..{yb[1]:.2f} high {zb[0]:.2f}..{zb[1]:.2f}, out {x[e].max():.2f} -> {xm:.2f}')
            dx=np.where(e,1,0)*0+(xm-x[e].max())*sm(x[e].max()-.35*pd,x[e].max(),x);o[:,1]+=(ny-o[:,1])*w;o[:,2]+=(nz-o[:,2])*w;o[:,0]+=q*dx*w
    N_=T['nose'];info=dict(nose=[float(N_[:,0].min()),float(N_[:,0].max()),float(N_[:,1].min()),float(N_[:,1].max())],pd=pd,em=em.tolist(),want=want.tolist(),zz=zz.tolist(),ear=[s_[0]['u'],s_[0]['z']] if s_ else None,ears=[f['u']+f['z'] for f in f_])
    # how far back the eye corners, the hair line and the edge of the beard lie: places both pictures show
    import depth as DP
    P_=DP.places(I.d,lambda v:I.box('dressed',v),lambda K,A:PT.nearest_label(K,A,60))
    if len(P_):
        g_,lo_,hi_=solid(o,F,.01);lo_=lo_.copy();lo_[2]=max(lo_[2],0);r=DP.bend(g_,lo_,hi_,P_,lambda t:say('  '+t))
        if r is not None: o[:,1]+=r[0].shift(o)*(o[:,2]>-.1)
    # eyeballs: round, just behind the lids
    B=[];es=[p['u'] for p in O['parts'].values() if p['item']=='eyes' and p['view']=='side']
    for s in 'lr': # the outer corner lies where the side picture shows the end of the eye, and never so far back that the eye looks sideways
        up,lo=ap(s+'up'),ap(s+'lo');m_=(up+lo)/2;m_=m_[np.argsort(np.abs(m_[:,0]-em[0]))];a_,b_=m_[0],m_[-1];wd_=abs(b_[0]-a_[0]);to=es[0][1]+.02*pd if es else b_[1];to=min(max(to,a_[1]+.15*wd_),a_[1]+.5*wd_)
        t=np.clip((np.abs(o[:,0]-a_[0])*np.sign((o[:,0]-a_[0])*(b_[0]-a_[0])))/wd_,0,1.);dz=np.abs(o[:,2]-(a_[2]+(b_[2]-a_[2])*t))/pd;dx=np.maximum(0,(o[:,0]-b_[0])*np.sign(b_[0]-a_[0]))/pd;k=t*t*(3-2*t)*(1-sm(.15,.6,np.hypot(dz,dx)))*(o[:,1]<b_[1]+.5*pd);say(f'  eye {s}: outer corner {b_[1]:.3f} -> {to:.3f}');o[:,1]+=(to-b_[1])*k
    for s in 'lr':
        a=np.r_[ap(s+'up')[3:8],ap(s+'lo')[3:8]];w_o=np.ptp(ap(s+'up')[:,0]);r=min(.53*w_o,.36*pd) if w_o>.47*pd else .235*pd;c=np.array([a[:,0].mean()+np.sign(em[0]-a[:,0].mean())*.035*pd,0,a[:,2].mean()]);c[1]=np.percentile(a[:,1]+np.sqrt(np.maximum(r*r-(a[:,0]-c[0])**2-(a[:,2]-c[2])**2,0)),50);B.append((c.tolist(),float(r),T[s+'up'],T[s+'lo'],(lambda e:e[np.argsort(e[:,0])])((ap(s+'up')+ap(s+'lo'))[:,:2]/2)))
        t_=BVHTree.FromPolygons([tuple(x) for x in o],F)
        for dx_,dz_ in((0,-.30),(np.sign(c[0]-em[0])*.2,-.24)): # the cheek below the eye carries the ball: it lies hardly further back than the lid does
            h_=t_.ray_cast((c[0]+dx_*pd,-9.,c[2]+dz_*pd),(0,1,0))[0]
            if h_ is None: continue
            g_=h_[1]-(c[1]-(.80 if dx_==0 else .55)*r);say(f'  cheek below eye {s}: {g_:+.3f}')
            if g_>0: o[:,1]-=g_*.8*np.exp(-.5*(((o[:,0]-c[0]-dx_*pd)/(.26*pd))**2+((o[:,2]-c[2]-dz_*pd)/(.2*pd))**2))*(o[:,1]<h_[1]+.6*pd)*sm(.10*pd,.24*pd,np.abs(o[:,0]-em[0]))*sm(-.02*pd,.12*pd,c[2]-o[:,2]);t_=BVHTree.FromPolygons([tuple(x) for x in o],F)
        q=o-c;d_=np.linalg.norm(q,axis=1);k_=np.flatnonzero(body&(d_<r+.004)&(q[:,1]<-.15*r));up,lo=ap(s+'up'),ap(s+'lo');up,lo=up[np.argsort(up[:,0])],lo[np.argsort(lo[:,0])]
        x,z=o[k_,0],o[k_,2];ins=(x>up[0,0])&(x<up[-1,0])&(z<np.interp(x,up[:,0],up[:,2])-.002)&(z>np.interp(x,lo[:,0],lo[:,2])+.002);k_=k_[~ins];o[k_]=c+q[k_]/d_[k_][:,None]*(r+.004) # the lids lie on the ball, what is inside the opening stays behind it
    # the neck is as wide as in the front picture: the base head brings its own shoulders along
    nk=[a for a,p in O['parts'].items() if p['item']=='neck' and p['view']=='front']
    if nk:
        a_=max(nk,key=lambda a:O['parts'][a]['area']);M,_=PT.mask(I,a_,(),False,0.,True);x0,x1,z0,z1=I.box('dressed','front');h,w=M.shape;zr=z1-(np.arange(h)+.5)/h*(z1-z0);r=np.flatnonzero(M.any(1))[::-1] # from below
        hw=np.maximum.accumulate([np.ptp(np.flatnonzero(M[y]))/w*(x1-x0)/2 for y in r][:]);zr=zr[r];top=em[1]-1.75*pd # hair may hide the edge higher up, and a neck is no wider there than below... so the widest row so far counts
        ed=np.array([(f[i],f[i-1]) for f in F for i in range(len(f))]);A1,A2=o[ed[:,0]],o[ed[:,1]];g=np.linspace(max(o[:,2].min(),-.3),top,40)
        def wide(z): # the width of the skin cut exactly at this height
            j=(A1[:,2]-z)*(A2[:,2]-z)<0;t=(z-A1[j,2])/(A2[j,2]-A1[j,2]);return np.abs(A1[j,0]+t*(A2[j,0]-A1[j,0])-em[0]).max(initial=.01)
        wd=np.array([wide(z) for z in g]);k=np.clip(np.interp(g,zr,hw)/wd,.3,1.);f_=np.interp(o[:,2],g,k);u=1-sm(top-.35*pd,top,o[:,2])
        o[:,0]=em[0]+(o[:,0]-em[0])*(1+(f_-1)*u);say('  neck: '+', '.join(f'at {a:.2f} {b:.2f} -> {b*c:.2f}' for a,b,c in list(zip(g,wd,k))[::8]))
    return o,F,B,info

_G={};INFO={};_M={}
def solid(o,F,voxel):
    """a closed mesh as a distance field"""
    import openvdb as V
    z0=-.12;F=[f for f in F if o[f][:,2].min()>z0-.15];me=bpy.data.meshes.new('h');me.from_pydata([tuple(x) for x in o],[],F);ob=bpy.data.objects.new('h',me);bpy.context.scene.collection.objects.link(ob)
    m=ob.modifiers.new('s','SUBSURF');m.levels=2
    import bmesh
    dg=bpy.context.evaluated_depsgraph_get();b=bmesh.new();b.from_mesh(ob.evaluated_get(dg).to_mesh());bmesh.ops.delete(b,geom=[v for v in b.verts if not v.link_faces],context='VERTS');bmesh.ops.holes_fill(b,edges=[e for e in b.edges if e.is_boundary],sides=0);bmesh.ops.triangulate(b,faces=b.faces[:])
    P=np.array([v.co[:] for v in b.verts],np.float32);b.verts.index_update();K=np.array([[v.index for v in f.verts] for f in b.faces],np.uint32);b.free();bpy.data.objects.remove(ob)
    g=V.FloatGrid.createLevelSetFromPolygons(P,triangles=K,transform=V.createLinearTransform(voxelSize=voxel),halfWidth=12.);lo=np.floor(P.min(0)/voxel).astype(int)-14;hi=np.ceil(P.max(0)/voxel).astype(int)+14;D=np.empty(hi-lo,np.float32);g.copyToArray(D,ijk=tuple(int(x) for x in lo))
    def f(p):
        q=np.asarray(p,np.float32)/voxel-lo;c=np.clip(q,0,np.array(D.shape)-1.001);i=c.astype(int);t=c-i;r=0
        for a in(0,1):
            for b_ in(0,1):
                for e in(0,1): r=r+D[i[:,0]+a,i[:,1]+b_,i[:,2]+e]*(t[:,0] if a else 1-t[:,0])*(t[:,1] if b_ else 1-t[:,1])*(t[:,2] if e else 1-t[:,2])
        return (r+np.linalg.norm(q-c,axis=1)*voxel).astype(np.float32)
    return f,P.min(0)-.01,P.max(0)+.01
def lid(b):
    import bmesh
    nx={e.verts[0]:[] for e in b.edges if e.is_boundary};[nx.setdefault(x,[]).append(y) for e in b.edges if e.is_boundary for x,y in((e.verts[0],e.verts[1]),(e.verts[1],e.verts[0]))];seen=set() # every open rim gets a lid of four-sided faces: the painting counts on those
    for a in list(nx):
        if a in seen: continue
        R=[a];seen.add(a)
        while True:
            t=[y for y in nx[R[-1]] if y not in seen]
            if not t: break
            R.append(t[0]);seen.add(t[0])
        if len(R)<4: continue
        c_=b.verts.new(sum((v.co for v in R[1:]),R[0].co.copy())/len(R));m_=len(R)
        for q in range(0,m_-m_%2,2):
            try: b.faces.new((c_,R[q],R[q+1],R[(q+2)%m_]))
            except ValueError: pass
    bmesh.ops.delete(b,geom=[f for f in b.faces if len(f.verts)!=4],context='FACES');bmesh.ops.delete(b,geom=[v for v in b.verts if not v.link_faces],context='VERTS');bmesh.ops.recalc_face_normals(b,faces=b.faces[:]);b.verts.index_update();b.verts.ensure_lookup_table()
def surface(d,level=3):
    """the skin of the fitted head as it is: carved out of little cubes the lids tear at the corners, so the face keeps the real surface"""
    import bmesh
    o,F,E_,pd=_M[d];F=[f for f in F if o[f][:,2].min()>-.27];me=bpy.data.meshes.new('h');me.from_pydata([tuple(x) for x in o],[],F);ob=bpy.data.objects.new('h',me);bpy.context.scene.collection.objects.link(ob);m=ob.modifiers.new('s','SUBSURF');m.levels=level
    dg=bpy.context.evaluated_depsgraph_get();b=bmesh.new();b.from_mesh(ob.evaluated_get(dg).to_mesh());bmesh.ops.delete(b,geom=[v for v in b.verts if not v.link_faces],context='VERTS')
    bmesh.ops.delete(b,geom=[f for f in b.faces if max(v.co.z for v in f.verts)<.001],context='FACES')
    for v in b.verts: v.co.z=max(v.co.z,.001)
    lid(b)
    for c,r,u,l in E_: # the skin round the opening lies on the ball, a little thicker further from the edge of the lid
        v=np.array([x.co[:] for x in b.verts]);q=v-c;k=np.flatnonzero((np.linalg.norm(q,axis=1)<r+.09*pd)&(q[:,1]<.36*r));u,l=u[np.argsort(u[:,0])],l[np.argsort(l[:,0])];x,z=v[k,0],v[k,2]
        g=np.linspace(0,1,80);pq=np.concatenate([np.stack([np.interp(g,np.linspace(0,1,len(w)),w[:,i]) for i in(0,1)],1) for w in(u,l)]);d2=np.sqrt(((np.c_[x,z][:,None]-pq[None])**2).sum(-1)).min(1);ins=(x>u[0,0])&(x<u[-1,0])&(z<np.interp(x,u[:,0],u[:,1]))&(z>np.interp(x,l[:,0],l[:,1]))
        d_=np.linalg.norm(q[k],axis=1);w=pd*(.018+.010*sm(0,.2,d2/pd));j=~ins&(d_<r+2*w);t=r+w+np.maximum(d_-r,0)**2/(4*w)
        for i,m_ in zip(k[j],(v[k]+(c+q[k]/d_[:,None]*t[:,None]-v[k])*(1-sm(-.1,.35,q[k,1]/r))[:,None])[j]): b.verts[int(i)].co=m_
    b.normal_update();v=np.array([x.co[:] for x in b.verts],np.float32);n=np.array([x.normal[:] for x in b.verts],np.float32);f=np.array([[x.index for x in q.verts] for q in b.faces],np.int32);b.free();bpy.data.objects.remove(ob);return v,f,n
def slender(I,O,o,F,say=print):
    """a long neck: the picture ends above the shoulders, so the shoulders of the measured body are drawn in to the neck that the pictures show"""
    import pmap as PT
    it=next((p['item'] for p in O['parts'].values() if 'neck' in p['item'] and p['view']=='front'),None);jaw=[p['z'][0] for p in O['parts'].values() if p['view']=='front' and p['item']=='face']
    if it is None or not jaw: return o,F
    def spans(v):
        q=PT.whole(I,f'{it}.{v[0]}')
        if not q: return None
        M=q[0];a0,a1,b0,b1=I.box('dressed',v);h,w=M.shape;R=[]
        for y in range(0,h,4):
            x=np.flatnonzero(M[y])
            if len(x)>5: R.append((b1-(y+.5)*(b1-b0)/h,*sorted((a0+x[0]/w*(a1-a0),a0+(x[-1]+1)/w*(a1-a0)))))
        return np.array(R[::-1]) if len(R)>5 else None
    f,s=spans('front'),spans('side');z1=min(jaw)-.03
    if f is None: return o,F
    G=np.linspace(-.3,z1,24);k=[(np.abs(o[:,2]-z)<.03) for z in G];have=np.array([np.ptp(o[m,0]) if m.sum()>3 else np.nan for m in k]);zq=np.clip(G,f[0,0]+.02,f[-1,0]);want=np.interp(zq,f[:,0],f[:,2]-f[:,1])
    if not np.nanmax(have[G>.0]/want[G>.0])>1.6: return o,F
    r_=np.where(np.isfinite(have),have,1e9)/want;t=len(G)-1
    hy_=np.array([np.ptp(o[m,1]) if m.sum()>3 else 1e9 for m in k]);bk=np.array([o[m,1].max() if m.sum()>3 else 1e9 for m in k])
    while t>0 and r_[t-1]<1.12 and hy_[t-1]<1.12*hy_[-1] and bk[t-1]<bk[-1]+.10: t-=1
    zc=float(min(G[t]+.01,z1)) # so far down it is a neck, below it come the shoulders: they go, and the neck runs on as the pictures show it
    K=[q for q in F if o[list(q)][:,2].min()>zc];cnt={}
    for q in K:
        for a,b in zip(q,[*q[1:],q[0]]): cnt[a,b]=1
    nx={a:b for a,b in cnt if (b,a) not in cnt};loops=[];left=dict(nx)
    while left:
        a=next(iter(left));R=[a]
        while R[-1] in left and len(R)<=len(nx):
            b=left.pop(R[-1])
            if b==R[0]: break
            R.append(b)
        loops.append(R)
    R=min((l for l in loops if len(l)>9),key=lambda l:o[l][:,2].mean(),default=None)
    if R is None or o[R][:,2].mean()>zc+.12: return o,F
    o=o.copy();yf=float(o[R][:,1].min());w0=float(np.interp(o[R][:,2].min(),G,want));lim=yf+1.05*w0+np.maximum(o[:,2]-zc-.22,0)*1.2;m_=(o[:,2]<zc+.5)&(o[:,1]>lim);o[m_,1]=lim[m_]+(o[m_,1]-lim[m_])*.06 # the slope of the back that rises to the nape
    P=o[R];c=(P.min(0)+P.max(0))/2;an=np.arctan2((P[:,1]-c[1])/np.ptp(P[:,1]),(P[:,0]-c[0])/np.ptp(P[:,0]));zt=P[:,2].min();fw=np.interp(zt,G,want);ys=None
    if s is not None: ys=lambda z:np.interp(np.clip(z,s[0,0]+.02,s[-1,0]),s[:,0],s[:,1])
    rings=[R];o=[*o];n_=14
    for k in range(1,n_+1):
        z=P[:,2]+(-.24-P[:,2])*k/n_;zm=float(z.mean());w=np.clip((zt-zm)/.12,0,1);w=w*w*(3-2*w);a,b=np.interp(np.clip(zm,f[0,0]+.02,f[-1,0]),f[:,0],f[:,1]),np.interp(np.clip(zm,f[0,0]+.02,f[-1,0]),f[:,0],f[:,2]);hx=(b-a)/2;hy=hx*1.02;y0=P[:,1].min()+(ys(zm)-ys(zt) if ys else 0.)
        E=np.stack([(a+b)/2+hx*np.cos(an),y0+hy+hy*np.sin(an),z],1);S_=np.stack([P[:,0],P[:,1]+(y0-P[:,1].min()),z],1);Q=S_*(1-w)+E*w;rings.append(list(range(len(o),len(o)+len(Q))));o+=[*Q]
    for A,B in zip(rings[:-1],rings[1:]):
        for i in range(len(A)): j=(i+1)%len(A);K.append([A[j],A[i],B[i],B[j]])
    say('  human: the pictures show no shoulders: the neck runs on down');return np.array(o),K
def field(I,O,sex,beard,voxel=.004,say=print):
    """the head as a solid: a distance field, and the two eyeballs"""
    if I.d in _G: return _G[I.d]
    o,F,B,info=fit(I,O,sex,beard,say);o,F=slender(I,O,o,F,say);_M[I.d]=(o,F,[(np.array(c),r,u,l) for c,r,u,l,_ in B],info['pd']);f,lo,hi=solid(o,F,voxel);INFO[I.d]=dict(info,eyes=[(c,r) for c,r,*_ in B])
    import sdf as S
    def opening(up,lo):
        x=np.linspace(up[0,0],up[-1,0],60);a,b=np.interp(x,up[:,0],up[:,1]),np.interp(x,lo[:,0],lo[:,1]);b=np.minimum(a,b);P2=np.r_[np.c_[x,a],np.c_[x,b]]
        def g(X): # how far outside the opening between the lids, seen from the front
            d=np.full(len(X),9.);
            for i in range(0,len(P2)): d=np.minimum(d,((X-P2[i])**2).sum(1))
            ins=(X[:,0]>x[0])&(X[:,0]<x[-1])&(X[:,1]<np.interp(X[:,0],x,a))&(X[:,1]>np.interp(X[:,0],x,b));return np.where(ins,-1,1)*np.sqrt(d)
        return g
    L=[(np.array(c),r,opening(u,l),e) for c,r,u,l,e in B];pd=info['pd']
    def whole(p):
        p=np.asarray(p,np.float32);d=f(p)
        for c,r,g,e in L:
            q=np.linalg.norm(p-c,axis=1);k=np.flatnonzero((q<r+.2*pd)&(p[:,1]<c[1]+.3*r))
            if not len(k): continue
            o2=g(p[k][:,[0,2]]);t=pd*(.016+.018*(1-sm(.02*pd,.25*pd,o2))) # the lid: a shell on the ball, thickest at its edge
            sh=np.maximum(q[k]-r-t,-(o2-.004));sh=np.maximum(sh,o2-.36*pd);v=S.smin(d[k],sh.astype(np.float32),.02*pd);fl=np.interp(p[k,0],e[:,0],e[:,1])+.05*pd-p[k,1];v=np.minimum(v,np.maximum(np.maximum(q[k]-r-.03*pd,fl),o2-.05*pd));tun=np.maximum(o2+.001,-fl);v=np.maximum(v,-tun);d[k]=v
        return d.astype(np.float32)
    def balls(p): return np.min([np.linalg.norm(np.asarray(p,np.float32)-c,axis=1)-r for c,r,*_ in L],0).astype(np.float32)
    B=(balls,np.float32(np.min([c-r for c,r,*_ in L],0)-.01),np.float32(np.max([c+r for c,r,*_ in L],0)+.01));info['regions']=dict(nose=info['nose'])
    _G[I.d]=(whole,lo,hi,B);return _G[I.d]
