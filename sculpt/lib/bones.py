"""Bones for a sculpted figure. The joints are found in the shape itself (and in the tubes the figure is written with); "rig" in figure.json only corrects them.
Then every piece gets its bones: skin bends by itself, what lies "on" or "over" another piece takes over the bones of that piece at the same place, hard things follow without bending.
The skeleton is the one of the creatures kit, so all its ways of walking work here too."""
from mathutils.bvhtree import BVHTree
import numpy as np,math,sys,os
import sdf as S
from sdf import A,norm
HERE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));ROOT=os.path.dirname(HERE)
if ROOT+'/creatures/lib' not in sys.path: sys.path.append(ROOT+'/creatures/lib')
_w=sys.dont_write_bytecode;sys.dont_write_bytecode=True
import rig as R,shape as Sh,gaits
sys.dont_write_bytecode=_w
import re
NAIL=re.compile('claw|nail|tooth|teeth|tusk|horn|hoof|eye|glass|lens|button|buckle|rivet|stud|earring|tongue')
HARD=('iron','metal','gloss','horn');HAIRY=('hair','hairpaint')
JOINTS=dict(pelvis='middle of the hips',waist='',chest='',neck='where the neck begins',head='where the head turns',top='top of the skull',collar='inner end of the collar bone',shoulder='',elbow='',wrist='',palm='where the fingers begin',hip='',knee='',ankle='',ball='ball of the foot',toe='tip of the toes')
ARM=re.compile('^(upper|fore|lower|left|l)?_?(arm|sleeve|hand|glove|fist|wrist|paw)(low|up|form)?$|^(cuff|shoulder)$');DANGLE=re.compile('sash|tails?$|tailback|dagger|tassel|lining|knot|cape|cloak|pack|bag|scarf|fringe|ribbon|sword|belt|skirt|pocket|hood|beard|moustache|corner|trim');TOP=re.compile('hat|cap$|hair|helmet|crown|ahoge|ponytail|fringe|curls|antenna|stem|^tip$')
TAILS=re.compile('ponytail|pigtail|plait|braid|queue')
ONHEAD=re.compile('^(beard|moustache|brow|hair|sideburn|hat|brim|cap|fringe|sidelocks?|ahoge|leaves|ribbon|eye|pupil|lid|iris|lash|ear|nose|helmet|crown|bang|curls|teeth|tongue|mouth|gap|seam|tusk|fang|earring)\\d*[A-Za-z]?(stitch|gem|band|ring|bead)?$')
def box(F,*names):
    for n in names:
        if n in F.F:
            U=F.F[n];lo,hi=A(U.lo),A(U.hi)
            if n+' R' in F.F: lo=np.maximum(lo,[-.02,-9,-9])
            for k in range(3): # the search box is often far too large: measure
                N_=26;e=(hi-lo)/N_;p=np.stack(np.meshgrid(*[lo[i]+e[i]*(np.arange(N_)+.5) for i in range(3)],indexing='ij'),-1).reshape(-1,3);g=U(A(p))<(float(e.max())*.6 if k<2 else 0)
                if not g.any(): break
                lo,hi=np.maximum(lo,p[g].min(0)-e*.6),np.minimum(hi,p[g].max(0)+e*.6)
            return lo,hi
def between_(a,b):
    """where two blocks meet"""
    ca,cb=(a[0]+a[1])/2,(b[0]+b[1])/2;k=int(np.abs(cb-ca).argmax());o=(ca+cb)/2;g=1 if cb[k]>ca[k] else -1;o[k]=((a[1] if g>0 else a[0])[k]+(b[0] if g>0 else b[1])[k])/2;return list(map(float,o))
def stiff(F,js):
    """a robot, a puppet: the limbs are built from separate hard parts"""
    q=js.get('rig',{}).get('stiff');return bool(q) if q is not None else any(n in F.F for n in('upperarm','forearm')) and any(n in F.F for n in('thigh','shin')) and not any(m.get('like')=='skin' for m in js['materials'].values())
def supports(q):
    """what a piece lies on"""
    if 'rests' in q: return list(q['rests']) # from the parts list
    o=[]
    for c in q['shapes']:
        if c.get('op','add')!='add': continue
        for k in('on','over'):
            if c.get(k): o+=[n for n in([c[k]] if isinstance(c[k],str) else c[k]) if n!='self' and n not in o]
    return o
def like(js,U): return js['materials'].get(U.q['material'],{}).get('like','plain')
class Grid:
    """the inside of a solid in small cubes"""
    def __init__(s,f,lo,hi,h):
        s.h=h;s.lo=A(lo)-h*2;s.n=np.ceil((A(hi)+h*2-s.lo)/h).astype(int)+1;I=np.stack(np.meshgrid(*[np.arange(k) for k in s.n],indexing='ij'),-1).reshape(-1,3);s.p=A(s.lo+I*h);s.d=S.many(f,s.p).reshape(s.n);s.M=s.d<0;s.X=s.p.reshape(*s.n,3)
def spread_(M,seed,h):
    """length of the way inside the solid from the seed"""
    G=np.where(seed,0.,1e9).astype(np.float32);G[~M]=1e9
    st=[(a,b,c) for a in(-1,0,1) for b in(-1,0,1) for c in(-1,0,1) if (a,b,c)>(0,0,0)]
    for _ in range(400):
        N=G.copy()
        for a in st:
            l=h*math.sqrt(sum(q*q for q in a))
            for g in(1,-1): N=np.minimum(N,np.roll(G,[g*q for q in a],(0,1,2))+l)
        N[~M]=1e9
        if (N==G).all(): break
        G=N
    return G
def tubes(F,js):
    """all lines the figure was drawn with, on the left side or in the middle"""
    o=[]
    for q in js['pieces']:
        if q.get('off') or q.get('hidden') or NAIL.search(q['name']): continue
        for c in q['shapes']:
            if c.get('type')=='tube' and c.get('op','add')=='add' and not c.get('on') and len(c['points'][0])==3: r=np.atleast_1d(np.asarray(c.get('r',.01),float));P=np.asarray(c['points'],float);o.append((q['name'],P,np.interp(np.linspace(0,1,len(P)),np.linspace(0,1,len(r)),r)))
    return o
def guess(F,js,say=print):
    """joints of a figure that stands on two legs, from its shape alone"""
    sc=js.get('scale',2.)/2;fix=js.get('rig',{});body=[U for U in F.P if not supports(U.q) and (like(js,U) not in HARD+HAIRY and float((U.hi-U.lo).max())>.2*sc or ARM.search(U.q['name'])) and not (TOP.search(U.q['name']) and U.lo[2]>1.2*sc) and not DANGLE.search(U.q['name'])];armp=[U for U in body if ARM.search(U.q['name']) and U.hi[0]>.1*sc];fa=lambda p:np.min([U(p) for U in armp],0);f=lambda p:np.min([U(p) for U in body],0) if body else F.every()(p)
    lo=np.min([U.lo for U in body],0);hi=np.max([U.hi for U in body],0);h=.022*sc;g=Grid(f,lo,hi,h);X=g.X;M=g.M;xs=X[:,0,0,0];zs=X[0,0,:,2];ys=X[0,:,0,1];J={}
    mid=M[np.abs(xs)<h*1.1].any(0).sum(0)>=3;k=next((i for i in range(len(zs)-3) if zs[i]>.02*sc and mid[i:i+3].all()),0);zc=zs[k] # where the legs meet
    L=M&(X[...,0]>0);kz=max(1,k-2);oc=(L[:,:,kz]).any(1);i0=int(np.argmax(oc));i1=i0+int(np.argmin(np.r_[oc[i0:],False]));sl=L[:,:,kz].copy();sl[i1:]=False;c=X[:,:,kz][sl];lx,ly=c.mean(0)[:2] if len(c) else (.1*sc,0.);r=(np.ptp(c[:,0]) if len(c) else .2*sc)/2;J['hip']=[lx*.94,ly,zc+.85*r]
    yf=np.array([ys[L[:,:,i].any(0)].min() if L[:,:,i].any() else np.nan for i in range(len(zs))]);a=(zs>.35*zc)&(zs<.9*zc);shaft=np.nanmedian(yf[a]) if a.any() else ly-r;lowz=(zs>0)&(zs<.35*zc+.05*sc);toe=np.nanmin(yf[lowz]) if lowz.any() else shaft-.1*sc
    za=next((zs[i] for i in range(len(zs)) if zs[i]>.05*sc and yf[i]>toe+.75*(shaft-toe)),.3*zc);za=float(np.clip(za,.06*sc,.42*J['hip'][2]));i=int(np.argmin(np.abs(zs-(za+.06*sc))));c=X[:,:,i][L[:,:,i]];ax,ay=c.mean(0)[:2] if len(c) else(lx,ly)
    i=int(np.argmin(np.abs(zs-.04*sc)));c=X[:,:,i][L[:,:,i]&(X[:,:,i][...,1]<toe+.3*(ay-toe))];tx=float(c[:,0].mean()) if len(c) else ax;t=A([tx,toe,0]);J['ankle']=[ax,ay,za];J['ball']=[ax+(tx-ax)*.62,ay+(toe-ay)*.62,.24*za];J['toe']=[tx,toe+.01*sc,.20*za]
    h_=A(J['hip']);an=A(J['ankle']);J['knee']=list(an+(h_-an)*.52+[0,-.02*sc-.02*np.linalg.norm(h_-an),0])
    top=float(max(hi[2],0));T=tubes(F,js)
    # arms: from the farthest point on the side back along the arm until it opens into the chest
    zm=zc+.55*(top-zc);sd=M&(np.abs(X[...,0])<.06*sc)&(np.abs(X[...,2]-zm)<.06*sc);G=spread_(M,sd,h);IA=S.many(fa,X.reshape(-1,3)).reshape(M.shape)<h if armp else np.ones_like(M);ok=(G<1e8)&(X[...,0]>.45*hi[0])&(X[...,2]>zc*.6)
    if armp and not (ok&IA).any(): M2=g.d<.035*sc;G=spread_(M2,sd&M,h);ok=(G<1e8)&(X[...,0]>.3*hi[0]) # small gaps between the parts
    if armp and (ok&IA).any(): ok&=IA
    if ok.any():
        tip=np.unravel_index(np.where(ok,G,-1).argmax(),G.shape);cur=np.zeros_like(M);cur[tip]=True;C=[X[tip]];N=[1];gt=G[tip];st=h*2.;big=.30*float((M[:,:,int(np.argmin(np.abs(zs-zm)))]&(np.abs(X[:,:,0,0])<.7*hi[0])).sum())*st/h
        dil=lambda m:np.max([np.roll(m,s_,x_) for x_ in(0,1,2) for s_ in(-1,1)]+[m],0)
        while gt>0:
            band=(G>gt-st)&(G<=gt)&(X[...,0]>0);q=dil(dil(cur))&band
            for _ in range(40):
                n=dil(q)&band
                if (n==q).all(): break
                q=n
            if not q.any(): break
            n=int(q.sum())
            if len(N)>6 and n>big: break
            if armp and len(N)>6 and (q&IA).sum()<.25*n: break
            C.append(X[q].mean(0));N.append(n);cur=q;gt-=st
        if armp: # only as far as the arm itself goes
            keep=[i for i,p in enumerate(C) if fa(A([p]))[0]<h];C=C[:max(keep)+1] if keep and max(keep)>=4 else C;N=N[:len(C)]
        C=A(C[::-1]);ra=math.sqrt(np.median(N[len(N)//2:])*h*h*h/st/math.pi);d=norm(C[0]-C[min(3,len(C)-1)]);xq=C[0][0]*.86;co=M[int(np.argmin(np.abs(xs-xq)))];zt=float(zs[np.where(co[np.abs(ys-C[0][1])<ra].any(0))[0].max()]);J['shoulder']=[xq,float(C[0][1]),max(C[0][2],zt-1.15*ra)];J['shoulder']=list(map(float,fix.get('shoulder',J['shoulder'])));C=np.r_[A([J['shoulder']]),C[1:]];s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))];at=lambda u:[float(np.interp(u*s[-1],s,C[:,i])) for i in range(3)];wr=.74
        for U in body: # a hand of its own begins at the wrist
            e=[u for u in np.linspace(.3,1,50) if float(U(A([at(u)]))[0])<0]
            if e and .62<e[0]<.86 and e[-1]>.9: wr=e[0]+.02
        J['elbow']=at(wr*.53);J['wrist']=at(wr);J['palm']=at(wr*.45+.55);J['tip']=at(1.)
    if stiff(F,js): # hard parts turn where they meet
        a,b,c,d,e_=(box(F,*q) for q in(('shoulder',),('upperarm','arm'),('forearm','lowerarm'),('hand','glove','fist'),('thigh','upperleg')));kn_,sn,bt=(box(F,*q) for q in(('knee',),('shin','lowerleg'),('bootop','boot','foot')));m_=lambda q:list(map(float,(q[0]+q[1])/2))
        if b: J['shoulder']=m_(a) if a else [*m_(b)[:2],float(b[1][2]-.15*(b[1][2]-b[0][2]))]
        if b and c: J['elbow']=between_(b,c)
        if c and d: J['wrist']=between_(c,d);w_=A(J['wrist']);J['palm']=list(map(float,w_+(A(m_(d))-w_)*1.1));J['tip']=list(map(float,w_+(A(m_(d))-w_)*2))
        if e_: J['hip']=[*m_(e_)[:2],float(e_[1][2]-.1*(e_[1][2]-e_[0][2]))]
        if kn_ or e_ and sn: J['knee']=m_(kn_) if kn_ else between_(e_,sn)
        if sn and bt: q_=between_(sn,bt);J['ankle']=[q_[0],q_[1],min(q_[2],.35*J['knee'][2])]
        J={k_:v for k_,v in J.items()};J['knee'][1]-=.015*sc
    if js.get('person') and 'hip' in J and 'ankle' in J and 'hip' not in fix and J['hip'][2]<.485*top: # long clothes and wide trousers hide where the legs begin: a grown person's proportions
        h_,a_=A(J['hip']),A(J['ankle']);h_[2]=.51*top;J['hip']=list(map(float,h_));k_=a_+(h_-a_)*((.285*top-a_[2])/(h_[2]-a_[2]));k_[1]-=.015*sc;J['knee']=list(map(float,k_))
    J.update({k_:list(v) for k_,v in fix.items() if k_ in J}) # what follows builds on corrected joints
    if 'wrist' in J: # fingers: the lines drawn from the palm outward
        w=A(J['wrist']);tp=A(J['tip']);hl=np.linalg.norm(tp-w);fg=[]
        for n,P_,r_ in T:
            a,b=np.linalg.norm(P_[0]-w),np.linalg.norm(P_[-1]-w)
            if b>a+.12*hl and a>.12*hl and a<1.15*hl and np.linalg.norm(P_[0]-tp)<1.15*hl and b<2.6*hl and P_[0][0]>0 and np.linalg.norm(P_-P_[0],axis=1).max()<1.6*hl and P_[0][2]<w[2]+.6*hl and r_.max()<.75*hl and not any(np.linalg.norm(P_[0]-q[-1])<r_[0]*1.2 for q in fg): fg.append(P_)
        g2=[]
        for n,P_,r_ in T: # a piece that is called hand: its thin lines are the fingers
            if re.match('(left_?|right_?|l_|r_)?(hand|glove|fist|paw)$',n) and n in F.F and len(P_)>2 and P_[0][0]>0:
                U=F.F[n];sz=float((A(U.hi)-A(U.lo)).max())
                if r_[0]<.27*sz and np.linalg.norm(P_[-1]-P_[0])>1.2*r_[0] and np.linalg.norm(P_[0]-A(J['elbow']))>.6*np.linalg.norm(w-A(J['elbow'])): g2.append((float(r_[0]),P_))
        g2=[P_ for r0,P_ in g2 if r0<1.7*min(q[0] for q in g2)]
        if len(g2)>len(fg) and len(g2)<7: fg=g2
        J['fingers']=[[list(map(float,p)) for p in q] for q in fg]
        if fg:
            fs=[q for q in fg if len(fg)<4 or (q[0]-w)@norm(tp-w)>=min(sorted((o[0]-w)@norm(tp-w) for o in fg)[1:])];J['palm']=list(np.mean([q[0] for q in fs],0));fl=np.median([np.linalg.norm(np.diff(q,axis=0),axis=1).sum() for q in fg]);pm=A(J['palm']);e_=A(J['elbow'])
            if 'wrist' not in fix and np.linalg.norm(pm-w)<.6*fl or (pm-e_)@(pm-w)<0: J['wrist']=list(map(float,pm+norm(e_-pm)*.75*fl));J['short']=1
    if J.pop('short',0) and 'elbow' not in fix and 'shoulder' in J: # the wrist has moved up: the elbow goes to the middle of what is left
        a,e_,w=A(J['shoulder']),A(J['elbow']),A(J['wrist'])
        if np.linalg.norm(w-e_)<.62*np.linalg.norm(e_-a): P_=A([a,e_,w]);u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P_,axis=0),axis=1))];J['elbow']=[float(np.interp(.54*u[-1],u,P_[:,i])) for i in range(3)]
    sh=A(J['shoulder']) if 'shoulder' in J else A([.2*sc,0,zc+.7*(top-zc)]);ym=lambda z:float(np.mean(X[...,1][M&(np.abs(X[...,0])<.35*abs(sh[0]))&(np.abs(X[...,2]-z)<h*1.2)])) if (M&(np.abs(X[...,0])<.35*abs(sh[0]))&(np.abs(X[...,2]-z)<h*1.2)).any() else 0.
    wd=[(np.ptp(xs[(M[:,:,i].any(1))&(np.abs(xs)<abs(sh[0])*.95)]) if M[:,:,i].any() else 9.,zs[i]) for i in range(len(zs)) if sh[2]+.05*sc<zs[i]<top-.33*(top-sh[2])];zh=min(wd)[1] if wd else sh[2]+.4*(top-sh[2]);zn=sh[2]+.35*(zh-sh[2]);zp=J['hip'][2]+.25*r
    J['pelvis']=[0,ym(zp),zp];J['waist']=[0,ym(zp+.38*(zn-zp)),zp+.36*(zn-zp)];J['chest']=[0,ym(zp+.68*(zn-zp)),zp+.66*(zn-zp)];J['neck']=[0,ym(zn),zn];J['head']=[0,ym(zh),zh];J['top']=[0,ym(zh)*.5+ym(top-.1*(top-zh))*.5,top];J['collar']=[.18*sh[0],ym(zn)*.5+sh[1]*.5,sh[2]+.02*sc]
    if js.get('person'): J['waist'][1]=.5*(J['pelvis'][1]+J['chest'][1])
    if 'tail' not in fix:
        tl=[P_ for n,P_,r_ in T if np.abs(P_[:,0]).max()<.05*sc and P_[-1][1]>P_[0][1]+.08*sc and P_[0][2]<sh[2]*.8 and P_[-1][1]>.1*sc]
        if tl: J['tail']=[list(map(float,p)) for p in max(tl,key=len)]
    return J
def wide(f,p,d,r0,far):
    """how far it is from a point inside to the surface in direction d and against it"""
    t=np.linspace(0,far,60);o=[]
    for g in(1,-1): e=f(A(p)+np.outer(t,A(d)*g));k=np.where(e>0)[0];o.append(t[k[0]] if len(k) else far)
    return max(r0,min(o) if min(o)>.5*max(o) else np.mean(o))
def figure(F,js,say=print):
    """joints -> limbs and bones for the engine. rig.limbs = a whole body plan of your own, written like in the creatures kit"""
    rg=js.get('rig',{});sc=js.get('scale',2.)/2;every=F.every();solid=[U for U in F.P if not supports(U.q)];f=lambda p:np.min([U(p) for U in solid],0);dep=lambda p,lo=.012:float(max(lo*sc,-f(A([p]))[0]))
    if rg.get('limbs'): J=dict(rg);D=[dict(d) for d in rg['limbs']]
    else:
        J=guess(F,js,say);J.update({k:v for k,v in rg.items() if k in JOINTS or k in('fingers','tail')});D=[]
        q=lambda k:[*map(float,J[k])];sx=abs(J['shoulder'][0]) if 'shoulder' in J else .3*sc
        def fat(p,m): return [*p,min(m,wide(f,p,[1,0,0],.03*sc,m)),wide(f,p,[0,1,0],.03*sc,.8*sc)]
        pl=q('pelvis');D.append(dict(name='spine',type='spine',points=[fat(q(k),sx*.80+1.2*max(0,J['shoulder'][2]-q(k)[2]-.10*sc) if 'shoulder' in J else .8*sc) for k in('pelvis','waist','chest','neck')],move=rg.get('style','plain')))
        if rg.get('attack'): D[0]['attack']=rg['attack']
        D+= [dict(name='neck',type='neck',on='spine',points=[fat(q('neck'),sx*.6),fat(q('head'),sx*.6)]),dict(name='head',type='head',on='neck',points=[fat(q('head'),sx*.9),fat([*(A(q('head'))*.45+A(q('top'))*.55)],sx*.9),[*q('top'),.05*sc]])]
        if J.get('jaw'): D.append(dict(name='jaw',type='jaw',on='head',points=[[*p,.03*sc] for p in J['jaw']]))
        rnd=lambda p,lo=.012:[*p,dep(p,lo)]
        if 'shoulder' in J:
            D.append(dict(name='collar',type='collar',on='spine',mirror=True,points=[rnd(q('collar')),rnd(q('shoulder'))]));D.append(dict(name='arm',type='arm',on='collar',mirror=True,points=[rnd(q(k)) for k in('shoulder','elbow','wrist','palm')]))
            for i,P_ in enumerate(J.get('fingers') or []): D.append(dict(name=f'finger{i+1}',type='digit',on='arm',mirror=True,points=[rnd(p,.006) for p in P_]))
        D.append(dict(name='leg',type='leg',on='spine',mirror=True,points=[[*q(k),min(dep(q(k)),.75*abs(J['hip'][0]))] for k in('hip','knee','ankle','ball','toe')]))
        if J.get('tail'): D.append(dict(name='tail',type='tail',on='spine',points=[rnd(p) for p in J['tail']]))
    for d in rg.get('chains',[]): D.append(dict(d,points=[[*p[:3],p[3] if len(p)>3 else dep(p[:3])] for p in d['points']])) # more limbs: tails, tentacles, ears
    return J,D
class Skeleton:
    def __init__(s,D):
        s.L=Sh.limbs(dict(limbs=[dict(d,stiff=.9) if d.get('type') in('arm','digit','collar') else d for d in D]));s.B=R.skeleton(s.L);s.n=len(s.B)
        s.rig=R.Rig(s.L,s.B)
        for l in s.rig.legs: # a foot is ankle, ball, toe also when the leg is very short
            if len(l.P)==5: g=s.rig.leg[l];P=l.P[:,:3];R.Chain.__init__(g,P[:3]);g.foot=P[2];g.ankle=None
        for l in s.rig.legs: # on two legs the knee bends forward, also when the leg is quite straight in the picture
            g=s.rig.leg[l]
            if s.rig.pairs!=1 or g.m!=2 or g.ankle is not None: continue
            P=l.P[:3,:3];ax=nrm_(P[2]-P[0]);k=P[1]-P[0];off=k-(k@ax)*ax;side=nrm_(np.cross(ax,[0,-1.,0]));f=nrm_(np.cross(side,ax))*1.
            if f[1]>0: f=-f
            fwd=float(off@f);l1,l2=np.linalg.norm(P[1]-P[0]),np.linalg.norm(P[2]-P[1]);h=max(fwd,.05*(l1+l2));g.n=np.cross(ax,f);g.a=A([math.asin(min(.9,h/l1)),-math.asin(min(.9,h/l2))]);g.n=nrm_(g.n)
            g.rest=float(l1*math.cos(g.a[0])+l2*math.cos(g.a[1]))
        s.X=[] # bones of our own: skirts, hair, half joints, things that ride along
def pick(L,P): return next((l for l in L if l.name==P),None)
# ---- which bones hold which place
def smoothstep(t): t=np.clip(t,0,1);return t*t*(3-2*t)
nrm_=lambda v:v/(np.linalg.norm(v)+1e-9)
def along(L,ids,n,p,sharp=1.):
    """share of every bone at free places. ids: bones that may be used"""
    W=np.zeros((len(p),n),np.float32);D=[];U=[]
    for l in L:
        d,u=l.dist(np.asarray(p,float))
        if l.type=='spine' and any(q.type=='leg' for q in L): # the hips end where the legs begin
            v=nrm_(l.P[1,:3]-l.P[0,:3]);d=np.maximum(d,(l.P[0,:3]-p)@v-.12*l.P[0,3:].min())
        D.append(d);U.append(u)
    D=A(D);m=D.min(0)
    for l,d,u in zip(L,D,U):
        tau=max(1e-4,l.blend*.30/sharp);w=np.exp(-np.minimum((d-m)/tau,40));J=l.jarc;r_=np.interp(u,l.arc,l.C[:,3:].max(1));left=w
        for k,b in enumerate(l.bones[:-1]):
            if b.id not in ids: continue
            r=np.minimum(r_*.95,.46*min(J[k+1]-J[k],J[k+2]-J[k+1])/1.);t=smoothstep((u-J[k+1])/np.maximum(2*r,1e-6)+.5)
            if l.bones[k+1].id not in ids: t=t*0
            W[:,b.id]+=left*(1-t);left=left*t
        if l.bones[-1].id in ids: W[:,l.bones[-1].id]+=left
        else:
            k=[b.id for b in l.bones if b.id in ids]
            if k: W[:,k[-1]]+=left
    return W/np.maximum(W.sum(1,keepdims=True),1e-9)
class Skin:
    """bones inside one solid, blended through its inside, so nothing leaks through the air to a neighbour"""
    def __init__(s,U,sk,ids,sc):
        s.ids=sorted(ids);L=[l for l in sk.L if any(b.id in ids for b in l.bones)];size=float((U.hi-U.lo).max());rad=float(np.median([l.P[:,3:].min(1).mean() for l in L]));h=max(size/110,min(size/36,rad*.30),.004*sc);g=Grid(U,U.lo,U.hi,h);M=g.M|(g.d<h*.9);s.cut=U.q.get('armpit')
        if s.cut: s.h=h;e,b,_=s.side(g.p);M&=~((np.abs(e)<1.3*h)&(b>0)).reshape(M.shape)
        W=along(L,ids,sk.n,g.p[M.ravel()])[:,s.ids]
        if s.cut: # below the armpit the flank belongs to the trunk and what hangs beside it to the arm
            e,b,_=s.side(g.p[M.ravel()]);t=smoothstep(b/(.09*sc));ar=np.array([any(q.id==i for l in sk.L if l.type in('arm','digit','collar') for q in l.bones) for i in s.ids]);W[:,ar]*=np.where(e<0,1-t,1)[:,None];W[:,~ar]*=np.where(e>0,1-t,1)[:,None];W/=np.maximum(W.sum(1,keepdims=True),1e-9)
        V=np.zeros((*g.n,len(s.ids)),np.float32);V[M]=W;m=M.astype(np.float32)[...,None]
        for _ in range(int(np.clip((.42*rad/h)**2*3,3,26))):
            a=V.copy();c=m.copy()
            for x in(0,1,2):
                for q in(-1,1): a+=np.roll(V,q,x);c+=np.roll(m,q,x)
            V=np.where(m>0,a/c,0)
        for _ in range(3): # a little beyond the surface
            a=np.zeros_like(V);c=np.zeros_like(m)
            for x in(0,1,2):
                for q in(-1,1): a+=np.roll(V,q,x);c+=np.roll(m,q,x)
            V=np.where(m>0,V,a/np.maximum(c,1e-6));m=np.maximum(m,(c>0).astype(np.float32))
        s.V,s.lo,s.h,s.n=V,g.lo,h,sk.n
    def side(s,p):
        """beside the cut under the arm: how far outside of it, how far below its upper end, its direction"""
        a,b=A(s.cut[0]),A(s.cut[1]);d=(b-a)/np.linalg.norm(b-a);p=A(p);x=np.abs(p[:,0])-a[0];z=p[:,2]-a[1];n=A([-d[1],d[0]]);return x*n[0]+z*n[1],x*d[0]+z*d[1],n
    def __call__(s,p):
        if s.cut: # a place next to the cut asks a little further inside its own side
            p=A(p).copy();e,b,n=s.side(p);k=np.where(e<0,-1,1)*np.maximum(0,2.3*s.h-np.abs(e))*smoothstep(b/(3*s.h)+.5);p[:,0]+=k*n[0]*np.sign(p[:,0]);p[:,2]+=k*n[1]
        q=(A(p)-s.lo)/s.h;q=np.clip(q,0,A(s.V.shape[:3])-1.001);i=q.astype(int);t=q-i;o=np.zeros((len(q),len(s.ids)),np.float32)
        for a in(0,1):
            for b in(0,1):
                for c in(0,1): w=(t[:,0] if a else 1-t[:,0])*(t[:,1] if b else 1-t[:,1])*(t[:,2] if c else 1-t[:,2]);o+=w[:,None]*s.V[i[:,0]+a,i[:,1]+b,i[:,2]+c]
        W=np.zeros((len(q),s.n),np.float32);W[:,s.ids]=o;bad=o.sum(1)<.05
        return W/np.maximum(W.sum(1,keepdims=True),1e-6)
def onto(U,p,n=4):
    """the nearest place on a piece"""
    p=A(p)
    for _ in range(n): d=U(p);p=p-d[:,None]*S.grad(U,p,.003)*.95
    return p
class Hair:
    """one row of bones through a long lock: ponytail, beard, plait. Found from the shape: from where it touches the body to its far end"""
    @staticmethod
    def find(U,skin,sc,n=None):
        h=max(float((U.hi-U.lo).max())/40,.004*sc);g=Grid(U,U.lo,U.hi,h);M=g.M
        if M.sum()<30: return None
        d=np.full(M.shape,9.,np.float32);d[M]=skin(g.p[M.ravel()]);sd=M&(d<max(.012*sc,float(np.quantile(d[M],.03))));G=spread_(M,sd,h);ok=M&(G<1e8);far=float(np.quantile(G[ok],.995));out=float(np.quantile(d[ok],.99))
        if out<.10*sc or far<.12*sc: return None
        n=n or int(np.clip(round(far/(.10*sc)),2,4));P=[]
        for a in np.linspace(0,far,n+1): b=ok&(np.abs(G-a)<far*.10+h);P.append(g.X[b].mean(0) if b.any() else P[-1])
        P=A(P);P[-1]+=(P[-1]-P[-2])*.25;return [[*map(float,p),max(h,float(-U(A([p]))[0]))] for p in P]
class Skirt:
    """rows of bones round the hips, from the belt to the hem. They hang by themselves and the legs push them"""
    def __init__(s,V,sk,sc,top,cols=14,rows=3,form=None):
        s.top=top;s.tab=None;V0=V
        if form is not None: # the hidden form gives the middle at every height and the shape where the cloth is open
            g=np.array([[z,*((form[k].min(0)+form[k].max(0))/2)[:2]] for z in np.linspace(form[:,2].min(),form[:,2].max(),14) for k in[np.abs(form[:,2]-z)<.03*sc] if k.sum()>8])
            if len(g)>2: s.tab=g;V=form[form[:,2]<top+.05*sc]
        s.c=[float((np.quantile(V[:,i],.02)+np.quantile(V[:,i],.98))/2) for i in(0,1)];s.C,s.m=cols,rows;x,y=(V[:,:2]-s.mid(V[:,2])).T;s.ax=float(np.ptp(np.quantile(x,[.02,.98]))/max(1e-6,np.ptp(np.quantile(y,[.02,.98]))));a=np.arctan2(x/s.ax,-y);r=np.hypot(x,y);x_,y_=(V0[:,:2]-s.mid(V0[:,2])).T;a_=np.arctan2(x_/s.ax,-y_);bot=np.array([np.quantile(V0[:,2][s.gap(a_,j)<.7],.01) if (s.gap(a_,j)<.7).sum()>8 else V0[:,2].min() for j in range(cols)]);bot=np.minimum(bot,top-.12*sc);s.bot=bot;s.P=np.zeros((cols,rows+1,3));s.on=np.array([(s.gap(a_,j)<.5).sum()>3 for j in range(cols)])
        for j in range(cols):
            t=2*math.pi*j/cols;d=A([math.sin(t)*s.ax,-math.cos(t)]);d/=np.linalg.norm(d)
            for k in range(rows+1):
                z=top+(bot[j]-top)*k/rows
                for w in(.06,.12,.3,9): q=(s.gap(a,j)<.6)&(np.abs(V[:,2]-z)<w*sc); 
                q=next((q for w in(.05,.1,.2,.4,9) for q in[(s.gap(a,j)<(.6 if w<.4 else 9))&(np.abs(V[:,2]-z)<w*sc)] if q.sum()>4),np.ones(len(V),bool));ro=float(np.median(r[q]));m_=s.mid(np.array([z]))[0];s.P[j,k]=[m_[0]+d[0]*ro,m_[1]+d[1]*ro,z]
        s.parent=sk.L[0].bones[0];s.bones=[]
        for j in range(cols):
            p=s.parent
            for k in range(rows): b=R.Bone(f'skirt {j+1} {k+1}',s.P[j,k],s.P[j,k+1],p);b.id=sk.n+len(sk.X);sk.X.append(b);s.bones.append(b);p=b
        s.first=s.bones[0].id
    def mid(s,z): return np.stack([np.interp(z,s.tab[:,0],s.tab[:,i]) for i in(1,2)],1) if s.tab is not None else np.tile(A(s.c),(len(z),1))
    def gap(s,a,j): return np.abs((a*s.C/(2*math.pi)-j+s.C/2)%s.C-s.C/2)
    def share(s,p,n):
        """bones of places on the skirt, and how much they belong to it (0 at the belt)"""
        W=np.zeros((len(p),n),np.float32);q=np.asarray(p,float)[:,:2]-s.mid(np.asarray(p,float)[:,2]);a=np.arctan2(q[:,0]/s.ax,-q[:,1])*s.C/(2*math.pi)%s.C;j=a.astype(int)%s.C;t=a-np.floor(a);i=np.arange(len(p))
        for jj,w in((j,1-t),((j+1)%s.C,t)):
            u=np.clip((s.top-p[:,2])/(s.top-s.bot[jj]),0,1)*s.m-.5;u=np.clip(u,0,s.m-1);k=np.minimum(u.astype(int),s.m-2);f=smoothstep(u-k);W[i,s.first+jj*s.m+k]+=w*(1-f);W[i,s.first+jj*s.m+k+1]+=w*f
        return W,smoothstep((s.top+.01-p[:,2])/(.05*(s.top-s.bot.min())/.35))
import re
def nearest_(L,F,p): return min(L,key=lambda m:float(np.mean(F.F[m](A(p)))))
class Binding:
    """every piece -> its bones"""
    def __init__(s,F,js,sk,say=print):
        s.F,s.js,s.sk=F,js,sk;s.stiff=stiff(F,js);s.sc=js.get('scale',2.)/2;s.fn={};s.kind={};s.fixed={};s.skirt=None;own=js.get('rig',{}).get('pieces',{});legs=sk.rig.legs;th=[l.bones[0].id for l in legs];kn=min((l.P[1,2] for l in legs),default=0);hp=max((l.P[0,2] for l in legs),default=0);trunk=[l for l in sk.L if l.type in('spine','neck','head')];want=[]
        names=[n for n in F.F if n!='self'];sup={n:[m for m in supports(F.F[n].q) if m in F.F] for n in names};inn={}
        for n in names: # which bones run through it
            U=F.F[n];o=set()
            for b in sk.B[1:]:
                p=b.a+(b.b-b.a)*np.linspace(.04,.96,12)[:,None]
                if ((p>U.lo)&(p<U.hi)).all(1).any() and (U(A(p))<0).mean()>=.3: o.add(b.id)
            inn[n]=o
        hang={n:l for l in sk.L if l.d.get('of') for n in ([l.d['of']] if isinstance(l.d['of'],str) else l.d['of'])};s.crown=next((b.id for l in sk.L if l.type=='head' for b in l.bones[:1]),None);zn=next((l.P[0,2] for l in sk.L if l.type=='neck'),9.);s.heads=set()
        for n in names:
            U=F.F[n];o=inn[n];w=own.get(n) or own.get(re.sub(r'( R)?( \d+)?$','',n)) or U.q.get('moves');lk=like(js,U);size=float((U.hi-U.lo).max());hid=bool(U.q.get('hidden'))
            if n in hang: s.kind[n]='hair';continue
            if w is None and s.crown is not None and ONHEAD.search(re.sub(r'( R)?( \d+)?$','',n)) and (U.hi[2]>zn or n.startswith('beard')) and not (lk in HAIRY and sup[n]) and not hid: s.kind[n]='rigid';s.heads.add(n);continue
            both=len([i for i in th if i in o])>1 and float(U(A([[0,U.lo[1]*.5+U.hi[1]*.5,kn*.6+hp*.4]]))[0])<0
            new_=[i for i in o if not any(i in inn[m] for m in sup[n])]
            if s.stiff and w is None and not sup[n]: w='rigid'
            if w is None and sup[n] and not hid and lk not in HAIRY+HARD and ARM.search(re.sub(r'( R)?( \d+)?$','',n)) and new_: w='skin'
            if w is None:
                if both and (hid or re.search('skirt|robe|dress|coat|apron|tunic|cape|cloak|poncho|gown|kilt|tabard|hauberk|mail|gambeson|kaftan',n)): w='skirt'
                elif sup[n] and not hid: w='rigid' if lk in HARD or size<.05*s.sc or U.q['shapes'][0].get('type') in('stud',) else 'worn'
                elif o and lk not in HAIRY and not NAIL.search(n) and (lk not in HARD or hid): w='skin'
                else: w='worn' if lk in HAIRY or (lk not in HARD and size>.5*s.sc) else 'rigid'
            s.kind[n]=w
        say(f'  kinds: '+'; '.join(f'{k}: '+', '.join(n for n in names if s.kind[n]==k and not n.endswith(' R'))[:300] for k in dict.fromkeys(s.kind.values())))
        s.top=hp+.14*s.sc;s.trunk=trunk;tb=[b.id for l in trunk for b in l.bones]
        FOOT=re.compile('(left_?|right_?|l_|r_)?(foot|feet|paw|boot|shoe|sole|toes?|hoof)');low={}
        def short(n): # a foot that ends at the ankle
            if n not in low:
                g=Grid(F.F[n],F.F[n].lo,F.F[n].hi,.02*s.sc);l=next((l for l in sk.L if l.type=='leg' and len(l.P)>3),None);low[n]=bool(FOOT.match(n) and l is not None and g.M.any() and g.X[g.M][:,2].max()<1.6*l.P[2,2])
            return low[n]
        def skin(n):
            o=set(inn[n])
            for b in [b for b in sk.B if b.id in inn[n]]: # and the two before the first, so seams between pieces agree
                q=b.parent;k=0
                while q is not None and q.parent is not None and k<2: o.add(q.id);q=q.parent;k+=1
            bn=re.sub(r'( R)?( \d+)?$','',n)
            if re.match('(left_?|right_?|l_|r_)?(hand|glove|fist|wrist|forearm)',bn): # a hand hanging beside the body has nothing to do with it
                far={b.id for l in sk.L if l.type in('spine','neck','head','collar','leg') for b in l.bones};o=(o-far) or o
            if re.match('(left_?|right_?|l_|r_)?(foot|feet|paw|boot|shoe|sole|toes?|hoof)',bn) and any(b.id in o for l in sk.L if l.type=='leg' for b in l.bones): # and a wide foot nothing with the belly above it
                far={b.id for l in sk.L if l.type in('spine','neck','head','collar','arm','digit') for b in l.bones};o=(o-far) or o
                for l in sk.L: # a foot that ends at the ankle turns as a whole, or its heel stays with the shin
                    if l.type=='leg' and short(n): o=(o-{b.id for b in l.bones[:2]}) or o
            f=Skin(F.F[n],sk,o,s.sc)
            nk=next((l for l in sk.L if l.type=='neck'),None)
            if s.crown is not None and nk is not None and re.match('head|face|skull',bn) and len(inn[n]&{b.id for l in sk.L if l.type=='spine' for b in l.bones})<2: # the whole face is stiff; only the neck bends, or ears and moustache come off the skin
                z0,z1=nk.P[0,2],nk.P[-1,2];ni=[b.id for b in nk.bones]
                def f(p,g=f):
                    W=g(p);t=smoothstep((np.asarray(p,float)[:,2]-(z0+.05*(z1-z0)))/max(.02*s.sc,.45*(z1-z0)));d=W[:,ni].sum(1)*t;W[:,ni]*=(1-t)[:,None];W[:,s.crown]+=d;return W
            ft=[m for m in names if m!=n and s.kind[m]=='skin' and FOOT.match(m) and short(m)] if not FOOT.match(bn) and any(b.id in o for l in sk.L if l.type=='leg' for b in l.bones) else []
            if ft: # what of a leg is hidden in a short foot goes with the foot, or it comes through the sole
                def f(p,g=f):
                    W=g(p)
                    for m in ft:
                        d=-np.asarray(F.F[m](np.asarray(p,np.float32)));t=smoothstep((d+.012*s.sc)/(.03*s.sc));i=t>0
                        if i.any(): Wb=put(m)(np.asarray(p)[i]);W[i]=W[i]*(1-t[i])[:,None]+Wb[:,:W.shape[1]]*t[i][:,None]
                    return W
            sl=[m for m in names if re.match('(upper|fore)?_?sleeve',m) and m.endswith(' R')==n.endswith(' R') and s.kind[m]=='skin'] if re.match('(left_?|right_?|l_|r_)?(hand|glove|wrist|forearm|arm)',bn) else []
            if sl: # what of an arm is hidden in its sleeve goes with the sleeve
                def f(p,g=f,F_=F.F[sl[0]],m=sl[0]):
                    W=g(p);d=-np.asarray(F_(np.asarray(p,np.float32)));t=smoothstep((d-.004*s.sc)/(.02*s.sc));i=t>0
                    if i.any(): Wb=put(m)(onto(F_,p[i]));W[i]=W[i]*(1-t[i])[:,None]+Wb[:,:W.shape[1]]*t[i][:,None]
                    return W
            if re.match('sleeve|cuff',bn): # the open end of a sleeve goes all the way with the forearm, or the hand leaves it
                U=F.F[n];side=1 if U.lo[0]+U.hi[0]>0 else -1;l=next((l for l in sk.L if l.type=='arm' and l.side*side>0),None)
                if l is not None and len(l.bones)>2:
                    k=[b.id for b in l.bones];i=max(range(len(k)-1),key=lambda i:(np.linalg.norm(l.bones[i].b-l.bones[i].a) if i in(len(k)-2,) else 0));up,fo,ha=k[i-1],k[i],k[i+1];b=l.bones[i];d=norm(A(b.b-b.a));L_=np.linalg.norm(b.b-b.a);v,_=S.mesh(U,U.lo,U.hi,.02*s.sc);e=float(np.quantile((v-b.a)@d,.985)) if len(v) else 0.;w=max(.03*s.sc,min(.55*L_,.75*e))
                    if e>.03*s.sc:
                        def f(p,g=f):
                            W=g(p);t=smoothstep(((np.asarray(p,float)-b.a)@d-(e-w-.02*s.sc))/w)
                            for q in(up,ha): W[:,fo]+=W[:,q]*t;W[:,q]*=1-t
                            return W
                    f0=f;bd=[m for m in names if s.kind[m]=='skin' and not F.F[m].q.get('hidden') and re.match('jacket|coat|shirt|torso|body|trunk|tunic|vest|robe',m)]
                    if bd: # what of a sleeve is hidden in the coat goes with the coat, or it comes through at the chest
                        def f(p,g=f0,F_=F.F[bd[0]],m=bd[0]):
                            W=g(p);d=-np.asarray(F_(np.asarray(p,np.float32)));t=smoothstep((d-.006*s.sc)/(.055*s.sc));i=t>0
                            if i.any(): Wb=put(m)(onto(F_,p[i]));W[i]=W[i]*(1-t[i])[:,None]+Wb[:,:W.shape[1]]*t[i][:,None]
                            return W
            return f
        base=[n for n in names if s.kind[n]=='skin' and not F.F[n].q.get('hidden')];s.base=base;soft=[n for n in names if s.kind[n]=='skin' and not F.F[n].q.get('hidden')]
        n0=[None]
        def nearest(L,p): # the piece among L that is nearest to a set of places
            return min(L or [m for m in names if m!=n0[0] and s.kind[m]!='rigid'] or names[:1],key=lambda m:float(np.mean(F.F[m](p))))
        def put(n):
            if n in s.fn: return s.fn[n]
            U=F.F[n];k=s.kind[n]
            if k=='skin': f=skin(n)
            elif k=='hair':
                l=hang[n];par=l.par;ids=[b.id for b in l.bones]
                def f(p,l=l,par=par,ids=ids): W=along([l],ids,sk.n,p);_,u=l.dist(np.asarray(p,float));t=smoothstep(u/(.30*l.len))[:,None];W=W*t;W[:,par.id]+=1-t[:,0];return W
            elif k=='skirt':
                s.skirts=getattr(s,'skirts',[])+[n]
                def f(p): return s.cloth(p,tb)
            else:
                L=[m for m in sup[n]] if sup[n] and k!='free' else None
                def f(p,n=n,L=L):
                    q=L or [nearest([m for m in soft if m!=n],p[::max(1,len(p)//200)])]
                    if len(q)==1: return put(q[0])(onto(F.F[q[0]],p))
                    d=np.stack([F.F[m](p) for m in q],1).argmin(1);W=np.zeros((len(p),s.total),np.float32)
                    for i,m in enumerate(q):
                        g=d==i
                        if g.any(): w=put(m)(onto(F.F[m],p[g]));W[g,:w.shape[1]]=w
                    return W
            s.fn[n]=f;return f
        s.put=put;s.sup=sup;s.inn=inn;s.names=names;s.total=sk.n
    def cloth(s,p,tb):
        W=along(s.trunk,tb,s.sk.n,p);W=np.pad(W,((0,0),(0,s.total-s.sk.n)))
        if s.skirt: C,t=s.skirt.share(p,s.total);W=W*(1-t)[:,None]+C*t[:,None]
        return W
    def within(s,n):
        """the bone that runs through a hard part, or the one nearest to its middle. How much of the part it fills"""
        U=s.F.F[n];lo,hi=box(s.F,n) if not n.endswith(' R') else (lambda b:(b[0]*0+[-b[1][0],b[0][1],b[0][2]],b[1]*0+[-b[0][0],b[1][1],b[1][2]]))(box(s.F,n[:-2]));d=hi-lo;best=None;c=(lo+hi)/2;co=next((b.id for l in s.sk.L if l.type=='collar' and l.side*c[0]>0 for b in l.bones[:1]),None)
        if s.stiff and re.match('shoulder',n) and co is not None: return co,1. # the shoulder block stays, the arm turns under it
        if s.stiff:
            g=[b for l in s.sk.L if l.type=='leg' and l.side*c[0]>0 for b in l.bones]
            if len(g)>2 and re.match('sole|boot(?!top)|shoe|foot|toe|heel',n): return g[2].id,1. # a foot of blocks is one thing
            if re.match('strap|belt|pack|bag|pocket|chest|belly|trunk|torso|body',n): t=[b for l in s.sk.L if l.type=='spine' for b in l.bones];return (min(t,key=lambda b:abs((b.a[2]+b.b[2])/2-c[2])) if n.startswith('belt') or len(t)<2 or hi[2]<t[0].b[2] else t[-1]).id,1. # chest, belly, straps and pack are one block, or gaps open between them
        for b in s.sk.B[1:]:
            t=np.linspace(0,1,40)[:,None];p=b.a+(b.b-b.a)*t;i=((p>lo)&(p<hi)).all(1);l=i.mean()*np.linalg.norm(b.b-b.a)/max(1e-6,float(d.max()))
            if l>0 and (best is None or l>best[1]): best=(b.id,float(l))
        if best is None or best[1]<.12:
            if not s.stiff: return best
            q=[(float(np.linalg.norm(c-(b.a+(b.b-b.a)*np.clip((c-b.a)@(b.b-b.a)/max(1e-9,(b.b-b.a)@(b.b-b.a)),0,1)))),b.id) for b in s.sk.B[1:] if b.limb.side*c[0]>=-1e-6 or not b.limb.side];return min(q)[1],0.
        return best
    def rooted(s,n,k):
        """does it lie, over any number of steps, on a piece of this kind?"""
        return s.kind.get(n)==k or any(s.rooted(m,k) for m in s.sup.get(n,[]))
    def all(s,P,say=print):
        """P: light pieces. Gives the weights of all their points, one table for the whole figure"""
        F,sk=s.F,s.sk;V=[p['v'][p['v'][:,2]<s.top] for p in P if s.rooted(p['name'],'skirt')];V=[v for v in V if len(v)]
        if V and sk.rig.legs and not s.skirt: 
            fm=[F.F[n] for n in s.names if s.kind[n]=='skirt' and F.F[n].q.get('hidden')];s.skirt=Skirt(np.concatenate(V),sk,s.sc,s.top,form=S.mesh(fm[0],fm[0].lo,fm[0].hi,.016*s.sc)[0] if fm else None)
        first=not hasattr(s,'const');s.total=sk.n+len(sk.X) if first else s.total;T0=s.total;o=[];s.const=const={k:np.pad(w,(0,s.total-len(w))) for k,w in getattr(s,'const',{}).items()}
        pair={}
        def rigid(n,v):
            # parts of one thing keep together: the plates of a shoulder pad, the parts of a pair of glasses
            bn=re.sub(r'( R)?( \d+)?$','',n);g='glasses' if re.match('rim|temple|glass|lens|bridge|spectacle|goggle|frame',bn) else (re.sub(r'\d+$','',bn),n.endswith(' R'),tuple(s.sup.get(n,[]))) if s.sup.get(n) and re.search('pad|plate|pauldron|armou?r',bn) and not re.search('stud|rivet|nail',bn) else None
            if g is None: return rigid_(n,v)
            if g not in pair: pair[g]=rigid_(n,v)
            const[n]=pair[g];return pair[g]
        def rigid_(n,v):
            if n in s.heads:
                w=np.zeros(s.total,np.float32);w[s.crown]=1;sp={b.id for l in sk.L if l.type=='spine' for b in l.bones};one=next((m for m in s.names if s.kind[m]=='skin' and not F.F[m].q.get('hidden') and s.crown in s.inn[m] and len(sp&s.inn[m])>1),None)
                if one: W=s.put(one)(onto(F.F[one],v[::max(1,len(v)//400)]));w=np.pad(W,((0,0),(0,s.total-W.shape[1]))).mean(0);w[w<.04]=0;w/=w.sum() # head and body are one piece: the face goes with the skin it sits on, or the tongue leaves the mouth
                const[n]=w;return w
            for m in s.sup.get(n,[]):
                if s.kind[m]=='rigid': return const[m] if m in const else rigid(m,F.F[m].lo[None]*.5+F.F[m].hi[None]*.5)
            if not s.stiff and not s.sup.get(n) and re.match('cuff|sleeve_?end',n): # the turned-up end of a sleeve goes with the forearm, like the sleeve there
                l=next((l for l in sk.L if l.type=='arm' and l.side*float(np.mean(v[:,0]))>0 and len(l.bones)>2),None)
                if l is not None: w=np.zeros(s.total,np.float32);w[max(l.bones[:-1],key=lambda b:(b.i==len(l.bones)-2)).id]=1;const[n]=w;return w
            if not s.sup.get(n):
                b=s.within(n)
                if b is not None and (s.stiff or b[1]>.45): w=np.zeros(s.total,np.float32);w[b[0]]=1;const[n]=w;return w
            W=s.put(n)(v);W=np.pad(W,((0,0),(0,s.total-W.shape[1])));w=W.mean(0);w[w<.06]=0;w/=w.sum()
            a_=[b.id for l in sk.L if l.type=='arm' for b in l.bones[:1]]
            if a_ and w[a_].max()>.2 and w[a_].max()<.8: w[a_]*=.95;w/=w.sum() # a shoulder plate turns with the arm for about half
            if w.max()>.80: w=(np.arange(len(w))==w.argmax()).astype(np.float32)
            const[n]=w;return w
        ride=[]
        for p in P:
            n=p['name'];v=A(p['v'])
            if s.kind[n]=='rigid' and 'rests' in F.F[n].q and len(s.sup[n])>1: # emblems on several things: each goes with the one it sits on
                W=np.zeros((len(v),s.total),np.float32)
                for i in islands(len(v),p['f']): m=nearest_(s.sup[n],F,v[i]);w=const[m] if m in const else rigid(m,A(next(q['v'] for q in P if q['name']==m))) if s.kind[m]=='rigid' else np.pad(q_:=s.put(m)(onto(F.F[m],v[i])),((0,0),(0,s.total-q_.shape[1]))).mean(0);W[i]=w
                o.append(W);continue
            if s.kind[n]=='rigid':
                w=const[n] if n in const else rigid(n,v);W=np.tile(w,(len(v),1));I=islands(len(v),p['f']) if not any(s.kind[m]=='rigid' for m in s.sup.get(n,[])) and not any(c.get('type')=='wear' for c in F.F[n].q['shapes']) else [np.arange(len(v))]
                if len(I)>1:
                    ws=[rigid(n,v[i]) for i in I];const[n]=w
                    if max(np.abs(q-w).max() for q in ws)>.25: # claws on different fingers: each follows its own
                        for i,q in zip(I,ws): W[i]=q
                        o.append(W);continue
                if w.max()<.999 and np.ptp(v,axis=0).max()>.10*s.sc: ride.append((n,w,v.mean(0),len(o)))
            else:
                W=s.put(n)(v);W=np.pad(W,((0,0),(0,s.total-W.shape[1])))
                if s.rooted(n,'skirt') and np.ptp(v,axis=0).max()<.34*s.sc: th=max([c.get('thick',0) for c in F.F[n].q['shapes']]);W=W*(1-min(.92,.55+th*8))+W.mean(0)*min(.92,.55+th*8) # a pouch keeps its shape
            o.append(W)
        for i,p in enumerate(P): # a place that no bone reaches takes the bones of its neighbour
            W=o[i];z=W.sum(1)<1e-4
            if z.any():
                g=np.where(~z)[0]
                if not len(g): W[:]=0;W[:,(s.within(p['name']) or (1,0))[0]]=1;continue
                v=p['v'];g=g[::max(1,len(g)//3000)];b=np.where(z)[0]
                for a in range(0,len(b),500): W[b[a:a+500]]=W[g[((v[b[a:a+500],None]-v[g][None])**2).sum(2).argmin(1)]]
        # large hard things between two bones get a bone of their own that rides along without bending
        if first: s.riders=[];s.rides={};k=s.total
        for n,w,c,i in ride:
            if not first:
                if n in s.rides: o[i]=(s.rides[n].id,len(o[i]))
                continue
            same=next((r for r in s.riders if np.abs(r[1]-w).max()<1e-4),None)
            if same is None: b=R.Bone(f'ride {n}',c,c+[0,0,.05*s.sc],sk.all()[int(w.argmax())]);b.id=k;k+=1;sk.X.append(b);same=(b,w,c);s.riders.append(same)
            s.rides[n]=same[0];o[i]=(same[0].id,len(o[i]))
        for i,p in enumerate(P): # studs on such a plate go with it
            q=next((m for m in s.sup.get(p['name'],[]) if m in s.rides),None)
            if q and s.kind[p['name']]=='rigid' and s.kind[q]=='rigid' and p['name'] not in s.rides: o[i]=(s.rides[q].id,len(p['v']))
        at={p['name']:i for i,p in enumerate(P)}
        for i,p in enumerate(P): # small hard things on hanging cloth move exactly like the spot they sit on (a pocket that keeps its shape has other weights than the cloth behind it)
            n=p['name'];L=[at[m] for m in s.sup.get(n,[]) if m in at and s.kind[m]!='rigid' and not isinstance(o[at[m]],tuple)]
            if isinstance(o[i],tuple) or s.kind[n]!='rigid' or not L or not s.rooted(n,'skirt'): continue
            U=np.concatenate([P[j]['v'] for j in L]).astype(float);UW=np.concatenate([o[j] for j in L]);of=np.cumsum([0]+[len(P[j]['v']) for j in L]);UF=np.concatenate([P[j]['f']+q for j,q in zip(L,of)]);tr=BVHTree.FromPolygons(U.tolist(),UF.tolist(),all_triangles=True)
            for g in islands(len(p['v']),p['f']):
                v=p['v'][g]
                if np.ptp(v,axis=0).max()<.10*s.sc: # the triangle under it says how it moves; its corners can be far away
                    x,_,j,_=tr.find_nearest(v.mean(0).tolist());t=UF[j];q=np.linalg.lstsq(np.r_[U[t].T,[[1,1,1]]],np.r_[np.array(x),1],rcond=None)[0];q=np.clip(q,0,1);o[i][g]=(UW[t]*q[:,None]).sum(0)/q.sum()
        for i,p in enumerate(P): # near the floor the body has no say over the feet
            if isinstance(o[i],tuple) or s.kind[p['name']]=='skirt' or s.rooted(p['name'],'skirt'): continue
            W=o[i];v=p['v'];lg=[l for l in sk.L if l.type=='leg']
            for l in lg:
                li=[b.id for q in sk.L if q is l or q.on is l for b in q.bones];g=W[:,li].sum(1)>.05
                if not g.any(): continue
                za,zh=l.P[2,2] if len(l.P)>3 else l.P[-1,2],l.P[0,2];t=smoothstep((v[g,2]-za*1.05)/max(1e-6,(zh-za)*.6));tr=[b.id for q in sk.L if q.type in('spine','collar','neck','head','arm') for b in q.bones];X_=W[g];X_[:,tr]*=t[:,None];X_/=np.maximum(X_.sum(1,keepdims=True),1e-9);W[g]=X_
        T=k if first else T0;o=[np.pad(W,((0,0),(0,T-W.shape[1]))) if not isinstance(W,tuple) else np.eye(1,T,W[0],dtype=np.float32).repeat(W[1],0) for W in o];s.total=T;return np.concatenate(o)
Skeleton.all=lambda s:s.B+s.X
class Few:
    """what the movements need to know of a Binding, small enough to keep in a file"""
    def __init__(s,b): s.riders,s.skirt,s.total,s.stiff=b.riders,b.skirt,b.total,b.stiff
def islands(n,f):
    """loose parts of a mesh"""
    L=np.arange(n)
    while True:
        m=L[f].min(1);K=L.copy();np.minimum.at(K,f.ravel(),np.repeat(m,3));K=K[K]
        if (K==L).all(): break
        L=K
    return [np.where(L==u)[0] for u in np.unique(L)]
class Halves:
    """a bone at every big joint that turns half as far as the joint: keeps shoulders, elbows, hips and knees full when they bend"""
    def __init__(s,sk):
        s.J=[]
        for l in sk.L:
            if l.type not in('arm','leg'): continue
            b=l.bones
            def new(n,a,c): x=R.Bone(f'half {n}{l.name[-2:]}',c.a,c.a*.8+c.b*.2,a[0]);x.id=sk.n+len(sk.X);sk.X.append(x);s.J.append((x,[q.id for q in a],c.id))
            if l.type=='arm':
                sp=[l.par];q=l.par.parent
                while q is not None and q.parent is not None: sp.append(q);q=q.parent
                new('shoulder',sp,b[0]);new('elbow',[b[0]],b[1])
            else: new('hip',[l.par],b[0]);new('knee',[b[0]],b[1])
    def fit(s,sk): pass
    def share(s,W,T):
        W=np.pad(W,((0,0),(0,T-W.shape[1])))
        for x,a,c in s.J:
            wa=W[:,a].sum(1);wc=W[:,c]*1.;S_=wa+wc;g=(wa>.004)&(wc>.004);t=np.where(g,wc/np.maximum(S_,1e-9),0);h=np.where(g,(1-np.abs(2*t-1)),0);na=np.where(g,np.clip(1-2*t,0,1),0);nc=np.where(g,np.clip(2*t-1,0,1),0)
            W[g]=np.where(np.isin(np.arange(T),a)[None],W[g]*(na*S_/np.maximum(wa,1e-9))[g,None],W[g]);W[g,c]=(nc*S_)[g];W[g,x.id]+=(h*S_)[g]
        return W
def top4(W): k=np.argpartition(-W,3,1)[:,:4];w=np.take_along_axis(W,k,1);o=np.argsort(-w,1);k=np.take_along_axis(k,o,1);w=np.take_along_axis(w,o,1);return k,w/np.maximum(w.sum(1,keepdims=True),1e-9)
