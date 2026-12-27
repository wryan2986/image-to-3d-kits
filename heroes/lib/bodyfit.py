# pulls the 3D body onto the painted body: front, side and back outlines, in the painting's own pixels
import numpy as np,json,os
from mathutils import Vector
from mathutils.kdtree import KDTree
from base import D,shape
import ref
from ref import outline,fillmesh
def smooth(a,b,x): t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
FEM={'caucasian-female-young':1.0,'universal-female-young-maxmuscle-averageweight':.85,'universal-female-young-averagemuscle-averageweight':.15,'female-young-maxmuscle-averageweight-idealproportions':.8,
 'torso-vshape-incr':.2,'stomach-tone-incr':.5,'upperarm-muscle-incr':.5,'upperarm-shoulder-muscle-incr':.2,'lowerarm-muscle-incr':.4,'upperleg-muscle-incr':.7,'lowerleg-muscle-incr':.6,'torso-muscle-pectoral-incr':.2,'nipple-point-decr':1.,'nipple-size-decr':1.,
 'head-oval':.45,'cheek-bones-incr':.35,'mouth-lowerlip-volume-incr':.3,'mouth-upperlip-volume-incr':.25,'nose-scale-horiz-decr':.35,'nose-point-width-decr':.2,'nose-nostrils-angle-down':.6,'eye-scale-incr':.5}
MAL={'caucasian-male-young':1.0,'universal-male-young-maxmuscle-averageweight':1.0,'male-young-maxmuscle-averageweight-idealproportions':.9,
 'torso-vshape-incr':.4,'stomach-tone-incr':1.,'torso-muscle-dorsi-incr':.5,'torso-muscle-pectoral-incr':.6,'upperarm-muscle-incr':.6,'upperarm-shoulder-muscle-incr':.5,'lowerarm-muscle-incr':.6,'upperleg-muscle-incr':.6,'lowerleg-muscle-incr':.6,
 'head-rectangular':.2,'nose-nostrils-angle-down':.4}
BIG={'torso-muscle-dorsi-incr':1.,'torso-muscle-pectoral-incr':1.,'upperarm-muscle-incr':1.,'upperarm-shoulder-muscle-incr':1.,'lowerarm-muscle-incr':1.}
import people
MEN=('aldric','harrow','gideon','ansel')+people.men()
HAIRMAX=dict(ysolde=.27,maud=.27,kestrel=.27,ashka=.27)
HAIRMAX.update({h:people.P[h].get('hairmax',.27) for h in people.women() if people.P[h].get('hair_colour')!='blonde' or 1})
_W=None
def weights():
    global _W
    if _W is None: _W=json.load(open(D+'rigs/standard/weights.game_engine.json'))['weights']
    return _W
def wsum(n,keys,side=None):
    a=np.zeros(n)
    for b,l in weights().items():
        if any(k in b for k in keys) and (side is None or b.endswith('_'+side)):
            for i,w in l: a[i]+=w
    return a
ARM=('upperarm','lowerarm','hand','index','middle','ring','pinky','thumb')
HAND=('hand','index','middle','ring','pinky','thumb')
def joints(o,f):
    rig=json.load(open(D+'rigs/standard/rig.game_engine.json'));rig=rig.get('bones',rig);cube={}
    for g,a,_ in f:
        if g.startswith('joint-'): cube.setdefault(g,set()).update(a)
    J={}
    for b,i in rig.items():
        q=i['head'];J[b]=o[list(cube[q['cube_name']])].mean(0) if q.get('cube_name') in cube else o[q['vertex_indices']].mean(0) if q.get('vertex_indices') else o[q['vertex_index']] if 'vertex_index' in q else None
    return J
class Graph:
    def __init__(s,f,n):
        E=set()
        for g,a,_ in f:
            if g=='body':
                for i in range(len(a)): p,q=a[i],a[(i+1)%len(a)];E.add((p,q));E.add((q,p))
        s.E=np.array(sorted(E));s.n=n;s.k=np.bincount(s.E[:,0],minlength=n).astype(float);s.m=s.k>0
    def avg(s,u):
        r=np.stack([np.bincount(s.E[:,0],weights=u[s.E[:,1],c],minlength=s.n) for c in range(u.shape[1])],1);r[s.m]/=s.k[s.m][:,None];return r
    def solve(s,d,w,it=260):
        """spread the outline's displacement d (weight w) smoothly over the surface"""
        u=d*w[:,None];w=w[:,None]
        for _ in range(it): u=w*d+(1-w)*s.avg(u)
        for _ in range(4): u=.5*u+.5*s.avg(u)
        return u
def tris(f):
    T=[]
    for g,a,_ in f:
        if g=='body': T.append((a[0],a[1],a[2]));T+=[(a[0],a[2],a[3])] if len(a)>3 else []
    return np.array(T)
def tree(p):
    k=KDTree(len(p));[k.insert((x,y,0),i) for i,(x,y) in enumerate(p)];k.balance();return k
def follow(o0,o1,f,nb=13380):
    """joints, eyes and helpers follow the skin nearest to them"""
    idx=sorted({i for g,a,_ in f if g=='body' for i in a});k=KDTree(len(idx));[k.insert(Vector(o0[i]),i) for i in idx];k.balance();r=o1.copy();d=o1-o0
    for i in range(nb,len(o0)):
        q=k.find_n(Vector(o0[i]),16);w=np.array([1/(x[2]+.004)**2 for x in q]);r[i]=o0[i]+(d[[x[1] for x in q]]*w[:,None]).sum(0)/w.sum()
    return r
def hairless(h,img,m,side=False):
    if h not in HAIRMAX: return m
    b=ref.blur(img,1.);hr=b[...,2]<HAIRMAX[h]
    if people.like(h)=='ashka': hr&=(b[...,0]<.52)
    hr=ref.blur(hr.astype(np.float32),2.)>.45;return ref.clean(m&~hr,fill=False)
def behind(h,B,eye,sy,right):
    """a braid or long hair hanging behind the back in the side picture is not her back: learn the colour of hair and of body, take the hair off.
    returns the figure without it, and the rows where that changed the back"""
    img=ref.blur(B['side'],1.2);m=B['side_m'];hh=sy-eye;r=np.arange(m.shape[0]);bk=np.zeros(m.shape[0]) # hh: feet to eyes
    rows=lambda a,b:(r>sy-b*hh)&(r<sy-a*hh);X=np.arange(m.shape[1]);cols=np.where(m[rows(.15,.45)].any(0))[0]
    if not len(cols): return m,bk>0
    f=lambda q:np.stack([q[...,0],q[...,1],q[...,2],q[...,2]/(q[...,0]+.05)],-1);top=rows(1.02,1.2)[:,None]&m;leg=rows(.10,.42)[:,None]&m;hip=rows(.50,.62)[:,None]&m;I=f(img)
    if min(top.sum(),leg.sum(),hip.sum())<200: return m,bk>0
    def ll(k):
        P=I[k];u=np.median(P,0);d=np.abs(P-u).sum(1);P=P[d<np.quantile(d,.9)];u=P.mean(0);C=np.cov(P.T)*1.6+np.eye(4)*4e-4;D=I-u;return -.5*np.einsum('...i,ij,...j',D,np.linalg.inv(C),D)-.5*np.log(np.linalg.det(C))
    hr=(ll(top)-np.maximum(ll(leg),ll(hip)));hr=ref.blur((hr>0).astype(np.float32),2.5)>.5;hr&=(r>eye+.02*hh)[:,None]&(r<sy-.30*hh)[:,None]
    L=hr&(r<eye+.10*hh)[:,None] # only hair that hangs from the head: dark shorts can have the same colour
    for _ in range(400):
        n=L.sum();L=(ref.blur(L.astype(np.float32),2.5)>.02)&hr
        if L.sum()==n: break
    hr=L
    big=lambda M,k:ref.blur(M.astype(np.float32),k)>.06 # the soft rim of the hair goes too, then the body gets its own edge back
    q=ref.clean(m&~big(hr,3.5),fill=False);q|=big(q,2.)&m&~hr;ed=lambda M:np.array([(np.where(x)[0][0] if right else np.where(x)[0][-1]) if x.any() else np.nan for x in M]);d=np.abs(ed(m)-ed(q));ch=(np.nan_to_num(d)>.012*hh)&rows(.45,.86)
    if os.environ.get('BHD'): print('BHD',h,int(hh),'n',top.sum(),leg.sum(),hip.sum(),'hair px',hr.sum(),'med',np.round([np.median(I[k],0) for k in(top,leg,hip)],2).tolist(),'ch',ch.sum(),'max d',np.nanmax(d))
    if ch.sum()<.08*hh: return m,bk>0
    return q,ch
def fit(h,extra=None,log=True):
    B=ref.body(h);man=h in MEN;P=dict(MAL if man else FEM)
    if people.like(h) in('harrow','ansel') or people.P.get(h,{}).get('build')=='big': P.update(BIG)
    P.update(extra or {});o,vt,f=shape(P);n=len(o);bd=np.arange(n)<13380;bodyv=np.zeros(n,bool);bodyv[sorted({i for g,a,_ in f if g=='body' for i in a})]=1
    G=Graph(f,n);T=tris(f);eye=[i for g,a,_ in f if g in('helper-l-eye','helper-r-eye') for i in a];ez=o[eye][:,2].mean()
    gy=np.where(B['front_m'].any(1))[0][-1]-5.;s=ez/(gy-float(B['eye_y']));mx=float(B['mid_x']);X=lambda q:mx+q[:,0]/s;Y=lambda q:gy-q[:,2]/s
    J=joints(o,f);jf=B['front_j'].item();tj=lambda k:np.array([(jf[k][0]-mx)*s,(gy-jf[k][1])*s])
    # 1 rough alignment by joints: heights, then stance, then arms
    sym=lambda a:(np.abs(tj('left_'+a)[0])+np.abs(tj('right_'+a)[0]))/2;symz=lambda a:(tj('left_'+a)[1]+tj('right_'+a)[1])/2
    z0=[0,J['foot_l'][2],J['calf_l'][2],J['thigh_l'][2],J['upperarm_l'][2],ez,ez+.3];z1=[0,J['foot_l'][2],symz('leg_joint'),J['thigh_l'][2]*.4+.6*(symz('upLeg_joint')),J['upperarm_l'][2]*.4+.6*symz('shoulder_1_joint'),ez,ez+.3]
    if log: print('RISE',np.round(z0,3),'->',np.round(z1,3))
    a=o.copy();o[:,2]=np.interp(o[:,2],z0,z1);J=joints(o,f)
    arm=np.clip(wsum(n,ARM),0,1);leg=np.clip(wsum(n,('thigh','calf','foot','ball')),0,1);sg=np.sign(o[:,0])
    dx=np.interp(o[:,2],[0,J['foot_l'][2],J['calf_l'][2],J['thigh_l'][2]],[symx-J[k][0] for symx,k in((sym('foot_joint'),'foot_l'),(sym('foot_joint'),'foot_l'),(sym('leg_joint'),'calf_l'),(J['thigh_l'][0],'thigh_l'))])
    o[:,0]+=sg*dx*smooth(.0,.05,np.abs(o[:,0]))*(leg>.02)
    # shoulders out, then swing and stretch each arm bone onto the painted one
    J=joints(o,f);ds=(sym('shoulder_1_joint')-J['upperarm_l'][0])*.7;wd=smooth(.02,.17,np.abs(o[:,0]))*smooth(J['thigh_l'][2],J['upperarm_l'][2]-.05,o[:,2])*(1-smooth(J['upperarm_l'][2]+.02,J['upperarm_l'][2]+.10,o[:,2]));wd=np.maximum(wd,arm)*(leg<.5);o[:,0]+=sg*ds*wd;J=joints(o,f)
    q=o.copy()
    for sd,vs in(('l','left_'),('r','right_')):
        S,E,W=[J[k+sd] for k in('upperarm_','lowerarm_','hand_')];e=tj(vs+'forearm_joint');w=tj(vs+'hand_joint');S1=S.copy();E1=np.array([e[0],E[1],e[1]]);W1=np.array([w[0],W[1],w[1]])
        for bones,A0,B0,A1,B1 in((('upperarm',),S,E,S1,E1),(('lowerarm',)+HAND,E,W,E1,W1)):
            ww=wsum(n,bones,sd);u0=B0-A0;u1=B1-A1;L0=np.linalg.norm(u0[[0,2]]);L1=np.linalg.norm(u1[[0,2]]);c0=np.arctan2(u0[2],u0[0]);c1=np.arctan2(u1[2],u1[0]);th=c1-c0;r=a_=o-A0;c,sn=np.cos(th),np.sin(th)
            al=(r[:,0]*u0[0]+r[:,2]*u0[2])/L0**2;k=(L1/L0-1);al=np.clip(al,-.1,1) ;r=r+al[:,None]*np.array([u0[0],0,u0[2]])*k;m=np.stack([r[:,0]*c-r[:,2]*sn,r[:,1],r[:,0]*sn+r[:,2]*c],1)+A1
            q+=(m-o)*ww[:,None]
    # hands as long as the painted ones
    J=joints(follow(o,q,f),f);am=B['front_m']
    for sd,vs in(('l','left_'),('r','right_')):
        w=tj(vs+'hand_joint');xx=np.arange(am.shape[1]);sx=(xx-mx)*s;col=(sx>w[0]-.06)&(sx<w[0]+.10) if sd=='l' else (sx<w[0]+.06)&(sx>w[0]-.10);yy=np.where(am[:,col].any(1))[0];yy=yy[yy>(gy-w[1]/s)];run=yy[:np.argmax(np.r_[np.diff(yy)>1,True])+1];La=w[1]-(gy-run[-1])*s
        hw=wsum(n,HAND,sd);W0=J['hand_'+sd];Lm=np.linalg.norm(q[(hw>.5)&bodyv]-W0,axis=1).max();k=np.clip(La/Lm,.95,1.32);q=q+(q-W0)*(k-1)*hw[:,None]
        if log: print('HAND',sd,'art',round(La,3),'mesh',round(Lm,3),'x',round(float(k),2))
    o=follow(o,q,f)
    H=ez/.93 # nominal
    armw=wsum(n,ARM);hand=wsum(n,HAND)
    # side view
    right=man;SM=hairless(h,B['side'],B['side_m']);sy=np.where(B['side_m'].any(1))[0][-1]-3.
    HB=None
    if h in people.P:
        q_,ch_=behind(h,B,float(B['eye_y'])+sy-gy,sy,right)
        if ch_.any(): SM=q_;HB=ch_;print('HAIR BEHIND THE BACK taken off in',int(ch_.sum()),'rows')
    rows=np.arange(int(sy-1.0*ez/s),int(sy));fr=np.full(len(rows),np.nan);bk=fr.copy()
    for i,y in enumerate(rows):
        xs=np.where(SM[y])[0]
        if len(xs): fr[i],bk[i]=(xs[-1]+1,xs[0]) if right else (xs[0],xs[-1]+1)
    if HB is not None: # where the hair ends it leaves a small tick on the edge
        g=np.where(~np.isnan(bk))[0];b_=bk[g];z_=(sy-rows[g])*s;md=np.array([np.median(b_[max(i-14,0):i+15]) for i in range(len(b_))]);k_=(z_>.45*H)&(z_<.80*H)&(np.abs(b_-md)>2);b_[k_]=md[k_];bk[g]=b_
    zr=(sy-rows)*s;sgn=-1 if right else 1  # px = c + sgn*Y/s
    def srow(o):
        """front and back edge of torso and legs at each height"""
        m=bodyv&(armw<.35);z=o[m,2];y=o[m,1];st=np.linspace(.01,.98*ez,150);F=np.full(150,np.nan);K=F.copy()
        for i,q_ in enumerate(st):
            w=np.abs(z-q_)<.013
            if w.any(): F[i]=y[w].min();K[i]=y[w].max()
        g=~np.isnan(F);return st,np.interp(st,st[g],F[g]),np.interp(st,st[g],K[g])
    st,F,K=srow(o);ok=(zr>.10*H)&(zr<.62*H)&~np.isnan(fr);c=np.mean(((fr+bk)/2)[ok])-sgn*np.mean(np.interp(zr[ok],st,(F+K)/2))/s
    ART=hairless(h,B['front'],B['front_m']);pa,na=outline(ART);ka=tree(pa)
    lo,hi=(.700*H,.835*H) if not man else (9,9);zneck=J['neck_01'][2]-.01
    # the bust is grown afterwards, so the chest is first fitted straight across it
    for it in range(9):
        p=np.stack([X(o),Y(o)],1);M=fillmesh(p,T,*B['front_m'].shape);pm,nm=outline(M);km=tree(pm);d=np.zeros((n,3));w=np.zeros(n);lim=(46,40,32,26,22,18,14,12,10)[it];res=[]
        for i in np.where(bodyv&(o[:,2]<zneck)&(hand<.5))[0]:
            x=km.find((p[i,0],p[i,1],0))
            if x[2]>2.2: continue
            nn=nm[x[1]];z=o[i,2]
            if armw[i]<.4 and lo<z<hi: continue
            if people.like(h) in('harrow','gideon','ansel') and .285*H<z<.47*H: continue
            best=None
            for co,j,ds_ in ka.find_n((p[i,0],p[i,1],0),40):
                if ds_>lim: break
                if na[j]@nn>.70: best=j;break
            if best is None: continue
            t=(pa[best]-p[i])@nn;res.append(abs(t));d[i,0]=nn[0]*t*s;d[i,2]=-nn[1]*t*s;w[i]=.75
        w[bodyv&(o[:,2]>zneck+.02)]=1;u=G.solve(d,w);o1=o+u*.9;o1[~bodyv]=o[~bodyv];o=o1
        # side: depth only
        st,F,K=srow(o);zz=o[:,2];ff=np.interp(zz,st,F);kk=np.interp(zz,st,K)
        good=~np.isnan(fr);tf=np.interp(st,zr[good][::-1],((fr[good]-c)*sgn*s)[::-1]);tb=np.interp(st,zr[good][::-1],((bk[good]-c)*sgn*s)[::-1])
        if not man:
            r=(st>.695*H)&(st<.80*H);tf0=tf.copy();tf[r]=np.interp(st[r],[.695*H,.80*H],[np.interp(.695*H,st,tf0),np.interp(.80*H,st,tf0)+.002])
        ker=np.ones(5)/5;sm=lambda a:np.convolve(np.pad(a,2,'edge'),ker,'valid');tf,tb=sm(tf),sm(tb)
        if people.like(h)=='ashka': r=st>.575*H;i0=np.argmax(r);tb[r]=K[r]+(tb[i0-1]-K[i0-1])*np.exp(-(st[r]-st[i0-1])/.05)
        if HB is not None: r=st>.785*H;i0=np.argmax(r);tb[r]=K[r]+(tb[i0-1]-K[i0-1])*np.exp(-(st[r]-st[i0-1])/.05) # hair still covers the neck: keep a natural one
        TF=np.interp(zz,st,tf);TB=np.interp(zz,st,tb);yy=TF+(o[:,1]-ff)*(TB-TF)/np.maximum(kk-ff,.02)
        kz=smooth(.085*H,.125*H,zz)*(1-smooth(zneck-.05,zneck+.02,zz))*(1-smooth(.2,.7,armw))
        dy=np.zeros((n,1));dy[:,0]=np.clip(yy-o[:,1],-.05,.05)*kz;ra=(st>.10*H)&(st<.14*H);ank=np.mean(((tf+tb)/2-(F+K)/2)[ra]);foot=bodyv&(zz<.09*H);dy[foot,0]=dy[foot,0]*1+ank*(1-kz[foot])
        dy=G.solve(dy,np.where(bodyv,.5*(1-smooth(.2,.7,armw)),0),40);o[bodyv,1]+=.8*dy[bodyv,0]
        rs=(st>.09*H)&(st<.80*H);
        if not man: rs&=~((st>.69*H)&(st<.80*H))
        if log and it in(0,3,8): print('BODY',h,it,'front px',round(float(np.mean(res)),2),'max',round(float(np.max(res)),1),'n',len(res),'side px',round(float(np.nanmean(np.abs(F-tf)[rs])/s),2),round(float(np.nanmean(np.abs(K-tb)[rs])/s),2))
    base=shape(P)[0]
    # arms as deep as they are wide
    J1=joints(follow(q,o,f),f)
    o=follow(q,o,f)
    for sd in 'lr':
        for a_,b_ in(('upperarm_','lowerarm_'),('lowerarm_','hand_')):
            A,Bq=J1[a_+sd],J1[b_+sd];u=(Bq-A);L=np.linalg.norm(u);u/=L;ww=wsum(n,(a_[:-1],),sd);m=np.where(ww>.5)[0];r=o[m]-A;t=r@u/L;pr=np.cross(u,[0,1.,0]);pr/=np.linalg.norm(pr);r0=q[m]-joints(q,f)[a_+sd]
            for t0 in np.linspace(.1,.9,7):
                k=np.abs(t-t0)<.08
                if k.sum()<6: continue
            W=np.array([np.ptp((r@pr)[np.abs(t-t0)<.09]) if (np.abs(t-t0)<.09).sum()>5 else np.nan for t0 in np.linspace(.05,.95,10)]);Dp=np.array([np.ptp(r[np.abs(t-t0)<.09,1]) if (np.abs(t-t0)<.09).sum()>5 else np.nan for t0 in np.linspace(.05,.95,10)])
            k=np.nanmedian(W/Dp);k=np.clip(1+(k*.98-1)*.8,.75,1.5);yc=A[1]+t*L*u[1];o[m,1]=o[m,1]+(o[m,1]-yc)*(k-1)*(ww[m]-.5)*2*smooth(.0,.35,t if a_=='upperarm_' else t+.4)
            if log: print('ARM',a_+sd,'depth x',round(float(k),2))
    info=dict(s=s,gy=gy,mx=mx,sy=sy,c=c,sgn=sgn,H=H,ez=ez)
    if not man:
        # painted bust: how far it stands out, and where its fullest point sits
        z=zr[good];y=((fr[good]-c)*sgn*s);r=(z>.70*H)&(z<.80*H);i=np.argmin(np.where(r,y,9));rib=float(np.interp(.695*H,z[::-1],y[::-1]));info.update(apex_y=float(y[i]),apex_z=float(z[i]),rib_y=rib);print('BUST art apex z',round(info['apex_z']/H,4),'stands out',round((rib-info['apex_y'])*1000),'mm',end=' ')
        rows_=B['front_m'].shape[0];yb=int(gy-info['apex_z']/s);xs=np.where(ART[yb])[0];cxm=int(mx)
        l=cxm
        while l>0 and ART[yb,l-1]: l-=1
        r=cxm
        while r<ART.shape[1]-1 and ART[yb,r+1]: r+=1
        info['bust_half']=(r-l)/2*s;print('half width',round((r-l)/2*s/H,4))
        o=bust(o,f,info,G,bodyv)
    return o,vt,f,info
def bust(o,f,I,G,bodyv):
    """full rounded breasts grown from the clean chest to the painted size"""
    H=I['H'];n=len(o);o=o.copy();arm=1-smooth(.25,.55,wsum(n,('upperarm','lowerarm','hand')));aw=1-arm;z=o[:,2]/H;ax=np.abs(o[:,0]);sg=np.sign(o[:,0]);sg[sg==0]=1;S=H/1.798
    m=bodyv&(aw<.3)&(np.abs(z-I['apex_z']/H)<.02)&(ax>.04*S)&(ax<.10*S);wall=np.median(np.sort(o[m,1])[:max(8,m.sum()//2)]);ap=I['apex_y'];half=min(I['bust_half'],.0985*H)
    a=.0920*S;cx=np.clip(half-a*.965,.072*S,.090*S);czu,czd,zc=.0600*H,.0390*H,I['apex_z']+.000*H;b=.0960*S;cy=ap+b;front=o[:,1]<wall+.09
    dx=ax-cx;out=np.maximum(o[:,1]-(wall+.022),0)*.55*(dx>0);dx=dx+out;dz=o[:,2]-zc;cz=np.where(dz>0,czu,czd);u=dx/a;v=dz/cz;rho=np.hypot(u,v)+1e-9;th=np.clip(rho,0,1)*np.pi/2;s=np.sin(th)**.86;c=np.cos(th).clip(0)**.80
    N=np.c_[cx+a*s*u/rho,cy-b*c,zc+cz*s*v/rho];N[:,0]=np.maximum(N[:,0],.0008);w=smooth(-.002,.007,o[:,1]-N[:,1])*(rho<1)*bodyv*front*arm;q=np.c_[ax,o[:,1],o[:,2]];q=q+(N-q)*w[:,None];mid=(ax<1e-5)&bodyv
    soft=bodyv*arm*front*smooth(.70,1.0,rho)*(1-smooth(1.0,1.75,rho))*np.where(dz>0,1.,.30)
    for _ in range(12): Q=np.c_[sg*q[:,0],q[:,1:]];L=G.avg(Q);L[~G.m]=Q[~G.m];L[:,0]*=sg;q=q+(L-q)*(.5*np.maximum(soft,.06*w))[:,None]
    q[mid,0]=0;o=np.c_[sg*q[:,0],q[:,1:]];r=bodyv&(aw<.2)&(np.abs(o[:,2]-zc)<.012*H);print('BUST built apex',round(float(o[r,1].min()),3),'want',round(ap,3),'half',round(np.abs(o[r,0]).max()/H,4));return o
