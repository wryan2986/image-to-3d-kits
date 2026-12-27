import numpy as np
from dress import *
POSE=dict(r=dict(u=(-.42,-.10,-1),l=(-.42,-.95,.16),h=(-.05,-1,.04),curl=(62,74,44),palm=(0,0,1)),l=dict(u=(.42,.04,-1),l=(.26,-.22,-1),h=(.10,-.20,-1),curl=(14,16,10)))
HIDE=[[(758,345),(800,345),(792,400),(782,440),(778,470),(772,520),(768,552),(740,552),(724,520),(724,480),(738,440),(742,390)],[(752,190),(806,185),(818,250),(806,350),(752,350),(748,260)]]
C=311.;Cb=1231.
def build(D,G):
    H=D.H;lea=D.mat('Leather',.52,0,'leather',spec=.5);trs=D.mat('Trousers',.60,0,'leather',bump=.8);coat=D.mat('Coat',.62,0,'leather',bump=.5);gold=D.plain('Gold',(.72,.44,.15),.30,1,80,.5);dark=D.plain('DarkLeather',(.060,.032,.020),.5,0,120,.6,.3);sole=D.plain('SoleM',(.040,.024,.016),.6,0,90,.6,.3)
    z=D.z
    # trousers and boots
    U,F=D.shell(lambda p:(p[:,2]<z(352))&(p[:,2]>z(790))&(D.arm<.3),.007,10);U=D.folds(U,F,.012) if False else U;D.add('Trousers',U,F,trs,.003,side=lambda p:smooth(z(560),z(600),p[:,2]))
    bt=lambda p:(p[:,2]<z(738));U,F=D.shell(lambda p:bt(p)&((p[:,2]>.045)|((p[:,2]>.012)&(p[:,1]>D.V[D.V[:,2]<.05][:,1].max()-.062))),.015,20);U,F=D.hug(U,F,zone=lambda v,x,y:(815 if v=='front' else 800)<y<930,lim=22);D.shoes(lea);U=D.folds(U,F,.010);D.add('Boots',U,F,lea,.005,inset=9.,side=lambda p:smooth(z(800),z(822),p[:,2]));D.cover(U,F);D.soles(sole,.008,.014,.016,.015)
    for x,sg in((211,1),(407,1)):
        r=D.on('front',x,833,.006)
        if r: D.buckle(r[0],r[1],np.array([0,0,1.]),D.px(9),D.px(9),gold)
    D.hide(lambda p:(p[:,2]<z(790))&(np.abs(p[:,0])<.4));D.hide(lambda p:(p[:,2]<z(470))&(np.abs(p[:,0])<.24))
    # corset
    cf=mir([(C,256),(303,257),(298,254),(288,243),(275,232),(262,225),(252,221),(244,222),(236,233),(226,246),(214,262),(214,300),(226,340),(210,372),(210,400),(240,425),(275,438),(C,461)],C)
    cb=mir([(Cb,372),(1217,377),(1150,366),(1140,340),(1140,250),(1150,260),(1158,267),(1180,272),(1212,274),(Cb,275)],Cb)
    U,F=D.shell(lambda p:(p[:,2]>z(470))&(p[:,2]<z(215))&(D.arm<.45),.0075,10,.25);A,B=D.cut(U,F,cf,cb);D.add('Corset',A,B,lea,.004,flip=dict(front=(1,311.),back=(1,Cb)),side=lambda p:np.ones(len(p)),sc=(.86,.97));D.cover(A,B);D.rim('CorsetRim',A,B,dark,.0030,.7,pick=lambda P:P[:,2]>z(300))
    for y in(313,353):
        r=D.on('front',312,y,.004);D.strap('Tab',[(286,y),(300,y),(312,y),(326,y),(337,y)],10,dark,lift=.003);D.buckle(r[0]+r[1]*.003,r[1],np.array([0,0,1.]),D.px(9),D.px(8),gold)
    # straps to the collar
    for sg in(1,-1):
        X=lambda x:C+sg*(x-C);pts=[(X(247),224),(X(251),210),(X(258),196),(X(268),178),(X(279),161)];D.strap('Halter',pts,15,dark,lift=.005,flat=.16)
        r=D.on('front',X(255),200,.008);D.buckle(r[0],r[1],np.array([sg*.35,0,1.]),D.px(10),D.px(8),gold)
        q_=D.on('front',X(279),161,.005)[0];zz=z(159);P=D.around([(sg*-62,z(157)),(sg*-100,z(153)),(sg*-140,z(160,'back')),(sg*-180,z(165,'back'))],.004);P=smoothline(np.r_[[q_-[0,.001,.006],q_],P],4);D.tube('Collar',P,D.px(8),dark,.16)
    r=D.on('back',1223,165,.008);D.buckle(r[0],r[1],np.array([0,0,1.]),D.px(13),D.px(9),gold)
    # back lacing
    L=[(1212,282),(1214,296),(1215,311),(1216,325),(1217,339),(1217,352),(1217,366)];R_=[(1246,282),(1244,296),(1242,311),(1241,325),(1240,339),(1240,352),(1241,366)]
    for a in L+R_:
        r=D.on('back',a[0],a[1],.002)
        if r: D.disc('Eyelet',r[0],r[1],.0032,gold,.002,.5,None,14)
    for i in range(6):
        for a,b in((L[i],R_[i+1]),(R_[i],L[i+1])): D.strap('Lace',[a,((a[0]+b[0])/2,(a[1]+b[1])/2),b],2.6,dark,'back',.0045,.8,10)
    # hips: long split coat and the layers over it
    lf=[(355,66),(385,90),(400,99),(440,124),(480,132),(520,139),(560,141),(600,139),(640,150),(680,165),(720,182),(745,191),(805,206)]
    U,F=D.lathe_px(362,806,[(y,C-w) for y,w in lf],[(y,C+w) for y,w in lf],[(355,674),(440,668),(540,676),(640,692),(742,716),(806,728)],[(355,798),(400,816),(440,838),(500,842),(560,836),(600,832),(640,838),(700,858),(745,874),(806,886)],100,320,2.25,1.);D.cover(U,F)
    pf=[(276,380),(276,436),(258,470),(240,520),(219,560),(208,640),(199,700),(187,798),(150,774),(100,738),(100,380)];pr=[(346,380),(352,420),(384,500),(402,560),(414,640),(424,700),(432,798),(470,776),(520,738),(520,380)]
    slitL=[(1228,415),(1226,480),(1224,560),(1222,803),(1140,776),(1134,802),(1085,772),(1030,742),(1030,362),(1228,362)];slitR=[(2*Cb-x,y) for x,y in slitL]
    ang=lambda xs,v:(lambda y:0)
    na=320;surf=(U,na);f_,b_=D.view['front'],D.view['back']
    def edge(P,back,sgn):
        """angle round the coat at which a painted edge lies, row by row"""
        nz=len(U)//na;R=U.reshape(nz,na,3);zz=R[:,:,2].mean(1);w=b_ if back else f_
        ys=np.arange(362,806,3.);an=[]
        for y in ys:
            i=int(np.argmin(np.abs(zz-float(D.Z(y)))));x=(np.interp(y,[q[0] for q in P],[q[1] for q in P])-w['c'])/w['px']*w['sg'];c=R[i];n_=na;v=[]
            for j in range(n_):
                p,q=c[j],c[(j+1)%n_]
                if ((p[1]>c[:,1].mean())==bool(back)) and (p[0]-x)*(q[0]-x)<=0: v.append((j+(x-p[0])/(q[0]-p[0]+1e-9))/n_*360)
            an.append(v[0] if v else (an[-1] if an else np.nan))
        an=np.array(an);g_=~np.isnan(an);an=np.interp(ys,ys[g_],an[g_]);k=np.hanning(17);k/=k.sum();an=np.convolve(np.pad(an,8,'edge'),k,'valid');return lambda y:float(np.interp(y,ys,an))
    FL=[(380,277),(436,276),(470,258),(520,240),(560,219),(640,208),(700,199),(798,187)];BL=[(400,1284),(420,1284),(560,1316),(700,1328),(802,1328+3)];CL=[(415,1233),(480,1235),(560,1237),(803,1241)]
    ip=lambda P:(lambda y:np.interp(y,[q[0] for q in P],[q[1] for q in P]))
    sF=ip([(420,674),(480,684),(560,702),(640,716),(720,728),(800,737)]);sB=ip([(420,826),(480,838),(560,834),(640,838),(700,853),(745,868),(800,872)]);bT=ip([(400,1177),(420,1175),(560,1145),(700,1134),(802,1132)]);bS=ip([(400,1112),(440,1096),(560,1088),(640,1078),(700,1058),(745,1044),(800,1036)])
    m2=lambda P,c:[(y,2*c-x) for y,x in P]
    for n,sgn in(('CoatL',-1),('CoatR',1)):
        # side panel: front trim to back trim, one picture wrapped round
        if sgn<0: a=edge(FL,0,-1);b=edge(BL,1,-1);e0=lambda y,a=a:a(y) if a(y)<=180 else a(y);cutf,cutb=pf,[(1284,415),(1294,480),(1316,560),(1328,700),(1331,802),(1376,772),(1431,742),(1431,362),(1284,362)]
        else: a=edge(m2(FL,C),0,1);b=edge(m2(BL,Cb),1,1);cutf,cutb=pr,[(2*Cb-x,y) for x,y in [(1284,415),(1294,480),(1316,560),(1328,700),(1331,802),(1376,772),(1431,742),(1431,362),(1284,362)]]
        A,B=D.cut(U,F,cutf,cutb);w=D.wrapper(surf,a,b,.52,None,lambda y:(sF(y),sB(y)),lambda y:(bS(y),bT(y)));D.add(n,A,B,coat,.005,wrap=w);D.rim(n+'Trim',A,B,gold,.0026,.7,pick=lambda P:P[:,2]<z(440))
        bk=[(1234,415),(1236,480),(1238,560),(1241,803),(1322,776),(1322,700),(1310,560),(1288,480),(1280,415)] if sgn<0 else [(2*Cb-x,y) for x,y in [(1234,415),(1236,480),(1238,560),(1241,803),(1322,776),(1322,700),(1310,560),(1288,480),(1280,415)]]
        A,B=D.cut(U,F,None,bk);A=A-normals(A,B)*.006;D.add(n+'Back',A,B,coat,.004,side=lambda p:np.zeros(len(p)));D.rim(n+'BackTrim',A,B,gold,.0026,.7,pick=lambda P:P[:,2]<z(420))
    # inner lining layer that shows under the hem
    hip=[(385,60)]
    D.patch('FlapL',U,F,lea,[(206,392),(262,398),(276,440),(250,480),(212,512),(160,560),(150,520),(165,430)],[(1262,398),(1310,408),(1345,436),(1372,470),(1372,560),(1330,520),(1296,478),(1275,440)],.007,.006)
    D.patch('FlapR',U,F,lea,[(352,414),(424,430),(455,500),(460,560),(420,525),(392,490),(366,440)],[(1200,398),(1150,408),(1110,436),(1080,470),(1078,560),(1130,520),(1165,478),(1187,440)],.007,.006)
    D.patch('Pouch',U,F,lea,[(204,404),(222,414),(246,428),(238,455),(228,470),(222,496),(206,494),(170,482),(178,452),(186,430)],None,.008,.008,.014)
    D.patch('PouchLid',U,F,lea,[(204,404),(222,414),(246,428),(238,455),(222,466),(196,464),(178,452),(186,430)],None,.018,.007,.010)
    # the tabs under the belt
    tz,tf=D.shell(lambda p:(p[:,2]<z(420))&(p[:,2]>z(500))&(D.arm<.3),.014,14,.4);D.patch('Tabs',tz,tf,lea,[(258,430),(262,461),(296,489),(311,462),(334,489),(368,462),(366,430)],None,.004,.005)
    # belts
    U2,F2=D.lathe_px(350,470,[(y,C-w-1) for y,w in lf],[(y,C+w+1) for y,w in lf],[(350,672),(440,665)],[(350,798),(400,818),(440,840)],40,320,2.25,0)
    D.patch('BeltUpper',U2,F2,lea,[(244,352),(232,370),(262,384),(300,394),(318,396),(358,384),(392,364),(378,352),(340,378),(C,382),(280,374)],[(1158,358),(1138,376),(1165,386),(1225,396),(1295,386),(1322,376),(1303,358),(1250,372),(Cb,376),(1200,372)],.006,.007)
    D.patch('Belt',U2,F2,lea,[(200,384),(240,378),(280,383),(318,389),(352,392),(416,411),(424,433),(380,424),(350,416),(318,409),(280,402),(240,398),(200,404)],None,.014,.007)
    D.trees();r=D.on('front',335,399,.004);D.buckle(r[0],r[1],np.array([.12,0,1.]),D.px(16),D.px(14),gold,.0042)
    for x,y in((264,426),(393,442)):
        r=D.on('front',x,y,.006);n=r[1];a=np.cross(n,[0,0,1.]);a/=np.linalg.norm(a);b=np.cross(a,n);t=np.linspace(0,2*np.pi,28)[:-1];D.tube('Ring',np.array([r[0]+D.px(12)*(a*np.cos(q)+b*np.sin(q)) for q in t]),.0032,gold,1.,up=n,closed=True,sides=10)
    for x,y in((205,509),(413,506),(314,440)):
        r=D.on('front',x,y,.001);D.disc('Stud',r[0],r[1],D.px(3.6),gold,.004,1.,None,20) if r else None
    for x,y in((1177,408),(1284,410),(1133,499),(1337,501)):
        r=D.on('back',x,y,.001);D.disc('Stud',r[0],r[1],D.px(4),gold,.004,1.,None,20) if r else None
    D.reg=None # these follow the arms
    for f_,b_ in(([(126,346),(150,354),(173,378),(120,464),(70,470),(116,378)],[(1401,344),(1362,379),(1418,464),(1466,468),(1414,372)]),([(488,346),(462,354),(437,378),(500,466),(544,470),(500,378)],[(1056,344),(1094,379),(1036,464),(990,468),(1042,372)])):
        U3,F3=D.shell(lambda p:(D.arm>.5)&(D.hand<.75),.009,12);A,B=D.cut(U3,F3,f_,b_);D.add('Bracer',A,B,lea,.004);D.rim('BracerRim',A,B,dark,.003,.8)

    lantern(D,G)
def lantern(D,G):
    import gear,bpy
    from gear import frame,grip
    G['SPAN']=1.24;P=gear.Gear(D,G);iron=D.plain('Iron',(.090,.066,.052),.42,.85,40,.45,.22);k=.255/408.
    if D.MOVE: c,a=grip(G,'r')
    else: c=np.array([-.62,-.10,.95])
    c=np.array([c[0],c[1],0.]);L=1.50;R=.0165;fl=-G['FLOOR'];M=frame(c+[0,0,fl],(0,0,1),(1,0,.0))
    ring=lambda z,r=1.45:[(R,z-.016),(R*r*.86,z-.012),(R*r,z-.005),(R*r,z+.005),(R*r*.86,z+.012),(R,z+.016)]
    prof=[(.0005,0),(R*1.1,.075),(R*1.25,.082),(R*.9,.095),(R*1.7,.12),(R*1.7,.13),(R,.15)]+ring(.235)+ring(1.03,1.5)+ring(1.23,1.35)+[(R,L)];P.turned('Pole',prof,iron,M)
    P.loft('Lantern',(314,12,726,990),978*k,P.mat('LanternM',.42,.55,.7,14.),frame(c+[0,0,fl+L-.02],(0,0,1),(1,0,0)),sides=48,sect=lambda t:'hex' if t<.605 else 'round',step=4,smooth_=1,flat=True,uvin=.985)
    q=bpy.data.lights.new('Glow','POINT');q.energy=9;q.color=(1,.62,.25);q.shadow_soft_size=.07;ob=bpy.data.objects.new('Glow',q);ob.location=(c[0]+.02,c[1]-.16,fl+L+.30);bpy.context.scene.collection.objects.link(ob)
