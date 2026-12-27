import numpy as np,math
from dress import *
# outline points are read off a 1.7x contact sheet of the outfit painting
A_=lambda P:[(40+x/1.7,100+y/1.7) for x,y in P]
B_=lambda P:[(40+x/1.7,540+(y-784)/1.7) for x,y in P]
K_=lambda P:[(980+(x-852)/1.7,100+y/1.7) for x,y in P]
L_=lambda P:[(980+(x-852)/1.7,540+(y-784)/1.7) for x,y in P]
S_=lambda P:[(590+(x-1738)/1.7,100+y/1.7) for x,y in P]
m=lambda P,c=445:[(2*c-x,y) for x,y in P]
bk=lambda P:[(1742-x,y) for x,y in P]
full=lambda P,c=445:P+m(P,c)[::-1]
Y=lambda d:100+d/1.7
Y2=lambda d:540+(d-784)/1.7
POSE=dict(r=dict(u=(-.56,.04,-1),l=(-.40,-.20,-1),h=(-.10,-.18,-1),curl=(16,18,12)),l=dict(u=(.40,.02,-1),l=(.30,-.34,-1),h=(.10,-.55,-1),curl=(60,72,42),palm=(0,-1,-.1)))
HIDE=[S_([(1985,165),(2165,165),(2125,330),(2115,365),(1990,365),(1995,260)]),S_([(1990,400),(2115,400),(2112,600),(2070,745),(1980,745),(1990,600)])]
FILL={0:(.42,.41,.395),1:(.38,.245,.165)}
def build(D,G):
    z=D.z;one=lambda p:np.ones(len(p));zero=lambda p:np.zeros(len(p));st=D.mat('Steel',.34,.72,'steel',gold=.5,bump=.6,tint=(1.32,1.32,1.33));lea=D.mat('Leather',.50,0,'leather',spec=.5);lear=D.mat('LeatherR',.50,0,'leather',spec=.5,raw=True);pl=D.mat('Plates',.52,0,'leather',spec=.45,tint=(.70,.58,.52));base=D.mat('Pelt',.9,0,'cloth',gold=0,bump=.8);gold=D.plain('Gold',(.66,.42,.15),.30,1,80,.5);dark=D.plain('DarkLeather',(.085,.036,.019),.5,0,120,.6,.3);sole=D.plain('SoleM',(.045,.027,.016),.6,0,90,.6,.3);down=lambda P,N:np.tile([0,0,-1.],(len(P),1))
    # boots
    yh=D.V[D.V[:,2]<.05][:,1].max();U,F=D.shell(lambda p:(p[:,2]<z(662))&((p[:,2]>.045)|((p[:,2]>.012)&(p[:,1]>yh-.062))),.010,14);U,F=D.hug(U,F,zone=lambda v,x,y:868<y<920,lim=20);D.add('Boots',U,F,lea,.004,side=one);D.rim('BootRim',U,F,dark,.0036,.8);D.cover(U,F);D.shoes(lea);D.soles(sole,.010,.016,.013,.012);D.hide(lambda p:p[:,2]<z(690))
    knee=[(250,940),(318,897),(385,945),(370,985),(362,1010),(307,1075),(255,1010),(262,985),(250,960)];shin=[(230,1045),(262,1005),(307,1060),(355,1005),(367,1060),(360,1120),(288,1178),(216,1118)];grv=[(218,1105),(288,1160),(360,1105),(352,1190),(332,1240),(322,1335),(312,1352),(272,1330),(230,1348),(233,1240)];calf=[(1075,1060),(1140,1050),(1215,1080),(1190,1158),(1070,1125)]
    PU,PF=D.shell(lambda p:(p[:,2]<z(585))&(p[:,2]>z(885))&(D.arm<.3),.016,14)
    for f_ in(lambda P:P,m):
        g_=(lambda P:P) if f_ is not m else (lambda P:m(P,1297))
        for n,a,b,l in(('Greave',grv,None,.001),('Shin',shin,calf,.006),('Knee',knee,None,.011)):
            A,B=D.patch(n,PU,PF,st,B_(f_(a)),L_(g_(calf)) if b else None,l,.0035,side=one)
            if A is not None: D.rim(n+'Rim',A,B,gold,.0040,.75)
        D.studs('front',B_(f_([(262,942),(372,945),(318,908),(232,1063),(362,1078),(233,1265),(322,1265),(300,1068),(288,1170)])),2.8,gold)
        D.disc
        for i in range(4):
            y=1395+18*i;D.strap('Lace',B_(f_([(252,y),(272,y+9),(292,y+16)])),2.6,dark,lift=.004,flat=.8,n=10);D.strap('Lace',B_(f_([(294,y),(272,y+9),(250,y+16)])),2.6,dark,lift=.005,flat=.8,n=10)
    # bodice and breastplate: built over her own shape
    U,F=D.shell(lambda p:(p[:,2]>z(320))&(p[:,2]<z(170))&(D.arm<.50),.0040,4);A,B=D.cut(U,F,A_(full([(445,250),(418,212),(385,190),(345,165),(300,165),(285,215),(288,280),(325,298),(345,330),(445,312)])),K_(full([(1297,150),(1200,150),(1180,215),(1150,262),(1187,305),(1190,342),(1297,322)],1297)));D.add('Bodice',A,B,D.plain('BodiceLea',(.150,.066,.034),.55,0,120,.7,.35),.0025);D.cover(A,B);D.rim('BodiceRim',A,B,dark,.0028,.7)
    U,F=D.shell(lambda p:(p[:,2]>z(320))&(p[:,2]<z(180))&(D.arm<.42),.0085,6);A,B=D.cut(U,F,A_(full([(445,238),(420,205),(388,186),(352,182),(326,190),(310,215),(301,255),(303,285),(325,305),(345,312),(342,352),(375,338),(410,326),(445,323)])),K_(full([(1297,160),(1235,160),(1205,230),(1165,275),(1185,312),(1187,356),(1240,338),(1297,331)],1297)));D.add('Cuirass',A,B,st,.0036,side=one);D.cover(A,B);D.rim('CuirassRim',A,B,gold,.0034,.8)
    for f_ in(lambda P:P,m):
        D.strap('CupBand',A_(f_([(330,190),(365,186),(395,196),(422,224),(444,266)])),9,gold,lift=.002,flat=.30);D.strap('CupUnder',A_(f_([(444,268),(428,290),(395,306),(355,312),(322,306)])),6,gold,lift=.001,flat=.35);D.strap('Hem',A_(f_([(444,326),(410,330),(375,342),(345,354)])),6,gold,lift=.001,flat=.35);D.studs('front',A_(f_([(372,188),(405,206),(430,238),(352,186),(370,322),(362,336)])),2.4,gold,.004)
    # collar and twisted necklace
    U,F=D.shell(lambda p:(p[:,2]>z(205))&(p[:,2]<z(145))&(D.arm<.3),.007,8);A,B=D.cut(U,F,A_([(345,172),(350,118),(368,92),(388,92),(404,126),(400,142),(385,152),(372,175)]),K_(full([(1297,88),(1225,88),(1205,130),(1200,170),(1297,170)],1297)));D.add('Collar',A,B,lear,.004,side=zero);D.rim('CollarRim',A,B,dark,.0032,.8);A2,B2=D.cut(U,F,A_(m([(345,172),(350,118),(368,92),(388,92),(404,126),(400,142),(385,152),(372,175)])),None);D.add('CollarL',A2,B2,lear,.004,side=zero);D.rim('CollarRim',A2,B2,dark,.0032,.8)
    P=[D.on('front',x,y,.006)[0] for x,y in A_([(398,128),(412,137),(430,143),(445,145),(460,143),(478,137),(492,128)])];D.rope('Necklace',smoothline(np.array(P),1),.0050,D.plain('OldGold',(.40,.23,.085),.42,.8,120,.5),pitch=.022)
    # skirt: pelt under three rows of leather plates
    e=[(443,293),(487,268),(550,234),(605,208),(665,186),(760,184)];cv=lambda P:[(Y(y),40+x/1.7) for y,x in P];sv=lambda P:[(Y(y),590+(x-1738)/1.7) for y,x in P]
    ff=sv([(443,1905),(480,1893),(550,1886),(680,1880),(760,1886)]);bb=sv([(443,2105),(487,2130),(560,2196),(640,2214),(760,2216)]);LU,LF=D.lathe_px(Y(436),Y(752),cv(e),cv([(y,890-x) for y,x in e]),ff,bb,90,360,2.25,.5,gap=.013,snug=.42);D.cover(LU,LF)
    A,B=D.cut(LU,LF,A_([(60,540),(830,540),(830,672),(700,672),(640,652),(580,662),(520,686),(445,716),(370,686),(310,662),(250,672),(185,672),(60,672)]),K_([(960,540),(1640,540),(1640,664),(1540,664),(1440,652),(1360,672),(1297,702),(1234,672),(1160,652),(1060,664),(960,664)]));A=A-normals(A,B)*.010;zc=z(Y(500));D.add('PeltSkirt',A,[f for f in B if A[list(f)][:,2].mean()<=zc],base,.004,side=one);D.add('SkirtTop',A,[f for f in B if A[list(f)][:,2].mean()>zc],D.plain('BodiceLea2',(.150,.066,.034),.55,0,120,.7,.35),.004);SA,SB=A,B
    T1=[(445,713),(420,705),(395,690),(385,650),(345,650),(340,605),(310,600),(285,650),(240,658),(213,625),(100,625)];T2=[(445,692),(410,684),(406,592),(370,588),(325,596),(302,564),(270,598),(205,612),(100,612)];T3=[(445,566),(410,566),(398,536),(370,546),(318,534),(235,556),(100,556)]
    R1=[(1297,688),(1255,668),(1210,655),(1205,625),(1150,630),(1110,630),(1070,645),(940,645)];R2=[(1297,598),(1232,574),(1225,610),(1165,628),(1150,600),(1070,605),(940,605)];R3=[(1297,492),(1250,492),(1200,545),(1135,550),(1085,545),(940,545)]
    for n,a,b,l in(('Plates1',T1,R1,.001),('Plates2',T2,R2,.007),('Plates3',T3,R3,.013)):
        A,B=D.patch(n,LU,LF,pl,A_(full([(445,520)]+a+[(100,466)])),K_(full([(1297,436)]+b+[(940,436)],1297)),l,.0045,side=one);D.rim(n+'Rim',A,B,dark,.0034,.8,pick=lambda P:P[:,2]<z(Y(480)))
    A,B=SA,SB;cm=np.array([A[list(a)].mean(0) for a in B]);ym=A[:,1].mean();qf,qb=D.to('front',cm),D.to('back',cm);pf_=A_(full([(445,430)]+[(x,y-14) for x,y in T1]+[(0,600),(0,430)]));pb_=K_(full([(1297,430)]+[(x,y-14) for x,y in R1]+[(800,630),(800,430)],1297));un=np.where(cm[:,1]<ym,pip(pf_,qf[:,0],qf[:,1]),pip(pb_,qb[:,0],qb[:,1]));low=[a for a,k in zip(B,un) if not k];D.fur(A,low,5200,.046,lambda P,N:N*.18+[0,0,-1.],.0062,stand=.16)
    D.studs('front',[p for q in(lambda P:P,m) for p in A_(q([(243,545),(285,545),(320,582),(222,600),(262,585),(352,632),(238,640),(280,636),(390,655),(415,672),(455,698)]))],3.0,gold,.005);D.studs('back',[p for q in(lambda P:P,lambda P:m(P,1297)) for p in K_(q([(1210,527),(1120,532),(1233,553),(1297,582),(1165,612),(1090,598),(1245,640),(1297,664),(1205,640),(1082,630)]))],3.0,gold,.005)
    A,B=D.patch('Belt',LU,LF,pl,A_(full([(445,484),(370,480),(310,456),(285,440),(100,440),(100,470),(268,488),(340,520),(405,541),(445,546)])),K_(full([(1297,434),(1160,434),(1000,434),(1000,488),(1125,488),(1297,488)],1297)),.019,.006,side=one);D.rim('BeltRim',A,B,dark,.0040,.8)
    D.studs('front',[p for q in(lambda P:P,m) for p in A_(q([(368,519),(384,522),(300,492)]))],2.8,gold,.005)
    import gear
    from gear import frame,grip
    P=gear.Gear(D,G);br=P.mat('Brass',.36,.80,1.2,tint=1.12)
    def badge(rc,x,y,r,lift,v='front'):
        q=D.on(v,x,y,lift);n=q[1]+[0,0,.10];n=n/np.linalg.norm(n);u=np.array([0,0,1.]);u=u-(u@n)*n;P.slab('Badge',rc,2*r,.020,br,frame(q[0],u,np.cross(-n,u)),edge=16,org=(.5,.5),only='torso')
    x,y=A_([(445,524)])[0];badge((1238,250,1498,518),x,y,D.px(27),.020)
    # pelt mantle, shoulder plates
    D.reg=None;SU,SF=D.shell(lambda p:(D.arm>.12)&(D.hand<.3),.024,26)
    for f_ in(lambda P:P,m):
        g_=(lambda P:P) if f_ is m else (lambda P:m(P,1297))
        for n,a,b,l in(('Lame2',[(190,240),(245,224),(312,208),(302,245),(262,254),(190,268)],[(1040,238),(1135,224),(1168,215),(1155,250),(1125,264),(1040,260)],.0),('Lame1',[(190,205),(265,186),(328,176),(322,205),(275,213),(240,220),(190,226)],[(1040,195),(1110,178),(1168,186),(1162,212),(1135,221),(1040,226)],.007)):
            A,B=D.patch(n,SU,SF,st,A_(f_(a)),K_(g_(b)),l,.0036,side=one)
            if A is not None: D.rim(n+'Rim',A,B,gold,.0038,.8)
    MU,MF=D.shell(lambda p:(p[:,2]>z(260))&(p[:,2]<z(140))&(D.arm<.92),.022,30,.2)
    mf=[(200,150),(212,120),(250,90),(320,60),(358,60),(352,120),(340,142),(320,152),(300,158),(260,158)];mb_=[(1297,86),(1297,200),(1240,196),(1165,168),(1100,152),(1048,148),(1070,120),(1130,60),(1297,60)]
    for q in(A_(mf),A_(m(mf))):
        A,B=D.cut(MU,MF,q,None);D.add('Pelt',A,B,base,.004,side=one);D.cover(A,B);D.fur(A,B,3000,.040,lambda P,N:np.stack([np.sign(P[:,0])*.75,N[:,1]*.5,-.75+0*P[:,0]],1),.0066,seed=3)
    A,B=D.cut(MU,MF,None,K_(full(mb_,1297)));D.add('PeltBack',A,B,base,.004,side=one);D.fur(A,B,6500,.055,lambda P,N:np.stack([P[:,0]*2.2,N[:,1]*.5,-1+0*P[:,0]],1),.0066,seed=5)
    D.reg='torso'
    for x,y in A_([(348,163),(542,163)]): badge((1290,608,1443,764),x,y,D.px(17),.016)
    # bracers with pelt cuffs
    D.reg=None;U3,F3=D.shell(lambda p:(D.arm>.5)&(D.hand<.75),.010,12)
    for f_ in(lambda P:P,m):
        h_=(lambda P:K_(bk(P)))
        A,B=D.patch('Bracer',U3,F3,st,A_(f_([(118,398),(215,455),(196,482),(138,558),(74,534),(100,470)])),h_(f_([(118,398),(215,455),(196,482),(138,558),(74,534),(100,470)])),.0,.004);D.rim('BracerRim',A,B,gold,.0036,.8)
        for c in([(105,362),(180,350),(252,415),(228,466),(205,462),(110,408)],[(66,536),(142,556),(136,592),(48,578)]):
            A,B=D.cut(U3,F3,A_(f_(c)),h_(f_(c)));D.add('CuffPelt',A,B,base,.003);D.fur(A,B,900 if c[0][1]<400 else 520,.026,lambda P,N:N*.7+[0,0,-.5],.0050,stand=.5,seed=7)
    D.furdone();D.reg='torso'
    # sword at her right hip, shield under her left hand
    q=D.on('front',*A_([(262,500)])[0],.0);p=q[0]+np.array([-.030,.020,-.045]);zv=np.array([-.16,.16,-1.]);zv/=np.linalg.norm(zv);sw=P.mat('SwordM',.40,.45,.9);P.slab('Sword',(848,16,1018,984),.92,.036,sw,frame(p-zv*.19,-zv,(.9,-.55,.0)),edge=16,org=(.5,0.),pw=.5)
    if D.MOVE:
        c,a=grip(G,'l');fl=-G['FLOOR'];H=c[2]+.012-fl;sh=P.mat('ShieldM',.46,.15,.9);yaw=math.radians(14);w=350/942*H/2
        P.slab('Shield',(48,34,408,980),H,.030,sh,frame((c[0]+.035,c[1]-.012,fl),(0,0,1),(math.cos(yaw),math.sin(yaw),0)),edge=5,org=(.5,1.),back=(440,34,792,980),bend=lambda P_:P_+np.c_[0*P_[:,0],.050*(P_[:,0]/w)**2-.018,0*P_[:,0]])
    G['SPAN']=1.05
