# hair for every hero, as real strands. Colours come from each painting.
import bpy,numpy as np,math,ref
import strands
from strands import Strands,lock,frame
from hair import resample,Head,smooth,Tubes
from skin2 import sample,fblur
rng=strands.rng
COL=dict( # dark, mid, light (linear)
 maud=((.045,.0045,.0010),(.27,.030,.0040),(.60,.105,.016)),kestrel=((.0075,.0035,.0020),(.036,.0155,.0085),(.115,.052,.029)),ashka=((.0055,.0022,.0016),(.022,.0065,.0040),(.066,.021,.012)),
 ysolde=((.110,.029,.0050),(.56,.148,.026),(.92,.385,.095)),aldric=((.095,.023,.0040),(.54,.142,.024),(.92,.39,.095)),harrow=((.017,.0105,.007),(.125,.088,.062),(.52,.43,.345)),gideon=((.010,.0038,.0016),(.058,.021,.007),(.20,.080,.028)),ansel=((.010,.006,.004),(.040,.022,.013),(.11,.065,.040)))
import people;people.hair(COL)
def palette(h): strands.DARK,strands.MID,strands.LIGHT=[np.array(c) for c in COL[h]]
def material(rough=.40):
    m=strands.material();h=[n for n in m.node_tree.nodes if n.type=='BSDF_HAIR_PRINCIPLED'][0];h.inputs['Roughness'].default_value=rough;h.inputs['Radial Roughness'].default_value=.55;h.inputs['Random Roughness'].default_value=.30
    if 'Random Color' in h.inputs: h.inputs['Random Color'].default_value=.12
    return m
j=lambda s:rng.normal(0,s)
def cap(S,H,go,ends,n=46,m=230,k=.42,lf=1.):
    """scalp layer: parting to the gathering point, so nothing shows through"""
    for i in range(n):
        u=(i+.5)/n;el=np.interp(u,[0,.35,.7,1],[27,61,86,97]);root=(.3,el) if el<=88 else (179.7,180-el);I=lambda a,b,c,d:np.interp(u,[0,.12,.4,1],[a,b,c,d])
        P,D=go([root,(12*(1-u)+20*u,el-.5),(I(25,34,60,118),I(21,27,46,56)),(I(48,58,88,136),I(2,6,16,20)),(I(84,91,108,136),-16),ends],[.001,.003*lf,.005*lf,.008*lf,.008*lf,.006]);lock(S,P,D,.013,m,k,.002,1.2,.22,.5,.0006,.00017,rootw=.9)
def sweep(S,H,go,ends,bulge=1.,m=240,kk=0.,hl=True,fr=1.):
    """waved layers from the parting back over temple and ear to the gathering point"""
    for layer,(cnt,lf,bl,k) in enumerate(((22,.006,.007,.42),(26,.010,.014,.52),(28,.013,.021,.60))):
        for i in range(cnt):
            u=(i+rng.uniform(.1,.9))/cnt;el=np.interp(u,[0,.35,.7,1],[26.5,62,86,97]);root=(.2+1.6*rng.rand(),el+j(1.2)) if el<=88 else (179.6,180-el);I=lambda a,b,c,d:np.interp(u,[0,.12,.4,1],[a,b,c,d])
            P,D=go([root,(I(13,18,34,60),I(30.5,35,58,78)),(I(29,37,62,118)+j(3),I(21,28,44,54)+j(2.5)),(I(47,58,88,136)+j(3.5),I(-1,4,16,22)+j(3.5)),(I(70,80,102,140)+j(3),I(-12,-9,-4,0)+j(3)),(ends[0]-12+j(3),ends[1]+14+j(3)),(ends[0]+j(3),ends[1]+j(2))],[.0015,lf,lf+.004,lf+bl*.7*bulge+.004*rng.rand(),lf+bl*bulge+.006*rng.rand(),lf+bl*.8*bulge,.007])
            lock(S,P,D,rng.uniform(.007,.012),m,k+kk+j(.16),rng.uniform(.007,.015),rng.uniform(1.4,2.6),.55,.25,.0010*fr,rootw=.45,sub=7)
    if hl: hairline(S,go)
def hairline(S,go,n=44,k=.52):
    for i in range(n):
        a=np.interp(i+rng.rand(),[0,n],[.5,44]);e=np.interp(a,[0,8,20,30,44],[25.5,25.5,24,14.5,-1]);P,D=go([(a,e),(a+4,e+4.5),(a+14,e+5),(a+29,e-3),(a+46,e-14),(a+64,e-24)],[.0003,.006,.012,.018,.022,.018],28);lock(S,P,D,.0065,110,k+j(.06),.004,1.6,.35,.3,.0010,rootw=1.0,dark=.03)
def tousled(S,H,h):
    """thick loose waves lifting off an off-centre parting, over the ears and round to the braid behind her right ear"""
    pt=9.;big=1. if h=='maud' else .92;wv=1. if h=='maud' else .85
    for sd in(-1,1):
        for lay,(cnt,lf,k) in enumerate(((26,.008,.34),(30,.013,.46),(34,.018,.55))):
            for i in range(cnt):
                u=(i+rng.rand())/cnt;e=np.interp(u,[0,.30,.65,1],[27,56,84,104]);e+=j(1.5);root=(pt+sd*.6,e) if e<=89 else (180+pt,180-e);l=(lf+.004*rng.rand())*big;tp=.006*smooth(.05,.5,u);I=lambda *v:np.interp(u,[0,.15,.45,.75,1],v);y=j(5);s_=lambda a:a if sd<0 else a
                K=[root,(pt*.6+sd*I(9,13,28,70,120),I(35,43,60,72,74)),(pt*.3+sd*(I(26,31,50,92,140)+y*.5),I(33,37,47,52,50)+y*.4),(sd*(I(46,52,74,112,152)+y),I(16,20,28,30,28)+y*.7),(sd*(I(66,73,92,126,160)+y),I(-1,2,7,8,6)+y),(sd*(I(88,95,110,138,166)+y*.5),I(-13,-12,-10,-9,-10)+y*.6)]
                end=[(-118+j(4),-26+j(3)),(-126+j(2),-39+j(1.5))] if sd<0 else [(170+j(4),-20+j(3)),(196+j(4),-28+j(2)),(222+j(3),-37+j(1.5))]
                P,D=H.path(K+end,[.0015+.8*l*smooth(.0,.10,u)+tp,l+.007+tp,l+.006+tp,l+.004,l+.003,l+.003,.8*l,.006]+([.006] if sd>0 else []),48)
                lock(S,P,D,rng.uniform(.0095,.0145),250,k+j(.14),rng.uniform(.010,.014)*wv,2.6+j(.15),.5,.35,.0010,rootw=.55,sub=7,dark=.22,gs=(.04,.30),short=.08,ph=1.1*lay+3.2*u+j(.35))
        go=lambda keys,lift,n=34:H.path([(pt*max(0,1-a/50)+sd*a,e) for a,e in keys],lift,n)
        # the edge of the hair: short roots rising off the brow
        for i in range(40):
            a=np.interp(i+rng.rand(),[0,40],[.5,44]);e=np.interp(a,[0,8,20,30,44],[25.8,25.5,23.5,14,-1]);P,D=go([(a,e),(a+2,e+5),(a+9,e+9),(a+24,e+3),(a+42,e-9),(a+60,e-20),(a+78,e-24)],[.0003,.007,.013,.016,.017,.016,.012],32);lock(S,P,D,.0068,120,.5+j(.08),.007,2.4,.4,.3,.0012,rootw=1.0,dark=.06,rj=.15)
        # the fringe: longer waves falling from the parting along the temples
        for i in range(9):
            q=i/8.;y=j(2);P,D=go([(1+2*q,26+4*q),(8+4*q,32+5*q),(21+6*q,23+9*q+y),(34+8*q,8+11*q+y),(46+10*q,-6+11*q+y),(58+13*q,-17+9*q+y),(74+13*q,-15+6*q+j(4)),(84+14*q,-23+6*q+j(5))],[.002,.013,.019,.020,.019,.022,.026+.006*rng.rand(),.026+.010*rng.rand()],46);lock(S,P,D,rng.uniform(.0060,.0095),190,.60+j(.10),.0095,2.8,.5,.08,.0012,rootw=.35,short=.35,dark=.18)
        # curling ends by the cheeks
        for i in range(6 if sd>0 else 4):
            a0=60+5*i;ln=rng.uniform(.85,1.2);P,D=near(H,[(sd*a,e) for a,e in [(18+4*i,28+i),(38+3*i,16),(a0-3,2),(a0+j(2),-14),(a0+5+j(2),-29*ln),(a0-2+j(3),-42*ln),(a0+3+j(3),-50*ln)]],[.010,.019,.020,.019,.018,.018,.022],50,.098);lock(S,P,D,.0042,75,.60+j(.08),.0085,3.6,.6,.06,.0013,short=.5,dark=.1)
        for i in range(70): # flyaways
            a=rng.uniform(15,150);e=rng.uniform(-8,42);P,D=H.path([(sd*a,e),(sd*(a+8),e+4+j(4)),(sd*(a+20),e-6+j(6)),(sd*(a+30),e-18+j(8))],[.016,.026,.029+.008*rng.rand(),.026+.012*rng.rand()],20);lock(S,P,D,.003,3,.62,.005,2.2,.8,.5,.0014,.000075)
def wisps(S,go,n=22,k=.6,ln=1.):
    for i in range(n):
        a=rng.uniform(1,60);e=np.interp(a,[0,10,30,60],[25,30,30,40])+rng.uniform(0,30);P,D=go([(a,e),(a+12,e+2),(a+28,e-9+j(3)),(a+46,e-24*ln+j(5)),(a+60,e-36*ln+j(6))],[.008,.018,.024+.006*rng.rand(),.030+.008*rng.rand(),.030+.010*rng.rand()],24);lock(S,P,D,.004,7,k,.005,rng.uniform(1.,2.),.8,.5,.0014,.00008)
def temple(S,go,n=4,k=.56,ln=1.,m=110):
    for i in range(n):
        a0=58+8*i;P,D=go([(3+i*2,25+i*2),(28+2*i,20+i),(47+3*i,3),(a0,-14),(a0+5,-30*ln),(a0-1,-46*ln+j(3)),(a0+5,-54*ln+j(4))],[.004,.016,.020,.022,.016,.016,.018],44);lock(S,P,D,.0050,m,k+j(.05),.0065,3.2,.6,.08,.0012,short=.4)
def down(S,H,go,n=34,z=(.19,.30),spread=1.75,az=(100,180),m=260,k=.44,wave=(.006,.011),freq=(2.,3.),back=(.062,.090),R=(.013,.018),streak=None,keep=None):
    """long loose hair falling behind (and beside) the shoulders"""
    for i in range(n):
        a=np.interp(i+rng.rand(),[0,n],az);zz=rng.uniform(*z);lf=.006+.012*(i%3)/2;P,D=go([(a*.985,rng.uniform(48,74)),(a,30),(a,4),(a,-22)],[.004,lf+.010,lf+.013,lf+.016],12);e=P[-1];x=e[0]
        tail=[e+np.array([x*.10,.004,-.05]),np.array([x*(1+.5*(spread-1))+j(.010),back[0]+.018*(i%3)/2+.012,e[2]-.12]),np.array([x*spread+j(.016),back[1]+.018*(i%3)/2,e[2]-zz])];PP=resample(np.r_[P[::2],[*tail]],46)
        for _ in range(5): PP[1:-1]=.25*PP[:-2]+.5*PP[1:-1]+.25*PP[2:]
        U=PP-np.c_[np.zeros(46),np.full(46,-.03),np.minimum(PP[:,2],H.C[2])];U/=np.linalg.norm(U,axis=1)[:,None];emit(S,PP,U,rng.uniform(*R),m,k+j(.08),rng.uniform(*wave),rng.uniform(*freq),streak)
def emit(S,P,U,R,m,k,wave,freq,streak=None,**q):
    q=dict(dict(flat=.55,tip=.24,frizz=.0013,short=.3,sub=7),**q)
    if streak is not None and rng.rand()<streak[0]:
        a=strands.DARK,strands.MID,strands.LIGHT;strands.DARK,strands.MID,strands.LIGHT=[np.array(c) for c in streak[1]];lock(S,P,U,R*.6,m//2,k,wave,freq,**q);strands.DARK,strands.MID,strands.LIGHT=a;lock(S,P,U,R,m//2,k,wave,freq,**q)
    else: lock(S,P,U,R,m,k,wave,freq,**q)
GATHER=(138,-37) # where the braids start, behind the ears
def back_of(S,H,G):
    """the back of the head: everything leaves the centre parting and sweeps out and down into the two braids"""
    for sd in(1,-1):
        go=G(sd)
        for i in range(30): # base: covers the scalp from the crown to the nape
            u=(i+.5)/30;a=108+72*u;P,D=go([(a,84),(a,58),(a,32),(a,8),(a-10*u,-14),(a+(GATHER[0]-a)*.55,-28),(GATHER[0]+16*u,-36)],np.array([.003,.007,.010,.011,.009,.008,.007])*(1-.75*max(0,u-.75)/.25),30);lock(S,P,D,.0135*(1-.45*max(0,u-.75)/.25),220,.40+j(.05),.003,1.2,.25,.4,.0007,rootw=.9,sub=6,short=.1)
        for lay,(cnt,lf) in enumerate(((26,.015),(24,.023))):
            for i in range(cnt):
                u=(i+.2+.6*rng.rand())/cnt;el=np.interp(u,[0,1],[72,203]);root=(.6,el) if el<=88 else (179.3,180-el);I=lambda *v:np.interp(u,[0,.35,.7,1],v);q=1-.55*max(0,u-.6)/.4
                P,D=go([root,(I(70,116,158,170),I(54,54,27,-24)+j(1.2)),(I(98,122,146,161),I(33,33,14,-28)+j(1.5)),(I(114,126,140,152),I(8,8,-5,-32)+j(1.5)),(I(126,132,138,145),-20-13*u+j(1.5)),(GATHER[0]+j(3),GATHER[1]+j(1.5))],[.004,lf*.8*q,(lf+.004)*q,(lf+.006)*q,(lf+.003)*q,.010],40)
                lock(S,P,D,rng.uniform(.010,.015),320,.50+.08*lay+j(.15),rng.uniform(.004,.008),rng.uniform(1.,1.7),.5,.22,.0009,rootw=.55,sub=7,short=.06)
def women(h,o,f,ez):
    palette(h);h0=h;h=people.like(h);H=Head(o,f,ez);S=Strands();info={}
    G=lambda side:(lambda keys,lift,n=34:H.path([(side*a,e) for a,e in keys],lift,n))
    if h=='ysolde':
        old=h0=='ysolde' # the approved hero stays as she is
        e_=(108,-37) if old else GATHER
        for sd in(1,-1): go=G(sd);cap(S,H,go,(108,-34) if old else GATHER);sweep(S,H,go,e_,1.05);temple(S,go);wisps(S,go)
        if old:
            for sd in(1,-1): down(S,H,G(sd),30,(.20,.33))
            info['braids']=[(1,(106,-34),(106,-48)),(-1,(106,-34),(106,-48))]
        else: back_of(S,H,G);info['over']=[1,-1]
    elif h in('maud','kestrel'):
        # everything gathers low on her right (-x) behind the ear and runs into one braid
        cap(S,H,G(-1),(128,-38));cap(S,H,G(1),(178,-34));tousled(S,H,h)
        for i in range(26): # the left half crosses the nape to the braid
            u=(i+.5)/26;P,D=H.path([(150-20*u,30*u-14),(178,-6-26*u+16*u),(-160,-20-14*u),(-130,-39+j(2))],[.016,.024,.026,.012],30);lock(S,P,D,.011,240,.5+j(.1),.006,1.4,.5,.3,rootw=.7,sub=7)
        for lay in range(3): # the back of the head: from the crown down and across to the braid
            for i in range(30):
                u=(i+rng.rand())/30;a=np.interp(u,[0,1],[95,265]);e0=rng.uniform(58,84);b=np.interp(u,[0,1],[150,236]);lf=.008+.006*lay
                P,D=H.path([(a,e0),(a+j(3),36),(a*.75+b*.25+j(3),12+j(3)),(a*.35+b*.65+j(2),-10+j(3)),(b,-27+j(2)),(232,-38+j(1.5))],[.005,lf+.010,lf+.016,lf+.016,lf+.012,.006],36);lock(S,P,D,rng.uniform(.009,.013),230,.44+.07*lay+j(.13),rng.uniform(.010,.017),rng.uniform(2.2,3.6),.6,.3,.0011,rootw=.7,sub=7,short=.1)
        info['braids']=[(-1,(122,-36),(118,-50))]
    else:
        st=(.45,((.03,.004,.002),(.17,.022,.008),(.38,.070,.026)))
        for sd in(1,-1):
            go=G(sd);cap(S,H,go,(140,-30));sweep(S,H,go,(128,-34),1.35,hl=True);wisps(S,go,18,.5)
            down(S,H,go,46,(.38,.60),2.6,(98,180),240,.46,(.012,.020),(3.4,4.8),(.085,.125),(.016,.023),st);down(S,H,go,26,(.30,.5),2.9,(92,150),220,.55,(.013,.021),(3.4,4.8),(.110,.150),(.015,.021),st)
            for i in range(17): # over the front of the shoulders
                a=70+3.0*i+j(1.5);P,D=go([(3+2*i,26+2.*i),(30+1.2*i,24+i),(58+i,6),(a,-14),(a+4,-32)],[.004,.016,.026,.030,.030],22);e=P[-1];x=abs(e[0]);T=np.array([[sd*(x+.040),e[1]-.004,e[2]-.06],[sd*(x+.085+.004*i),e[1]-.012-.004*rng.rand(),e[2]-.15],[sd*(x+.105+.005*i+j(.008)),e[1]-.030+.005*i,e[2]-.27],[sd*(x+.095+.006*i+j(.012)),e[1]-.030+.006*i,e[2]-.40-.05*rng.rand()]]);PP=resample(np.r_[P[::3],T],52)
                for _ in range(5): PP[1:-1]=.25*PP[:-2]+.5*PP[1:-1]+.25*PP[2:]
                emit(S,PP,np.array([sd*.6,-.75,.1]),rng.uniform(.011,.017),220,.52+j(.09),rng.uniform(.010,.017),rng.uniform(4.,5.4),st)
        info['braids']=[]
    return H,S,info
def near(H,keys,lift,n,rmax=.112):
    """like Head.path, but below the jaw hair hangs by the neck instead of riding out over the shoulders"""
    D=resample([H.d(*k) for k in keys],n);D/=np.linalg.norm(D,axis=1)[:,None];l=np.interp(np.linspace(0,1,n),np.linspace(0,1,len(lift)),lift);r=np.array([min(H.r(d),rmax if d[2]<-.35 else .16) for d in D]);r=np.convolve(np.pad(r,3,mode='edge'),[.05,.12,.2,.26,.2,.12,.05],'valid');return H.C+D*(r+l)[:,None],D
def hairline_of(h,H,C):
    """elevation of the painted hairline for each direction round the forehead"""
    from skin2 import skinlike
    F=ref.sheet(h,1);B=fblur(F,3.);sk=fblur((skinlike(B)&(B.max(2)>.50)&(B[...,0]/np.maximum(B[...,1],.01)>1.18)).astype(np.float32),4.);az=np.arange(0,52,4.);out=[]
    for a in az:
        e=[]
        for sd in(1,-1):
            el=np.arange(2,44,1.);p=np.array([H.C+H.d(sd*a,x)*H.r(H.d(sd*a,x)) for x in el]);q=C.to(p);v=sample(sk,q[:,0],q[:,1])[:,0]>.5;run=np.argmin(v) if not v.all() else len(v)-1;e.append(el[max(run-1,0)] if v[0] else np.nan)
        out.append(np.nanmean(e) if not np.isnan(e).all() else np.nan)
    out=np.array(out);out[az>40]=np.nan;g=~np.isnan(out);out=np.interp(az,np.r_[az[g],48],np.r_[out[g],-2]) if g.any() else np.interp(az,[0,12,25,36,48],[21,22,18,9,-2]);out=np.convolve(np.pad(out,1,mode='edge'),[.25,.5,.25],'valid');print('HAIRLINE',h,np.round(out,0));return az,out
def men(h,o,f,ez,C=None):
    """loose, swept back from the forehead and curling at the neck"""
    palette(h);h_=people.like(h);H=Head(o,f,ez);S=Strands();HA,HE=hairline_of(h,H,C);HL=lambda a:np.interp(a,HA,HE);L=dict(aldric=1.,harrow=1.05,gideon=1.02)[h_];part=dict(aldric=2,harrow=-3,gideon=9)[h_];wv=dict(aldric=1.15,harrow=1.05,gideon=1.05)[h_]
    for sd in(1,-1):
        go=lambda keys,lift,n=34:near(H,[(part*max(0,1-abs(a)/60)+sd*a,e) for a,e in keys],lift,n)
        for i in range(60): # scalp
            u=(i+.5)/60;a=50+u*130;lo_=np.interp(a,[50,75,100],[6,-8,-32]);P,D=go([(a*.75,56),(a*.92,36),(a+2,18),(a+6,lo_+8),(a+14,lo_)],[.003,.004,.006,.008,.006],20);lock(S,P,D,.013,170,.36,.002,1.2,.22,.5,.0006,.00017,rootw=.9)
        for lay in range(2): # crown: from the top of the head down all round the back, so no scalp shows
            for i in range(26):
                a=np.interp((i+rng.rand())/26,[0,1],[58,180]);P,D=go([(a+j(3),88),(a,66+j(3)),(a+j(3),44),(a+j(3),20)],[.004+.006*lay,.010+.008*lay,.014+.008*lay,.014+.006*lay],24);lock(S,P,D,.013,220,.40+.10*lay+j(.1),.006,1.8,.4,.3,.0008,rootw=.9,sub=6,short=.1)
        for i in range(44): # the edge of the hair: short roots rising off the brow, going out and back
            a=np.interp(i+rng.rand(),[0,44],[.3,50]);e=HL(a);P,D=go([(a,e),(a+2,e+6),(a+8,e+12),(a+22,e+8),(a+40,e-3),(a+58,e-14),(a+72,e-26)],[.0003,.007,.014,.017,.018,.018,.018],32);lock(S,P,D,.0068,130,.46+j(.09),.008*wv,2.4,.4,.3,.0012,rootw=1.0,dark=.06,rj=.15)
        for lay,(cnt,lf,k) in enumerate(((26,.008,.33),(30,.014,.45),(32,.020,.55))): # waves lifting off the parting and falling past the ears
            for i in range(cnt):
                u=(i+rng.rand())/cnt;e0=HL(0);e=np.interp(u,[0,.30,.65,1],[e0+1,58,84,106])+j(1.5);root=(sd*.0+.6,e) if e<=89 else (179.4,180-e);l=lf+.005*rng.rand();tp=.006*smooth(.05,.5,u);I=lambda *v:np.interp(u,[0,.15,.45,.75,1],v);y=j(5)
                P,D=go([root,(I(9,14,30,72,125),I(e0+10,45,61,72,74)),(I(25,32,52,96,145)+y*.5,I(e0+9,38,47,51,50)+y*.4),(I(44,52,74,115,156)+y,I(e0-5,20,27,29,28)+y*.7),(I(60,69,90,128,163)+y,I(1,1,5,6,5)+y),(I(72,82,102,138,168)+y*.7,I(-17,-16,-15,-15,-15)+y*.6),(I(78,90,110,144,171)+y,(I(-31,-33,-35,-37,-38))*L+j(4)),(I(84,95,114,148,173)+j(5),(I(-41,-45,-49,-52,-54))*L+j(5))],[.0015+.8*l*smooth(0,.10,u)+tp,l+.008+tp,l+.007+tp,l+.005,l+.003,l+.004,l+.007,l+.016+.010*rng.rand()],54)
                lock(S,P,D,rng.uniform(.0090,.0140),240,k+j(.14),rng.uniform(.011,.016)*wv,3.3+j(.2),.55,.14,.0011,rootw=.55,sub=7,dark=.20,gs=(.04,.28),short=.22,ph=1.1*lay+3.4*u+j(.4))
        for i in range(8): # front waves over the temples
            q=i/7.;e0=HL(0);y=j(2);P,D=go([(1+2*q,e0+1+4*q),(9+4*q,e0+8+5*q),(23+6*q,e0+3+8*q+y),(37+8*q,10+10*q+y),(48+9*q,-5+10*q+y),(58+10*q,-18+8*q+y),(64+12*q,-32*L+5*q),(60+14*q+j(4),-42*L+j(4))],[.002,.014,.020,.021,.020,.021,.022,.030+.008*rng.rand()],50);lock(S,P,D,rng.uniform(.0065,.0095),190,.56+j(.1),.011*wv,3.1,.5,.08,.0012,rootw=.35,short=.35,dark=.18)
        for i in range(60):
            a=rng.uniform(15,150);e=rng.uniform(-20,42);P,D=near(H,[(sd*a,e),(sd*(a+8),e+4+j(4)),(sd*(a+20),e-8+j(6)),(sd*(a+30),e-20+j(8))],[.018,.027,.030+.008*rng.rand(),.028+.012*rng.rand()],20);lock(S,P,D,.003,3,.6,.005,2.2,.8,.5,.0014,.000075)
        for lay in range(3): # sides and back: from the crown down
            for i in range(30):
                u=(i+rng.rand())/30;a=np.interp(u,[0,1],[62,180]);t0=rng.uniform(40,80);lf=.008+.009*lay;en=np.interp(a,[60,90,130,180],[-33,-46,-58,-60])*L
                P,D=go([(a*.9,t0),(a*.97,t0*.55),(a+j(3),8+j(4)),(a+j(3),-16+j(4)),(a+j(4),en*.75),(a+j(6),en+j(4))],[.004,lf+.010,lf+.013,lf+.014,lf+.015,lf+.022+.012*rng.rand()],44);lock(S,P,D,rng.uniform(.0085,.0135),220,.40+.09*lay+j(.14),rng.uniform(.007,.014)*wv,rng.uniform(2.,3.4),.55,.16,.0011,rootw=.6,sub=7,short=.28)
        for i in range(9): # curls in front of the ears
            a=60+5*i;P,D=go([(28+3*i,24+3*i),(46+3*i,18+i),(a,2),(a+3,-14),(a+5,-30*L),(a+2+j(4),-42*L+j(5))],[.004,.018,.020,.018,.018,.024],36);lock(S,P,D,.0062,130,.55+j(.08),.0075*wv,2.8,.6,.10,.0011,short=.35)
        for i in range(14):
            a=rng.uniform(4,70);P,D=go([(a,40),(a+10,52),(a+30,38+j(4)),(a+56,8+j(5)),(a+66,-20+j(6))],[.012,.026,.032,.036,.040],24);lock(S,P,D,.004,6,.6,.005,2.,.8,.5,.0014,.00008)
    return H,S,{}
def surface(o,f):
    T=np.array([t for g,a,_ in f if g=='body' for t in([a[0],a[1],a[2]],[a[0],a[2],a[3]] if len(a)>3 else [a[0],a[1],a[2]])]);return T
def scatter(o,T,n,keep,seed=5):
    """random points over the skin where keep(p,nrm) says so"""
    r=np.random.RandomState(seed);c=o[T].mean(1);N=np.cross(o[T[:,1]]-o[T[:,0]],o[T[:,2]]-o[T[:,0]]);ar=np.linalg.norm(N,axis=1);N/=ar[:,None]+1e-15;ar[~keep(c,N,True)]=0;t=r.choice(len(T),n,p=ar/ar.sum());a,b=r.rand(2,n);m=a+b>1;a[m],b[m]=1-a[m],1-b[m];p=o[T[t,0]]*(1-a-b)[:,None]+o[T[t,1]]*a[:,None]+o[T[t,2]]*b[:,None];k=keep(p,N[t],False);return p[k],N[t][k]
fblur_line=lambda p,C,I:np.interp(p[:,1],[C.yf+.03,C.yf+.055,C.yf+.080,C.yf+.105],[I['ez']-.045,I['ez']-.055,I['ez']-.045,I['ez']-.018])
def fur(S,p,n,dirn,L,r,col,curl=.25,k=7,lift=.35):
    m=len(p);q=np.linspace(0,1,k);d=dirn-(dirn*n).sum(1)[:,None]*n;d/=np.linalg.norm(d,axis=1)[:,None]+1e-9;b=np.cross(n,d);ph=rng.uniform(-1,1,(m,1));L=np.broadcast_to(L,(m,))[:,None]
    Q=p[:,None]+d[:,None]*(L*q)[...,None]+n[:,None]*(L*lift*(1-(1-q)**2)*np.exp(-1.0*q))[...,None]+b[:,None]*(L*curl*ph*q**2+L*.05*np.sin(q*9+ph*9)*q)[...,None];S.add(Q,r*rng.uniform(.7,1.2,(m,1))*np.interp(q,[0,.6,1],[1,.9,.2]),0,np.repeat(col[:,None],k,1)*np.interp(q,[0,1],[.8,1.15])[None,:,None])
def painted(h,o,f,C,I,S):
    """brows, beard, stubble and scalp shave: roots and colours read from the face painting"""
    from eyes import E as EYE,BEARD
    from skin2 import R
    import json
    lin=lambda c:np.where(c<=.04045,c/12.92,((np.clip(c,0,1)+.055)/1.055)**2.4)
    if h=='ysolde':
        F=ref.load(R+'refs/ysolde_v3/face.png');k=1100/860;F=sample(F,*np.meshgrid(82+np.arange(1100)/k,40+np.arange(1100)/k));d=json.load(open(R+'lib/anchors.json'))['lm'];e=json.load(open(R+'refs/ysolde_v3/eyes.json'))
    else: F=ref.sheet(h,1);d=ref.lm(h,1)['faces'][0];e=EYE[h]
    lum=F.mean(2);hh=abs(e['ri'][0]-e['li'][0]);loc=fblur(lum,.16*hh);dk=np.clip((loc-lum)/.12,0,1);T=surface(o,f);ey=(e['li'][1]+e['ri'][1])/2;mid=C.cx;at=lambda A,p:(lambda q:sample(A,q[:,0],q[:,1]))(C.to(p))
    # brows
    bl,br=np.array(d['lbrow']),np.array(d['rbrow']);
    def nearbrow(p):
        q=C.to(p);r=np.full(len(p),9e9)
        for B in(bl,br):
            for a,b in zip(B[:-1],B[1:]): u=b-a;t=np.clip(((q-a)@u)/(u@u+1e-9),0,1);r=np.minimum(r,np.linalg.norm(q-a-t[:,None]*u,axis=1))
        return r
    kb=lambda p,n,c:(n[:,1]<-.1)&(p[:,1]<C.yf+.05)&(nearbrow(p)<.13*hh)&(np.ones(len(p),bool) if c else at(dk,p)[:,0]>rng.uniform(.35,.95,len(p)))
    p,n=scatter(o,T,5200 if h in COL else 0,kb);q=C.to(p);sd=np.sign(q[:,0]-mid);u=np.clip(np.abs(q[:,0]-mid)/hh,0,1);dr=np.stack([sd*(.25+.9*u),0*u,np.interp(u,[.15,.35,.6,.9],[1.1,.55,.05,-.5])],1);col=lin(at(F,p));col=col*np.array([.50,.42,.36]);fur(S,p,n,dr,rng.uniform(.0040,.0068,len(p))*(1.15 if people.like(h) in('aldric','harrow','gideon','ansel') else .9),.000050,col,.12,lift=.22);print('BROWS',len(p))
    h_=people.like(h)
    if h in BEARD or h=='gideon':
        ct=np.array(d['contour']);ol=np.array(d['olips']);nb=np.array(d['nose'])[:,1].max();Bd=np.clip((np.array(F[...,0])*0+fblur((.56 if h_!='harrow' else .60)-lum,.02*hh))/.10,0,1)
        lipy0,lipy1=ol[:,1].min(),ol[:,1].max();lx0,lx1=ol[:,0].min(),ol[:,0].max()
        def hairsat(p): # painted hair is greyer/darker than skin
            c=at(fbF,p);l=c.mean(1);return np.clip((TH-l)/.07,0,1)
        fbF=fblur(F,.030*hh);ck=(np.abs(np.mgrid[0:F.shape[0],0:F.shape[1]][1]-mid)<.55*hh);yy=np.mgrid[0:F.shape[0],0:F.shape[1]][0];cheek=np.median(fbF[(yy>ey+.35*hh)&(yy<ey+.55*hh)&ck].mean(1));TH=cheek-.10;print('BEARD threshold',round(float(TH),3))
        inl=lambda q:(np.abs(q[:,0]-(lx0+lx1)/2)<(lx1-lx0)/2*np.sqrt(np.clip(1-((q[:,1]-(lipy0+lipy1)/2)/((lipy1-lipy0)/2*1.02))**2,0,1)))
        ch=ct[:,1].max()
        def kd(p,n,c):
            q=C.to(p);g=(p[:,1]<C.yf+.125)&(p[:,2]<I['ez']-.018)&(q[:,1]<ch+.16*hh)&(q[:,1]>ey+.10*hh)
            if c: return g
            fr=np.clip(-n[:,1]*2.2,0,1);a=hairsat(p)
            # round the side of the jaw the painting cannot show: follow the beard line to the ear
            line=np.interp(p[:,1],[C.yf+.03,C.yf+.055,C.yf+.080,C.yf+.105],[I['ez']-.080,I['ez']-.071,I['ez']-.050,I['ez']-.022]);sdw=smooth(-.002,.008,line-p[:,2])*smooth(C.yf+.128,C.yf+.108,p[:,1]);w=np.where(fr>.75,a,np.maximum(a*fr,sdw*(1-fr)+a*fr));return g&(w>rng.uniform(.25,.8,len(p)))&~inl(q)
        N_=dict(harrow=80000,ansel=72000,gideon=64000).get(h_,64000);p,n=scatter(o,T,N_,kd,9);q=C.to(p);v=np.clip((q[:,1]-lipy0)/(ch-lipy0),0,1.1);sd=(q[:,0]-mid)/hh;Lb=dict(harrow=.019,ansel=.015,gideon=.0085).get(h_,.0085)
        must=(q[:,1]<(lipy0+lipy1)/2)&(np.abs(q[:,0]-mid)<.40*hh);L=Lb*np.where(must,.52,.45+.75*v)*rng.uniform(.6,1.15,len(p));dr=np.stack([np.where(must,sd*2.6,sd*.35),-.25+0*v,-1+.0*v],1);pc=lin(at(F,p));palette(h);k_=np.clip(rng.beta(1.6,1.8,len(p))+(.12*np.sin(p[:,0]*420) if h_=='harrow' else 0),0,1);pal=strands.colour(k_);col=(pal*.74+np.minimum(pc,.42)*.26)*(np.array([1.08,1.0,.86]) if h_=='harrow' else 1.);edge=np.clip((fblur_line(p,C,I)-p[:,2])/.02,.35,1);fur(S,p,n,dr+rng.normal(0,.16,dr.shape),L*np.where(must,1,edge),(.000100 if h_=='harrow' else .000080),col,.42,8,.42);print('BEARD',len(p),'hairs')
    if h_=='ansel':
        z0=I['ez'];ks=lambda p,n,c:(p[:,2]>z0+.01)&((p[:,2]>z0+np.interp(p[:,1]-C.yf,[0,.03,.055,.09,.12],[.078,.078,.060,.010,-.03])))|((p[:,1]>C.yf+.115)&(p[:,2]>z0-.062)&(p[:,1]>0))&(np.abs(p[:,0])<.071);p,n=scatter(o,T,52000,ks,4);col=np.tile(np.array([.030,.018,.012]),(len(p),1))*rng.uniform(.6,1.6,(len(p),1));fur(S,p,n,np.tile([0,.6,-.5],(len(p),1)),.0021,.000055,col,.1,4,.8);print('STUBBLE',len(p))
