import numpy as np,math
from dress import *
from wear_aldric import boots
C=330.;Cb=1205.
POSE=dict(r=dict(u=(-.50,-.14,-1),l=(-.44,-.26,-1),h=(-.44,-.26,-1),curl=(10,10,10)),l=dict(u=(.44,.05,-1),l=(.24,-.34,-1),h=(.10,-.30,-1),curl=(44,52,30),palm=(0,-1,.2)))
HIDE=[[(650,175),(780,175),(785,300),(800,440),(830,490),(836,600),(805,652),(775,645),(755,600),(700,500),(688,440),(665,300),(645,240)]]
m=lambda P:[(2*C-x,y) for x,y in P]
mb=lambda P:[(2*Cb-x,y) for x,y in P]
def build(D,G):
    z=D.z;one=lambda p:np.ones(len(p));zero=lambda p:np.zeros(len(p));lea=D.mat('Leather',.52,0,'leather',spec=.5);ap=D.mat('Apron',.60,0,'leather',bump=.7);trs=D.mat('Trousers',.72,0,'cloth',gold=0,bump=.8);cl=D.mat('Skirt',.82,0,'cloth',bump=.6,sheen=.15);br=D.plain('Brass',(.52,.32,.12),.34,1,70,.45,.2);dark=D.plain('DarkLeather',(.060,.034,.022),.5,0,120,.6,.3);sole=D.plain('SoleM',(.045,.027,.016),.6,0,90,.6,.3)
    U,F=D.shell(lambda p:(p[:,2]<z(400))&(p[:,2]>z(815))&(D.arm<.3),lambda p:.010+.016*smooth(z(650),z(720),p[:,2])*smooth(z(812),z(770),p[:,2]),14);U,F=D.hug(U,F,zone=lambda v,x,y:690<y<750,lim=40);U=D.folds(U,F,.016);D.add('Trousers',U,F,trs,.004,side=lambda p:smooth(z(675),z(690),p[:,2]));D.cover(U,F);D.hide(lambda p:(p[:,2]<z(420))&(np.abs(p[:,0])<.32)&(G['armv']<.3))
    boots(D,z,lea,dark,sole,805,(752,806),None,.036)
    for x in(224,407): D.frame_('front',x,838,9,11,br)
    U,F=D.shell(lambda p:(p[:,2]>z(420))&(p[:,2]<z(140))&(D.arm<.62),.010,10,.2)
    A,B=D.cut(U,F,mir([(C,238),(286,237),(271,262),(257,294),(239,323),(221,352),(222,402),(C,402)],C),mir([(Cb,284),(1152,282),(1147,310),(1136,335),(1107,358),(1109,402),(Cb,402)],Cb));D.add('Apron',A,B,ap,.005,side=one);D.cover(A,B);D.rim('ApronRim',A,B,dark,.0030,.7,pick=lambda P:P[:,2]>z(395))
    s_=[(240,140),(272,140),(280,190),(293,245),(296,274),(275,275),(262,235),(250,190)];b_=[(1122,140),(1158,140),(1168,220),(1178,300),(1155,304),(1140,240)]
    for a,b in((s_,mb(b_)),(m(s_),b_)):
        A,B=D.patch('Brace',U,F,lea,a,b,.004,.006,side=one)
        if A is not None: D.rim('BraceRim',A,B,dark,.0028,.7)
    for v,x,y in(('front',274,223),('front',381,223),('back',1159,243),('back',1251,243)): D.frame_(v,x,y,17,13,br,.0040,.008,.08)
    D.studs('front',[(284,258),(375,248),(375,262)],3.2,br,.005);D.studs('back',[(1166,293),(1245,293)],3.4,br,.005)
    # skirt, panels, pouches
    U,F=D.lathe_px(372,722,[(372,236),(382,232),(429,210),(511,188),(567,166),(643,153),(722,153)],[(372,408),(382,411),(429,428),(511,449),(567,465),(643,478),(722,480)],[(372,826),(382,828),(440,844),(558,870),(663,872),(722,872)],[(372,676),(382,675),(429,658),(511,645),(663,629),(722,629)],110,360,2.2,1.3);D.cover(U,F)
    na=360;R=U.reshape(-1,na,3);nz=len(R);th=np.linspace(0,2*np.pi,na,endpoint=False);t=np.linspace(0,1,nz)[:,None];w=(np.sin(th*15+.6)+.5*np.sin(th*8+2.1))[None]*.010*smooth(.4,1.,t);d=R-R.mean(1,keepdims=True);d[...,2]=0;d/=np.linalg.norm(d,axis=2)[...,None];U=(R+d*w[...,None]).reshape(-1,3)
    f_=[(90,365),(560,365),(560,640),(477,640),(442,654),(421,626),(392,658),(357,680),(315,660),(314,716),(254,673),(251,649),(207,632),(187,658),(153,642),(90,640)];k_=[(980,365),(1430,365),(1430,640),(1369,640),(1345,654),(1325,632),(1278,652),(1275,667),(1243,692),(1200,660),(1181,686),(1146,667),(1143,646),(1093,632),(1078,658),(1041,640),(980,640)]
    A,B=D.cut(U,F,f_,k_);D.add('Skirt',A,B,cl,.004,side=one)
    A,B=D.patch('Panel',U,F,cl,[(312,440),(352,440),(358,560),(363,646),(338,675),(303,646),(308,560)],[(1194,440),(1227,440),(1236,560),(1244,646),(1212,674),(1180,646),(1188,560)],.008,.004,side=zero);D.rim('PanelRim',A,B,br,.0024,.7)
    for a,b in(([(130,470),(232,480),(224,520),(216,580),(150,570)],mb([(1280,470),(1430,470),(1430,570),(1337,572),(1328,582),(1318,520)])),([(391,490),(520,480),(520,568),(475,568),(414,584),(400,540)],[(980,470),(1118,480),(1112,530),(1102,585),(1050,570),(980,570)])): D.patch('HipLeather',U,F,lea,a,b,.006,.005,side=one)
    D.patch('Tab',U,F,lea,[(275,470),(296,474),(290,520),(270,595),(245,589),(262,520)],None,.010,.005)
    for a,b,dm in(([(204,417),(269,417),(266,470),(260,511),(201,505)],None,.030),([(415,429),(451,434),(466,520),(433,512)],None,.022),(None,[(1254,417),(1322,417),(1316,505),(1260,505)],.030),(None,[(1072,432),(1116,432),(1102,520),(1061,517)],.024),(None,[(1128,425),(1155,428),(1146,515),(1121,512)],.018)): D.patch('Pouch',U,F,lea,a,b,.007,.007,dm*.8)
    for a,b in(([(203,414),(270,414),(268,440),(236,455),(204,440)],None),(None,[(1253,414),(1323,414),(1321,442),(1290,456),(1256,442)])): D.patch('Lid',U,F,lea,a,b,.029,.006,.008)
    U2,F2=D.lathe_px(366,470,[(366,234),(382,230),(429,208),(470,196)],[(366,410),(382,413),(429,430),(470,441)],[(366,826),(382,829),(440,846)],[(366,676),(382,673),(429,656)],50,340,2.2,0)
    D.patch('Belt2',U2,F2,lea,[(160,424),(270,430),(C,430),(430,420),(500,424),(500,446),(400,446),(C,455),(270,456),(160,446)],[(1040,428),(Cb,440),(1380,424),(1380,446),(Cb,460),(1040,450)],.010,.006,side=one)
    D.patch('Belt',U2,F2,lea,[(150,380),(C,380),(520,380),(520,416),(C,419),(150,416)],[(1000,383),(1430,383),(1430,418),(1000,418)],.011,.006,side=one);D.frame_('front',330,399,22,18,br,.0044,.019);D.frame_('front',342,437,15,12,br,.0036,.020)
    D.ring('front',286,440,12,br,.0032,.018);D.ring('back',1173,459,12,br,.0032,.016)
    # left bracer
    D.reg=None;U3,F3=D.shell(lambda p:(D.arm>.5)&(D.hand<.75)&(p[:,0]>0),.010,12);raw=D.mat('LeatherR',.52,0,'leather',spec=.5,raw=True);A,B=D.cut(U3,F3,[(530,362),(471,414),(505,492),(600,500),(620,380)],[(1045,411),(1010,492),(900,500),(900,380),(985,362)]);D.add('Bracer',A,B,raw,.005);D.rim('BracerRim',A,B,dark,.0034,.8)
    D.reg='torso';arm(D,G,br,dark)
def arm(D,G,br,dark):
    """the mechanical arm: turned from its front and side pictures, with the crossbow at the wrist"""
    import gear
    from gear import frame
    P=gear.Gear(D,G);k=1536/639.;f=lambda x0,y0,x1,y1:tuple(v*k for v in(x0-3,y0-433,x1-3,y1-433));mt=P.mat('Arm',.36,.70,1.0,tint=1.45);J=G['PJ'] if D.MOVE else G['PJ0'];sh=np.array(J['upperarm_r']);wr=np.array(J['hand_r']);z=(sh-wr)/np.linalg.norm(sh-wr);H=1.02;M=frame(sh+z*(.115*H)-z*H+np.array([-.012,0,0]),z,(1,0,0))
    ctr=lambda W,t:np.stack([np.where(t>.66,np.maximum(W[:,0],W[:,0]*0+(38*k)),W[:,0]),np.where(t>.66,np.minimum(W[:,1],80*k),W[:,1])],1)
    def keep(W,t):
        c=np.interp(t,[0,.25,.5,.7,1],[(82-3)*k,(66-3)*k,(66-3)*k,(65-3)*k,(66-3)*k]);h=np.interp(t,[0,.62,.70,.86,.93,1],[99*k,99*k,15*k,13*k,10*k,2*k]);return np.stack([np.maximum(W[:,0],c-h),np.minimum(W[:,1],c+h)],1)
    P.loft('MechArm',f(16,438,122,714),H,mt,M,side=None,depth=.92,step=3,sides=40,smooth_=1,keep=keep,uvin=.95,sq=2.2)
    # joints that stand proud
    st=D.plain('GunSteel',(.20,.19,.18),.34,.9,60,.5,.2);at=lambda t,x=0,y=0:M[:3,3]+z*(H*(1-t))+M[:3,0]*x+M[:3,1]*y
    for t,x,r in((.415,-.055,.052),(.415,.045,.040)): D.disc('Elbow',at(t,x,-.030),np.array([-.8 if x<0 else .8,-.6,.0]),r,br,.026,1.0,st,40) if not D.MOVE else None
    X,Y,Zz=M[:3,0],M[:3,1],z
    def disc(p,n,r,mat,h):
        mv=D.MOVE;D.MOVE=None;D.disc('Boss',p,n,r,mat,h,1.,st,40);D.MOVE=mv
    disc(at(.415,-.050,-.012),-X*.85-Y*.5,.050,br,.030);disc(at(.415,-.066,-.022),-X*.85-Y*.5,.026,st,.026)
    P.slab('Crossbow',f(374,440,564,670),.40,.040,mt,frame(at(1.02,0,-.056),z,X),edge=16,org=(.5,1.))
    for t,r in((.265,.080),(.385,.066),(.47,.066),(.60,.062),(.68,.052)):
        c=at(t,0,0);th=np.linspace(0,2*np.pi,40)[:-1];
        import bpy
        q=[c+r*(X*math.cos(a)+Y*math.sin(a)*.94) for a in th];D.tube('Band',np.array(q),.0065,br,.5,up=np.array([(p_-c)/np.linalg.norm(p_-c) for p_ in q]),closed=True,sides=8,move=False)
    av=G['armv'];D.hide(lambda p:(p[:,0]<0)&(av>.42))
