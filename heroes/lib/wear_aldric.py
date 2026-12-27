import numpy as np,math
from dress import *
C=364.;Cb=1176.
POSE=dict(r=dict(u=(-.42,-.10,-1),l=(-.42,-.95,.20),h=(-.05,-1,.04),curl=(62,74,44),palm=(0,0,1)),l=dict(u=(.34,.02,-1),l=(.10,-.42,-1),h=(.02,-.40,-1),curl=(62,74,44),palm=(0,-1,.35)))
HIDE=[[(688,212),(768,206),(780,330),(775,392),(705,392),(684,330)],[(702,398),(772,398),(800,470),(802,574),(742,574),(742,628),(702,628)]]
ALT=dict(HIDE=[[(684,212),(772,206),(784,330),(792,400),(804,480),(806,575),(700,575),(700,400)]],TILE={0:(709,506,735,596)})
FILL={1:(.160,.225,.430)}
m=lambda P:[(2*C-x,y) for x,y in P]
mb=lambda P:[(2*Cb-x,y) for x,y in P]
def build(D,G):
    z=D.z;one=lambda p:np.ones(len(p));mail=D.mat('Mail',.44,.60,'steel',gold=0,bump=1.3,raw='alt',tint=(1.5,1.5,1.52));st=D.mat('Plate',.36,.72,'steel',gold=.3,bump=.5,tint=(1.30,1.30,1.32),raw=True);lea=D.mat('Leather',.52,0,'leather',spec=.5);lear=D.mat('LeatherR',.52,0,'leather',spec=.5,raw=True);cl=D.mat('Tabard',.78,0,'cloth',bump=.5,sheen=.2);gold=D.plain('Gold',(.86,.50,.13),.26,1,80,.5);sole=D.plain('SoleM',(.045,.027,.016),.6,0,90,.6,.3);dark=D.plain('DarkLeather',(.125,.055,.024),.5,0,120,.6,.3);steel=D.plain('Steel',(.42,.42,.43),.28,1,70,.6);lin=D.plain('CapeLining',(.012,.030,.115),.85,0,300,.6,.2)
    # mail
    U,F=D.shell(lambda p:(p[:,2]<z(400))&(p[:,2]>z(790))&(D.arm<.3),.007,8);D.add('MailLegs',U,F,mail,.003,side=one);D.cover(U,F)
    D.reg=None;U,F=D.shell(lambda p:(p[:,2]>z(620))&(p[:,2]<z(138))&(D.hand<.4)&((p[:,2]>z(425))|(D.arm>.5)),.007,8);A,B=D.cut(U,F,[(C,188),(347,174),(336,146),(300,120),(60,120),(40,640),(690,640),(670,120),(428,120),(392,146),(381,174)],[(900,120),(1460,120),(1460,640),(900,640)]);D.add('Mail',A,B,mail,.003,side=lambda p:smooth(z(420),z(400),p[:,2]));D.cover(A,B);D.rim('MailRim',A,B,steel,.0028,.8,pick=lambda P:P[:,2]>z(195))
    TU,TF=U,F
    # arm plates
    LF=[[(238,216),(284,220),(273,256),(213,246)],[(214,240),(271,252),(261,284),(204,266)],[(206,263),(258,282),(234,304),(196,295)],[(186,318),(240,350),(231,371),(164,358)],[(166,356),(232,366),(214,392),(158,374)]]
    LB=[[(1037,214),(1086,226),(1074,260),(1026,251)],[(1028,246),(1074,258),(1060,284),(1021,274)],[(1020,271),(1063,285),(1049,304),(1009,295)],[(998,318),(1047,348),(1037,366),(983,352)],[(983,350),(1037,366),(1028,386),(977,370)]]
    SU,SF=D.shell(lambda p:(D.arm>.35)&(D.hand<.5),.012,24)
    for sd in(0,1):
        for i,(a,b) in enumerate(zip(LF,LB)):
            a_=m(a) if sd else a;b_=b if sd else mb(b);A,B=D.patch('Lame',SU,SF,st,a_,b_,.012-.0022*(i%3),.0035,.004,side=one)
            if A is not None: D.rim('LameRim',A,B,steel,.0026,.8)
    for f1,b1 in(([(160,370),(212,399),(178,463),(132,461)],[(1380,370),(1326,402),(1362,470),(1402,460)]),(m([(160,370),(212,399),(178,463),(132,461)]),mb([(1380,370),(1326,402),(1362,470),(1402,460)]))):
        A,B=D.patch('Bracer',SU,SF,lear,f1,b1,.002,.005);D.rim('BracerRim',A,B,dark,.0032,.8)
    D.reg='torso'
    # tabard: chest panel, skirt, white panel
    A,B=D.patch('Chest',TU,TF,cl,[(298,212),(430,212),(428,260),(420,300),(406,362),(322,362),(308,300),(300,260)],None,.008,.004,side=lambda p:np.zeros(len(p)));D.rim('ChestRim',A,B,gold,.0026,.7)
    U,F=D.lathe_px(385,632,[(385,281),(452,266),(511,257),(632,254)],[(385,447),(452,462),(511,471),(632,474)],[(385,806),(417,813),(511,826),(632,833)],[(385,694),(632,690)],70,300,2.2,1.2);D.cover(U,F)
    A,B=D.cut(U,F,[(180,380),(548,380),(548,613),(180,613)],None);D.add('Skirt',A,B,cl,.004,side=one);D.rim('SkirtRim',A,B,gold,.0028,.7,pick=lambda P:P[:,2]<z(420))
    A,B=D.patch('Panel',U,F,cl,[(340,385),(391,385),(406,511),(421,628),(308,628),(322,511)],None,.007,.004,side=lambda p:np.zeros(len(p)));D.rim('PanelRim',A,B,gold,.0028,.7)
    D.strap('BeltX',[(346,396),(322,416),(298,434),(275,456),(261,478)],16,dark,lift=.010);D.strap('BeltY',[(382,396),(406,416),(431,434),(452,456),(464,480)],16,dark,lift=.010)
    D.studs('front',[(330,410),(312,424),(292,440),(274,458),(398,410),(416,424),(438,440),(454,458)],2.6,gold,.005)
    BU,BF=D.shell(lambda p:(p[:,2]>z(410))&(p[:,2]<z(340))&(D.arm<.3),.017,20,.3);D.patch('Belt',BU,BF,lea,[(270,357),(C,356),(458,357),(458,389),(C,394),(270,389)],[(1060,355),(1290,355),(1290,390),(1060,390)],.002,.006,side=one);D.frame_('front',364,376,20,18,gold,.0046,.006)
    D.studs('front',[(300,373),(318,374),(410,374),(428,373)],2.8,gold,.005)
    # knees and boots
    KU,KF=D.shell(lambda p:(p[:,2]<z(630))&(p[:,2]>z(730)),.013,20)
    for a in([(262,648),(292,642),(334,652),(331,690),(289,708),(256,686)],[(256,690),(289,711),(330,694),(328,722),(256,722)]):
        for q in(a,m(a)):
            A,B=D.patch('Knee',KU,KF,st,q,None,.004,.004,.012,side=one)
            if A is not None: D.rim('KneeRim',A,B,steel,.0028,.8)
    boots(D,z,lea,dark,sole,780,(722,782),(724,776))
    # brooches, shoulder cape, cape
    D.reg=None;U,F=D.shell(lambda p:(p[:,2]>z(330))&(p[:,2]<z(140))&(D.arm<.95),lambda p:.024+0*p[:,2],46,.35);U=D.folds(U,F,.010)
    f_=[(C,190),(339,186),(321,166),(306,148),(180,140),(190,246),(216,236),(239,224),(292,214),(316,221),(C,222)];b_=[(Cb,166),(1140,156),(1000,120),(1000,240),(1036,229),(1090,253),(1137,278),(Cb,292)]
    A,B=D.cut(U,F,mir(f_,C),mir(b_,Cb));D.add('ShoulderCape',A,B,cl,.005,side=one);D.cover(A,B);D.rim('ShoulderRim',A,B,gold,.0030,.7,pick=lambda P:P[:,2]<z(196))
    for x in(310,414):
        r=D.on('front',x,201,.004);D.disc('Brooch',r[0],r[1],D.px(15),gold,.014,1.1,gold,48)
    D.reg='torso';L=[(215,268),(250,268),(329,246),(452,228),(552,210),(655,195),(731,178),(800,170)];U,F=D.lathe_px(212,792,L,[(y,2*C-x) for y,x in L],[(212,688),(250,688),(329,690),(452,695),(569,700),(687,706),(800,708)],[(212,662),(276,655),(323,655),(452,652),(569,644),(687,632),(763,620),(800,617)],130,360,2.1,1.4)
    fl=[(100,190),(330,190),(300,330),(280,400),(265,470),(268,549),(257,625),(248,725),(245,779),(200,774),(172,765),(100,760)];bk=[(960,190),(1392,190),(1392,755),(1356,758),(1327,775),(1268,784),(Cb,790),(1084,784),(1025,775),(996,758),(960,755)]
    A1,B1=D.cut(U,F,fl,[(max(x,Cb),y) for x,y in bk]);D.add('CapeR',A1,B1,cl,.004,side=one);A2,B2=D.cut(U,F,m(fl),[(min(x,Cb),y) for x,y in bk]);D.add('CapeL',A2,B2,cl,.004,side=one)
    for A,B in((A1,B1),(A2,B2)): D.rim('CapeRim',A,B,gold,.0026,.7,pick=lambda P:(P[:,2]<z(230))&~((np.abs(P[:,0])<.02)&(P[:,1]>0)&(P[:,2]>z(770))));q=A-normals(A,B)*.006;D.solid('CapeIn',q,B,lin)
    props(D,G,gold)
def boots(D,z,lea,dark,sole,top,cf,cb,cd=.028,hugz=None):
    V=D.V;yh=V[V[:,2]<.05][:,1].max();U,F=D.shell(lambda p:(p[:,2]<z(top-20))&((p[:,2]>.045)|((p[:,2]>.012)&(p[:,1]>yh-.062))),.016,20);U,F=D.hug(U,F,zone=lambda v,x,y:cf[1]+8<y<915,lim=22);U=D.folds(U,F,.008);D.add('Boots',U,F,lea,.005,side=lambda p:np.ones(len(p)));D.cover(U,F);D.shoes(lea);D.soles(sole,.010,.016,.013,.012)
    U,F=D.shell(lambda p:(p[:,2]<z(cf[0]))&(p[:,2]>z(cf[1])),cd,16);U,F=D.hug(U,F,zone=lambda v,x,y:cf[0]+4<y<cf[1]-4,lim=20);D.add('Cuffs',U,F,lea,.006,side=lambda p:np.ones(len(p)));D.rim('CuffRim',U,F,dark,.003,.8);D.cover(U,F);D.hide(lambda p:(p[:,2]<z(cf[1]))&(np.abs(p[:,0])<.5))
def props(D,G,gold):
    import gear
    from gear import frame,grip
    if not D.MOVE: return
    G['SPAN']=1.36;P=gear.Gear(D,G);wd=D.plain('Wood',(.16,.070,.028),.5,0,60,.45,.3);ban=P.mat('Banner',.75,0,.6);gm=P.mat('GoldG',.28,.95,.8,tint=1.1);sw=P.mat('SwordM',.22,.9,.6)
    fl=-G['FLOOR'];c,a=grip(G,'r');c0=np.array([c[0],c[1],fl]);L=2.02;r=.0155;P.turned('Pole',[(r*.6,0),(r*1.25,.01),(r*1.25,.05),(r,.06),(r,L)],wd,frame(c0,(0,0,1)));P.turned('PoleTip',[(r*1.35,.0),(r*1.35,.055),(r*1.1,.062)],gold,frame(c0,(0,0,1)))
    k=.44/ (1536/1300*0+1);  # banner: rect on the sheet
    P.slab('Finial',(195,18,262,130),.20,.022,gm,frame(c0+[0,0,L-.03],(0,0,1)),edge=9)
    P.slab('Flag',(134,118,327,386),.62,.007,ban,frame(c0+[0,-.030,L+.015],(0,0,1)),edge=6,org=(.5,0.),back=(418,118,622,386),hgt=None)
    c,a=grip(G,'l');H=1.05;zv=np.array([.10,-.42,-1.]);zv/=np.linalg.norm(zv);rc=(720,46,962,996);
    M=frame(c-zv*H*.105,zv*-1,(1,0,0));P.slab('Sword',rc,H,.026,sw,M,edge=12,org=(.5,0.))
