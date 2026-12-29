"""Actions on two legs (hit, smash, roar) with the weight in the legs and hips, and the settings of a character for every action."""
import numpy as np,math
from bones import R
from moves_walk import settings,clearance
curve,bump,go_=R.curve,R.bump,R.go_
BLOCK=.78 # blocks cut into each other when an elbow bends further than about 45 degrees
def big(s): return R.big(s,.85,1.35)
def swing(m):
    """a blow with the right hand: sinks and turns away on the back leg, the left foot steps in, hips turn first, then chest, then arm; the arm runs out over the front leg"""
    s=m.s;T=1.45*big(s)
    def fn(t):
        w=curve(t,[(0,0),(.27,-1),(.34,-1.05),(.46,1),(.56,1.1),(.70,.8),(1,0)]);h=curve(t,[(0,0),(.25,-1),(.31,-1),(.41,1),(.62,.9),(1,0)]);go=go_(t,.27,.40)*(1-go_(t,.76,.92));pre=bump(t,.0,.40);L={}
        for l in s.legs: L[l]=((.07*go,-.42*go,.10*bump(t,.27,.40)+.06*bump(t,.76,.92)),0,None,0) if l.side>=0 else ((0,.0,0),0,None,.55*bump(t,.34,.92))
        def arm(l,q):
            if q<0: return curve(t,[(0,0),(.27,.80),(.34,.75),(.43,-1.40),(.52,-1.65),(.72,-.9),(1,0)]),curve(t,[(0,.2),(.27,1.75),(.35,1.6),(.44,.20),(.56,.40),(.76,.6),(1,.2)]),curve(t,[(0,.06),(.27,.65),(.38,.55),(.46,.05),(.56,-.25),(1,.06)])
            return curve(t,[(0,0),(.27,-.95),(.34,-.9),(.46,.45),(.70,.3),(1,0)]),curve(t,[(0,.2),(.27,.9),(.46,1.2),(1,.2)]),.12
        return dict(hx=-.07*pre+.04*go,hy=.12*pre-.27*go,hz=-.13*pre-.13*go,hyaw=.32*h,yaw=.48*w,roll=.08*w,pit=.06*go,flex=.24*go-.08*pre,nyaw=-.55*w-.24*h,head=.05*go,jaw=.35*bump(t,.34,.62),arms=arm,legs=L)
    return R.act(s,'attack',T,fn)
def smash(m):
    """both fists: a deep bend to gather, up on the toes with the chest open, then a step and the whole weight falls with the fists to the floor; it stays there a moment"""
    s=m.s;T=2.4*big(s)
    def fn(t):
        up=curve(t,[(0,0),(.09,-.12),(.33,1),(.40,1.04),(.485,-.2),(.62,-.18),(.86,0),(1,0)]);dn=curve(t,[(.39,0),(.485,1),(.52,1.06),(.62,1),(.88,0),(1,0)]);go=go_(t,.36,.47)*(1-go_(t,.80,.92));pre=bump(t,0,.26);u=max(0,up);L={}
        for l in s.legs: L[l]=((.05*go,-.40*go,.13*bump(t,.36,.47)+.07*bump(t,.80,.92)),0,None,.35*u*(1-go)) if l.side>=0 else ((-.05*go,0,0),0,None,.35*u*(1-go)+.55*dn)
        arm=lambda l,q:(-2.2*curve(t-(0 if q>=0 else .012),[(0,0),(.09,-.12),(.33,1),(.41,1.03),(.485,.38),(.62,.33),(.90,0),(1,0)]),.25+1.0*bump(t,.10,.46)+.05*dn,.10+.18*u-.08*dn)
        return dict(hy=.06*pre+.08*u-.24*dn,hz=-.17*pre+.02*u-.36*dn,pit=.10*pre-.08*u+.34*dn,flex=.18*pre-.26*u+.62*dn,head=-.05*pre+.02*u+.36*dn,jaw=.55*curve(t,[(.30,0),(.42,1),(.52,.8),(.66,0)]),arms=arm,legs=L,soft=.4)
    return R.act(s,'attack',T,fn)
def roar(m):
    """draws breath with bent knees and fists before the chest, then plants the feet wide, opens chest and arms and throws the voice forward; a second push, then it dies away"""
    s=m.s;T=2.9*big(s)
    def fn(t):
        i=curve(t,[(0,0),(.20,1),(.26,1),(.34,0),(1,0)]);k=curve(t,[(.25,0),(.36,1.08),(.43,1),(.56,.88),(.66,1.05),(.80,.8),(.95,0),(1,0)]);o=curve(t,[(0,0),(.12,.10),(.22,.16),(.33,1),(.55,.82),(.66,1),(.80,.55),(.90,.04),(1,0)]);st=go_(t,.25,.35)*(1-go_(t,.84,.96));lf=bump(t,.25,.35)+.6*bump(t,.84,.96);tr=.012*math.sin(2*math.pi*t*T*9)*max(0,k)*o;L={}
        for l in s.legs: L[l]=((.14*(l.side or 1)*st,.10*st if l.side<0 else -.10*st,.09*lf if l.side<0 else 0),0,None,0) if l.side<0 else ((.10*st*go_(t,.25,.45),-.04*st,.0),0,None,0)
        return dict(hz=-.13*i-.15*k,hy=.08*i-.09*k,pit=.05*i+.10*k,flex=.16*i-.06*k,head=-.12*i+.12*k+tr,neck=-.05*i+.02*k,nyaw=.12*math.sin(2*math.pi*(t-.34)/.62)*max(0,k),yaw=.06*math.sin(2*math.pi*(t-.34)/.62)*max(0,k),jaw=.70*o+tr*2,soft=.35,arms=lambda l,q:(-.55*i+.40*k,1.25*i+.70*k+.05,.12+.10*i+.55*k),legs=L)
    return R.act(s,'roar',T,fn)
ACTS=dict(swing=swing,smash=smash,roar=roar)
def tuned(m,name,plain):
    """R.act with the settings of this character"""
    K=settings(m.tune,name);sc=K['size'];out=math.radians(K['arms_out']);eb=math.radians(K['elbows']);H=m.s.H;hip=float(np.mean([abs(m.s.leg[l].foot[0]) for l in m.s.legs]))/H if m.s.legs else 0
    rm=min(clearance(m).values()) if m.s.legs and all(len(l.bones)>2 for l in m.s.legs) else 9.;lim=.6*rm/H if rm<9 else None;sq=lambda x:lim*math.tanh(x/lim) if lim and lim>1e-4 else x # a body comes down only until its feet touch the belly
    def act(s,nm,T,fn,fps=60,loop=False):
        T=T*K['weight']**.35/K['speed']
        def f2(t):
            k=dict(fn(t))
            for q in('hx','hy','pit','flex','yaw','roll','hyaw','hroll','head','neck','nyaw','tilt'):
                if q in k: k[q]=k[q]*sc
            if 'hz' in k and not nm=='jump': k['hz']*=sc*(K['bounce'] if nm in('idle',) else K['weight']**.5)
            k['hz']=k.get('hz',0)-K['crouch'];k['flex']=k.get('flex',0)+math.radians(K['lean'])
            if lim is not None and k['hz']<0: k['hz']=-sq(-k['hz'])
            if K['sway']!=1:
                for q in('hx','hroll','roll'): k[q]=k.get(q,0)*K['sway']
            a0=k.get('arms') or (lambda l,q:(.03,.2,.06))
            def arm(l,q):
                a,b,c=a0(l,q);a=a*sc*(K['arm_swing'] if nm!='idle' else 1);b=.2+(b-.2)*min(1.,sc)+eb;return a,(min(b,BLOCK) if m.stiff else b),c*min(1.2,sc)+out
            k['arms']=arm;L=dict(k.get('legs') or {})
            for l in s.legs:
                P,fr,v,th=L.get(l,((0,0,0),0,None,0))
                if lim is not None and P[2]>k['hz']: P=(P[0],P[1],max(0.,k['hz']+sq(P[2]-k['hz'])))
                L[l]=((P[0]*sc+(l.side or 0)*hip*(K['stance']-1),P[1]*sc,P[2]*(K['step_height'] if nm!='jump' else 1)),fr,v,th)
            k['legs']=L;return k
        return plain(s,nm,T,f2,fps,loop)
    return act
