import numpy as np,math
from dress import *
C=299.;Cb=1244.
POSE=dict(r=dict(u=(-.40,.02,-1),l=(-.16,-.42,-1),h=(-.05,-.35,-1),curl=(64,74,44),palm=(0,-1,.2)),l=dict(u=(.38,-.12,-1),l=(.40,-1,.30),h=(.12,-1,.10),curl=(58,70,42),palm=(0,0,1)))
HIDE=[[(745,185),(795,185),(800,350),(808,370),(795,440),(780,470),(778,548),(722,548),(722,470),(735,440),(738,360),(748,330)]]
if 'HIDE' not in globals(): HIDE=[]
_n=len(HIDE);HIDE=HIDE+[[(1130,100),(1211,100),(1209,160),(1198,172),(1174,184),(1130,190)],[(1264,100),(1340,100),(1340,186),(1316,184),(1290,176),(1264,166)]]
FILL={_n:(.34,.29,.165),_n+1:(.34,.29,.165)}
def build(D,G):
    z=D.z;lea=D.mat('Leather',.52,0,'leather',spec=.5);grn=D.mat('GreenL',.50,0,'leather',spec=.5);trs=D.mat('Trousers',.60,0,'leather',bump=.8);cl=D.mat('Cloth',.85,0,'cloth',gold=0,bump=.6,sheen=.15);gold=D.plain('Brass',(.62,.40,.14),.32,1,80,.5);dark=D.plain('DarkLeather',(.060,.032,.020),.5,0,120,.6,.3);cord=D.plain('Cord',(.22,.10,.035),.6,0,200,.7,.3);sole=D.plain('SoleM',(.045,.027,.016),.6,0,90,.6,.3)
    U,F=D.shell(lambda p:(p[:,2]<z(384))&(p[:,2]>z(800))&(D.arm<.3),.006,10);D.add('Trousers',U,F,trs,.003,side=lambda p:smooth(z(575),z(600),p[:,2]))
    U,F=D.shell(lambda p:(p[:,2]<z(745))&((p[:,2]>.045)|((p[:,2]>.012)&(p[:,1]>D.V[D.V[:,2]<.05][:,1].max()-.062))),.015,20);U,F=D.hug(U,F,zone=lambda v,x,y:755<y<920,lim=22);U=D.folds(U,F,.007);D.add('Boots',U,F,lea,.005,side=lambda p:np.ones(len(p)));D.cover(U,F);D.shoes(lea);D.soles(sole,.010,.016,.013,.016)
    U,F=D.shell(lambda p:(p[:,2]<z(704))&(p[:,2]>z(748)),.026,16);U,F=D.hug(U,F,zone=lambda v,x,y:706<y<745,lim=18);D.add('Cuffs',U,F,lea,.006,side=lambda p:np.ones(len(p)));D.rim('CuffRim',U,F,dark,.003,.8);D.cover(U,F)
    D.hide(lambda p:(p[:,2]<z(770))&(np.abs(p[:,0])<.4));D.hide(lambda p:(p[:,2]<z(420))&(p[:,2]>z(790))&(np.abs(p[:,0])<.26)&(p[:,2]<z(440)))
    # laced top with a standing collar
    f_=[(C,307),(260,310),(232,315),(220,284),(213,256),(223,222),(227,186),(244,178),(262,166),(266,152),(282,157),(285,170),(262,203),(277,230),(290,250),(C,253)];b_=[(Cb,305),(1210,308),(1182,315),(1172,285),(1168,261),(1184,224),(1177,186),(1200,176),(1212,168),(1214,150),(Cb,150)]
    U,F=D.shell(lambda p:(p[:,2]>z(325))&(p[:,2]<z(140))&(D.arm<.55),lambda p:.0065+.012*smooth(z(180),z(155),p[:,2]),10,.2);A,B=D.cut(U,F,mir(f_,C),mir(b_,Cb));gmat=D.mat('GreenMatte',.95,0,'leather',gold=0,bump=.6,spec=.04,tint=(.72,.72,.72));D.add('Top',A,[f for f in B if A[list(f)][:,2].mean()<=z(204)],grn,.0045,sc=(.86,.97),inset=5.,flip=dict(back=(1,Cb)),side=lambda p:smooth(z(196),z(212),p[:,2]));D.add('TopShoulder',A,[f for f in B if A[list(f)][:,2].mean()>z(204)],gmat,.0045,sc=(.86,.97),inset=5.,flip=dict(back=(1,Cb)),side=lambda p:smooth(z(196),z(212),p[:,2]));D.cover(A,B);D.rim('TopRim',A,B,dark,.0030,.7)
    D.lace('front',[(285,250),(287,263),(288,276),(289,289),(290,300)],[(313,250),(311,263),(310,276),(309,289),(308,300)],cord,gold)
    for v,x,y in(('front',246,210),('front',351,210),('back',1199,221),('back',1292,221)): D.ring(v,x,y,9,gold)
    # skirt
    U,F=D.lathe_px(370,652,[(370,219),(400,206),(440,187),(480,171),(520,153),(560,150),(652,152)],[(370,378),(400,392),(440,410),(480,426),(520,440),(560,442),(652,440)],[(370,706),(430,692),(480,678),(540,670),(652,668)],[(370,801),(424,830),(480,851),(530,854),(652,848)],90,340,2.1,1.3)
    na=340;R=U.reshape(-1,na,3);nz=len(R);th=np.linspace(0,2*np.pi,na,endpoint=False);t=np.linspace(0,1,nz)[:,None];w=(np.sin(th*13+.6)+.5*np.sin(th*7+2.1))[None]*.013*smooth(.18,.9,t);ctr=R.mean(1,keepdims=True);d=R-ctr;d[...,2]=0;d/=np.linalg.norm(d,axis=2)[...,None];U=(R+d*w[...,None]).reshape(-1,3);D.cover(U,F)
    fl=[(219,366),(262,388),(258,450),(240,500),(232,540),(212,560),(205,590),(190,612),(185,638),(181,626),(170,607),(178,590),(166,575),(154,562),(158,545),(110,522),(110,366)];fr=[(379,366),(340,388),(343,452),(358,490),(367,514),(361,526),(380,550),(398,571),(392,579),(398,607),(409,637),(412,607),(420,579),(432,565),(480,534),(480,366)]
    bk=[(1100,366),(1400,366),(1400,530),(1384,546),(1375,568),(1366,600),(1350,640),(1344,607),(1322,590),(1299,574),(1276,554),(1259,523),(1242,514),(1222,520),(1203,526),(1172,540),(1147,551),(1138,596),(1121,634),(1116,605),(1104,574),(1088,540),(1088,366)]
    A,B=D.cut(U,F,fl,[(max(x,Cb),y) for x,y in bk]);WB=D.plain('Waistband',(.085,.045,.026),.6,0,120,.7,.35);zc=z(392);top=lambda A,B:D.add('WaistTop',A,[f for f in B if A[list(f)][:,2].mean()>zc],WB,.003);low=lambda A,B:[f for f in B if A[list(f)][:,2].mean()<=zc];top(A,B);D.add('SkirtR',A,low(A,B),cl,.003,side=lambda p:np.ones(len(p)));A,B=D.cut(U,F,fr,[(min(x,Cb),y) for x,y in bk]);top(A,B);D.add('SkirtL',A,low(A,B),cl,.003,side=lambda p:np.ones(len(p)))
    D.patch('Cream',U,F,cl,[(283,440),(318,436),(326,480),(333,520),(326,546),(332,568),(316,591),(308,638),(302,627),(288,596),(290,570),(283,546),(279,520),(281,480)],[(1217,500),(1254,500),(1261,580),(1237,642),(1226,607),(1212,557)],-.006,.0025)
    D.patch('TabL',U,F,lea,[(262,440),(282,446),(283,542),(246,526),(262,480)],None,.002,.004);D.patch('TabR',U,F,lea,[(316,446),(338,440),(346,480),(357,522),(333,541),(330,500)],None,.002,.004)
    U2,F2=D.lathe_px(366,480,[(370,217),(400,204),(440,185),(480,169)],[(370,380),(400,394),(440,412),(480,428)],[(370,704),(430,686),(480,676)],[(370,803),(424,832),(480,853)],50,340,2.1,0)
    D.patch('Belt2',U2,F2,lea,[(240,450),(C,440),(350,438),(424,457),(421,474),(350,456),(C,456),(246,466)],[(1134,428),(1190,420),(1216,430),(1150,446),(1118,460)],.006,.005)
    D.patch('Belt',U2,F2,lea,[(200,388),(250,399),(C,403),(350,400),(400,388),(400,412),(350,428),(C,437),(250,426),(198,412)],[(1134,392),(Cb,399),(1350,390),(1356,408),(Cb,420),(1128,414)],.010,.006)
    D.patch('Pouch',U2,F2,lea,[(181,414),(232,426),(226,455),(217,477),(167,469),(172,440)],[(1328,416),(1364,422),(1378,469),(1342,470)],.012,.008,.026)
    D.frame_('front',301,420,20,18,gold,.0042,.018);D.ring('front',249,436,11,gold,.0032,.012);D.ring('back',1291,418,11,gold,.0032,.012)
    D.strap('Drop',[(345,404),(350,440),(354,470),(357,505)],11,dark,lift=.012);D.strap('DropB',[(1202,398),(1188,440),(1178,470),(1172,505)],11,dark,'back',.012)
    # arms
    from bodyfit import wsum,HAND;hw=wsum(len(D.o),HAND);D.hide(lambda p:(p[:,0]>0)&(hw>.5));D.reg=None;U3,F3=D.shell(lambda p:(D.arm>.5)&(D.hand<.75)&(p[:,0]<0),.008,12);A,B=D.cut(U3,F3,[(119,346),(140,358),(158,380),(130,425),(103,465),(66,452),(95,390)],[(1417,346),(1378,383),(1405,430),(1432,460),(1470,458),(1440,390)]);D.add('Bracer',A,B,lea,.004);D.rim('BracerRim',A,B,dark,.003,.8)
    U3,F3=D.shell(lambda p:(D.arm>.5)&(p[:,0]>0),lambda p:.0045+.012*smooth(z(480),z(370),p[:,2]),2);A,B=D.cut(U3,F3,[(470,344),(425,384),(440,430),(455,480),(470,560),(600,560),(560,440)],[(1066,344),(1113,381),(1100,430),(1080,480),(1060,560),(940,560),(990,430)]);B,_l=trim(D,A,B);D.add('Glove',A,B,lea,.0025);D.rim('GloveRim',A,B,dark,.0032,.8,pick=lambda P:P[:,2]>z(400))
    props(D,G,gold,dark,cord)
def props(D,G,gold,dark,cord):
    import gear,bpy
    from gear import frame,grip
    P=gear.Gear(D,G);wood=P.mat('Bow',.45,0,.7);le=P.mat('GearLeather',.55,0,.7);fe=P.mat('Feather',.75,0,.6)
    # quiver on her back, slung over the right hip side to the left shoulder
    bz=D.z(300,'back');M=frame((.045,.0,0),(0,0,1));
    q=D.tree.ray_cast(Vector((-.02,1,D.z(262,'back'))),Vector((0,-1,0)))[0];zq=np.array([-.42,.04,1.]);P.loft('Quiver',(318,205,492,645),.46,le,frame(np.array(q)+[.085,.062,-.27],zq,(1,.25,0)),sides=28,depth=.62,step=4,uvin=.95)
    P.slab('Arrows',(335,55,480,232),.185,.045,fe,frame(np.array(q)+[.085,.062,-.27]+zq/np.linalg.norm(zq)*.452,zq,(1,.25,0)),edge=14)
    from gear import grip
    if D.MOVE:
        c,a=grip(G,'r');a=np.array([a[0]*.3,a[1]-.0,abs(a[2])]);a=np.array([.0,-.30,1.]);H=1.42;zc=a/np.linalg.norm(a);x=np.array([0,1.,.30]);M=frame(c-zc*H*.5+np.array([0,.0,0]),zc,x);P.slab('Bow',(57,14,186,1000),H,.030,wood,M,edge=9,org=(.32,1.))
        t=lambda u,w:M[:3,3]+M[:3,2]*u+M[:3,0]*w;D.tube('String',np.array([t(.03,.155),t(H*.5,.150),t(H-.03,.155)]),.0011,cord,1.,up=np.array([1.,0,0]),move=False,sides=6)
        p=G['PJ'];w=np.array(p['hand_l']);k=np.array(p['middle_01_l']);b=w*.35+k*.65;top=b+np.array([0,0,.034]);h_=.40;P.bird('Falcon',(743,48,966,492),(1062,48,1420,492),h_,fe,frame(top-[0,-.030,.115],(0,0,1),(.93,.36,0)))
        for sx in(-.020,.020):
            o_=top+np.array([sx*.93,sx*.36,0]);
            for an in(-.45,0,.45,3.1): d=np.array([math.sin(an+.3),-math.cos(an+.3),0]);D.tube('Talon',np.array([o_+[0,.004,.020],o_+d*.014+[0,0,.012],o_+d*.028+[0,0,.004],o_+d*.036-[0,0,.006]]),np.array([.0052,.0050,.0040,.0012]),gold_y(D),1.,sides=8,move=False,up=np.array([0,0,1.]))
            D.tube('Leg',np.array([o_+[0,.004,.016],o_+[0,.010,.07]]),.0062,gold_y(D),1.,sides=8,move=False,up=np.array([1.,0,0]))
        for q in(-1,1): D.tube('Jess',np.array([top+[q*.012,.006,.012],top+[q*.022,.05,-.02],top+[q*.026,.055,-.11]]),.0022,dark,.5,move=False,up=np.array([1.,0,0]),sides=6)
    # feathers in the braid
    import outfit
    if outfit.BRAID:
        K=outfit.BRAID[1];p=K[1]
        fq=D.plain('FeatherP',(.62,.40,.17),.7,0,160,.45,.3);fr_=D.plain('FeatherTip',(.13,.060,.025),.7,0,160,.6,.3)
        for i,(dx,dz,ro) in enumerate(((-.030,.030,-.55),(-.030,-.002,-.35))): leaf(D,p+np.array([dx+.004,-.016,dz+.004]),np.array([-math.cos(ro)*.55-.25*i*0,-.10,-.45-.35*i]),.085,fq,fr_)
_g=[None]
def gold_y(D):
    if _g[0] is None: _g[0]=D.plain('TalonM',(.50,.30,.05),.4,0,90,.6,.2)
    return _g[0]

def leaf(D,p,d,L,mat,tip):
    """one feather: a curved vane with barbs, dark tip and a quill"""
    d=d/np.linalg.norm(d);n=np.array([0,-1.,.15]);n-=d*(n@d);n/=np.linalg.norm(n);b=np.cross(d,n);m=60;k=9;u=np.linspace(0,1,m);w=.0135*np.sin(np.pi*np.clip(u*.93+.06,0,1))**.65*np.interp(u,[0,.12,1],[.3,1,1]);V=[]
    for i,t in enumerate(u):
        for j in range(k): s=j/(k-1)*2-1;V.append(p+d*(L*t+.012*abs(s)*(-1 if t>.1 else 0))+b*(w[i]*s*(1-.10*((i%7)==0)*abs(s)))+n*(.010*math.sin(t*2.6)-.004*s*s+.0008*((i%3)==0)))
    F=[(i*k+j,i*k+j+1,(i+1)*k+j+1,(i+1)*k+j) for i in range(m-1) for j in range(k-1)];c=int(m*.72)
    for nm,rg,mt in(('Feather',[f for f in F if f[0]//k<c],mat),('FeatherTip',[f for f in F if f[0]//k>=c],tip)): A,B,_=D.compact(np.array(V),rg);D.solid(nm,A,B,mt,move=False)
    D.tube('Quill',np.array([p+d*L*t+n*(.0105*math.sin(t*2.6)+.0008) for t in np.linspace(-.12,.95,24)]),np.linspace(.0013,.0004,24),tip,1.,up=n,sides=6,move=False)

def trim(D,A,B):
    """drop stray slivers: faces with an over-long edge, or past the painted cuff line"""
    q=D.to('front',A);a,b=np.array([470.,344.]),np.array([425.,384.]);d=(b-a)/np.linalg.norm(b-a);n=np.array([d[1],-d[0]]);n=n if n@(np.array([455,480])-a)>0 else -n;s=(q-a)@n
    el=np.array([max(np.linalg.norm(A[f[i]]-A[f[i-1]]) for i in range(len(f))) for f in B]);md=np.median(el);ok=[f for f,e in zip(B,el) if e<6*md and min(s[list(f)])>-7]
    print('GLOVE faces',len(B),'kept',len(ok),'median edge',md,'max',el.max(),'past line',s.min());return ok,0
