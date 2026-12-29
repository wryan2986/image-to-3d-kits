import json,math
M=True;P=[]
def pc(name,mat,shapes,**k): P.append(dict(name=name,material=mat,shapes=shapes,**k))
def ball(at,size,**k): return dict(type="ball",at=at,size=size,**k)
def tube(p,r,**k): return dict(type="tube",points=p,r=r,**k)
def wear(over,thick,**k): return dict(type="wear",over=over,thick=thick,**k)
def ring(at,radius,r,normal,**k): return dict(type="ring",at=at,radius=radius,r=r,normal=normal,**k)
# ---- head
pc("head","skin",[dict(type="rings",rings=[[1.135,-.07,.07,-.12,.06],[1.16,-.13,.13,-.17,.12],[1.20,-.18,.18,-.212,.17],[1.25,-.212,.212,-.232,.20],[1.30,-.226,.226,-.234,.22],[1.35,-.226,.226,-.226,.23],[1.40,-.212,.212,-.202,.23],[1.45,-.187,.187,-.172,.23],[1.50,-.163,.163,-.146,.22],[1.55,-.146,.146,-.124,.20],[1.60,-.122,.122,-.100,.17],[1.64,-.08,.08,-.06,.12]]),
 ball([0,-.205,1.30],[.13,.07,.045],melt=.03),
 tube([[.066+.047*math.cos(math.radians(q)),-.128+.030*abs(math.cos(math.radians(q)))**1.5*(1.3 if q<90 else .2),1.494+.047*math.sin(math.radians(q))] for q in(165,140,115,90,65,40,15)],[.004,.007,.008,.008,.008,.007,.004],melt=.010,mirror=M),
 tube([[.034,-.140,1.466],[.064,-.140,1.449],[.096,-.118,1.462]],[.005,.008,.005],melt=.012,mirror=M),
 tube([[-.075,1.215],[-.04,1.192],[0,1.184],[.04,1.192],[.075,1.215]],[.001,.005,.007,.005,.001],on="self",op="cut",melt=.014),
 ball([.066,-.122,1.492],[.086,.060,.094],op='cut',melt=.006,mirror=M),
 dict(type="plate",outline=[[-.074,1.352],[0,1.360],[.074,1.352],[.056,1.312],[.030,1.290],[0,1.284],[-.030,1.290],[-.056,1.312]],smooth=True,at=[0,-.20,0],thick=.15,round=.02,op="cut",melt=.008)],
 melt=.02,fine=.8,paint=[dict(at=[.155,1.405],size=[.15,.12],colour="#F07C68",soft=.09,strength=.55,mirror=M),dict(at=[0,-.18,1.325],size=[.142,.20,.082],colour="#5A1012",soft=.004)])
pc("nose","skin",[ball([0,-.205,1.430],[.128,.132,.104]),ball([.042,-.180,1.413],[.058,.075,.060],melt=.02,mirror=M)],melt=.02,paint=[dict(at=[0,-.23,1.43],size=[.16,.16,.13],colour="#F08070",soft=.06,strength=.6)])
pc("ear","skin",[ball([.228,.105,1.392],[.062,.105,.150],turn=[0,14,0]),ball([.262,.098,1.400],[.050,.062,.094],turn=[0,14,0],op="cut",melt=.016),ball([.236,.076,1.388],[.026,.024,.036],melt=.012)],mirror=M,fine=.7,paint=[dict(at=[.245,.10,1.40],size=[.06,.07,.10],colour="#E8785C",soft=.03,strength=.6)])
pc("eye","eye",[ball([.066,-.100,1.492],[.080,.086,.088])],mirror=M,fine=.7,paint=[dict(at=[.053,1.483],size=.040,colour="#6B3A1A",soft=.002),dict(at=[.053,1.483],size=.024,colour="#0A0605",soft=.002)])
P[-1]['paint']=[dict(at=[.052,1.483],size=.043,colour="#4A230E",soft=.002,mirror=M),dict(at=[.052,1.483],size=.037,colour="#8A4E22",soft=.003,mirror=M),dict(at=[.052,1.483],size=.024,colour="#0A0605",soft=.002,mirror=M),dict(at=[.060,1.493],size=.0085,colour="#FFFFFF",soft=.002),dict(at=[-.044,1.493],size=.0085,colour="#FFFFFF",soft=.002)]
pc("lash","hair",[tube([[.066+.0425*math.cos(math.radians(q)),-.1385+.034*abs(math.cos(math.radians(q)))**1.5*(1.2 if q<90 else .25),1.492+.0445*math.sin(math.radians(q))] for q in(160,135,110,90,70,45,20)],[.001,.0024,.0028,.0028,.0028,.0024,.001])],mirror=M,fine=.4)
pc("teeth","tooth",[dict(type="plate",outline=[[-.052,1.352],[.052,1.352],[.044,1.332],[.020,1.327],[-.020,1.327],[-.044,1.332]],at=[0,-.198,0],thick=.022,round=.006,bend=0.)],fine=.6)
pc("tongue","tongue",[ball([0,-.175,1.294],[.082,.09,.040])],fine=.7)
pc("brow","hair",[tube([[.034,1.590],[.056,1.605],[.080,1.594],[.106,1.553]],[.011,.0155,.0135,.002],on="head",lift=.006,flat=.7)],mirror=M,fine=.5)
pc("moustache","hair",[tube([[.004,-.238,1.378],[.040,-.244,1.362],[.080,-.232,1.352],[.120,-.200,1.362],[.151,-.160,1.392],[.151,-.152,1.424],[.130,-.170,1.434],[.117,-.180,1.420]],[.014,.024,.027,.024,.0165,.0105,.0072,.0035],flat=.85,up=[0,-1,0])],mirror=M,fine=.45)
# ---- hair
pc("hairform","hair",[ball([0,.135,1.430],[.480,.340,.370]),ball([0,.10,1.52],[.34,.30,.18],melt=.05)],hidden=True)
FACE=[[-.17,.17,-.3,.06,1.1,1.8],[-.3,.3,-.3,-.005,1.1,1.8],[-.17,.17,-.1,.32,1.555,1.8],[.17,.30,-.1,.095,1.2,1.455],[-.30,-.17,-.1,.095,1.2,1.455]]
pc("curls","hair",[ball([0,.135,1.430],[.470,.330,.360]),dict(type="curls",on="hairform",count=78,size=.104,turns=1.9,**{"not":FACE},clear=["ear"],lift=.12,melt=.0)],fine=.55)
pc("fringe","hair",[dict(type="curls",on="head",places=[[-.085,-.06,1.612],[-.045,-.08,1.628],[.0,-.085,1.640],[.042,-.08,1.632],[.082,-.06,1.615],[.125,-.02,1.59],[-.125,-.02,1.59]],size=.054,lift=.35)],fine=.4)
# ---- hat: tilted back
t=math.radians(17);O=(0,.165,1.712);a=(0,math.sin(t),math.cos(t));Y=(0,math.cos(t),-math.sin(t))
def H(x,y,h): return [x,O[1]+y*Y[1]+h*a[1],O[2]+y*Y[2]+h*a[2]]
lobes=[]
for i in range(8):
    f=math.pi*2*i/8-math.pi/2;c,d=math.cos(f),math.sin(f)*.95;k=min(1,(1+math.sin(f))*1.) # the front hangs less than the sides and the back
    lobes.append(tube([H(c*r,d*r,h) for r,h in((.035,.200),(.125,.208),(.190,.125-.02*k),(.178,.050-.045*k),(.12,.030-.03*k))],[.075,.092,.102,.072,.035]))
pc("hat","white",lobes+[ball(H(0,-.01,.125),[.47,.45,.31],turn=[-17,0,0])],melt=.022)
pc("hatband","white",[tube([H(0,0,-.30),H(0,0,.06)],.158),dict(type="box",at=H(0,0,-.145-.15),size=[.6,.6,.30],round=.004,turn=[-17,0,0],op="cut",melt=.008)],melt=.006)
# ---- jacket
pc("jacket","white",[dict(type="rings",rings=[[.500,-.372,.372,-.362,.350],[.53,-.388,.388,-.384,.362],[.60,-.396,.396,-.396,.370],[.70,-.396,.396,-.398,.370],[.80,-.388,.388,-.386,.360],[.90,-.366,.366,-.360,.338],[1.0,-.335,.335,-.318,.312],[1.1,-.292,.292,-.262,.282],[1.18,-.235,.235,-.19,.245],[1.24,-.15,.15,-.10,.17]]),
 dict(type="ring",at=[0,-.014,.530],radius=[.402,.390],r=.0035,normal=[0,0,1],op="cut",melt=.008)],melt=.02)
pc("panel","white",[wear("jacket",.014,gap=-.006,round=.003,outline=[[-.192,.505],[.192,.505],[.194,.80],[.178,1.0],[.150,1.13],[-.150,1.13],[-.178,1.0],[-.194,.80]])])
AX=(.643,-.766)
UP=[.766,0,.643]
pc("sleeve","white",[tube([[.215,.09,1.085],[.335,.105,1.035],[.425,.112,.930],[.468,.115,.878]],[.115,.127,.124,.122],flat=.80,up=UP),
 tube([[.30,-.04,.97],[.38,-.03,.99],[.47,.0,1.0]],[.001,.006,.001],on="self",hug=True,op="cut",melt=.02)],mirror=M,melt=.02)
def cf(s,rr,w): return ring([.487+AX[0]*s,.115,.858+AX[1]*s],[rr,rr*.66],w,[AX[0],0,AX[1]])
pc("cuff","white",[cf(-.052,.108,.030),cf(-.026,.110,.031),cf(0,.108,.030)],mirror=M,melt=.03)
pc("hand","skin",[tube([[.44,.112,.92],[.515,.105,.805],[.560,.100,.72]],[.082,.080,.066]),ball([.570,.095,.705],[.105,.190,.150],melt=.04),
 *[tube([[.585,y,.690],[.604,y-.002,.635],[.594,y-.004,z]],[.027,.0265,.022]) for y,z in((.028,.605),(.075,.594),(.120,.594),(.160,.606))],
 tube([[.550,.035,.755],[.512,-.012,.700],[.503,-.022,.672]],[.034,.029,.024],melt=.03)],mirror=M,melt=.010,fine=.8)
for i,(x,z) in enumerate(((.110,.957),(.117,.806),(.119,.655))):
    pc(f"button{i}","red",[ball([x,z],[.062,.022,.062],on="panel",out=.55),dict(type="ring",at=[x,z],on="panel",lift=.007,radius=.0245,r=.0065),ball([x,z],[.030,.012,.030],on="panel",out=1.2)],mirror=M,fine=.5,melt=.003)
# ---- neckerchief: dips in front
def roll(o,z,r): # one roll of cloth round the neck, o further out, z higher
    q=[(0,-.215,1.135),(.115,-.172,1.163),(.190,-.075,1.198),(.212,.045,1.212),(.150,.180,1.212),(0,.232,1.210)];q=q+[(-x,y,h) for x,y,h in q[4:0:-1]];return tube([[x*(1+o),y*(1+o),h+z] for x,y,h in q],r,closed=True)
pc("scarf","red",[roll(.08,-.018,.036),roll(-.06,.030,.034),roll(-.12,.0,.040)],melt=.008)
pc("knot","red",[ball([-.004,-.236,1.120],[.076,.066,.086]),tube([[-.018,-.262,1.150],[-.010,-.272,1.12],[-.016,-.262,1.09]],[.001,.003,.001],op="cut",melt=.008)],fine=.7)
pc("scarfends","red",[tube([[-.020,-.246,1.105],[-.075,-.276,1.075],[-.120,-.292,1.040],[-.160,-.302,1.012]],[.020,.040,.036,.004],flat=.42,up=[0,-1,.3]),tube([[.018,-.246,1.105],[.065,-.274,1.080],[.112,-.288,1.045],[.155,-.296,1.014]],[.020,.038,.036,.004],flat=.42,up=[0,-1,.3])],fine=.7)
# ---- trousers and clogs
pc("trousers","check",[dict(type="rings",mirror=M,rings=[[.150,.080,.252,-.070,.135],[.175,.076,.262,-.086,.145],[.20,.072,.270,-.096,.155],[.30,.048,.298,-.135,.190],[.40,.016,.322,-.190,.235],[.50,-.030,.345,-.262,.300],[.58,-.05,.34,-.28,.30]])],melt=.012,
 paint=[dict(check=.0405,axis=.165,yaxis=.03,radius=.165,colour="#1D4F9A")])
SO=[[.070,.125],[.165,.145],[.255,.120],[.288,.02],[.325,-.09],[.318,-.185],[.250,-.232],[.160,-.212],[.095,-.12],[.064,.02]]
pc("clog","rubber",[ball([.222,-.100,.088],[.232,.262,.150],turn=[0,0,14]),ball([.166,.050,.090],[.186,.190,.150]),ring([.166,.040,.160],[.080,.092],.015,[0,.12,1],melt=.012),
 *[ball([y,z],.013,on="self",seen="left",op="cut",melt=.003) for y,z in((-.040,.066),(-.005,.069),(.030,.074))],dict(type="box",at=[.2,0,-.0],size=[.6,.8,.07],op="cut",melt=.004)],melt=.05,mirror=M,fine=.8)
pc("clogsole","rubber",[dict(type="plate",outline=SO,at=[0,0,.030],normal=[0,0,1],up=[0,1,0],thick=.046,round=.012,smooth=True),dict(type="box",at=[.2,.030,.0],size=[.6,.07,.032],round=.012,op="cut",melt=.006)],mirror=M,fine=.8)
js=dict(scale=2.,ambient=.8,pictures=1.,light='flat',glow=.5,materials={"skin":dict(like="skin",colour="#EFA070",soft=.03),"white":dict(like="cotton",colour="#EDE1DA",size=.22,relief=.14),"red":dict(like="cotton",colour="#C8191C",size=.22,relief=.16,sheen=.05),"hair":dict(like="hair",colour="#2C201C",rough=.6),"eye":dict(like="gloss",colour="#F4EEE8"),"tooth":dict(like="gloss",colour="#F6EFE6",rough=.25),"tongue":dict(like="skin",colour="#D9525A",soft=.02),
 "check":dict(like="cotton",colour="#DCCBB8"),"rubber":dict(like="rubber",colour="#2B2524")},pieces=P)
json.dump(js,open('work/cartoonchef/figure.json','w'))
