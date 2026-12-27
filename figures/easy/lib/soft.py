# Every kind of part a soft figure can be made of: puppets, plush, toys, cartoon people.
# x = left/right (+ is right as seen from the front), y = front/back (- is the front), z = height. The figure is modelled with its arms straight out.
import sys,os,math,numpy as np,bpy
import parts as PT
from parts import kit,PAL,Bad,reg,one,MATN,NUM,R2,P3,P2,PTS
from kit import lin,norm,catmull
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt
PIC={} # set -> view -> dict(M=mask, a0,a1 across, b0,b1 up); filled by the tool
class Need(Bad): pass
def P_(PT_,mat): return PT_.m(mat)
def c1(mat): return PAL[mat][1][0]
def vcol(mat,n,r=.035):
    C=np.array([np.asarray(c[:3],float) for c in PAL[mat][1]]);k=kit.rng.integers(len(C),size=n);return C.mean(0)*(1+kit.rng.normal(size=(n,1))*r)
def smooth(y,ok,lam):
    """a smooth line through the good points; bridges the others"""
    ok=np.asarray(ok,float).copy();y=np.array(y,float);g=np.where(ok>.5)[0];n=len(y)
    if len(g):
        for a,b,q in((0,g[0],g[0]),(g[-1]+1,n,g[-1])):
            e=slice(a,b)
            if b>a and ok[e].max()<.01: y[e]=y[q];ok[e]=.3
    for a,b in zip(g[:-1],g[1:]): # a gap in the middle: a calm curve from one side to the other
        if b-a<3: continue
        L=b-a;ch=(y[b]-y[a])/L;k0=(y[a]-y[max(g[0],a-4)])/max(1,a-max(g[0],a-4));k1=(y[min(g[-1],b+4)]-y[b])/max(1,min(g[-1],b+4)-b);lim=abs(ch)*1.5+.10*np.ptp(y[g])/L
        k0,k1=np.clip([k0,k1],-lim*2,lim*2);t=np.arange(1,L)/L;y[a+1:b]=(2*t**3-3*t**2+1)*y[a]+(t**3-2*t**2+t)*L*k0+(-2*t**3+3*t**2)*y[b]+(t**3-t**2)*L*k1;ok[a+1:b]=.5
    D=np.diff(np.eye(n),2,axis=0);W=np.diag(np.asarray(ok,float)+1e-6);return np.linalg.solve(W+lam*D.T@D,W@np.where(np.asarray(ok)>0,y,0))
def grid_faces(n,m,closed=True,off=0): return [(off+i*m+j,off+i*m+(j+1)%m,off+(i+1)*m+(j+1)%m,off+(i+1)*m+j) for i in range(n-1) for j in range(m if closed else m-1)]
# ---------------------------------------------------------------- measuring in the pictures
def view(s,v):
    if s not in PIC: raise Need(f'there is no picture set "{s}". There are: {", ".join(PIC)}')
    if v not in PIC[s]: raise Need(f'the "{s}" pictures have no {v} view')
    return PIC[s][v]
def span(s,v,z,lim=None,mid=None):
    """left and right edge of the figure in one view at heights z; nan where there is nothing"""
    q=view(s,v);M=q['M'];h,w=M.shape;o=np.full((len(z),2),np.nan)
    for i,t in enumerate(z):
        r=(q['b1']-t)/(q['b1']-q['b0'])*h
        if not(0<=r<h): continue
        x=q['a0']+(np.where(M[int(r)])[0]+.5)/w*(q['a1']-q['a0'])
        if lim is not None: x=x[(x>=lim[0])&(x<=lim[1])]
        if len(x): o[i]=x.min(),x.max()
    return o
FIT={} # pieces the kit found in the dressed picture by their colour
def measured(d):
    """rings of a soft shape: height, left, right, front, back"""
    s=d['picture'];z0,z1=d['z'];f=view(s,'front');z0,z1=max(z0,f['b0']),min(z1,f['b1'])
    if z1-z0<.02: raise Need(f'z {d["z"]} is outside the "{s}" picture, which goes from {f["b0"]:.2f} to {f["b1"]:.2f}')
    n=90;t=(1-np.cos(np.linspace(0,math.pi,n)))/2;e=(z1-z0)*.0015;z=z0+e+(z1-z0-2*e)*t
    F=span(s,'front',z,d['x']);ss=s if 'side' in PIC[s] or s not in PIC else 'dressed';one=s not in('body','head','hair','dressed') and 'side' not in PIC[s];S=span(ss,'side',z,d['y']) if 'side' in PIC.get(ss,{}) and d['deep'] is None and not one else None # a piece with only a front picture is as deep as it is wide
    M=f['M'];W=np.array([np.ptp(np.where(r)[0]) if r.any() else 0 for r in M]);aw=W>.72*W.max();arm=None
    if W.max()>1.45*np.median(W[W>0]) and s in('body','coat') and aw.any(): # arms held out: the rows they fill say nothing about the body
        r=np.where(aw)[0];h=len(W);arm=(f['b1']-(r.max()+1)/h*(f['b1']-f['b0'])-.03,f['b1']-r.min()/h*(f['b1']-f['b0'])+.03)
    def line(q,skip,mid_=0.):
        ok=np.isfinite(q)
        for a,b in skip or []:
            w=(z>a-.03)&(z<b+.03);g=np.where(w&ok)[0]
            if len(g)>6 and (a,b)!=arm and s in('body','head'): # this edge may be calm there (the back of the head behind a nose): then it is measured after all
                v=q[g];sl=abs(v[3:]-v[:-3])/np.maximum(z[g][3:]-z[g][:-3],1e-6)
                if sl.max()<1.3: continue
            ok&=~w
        g=np.where(ok)[0]
        if len(g)>5:
            q=q.copy();md=np.nanmedian(q[ok]);ref=np.nanmean(q[ok])
            for a,b,e,i in((0,g[0],g[0],g[:14]),(g[-1]+1,n,g[-1],g[-14:])):
                if b>a: # go on in the same direction, but never wider than the last good place
                    k=np.polyfit(z[i],q[i],1)[0];v=q[e]+k*(z[a:b]-z[e]);lo,hi=sorted((q[e],q[e]+(mid_-q[e])*.6));q[a:b]=np.clip(v,lo,hi)
            w_=ok.astype(float);w_[:g[0]]=.02;w_[g[-1]+1:]=.02
        if ok.sum()<6: raise Need('hardly anything of the picture is left to measure. Check "z", "x" and the skip ranges against the grid picture')
        return smooth(np.nan_to_num(q),w_,2.+60*(1-d['detail']))
    sk=(d['skip_front'] or [])+([arm] if arm else [])
    mx=float(np.nanmedian(F.mean(1))) if np.isfinite(F).any() else 0.
    x0,x1=line(F[:,0],sk,mx),line(F[:,1],sk,mx)
    if d['even']: w=(x1-x0)/2;c_=0. if f['a0']<=0<=f['a1'] else (f['a0']+f['a1'])/2;x0,x1=c_-w,c_+w # a thing beside the body is even round its own middle
    if S is not None: my=float(np.nanmedian(S.mean(1))) if np.isfinite(S).any() else 0.;y0,y1=line(S[:,0],d['skip_side'],my),line(S[:,1],d['skip_side'],my)
    else: k=(d['deep'] or 1.)*(x1-x0)/2;y0,y1=d['y_mid']-k,d['y_mid']+k
    return np.c_[z,x0,x1,y0,y1]
def rings_(d):
    R=rings0(d)
    if d.get('flipped'): R=R.copy();R[:,[1,2]]=-R[:,[2,1]]
    return R
def rings(d):
    R=rings_(d)
    if d.get('ends','round')=='flat': return R
    H=R[-1,0]-R[0,0];top=(R[:,2]-R[:,1]).max()/2;R=R.copy()
    for e,s in((0,1),(-1,-1)):
        if d['ends'] in('flat top','flat bottom') and (d['ends']=='flat top')==(e==-1): continue
        w=min(R[e,2]-R[e,1],R[e,4]-R[e,3])/2
        if w<top*.12: continue
        h=min(w*d['roundness'],H*.35);q=np.clip(abs(R[:,0]-R[e,0])/h,0,1);k=np.sqrt(np.clip(1-(1-q)**2,.0004,1))
        for a,b in((1,2),(3,4)): c=(R[:,a]+R[:,b])/2;u=(R[:,b]-R[:,a])/2*k;R[:,a]=c-u;R[:,b]=c+u
    return R
def rings0(d):
    if d.get('rings'):
        q=np.array(d['rings'],float)
        if q.ndim!=2 or q.shape[1]!=5 or len(q)<2 or (np.diff(q[:,0])<=0).any(): raise Bad('"rings" must be a list of [height, left, right, front, back], going up')
        u=(1-np.cos(np.linspace(0,math.pi,90)))/2;R=np.stack([catmull(q,u)[:,i] for i in range(5)],1);return R
    if d.get('z') is None: raise Bad('needs "z": [bottom, top], so the kit can measure it in the picture (or "rings" by hand)')
    return measured(d)
def loft(R,m,sq=2.,grow=0.):
    """rings -> points, m around, starting at the front and going to the right"""
    a=np.arange(m)*2*math.pi/m;c,s=np.sin(a),-np.cos(a);p=2/sq;f=lambda v:np.sign(v)*np.abs(v)**p;cx,cy=(R[:,1]+R[:,2])/2,(R[:,3]+R[:,4])/2;rx,ry=np.maximum((R[:,2]-R[:,1])/2,.002)+grow,np.maximum((R[:,4]-R[:,3])/2,.002)+grow
    return np.stack([cx[:,None]+rx[:,None]*f(c),cy[:,None]+ry[:,None]*f(s),np.tile(R[:,[0]],(1,m))],-1)
class Shape:
    """a finished surface other parts can be fixed to"""
    def __init__(s,V,F): s.V=np.asarray(V,float);s.F=F;s.t=None
    @property
    def tree(s):
        if s.t is None: s.t=BVHTree.FromPolygons(s.V.tolist(),s.F)
        return s.t
def solid(P,V,F,mat,C=None):
    P.m(mat).add(V,F,vcol(mat,len(V)) if C is None else C);P.surf(V,F)
def tilted(V,d,mid=None):
    if d.get('tilt'):
        a=-math.radians(d['tilt']);o=V.reshape(-1,3).mean(0) if mid is None else np.array([0,*mid]);W=V-o;c,s=math.cos(a),math.sin(a);V=np.stack([W[...,0],W[...,1]*c+W[...,2]*s,-W[...,1]*s+W[...,2]*c],-1)+o
    if d.get('move'): V=V+np.array(d['move'],float)
    return V
def soft(P,d,on):
    if d['knit'] and d['knit']<16: raise Bad(f'"knit" {d["knit"]} gives giant stitches. Count the stitches you see from the front and double that, usually 20 to 40')
    R=rings(d);m=96
    if on and getattr(on[0],'shift',None) is not None and on[0].pic==d['picture']: R=R+on[0].shift
    elif d['picture'] in FIT and (not on or on[0].kind in('limb','soft')): # the kit knows its place from the dressed picture
        q=FIT[d['picture']]
        if 'y' in q: # round pieces: also how far back they sit and how they lean
            P.fit=q;R=R+np.array([0,0,0,1,1])*(q['y']-(R[:,3]+R[:,4]).mean()/2)
            if d.get('tilt') is None: d=dict(d,tilt=q.get('tilt'))
        P.shift=np.zeros(5);P.pic=d['picture']
        if on and on[0].kind=='limb':
            B=np.concatenate([b[0] for T in on for b in T.B]);k=abs(B[:,2]-R[-9,0])<.08;B=B[k] if k.sum()>5 else B;P.leg=np.array([(R[-9,1]+R[-9,2])/2-(B[:,0].min()+B[:,0].max())/2,(R[-9,3]+R[-9,4])/2-(B[:,1].min()+B[:,1].max())/2])+np.array((d.get('move') or [0,0,0])[:2],float)
    elif on: # it sits round another part: move it there, whatever the two pictures say
        B=np.concatenate([b[0] for T in on for b in T.B]);lo,hi=B[:,2].min(),B[:,2].max();e=0 if lo<R[0,0]+.02<hi else -1 if lo<R[-1,0]-.02<hi else None
        if e is None: raise Bad(f'does not touch "{on[0].name}", so it cannot sit on it. Check z')
        k=abs(B[:,2]-R[e,0])<.06;k=k if k.sum()>5 else abs(B[:,2]-R[e,0])<.15;f=R[min(max(e,-8),8)]if 0 else R[8 if e==0 else -9];dx=(B[k,0].min()+B[k,0].max())/2-(f[1]+f[2])/2;dy=(B[k,1].min()+B[k,1].max())/2-(f[3]+f[4])/2;P.shift=np.array([0,dx,dx,dy,dy]);P.pic=d['picture'];R=R+P.shift
    if d['scale']: # bigger or smaller round its own middle
        k=np.array(d['scale'] if isinstance(d['scale'],list) else [d['scale']]*3,float);c=[(R[:,0].min()+R[:,0].max())/2,(R[:,1].min()+R[:,2].max())/2,(R[:,3].min()+R[:,4].max())/2];R=np.c_[c[0]+(R[:,0]-c[0])*k[2],c[1]+(R[:,1:3]-c[1])*k[0],c[2]+(R[:,3:]-c[2])*k[1]]
    if d['brim'] and d['crown_tall']!=1: # and lower or higher
        zb=R[0,0]+d['brim']*.9;R=R.copy();R[:,0]=np.where(R[:,0]>zb,zb+(R[:,0]-zb)*d['crown_tall'],R[:,0])
    if d['brim'] and d['crown']!=1: # the part above the turned-up edge can be narrower than in its own picture
        q=np.clip((R[:,0]-R[0,0]-d['brim']*.85)/(d['brim']*.4),0,1);q=1+(d['crown']-1)*q*q*(3-2*q);cx,cy=(R[:,1]+R[:,2])/2,(R[:,3]+R[:,4])/2;R=np.c_[R[:,0],cx+(R[:,1]-cx)*q,cx+(R[:,2]-cx)*q,cy+(R[:,3]-cy)*q,cy+(R[:,4]-cy)*q]
    if d['knit']: d=dict(d,grow=d['grow']-2*math.pi*(R[:,2]-R[:,1]).max()/2/d['knit']*.28) # the stitches stand out by about this much
    G=tilted(loft(R,m,d['square'],d['grow']),d,(q['y'],q['z']) if (q:=getattr(P,'fit',None)) else None);n=len(G)
    if d['brim']:
        k=max(2,int(np.searchsorted((G[:,:,2].mean(1)-G[:,:,2].mean(1)[0]),d['brim'])));t=np.linspace(0,1,14);B_=np.stack([at(G,np.arange(m)/m,np.full(m,q*k/(n-1)))[0] for q in t]);N_=np.stack([at(G,np.arange(m)/m,np.full(m,q*k/(n-1)))[1] for q in t]);B_=B_+N_*(d['brim_thick']*(np.sin(math.pi*np.clip(t,.04,.96))**.45-1)+.006)[:,None,None]
        if d['knit']: knit(P,lambda u,v:at(B_,u,v),d['material'],round(d['knit']*(1.35 if d['rib'] else 1)),girth(B_),height(B_),rib=d['rib'],uneven=d['uneven'])
        else: solid(P,B_.reshape(-1,3),grid_faces(14,m),d['material'])
        I_=B_.mean(1,keepdims=True)*.04+B_*.96;P.m(d['material']).add(I_.reshape(-1,3),grid_faces(14,m),vcol(d['material'],14*m)*(.35 if d['rib'] else .6))
        c_=G.mean(1,keepdims=True);w=np.linalg.norm(G-c_,axis=-1,keepdims=True)+1e-9;f_=(np.clip((k+n*.09-np.arange(n))/(n*.09),0,1)**1.2)[:,None,None];G=G-(G-c_)/w*np.minimum(d['brim_thick']*.6*f_,w*.5)
    if d['knit']: knit(P,lambda u,v:at(G,u,v),d['material'],d['knit'],girth(G),height(G),d['stripes'],rib=d['rib'],uneven=d['uneven']);k_=.93 if d['rib'] else .97;G=G.mean(1,keepdims=True)*[1,1,0]*(1-k_)+G*[k_,k_,1]
    V=G.reshape(-1,3);F=grid_faces(n,m)+[tuple(range(m))[::-1],tuple(range((n-1)*m,n*m))];solid(P,V,F,d['material'],vcol(d['material'],len(V))*np.repeat(np.where(np.arange(n)>n*.93,.8,.35),m)[:,None] if d['rib'] and d['knit'] else None);P.G=G;P.mat=d['material']
def boot(P,d,on):
    """a boot or shoe: round toe, creases over the instep, a rolled edge at the top and a sole with lugs"""
    P.G=None;R_=rings(dict(d,detail=1.,ends='flat'));l_=R_[:,4]-R_[:,3];sq_=(2.1+(.5 if d['toe'] else 1.5)*np.clip((l_-l_[-1]*1.1)/max(1e-6,l_.max()-l_[-1]*1.1),0,1))[:,None] # the foot is fuller than the shaft
    if d['edge']: # the rolled edge is made below, the shaft itself is as wide as just under it
        d=dict(d)
    soft(P,dict(d,square=sq_,detail=1.,ends='flat',knit=0,rib=False,brim=0,crown=1.,crown_tall=1.,uneven=0.,stripes=None,brim_thick=.05,tilt=0),on);G=P.G;zz=G[:,:,2].mean(1);z0,z1=zz[0],zz[-1];m=G.shape[1]
    if d['edge']: k_=max(1,int(np.searchsorted(zz,z1-d['edge']*2.2)));G=G.copy();G[k_:,:,:2]=G[k_,:,:2]
    st=z0+d['sole'];P.M.clear();P.B=[]
    k=max(1,int(np.searchsorted(zz,st)));U=G[k-1:].copy();U[0,:,2]=st-.004
    if d['toe']: # the foot stays inside the round toe cap that is added below
        b=G[int(np.argmin(abs(zz-(z0+d['sole']*1.6))))];h_=z0+d['toe']*(z1-z0)-st;l_=np.ptp(b[:,1])*.35;y0_=b[:,1].min()
        for i in range(len(U)):
            if U[i,:,2].mean()>st+h_*1.15: continue
            f=y0_+l_*(.95+.5*max(0,(U[i,:,2].mean()-st)/h_-.6));a_=U[i,:,1].min();b_=U[i,:,1].max()
            if a_<f: U[i,:,1]=b_-(b_-U[i,:,1])*(b_-f)/(b_-a_)
    X_=[(U.reshape(-1,3),grid_faces(len(U),m)+[tuple(range(m))[::-1],tuple(range((len(U)-1)*m,len(U)*m))])]
    if d['toe']: # a big round toe cap, higher than the flat rings of the measuring can show
        b=G[int(np.argmin(abs(zz-(z0+d['sole']*1.6))))];lo_,hi_=b.min(0),b.max(0);h_=z0+d['toe']*(z1-z0)-st;l_=(hi_[1]-lo_[1])*.35;t_=np.linspace(.001,math.pi-.001,34);a_=np.arange(40)*math.pi/20;w_=(hi_[0]-lo_[0])/2*1.03;co=np.cos(t_);sq=lambda v:np.sign(v)*abs(v)**.85;q=np.stack([(lo_[0]+hi_[0])/2+w_*np.outer(np.sin(t_),sq(np.cos(a_))),lo_[1]+l_+l_*np.outer(np.sin(t_),sq(np.sin(a_))),np.maximum(st-.004,np.repeat((st+h_*.36+np.where(co>0,h_*.64,h_*1.1)*co)[:,None],40,1))],-1)[::-1];X_.append((q.reshape(-1,3),grid_faces(34,40)+[tuple(range(40))[::-1],tuple(range(33*40,34*40))]))
    V,F=fuse(X_,max(.006,(z1-z0)/75),16 if d['toe'] else 7)
    len_=np.ptp(G[:,:,1],axis=1);toe=np.where(len_>.5*(len_.max()+len_[-1]))[0];za=zz[toe[-1]] if len(toe) else z0+.4*(z1-z0) # top of the toe: the creases lie just above it
    if d['toe']: za=max(za,st+h_*1.10)
    c=G[int(np.argmin(abs(zz-(za+z1)/2)))].mean(0)
    if d['creases']:
        h=(z1-za)*.55;t=(V[:,2]-za+(.05 if d['toe'] else .25)*h)/h;fr=np.clip((c[1]+.02-V[:,1])/(.10*(z1-z0)+.05),0,1);w=np.clip(np.minimum(t,1-t)*4,0,1)*fr*((t>0)&(t<1));q=V-c;q[:,2]*=.4;q/=np.linalg.norm(q,axis=1)[:,None]+1e-9;V=V+q*(w*(np.abs(np.sin(math.pi*d['creases']*t+.4))**.7-.55)*d['crease_deep'])[:,None]
    solid(P,V,F,d['material']);top=G[-1];tc=top.mean(0)
    if d['edge']: C=top+(top-tc)*[1,1,0]/(np.linalg.norm((top-tc)[:,:2],axis=1)[:,None]+1e-9)*d['edge']*.12-[0,0,d['edge']*.55];T=ringtube(np.r_[C,C[:2]],np.full(m+2,d['edge']),14);solid(P,T.reshape(-1,3),grid_faces(m+2,14),d['material'])
    # the sole: a welt all round, and lugs under it, but not under the arch
    s=d['sole'];O=G[int(np.argmin(abs(zz-(z0+s*.75))))][:,:2];oc=O.mean(0);dr=(O-oc)/(np.linalg.norm(O-oc,axis=1)[:,None]+1e-9);O=O+dr*d['grow'];wt=s*.52;L=[]
    for a,q in((-.012,st-wt),(0,st-wt+.01),(0,st-.01),(-.012,st),(-.05,st+.002)): L.append(np.c_[O+dr*a,np.full(m,q)])
    W=np.array(L);solid(P,W.reshape(-1,3),grid_faces(len(W),m)+[tuple(range(m))[::-1],tuple(range((len(W)-1)*m,len(W)*m))],d['sole_material'])
    ln=np.linalg.norm(np.roll(O,-1,0)-O,axis=1);u=np.r_[0,np.cumsum(ln)];n=d['lugs'];y0,y1=O[:,1].min(),O[:,1].max();O2=np.r_[O,O[:1]]
    for i in range(n):
        a,b=(i+.11)/n*u[-1],(i+.89)/n*u[-1];t=np.linspace(a,b,6);e=np.stack([np.interp(t,u,O2[:,j]) for j in(0,1)],1);ym=(e[:,1].mean()-y0)/(y1-y0)
        if d['arch'] and d['arch'][0]<ym<d['arch'][1]: continue
        r=oc+(e-oc)*.42;bot=e-(e-oc)/(np.linalg.norm(e-oc,axis=1)[:,None]+1e-9)*.012;B=np.r_[np.c_[bot,np.full(6,z0)],np.c_[r[::-1],np.full(6,z0)],np.c_[e,np.full(6,st-wt+.004)],np.c_[r[::-1],np.full(6,st-wt+.004)]];solid(P,B,[(j,(j+1)%12,12+(j+1)%12,12+j) for j in range(12)]+[tuple(range(12))[::-1],tuple(range(12,24))],d['sole_material'])
    for a in(z0+.004,): I=oc+(O-oc)*.62;q=np.r_[np.c_[I,np.full(m,a+s*.2)],np.c_[I,np.full(m,st-wt+.004)]];solid(P,q,grid_faces(2,m)+[tuple(range(m))[::-1],tuple(range(m,2*m))],d['sole_material'])
    if d['turn']: # the toes point outward
        t=math.radians(d['turn'])*(-1 if d.get('flipped') else 1);co,si=math.cos(t),math.sin(t);ax=top.mean(0)
        def tr(V): V=np.asarray(V,float)-ax;return np.stack([V[...,0]*co-V[...,1]*si,V[...,0]*si+V[...,1]*co,V[...,2]],-1)+ax
        for q in P.M.values(): q.V=[tr(v) for v in q.V]
        P.B=[(tr(a_),b_) for a_,b_ in P.B];G=tr(G)
    P.G=G;P.mat=d['material']
def at(G,u,v):
    """point and outward direction of a ring surface; u around 0..1 (closed), v up 0..1"""
    n,m=G.shape[:2];u=np.asarray(u)%1*m;v=np.clip(np.asarray(v),0,1)*(n-1);i=np.minimum(v.astype(int),n-2);j=u.astype(int)%m;f,g=(v-i)[...,None],(u-u.astype(int))[...,None];k=(j+1)%m
    p=(G[i,j]*(1-g)+G[i,k]*g)*(1-f)+(G[i+1,j]*(1-g)+G[i+1,k]*g)*f;a=G[i,k]-G[i,j];b=G[i+1,j]-G[i,j];q=np.cross(a,b);return p,q/(np.linalg.norm(q,axis=-1,keepdims=True)+1e-12)
def girth(G): return float(np.linalg.norm(np.roll(G,-1,1)-G,axis=-1).sum(1).max())
def height(G): return float(np.linalg.norm(np.diff(G,axis=0),axis=-1).sum(0).mean())
_lobe=None
def lobe():
    """one half of a V stitch: a short piece of twisted yarn. Also how light each point is"""
    global _lobe
    if _lobe is None:
        n,m=15,16;t=np.linspace(0,math.pi,n);a=np.arange(m)*2*math.pi/m;y=-np.cos(t);gr=abs(np.cos((4*a[None]-y[:,None]*4.2)/2))**.8;R=(np.sin(t)**.62)[:,None]*(.80+.22*gr);V=np.stack([R*np.cos(a),np.repeat(y[:,None],m,1),R*np.sin(a)],-1).reshape(-1,3);_lobe=V,grid_faces(n,m),(.68+.38*gr).reshape(-1,1)
    return _lobe
def knit(P,f,mat,cols,L,H,stripes=None,along=False,open_=False,rib=False,uneven=.3):
    """rows of V-shaped stitches over a surface f(u,v) -> point, out. L around, H up. Where it gets narrow there are fewer stitches, not smaller ones"""
    cols=int(cols);w=L/cols;rows=max(1,int(round(H/(w*(.92 if rib else .80)))));V0,F0,sh_=lobe();U,VV=[],[]
    if H/rows<w*.3: rows=max(1,int(H/(w*.5)))
    ring=np.linspace(0,1,64,endpoint=False);pole=None
    for r in range(rows):
        q=f(ring,np.full(64,(r+.5)/rows))[0];Lr=np.linalg.norm(np.roll(q,-1,0)-q,axis=1).sum();k=1
        while Lr/(cols/k)<w*.52 and cols/k>8: k*=2
        c_=max(4,int(round(cols/k)))
        if Lr/c_<w*.30: pole=(r+.5)/rows if pole is None and r>rows*.6 else pole;continue
        for c in range(c_):
            for s in(-1,1): U.append((c+.5+s*(.16 if rib else .24))/c_);VV.append((r+.5,s,c/c_*cols,c_))
    U=np.array(U);Q=np.array(VV);v=Q[:,0]/rows;g=np.random.default_rng(5);nz=lambda a:g.normal(size=len(U))*a*uneven
    U=U+nz(.14)/Q[:,3];v=np.clip(v+nz(.18)/rows,0,1);e=.15/Q[:,3]
    p,n=f(U,v);du=f(U+e,v)[0]-f(U-e,v)[0];dv=f(U,np.minimum(v+.2/rows,1))[0]-f(U,np.maximum(v-.2/rows,0))[0];real=np.linalg.norm(du,axis=1)/.3
    X=du/(np.linalg.norm(du,axis=1)[:,None]+1e-9);Y=dv/(np.linalg.norm(dv,axis=1)[:,None]+1e-9);h=H/rows*(1+nz(.16))
    a=Q[:,1]*(.24 if rib else .42)+nz(.22);ax=Y*np.cos(a)[:,None]+X*np.sin(a)[:,None]+n*nz(.16)[:,None];sx=np.cross(ax,n);k=len(p);fat=real*(1+nz(.16));W=p[:,None]+V0[None,:,[0]]*sx[:,None]*(fat*(.21 if rib else .29))[:,None,None]+V0[None,:,[1]]*ax[:,None]*(h*.74)[:,None,None]+V0[None,:,[2]]*n[:,None]*(fat*(.40 if rib else .27))[:,None,None]
    if stripes:
        names=stripes['colours'];i=(Q[:,0]/rows*stripes['count']).astype(int)%len(names) if stripes.get('way','up')=='up' else (Q[:,2]/cols*stripes['count']).astype(int)%len(names)
    else: names=[mat];i=np.zeros(k,int)
    F=np.array(F0)
    def put(nm,W): C=np.repeat(vcol(nm,len(W),.05),len(V0),0)*np.tile(sh_,(len(W),1));P.m(nm).add(W.reshape(-1,3),[tuple(int(e) for e in g) for g in (F[None]+np.arange(len(W))[:,None,None]*len(V0)).reshape(-1,4)],C)
    for j,nm in enumerate(names):
        q=np.where(i==j)[0]
        if len(q): put(nm,W[q])
    if pole is not None: # the last stitches are drawn together in the middle
        q,o=f(ring,np.full(64,max(0,pole-.35/rows)));c,_=f(ring,np.full(64,1.));c=c.mean(0);o=norm(o.mean(0));b=[]
        for t in range(9): e=q[int(t*64/9)]-c;l=np.linalg.norm(e);e=e/(l+1e-9);b.append(c+e*l*.55+o*w*.10+V0[:,[1]]*e*(l*.62)+V0[:,[0]]*np.cross(e,o)*w*.27+V0[:,[2]]*o*w*.30)
        put(names[-1] if stripes else mat,np.array(b))
# ---------------------------------------------------------------- arms, legs, sleeves, hands
def path(Q,n): Q=np.asarray(Q,float);s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))];u=np.linspace(0,1,n*4);C=catmull(Q,u) if len(Q)>2 else Q[0]+(Q[-1]-Q[0])*u[:,None];s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))];t=np.linspace(0,s[-1],n);return np.stack([np.interp(t,s,C[:,i]) for i in range(3)],1)
def thick(s,C):
    """half thickness of a limb across its line in the front picture"""
    q=view(s,'front');M=q['M'];h,w=M.shape;T=np.gradient(C[:,[0,2]],axis=0);T/=np.linalg.norm(T,axis=1)[:,None]+1e-9;N=np.c_[-T[:,1],T[:,0]];k=np.arange(0,.6,.003);o=[]
    for p,n in zip(C[:,[0,2]],N):
        r=[]
        for g in(1,-1):
            Q=p+n*(g*k)[:,None];i=((Q[:,0]-q['a0'])/(q['a1']-q['a0'])*w).astype(int);j=((q['b1']-Q[:,1])/(q['b1']-q['b0'])*h).astype(int);ok=(i>=0)&(i<w)&(j>=0)&(j<h);ok[ok]=M[j[ok],i[ok]];r.append(k[np.argmin(ok)] if not ok.all() else k[-1])
        o.append(r)
    o=np.array(o)
    if (o.min(1)<.004).mean()>.3: raise Need('its line runs outside the figure in the picture. Put the points in the middle of the limb')
    return (o[:,0]+o[:,1])/2,(o[:,0]-o[:,1])/2,N
def ringtube(C,r,m,flat=1.):
    T=np.gradient(C,axis=0);T/=np.linalg.norm(T,axis=1)[:,None]+1e-12;U=np.zeros_like(T);u=np.array([0,-1.,0]) if abs(T[0,1])<.9 else np.array([1.,0,0])
    for i,t in enumerate(T): u=norm(u-t*(u@t));U[i]=u
    B=np.cross(T,U);a=np.arange(m)*2*math.pi/m;return C[:,None]+r[:,None,None]*(flat*np.cos(a)[None,:,None]*U[:,None]+np.sin(a)[None,:,None]*B[:,None])
def limb(P,d):
    n=60;C=path(d['points'],n)
    if d['r'] is None:
        r,off,N=thick(d['picture'],C);j=len(r);ok=np.ones(j,bool);md=np.median(r);ds=np.linalg.norm(C[1]-C[0]);jump=np.gradient(r)/ds*np.sign(np.arange(j)-j/2)>.45;bad=jump|(r>md*1.7);bad|=np.roll(bad,1)|np.roll(bad,-1)|np.roll(bad,2)|np.roll(bad,-2);mi=j//2+int(np.argmin(np.abs(r[j//2-8:j//2+8]-md)))-8;b=np.where(bad)[0];lo=b[b<mi].max()+1 if (b<mi).any() else 0;hi=b[b>mi].min() if (b>mi).any() else j;ok[:lo]=False;ok[hi:]=False;ok=ok if ok.sum()>8 else r<md*1.35;r=smooth(r,ok,30.);off=smooth(np.clip(off,-md*.4,md*.4),ok,60.);C=C+np.c_[N[:,0]*off,0*off,N[:,1]*off]
    else: q=d['r'] if isinstance(d['r'],list) else [d['r']]*2;r=np.interp(np.linspace(0,1,n),np.linspace(0,1,len(q)),q)
    r=np.maximum(r+d['grow'],.004)
    if not d['open']: # rounded ends
        k=8;t=np.linspace(0,math.pi/2,k);T0,T1=norm(C[0]-C[1]),norm(C[-1]-C[-2]);C=np.r_[[C[0]+T0*r[0]*.9*math.cos(q) for q in t[:-1]],C,[C[-1]+T1*r[-1]*.9*math.sin(q) for q in t[1:]]];r=np.r_[[max(.002,r[0]*math.sin(q)) for q in t[:-1]],r,[max(.002,r[-1]*math.cos(q)) for q in t[1:]]]
    m=36;G=ringtube(C,r,m,d['flat'])
    if d['open']: # a hollow end: turn the edge in
        e=[];t=.018
        for s_,sh in((.6,-.0),(1.,.03),(1.,.25)): c=C[-1]-norm(C[-1]-C[-2])*sh*r[-1]*2;e.append(c+(G[-1]-C[-1])*(1-s_*t/r[-1]))
        G=np.r_[G,np.array(e)]
    P.G=G;P.axis=C;P.over=.011 if d['cuff'] else .001;G_=crumple(finer(G,len(G)*2,72),d['creases'],d['crease_deep'],.5) if d['creases'] else G;V=G_.reshape(-1,3);n,m_=G_.shape[:2];solid(P,V,grid_faces(n,m_)+[tuple(range(m_))[::-1],tuple(range((n-1)*m_,n*m_))],d['material'])
    if d['cuff']: j=int(len(C)*(1-d['cuff']/max(.01,np.linalg.norm(C[-1]-C[0]))));j=min(max(1,j),len(C)-3);k_=np.linspace(0,1,len(C)-j);H=ringtube(C[j:],r[j:]+.004+.018*np.sin(math.pi*np.clip(k_,.03,.97))**.45,m,d['flat']);H=np.r_[[C[j]+(H[0]-C[j])*.93],H,[C[-1]+(H[-1]-C[-1])*.9]];solid(P,H.reshape(-1,3),grid_faces(len(H),m),d['material'])
def fuse(L,vox,it=6):
    """several closed shapes melted into one smooth one"""
    V=[];F=[];k=0
    for v,f in L: V.append(v);F+=[tuple(int(i)+k for i in q) for q in f];k+=len(v)
    me=bpy.data.meshes.new('f');me.from_pydata(np.concatenate(V).tolist(),[],F);ob=bpy.data.objects.new('f',me);bpy.context.scene.collection.objects.link(ob);a=ob.modifiers.new('r','REMESH');a.mode='VOXEL';a.voxel_size=vox;b=ob.modifiers.new('s','SMOOTH');b.factor=.5;b.iterations=it
    e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());q=e.to_mesh();v=np.array([c.co[:] for c in q.vertices]);f=[tuple(p.vertices) for p in q.polygons];e.to_mesh_clear();bpy.data.objects.remove(ob);bpy.data.meshes.remove(me);return v,f
def cap(a,b,r0,r1,m=14,flat=1.):
    a,b=np.array(a,float),np.array(b,float);k=6;t=np.linspace(0,math.pi/2,k);T=norm(b-a);C=np.r_[[a-T*r0*math.cos(q) for q in t],[b+T*r1*math.sin(q) for q in t]];r=np.r_[[max(.001,r0*math.sin(q)) for q in t],[max(.001,r1*math.cos(q)) for q in t]];G=ringtube(C,r,m,flat);n=len(G);return G.reshape(-1,3),grid_faces(n,m)+[tuple(range(m))[::-1],tuple(range((n-1)*m,n*m))]
def hand(P,d):
    """palm, fingers and a thumb, melted together, with a crease between the fingers"""
    a,b=np.array(d['at'],float),np.array(d['to'],float);T=norm(b-a);L=np.linalg.norm(b-a);w=d['wide'];n=d['fingers'];S=norm(np.array(dict(up=(0,0,1.),front=(0,-1.,0))[d['fan']])-T*T[dict(up=2,front=1)[d['fan']]]*(1 if d['fan']=='up' else -1));N=np.cross(T,S);N=N if (N[1]<0 or (abs(N[1])<.3 and N[2]<0)) else -N
    th=d['thumb'];tw=1 if th in('up','down') else 0;pit=w/(n+.15*tw);fr=pit*.50;pl=L*(1-d['finger_part']);sh=0.;pr=d['deep']/2 if d['deep'] else fr*1.15
    X=[cap(a+T*pr*.9+S*(w*.5-pr)*g*.62,a+T*(pl-pr*.25)+S*(w*.5-pr*.92)*g,pr*.96,pr) for g in np.linspace(-1,1,max(3,n))];X.append(cap(a-T*pr*.2,a+T*pl*.5,d['wrist'] or w*.30,w*.30))
    G_=np.linspace(-1,1,n) if n>1 else [0.]
    for g in G_:
        le=(L-pl)*(1-.12*abs(g))+pl*.10;p=a+T*pl*.90+S*(w*.5-fr)*g;sd=norm(T+S*g*d['splay']);bn=math.radians(150)*d['curl'];Q=[p];ph=bn*.12
        for i in range(4): Q.append(Q[-1]+(sd*math.cos(ph)+N*math.sin(ph))*le/4);ph+=bn/3.4
        X+=[cap(Q[i],Q[i+1],fr*(1.03-.02*i),fr*(1.01-.02*i)) for i in range(4)]
    if th!='none':
        w_=np.array(dict(up=(0,0,1.),down=(0,0,-1.),front=(0,-1.,0),back=(0,1.,0))[th]);v=max((S,-S,N,-N),key=lambda q:q@w_);side=abs(v@S)>.5;p=a+T*pl*.18+v*(w*.28 if side else pr*.5);m=a+T*pl*.72+v*(w*.5+fr*.45 if side else pr+fr*.6)+N*fr*d['curl'];q=m+T*pl*.52+v*fr*(.35-1.1*d['curl'])+N*fr*2.2*d['curl'];X+=[cap(p,m,fr*1.15,fr*1.08),cap(m,q,fr*1.08,fr*.98)]
    V,F=fuse(X,max(.0045,w/52),5);solid(P,V,F,d['material']);P.mid=a+T*pl*.75;P.pr=pr
# ---------------------------------------------------------------- the face
def perch(d,on,r,out):
    """[x, z] on a surface -> the middle of a ball of radius r of which the part `out` stands out"""
    a=d['at']
    if len(a)==3: return np.array(a,float)
    if not on: raise Bad('"at" has two numbers [x, z], so it also needs "on": the part it sits on')
    p,_=cast(on,'front',[a]);return p[0]+np.array([0,r*(1-2*out),0])
def blob(P,d,on):
    s=d['size'];s=np.array([s]*3 if not isinstance(s,list) else s,float)/2;n,m=40,56;t=np.linspace(.001,math.pi-.001,n);a=np.arange(m)*2*math.pi/m;G=np.stack([np.outer(np.sin(t),np.sin(a))*s[0],-np.outer(np.sin(t),np.cos(a))*s[1],-np.repeat(np.cos(t)[:,None],m,1)*s[2]],-1)+perch(d,on,s[1],d['out']);G=tilted(G,d);solid(P,G.reshape(-1,3),grid_faces(n,m)+[tuple(range(m))[::-1],tuple(range((n-1)*m,n*m))],d['material']);P.G=G;P.mat=d['material']
def eye(P,d,on):
    """a ball with a pupil, and a lid that closes over it"""
    r=d['r'];c=perch(d,on,r,d['out']);n,m=48,48;lk=norm([d['look'][0],-1.,d['look'][1]]);Q=np.linspace(.001,math.pi-.001,n);a=np.arange(m)*2*math.pi/m;X=norm(np.cross(lk,[0,0,1.]));Z=np.cross(X,lk);pu=math.asin(min(.95,d['pupil']/r));ir=math.asin(min(.97,d['iris']/r)) if d['iris'] else 0
    Q=np.sort(np.r_[Q,pu-.004,pu+.004,*( [ir-.004,ir+.004] if ir else [])]);n=len(Q);G=c+r*(np.cos(Q)[:,None,None]*lk+np.sin(Q)[:,None,None]*(np.cos(a)[None,:,None]*X+np.sin(a)[None,:,None]*Z));C=np.tile(c1(d['white'])[:3],(n*m,1)).astype(float);w=np.repeat(Q,m)
    if ir: C[w<ir]=c1(d['iris_material'])[:3]
    C[w<=pu]=lin('#0B0A0A');V=G.reshape(-1,3);F=[q[::-1] for q in grid_faces(n,m)]+[tuple(range(m)),tuple(range((n-1)*m,n*m))[::-1]];P.m('Eyeball').add(V,F,C);P.surf(V,F)
    for k,cover in((1,d['lid']),(-1,d['low_lid'])):
        if not cover: continue
        # a shell round the ball, from its edge in front over the top to the back
        g0=math.radians((.5-cover)*160);th=np.linspace(0,math.pi,30);ph=np.linspace(g0,math.radians(172),26);sh=np.stack([np.tile(-np.cos(th),(len(ph),1)),-np.sin(th)*np.cos(ph)[:,None],np.sin(th)*np.sin(ph)[:,None]*k],-1);k_=1+d['lid_thick'];i_,o_=sh*r*1.03,sh*r*k_;f_=lambda q:np.array([-np.cos(th),-np.sin(th)*math.cos(q),np.sin(th)*math.sin(q)*k]).T*r;e=[f_(g0-.25*(k_-1))*(1+.3*(k_-1)),f_(g0-.36*(k_-1))*(1+.6*(k_-1)),f_(g0-.25*(k_-1))*(1+.88*(k_-1))]
        G=np.concatenate([i_[::-1],e,o_]);t=math.radians(d['lid_tilt'])*(1 if c[0]>=0 else -1);cs,sn=math.cos(t),math.sin(t);G=np.stack([G[...,0]*cs-G[...,2]*sn,G[...,1],G[...,0]*sn+G[...,2]*cs],-1)+c;solid(P,G.reshape(-1,3),grid_faces(len(G),len(th),False),d['lid_material'])
def curve(L,x):
    if len(L)<3: return np.interp(x,L[:,0],L[:,1])
    c=catmull(np.c_[L,0*L[:,0]],np.linspace(0,1,80));return np.interp(x,c[:,0],c[:,1])
def mouth(P,d,on):
    """presses an opening into the surface it is on"""
    T=on[0];g=getattr(T,'G',None)
    if g is None: raise Bad('"on" must be a soft or blob part')
    k0=T.mat;z=[q[1] for q in d['line']];x=[q[0] for q in d['line']];lo,hi=min(z)-d['open']-.08,max(z)+.08;n,m=g.shape[:2];zz=g[:,0,2];v=np.interp(np.linspace(lo,hi,120),zz,np.arange(n)/(n-1));v=np.unique(np.r_[np.arange(n)/(n-1),v]);w=.30;u=np.unique(np.r_[np.arange(m)/m,np.linspace(-w,w,300)%1]);A=np.stack([at(g,u,np.full(len(u),t))[0] for t in v]);T.B0=list(T.B);T.M.clear();T.B=[];n,m=A.shape[:2];solid(T,A.reshape(-1,3),grid_faces(n,m)+[tuple(range(m))[::-1],tuple(range((n-1)*m,n*m))],k0)
    T.lips=getattr(T,'lips',[])+[(np.array(sorted(d['line']),float),d['open'])]
    L=np.array(sorted(d['line']),float);k=max(T.M,key=lambda q:T.M[q].k);M=T.M[k];V=np.concatenate(M.V);C=np.concatenate(M.C);x=V[:,0];zt=curve(L,x);u=np.clip((x-L[0,0])/(L[-1,0]-L[0,0]),0,1);op=d['open']*np.sin(math.pi*u)**.6;zb=zt-op;cy=T.B[0][0][:,1].mean();front=V[:,1]<cy;ins=front&(x>L[0,0])&(x<L[-1,0])&(V[:,2]<zt)&(V[:,2]>zb);h=np.maximum(op,1e-4);t=np.clip((V[:,2]-zb)/h,0,1);g=np.where(ins,np.minimum(1,np.minimum(t,1-t)*5)*np.minimum(1,np.minimum(u,1-u)*7),0)
    if ins.sum()<12: raise Bad('no part of the surface lies between this line and the opening. Check "line" and "open" against the grid')
    V[:,1]+=g*d['deep'];C[ins]=np.array(c1(d['material'])[:3])*(.8+.2*(1-g[ins]))[:,None]
    if d['lip']: # felt lips of the same colour as the mouth, as wide as this
        zc=(zt+zb)/2;ex=np.maximum(0,np.maximum(L[0,0]-x,x-L[-1,0]));far=np.hypot(np.maximum(0,abs(V[:,2]-zc)-h/2),ex);q=front&~ins&(far<d['lip']);C[q]=np.array(c1(d['material'])[:3])*np.clip(1.05-.25*(far[q]/d['lip'])**2,0,2)[:,None]
    lip=front&~ins&(x>L[0,0]-.01)&(x<L[-1,0]+.01)&(np.minimum(abs(V[:,2]-zt),abs(V[:,2]-zb))<.03);V[lip,1]-=.008;M.V=[V];M.C=[C];T.B=[(V,M.F)]
# ---------------------------------------------------------------- things fixed on a surface
DIR=dict(side=(-1.,0,0),front=(0,1.,0),back=(0,-1.,0),right=(-1.,0,0),left=(1.,0,0))
def cast(on,v,Q,plain=False):
    """points [across, up] seen from one side -> places on the surface and which way it faces"""
    D=Vector(DIR[v]);p=[];n=[];i=0 if v in('front','back') else 1;Ts=[BVHTree.FromPolygons(b[0].tolist(),b[1]) for T in on for b in (getattr(T,'B0',T.B) if plain else T.B)]
    for a,z in Q:
        o=[0,0,z];o[i]=a;o=Vector(o)-D*30;h=[t.ray_cast(o,D) for t in Ts];h=[q for q in h if q[0] is not None]
        if h: q=min(h,key=lambda q:q[3]);nn=q[1] if q[1].dot(D)<0 else -q[1];p.append(q[0][:]);n.append(nn[:])
        else:
            far=o+D*30;ys=[t_ for T in on for t_ in (T.B[0][0][:,1 if i==0 else 0].min()*.8+T.B[0][0][:,1 if i==0 else 0].max()*.2,T.B[0][0][:,1 if i==0 else 0].max()*.8+T.B[0][0][:,1 if i==0 else 0].min()*.2)];far[1 if i==0 else 0]=min(ys) if D[1 if i==0 else 0]>0 else max(ys);q=min((t.find_nearest(far) for t in Ts),key=lambda q:q[3])
            if q[3]>.12: raise Bad(f'the point [{a}, {z}] is not on "{on[0].name}" when seen from the {v}')
            nn=q[1] if q[1].dot(D)<=.2 else -q[1];p.append(q[0][:]);n.append(nn[:])
    return np.array(p),np.array(n)
def dashes(P,p,n,mat,L=.038,gap=.026,r=.0060,closed=False):
    if closed: p=np.r_[p,p[:1]];n=np.r_[n,n[:1]]
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];k=max(1,int(round(s[-1]/(L+gap))));f=lambda t,A:np.stack([np.interp(t,s,A[:,i]) for i in range(3)],1)
    for i in range(k):
        t=(i+np.linspace(.08,.08+L/(L+gap),6))/k*s[-1];q=f(t,p)+f(t,n)*(np.array([-.5,.45,.75,.75,.45,-.5])*r)[:,None];kit.tube(P.m(mat),q,[r*.75,r,r,r,r,r*.75],c1(mat),7)
def seam(P,d,on):
    if d['where']=='ring' and len(on)>1 and len({T.kind+str(T.name) for T in on})==1: # left and right are two things, each gets its own ring
        for T in on: seam(P,d,[T])
        return
    v=d['seen_from'];w=d['where'];B=on[0].B[0][0];lo,hi=B.min(0),B.max(0)
    for T in on[1:]:
        for b in T.B: lo=np.minimum(lo,b[0].min(0));hi=np.maximum(hi,b[0].max(0))
    if w=='end': # round a sleeve or trouser leg, `at` from its end
        for T in on:
            if getattr(T,'axis',None) is None: raise Bad('"where": "end" is for a limb: a sleeve or a trouser leg')
            A=T.axis;s_=np.linalg.norm(A-A[-1],axis=1);j=int(np.argmin(abs(s_-(.05 if d['at'] is None else d['at']))));q=T.G[j]-A[j];l_=np.linalg.norm(q,axis=1)[:,None];dashes(P,A[j]+q/l_*(l_+T.over),q/l_,d['material'],d['stitch'],d['stitch']*.65,d['size'],True)
        return
    if d['points']: Q=np.array(d['points'],float);u=np.linspace(0,1,80);Q=np.c_[Q,0*Q[:,0]];Q=(catmull(Q,u) if len(Q)>2 and d['curved'] else np.stack([np.interp(u,np.linspace(0,1,len(Q)),Q[:,i]) for i in range(3)],1))[:,:2]
    elif w=='middle': z=np.linspace(lo[2],hi[2],90)[2:-2];z=z[(z>=(d['z'] or [-9,9])[0])&(z<=(d['z'] or [-9,9])[1])];c=0. if v in('front','back') else (lo[1]+hi[1])/2;c=c if d['at'] is None else d['at'];Q=np.c_[0*z+c,z]
    elif w=='ring': # all the way round at one height
        z=d['at'];a=np.linspace(0,2*math.pi,120,endpoint=False);c=(lo+hi)/2;p=[];n=[];Ts=[BVHTree.FromPolygons(b[0].tolist(),b[1]) for T in on for b in T.B]
        for t in a:
            D=Vector((-math.sin(t),math.cos(t),0));o=Vector((c[0],c[1],z))-D*20;o[2]=z+(getattr(on[0],'hem',0) or 0)*math.sin(t)**2*max(0,1-(z-lo[2])/((hi[2]-lo[2])*.45))**1.5;h=[q for q in(k.ray_cast(o,D) for k in Ts) if q[0] is not None]
            if h: q=min(h,key=lambda q:q[3]);nn=q[1] if q[1].dot(D)<0 else -q[1];p.append(q[0][:]);n.append(nn[:])
        if len(p)<60: raise Bad(f'nothing of "{on[0].name}" is at height {z}. It goes from {lo[2]:.2f} to {hi[2]:.2f}')
        dashes(P,np.array(p),np.array(n),d['material'],d['stitch'],d['stitch']*.65,d['size'],True);return
    p,n=cast(on,v,Q);dashes(P,p,n,d['material'],d['stitch'],d['stitch']*.65,d['size'])
def inside(q,p):
    x,y=p[:,0],p[:,1];o=np.zeros(len(p),bool);n=len(q)
    for i in range(n): a,b=q[i],q[i-1];k=(a[1]>y)!=(b[1]>y);o^=k&(x<(b[0]-a[0])*(y-a[1])/((b[1]-a[1]) or 1e-9)+a[0])
    return o
def patch(P,d,on):
    """a flat piece of cloth or leather lying on a surface"""
    q=np.array(d['points'],float);k=d['round']
    if k: # cut the corners round
        o=[]
        for i in range(len(q)):
            a,b,c=q[i-1],q[i],q[(i+1)%len(q)];k_=k[i%len(k)] if isinstance(k,list) else k;e,f=min(k_,np.linalg.norm(a-b)*.45),min(k_,np.linalg.norm(c-b)*.45);s,t=b+norm(a-b)*e,b+norm(c-b)*f;o+=[(1-u)**2*s+2*u*(1-u)*b+u*u*t for u in np.linspace(0,1,6)]
        q=np.array(o)
    E=[];st=max(.012,np.ptp(q,0).max()/40)
    for a,b in zip(q,np.roll(q,-1,0)): m=max(1,int(np.linalg.norm(b-a)/st));E+=[a+(b-a)*i/m for i in range(m)]
    E=np.array(E);X,Z=np.meshgrid(np.arange(q[:,0].min(),q[:,0].max(),st),np.arange(q[:,1].min(),q[:,1].max(),st));I=np.c_[X.ravel(),Z.ravel()];I=I[inside(E,I)];dist=np.min(np.linalg.norm(I[:,None]-E[None],axis=2),1) if len(I) else np.zeros(0);I=I[dist>st*.5];dist=dist[dist>st*.5] if len(dist) else dist
    A=np.r_[E,I];r=delaunay_2d_cdt([Vector(a) for a in A],[],[list(range(len(E)))],1,1e-6);A=np.array([v[:] for v in r[0]]);tri=[tuple(t) for t in r[2]];p,n=cast(on,d['seen_from'],A);m=len(A);ds=np.min(np.linalg.norm(A[:,None]-E[None],axis=2),1);t=d['thick'];bl=np.clip(ds/max(t*1.2,.01),0,1);h=t*(.55+.45*np.sqrt(1-(1-bl)**2))+d['lift']
    top=p+n*h[:,None];bot=p-n*.02;V=np.r_[top,bot];ori=np.sign(np.cross(top[tri[0][1]]-top[tri[0][0]],top[tri[0][2]]-top[tri[0][0]])@n[tri[0][0]]) or 1;F=[t_ if ori>0 else t_[::-1] for t_ in tri];cnt={}
    for f in F:
        for a,b in zip(f,f[1:]+f[:1]): cnt[(a,b)]=1
    F+=[(b,a,a+m,b+m) for a,b in cnt if (b,a) not in cnt];solid(P,V,F,d['material'])
    if d['stitched']: c=E.mean(0);i=E+np.array([norm(c-e) for e in E])*d['stitch_in'];p,n=cast(on,d['seen_from'],i);dashes(P,p+n*(t*.95+d['lift']),n,d['stitched'],closed=True)
def button(P,d,on):
    p,n=cast(on,d['seen_from'],[d['at']]);p,n=p[0],norm(n[0]);f=kit.frame(p+n*d['lift'],norm(np.cross([0,0,1.],n)),(0,0,1.));r=d['size']/2;t=d['thick'];prof=[(.001,t*.55),(r*.62,t*.55),(r*.72,t*.85),(r*.86,t),(r*.97,t*.8),(r,t*.4),(r*.95,0),(.001,-.02)];m=48;a=np.arange(m)*2*math.pi/m
    G=np.array([[(q*math.cos(b),q*math.sin(b),z) for b in a] for q,z in prof]);V=f(G.reshape(-1,3));P.m(d['material']).add(V,[q for q in grid_faces(len(prof),m)],vcol(d['material'],len(V),.02));P.surf(V,grid_faces(len(prof),m))
    h=d['holes'];hr=r*.135
    for i in range(h): b=math.pi*(2*i/h+.25);q=f(np.array([[r*.30*math.cos(b),r*.30*math.sin(b),t*.57]]))[0];kit.tube(P.m('dark'),np.array([q-n*.004,q+n*.002]),hr,lin('#1A0F08'),12)
    if d['loop']: x=np.linspace(0,1,24);L=np.stack([r*.86+r*.44*np.sin(math.pi*x)**.7,(x-.5)*r*.26,0*x+t*.4],1);kit.tube(P.m(d['loop']),f(L),r*.055,c1(d['loop']),8)
    if d['loop'] and h==4: # and the thread that crosses from hole to hole
        for b in(.25,.75): q=np.linspace(-1,1,9);kit.tube(P.m(d['loop']),f(np.stack([q*r*.30*math.cos(math.pi*b),q*r*.30*math.sin(math.pi*b),t*.56+r*.05*(1-q**6)],1)),r*.042,c1(d['loop']),8)
# ---------------------------------------------------------------- clothes
def finer(G,n,m):
    k,j=G.shape[:2];u=np.linspace(0,k-1,n);i=np.minimum(u.astype(int),k-2);f=(u-i)[:,None,None];A=G[i]*(1-f)+G[i+1]*f;u=np.arange(m)*j/m;i=u.astype(int);f=(u-i)[None,:,None];return A[:,i]*(1-f)+A[:,(i+1)%j]*f
def crumple(G,k,deep,slant=.45):
    """soft creases, as in thick shiny cloth: short dents with a little ridge on both sides"""
    n,m=G.shape[:2];g=np.random.default_rng(11);P_=G.reshape(-1,3);v=np.linspace(0,1,n);_,N=at(G,np.tile(np.arange(m)/m,n),np.repeat(v,m));o=np.zeros(len(P_));size=min(np.ptp(P_,0).max(),1.2)
    for q in range(int(k)):
        i=int(g.integers(int(n*.06),max(int(n*.06)+1,int(n*.94))));c=G[i,int(g.integers(m))];j=np.argmin(((P_-c)**2).sum(1));nn=N[j];up=norm(np.array([0,0,1.])-nn*nn[2]) if abs(nn[2])<.95 else np.array([1.,0,0]);sd=np.cross(up,nn);a=g.normal()*slant;ax=sd*math.cos(a)+up*math.sin(a);ay=np.cross(nn,ax);l=size*g.uniform(.06,.17);w=l*g.uniform(.13,.22);D=P_-c;x=D@ax/l;y=(D@ay+l*.22*g.normal()*(x**2))/w;z=np.abs(D@nn)<l*1.2;o+=z*np.exp(-x**2*1.6)*(-(1-1.1*y*y)*np.exp(-y*y*.8))*deep*g.uniform(.5,1.2)
    return (P_+N*np.clip(o,-deep*1.5,deep)[:,None]).reshape(G.shape)
def garment(P,d,on):
    """a hollow piece of clothing round the body: coat, skirt, shirt, dress"""
    d=dict(d)
    if d['picture']=='dressed' and not d['skip_front'] and d.get('z'): # where do the arms join it? From there up the outline says nothing about the cloth
        q=view('dressed','front');M=q['M'];h,w=M.shape;z0,z1=d['z'];zz=np.arange(z0+.02,z0+.02+.55*(q['b1']-q['b0']),.0035*(q['b1']-q['b0']));c=int((0-q['a0'])/(q['a1']-q['a0'])*w);E=[];pit=None
        for t in zz:
            r=M[min(h-1,max(0,int((q['b1']-t)/(q['b1']-q['b0'])*h)))];a=b=c
            while a>0 and r[a-1]: a-=1
            while b<w-1 and r[b+1]: b+=1
            E.append((a,b))
            if len(E)>14 and (b-a)>1.07*min(y-x for x,y in E[8:]): pit=t;break # a coat gets narrower upwards. Where it grows, a sleeve has joined it
        if pit is not None and pit>z0+.2*(z1-z0):
            M2=np.zeros_like(M)
            for t in np.linspace(z0,pit,h):
                j=min(h-1,max(0,int((q['b1']-t)/(q['b1']-q['b0'])*h)));r=M[j];a=b=c
                if not r[c]: continue
                while a>0 and r[a-1]: a-=1
                while b<w-1 and r[b+1]: b+=1
                M2[j,a:b+1]=True # only what hangs together with the middle, not the arms beside it
            PIC['_cloth']=dict(PIC['dressed'],front=dict(q,M=M2));d['picture']='_cloth';pit-=.04;d['skip_front']=[[pit,z1]];d['skip_side']=d['skip_side'] or [[pit,z1]];u=(q['a1']-q['a0'])/w;e=[(q['a0']+a*u,q['a0']+b*u) for a,b in E[:-2]];d['x']=d['x'] or [min(a for a,_ in e)-.01,max(b for _,b in e)+.02]
        if d['top'] is None and pit is not None and 'body' in PIC:
            H_=PIC['body']['front']['b1']-PIC['body']['front']['b0'];t=np.linspace(pit-.02,pit+.4*H_,60);w_=np.ptp(span('body','front',t),axis=1);t=np.linspace(t[int(np.nanargmax(w_))],t[int(np.nanargmax(w_))]+.2*H_,40);w_=np.ptp(span('body','front',t),axis=1);k_=int(np.nanargmin(w_));zn=float(t[k_])
            if 0<k_<39 and z1>zn+.05: raise Bad(f'goes up to z {z1}, but the neck is at z {zn:.2f}. A coat or shirt ends at the neck. What stands higher in the picture is the hood or collar, a part of its own. Write "z": [{z0}, {zn:.2f}]')
            t=np.linspace(z1-.1,z1+.25,30);g=lambda v:float(np.nanmin(np.ptp(span('body',v,t),axis=1)));d['top']=[1.4*g('front'),1.4*g('side')]
    R=rings_(d);k=int(np.argmax((R[:,2]-R[:,1])*(R[:,0]<R[0,0]+.12*(R[-1,0]-R[0,0]))));R[:k,1:]=R[k,1:] # the hem looks curved from above, but it is as wide as just over it
    if d['top']:
        a,b=d['top'];c=R[:,1:].copy();cx,cy=(c[:,0]+c[:,1])/2,(c[:,2]+c[:,3])/2;z=R[:,0]
        for i,(lo,hi,mid,half,sk) in enumerate(((1,2,cx,a/2,d['skip_front']),(3,4,cy,b/2,d['skip_side']))):
            s0=min([q[0] for q in sk or [] if q[1]>=z[-1]-.03] or [z[-1]-.35*(z[-1]-z[0])]);u=np.clip((z-s0)/(z[-1]-s0),0,1);k=int(np.argmin(abs(z-s0)));w0=(R[k,hi]-R[k,lo])/2;w=np.where(u>0,half+(w0-half)*np.sqrt(np.clip(1-u**d['shoulder'],0,1)),(R[:,hi]-R[:,lo])/2);kk=(z<s0-.01)&(z>s0-.4*(s0-z[0]));tp=min(0.,np.polyfit(z[kk],(R[kk,hi]-R[kk,lo])/2,1)[0]) if kk.sum()>4 else 0.;w=np.where(u>0,np.minimum(w,np.maximum(half,w0+tp*(z-s0))),w);R[:,lo],R[:,hi]=mid-w,mid+w
    m=120;G=tilted(loft(R,m,d['square'],d['grow']),d)
    if d['folds']: # soft folds, deeper near the hem
        a=np.arange(m)*2*math.pi/m;t=1-np.linspace(0,1,len(G));w=(np.sin(a*d['folds']+.6)+.5*np.sin(a*(d['folds']*2-1)+2.))*.5;c=G.mean(1,keepdims=True);v=(G-c)*[1,1,0];v/=np.linalg.norm(v,axis=-1,keepdims=True)+1e-9;G=G+v*(w[None]*(t**1.5)[:,None]*d['fold_deep'])[...,None]
    if d['hem_curve']: # the hem hangs lower in the middle and rises to the sides, and turns in a little
        z=G[...,2];zz=z.mean(1);H_=zz[-1]-zz[0];t=np.clip(1-(z-zz[0])/(H_*.45),0,1)**1.5;a=np.arange(m)*2*math.pi/m;c=G.mean(1,keepdims=True);G=G.copy();G[...,2]+=t*d['hem_curve']*np.sin(a)[None]**2;q=np.clip(1-(z-zz[0])/(H_*.10),0,1)**2*.035;G[...,:2]=c[...,:2]+(G[...,:2]-c[...,:2])*(1-q)[...,None]
    on=[q for q in on or [] if q.name not in P.hides] # what it hides cannot poke through
    if on: # never let the body poke through
        T=[BVHTree.FromPolygons(b[0].tolist(),b[1]) for q in on for b in q.B];c=G.mean(1);g=d['gap']
        for i in range(len(G)):
            for j in range(m):
                v=G[i,j]-c[i];r=np.linalg.norm(v)
                if r<1e-6: continue
                v/=r
                for t in T:
                    h=t.ray_cast(Vector(c[i]+v*4),Vector(-v))
                    if h[0] is not None and h[3]<4 and 4-h[3]+g>r and 4-h[3]<r+.25: r=4-h[3]+g
                G[i,j]=c[i]+v*r
        G=(G+np.roll(G,1,1)+np.roll(G,-1,1))/3
    if d['creases']: G=crumple(finer(G,150,240),d['creases'],d['crease_deep']);m=240
    P.hem=d['hem_curve']
    n=len(G);c=G.mean(1,keepdims=True);t=d['thick'];v=(G-c)*[1,1,0];v/=np.linalg.norm(v,axis=-1,keepdims=True)+1e-9;I=G-v*t;S=[I[::-1],[ (G[0]+I[0])/2-[0,0,t*.45]],G,[(G[-1]+I[-1])/2+[0,0,t*.45]],I[-1:]];K=np.concatenate([np.asarray(s) for s in S])
    solid(P,K.reshape(-1,3),grid_faces(len(K),m),d['material']);P.G=G;P.B=[(G.reshape(-1,3),grid_faces(n,m))]
def bag(P,d):
    """an open bag: a rim that goes round, and a bottom. Hoods, pouches, sacks"""
    R=np.array(d['rim'],float);m=96;C=np.r_[R,R[:1]];u=np.linspace(0,1,m*3);k=len(R);w=np.arange(-1,k+2);Q=np.array([R[i%k] for i in w]);t=u*k;i=np.minimum(t.astype(int),k-1);f=(t-i)[:,None];g=lambda a:Q[i+a];L=.5*((2*g(1))+(g(2)-g(0))*f+(2*g(0)-5*g(1)+4*g(2)-g(3))*f**2+(3*g(1)-g(0)-3*g(2)+g(3))*f**3);s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(L,axis=0),axis=1))];q=np.linspace(0,s[-1],m,endpoint=False);L=np.stack([np.interp(q,s,L[:,j]) for j in range(3)],1)
    b=np.array(d['bottom'],float);c=L.mean(0);n=26;t=np.linspace(0,1,n);full=d['full'];ex=1/max(.2,full)/2;G=np.array([c+(b-c)*q+(L-c)*max(0,1-q**2.2)**ex for q in t[::-1]*.0+np.sin(t[::1]*math.pi/2*.985)])
    if d['puff']: v=L-c;v/=np.linalg.norm(v,axis=1)[:,None];G+=np.sin(math.pi*np.minimum(1,t*1.15))[:,None,None]*v[None]*d['puff']
    ce=(c+b)/2;out=G-ce;out/=np.linalg.norm(out,axis=-1,keepdims=True)+1e-9;I=G-out*d['thick'];K=np.concatenate([G[::-1],[(G[0]+I[0])/2+(c-b)/(np.linalg.norm(c-b)+1e-9)*d['thick']*.4],I]);V=K.reshape(-1,3);F=grid_faces(len(K),m)+[tuple(range(m))[::-1],tuple(range((len(K)-1)*m,len(K)*m))];solid(P,V,F,d['material']);P.B=[(G.reshape(-1,3),grid_faces(n,m))]
    if d['stitched']: e=np.array([(G[1]*.0+G[0]*.55+G[2]*.45)])[0];dashes(P,e+out[1]*.004,out[1],d['stitched'],closed=True)
def band(P,d,on):
    """a strip: scarf, belt, ribbon, strap. Either wrapped round something at a height, or along points"""
    n=160
    if d['thick']>.5*d['wide']: raise Bad(f'"thick" {d["thick"]} makes a tube like a lifebuoy. Cloth is flat: at most half of "wide", here {.4*d["wide"]:.2f}')
    if d['around'] is not None:
        z=d['around'];B=np.concatenate([b[0] for T in on for b in T.B]) if on else None
        if B is None: raise Bad('"around" also needs "on": the parts it goes round')
        k=abs(B[:,2]-z)<max(.03,d['wide']*.5)
        if k.sum()<10: raise Bad(f'nothing is at height {z}')
        c=B[k].mean(0);a=np.linspace(0,2*math.pi,n,endpoint=False);r=[];Ts=[BVHTree.FromPolygons(b[0].tolist(),b[1]) for T in on for b in T.B]
        for t in a:
            D=Vector((-math.sin(t),math.cos(t),0));e=0
            for zz in np.linspace(z-d['wide']*.3,z+d['wide']*.3,3):
                o=Vector((c[0],c[1],zz))-D*10
                for q in Ts:
                    h=q.ray_cast(o,D)
                    if h[0] is not None and h[3]<10: e=max(e,10-h[3])
            r.append(e)
        r=np.array(r);r=np.where(r>0,r,np.median(r));K=np.exp(-.5*(np.arange(-12,13)/6)**2);K/=K.sum();r=np.maximum(np.convolve(np.r_[r[-12:],r,r[:12]],K,'valid'),0)+d['thick']*.5+d['gap'];C=np.c_[c[0]+r*np.sin(a),c[1]-r*np.cos(a),z-d['droop']*np.cos(a)];closed=True;O=np.c_[np.sin(a),-np.cos(a),0*a]
    else:
        if not d['points']: raise Bad('needs "around" (a height) or "points"')
        closed=False;C=path(d['points'],n)
        if on and d['seen_from']:
            i=0 if d['seen_from'] in('front','back') else 1;p,nn=cast(on,d['seen_from'],np.c_[C[:,i],C[:,2]]);K=np.ones(15)/15;sm=lambda A:np.stack([np.convolve(np.pad(A[:,j],7,'edge'),K,'valid') for j in range(3)],1);O=sm(nn);O/=np.linalg.norm(O,axis=1)[:,None];O=O*(1-d['flat'])-d['flat']*np.array(DIR[d['seen_from']]);O/=np.linalg.norm(O,axis=1)[:,None];C=sm(p)+O*(d['thick']*.5+d['gap']+.012)
        else: O=np.tile(np.array([0,-1.,0]),(n,1)) if abs(np.ptp(C[:,1]))<np.ptp(C[:,0])+np.ptp(C[:,2]) else np.tile(np.array([0,0,1.]),(n,1))
    T=np.roll(C,-1,0)-np.roll(C,1,0) if closed else np.gradient(C,axis=0);T/=np.linalg.norm(T,axis=1)[:,None]+1e-9;S=np.cross(O,T);S/=np.linalg.norm(S,axis=1)[:,None]+1e-9;O=np.cross(T,S);m=32;a=np.linspace(0,2*math.pi,721);fx=np.sign(np.cos(a))*abs(np.cos(a))**.55;fy=np.sign(np.sin(a))*abs(np.sin(a))**.8;l_=np.r_[0,np.cumsum(np.hypot(np.diff(fx)*d['wide'],np.diff(fy)*d['thick']))];q_=np.arange(m)/m*l_[-1];fx,fy=np.interp(q_,l_,fx),np.interp(q_,l_,fy)
    inn=.80 if d['knit'] else 1.;mk=lambda k:C[:,None]+S[:,None]*(fx*d['wide']/2*(1 if k==1 else .95))[None,:,None]+O[:,None]*(fy*d['thick']/2*k)[None,:,None];G=mk(inn);G=np.r_[G,G[:1]] if closed else G;F=grid_faces(len(G),m)
    if not closed: F+=[tuple(range(m))[::-1],tuple(range((len(G)-1)*m,len(G)*m))]
    H=mk(1.);H=np.r_[H,H[:1]] if closed else H;L=float(np.linalg.norm(np.diff(C,axis=0),axis=1).sum());st=d['stripes'];V=G.reshape(-1,3)
    if st: i=(np.linspace(0,.9999,len(G))*st['count']).astype(int)%len(st['colours']);cs=np.array([c1(q)[:3] for q in st['colours']]);solid(P,V,F,st['colours'][0],np.repeat(cs[i],m,0))
    else: solid(P,V,F,d['material'])
    if d['knit']: knit(P,lambda u,v:at(H,u,v),d['material'],d['knit']*2,girth(H),L,st)
    if d['fringe'] and not closed:
        e=C[-1];t=T[-1];k=d['fringe_count'];names=st['colours'] if st else [d['material']]
        for j in range(k): x=((j+.5)/k-.5)*d['wide']*.95;q=np.linspace(0,1,14)[:,None];ln=d['fringe']*(1+kit.rng.normal()*.05);p=e+S[-1]*x*(1+.18*q)+t*ln*q-t*.02+O[-1]*.01*np.sin(q*3+j);rope(P,p+O[-1]*(d['thick']*.2+.012*q),d['wide']/k*.76,names[j%len(names)])
# ---------------------------------------------------------------- yarn hair
def rope(P,p,r,mat,ply=3,turn=None,shade=1.):
    """a thick twisted thread with a round end"""
    p=np.asarray(p,float);L=np.linalg.norm(np.diff(p,axis=0),axis=1).sum();n=max(12,int(L/(r*.26)));p=path(p,n) if len(p)>1 else p;m=24;k=np.linspace(0,L,n);T=np.gradient(p,axis=0);T/=np.linalg.norm(T,axis=1)[:,None]+1e-9;u=norm(np.cross(T[0],[.3,.5,.8]));U=[]
    for t in T: u=norm(u-t*(u@t));U.append(u)
    U=np.array(U);B=np.cross(T,U);tw=k/(r*(turn or 4.2))*2*math.pi*ply/2+kit.rng.uniform(0,6);a=np.arange(m)*2*math.pi/m;x=(ply*a[None]-tw[:,None])/2;gr=abs(np.cos(x))**.8;fil=np.sin(a[None]*8+tw[:,None]*1.1+1.5*np.sin(k/r*.7)[:,None])*np.clip(gr*1.6-.5,0,1) # plies, and the fine threads in them
    R=r*(.76+.27*gr+.028*fil);e=np.sqrt(np.clip(1-(1-np.clip((L-k)/(r*1.05),0,1))**2,.02,1))*np.sqrt(np.clip(1-(1-np.clip(k/(r*.8),0,1))**2,.01,1));R=R*e[:,None];V=p[:,None]+R[...,None]*(np.cos(a)[None,:,None]*U[:,None]+np.sin(a)[None,:,None]*B[:,None]);c=np.array(PAL[mat][1][kit.rng.integers(len(PAL[mat][1]))][:3],float)*(1+kit.rng.normal()*.05)*shade
    C=c*(.76+.27*gr+.085*fil)[...,None];P.m(mat).add(V.reshape(-1,3),grid_faces(n,m)+[tuple(range(m))[::-1],tuple(range((n-1)*m,n*m))],C.reshape(-1,3))
def seenhair(s,p,n):
    """does the hair picture show hair at this place of the surface? looks in the view that faces it"""
    q=PIC[s];v='front' if -n[1]>=max(abs(n[0]),0) else 'back' if n[1]>abs(n[0]) and 'back' in q else 'side'
    if v not in q: v='front'
    def look(v):
        g=q[v];M=g['M'];a=p[1] if v=='side' else p[0];i=int((a-g['a0'])/(g['a1']-g['a0'])*M.shape[1]);j=int((g['b1']-p[2])/(g['b1']-g['b0'])*M.shape[0]);return 0<=i<M.shape[1] and 0<=j<M.shape[0] and bool(M[j,i])
    return look(v)
def yarn(P,d,on):
    """threads lying in rows over the head, wherever the hair picture shows hair"""
    s=d['picture'];r=d['size']/2;L=d['long'];T=on[0];G=T.G if hasattr(T,'G') else None
    if G is None: raise Bad('"on" must be a soft or blob part, for example the head')
    if s not in PIC: raise Need(f'there is no picture set "{s}"')
    z0,z1=G[...,2].min(),G[...,2].max();gs=PIC[s]['front'];top=min(z1,gs['b1'] if d['z'] is None else d['z'][1]);bot=gs['b0'] if d['z'] is None else d['z'][0];rows=np.arange(top-r,max(bot,z0)+L*.25,-d['row']);bh=np.array(sorted(d['behind'],key=lambda q:q[1]),float) if d['behind'] else None;hw=np.ptp(G[...,0])/2;lean=math.tan(math.radians(min(80,d['sweep'])));b0=getattr(T,'B0',T.B)[0];B=BVHTree.FromPolygons(b0[0].tolist(),b0[1]);cx=G.reshape(-1,3).mean(0);cnt=0;ex=d['not_at'] or [];lips=getattr(T,'lips',[])
    def shut(p,ll): # would this thread hang over the mouth?
        for M_,o in lips:
            a,b=M_[0,0],M_[-1,0]
            if p[1]<cx[1] and a<p[0]<b: t=(p[0]-a)/(b-a);zt=float(curve(M_,p[0]));zb=zt-o*math.sin(math.pi*t)**.6;return p[2]>zb-r*.6 and p[2]-ll<zt
        return False
    S_=[]
    for i,z in enumerate(rows):
        g=G[int(np.argmin(abs(G[:,0,2]-z)))];ln=np.linalg.norm(np.roll(g,-1,0)-g,axis=1).sum();k=max(6,int(ln/(d['size']*d['spread'])));m=len(g)
        for j in range(k): f=((j+.5*(i%2)+kit.rng.normal()*(.12+.2*d['loose']))/k)%1*m;a=int(f);S_.append((i,z,g[a]*(1-f+a)+g[(a+1)%m]*(f-a),False))
    for M_,o in lips if d['beard'] else []: # a beard begins right under the lower lip
        a,b=M_[0,0],M_[-1,0]
        for row in range(3):
            k=max(3,int((b-a)*1.1/(d['size']*d['spread'])))
            for j in range(k):
                x=a-(b-a)*.05+(b-a)*1.1*(j+.5+.5*(row%2))/k;t=min(1,max(0,(x-a)/(b-a)));z=float(curve(M_,min(max(x,a),b)))-o*math.sin(math.pi*t)**.6-r*1.1-row*d['row']*.8
                if z<z0+.02: continue
                try: p_,_=cast(on,'front',[[x,z]],True)
                except Bad: continue
                S_.append((row,z,p_[0],True))
    for i,z,p,free in S_:
        lift=r*(.6+1.1*(i%2)*.5)+(d['puff']*.45 if free else 0)
        for _ in (0,):
            h=B.find_nearest(Vector(p));n=np.array(h[1][:]);n=n if n@(p-cx)>0 else -n
            if bh is not None and p[1]<np.interp(p[2],bh[:,1],bh[:,0]): continue
            if not free and ((bh is None and not seenhair(s,p,n)) or any(e[0]<p[0]<e[1] and e[2]<p[2]<e[3] and p[1]<cx[1] for e in ex) or shut(p,L)): continue
            pu=d['puff']*(1+kit.rng.normal()*.35*d['loose'])+d['flare']*L*abs(n[0]);q=[p+n*lift];ll=L*(.95+kit.rng.normal()*.07) if free else min(L*(1+kit.rng.normal()*(.10+.10*d['loose'])),max(L*.35,(z-bot)*1.12));st=10;sw=kit.rng.normal()*(.35+.7*d['loose']);aw=lambda n_,q_:lean*np.array([q_[0]/hw*.45*max(0,n_[1]),1-max(0,n_[1]),0]);dr=np.array([sw*.25,0,-1.])+aw(n,p)
            for e in range(st):
                x=q[-1]+norm(dr-n*(dr@n)*(.9 if e<st*.7 else .5))*ll/st;h=B.find_nearest(Vector(x));b=np.array(h[0][:]);n2=np.array(h[1][:]);n2=n2 if n2@(b-cx)>0 else -n2;out=lift+(pu*((e+1)/st)**1.2);dd=(x-b)@n2
                if x[2]>z0: x=x+n2*(out-dd)
                elif free: x=x+np.array([0,-.10*ll/st*2,0]) # a beard falls over the scarf, not behind it
                n=n2;q.append(x);dr=np.array([sw*.25*math.cos(e*.7),0,-1.])+aw(n,x)
            rope(P,np.array(q),r*(1+kit.rng.normal()*.05),d['material'],shade=1-.10*((i+1)%2)*.6);cnt+=1
    if cnt<4: raise Bad(f'only {cnt} threads found a place. Check that the "{s}" picture shows hair on this part')
    P.count=cnt
def beard(P,d,on):
    """a full beard: rows of thick threads that hang from the lip and the cheeks, each row over the one below"""
    T=on[0];r=d['size']/2;b=getattr(T,'B0',T.B)[0];tr=BVHTree.FromPolygons(b[0].tolist(),b[1]);lo,hi=b[0].min(0),b[0].max(0);c=(lo+hi)/2;th=math.radians(d['round']);n=d['rows'];lips=getattr(T,'lips',[])
    if not 20<=d['round']<=180: raise Bad('"round" is how far the beard goes round the head on each side, in degrees: 90 to the ears, 180 all the way')
    if min(d['edge'])<=min(d['tips']): raise Bad('"edge" (where the threads start) must be higher than "tips" (where they end)')
    def R(f,z):
        D=Vector((-math.sin(f),math.cos(f),0));h=tr.ray_cast(Vector((c[0],c[1],z))-D*5,D);return 5-h[3] if h[0] is not None and h[3]<5 else 0.
    ev=lambda L,f:float(curve(np.c_[np.linspace(0,1,len(L)),L],min(1.,abs(f)/th))) if len(L)>1 else L[0]
    pf=d['puff'] if isinstance(d['puff'],list) else [d['puff']];mid=max(R(0,ev(d['edge'],0)),R(th*.5,ev(d['edge'],th*.5)))+max(pf);cnt=0
    if d['long']: # many short threads, like tiles on a roof: the top of each is under the row above it
        n=max(n,2)
        for j in range(n):
            k=max(5,int(round(2*th*mid/(d['size']*d['spread']))))
            for i in range(k):
                f=-th+2*th*(i+.5+.5*(j%2)-.25+kit.rng.normal()*.22*d['loose'])/k;e,t=ev(d['edge'],f),ev(d['tips'],f);l=min(d['long'],(e-t)*.9);z0=t+l+(e-t-l)*j/(n-1)+l*kit.rng.normal()*.10*d['loose']*(j<n-1);l*=1+kit.rng.normal()*.16*d['loose'];hull=0.;zp=e;q=[]
                for z in np.linspace(e,z0,12): hull=max(R(f,z),hull-(zp-z)*d['tuck']);zp=z
                an=math.copysign(math.radians(d['sweep'])*min(1,abs(f)/(th*.5)),f)+kit.rng.normal()*.20*d['loose'];cu=kit.rng.normal()*.35*d['loose'];up_=kit.rng.uniform(.6,1.5);g=f;z=z0;m=11
                for x in np.linspace(0,1,m):
                    a=an+cu*(x-.3)
                    if x: g+=math.sin(a)*l/(m-1)/mid;z-=math.cos(a)*l/(m-1)
                    hull=max(R(g,z),hull-max(0,zp-z)*d['tuck']);zp=z;s=np.clip((e-z)/(e-t),0,1.1);o=ev(pf,g)*max(0,math.sin(math.pi*(.12+.80*s)))**.8+r*(.3+1.5*x*up_)+d['flare']*l*x**1.5*min(1,abs(g)/(th*.6))**2
                    w=hull+o;q.append([c[0]+w*math.sin(g),c[1]-w*math.cos(g),z])
                rope(P,np.array(q),r*(1+kit.rng.normal()*.10*d['loose']),d['material'],shade=.97+.05*j/(n-1));cnt+=1
        P.count=cnt;return
    for j in range(n): # 0 is the lowest row, right against the head
        k=max(5,int(round(2*th*mid/(d['size']*d['spread']))))
        for i in range(k):
            f=-th+2*th*(i+.5+.5*(j%2)-.25+kit.rng.normal()*.08)/k;e,t=ev(d['edge'],f),ev(d['tips'],f);H=e-t;up=n-1-j;z0=e-H*.20*up-(r*.5 if j==n-1 else 0);z1=t+H*d['step']*j+H*kit.rng.normal()*.09*d['loose'];m=16;q=[];hull=0.;zp=z0;wg=kit.rng.normal()*d['loose'];ph=kit.rng.uniform(0,6);f0=f
            for x in np.linspace(0,1,m):
                z=z0+(z1-z0)*x;g=f0+math.copysign(math.radians(d['sweep'])*x*min(1,abs(f0)/(th*.6)),f0)+wg*r/mid*(math.sin(ph+x*4.5)*x*.6+x*x*1.4);hull=max(R(g,z),hull-(zp-z)*d['tuck']);zp=z
                o=r*(.35+1.25*j*min(1,x*3+.3))+ev(pf,g)*math.sin(math.pi*(.10+.60*x**.85));w=hull+o;q.append([c[0]+w*math.sin(g),c[1]-w*math.cos(g),z])
            rope(P,np.array(q),r*(1+kit.rng.normal()*.05),d['material'],shade=1-.05*up);cnt+=1
    P.count=cnt
def lock(P,d,on):
    """a bundle of threads side by side: eyebrow, moustache half, fringe, ponytail"""
    Q=np.array(d['line'],float);n=d['count'];v=d['seen_from'];u=np.linspace(0,1,40);L=np.stack([np.interp(u,np.linspace(0,1,len(Q)),Q[:,i]) for i in(0,1)],1) if len(Q)<3 else catmull(np.c_[Q,0*Q[:,0]],u)[:,:2];r=d['size']/2;fall=np.array(d['fall'],float);PP=[];NN=[]
    rw=d['rows'];LV=[]
    for y,j in [(y,j) for y in range(rw) for j in range(n)]: # row 0 is the lowest and lies under the others
        t=(j+.5+(.5*(y%2) if rw>1 else 0)+kit.rng.normal()*.2*d['loose'])/n;t=min(max(t,.01),.99);a=np.array([np.interp(t,u,L[:,0]),np.interp(t,u,L[:,1])]);e=1-d['taper']*abs(2*t-1)**2;W=np.linspace(0,1,11)[:,None];fl=fall*(1-t)+np.array(d['fall_end'] or d['fall'],float)*t;b_=kit.rng.normal()*.22*d['loose'];fl=np.array([fl[0]*math.cos(b_)-fl[1]*math.sin(b_),fl[0]*math.sin(b_)+fl[1]*math.cos(b_)]);ln=(.62 if rw>1 else 1)*(1+kit.rng.normal()*.12*d['loose']);a=a+fl*e*((.38*(1-2*y/(rw-1))*.5) if rw>1 else 0)*1.0;LV.append(y);w=a-fl*e*.5*ln+fl*e*W*ln+np.array([0,1.])*d['arch']*(4*W*(1-W))*np.linalg.norm(fl)*.5;p,nn=cast(on,v,w,True);PP.append(p);NN.append(nn)
    ax=1 if v in('front','back') else 0;sg=-1 if v in('front','side') and ax==1 else 1;far=max((q[:,ax]*sg).max() for q in PP)
    for y,p,nn in zip(LV,PP,NN):
        f=d['flat'];p=p.copy();p[:,ax]=p[:,ax]*(1-f)+far*sg*f;nn=nn*(1-f)+f*np.eye(3)[ax]*sg;nn/=np.linalg.norm(nn,axis=1)[:,None];h=d['lift']+r*.8+d['puff']*np.sin(math.pi*np.linspace(.05,.95,11))+r*d['overlap']*(np.linspace(-.6,1,11))+r*1.1*y;rope(P,p+nn*h[:,None],r*(1+kit.rng.normal()*.04),d['material'])

# ---------------------------------------------------------------- loose fibres on felt and wool
FUZZY=1.;FUZZ=dict(Felt=(8000,.032,.0007,.05,(1.0,1.30)),Yarn=(2000,.021,.00045,.40,(1.0,1.2))) # how many on a surface of 1 x 1, how long, how thick, how far they stand up, how light
def fuzz(me,k,much=1.):
    """thin curved fibres over a finished surface: what makes felt look like felt and wool like wool"""
    N,L,r,up,li=FUZZ[k];g=np.random.default_rng(3);nf=len(me.polygons);A=np.empty(nf);me.polygons.foreach_get('area',A);n=int(min(A.sum()*N*much,60000))
    if n<1: return None
    c=np.empty(nf*3);me.polygons.foreach_get('center',c);nn=np.empty(nf*3);me.polygons.foreach_get('normal',nn);st=np.empty(nf,int);me.polygons.foreach_get('loop_start',st);tt=np.empty(nf,int);me.polygons.foreach_get('loop_total',tt);lv=np.empty(len(me.loops),int);me.loops.foreach_get('vertex_index',lv);co=np.empty(len(me.vertices)*3);me.vertices.foreach_get('co',co);co=co.reshape(-1,3);C=np.empty(len(me.vertices)*4,np.float32);me.color_attributes['Col'].data.foreach_get('color',C);C=C.reshape(-1,4)[:,:3]
    A=np.where(tt>4,0,A);f=g.choice(nf,n,p=A/A.sum());v0=lv[st[f]+g.integers(0,tt[f])];w=g.uniform(0,.9,(n,1));p=c.reshape(-1,3)[f]*(1-w)+co[v0]*w;nn=nn.reshape(-1,3)[f];t=np.cross(nn,g.normal(size=(n,3)));t/=np.linalg.norm(t,axis=1)[:,None]+1e-9;b=np.cross(nn,t);L=L*g.uniform(.5,1.4,(n,1));cu=g.normal(size=(n,1))*(2.2 if k=='Felt' else 1.3);h=L*up*g.uniform(.4,1.6,(n,1));M=6;P=[]
    for s in np.linspace(0,1,M): P.append(p+t*L*np.sin(cu*s+1e-6)/(cu+1e-6)+b*L*(1-np.cos(cu*s))/(cu+1e-6)+nn*(h*math.sin(math.pi*(.02+.88*s))+(s-.5)*0+r))
    P=np.stack(P,1)
    if k=='Felt':
        t_=BVHTree.FromPolygons(co.tolist(),[tuple(q.vertices) for q in me.polygons])
        for i in range(n):
            for j in range(M):
                h_=t_.find_nearest(Vector(P[i,j]))
                if h_[0] is not None: P[i,j]=np.array(h_[0])+nn[i]*(r*.6+h[i,0]*math.sin(math.pi*j/(M-1)))
        ok=np.linalg.norm(np.diff(P,axis=1),axis=2).max(1)<L.max()/(M-1)*1.6;P,nn,v0,n=P[ok],nn[ok],v0[ok],int(ok.sum()) # not across a gap such as the mouth
    T=np.gradient(P,axis=1);T/=np.linalg.norm(T,axis=2)[...,None]+1e-12;U=np.cross(T,nn[:,None]);U/=np.linalg.norm(U,axis=2)[...,None]+1e-9;W=np.cross(U,T);a=np.arange(3)*2*math.pi/3+.5;rr=r*np.array([.5,1,1,1,.9,.3]);V=(P[:,:,None]+rr[None,:,None,None]*(np.cos(a)[None,None,:,None]*U[:,:,None]+np.sin(a)[None,None,:,None]*W[:,:,None])).reshape(-1,3)
    q=np.array([(i*3+j,i*3+(j+1)%3,(i+1)*3+(j+1)%3,(i+1)*3+j) for i in range(M-1) for j in range(3)]);F=(q[None]+np.arange(n)[:,None,None]*M*3).reshape(-1,4);cc=np.repeat(np.clip(C[v0]*g.uniform(li[0],li[1],(n,1)),0,1),M*3,0)
    m2=bpy.data.meshes.new('fuzz '+k);m2.vertices.add(len(V));m2.vertices.foreach_set('co',V.ravel());m2.loops.add(F.size);m2.loops.foreach_set('vertex_index',F.ravel().astype(np.int32));m2.polygons.add(len(F));m2.polygons.foreach_set('loop_start',np.arange(0,F.size,4,dtype=np.int32));m2.update(calc_edges=True);a=m2.color_attributes.new('Col','FLOAT_COLOR','POINT');a.data.foreach_set('color',np.c_[cc,np.ones(len(cc))].astype(np.float32).ravel());m2.shade_smooth();m2.materials.append(PT.MATS['Fuzz']);ob=bpy.data.objects.new('fuzz '+k,m2);bpy.context.scene.collection.objects.link(ob);return ob
# ---------------------------------------------------------------- materials
def add(k,surf,*h): PAL[k]=(surf,[lin(q) for q in h]);PT.BASE[k]=PAL[k]
add('felt','Felt','#E08A1E','#DB831A','#E59126');add('yarn','Yarn','#E9D6B4','#E2CDA8','#EFDFC2');add('wool','Yarn','#27315F','#222B55');add('redwool','Yarn','#A3202A');add('oilcloth','Oilcloth','#E9B51C','#E4AF18');add('rubber','Rubber','#40542E','#3C4F2B');add('thread','Thread','#EFDDAE');add('whiteball','Eyeball','#F4EFE4');add('wooden','Wood','#A9713F','#A06A3A');add('leather','Oilcloth','#7A4A2A');add('plastic','Rubber','#C93A34');add('cotton','Felt','#D8D2C4');add('skin','Skin','#E0A98A','#DDA585')
add('muddy','Muddy','#4F5A2E','#48522A')
def materials():
    base()
    s=kit.surf
    PT.MATS['Muddy']=muddy(s('Muddy',.36,grain=26,gstr=.10,bump=.30,dirt=.55,spec=.55,dist=.005))
    PT.MATS.update(Felt=s('Felt',.95,grain=95,gstr=.20,bump=.4,dirt=0,sheen=.0,spec=.06,dist=.012),Yarn=s('Yarn',.92,grain=70,gstr=.12,bump=.35,dirt=0,spec=.05,dist=.006),Oilcloth=s('Oilcloth',.33,grain=15,gstr=.05,bump=.42,dirt=.15,spec=.34,dist=.014),Rubber=s('Rubber',.42,grain=7,gstr=.14,bump=.12,dirt=.6,spec=.5),Thread=s('Thread',.85,grain=60,gstr=.1,bump=.2,dirt=.35),Eyeball=s('Eyeball',.14,grain=3,gstr=.02,bump=0.,dirt=.25,spec=.6),Skin=s('Skin',.5,grain=40,gstr=.05,bump=.05,dirt=.25),Fuzz=s('Fuzz',.95,grain=3,gstr=.02,bump=0.,dirt=0,spec=.03));fibres(PT.MATS['Felt'],42,2.2);fibres(PT.MATS['Oilcloth'],13,1.8,.55)
    for k in('Felt','Yarn','Oilcloth','Muddy'): # new cloth: hardly any big blotches
        for q in PT.MATS[k].node_tree.nodes:
            if q.type=='MAP_RANGE' and abs(q.inputs[3].default_value-.80)<1e-3: q.inputs[3].default_value=.94;q.inputs[4].default_value=1.03
def muddy(m):
    """rubber with dry mud: small light flecks everywhere"""
    n,L=m.node_tree.nodes,m.node_tree.links;b=next(q for q in n if q.type=='BSDF_PRINCIPLED');col=b.inputs['Base Color'].links[0].from_socket;N=lambda t:n.new('ShaderNode'+t);co=N('TexCoord')
    a=N('TexNoise');a.inputs['Scale'].default_value=30;a.inputs['Detail'].default_value=2;a.inputs['Distortion'].default_value=2.5;L.new(co.outputs['Object'],a.inputs['Vector']);r=N('MapRange');r.inputs[1].default_value=.655;r.inputs[2].default_value=.70;L.new(a.outputs[0],r.inputs[0]);x=N('Mix');x.data_type='RGBA';L.new(r.outputs[0],x.inputs[0]);L.new(col,x.inputs[6]);x.inputs[7].default_value=(.36,.20,.075,1);L.new(x.outputs[2],b.inputs['Base Color']);return m
def fibres(m,sc,dist,rough=.6):
    for q in m.node_tree.nodes:
        if q.type=='TEX_NOISE' and q.inputs['Scale'].default_value>12: q.inputs['Scale'].default_value=sc;q.inputs['Distortion'].default_value=dist;q.inputs['Detail'].default_value=3;q.inputs['Roughness'].default_value=rough
base=PT.materials;PT.materials=materials
PT.SMOOTH|={'Muddy','Felt','Yarn','Oilcloth','Rubber','Thread','Eyeball','Skin'}
# ---------------------------------------------------------------- the list
PT.CAT_ALL=dict(PT.CAT);KEEP=('turned','ring','rope','sphere','block','beam','shape');OLD={k:PT.CAT[k] for k in KEEP};PT.CAT.clear()
ST='stripes';FL='line';SIDE=one('front','side','back','left','right');SKIP='ranges'
MEAS=dict(z=(R2,None),x=(R2,None),y=(R2,None),skip_front=(SKIP,None),skip_side=(SKIP,None),deep=(NUM,None),y_mid=(NUM,0.),rings=('rings',None),even=('yes/no',True),square=(NUM,2.),grow=(NUM,0.),detail=(NUM,.6),ends=(one('round','flat','flat top','flat bottom'),'round'),roundness=(NUM,.6),tilt=(NUM,None),move=(P3,None))
def fix(name,fn,about,req,opt=None,on='needed',phase=1): PT.CAT[name]=dict(fn=fn,about=about,req=req,opt=opt or {},face=False,on=on,phase=phase)
S=dict(material=MATN);F_=lambda x:{'picture':('word',x)}
fix('soft',soft,'A rounded shape measured from the pictures: head, trunk, foot, boot, hat. Give z (bottom and top) and the kit reads its width in the front view and its depth in the side view. x and y keep the measuring between two lines, so a neighbour is not measured too. skip_front / skip_side: heights where something else sticks out (an arm, a nose); the kit draws a smooth line across. knit: how many stitches go round, for woolly things. rib true: ribbed knitting, columns of stitches with a dark groove between them. brim: height of a turned-up edge at the bottom of a hat, brim_thick how thick it is, crown how wide the part above it is (0.9 is a little narrower than in its own picture) and crown_tall how tall it is (0.9 is lower). uneven: 0 is machine knitting, 1 is very homemade. scale: bigger or smaller round its own middle, one number or [wide, deep, tall], for when the piece has the right shape but the wrong size beside the dressed picture. tilt in degrees leans it, minus is backwards. on: the part it sits round (a hat on the head, a boot on the leg): the kit then moves it there, so that nothing sticks out beside it.',S,dict(MEAS,**F_('body'),scale=('size3',None),knit=(NUM,0),rib=('yes/no',False),stripes=(ST,None),brim=(NUM,0),brim_thick=(NUM,.05),crown=(NUM,1.),crown_tall=(NUM,1.),uneven=(NUM,.3)),'maybe',0)
fix('boot',boot,'A boot or shoe, measured like soft: give z (floor to upper edge) and x (left and right of ONE boot in the front view). It has a round toe, creases over the instep, a rolled upper edge (edge is how thick, 0 for none) and a sole with lugs in one: do not add another part for the sole. sole is how high the sole is, lugs how many blocks go all the way round (count those you see from the side and double that, then add the front and heel; 0 for a smooth sole). arch: the part of the length without lugs, from toe 0 to heel 1. toe: how high a big round toe cap is, as part of the whole height (0.5 is half way up). turn: how many degrees the toes point outward; look at the dressed front picture, if you see the side of the boot there it is about 25.',dict(S,sole_material=MATN),dict(MEAS,**F_('boot'),sole=(NUM,.1),lugs=('count0',16),arch=(R2,[.52,.68]),scale=('size3',None),turn=(NUM,0.),toe=(NUM,None),creases=('count0',3),crease_deep=(NUM,.03),edge=(NUM,.018)),'maybe',0)
fix('limb',limb,'A tube along points: arm, leg, tail, sleeve, trouser leg. Put the points along the middle. Without r the kit measures how thick it is in the front view. grow makes it a little thicker (a sleeve over an arm). open leaves the last end hollow, cuff is the length of a turned-up end. creases: how many soft creases a sleeve has, about 25; crease_deep how deep.',dict(points=PTS,material=MATN),dict(r=('radii',None),flat=(NUM,1.),grow=(NUM,0.),open=('yes/no',False),cuff=(NUM,0),creases=('count0',0),crease_deep=(NUM,.010),**F_('body')),None,0)
fix('hand',hand,'A soft hand: palm, round fingers and a thumb, melted together. at is the wrist, to is the tip of the longest finger. fingers does not count the thumb. fan says how the fingers lie beside each other in T pose: front (the palm looks down, right for most figures: with the arms down the palm faces the body) or up (the palm looks forward). thumb is the side it is on. curl bends the fingers: 0 straight, 0.4 relaxed, 0.85 a fist that holds something. splay spreads them, deep is how thick the palm is. If one hand holds something, make two hands without mirror and give the holding one more curl.',dict(at=P3,to=P3,wide=NUM,material=MATN),dict(fingers=('count',3),finger_part=(NUM,.5),deep=(NUM,None),splay=(NUM,.03),thumb=(one('up','down','front','back','none'),'front'),fan=(one('up','front'),'front'),curl=(NUM,0.),wrist=(NUM,None)),None,0)
fix('blob',blob,'A ball or egg: nose, tail, pompom, paw. size is one number, or [wide, deep, tall]. Easiest: at [x, z] from the front view and on: the kit finds the surface; out is how much of it stands out (0.5 half, 1 all).',dict(at='p23',size='size3',material=MATN),dict(tilt=(NUM,0.),out=(NUM,.85)),'maybe',2)
fix('eye',eye,'An eyeball with a pupil and eyelids. r is half its width. Easiest: at [x, z] from the front view and on: the head; out is how much of the ball stands out. lid is how far the upper lid is closed (0 open, 0.5 half, 1 shut), lid_thick how thick it is (0.28 for puffy felt). lid_tilt lifts the outer end, in degrees. look moves the pupil: [right, up], small numbers. Use mirror x for the other eye.',dict(at='p23',r=NUM,pupil=NUM,lid_material=MATN),dict(out=(NUM,.6),lid=(NUM,0.),lid_thick=(NUM,.15),low_lid=(NUM,0.),lid_tilt=(NUM,0.),look=(P2,[0,0]),iris=(NUM,0),iris_material=(MATN,'bluecloth'),white=(MATN,'whiteball')),'maybe',2)
fix('mouth',mouth,'An open mouth pressed into the head. line is the upper edge of the opening, points [x, z] from left to right. open is how tall it is in the middle. lip: width of the lips round it in the same material; use about 0.04 when hair or a beard comes up to the mouth, so that no skin shows between them.',dict(line=FL,open=NUM),dict(deep=(NUM,.08),lip=(NUM,0.),material=(MATN,'redcloth')),'needed',1)
fix('garment',garment,'A hollow piece of clothing round the body: coat, dress, skirt, shirt. Measured like soft, from the picture of the piece or the dressed picture. Give the body parts under it in "on": the kit keeps the cloth outside them. Skip the heights where the sleeves are. top is the size of the neck hole [wide, deep]: from the start of the last skip range up, the cloth curves in to it (shoulder 2 round, 1 straight). hem_curve: how much higher the lower edge is at the sides than in the middle, for example 0.05. creases: how many soft creases are in the cloth (60 for a raincoat, 0 for felt); crease_deep how deep they are, about 0.01.',S,dict(MEAS,**F_('dressed'),thick=(NUM,.03),gap=(NUM,.02),folds=('count0',0),fold_deep=(NUM,.02),top=(P2,None),shoulder=(NUM,2.),hem_curve=(NUM,0.),creases=('count0',0),crease_deep=(NUM,.010)),'maybe',2)
fix('bag',bag,'An open bag: hood, pouch, sack. rim is a closed line of points round the opening, bottom is its lowest point. puff makes it bulge.',dict(rim=PTS,bottom=P3,material=MATN),dict(thick=(NUM,.025),puff=(NUM,.03),full=(NUM,1.),stitched=(MATN,None)),None,2)
fix('band',band,'A strip: scarf, belt, ribbon, strap, trim. Round something: around (a height) and on. Or along points; with on and seen_from it lies on that surface. droop lowers the front and lifts the back. flat 0 to 1 turns a hanging end towards the viewer. knit is how many stitches across, usually 4 to 6. fringe is the length of the threads at the end.',dict(wide=NUM,thick=NUM,material=MATN),dict(around=(NUM,None),points=(PTS,None),seen_from=(SIDE,None),gap=(NUM,.0),flat=(NUM,0.),droop=(NUM,0.),knit=(NUM,0),stripes=(ST,None),fringe=(NUM,0),fringe_count=('count',7)),'maybe',3)
fix('patch',patch,'A flat piece lying on something: pocket, collar flap, badge, cheek, spot. points [across, up] as seen from seen_from. round: how round the corners are, one number, or a list with one number for each point (a pocket: 0.01 for the upper corners, 0.07 for the lower ones). stitched: colour of a line of stitches along its edge.',dict(points='flat',seen_from=SIDE,material=MATN),dict(thick=(NUM,.02),round=('radii',.03),lift=(NUM,0.),stitched=(MATN,None),stitch_in=(NUM,.025)),'needed',4)
fix('seam',seam,'A line of hand stitches on something. where: middle (a line up the middle, seen from that side), ring (all the way round at height at), end (round the open end of a sleeve or trouser leg, at is how far from the end), or points [across, up].',{},dict(seen_from=(SIDE,'front'),where=(one('middle','ring','end','points'),'middle'),at=(NUM,None),z=(R2,None),points=(FL,None),curved=('yes/no',True),material=(MATN,'thread'),stitch=(NUM,.045),size=(NUM,.0068)),'needed',5)
fix('button',button,'A round button with holes, on something. loop: material of a small loop beside it and of the thread through the holes. lift raises it a little when it sinks into the cloth.',dict(at=P2,size=NUM,material=MATN),dict(seen_from=(SIDE,'front'),holes=('count0',4),thick=(NUM,.03),lift=(NUM,0.),loop=(MATN,None)),'needed',5)
fix('yarn',yarn,'Hair or a beard of thick threads. The kit lays rows of threads over the part it is on, everywhere the hair picture shows hair. You only give size (how thick a thread is), long, and row (how far one row is below the last). not_at: boxes [left, right, bottom, top] in the front view to leave free (eyebrows, moustache, mouth). behind: a line of points [across, up] in the SIDE view, the hair grows only behind it (use it when a face is bare up to a seam or the ears); then also give z [lowest tips, highest start]. sweep: degrees by which the threads lean away from the face. puff: how far the tips stick out. flare: how much more the threads stick out to the left and right, as part of their length (0.5 is a lot), for hair that stands off the head. loose 0 is combed, 1 is shaggy. beard false: no beard, because there is a beard part.',dict(size=NUM,long=NUM,row=NUM,material=MATN),dict(**F_('hair'),z=(R2,None),spread=(NUM,1.05),puff=(NUM,.05),flare=(NUM,0.),loose=(NUM,0.),not_at=('boxes',None),sweep=(NUM,0.),behind=(FL,None),beard=('yes/no',True)),'needed',4)
fix('beard',beard,'A full beard of thick threads, in rows that hang over each other, from under the lip to the ears. Put it on the head, after the mouth. edge is where the threads start and tips where they end: heights, evenly spread from the middle of the chin round to the end of the beard, for example [chin, corner of the mouth, cheek, ear]. Read the first ones in the dressed front picture and the last in the side picture. round is how far it goes on each side in degrees (90 to the ears, 180 all round the head). puff is how far it bulges: one number, or a list like edge. long: the length of ONE thread. Use it for most beards, 0.15 to 0.2 with rows 5 to 8: short threads that lie over each other like tiles on a roof. Without it every thread hangs all the way down (rows 2 to 4), and step is how much of a lower row looks out under the one above it. tuck: how fast the beard may go back in under the chin (0.4 stays forward, 1.2 follows the neck). flare: how much the tips at the sides stick out. loose 0 is combed, 1 is shaggy. Give the yarn part "beard": false when you use this.',dict(size=NUM,material=MATN,edge='numbers',tips='numbers'),dict(long=(NUM,None),flare=(NUM,0.),round=(NUM,85),rows=('count',3),puff=('radii',.08),spread=(NUM,1.),step=(NUM,.16),loose=(NUM,.7),sweep=(NUM,8.),tuck=(NUM,.35)),'needed',4)
fix('lock',lock,'A bundle of threads side by side: an eyebrow, half a moustache, a fringe. line is where the middles of the threads lie, points [across, up]. fall is which way each thread runs and how long it is, [across, up]. arch bends them upward. fall_end is the direction of the LAST thread when it is not the same as the first: the threads turn from one to the other, as in a moustache that is short and steep under the nose and long and slanting at the cheek. overlap 1 lays each thread over the start of the next. rows 2: two layers of shorter threads, the upper over the lower. loose 0 is combed, 1 is shaggy. flat 1 keeps them all standing out as far as the foremost one (eyebrows on a forehead that slopes back), 0 follows the surface.',dict(line=FL,fall=P2,size=NUM,count='count',material=MATN),dict(seen_from=(SIDE,'front'),fall_end=(P2,None),overlap=(NUM,0.),flat=(NUM,0.),puff=(NUM,.03),lift=(NUM,0.),arch=(NUM,.2),taper=(NUM,.35),rows=('count',1),loose=(NUM,0.)),'needed',5)
PT.CAT.update({k:dict(v,on=None,phase=0) for k,v in OLD.items()})
