import bpy
import numpy as np,math
from dress import *
C=295.;Cb=1244.
POSE=dict(r=dict(u=(-.46,.02,-1),l=(-.30,-.30,-1),h=(-.12,-.26,-1),curl=(48,58,34),palm=(0,-1,.2)),l=dict(u=(.46,.02,-1),l=(.30,-.30,-1),h=(.12,-.26,-1),curl=(48,58,34),palm=(0,-1,.2)))
HIDE=[[(655,190),(782,190),(785,330),(790,420),(815,480),(830,578),(768,588),(752,500),(700,420),(658,330)],[(1105,90),(1375,90),(1388,345),(1350,398),(1290,362),(1190,362),(1140,398),(1092,345)]]
m=lambda P:[(2*C-x,y) for x,y in P]
mb=lambda P:[(2*Cb-x,y) for x,y in P]
FILL={1:(.375,.225,.155)}
def build(D,G):
    z=D.z;one=lambda p:np.ones(len(p));zero=lambda p:np.zeros(len(p));cl=D.mat('Robe',.86,0,'cloth',bump=.8,gold=.4,sheen=.12);sto=D.mat('Stole',.78,0,'cloth',gold=.7,bump=.5);gold=D.plain('GoldTrim',(.46,.23,.055),.55,.35,140,.55,.3);rp=D.plain('Rope',(.42,.22,.060),.75,0,240,.6,.5);lea=D.plain('Leather',(.085,.040,.020),.5,0,120,.6,.35);sole=D.plain('SoleM',(.070,.038,.022),.6,0,90,.6,.35);br=D.plain('Brass',(.42,.25,.085),.36,1,70,.45,.2)
    U,F=D.shell(lambda p:(p[:,2]<z(420))&(p[:,2]>z(852))&(D.arm<.3),lambda p:.014+.045*smooth(z(690),z(780),p[:,2])*smooth(z(852),z(822),p[:,2]),16);U,F=D.hug(U,F,zone=lambda v,x,y:795<y<843,lim=36,views=('front',));U=D.folds(U,F,.014);D.add('Trousers',U,F,cl,.004,side=lambda p:smooth(z(800),z(812),p[:,2]));D.cover(U,F)
    D.hide(lambda p:(p[:,2]<z(440))&(p[:,2]>z(835))&(np.abs(p[:,0])<.36)&(G['armv']<.3))
    # sleeveless robe
    U,F=D.shell(lambda p:(p[:,2]>z(420))&(p[:,2]<z(118))&((p[:,2]<z(156))|(p[:,1]>G['PJ0']['neck_01'][1]-.018))&(D.arm<.62),lambda p:.015+.012*smooth(z(200),z(150),p[:,2]),14,.25);U=D.folds(U,F,.008)
    f_=[(294,364),(272,325),(262,255),(247,200),(246,158),(256,126),(215,134),(200,165),(174,182),(190,215),(196,245),(188,294),(181,352),(190,402),(294,402)];b_=[(Cb,130),(1190,132),(1120,176),(1101,184),(1118,225),(1121,280),(1116,340),(1120,402),(Cb,402)]
    A1,B1=D.cut(U,F,f_,[(Cb-1 if False else x,y) for x,y in mb(b_)]);A2,B2=D.cut(U,F,m(f_),b_)
    for n,(A,B) in(('RobeR',(A1,B1)),('RobeL',(A2,B2))): D.add(n,A,B,cl,.006,side=one);D.cover(A,B);D.rim(n+'Trim',A,B,gold,.0042,.7,pick=lambda P:(P[:,2]>z(385))&~((np.abs(P[:,0])<.03)&(P[:,1]>0)))
    lp=[(258,128),(216,134),(199,166),(216,196),(238,226),(262,258),(249,202),(247,158)]
    for a,b in((lp,mb([(Cb,128),(1192,130),(1150,160),(1165,205),(1205,225),(Cb,230)])),(m(lp),[(Cb,128),(1192,130),(1150,160),(1165,205),(1205,225),(Cb,230)])):
        A,B=D.patch('Hood',U,F,cl,a,b,.010,.008,.016,side=zero)
        if A is not None: D.rim('HoodTrim',A,B,gold,.0040,.7,pick=lambda P:~((np.abs(P[:,0])<.03)&(P[:,1]>0)))
    # layered skirt
    L=[(378,196),(405,186),(440,170),(534,138),(673,107),(772,94),(832,96)];Rr=[(378,397),(405,398),(452,424),(540,454),(667,487),(761,499),(832,498)];Fd=[(378,810),(405,818),(511,838),(611,850),(775,872),(832,872)];Bk=[(378,664),(411,661),(452,650),(511,633),(652,605),(757,600),(832,608)]
    U,F=D.lathe_px(378,830,L,Rr,Fd,Bk,140,400,2.2,1.7);na=400;R=U.reshape(-1,na,3);nz=len(R);th=np.linspace(0,2*np.pi,na,endpoint=False);t=np.linspace(0,1,nz)[:,None];w=(np.sin(th*17+.6)+.5*np.sin(th*9+2.1))[None]*.014*smooth(.2,1.,t);d=R-R.mean(1,keepdims=True);d[...,2]=0;d/=np.linalg.norm(d,axis=2)[...,None];U=(R+d*w[...,None]).reshape(-1,3);D.cover(U,F)
    f_=[(60,778),(94,778),(118,800),(140,790),(165,770),(230,775),(272,808),(284,780),(320,826),(332,806),(370,780),(430,768),(470,800),(499,778),(560,778),(560,370),(60,370)];b_=[(1000,778),(1037,778),(1070,795),(1110,770),(1160,765),(1243,810),(1320,765),(1380,770),(1420,793),(1450,778),(1490,778),(1490,370),(1000,370)]
    A,B=D.cut(U,F,f_,b_);D.add('Skirt',A,B,cl,.005,side=one,inset=5.);D.rim('SkirtTrim',A,B,gold,.0040,.7,pick=lambda P:P[:,2]<z(500))
    for q in([(229,400),(261,400),(258,560),(255,715),(179,683),(205,540)],[(342,400),(374,400),(400,540),(426,678),(357,715),(348,560)]): A,B=D.patch('Stole',U,F,sto,q,None,.014,.005,side=zero);D.rim('StoleRim',A,B,gold,.0030,.7)
    # rope belt with knot and tassels
    U2,F2=D.lathe_px(360,404,[(360,196),(404,188)],[(360,398),(404,406)],[(360,822),(404,826)],[(360,664),(404,660)],12,200,2.2,0);R=U2.reshape(-1,200,3)
    for y in(371,393): i=int(np.argmin(np.abs(R[:,:,2].mean(1)-z(y))));c=R[i].mean(0);q=R[i]+(R[i]-c)/np.linalg.norm(R[i]-c,axis=1)[:,None]*.014;D.rope('RopeBelt',q,.0170,rp,True)
    fr=R[6,np.argmin(R[6][:,1])][1]-.030;kc=np.array([(304-C)*D.px(1),fr,z(382)]);t=np.linspace(0,2*np.pi,40)[:-1]
    for ax,rr,dy in((.5,.034,0),(-.7,.032,-.014),(1.4,.026,-.026)): D.rope('Knot',np.array([kc+[rr*math.cos(a)*math.cos(ax)-rr*.8*math.sin(a)*math.sin(ax),dy+.012*math.sin(2*a),rr*math.cos(a)*math.sin(ax)+rr*.8*math.sin(a)*math.cos(ax)] for a in t]),.0145,rp,True)
    for x,y1,y2 in((283,508,582),(321,552,625)):
        P=[kc+[(x-304)*D.px(.6),-.004,-.020]]
        for y in np.linspace(425,y1,8): q=D.on('front',x,y,.016);P.append(q[0])
        P=smoothline(np.array(P),2);D.rope('RopeEnd',P,.0135,rp);D.tassel(P[-1],D.px(y2-y1)*.80,.021,rp)
    # sandals
    U3,F3=D.shell(lambda p:p[:,2]<z(845),.006,6)
    for y0,y1 in((853,873),(884,902)): k=[a for a in F3 if all(z(y1)<U3[i][2]<z(y0) for i in a)];D.add('AnkleStrap',U3,k,D.mats.setdefault('l',D.mat('StrapL',.5,0,'leather',spec=.5)),.006,side=one);D.rim('AnkleRim',U3,k,lea,.0028,.8)
    for sd in(1,-1):
        ft=D.V[(D.V[:,2]<.10)&(D.V[:,0]*sd>0)];y0,y1=ft[:,1].min(),ft[:,1].max();cx=lambda y:ft[np.abs(ft[:,1]-y)<.014][:,0]
        for a,b,w in((.24,.30,.013),(.40,.36,.014),(.38,.62,.013),(.62,.40,.013)):
            P_=[]
            for u in np.linspace(0,1,30):
                y=y0+(y1-y0)*(a+(b-a)*u);X=cx(y);x=X.min()-.006+(np.ptp(X)+.012)*u;r=D.tree.ray_cast(Vector((x,y,.30)),Vector((0,0,-1)));P_.append(np.array(r[0])+[0,0,.004] if r[0] and r[0][2]<.17 else np.array([x,y,.004]))
            D.tube('FootStrap',smoothline(np.array(P_),3),w,lea,.28,sides=12,up=np.array([0,0,1.]))
        ank=np.array(G['PJ0']['foot_l' if sd>0 else 'foot_r']);hl=np.array([ank[0],y1+.006,.05]);D.tube('HeelStrap',smoothline(np.array([[ank[0]-.052,ank[1]-.02,.012],[ank[0]-.050,ank[1]+.03,.05],[ank[0]-.026,y1-.004,.062],[ank[0],y1+.006,.064],[ank[0]+.026,y1-.004,.062],[ank[0]+.050,ank[1]+.03,.05],[ank[0]+.052,ank[1]-.02,.012]]),1),.010,lea,.35,sides=10)
    D.soles(sole,.002,.030,.0,.014)
    bell(D,G,br,lea)
def bell(D,G,br,lea):
    import gear
    from gear import frame
    P=gear.Gear(D,G);k=1536/639.;wd=D.plain('Wood',(.105,.040,.018),.55,0,40,.40,.4);px=D.px(1);z=D.z
    back=max(D.on('back',Cb,y,.0)[0][1] for y in(200,250,300,340));W=247*px;zb=z(352);top=z(108);H=top-zb;y0=back+.030;x0=W/2-.03;sp=.84;yc=y0+.170;yr=yc+.125
    mv=D.MOVE
    def plate(p,n):
        D.MOVE=None
        for q in(-.018,.018): D.disc('Bolt',p+[0,n*.030,q],np.array([0,float(n),0]),.0075,br,.004,1.,None,16)
        D.MOVE=mv
    for sx in(-1,1):
        xt=sx*x0*sp;P.box('Post',(sx*x0,y0,zb),(xt,y0,top),.050,.044,wd,(0,1,0));P.box('TopArm',(xt,y0-.05,top),(xt,yr+.05,top),.048,.046,wd,(1,0,0));P.box('Stay',(sx*x0*.93,y0+.01,z(215)),(xt,yr-.03,top-.02),.036,.034,wd,(1,0,0))
        for t in(.05,.72): p=np.array([sx*x0*(1+(sp-1)*t),y0,zb+H*t]);P.box('Brace',p-[0,0,.034],p+[0,0,.034],.066,.060,br,(0,1,0),.003);plate(p,1);plate(p,-1)
        for y in(y0,yr): p=np.array([xt,y,top]);P.box('Brace',p-[0,0,.032],p+[0,0,.032],.064,.060,br,(0,1,0),.003);plate(p,1 if y>y0 else -1)
    for y in(y0,yr): P.box('TopBeam',(-x0*sp-.06,y,top),(x0*sp+.06,y,top),.050,.046,wd,(0,1,0))
    P.box('LowBeam',(-x0,y0,zb+.03),(x0,y0,zb+.03),.044,.040,wd,(0,1,0))
    zt=z(58);zl=z(300);BH=zt-zl;ys=np.array([500,506,520,560,585,605,622,636,642])-433.;hw=np.array([22,46,51,55,60,67,75,79,76])*(200*px/2)/(79*BH/142);cx=1419-1293.;mt=P.mat('Bell',.30,.85,.9,tint=1.25);uv0=P.im
    P.loft('Bell',(0,ys[0]*k,10,ys[-1]*k),BH,mt,frame((0,yc,zl),(0,0,1),(1,0,0)),sides=64,step=3,W=(ys*k,(cx-hw)*k,(cx+hw)*k),uvin=.90*79*BH/142/(200*px/2),depth=.76)
    P.turned('Crown',[(.075,-.012),(.070,.012),(.052,.030),(.026,.040),(.018,.052),(.029,.066),(.031,.080),(.022,.096),(.001,.102)],br,frame((0,yc,zt),(0,0,1)));D.MOVE=None;D.solid('Clapper',*D.ball((0,yc,zl-.010),.036),br);D.tube('ClapRod',np.array([[0,yc,zl+.02],[0,yc,zl+.3]]),.010,br,1.,up=np.array([1.,0,0]),move=False);D.MOVE=mv
    for ob in bpy.data.objects: # the frame would throw hard bars of shadow across his bare head
        if ob.name.split('.')[0] in('Post','TopArm','Stay','Brace','TopBeam','LowBeam','Bell','Crown','Clapper'): ob.visible_shadow=ob.visible_diffuse=ob.visible_glossy=False
    G['SPAN']=1.12
