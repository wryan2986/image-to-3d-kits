"""Walking and running on two legs, for any proportions. The feet follow the ground; hips, chest, head and arms carry the weight from foot to foot.
What the shape decides by itself: a foot is never lifted into the belly, short legs get their stride from turning hips, a wide body rolls over the foot it stands on, block arms bend only as far as blocks can.
Rule of thumb for people walking: a foot stands for about 60% of the time, the knee bends about 60 degrees in the swing; heel first, then the toe pushes off."""
import numpy as np,math
import bones as Bo
from bones import R,gaits
aa,curve,X,Y,Z=R.aa,R.curve,R.X,R.Y,R.Z
# what one can set for a character. (normal value, smallest, largest, what it does)
KNOBS=dict(stride=(1.,.4,1.8,'length of a step'),step_height=(1.,.2,2.5,'how high the feet come up'),arm_swing=(1.,0.,2.,'how far the arms swing'),arms_out=(0.,-10.,45.,'arms further away from the body, in degrees'),elbows=(0.,-40.,60.,'elbows more bent, in degrees'),stance=(1.,.6,1.8,'feet further apart'),lean=(0.,-15.,25.,'body leans forward, in degrees'),bounce=(1.,0.,2.5,'body goes up and down'),sway=(1.,0.,2.5,'hips and body turn and roll'),weight=(1.,.5,2.,'heavier: slower, sinks more into each step'),speed=(1.,.5,1.8,'quicker steps'),crouch=(0.,0.,.3,'knees more bent'),size=(1.,.4,1.6,'how big the gestures of an action are'))
MORE=dict(plain=dict(roll=1.,shift=.30),brute=dict(roll=3.,shift=.55),proud=dict(roll=.6,shift=.25),waddle=dict(roll=6.5,shift=.55,sway=2.2,arms=.8,bob=1.2,lift=1.6),sneak=dict(roll=.6,shift=.4),zombie=dict(roll=4.,shift=.5),bouncy=dict(roll=2.5,shift=.35),old=dict(roll=2.,shift=.4),soldier=dict(roll=.4,shift=.2),bird=dict(roll=.6,shift=.5))
def settings(tune,name):
    """what applies to one move: "all", then the move itself (walk also for walk:old)"""
    o={k:v[0] for k,v in KNOBS.items()};b=name.split(':')[0]
    for part in('all',b,name) if name!=b else ('all',b):
        for k,v in (tune.get(part) or {}).items():
            if k not in KNOBS: raise ValueError(f'moves.json: there is no setting "{k}". Settings: '+', '.join(KNOBS))
            o[k]=float(np.clip(float(v),KNOBS[k][1],KNOBS[k][2]))
    return o
def clearance(m):
    """for every leg: how far the foot can come up before it is in the belly, and how thick the legs are side by side"""
    if getattr(m,'room',None) is not None: return m.room
    V,W,sk=m.V0,m.W0,m.sk;m.room={};tr=W[:,[q.id for l in sk.L if l.type=='spine' for q in l.bones]].sum(1)>.7;legw=0.
    for l in m.s.legs:
        ids=[q.id for q in sk.B if q.limb is l and q.i>=2];f=W[:,ids].sum(1)>.7
        if f.sum()<8 or not tr.any(): m.room[l]=9.;continue
        P=V[f];x0,x1=np.quantile(P[:,0],[.1,.9]);y0,y1=np.quantile(P[:,1],[.05,.95]);w=y1-y0;g=tr&(V[:,0]>x0)&(V[:,0]<x1)&(V[:,1]>y0-.5*w)&(V[:,1]<y1+.3*w);toe=P[:,1]<y0+.5*w;m.room[l]=float(max(.0,np.quantile(V[g][:,2],.02)-np.quantile(P[toe][:,2],.95))) if g.sum()>5 else 9.
    return m.room
def walk(m,kind,fps=60):
    s=m.s;g_,mo=R.style(s);st=mo['style'];g_={**g_,**MORE.get(st,{})};K=settings(m.tune,m.now);q=lambda k,d=1.:g_.get(k,d);H=s.H;run=kind!='walk';sc=math.sqrt(max(H,.02));wt=K['weight'];T=(1.14 if not run else .74)*sc*q('t')*wt**.35/K['speed'];N=max(14,int(round(T*fps)));T=N/fps;duty=float(np.clip((.62 if not run else .36)+q('hold',0)+(.03 if not run else .05)*(wt-1),.55 if not run else .28,.72 if not run else .48))
    L_leg=float(np.mean([g.reach for g in s.leg.values()]));hipx=float(np.mean([abs(l.P[0,0]) for l in s.legs]));footx=float(np.mean([abs(g.foot[0]) for g in s.leg.values()]));stub=float(np.clip((hipx/L_leg-.42)/.5,0,1)) # short legs under a wide body
    room=clearance(m);step=(1.45 if not run else 2.75)*q('step')*K['stride'];drag=q('drag',0);crouch=(q('low',0)+K['crouch']+(.05 if run else 0)+.02*(wt-1))*H;lean=math.radians(q('lean',0)+K['lean']+(9 if run and s.upright else 0));sway=q('sway')*K['sway'];bob=q('bob')*K['bounce']*wt**.6;lift=q('lift')*K['step_height']
    roll=math.radians(q('roll',1.))*K['sway']*(1 if not run else .75);shift=q('shift',.3)*(1 if not run else .45)*min(1.3,.4+.6*K['sway']);narrow=q('narrow',(.86 if not run else .70)+(.10 if not run else .22)*stub)*K['stance'];yawA=(.085 if not run else .13)*min(1.6,.6+.4*sway)+.20*stub*min(1.4,K['sway']);dig=any(g.ankle is not None for g in s.leg.values())
    ph={l:0. if l.side>=0 else .5+.06*drag for l in s.legs};far=.985 if not run else .97;hipz=np.mean([l.P[0,2] for l in s.legs]);nb=len(s.spine.bones);cx=np.mean([l.P[0,:3] for l in s.legs],axis=0);human=-(.045 if not run else .06)*min(sway,1.6)*(1-min(1,math.degrees(roll)/6.))
    def body(t):
        c=math.cos(2*math.pi*(t-.02));yaw=-yawA*c;w=math.sin(2*math.pi*(t-.05));lst=human*math.sin(2*math.pi*(t-.03))+.7*roll*w+.05*drag*math.sin(2*math.pi*(t-.35));sx=shift*footx*narrow*(w+.12*math.sin(6*math.pi*(t-.05)));sy=.012*H*math.sin(4*math.pi*(t-.08))*bob;return yaw,lst,np.array([sx,sy,0.])
    M=72;tm=np.arange(M)/M
    for tr in range(34): # as long a step as the legs allow
        W={}
        for l in s.legs:
            dd=duty*(1-.12*drag if l.side<0 else 1);k=1-.75*drag if l.side<0 else 1;r1=(.80 if not run else 1.0)*(1-.55*drag if l.side<0 else 1)*min(1.15,.55+.45*lift);up=(.035 if not run else .23)*H*lift*k;fl=float(np.linalg.norm(l.P[-1,:2]-l.P[2,:2])) if len(l.P)>3 else .1*H;c=room[l]
            if c<9.: up=min(up,.45*c);r1=min(r1,math.asin(min(1.,(.75*c+.05*H)/max(fl,1e-6))))
            W[l]=R.Walker(s,kind,dd,step*dd*H,0,up,((.33 if not run else .12)*(1-.8*drag if l.side<0 else 1)*min(1.2,.4+.6*lift),r1),early=.8 if not run else .72,narrow=narrow)
            if c<9.: W[l].roll=(min(W[l].roll[0],r1),r1)
        cand=np.full(M,9e9)
        for i in range(M):
            t=i/M;yaw,lst,sh=body(t);Rb=aa(Z,yaw)@aa(Y,lst)
            for l in s.legs:
                u=(t-ph[l])%1;w=W[l]
                if u<w.duty: off=Rb@(l.P[0,:3]-cx);cand[i]=min(cand[i],w.room(l,u,cx+off+sh,far)-off[2])
        z=np.minimum(cand,hipz-crouch)
        if run: z=np.full(M,hipz-crouch)-(.045*bob*H)*np.cos(4*math.pi*(tm-W[s.legs[0]].duty/2))*-1-.02*H
        else:
            z=np.where(cand>8e9,hipz-crouch,z);z=R.soft_low(z,4);want=.042*bob*H;have=float(np.ptp(z))
            if have<want: z=z-(want-have)*(.5+.5*np.cos(4*math.pi*(tm-.07))) # lowest just after the foot has landed, highest over the standing leg
        over=max(0.,(z-cand).max());drop=hipz-crouch-(z-over).mean()
        if drop<((.055 if not run else .12)+.05*stub)*H+(.021*bob*H if not run else 0) or tr==33: z=z-over;break
        step*=.96
    zf=R.ring(z);O=[]
    for f in range(N):
        t=f/N;local={};yaw,lst,sh=body(t);turn=aa(Z,yaw)@aa(Y,lst)@aa(X,lean*.35);late=lambda a:2*math.pi*(t-a);w=math.sin(late(.08))
        cy=(.10 if not run else .20)*math.cos(late(.06))*min(1.4,.5+.5*sway);chestroll=roll*w-.25*lst*(1-min(1,math.degrees(roll)/6.));heavy=.022*(bob-.4)*math.sin(4*math.pi*(t-.13)) # the chest leans over the standing leg
        for i,b in enumerate(s.spine.bones):
            if i==0: local[b]=np.eye(3);continue
            k=1/(nb-1);local[b]=aa(Z,(-yaw+cy)*k)@aa(X,(lean*.65+heavy)*k)@aa(Y,(-lst+chestroll)*k)
        chest=turn
        for b in s.spine.bones: chest=chest@local[b]
        ln=lean if s.upright else 0;R.hold_head(s,local,chest,.86,nod_=math.radians(q('head',0))+.022*math.sin(4*math.pi*(t-.17))*min(1.6,bob)*(1 if not run else 1.4)+ln*.12,yaw=.02*math.cos(late(.1)))
        ar=q('arms')*K['arm_swing'];eb=math.radians(q('elbow',0)+K['elbows']);hold=math.radians(q('hands',0));out=math.radians(K['arms_out'])
        def arm(l,q_):
            P=l.P[:,:3];ang=lambda v:math.atan2(-v[1],-v[2]) if v[2]<0 else .5;v0,v1=P[1]-P[0],P[-1]-P[1] if len(P)>2 else P[1]-P[0];f0=np.clip(ang(v0),-.4,.6);f1=np.clip(ang(v1)-f0,0,.9)
            a=math.cos(late(.07))*q_;b=math.cos(late(.13))*q_
            bend=max(0,(.20 if not run else 1.18)+eb*(1 if not run else .55)+(.20 if not run else .34)*ar*(.5-.5*b)-f1)
            if m.stiff: bend=min(bend,.78) # blocks cut into each other further on
            return ((.36 if not run else .56)*ar*a+f0+(.05 if not run else .30)-ln*.55-hold,bend,.05+.03*min(sway,1.5)*abs(a)+out+q('elbows',0))
        R.arms(s,local,arm);R.soft(s,t,local,.8 if not run else 1.1,1,.12 if run else 0);R.wings(s,t,local,.04,1);R_,p=s.pose([0,0,0],turn,local);hp=np.mean([p[l.bones[0].id] for l in s.legs],0);loc=np.array([cx[0]+sh[0]-hp[0],cx[1]+sh[1]-hp[1],zf(t)-hp[2]]);legs={}
        for l in s.legs:
            w_=W[l];u=(t-ph[l])%1;d=w_.duty;b=l.bones[0];Rp=R_[b.parent.id] if b.parent.parent is not None else turn;th=None
            if dig: o=1-d;hd=.8 if not run else 1.15;th=curve(u,[(0,-.16),(d*.4,-.10),(d*.72,.16),(d,.66*hd),(d+o*.30,1.05*hd),(d+o*.55,.70*hd),(d+o*.88,-.26),(1,-.16)])
            # the leg turns with the hips only a little: knees and toes keep pointing where it goes
            Rp=aa(Z,-.75*yaw)@Rp;legs[l]=w_.solve(l,u,p[b.id]+loc,Rp,lean=th)
        O.append(s.pose(loc,turn,local,legs=legs))
    i=dict(name=kind,loop=True,speed=float(step*H/T),seconds=round(T,3),style=st);R.follow(s,O,True);return O,i
