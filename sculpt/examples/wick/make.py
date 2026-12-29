"""Wick, a stop-motion puppet: felt, yarn, knitting, oilcloth, rubber. Every strand, stitch and button is its own solid."""
import json,os,math,random
R=random.Random(4);P=[]
def pc(name,mat,shapes,**k): P.append(dict(name=name,material=mat,shapes=shapes,**k))
def ball(at,size,**k): return dict(type='ball',at=at,size=size,**k)
def tube(p,r,**k): return dict(type='tube',points=p,r=r,**k)
def rope(p,r,**k):
    k.setdefault('pitch',.175);return dict(type='rope',points=[[round(c,4) for c in q] for q in p],r=r,phase=round(R.uniform(0,6),2),**k)
def rings(*r,**k): return dict(type='rings',rings=[list(q) for q in r],**k)
def box(at,size,**k): return dict(type='box',at=at,size=size,**k)
M=dict(mirror=True)
mix=lambda a,b,t:[x+(y-x)*t for x,y in zip(a,b)]
def dashes(on,line,step=.038,long=.62,r=.0052,**k): # hand stitches along a line of 3D points lying on a piece
    L=[0.]
    for a,b in zip(line,line[1:]): L.append(L[-1]+math.dist(a,b))
    def at(s):
        for i in range(len(L)-1):
            if s<=L[i+1] or i==len(L)-2: return mix(line[i],line[i+1],(s-L[i])/(L[i+1]-L[i]+1e-9))
    n=max(1,round(L[-1]/step));o=[]
    for i in range(n):
        a=(i+.5-long/2)*L[-1]/n;b=(i+.5+long/2)*L[-1]/n;o.append(tube([at(a),at((a+b)/2),at(b)],[r*.8,r,r*.8],on=on,hug=True,lift=[-.001,.0035,-.001]))
    return o
ell=lambda cx,cy,cz,rx,ry,n,a0=0,a1=360,sz=0.:[[cx+rx*math.sin(math.radians(a0+(a1-a0)*i/n)),cy-ry*math.cos(math.radians(a0+(a1-a0)*i/n)),cz-sz*math.cos(math.radians(a0+(a1-a0)*i/n))] for i in range(n+1)]
# ---------------- head
pc('head','felt',[rings([1.17,-.10,.10,-.10,.12],[1.26,-.16,.16,-.15,.18],[1.36,-.215,.215,-.215,.21],[1.48,-.282,.282,-.255,.27],[1.60,-.278,.278,-.235,.27],[1.70,-.252,.252,-.215,.26],[1.78,-.212,.212,-.165,.235],[1.835,-.16,.16,-.09,.19],[1.865,-.06,.06,0,.12]),ball([0,-.165,1.475],[.44,.29,.12],melt=.04),ball([0,-.12,1.335],[.46,.37,.12],melt=.03)],fine=.6)
SM=[[-.225,-.165,1.447],[-.17,-.235,1.412],[-.09,-.295,1.392],[0,-.312,1.386],[.09,-.295,1.392],[.17,-.235,1.412],[.225,-.165,1.447]]
pc('mouth','mouth',[tube(SM,[.012,.026,.031,.032,.031,.026,.012])],fine=.4);pc('gap','black',[tube([[x*.93,y-.012,z+.026] for x,y,z in SM],[.004,.011,.014,.014,.014,.011,.004])],fine=.4,picture=False)
pc('nose','nose',[ball([-.006,-.353,1.512],[.182,.178,.158])],fine=.4)
pc('nosestitch','thread',dashes('nose',ell(-.006,-.345,1.505,.092,.0,1)[:0]+[[-.006+.088*math.sin(math.radians(a)),-.362,1.512+.077*math.cos(math.radians(a))] for a in range(60,301,12)],.03,r=.004),step=.0016)
pc('eye','eye',[ball([.0775,-.232,1.612],[.152,.135,.142])],fine=.4,**M)
pc('pupil','black',[ball([.0515,-.2925,1.619],[.041,.016,.041])],step=.002,picture=False,**M)
pc('lid','felt',[ball([.081,-.229,1.616],[.170,.152,.166]),box([.08,-.25,1.545],[.3,.3,.18],op='cut',round=.004,melt=.008,turn=[4,0,0])],fine=.35,**M)
pc('seam','thread',[q for s in(1,-1) for q in dashes('head',[[s*.215,-.075,1.745],[s*.25,-.055,1.68],[s*.27,-.055,1.60],[s*.278,-.07,1.52]],.045)],step=.0018)
br=[[.012,-.24,1.722],[.055,-.245,1.752],[.11,-.232,1.756],[.16,-.205,1.738],[.202,-.165,1.700]]
pc('brow','yarn',[rope([[x+dx,y+dy,z+dz+(.006 if 0<i<4 else 0)] for i,(x,y,z) in enumerate(br)],[.018,.023,.024,.023,.017]) for dx,dy,dz in((0,.004,.018),(.003,-.016,-.004),(-.002,.012,-.022))],step=.0027,**M)
# ---------------- moustache and beard, strand after strand
def bend(a,b,c,w): # a soft S between three places
    m1=mix(a,b,.5);m2=mix(b,c,.5);return [a,[m1[0]+w,m1[1]-.004,m1[2]],b,[m2[0]-w*.7,m2[1],m2[2]],c]
ms=[]
for s in(1,-1):
    for k in range(9):
        u=k/8;x0=.012+.222*u;x1=x0+.030+.036*u;y=lambda x:-.318+.13*(x/.23)**2+.10*max(0,x-.2)/.08;zt=1.497+.030*math.sin(min(1,u*1.25)*2.2)-.028*max(0,u-.7)/.3;zb=1.418+.028*u**1.6
        ms.append(rope(bend([s*x0,y(x0)+.022,zt],[s*(x0+(x1-x0)*.45),y((x0+x1)/2)-.018,(zt+zb)/2+.008],[s*x1,y(x1)-.012,zb],s*.003),[.020,.027,.0275,.0265,.019]))
ms.append(rope([[0,-.30,1.49],[.002,-.335,1.455],[-.001,-.325,1.410]],[.020,.025,.019]))
pc('moustache','yarn',ms,step=.0027)
def beard(n,dy,dz,shr,off,start,seed):
    o=[];R.seed(seed)
    for i in range(n):
        u=(2*(i+off)/(n-1)-1)
        if abs(u)>1.02: continue
        a=abs(u);zE=1.222+.165*a**2.4+dz+R.uniform(-.014,.010);S_=[.222*u,-.300+.135*u*u+start,1.368+.062*u*u];E_=[(.318*u)*shr,-.262+.17*u*u+dy,zE];m=[.288*u,-.334+.185*u*u+dy*.45,S_[2]*.5+zE*.5]
        o.append(rope(bend(S_,m,E_,R.uniform(-.010,.010)),[.019,.0265,.0285,.0275,.020]))
    return o
pc('beard','yarn',beard(15,0,-.004,1.,0,0,1),step=.0027);pc('beard2','yarn',beard(14,.055,.004,1.0,.5,.02,2),step=.0027);pc('beard3','yarn',beard(12,.12,.012,.92,0,.05,3),step=.0027)
# hair: from under the hat, in three rows, round the back
def hair(row,seed):
    o=[];R.seed(seed);n=[11,11,10][row]
    for i in range(n):
        f=math.radians(78+(i+.5*(row%2))*(102-4*(row%2))/(n-1));sn,cs=math.sin(f),-math.cos(f);back=max(0,cs);sd=1-back
        zs=[1.70,1.62,1.53][row]-.085*back;ze=[1.540,1.448,1.350][row]-[.085,.030,-.006][row]*back**.7+R.uniform(-.026,.020)
        rs=[.262,.272,.272][row];re=[.400,.380,.348][row]*sd+[.332,.322,.298][row]*back;c=.015+.0*row
        A_=[rs*sn,c+rs*cs*.93,zs];E_=[re*sn,c+re*cs,ze];m=[(rs*.35+re*.65+.008)*sn,c+(rs*.35+re*.65+.008)*cs,zs*.42+ze*.58+.012]
        w=R.uniform(-.017,.017);q=bend(A_,m,E_,0);q[1][0]+=w*cs;q[1][1]+=w*sn;q[3][0]-=w*cs;q[3][1]-=w*sn;o.append(rope(q,[.019,.027,.029,.028,.020]))
    return o
for r_ in range(3): pc(f'hair{r_+1}','yarn',hair(r_,10+r_),step=.0027,**M)
pc('sideburn','yarn',[rope(bend([.262,-.035-.012*k,1.665-.062*k],[.312,-.020-.014*k,1.60-.058*k],[.345-.004*k,.012-.022*k,1.525-.052*k],.003),[.019,.027,.028,.027,.019]) for k in range(5)],step=.0027,**M)
# ---------------- hat
HC=[0,.078,1.725];TI=dict(turn=[-27,0,0],at=HC);cx,cy,cz=HC
pc('hat','navy',[rings(*[[cz+h,-r*.98,r*.98,cy-r*.97,cy+r*.97] for h,r in((-.03,.236),(.05,.236),(.11,.215),(.17,.186),(.225,.142),(.27,.085),(.295,.03))],knit=dict(wide=.06,high=.046,deep=.017,columns=22),tilt=TI),ball([cx,cy,cz-.03],[.42,.40,.30],op='cut',tilt=TI)],step=.0028)
pc('brim','navy',[tube(ell(cx,cy,cz+.004,.226,.232,16)[:-1],.056,closed=True,steps=96,knit=dict(wide=.054,high=.043,deep=.017,way='round'),tilt=TI)],step=.0028)
# ---------------- coat
pc('coat','coat',[rings([.522,-.408,.408,-.365,.352],[.535,-.418,.418,-.374,.362],[.60,-.412,.412,-.368,.355],[.72,-.383,.383,-.345,.330],[.85,-.348,.348,-.318,.305],[1.0,-.305,.305,-.284,.275],[1.12,-.262,.262,-.25,.24],[1.21,-.215,.215,-.21,.20],[1.27,-.15,.15,-.15,.15]),rings([.40,-.39,.39,-.345,.33],[.60,-.38,.38,-.335,.32],[.80,-.32,.32,-.28,.27],[.92,-.2,.2,-.18,.17],op='cut',melt=.004),tube([[-.062,1.12],[-.062,.95],[-.063,.75],[-.064,.50]],.004,on='self',op='cut',melt=.006),tube([[-.071,1.12],[-.071,.95],[-.072,.75],[-.073,.50]],.006,on='self',op='cut',melt=.012)],fine=.6,views=['front','back'])
H=lambda a:.0
pc('coatstitch','thread',dashes('coat',[*ell(0,-.006,.566,.415,.371,40)],.041)+dashes('coat',[[-.049,-.262,1.085],[-.049,-.29,1.0],[-.049,-.33,.80],[-.049,-.37,.585]],.041),step=.0018)
def wear(over,thick,gap,o,**k): return dict(type='wear',over=over,thick=thick,gap=gap,outline=o,seen=k.pop('seen','front'),round=k.pop('round',.004),**k)
PK=[[-.345,.835],[-.155,.835],[-.160,.735],[-.185,.690],[-.225,.676],[-.300,.682],[-.340,.705],[-.357,.745]]
pc('pocket','coat',[wear('coat',.014,-.002,PK)],step=.003)
pc('pocketstitch','thread',dashes('pocket',[[x,-.34+abs(x)*.05,z] for x,z in[[-.338,.817],[-.250,.818],[-.174,.817],[-.178,.742],[-.200,.706],[-.232,.694],[-.298,.700],[-.328,.720],[-.340,.755],[-.338,.817]]],.036),step=.0018)
CO=[[-.315,1.235],[-.285,1.135],[-.235,1.065],[-.180,1.034],[-.125,1.063],[-.050,1.098],[-.06,1.18],[-.2,1.25]]
pc('collar','coat',[wear('coat',.016,.004,CO,round=.006)],step=.003)
pc('collarstitch','thread',dashes('collar',[[x,-.27,z] for x,z in[[-.268,1.145],[-.225,1.090],[-.181,1.055],[-.13,1.082],[-.075,1.108]]],.036),step=.0018)
# hood: a hollow bowl hanging down the back
HO=[0,.165,1.27]
pc('hood','coat',[ball(HO,[.670,.445,.620]),ball([0,.165,1.285],[.622,.395,.575],op='cut'),box([0,.165,1.485],[1.,.9,.40],turn=[9,0,0],op='cut',melt=.004),tube(ell(0,.163,1.286,.323,.211,16,sz=.036)[:-1],.0165,closed=True,melt=.01)],fine=.45)
pc('hoodstitch','thread',dashes('hood',[[x,y,z-.036] for x,y,z in ell(0,.163,1.286,.33,.217,40,18,342,sz=.036)],.041)+dashes('hood',[[0,.39,1.255],[0,.385,1.18],[0,.36,1.10],[0,.30,1.02],[0,.24,.99]],.041),step=.0018)
SL=[[.17,.05,1.13],[.30,.058,1.035],[.42,.075,.915],[.535,.092,.795]];dx,dz=.70,-.714
pc('sleeve','coat',[tube(SL,[.085,.103,.101,.097]),tube([[.468,.082,.864],[.50,.087,.831],[.535,.092,.795]],[.103,.107,.108],melt=.004),box([.525+dx*.12,.092,.805+dz*.12],[.40,.40,.24],turn=[0,-44.5,0],op='cut',melt=.008),tube([[.48,.085,.85],[.56,.097,.77]],.084,op='cut',melt=.006)],fine=.55,**M)
pc('cuffstitch','thread',dashes('sleeve',[[.511+.104*math.sin(a)*.714,.088-.104*math.cos(a),.822+.104*math.sin(a)*.70] for a in[math.radians(q) for q in range(0,361,12)]],.036),step=.0018,**M)
# buttons
def but(z,x=.006):
    c=[[x+.0605*math.cos(a*math.pi/16),z+.0605*math.sin(a*math.pi/16)] for a in range(32)];h=[[[x+sx*.0165+.0075*math.cos(a*math.pi/5),z+sz*.0165+.0075*math.sin(a*math.pi/5)] for a in range(10)] for sx in(1,-1) for sz in(1,-1)]
    return [dict(type='plate',outline=c,holes=h,on='coat',thick=.022,lift=.014,round=.007),dict(type='ring',at=[x,z],on='coat',radius=.050,r=.0105,lift=.022,melt=.004)]
for i,z in enumerate((1.028,.864,.690)):
    pc(f'button{i+1}','wood',but(z),step=.0024)
    X_=.006;pc(f'buttonthread{i+1}','thread',[tube([[X_+a*.017,z+b*.017],[X_,z],[X_-a*.017,z-b*.017]],.0045,on=f'button{i+1}',lift=[-.008,.004,-.008]) for a,b in((1,1),(1,-1))]+[tube([[X_+.060,z-.002],[X_+.072,z+.006],[X_+.083,z+.004],[X_+.083,z-.006],[X_+.070,z-.007]],.0042,on='coat',lift=.006)],step=.0018)
# ---------------- scarf: a ring and an end that hangs
a0=180-math.degrees(math.asin(.027/.25));SR=ell(0,-.012,1.262,.252,.236,20,a0,a0+360,sz=.086)[:-1]
N=18;cre=[[0,1/36],[35/36,1]]+[[k/N-1/36,k/N+1/36] for k in range(2,N,2)];red=[[k/N-1/36,k/N+1/36] for k in range(1,N,2)]
kn=dict(wide=.044,high=.036,deep=.014)
for nm,m,pt in(('scarfred','red',red),('scarfcream','cream',cre)): pc(nm,m,[tube(SR,.057,closed=True,steps=100,knit=kn,part=pt)],step=.0028)
TL=[[.196,-.215,1.262],[.212,-.215,1.17],[.226,-.235,1.06],[.240,-.255,.94],[.254,-.275,.822]];TK=dict(wide=.044,high=.036,deep=.014,columns=5)
for nm,m,pt in(('tailred','red',[[0,1/6],[2/6,3/6],[4/6,5/6]]),('tailcream','cream',[[1/6,2/6],[3/6,4/6],[5/6,1.02]])): pc(nm,m,[tube(TL,[.088,.092,.096,.098,.102],flat=.26,up=[.62,-.78,0],steps=60,knit=TK,part=pt)],step=.0028)
fr=[]
for k in range(7):
    t=(k-3)/3;x,y=.254+t*.092,-.283+t*.066;fr.append(('red' if k in(0,1,4,6) else 'cream',rope([[x,y,.838],[x+.004*t,y-.012,.79],[x+.018*t+R.uniform(-.004,.004),y-.012,.735],[x+.030*t,y-.008,.692-.012*(1-abs(t))]],[.018,.0215,.0225,.017],pitch=.105)))
for c in('red','cream'): pc('fringe'+c,c,[q for m,q in fr if m==c],step=.0024)
# ---------------- hands and legs
pc('hand','felt',[tube([[.50,.088,.835],[.565,.098,.76]],[.062,.068]),ball([.582,.100,.705],[.150,.205,.215],melt=.03)]+[tube([[.600,.098+(y-.098)*.8,.72],[.640,y,.655],[.632,y,.600],[.590,y,z]],[.036,.036,.035,.031],melt=.014) for y,z in((.028,.572),(.080,.552),(.132,.555),(.176,.588))]+[tube([[.565,.035,.755],[.522,-.006,.715],[.512,-.020,.665]],[.036,.035,.031],melt=.018)],fine=.4,**M)
pc('leg','felt',[tube([[.18,.003,.60],[.18,.004,.32]],[.080,.082])],fine=.6,**M)
# ---------------- boots
pc('boot','boot',[rings([.07,.075,.300,-.10,.148],[.14,.072,.302,-.095,.146],[.22,.080,.292,-.095,.128],[.30,.082,.286,-.103,.122],[.392,.074,.296,-.113,.130]),ball([.254,-.205,.128],[.296,.305,.190],melt=.045),ball([.22,-.09,.13],[.27,.26,.20],melt=.05),tube([[.185+.110*math.cos(a*math.pi/12),.0085+.120*math.sin(a*math.pi/12),.390] for a in range(24)],.0125,closed=True,melt=.004),rings([.30,.095,.275,-.09,.11],[.44,.090,.280,-.097,.114],op='cut',melt=.003),
 tube([[.10,-.125,.236],[.19,-.145,.226],[.285,-.115,.236]],.004,on='self',hug=True,op='cut',melt=.022),tube([[.095,-.08,.272],[.19,-.112,.262],[.285,-.075,.276]],.004,on='self',hug=True,op='cut',melt=.02)],fine=.5,**M)
lug=[]
for a in range(0,360,24):
    q=math.radians(a);
    if not(30<a<150): lug.append(box([.247+.178*math.cos(q),-.195+.175*math.sin(q) if a<180 or a>=180 else 0,.004],[.070,.020,.062],turn=[0,0,a],op='cut',round=.004,melt=.004))
for a in(-60,-20,20,60,100,140,180):
    q=math.radians(a+40);lug.append(box([.183+.130*math.cos(q),.075+.085*math.sin(q),.004],[.06,.020,.062],turn=[0,0,a+40],op='cut',round=.004,melt=.004))
pc('sole','sole',[rings([.004,.082,.408,-.362,-.045],[.045,.080,.411,-.366,-.040],[.098,.090,.400,-.352,-.05],square=2.5),rings([.004,.058,.312,-.02,.158],[.045,.056,.314,-.03,.161],[.098,.066,.306,-.04,.150],square=2.8,melt=.01),box([.19,-.06,.066],[.23,.20,.055],melt=.02),*lug],fine=.45,**M)
m=lambda like,c,d,l,**k:dict(like=like,colour=c,dark=d,light=l,**k)
js=dict(scale=2.,ambient=.92,depth=.7,pictures=1.,light='flat',glow=.35,materials=dict(felt=m('felt','#EE7F0C','#A9470A','#FFA43A',size=.35,sheen=.08,spec=.12,trim=1.6),nose=m('felt','#E2620F','#9C360C','#F98B40',size=.35,sheen=.08,spec=.12,picture=False),eye=m('felt','#F1E9DF','#A08C7C','#FFFFFF',rough=.9,spec=.1,picture=False),black=dict(like='plain',colour='#141010',rough=.3),mouth=m('felt','#8E1712','#3C0807','#B93028',size=.3),
 yarn=m('felt','#FFE8C6','#8A6238','#FFF4E0',size=.22,relief=.8,sheen=.08,spec=.12,cavity=.55,seam=.6,seam_size=.006,show=.9,picture=False),thread=dict(like='plain',colour='#F4E9CF',dark='#C8AE80',rough=.8,picture=False),navy=m('felt','#253268','#0A0E26','#3D4A8A',size=.22,relief=.8,sheen=.08,spec=.12,cavity=.55,seam=.6,seam_size=.006,show=.9,picture=False),red=m('felt','#C22227','#5A0A10','#D8443F',size=.22,relief=.8,sheen=.08,spec=.12,cavity=.55,seam=.6,seam_size=.006,show=.9,picture=False),cream=m('felt','#FFE8C6','#8A6238','#FFF4E0',size=.22,relief=.8,sheen=.08,spec=.12,cavity=.55,seam=.6,seam_size=.006,show=.9,picture=False),
 coat=m('oilcloth','#F0B010','#A86C06','#FFD24A',trim=2.5),wood=m('plain','#B27D4E','#6B4022','#D9A877',rough=.5),boot=m('rubber','#434F28','#232B14','#74834E'),sole=m('rubber','#5C4C32','#2C2215','#8A744E')),pieces=P)
json.dump(js,open(os.path.dirname(os.path.abspath(__file__))+'/figure.json','w'),indent=0);print(len(P),'pieces')
