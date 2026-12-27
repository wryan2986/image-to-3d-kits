import numpy as np,math
from dress import *
C=302.;Cb=1245.
POSE=dict(r=dict(u=(-.45,-.05,-1),l=(-.45,-1,.42),h=(-.10,-1,.55),curl=(16,20,14),palm=(-1,0,.1)),l=dict(u=(.40,.05,-1),l=(.30,-.18,-1),h=(.14,-.18,-1),curl=(14,16,10)))
HIDE=[[(738,175),(795,175),(800,330),(795,440),(785,470),(782,540),(742,540),(734,470),(746,440),(750,330)],[(706,848),(742,848),(757,900),(757,1000),(690,1000),(706,930)]]
BACKING=(660,(.42,.36,.34))
COPY={0:(54,0),1:(62,0)}
def build(D,G):
    z=D.z;cor=D.mat('Corset',.55,0,'leather',spec=.5);cl=D.mat('Gown',.80,0,'cloth',bump=.7,sheen=.25);gm=D.mat('GoldP',.34,1,'steel',bump=1.0,tint=(1.15,1.1,1.0));gold=D.plain('Gold',(.86,.52,.14),.26,1,80,.5);gs=D.plain('GoldS',(.62,.38,.12),.36,1,90,.5)
    f_=[(C,372),(262,372),(240,366),(236,328),(208,292),(200,268),(200,252),(220,236),(240,227),(256,229),(270,236),(284,249),(292,260),(C,263)];b_=[(Cb,378),(1175,372),(1165,330),(1140,285),(1135,262),(1180,262),(Cb,262)]
    U,F=D.shell(lambda p:(p[:,2]>z(385))&(p[:,2]<z(215))&(D.arm<.45),.0070,10,.25);A,B=D.cut(U,F,mir(f_,C),mir(b_,Cb));D.add('Corset',A,B,cor,.0045,flip=dict(front=(1,C)),side=lambda p:np.ones(len(p)),sc=(.86,.97));D.cover(A,B);D.rim('CorsetRim',A,B,gold,.0036,.8,pick=lambda P:P[:,2]>z(300))
    # gown
    L=[(352,238),(368,229),(396,201),(435,181),(475,161),(537,153),(600,140),(660,128),(780,111),(870,100),(956,98)];Rr=[(y,2*C-x) for y,x in L];Fd=[(352,686),(385,678),(413,664),(458,655),(537,640),(627,640),(757,637),(956,640)];Bk=[(352,798),(362,802),(402,830),(447,841),(486,840),(559,846),(627,863),(745,880),(824,892),(909,900),(956,902)]
    U,F=D.lathe_px(352,955,L,Rr,Fd,Bk,170,440,2.1,1.6);na=440;R=U.reshape(-1,na,3);nz=len(R);th=np.linspace(0,2*np.pi,na,endpoint=False);t=np.linspace(0,1,nz)[:,None]
    w=(np.sin(th*19+.6)+.55*np.sin(th*11+2.1)+.35*np.sin(th*31))[None]*.015*smooth(.15,1.,t)**1.1;d=R-R.mean(1,keepdims=True);d[...,2]=0;d/=np.linalg.norm(d,axis=2)[...,None];U=(R+d*w[...,None]).reshape(-1,3);D.cover(U,F)
    one=lambda p:np.ones(len(p));bk=[(960,345),(1530,345),(1530,935),(1400,940),(1330,945),(Cb,952),(1160,945),(1090,940),(960,935)]
    left=[(262,345),(262,396),(236,444),(206,480),(188,514),(181,560),(179,600),(187,660),(187,712),(172,780),(170,840),(172,880),(152,915),(133,937),(60,937),(40,870),(40,345)];right=[(262,345),(262,396),(244,440),(254,537),(269,600),(272,640),(290,690),(274,735),(293,780),(274,808),(292,862),(325,905),(320,935),(345,945),(420,942),(470,934),(560,932),(560,345)]
    A,B=D.cut(U,F,left,[(max(x,Cb),y) for x,y in bk]);D.add('GownR',A,B,cl,.003,side=one,sc=(.80,.95),inset=5.);D.rim('GownRimR',A,B,gold,.0026,.8,pick=lambda P:(P[:,2]<z(452))&~((np.abs(P[:,0]-.0)<.02)&(P[:,1]>0)&(P[:,2]>z(925))))
    A,B=D.cut(U,F,right,[(min(x,Cb),y) for x,y in bk]);D.add('GownL',A,B,cl,.003,side=one,sc=(.80,.95),inset=5.);D.rim('GownRimL',A,B,gold,.0026,.8,pick=lambda P:(P[:,2]<z(452))&~((np.abs(P[:,0]-.0)<.02)&(P[:,1]>0)&(P[:,2]>z(925))))
    q=(R-d*(.014+.03*t)[...,None]).reshape(-1,3);red=D.plain('Lining',(.16,.022,.010),.85,0,300,.6,.2);A,B=D.cut(q,F,[(236,452),(206,488),(180,520),(170,600),(178,700),(160,840),(140,930),(40,930),(40,430),(236,430)],[(960,430),(1530,430),(1530,932),(960,932)]);D.solid('Lining',D.compact(A,B)[0],D.compact(A,B)[1],red);A,B=D.cut(q,F,[(270,430),(270,560),(290,640),(300,700),(290,740),(305,780),(290,810),(310,870),(345,930),(560,930),(560,430)],None);D.solid('Lining2',D.compact(A,B)[0],D.compact(A,B)[1],red)
    U2,F2=D.lathe_px(340,600,[(340,240)]+[(y,x-1) for y,x in L[1:7]],[(340,364)]+[(y,x+1) for y,x in Rr[1:7]],Fd[:5]+[(600,640)],[(340,796)]+Bk[1:7],90,360,2.1,1.6)
    D.patch('SashR',U2,F2,cl,[(262,380),(283,398),(262,430),(246,456),(205,505),(185,548),(150,575),(90,570),(90,420),(200,396)],[(1237,396),(1236,461),(1210,492),(1175,531),(1130,565),(1096,590),(1030,590),(1030,420),(1150,396)],.009,.005,side=one)
    D.patch('SashL',U2,F2,cl,[(342,380),(321,398),(340,430),(356,452),(400,492),(436,524),(520,560),(520,420),(404,396)],[(2*Cb-x,y) for x,y in [(1237,396),(1236,461),(1210,492),(1175,531),(1130,565),(1096,590),(1030,590),(1030,420),(1150,396)]],.009,.005,side=one)
    A,B=D.patch('Chevron',U2,F2,cl,[(268,388),(336,388),(334,404),(306,455),(278,412)],None,.011,.004);D.rim('ChevronRim',A,B,gold,.0026,.8)
    A,B=D.patch('Belt',U2,F2,gm,[(229,346),(268,357),(C,360),(336,357),(375,346),(384,368),(340,384),(C,390),(264,384),(220,368)],[(1165,358),(Cb,371),(1325,358),(1336,380),(Cb,394),(1154,380)],.012,.007,side=one);D.rim('BeltRim',A,B,gold,.0034,.8)
    yb=G['PJ0']['thigh_l'][1];D.hide(lambda p:(G['armv']<.3)&(np.abs(p[:,0])<.24)&(((p[:,2]<z(352))&(p[:,2]>z(425)))|((p[:,1]>yb-.02)&(p[:,2]<z(352))&(p[:,2]>z(560)))))
    # sandals
    for sd,nm in((1,'l'),(-1,'r')):
        J=G['PJ0'];kn,an=np.array(J['calf_'+nm]),np.array(J['foot_'+nm]);
        for s_ in(1,-1):
            ks=[(.70,0),(.74,s_*90),(.78,s_*180),(.82,s_*270),(.86,s_*360),(.90,s_*450),(.94,s_*520)];D.tube('Strap',D.limb(kn,an,ks,.0022,220),.0036,gs,.5,sides=8)
        D.tube('StrapTop',D.limb(kn,an,[(.70,0),(.70,180),(.70,360)],.0022,80),.0040,gs,.5,sides=8)
        ft=D.V[(D.V[:,2]<.09)&(D.V[:,0]*sd>0)];y0,y1=ft[:,1].min(),ft[:,1].max();cx=lambda y:ft[np.abs(ft[:,1]-y)<.012][:,0]
        for a,b in((.24,.24),(.30,.42),(.42,.30),(.44,.58),(.58,.44)):
            P_=[]
            for u in np.linspace(0,1,26):
                y=y0+(y1-y0)*(a+(b-a)*u);X=cx(y);x=X.min()-.004+(np.ptp(X)+.008)*u;r=D.tree.ray_cast(Vector((x,y,.30)),Vector((0,0,-1)));P_.append(np.array(r[0])+[0,0,.0026] if r[0] and r[0][2]<.14 else np.array([x,y,.004]))
            D.tube('FootStrap',smoothline(np.array(P_),2),.0040,gs,.45,sides=8,up=np.array([0,0,1.]))
    D.soles(gs,.001,.014,.0,.008,'Sandal')
    # cuffs
    D.reg=None;U3,F3=D.shell(lambda p:(D.arm>.5)&(D.hand<.75),.007,14)
    for f1,b1 in(([(116,387),(147,411),(113,462),(84,444),(100,410)],[(1424,389),(1395,411),(1428,459),(1455,441),(1440,410)]),([(480,389),(450,411),(484,462),(512,444),(500,410)],[(1059,387),(1089,411),(1057,456),(1029,441),(1044,410)])):
        A,B=D.cut(U3,F3,f1,b1);D.add('Cuff',A,B,gm,.004);D.rim('CuffRim',A,B,gold,.0034,.9)
    D.reg='torso';jewels(D,G,gold,gm)
def jewels(D,G,gold,gm):
    import gear,bpy
    from gear import frame,grip
    P=gear.Gear(D,G);gt=P.mat('GoldG',.30,1,1.0,tint=1.15);J=G['PJ0'];z=D.z
    r=D.on('front',C,375,.004);n=np.array([0,-1,.02]);P.slab('Medallion',(450,540,838,935),.104,.018,gt,frame(r[0]+[0,-.010,0],(0,0.02,1)),edge=16,org=(.5,.5),pw=.6)
    # chain and pendant
    pts=[D.around([(0,z(196)),(0,z(196))],.004,4)[0]];r=D.on('front',C,200,.004);k=[(4,z(190)),(22,z(176)),(48,z(163)),(80,z(156)),(120,z(152)),(180,z(150))];A=D.around(k,.0035,60);B=D.around([(-a,b) for a,b in k],.0035,60)
    ch=np.r_[B[::-1],A];
    from hair import resample
    q=resample(ch,150);t=np.arange(150);D.tube('Chain',q,.0021+.0009*np.sin(t*2.1),gold,.8,sides=8)
    P.slab('Pendant',(120,735,337,955),.044,.008,gt,frame(r[0]+[0,-.004,0],(0,.0,1)),edge=10,org=(.5,.5),pw=.6)
    # hoops
    o=G['o'];ez=G['ez'];hd=G['Hd'] if 'Hd' in G else None
    for sd in(1,-1):
        e=o[G['bodyv']];e=e[(e[:,0]*sd>.060)&(np.abs(e[:,2]-(ez-.045))<.012)&(e[:,1]<G['C'].yf+.14)];p=e[np.argmax(e[:,0]*sd)];c=p+np.array([sd*.004,-.002,-.030]);th=np.linspace(0,2*np.pi,49)[:-1];D.tube('Hoop',np.array([c+.024*np.array([0,math.sin(a),math.cos(a)]) for a in th]),.0028+.0016*(1-np.cos(th))/2,gold,1.,up=np.array([1.,0,0]),closed=True,sides=12)
    # laurel circlet with a round red gem
    H=G['Hd'];ln=[]
    for a in np.linspace(-180,180,181): ln.append(H.path([(a,np.interp(abs(a),[0,40,90,180],[30,27,17,10])),(a,np.interp(abs(a),[0,40,90,180],[30,27,17,10]))],[.016+.010*smooth(20,70,abs(a))]*2,3)[0][1])
    ln=smoothline(np.array(ln[:-1]),6,True);ctr=ln.mean(0);D.tube('Circlet',ln,.0026,gold,1.,up=(ln-ctr)/np.linalg.norm(ln-ctr,axis=1)[:,None],closed=True,sides=10)
    m=len(ln)
    for i in range(0,m,3):
        a=-180+i*2
        if abs(a)<13: continue
        p=ln[i];T=ln[(i+1)%m]-ln[i-1];T/=np.linalg.norm(T);T*=-np.sign(a) if a else 1;N=p-ctr;N/=np.linalg.norm(N);B=np.cross(N,T)
        for s_ in(1,-1):
            d=T*.8+B*.6*s_+N*.10;d/=np.linalg.norm(d);u=np.linspace(0,1,9);D.tube('Leaf',p[None]+d[None]*(u*.026)[:,None]+N[None]*(.003*np.sin(u*3.1))[:,None],np.array([.0008,.0032,.0050,.0058,.0056,.0046,.0032,.0017,.0004]),gold,.30,up=N,sides=8)
    f=ln[90];N=np.array([0,-1,.30]);N/=np.linalg.norm(N);X=np.array([1.,0,0]);Y=np.cross(N,X)*-1;V=[f+N*.010];
    for i in range(16): a=i/16*2*np.pi;rr=(.034 if i%4==0 else .025) if i%2==0 else .0155;V.append(f+N*.003+rr*(math.sin(a)*X+math.cos(a)*np.array([0,.29,.957])))
    V+= [v-N*.006 for v in V[1:]];Fc=[(0,1+(i+1)%16,1+i) for i in range(16)]+[(1+i,1+(i+1)%16,17+(i+1)%16,17+i) for i in range(16)];D.solid('Star',np.array(V),Fc,gold,smooth_=False,bev=.0006)
    gem=D.plain('Gem',(.42,.010,.006),.08,0,20,.9,.0,1.);D.disc('GemO',f+N*.006,N,.0150,gem,.009,1.2,gold,48)
    if D.MOVE: flame(D,G)
def flame(D,G):
    """a small fire hovering over her open palm"""
    import bpy
    p=G['PJ'];c=(np.array(p['hand_r'])*.3+np.array(p['middle_01_r'])*.7)+np.array([0,-.01,.05]);m=bpy.data.materials.new('Fire');m.use_nodes=True;n=m.node_tree.nodes;L=m.node_tree.links;n.clear();o=n.new('ShaderNodeOutputMaterial');e=n.new('ShaderNodeEmission');t=n.new('ShaderNodeBsdfTransparent');x=n.new('ShaderNodeMixShader');lw=n.new('ShaderNodeLayerWeight');lw.inputs[0].default_value=.35;cr=n.new('ShaderNodeValToRGB');cr.color_ramp.elements[0].color=(1,.34,.03,1);cr.color_ramp.elements[1].color=(.85,.055,.002,1);L.new(lw.outputs[1],cr.inputs[0]);L.new(cr.outputs[0],e.inputs[0]);e.inputs[1].default_value=.95;mr=n.new('ShaderNodeMapRange');mr.inputs[1].default_value=.35;mr.inputs[2].default_value=.95;mr.inputs[3].default_value=.80;mr.inputs[4].default_value=0;L.new(lw.outputs[1],mr.inputs[0]);L.new(mr.outputs[0],x.inputs[0]);L.new(t.outputs[0],x.inputs[1]);L.new(e.outputs[0],x.inputs[2]);L.new(x.outputs[0],o.inputs[0])
    r=np.random.RandomState(4)
    for i in range(17):
        a=r.rand()*6.28;d=.026*r.rand();h=r.uniform(.06,.17)*(1.25 if i==0 else 1);u=np.linspace(0,1,22);ph=r.rand()*6.28;P=c+np.stack([d*np.cos(a)*(1-u)+.012*np.sin(u*5+ph)*u,d*np.sin(a)*(1-u)+.010*np.cos(u*4.4+ph)*u,-.02+h*u],1);D.tube('Flame',P,np.interp(u,[0,.12,.3,.6,1],[.002,.010,.013,.006,.0004])*r.uniform(.7,1.1),m,1.,up=np.array([1.,0,0]),sides=14,move=False)
    q=bpy.data.lights.new('FireL','POINT');q.energy=2.2;q.color=(1,.42,.12);q.shadow_soft_size=.05;ob=bpy.data.objects.new('FireL',q);ob.location=c+np.array([0,-.02,.07]);bpy.context.scene.collection.objects.link(ob)
