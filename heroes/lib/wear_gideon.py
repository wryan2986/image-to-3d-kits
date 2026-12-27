import numpy as np,math
from dress import *
from wear_aldric import boots
C=332.;Cb=1205.
POSE=dict(r=dict(u=(-.40,.02,-1),l=(-.28,-1,.10),h=(-.10,-1,.12),curl=(26,30,20),palm=(-1,0,.05)),l=dict(u=(.48,.18,-1),l=(-.10,-.55,-1),h=(-.10,-.8,-.7),curl=(46,56,30),palm=(.35,-.6,.6)))
HIDE=[[(668,198),(770,186),(788,260),(788,320),(772,345),(774,386),(690,386),(668,330)],[(698,387),(774,387),(778,413),(698,413)],[(700,415),(780,415),(790,440),(802,480),(824,545),(824,588),(735,588),(700,500)],[(792,408),(845,408),(845,508),(795,508)]]
FILL={0:(.365,.155,.118),1:(.42,.265,.165),2:(.365,.155,.118),3:(.365,.155,.118)}
m=lambda P:[(2*C-x,y) for x,y in P]
mb=lambda P:[(2*Cb-x,y) for x,y in P]
def build(D,G):
    z=D.z;one=lambda p:np.ones(len(p));zero=lambda p:np.zeros(len(p));ves=D.mat('Vest',.82,0,'leather',bump=.6,spec=.15);sh=D.mat('Shirt',.86,0,'cloth',gold=0,bump=.7,sheen=.15,raw=True);lea=D.mat('Leather',.50,0,'leather',spec=.5);trs=D.mat('Trousers',.74,0,'cloth',gold=0,bump=.7);gold=D.plain('Gold',(.80,.48,.13),.28,1,80,.5);dark=D.plain('DarkLeather',(.075,.036,.018),.5,0,120,.6,.3);sole=D.plain('SoleM',(.045,.027,.016),.6,0,90,.6,.3);trim=D.plain('VestTrim',(.10,.012,.010),.55,0,140,.6,.3)
    U,F=D.shell(lambda p:(p[:,2]<z(385))&(p[:,2]>z(815))&(D.arm<.3),.009,12);U,F=D.hug(U,F,zone=lambda v,x,y:585<y<725,lim=22);U=D.folds(U,F,.010);D.add('Trousers',U,F,trs,.003,side=lambda p:smooth(z(600),z(620),p[:,2]));D.cover(U,F);D.hide(lambda p:(p[:,2]<z(430))&(np.abs(p[:,0])<.3)&(D.G['armv']<.3))
    boots(D,z,lea,dark,sole,800,(738,808),None,.030)
    # shirt
    D.reg=None;U,F=D.shell(lambda p:(p[:,2]>z(420))&(D.arm>.03)&(D.hand<.3),lambda p:.009+.008*smooth(.35,.75,D.arm),16);U,F=D.hug(U,F,zone=lambda v,x,y:v=='front' and 200<y<385 and abs(x-C)>90,views=('front',),lim=22);U=D.folds(U,F,.012)
    f_=[(252,158),(180,200),(100,300),(118,362),(150,384),(198,397),(222,360),(247,300),(246,240)];b_=[(1122,158),(1050,190),(980,320),(1000,362),(1035,386),(1076,399),(1108,330),(1116,250)]
    for a,b in((f_,mb(b_)),(m(f_),b_)): A,B=D.cut(U,F,a,b);D.add('Sleeve',A,B,sh,.003,side=one);D.cover(A,B)
    r_=[(146,330),(122,360),(150,385),(198,398),(214,364),(178,346)];rb=[(1012,330),(1000,362),(1035,387),(1078,400),(1086,366),(1048,346)]
    for a,b in((r_,mb(rb)),(m(r_),rb)): A,B=D.patch('Roll',U,F,sh,a,b,.004,.006,.010,side=one)
    D.reg='torso';U,F=D.shell(lambda p:(p[:,2]>z(425))&(p[:,2]<z(140))&(D.arm<.5),lambda p:.0055+.010*smooth(z(195),z(165),p[:,2]),8)
    for s_ in(lambda P:P,m): D.patch('Placket',U,F,sh,s_([(292,212),(306,204),(320,248),(C,284),(C,330)]),None,.001,.0025,side=zero)
    # vest
    V_,F_=D.shell(lambda p:(p[:,2]>z(425))&(p[:,2]<z(150))&(D.arm<np.where(p[:,2]<z(258),.40,.92)),.014,12,.2);f_=[(C,398),(C,316),(298,218),(287,190),(272,166),(268,120),(214,120),(214,203),(227,225),(236,262),(205,285),(205,398)];b_=[(Cb,398),(Cb,181),(1160,174),(1143,152),(1143,120),(1087,120),(1092,202),(1105,252),(1072,285),(1072,398)]
    A,B=D.cut(V_,F_,mir(f_,C),mir(b_,Cb));D.add('Vest',A,B,ves,.005,side=one,sc=(.86,.97));D.cover(A,B);D.rim('VestRim',A,B,trim,.0034,.8)
    D.studs('back',[(1205,y) for y in(194,209,232,248,262,292,322,348,374)],2.6,gold);D.studs('front',[(228,210),(262,223),(296,243),(240,232),(270,248),(262,275),(296,272),(285,302),(306,301),(328,301)]+[(x,327) for x in(258,282,304,326)]+[(x,352) for x in(264,284,305,328)]+[(x,374) for x in(264,284,305,328)]+m([(228,210),(262,223),(296,243),(240,232),(270,248),(262,275),(296,272),(285,302),(306,301)]+[(x,327) for x in(258,282,304,326)]+[(x,352) for x in(264,284,305,328)]+[(x,374) for x in(264,284,305,328)]),2.5,gold)
    # collar
    lin=D.plain('Linen',(.58,.46,.32),.85,0,320,.75,.25)
    th=np.linspace(40,320,110);an=np.where(th>180,360-th,th);yc=G['PJ0']['neck_01'][1];tr=D.trees();R=[]
    for t_,a_ in zip(np.radians(th),an):
        d=np.array([math.sin(t_),-math.cos(t_),0]);zu=np.interp(a_,[40,70,110,180],[z(174),z(158),z(152),z(154,'back')]);h=D.tree.ray_cast(Vector(np.array([0,yc,zu])+d*.4),Vector(-d));p0=np.array(h[0])+d*.007
        w=np.interp(a_,[40,52,62,80,110,180],[.026,.082,.070,.050,.046,.050]);col=[p0-d*.002-[0,0,.012],p0]
        for f in np.linspace(.12,1,9):
            q=p0+d*w*f;zz=[r[0].z for r in(T_.ray_cast(Vector((q[0],q[1],zu+.05)),Vector((0,0,-1))) for T_ in tr) if r[0]];fl_=(max(zz) if zz else zu-.06)+.0085;q[2]=min(zu+.004-.25*w*f*f,max(fl_,zu-.115*f)) if fl_<zu else fl_;q[2]=max(q[2],fl_);col.append(q)
        R.append(col)
    R=np.array(R)
    for _ in range(5): R[1:-1]=.25*R[:-2]+.5*R[1:-1]+.25*R[2:];R[:,2:-1]=.25*R[:,1:-2]+.5*R[:,2:-1]+.25*R[:,3:]
    n_,k_=R.shape[:2];cf=[(i*k_+j,(i+1)*k_+j,(i+1)*k_+j+1,i*k_+j+1) for i in range(n_-1) for j in range(k_-1)];ob=D.solid('Collar',R.reshape(-1,3),cf,lin,sub=1);q=ob.modifiers.new('t','SOLIDIFY');q.thickness=.0035;q.offset=0
    E_=np.r_[R[0,1:],R[1:,-1],R[-1,1:-1][::-1]];D.tube('CollarHem',E_,.0022,lin,1.,sides=8)
    # skirts of the vest
    U,F=D.lathe_px(388,572,[(388,248),(405,247),(452,232),(523,215),(572,210)],[(388,416),(405,417),(452,432),(523,449),(572,454)],[(388,815),(405,818),(481,827),(572,832)],[(388,696),(411,692),(481,676),(572,670)],70,300,2.2,1.);D.cover(U,F)
    il=[(250,386),(331,386),(327,435),(300,568),(242,556),(247,470)];sl=[(250,386),(246,470),(231,562),(150,552),(150,386)];bs_=[(1118,386),(1108,470),(1098,552),(1040,540),(1040,386)]
    for a,b in((il,None),(m(il),None),(sl,mb(bs_)),(m(sl),bs_),(None,[(1120,386),(1290,386),(1300,470),(1290,502),(1120,502),(1110,470)])):
        A,B=D.cut(U,F,a,b)
        if B: D.add('Flap',A,B,ves,.005,side=one);D.rim('FlapRim',A,B,trim,.0032,.8)
    D.studs('front',[(248,540),(268,548),(292,553),(303,517),(256,515),(310,480),(228,520),(236,480)]+m([(248,540),(268,548),(292,553),(303,517),(256,515),(310,480),(228,520),(236,480)]),2.6,gold);D.studs('back',[(1172,430),(1205,428),(1238,430),(1170,457),(1205,450),(1240,457),(1170,487),(1205,471),(1205,491),(1240,487)],2.6,gold)
    BU,BF=D.shell(lambda p:(p[:,2]>z(445))&(p[:,2]<z(370))&(D.arm<.3),.022,24,.3);D.patch('Belt',BU,BF,lea,[(200,389),(C,388),(464,389),(464,417),(C,421),(200,417)],[(1080,392),(1330,392),(1330,417),(1080,417)],.002,.006,side=one);D.frame_('front',334,406,20,17,gold,.0046,.006)
    props(D,G,gold)
def props(D,G,gold):
    import gear
    from gear import frame,grip
    P=gear.Gear(D,G);bag=P.mat('Bag',.46,.35,.8,tint=1.05);sw=P.mat('SwordM',.30,.55,.7);sc=639./1536
    f=lambda x0,y0,x1,y1,ox=646,oy=433:tuple(v/sc for v in(x0-ox,y0-oy,x1-ox,y1-oy))
    R1=f(930,476,1070,652);R2=f(1108,464,1246,652)
    for v,x,y,h in(('front',272,415,.175),('front',393,415,.170),('back',1128,415,.165),('back',1281,415,.165)):
        q=D.on(v,x,y+40,.0);n=q[1];p=q[0]+n*.030;p[2]=D.z(y+5,v)-h;P.loft('Pouch',R1,h,bag,frame(p,(0,0,1),(np.cross(n,[0,0,-1.]))),depth=.72,step=5,sides=32,uvin=.95)
    # sword in its scabbard at the left hip
    q=D.on('front',415,398,.0);p=np.array([q[0][0]+.075,q[0][1]+.10,D.z(398)]);zv=np.array([.16,.48,-1.]);zv/=np.linalg.norm(zv);P.slab('Sword',f(816,440,888,852),.98,.034,sw,frame(p-zv*.20,-zv,(.0,-1,-.45)),edge=14,org=(.55,0.),pw=.5)
    if D.MOVE:
        p=G['PJ'];c=np.array(p['hand_r'])*.35+np.array(p['middle_01_r'])*.65+np.array([0,0,.020]);P.loft('OpenBag',R2,.185,bag,frame(c,(0,0,1)),depth=.85,step=4,sides=36,uvin=.94)
        co=np.random.RandomState(2)
        for i in range(26):
            a=co.rand()*6.28;r=.046*co.rand()**.5;D.solid;P.turned('Coin',[(.014,0),(.0148,.0006),(.0148,.0022),(.014,.0028)],gold,frame(c+[r*math.cos(a),r*math.sin(a)*.85,.170+.012*co.rand()],(co.normal(0,.35),co.normal(0,.35)-.2,1)),20)
        for s,fi in(('r','middle'),('r','index'),('l','ring')):
            a,b=np.array(p[f'{fi}_01_{s}']),np.array(p[f'{fi}_02_{s}']);c=a*.45+b*.55;T=(b-a)/np.linalg.norm(b-a);u=np.cross(T,[0,0,1.]);u/=np.linalg.norm(u);w=np.cross(T,u);t=np.linspace(0,2*np.pi,33)[:-1];D.tube('FRing',np.array([c+.0118*(u*math.cos(k)+w*math.sin(k)) for k in t]),.0026,gold,.7,up=T,closed=True,sides=10,move=False)
