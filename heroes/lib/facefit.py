# fits head and face to <hero>-1.png (front) and <hero>-2.png (profile), in the painting's pixels
import numpy as np,json,os
import ref,people
from eyes import E as EYE,NECK,BEARD
from bodyfit import smooth,wsum,follow,ARM,Graph,MEN,joints
AN=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'anchors.json')))
class TPS:
    def __init__(s,a,b,lam=0.):
        s.a=np.asarray(a,float);b=np.asarray(b,float);n=len(a);K=s.k(s.a);P=np.c_[np.ones(n),s.a];L=np.zeros((n+3,n+3));L[:n,:n]=K+lam*np.eye(n);L[:n,n:]=P;L[n:,:n]=P.T;s.w=np.linalg.lstsq(L,np.r_[b,np.zeros((3,b.shape[1]))],rcond=None)[0]
    def k(s,p): r2=((p[:,None]-s.a[None])**2).sum(-1);return .5*r2*np.log(r2+1e-9)
    def __call__(s,p): p=np.asarray(p,float);return np.concatenate([s.k(q)@s.w[:-3]+np.c_[np.ones(len(q)),q]@s.w[-3:] for q in np.array_split(p,len(p)//40000+1)])
class Cam:
    """perspective camera level with the eyes, 2.1 m in front of the face plane"""
    D=2.1
    def __init__(s,cx,cy,mpp,ez,yf): s.cx,s.cy,s.f,s.ez,s.yf=cx,cy,s.D/mpp,ez,yf
    def to(s,p): p=np.asarray(p,float);d=s.D+p[...,1]-s.yf;return np.stack([s.cx+s.f*p[...,0]/d,s.cy-s.f*(p[...,2]-s.ez)/d],-1)
    def back(s,q,y): q=np.asarray(q,float);y=np.broadcast_to(np.asarray(y,float),q.shape[:-1]);d=s.D+y-s.yf;return np.stack([(q[...,0]-s.cx)/s.f*d,y,s.ez-(q[...,1]-s.cy)/s.f*d],-1)
LL=[0,5,6,7,8,9,10,11,16]  # lip-line anchors that do not sit on top of the lip outline
def apos(o,k):
    A=AN[k] if not k.startswith('lipline') else [AN[k][i] for i in LL];return np.array([sum(o[i]*w for i,w in zip(a['v'],a['w'])) for a in A])
def targets(h):
    d=ref.lm(h,1)['faces'][0];e=EYE[h];bd=BEARD.get(h,0);T={}
    if 'ref' in d: pass
    def lid(c,n): c=np.array(c);x0,x1=c[0,0],c[-1,0];x=x0+(x1-x0)*np.linspace(0,1,n);return np.stack([x,np.interp(x,c[:,0],c[:,1])],1)
    off=2.
    for s,a,b in(('l','lu','ll'),('r','ru','rl')): T[s+'up']=lid(e[a],11)-[0,off];T[s+'lo']=lid(e[b],11)+[0,off]
    T.update({k:np.array(d[k]) for k in('nose','olips','mid','lbrow','rbrow')})
    ol=np.array(d['olips']);il=np.array(d['ilips']);
    # lip line: this mouth's own corners and inner lips, at the anchors' places along the mouth
    c0,c1=ol[13],ol[7];up=(il[:3]+il[[5,4,3]])/2;kn=np.array([c0,*up[np.argsort(up[:,0])],c1]);mx=np.array(AN['mouth_x']);A0=np.array(AN['olips_px']);u=np.clip((mx-A0[13,0])/(A0[7,0]-A0[13,0]),0,1)[LL];x=c0[0]+(c1[0]-c0[0])*u;q=np.polyfit(kn[:,0]-c0[0],kn[:,1],4 if len(kn)>4 else 2);y=np.interp(x,kn[:,0],kn[:,1])*.5+np.polyval(q,x-c0[0])*.5
    T['lipline_u']=np.stack([x,y-.3],1);T['lipline_l']=np.stack([x,y+.3],1)
    c=np.array(d['contour']);cc=np.array([(e['li'][0]+e['ri'][0])/2,np.array(d['nose'])[:,1].max()+20]);v=cc-c;v/=np.linalg.norm(v,axis=1)[:,None];pd=np.hypot(e['ri'][0]-e['li'][0],e['ri'][1]-e['li'][1])
    lowr=smooth(cc[1]-60,cc[1]+60,c[:,1])[:,None];T['contour']=c+v*(9*pd/268+bd*lowr);T['_pd']=pd;T['_mid']=cc[0];T['_eye']=(e['li'][1]+e['ri'][1])/2;T['_chin']=c[:,1].max()-bd;return T
W=dict(nose=.9,olips=1.,mid=0,lbrow=.55,rbrow=.55,contour=.8)
KEYS=('nose','olips','lbrow','rbrow','contour','lup','llo','rup','rlo','lipline_u','lipline_l')
def profile(h,T):
    """front edge of the painted side view, as metres-free px relative to the pupils: (y rows, x)"""
    I=ref.sheet(h,2);d=ref.lm(h,2)['faces'];d=sorted(d,key=lambda f:np.mean([p[0] for p in f['nose']]));f0=d[0];p0=np.array(f0['lpup'][0]);p1=np.array(f0['rpup'][0]);pd=np.hypot(*(p1-p0));x0=int(np.mean([p[0] for p in d[1]['nose']])+np.mean([p[0] for p in d[2]['nose']]))//2
    M=ref.mask(I);c0=np.array(f0['contour'])[:,1].max();ey=(p0[1]+p1[1])/2;rows=np.arange(int(ey-1.0*pd),int(c0+.2*pd));x=np.array([np.where(M[y])[0].max() if M[y].any() else np.nan for y in rows]);
    g=d[2];es=(g['lpup'][0][1]+g['rpup'][0][1])/2;ks=[max(p[1] for p in g['nose']),np.mean([p[1] for p in g['olips']])]
    kf=[T['nose'][:,1].max(),T['olips'][:,1].mean()];e1=T['_eye'];a=(np.array(ks)-es)/pd;b=(np.array(kf)-e1)/T['_pd'];kc=b[1]/a[1]
    # the painted chin tip itself: lowest point where the outline still faces forward
    top=(np.nanmin((rows-es)/pd));yr=np.interp((rows-es)/pd,[top,0,a[0],a[1],a[1]+2],[top*kc,0,b[0],b[1],b[1]+2*kc]);return yr,x/pd*kc,(T['_chin']+BEARD.get(h,0)-e1)/T['_pd'],I,M,pd,ey
def mid_edge(o,bf,zz):
    """the front edge of the model itself, level by level (the foremost point near a level lies too far forward on a slope)"""
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    t=BVHTree.FromPolygons([tuple(x) for x in o],bf);y=[]
    for z in zz: r=[t.ray_cast(Vector((x,-2.,z)),Vector((0,1,0)))[0] for x in(-.0012,.0012)];r=[q.y for q in r if q];y.append(np.mean(r) if r else np.nan)
    return np.array(y)
def fit(o,f,h,I,log=True):
    n=len(o);bodyv=np.zeros(n,bool);bodyv[sorted({i for g,a,_ in f if g=='body' for i in a})]=1;G=Graph(f,n);T=targets(h);B=ref.body(h);s=I['s'];ez=I['ez'];o=o.copy()
    eyes={q:sorted({i for g,a,_ in f if g==k for i in a}) for q,k in((1,'helper-l-eye'),(-1,'helper-r-eye'))}
    # size of the head from the body sheet: eye spacing and eye-to-chin together
    r1=float(B['pd'])/T['_pd'];r2=(float(B['chin_y'])-float(B['eye_y']))/(T['_chin']+BEARD.get(h,0)-T['_eye']);mpp=s*(.4*r1+.6*r2);pdm=T['_pd']*mpp
    e1=np.array([o[eyes[q]].mean(0) for q in(1,-1)]);pd0=abs(e1[0,0]-e1[1,0]);chin0=apos(o,'mid');kz=(T['_chin']-T['_eye'])*mpp/(ez-apos(o,'contour')[:,2].min());kx=pdm/pd0;k=(kx*kz)**.5
    J=joints(o,f);zn=J['neck_01'][2];zh=J['head'][2];zc=apos(o,'contour')[:,2].min();fr=1-smooth(J['head'][1]-.06,J['head'][1]-.01,o[:,1]);hw=np.maximum(smooth(zn-.01,zh+.02,o[:,2]),smooth(zc-.035,zc-.005,o[:,2])*fr)*(wsum(n,ARM)<.2)
    if h not in MEN:
        # women start from the approved head, laid over this one eye to eye
        V=np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)),'ysolde_v3.npz'))['o'];ev=np.array([V[eyes[q]].mean(0) for q in(1,-1)]);kv=pd0/abs(ev[0,0]-ev[1,0]);V=(V-ev.mean(0))*kv+e1.mean(0);o=o+(V-o)*hw[:,None];e1=np.array([o[eyes[q]].mean(0) for q in(1,-1)]);kz=(T['_chin']-T['_eye'])*mpp/(e1[:,2].mean()-apos(o,'contour')[:,2].min());k=(kx*kz)**.5
    if log: print('HEAD',h,'scale by eyes',round(kx,3),'by chin',round(kz,3),'mm/px',round(mpp*1000,4),'eye spacing mm',round(pdm*1000,1))
    piv=np.array([0,J['head'][1],ez]);o=o+((o-piv)*k+piv-o)*hw[:,None]
    # head forward or back, as in the painted side view
    y=int(float(B['eye_y'])+ (I['sy']-I['gy']));right=h in MEN;SM=B['side_m'];ys=np.arange(y-int(.35*pdm/s),y);xs=[(np.where(SM[q])[0].max()+1 if right else np.where(SM[q])[0].min()) for q in ys];ya=np.array([(x-I['c'])*I['sgn']*s for x in xs]);zq=(I['sy']-ys)*s
    fm=lambda o,zz,wd=.006:np.array([o[bodyv&(np.abs(o[:,0])<wd)&(np.abs(o[:,2]-z)<.007)][:,1].min() if (bodyv&(np.abs(o[:,0])<wd)&(np.abs(o[:,2]-z)<.007)).any() else np.nan for z in zz])
    sh=float(np.nanmedian(ya-fm(o,zq)));sh=np.clip(sh,-.06,.06);nb=smooth(zn-.04,zh+.03,o[:,2])*(wsum(n,ARM)<.2);o[:,1]+=sh*nb;print('HEAD shift mm',round(sh*1000),end=' ') if log else 0
    ey=o[eyes[1]+eyes[-1]];yf=ey[:,1].min();C=Cam(T['_mid'],T['_eye'],mpp,ez,yf)
    if h=='ysolde': return ysolde_head(o,f,eyes,C,T,bodyv,n,J,yf,mpp,ez)
    key=[q for q in KEYS];TT=np.concatenate([T[q] for q in key]);wt=np.concatenate([np.full(len(T[q]),W.get(q,1.)) for q in key]);tag=np.concatenate([[q]*len(T[q]) for q in key]);hh=T['_pd']
    fix=np.array([(T['_mid']+a*hh,T['_eye']+b*hh) for a,b in((-1.5,-1.3),(-.8,-1.55),(0,-1.6),(.8,-1.55),(1.5,-1.3),(-1.55,3.2),(0,3.3),(1.55,3.2),(-1.7,2.2),(1.7,2.2),(-1.6,-.4),(1.6,-.4))])
    pr=profile(h,T);bd=BEARD.get(h,0)*mpp
    bf=[a for g,a,_ in f if g=='body']
    for it in range(7):
        A=C.to(np.concatenate([apos(o,q) for q in key]));e=np.linalg.norm(A-TT,axis=1)
        if log and it in(0,2,6): print('FACE',h,it,{g:(round(float(e[[g in t for t in tag]].mean()),1),round(float(e[[t.startswith(g) or g in t for t in tag]].max()),1)) for g in('up','lo','lip','nose','brow','contour')},'px')
        if it==6:
            if log: w_=np.argsort(-e)[:6];print('WORST',h,[(str(tag[i]),int(i-np.where(tag==tag[i])[0][0]),round(float(e[i]),1)) for i in w_])
            break
        d=(TT-A)*wt[:,None]*.95;w=TPS(np.r_[A,fix]/100,np.r_[A+d,fix]/100,.012);q=C.to(o);m=np.where(bodyv&(o[:,2]>zn-.02)&(hw>.3)&(o[:,1]<J['head'][1]+.10))[0];dl=w(q[m]/100)*100-q[m]
        kk=(1-smooth(J['head'][1]-.03,J['head'][1]+.07,o[m,1]))*smooth(T['_eye']-1.7*hh,T['_eye']-1.1*hh,q[m,1])*(1-smooth(T['_chin']+.15*hh,T['_chin']+.7*hh,q[m,1]));o[m]=C.back(q[m]+dl*kk[:,None],o[m,1])
        for v in eyes.values(): c=o[v].mean(0);cq=C.to(c);nc=C.back(cq+(w(cq[None]/100)*100-cq)[0],c[1]);o[v]+=nc-c
        # profile
        yy,xx,ch,*_=pr;rz=ez-yy*pdm;zz=np.linspace(ez+.85*pdm,ez-(ch-.12)*pdm+bd,34);cur=mid_edge(o,bf,zz);want=-np.interp(-zz,-rz,xx)*pdm;lipz=C.back(T['olips'],yf)[:,2]
        below=smooth(0,-.012,zz-lipz.min());must=np.exp(-((zz-(lipz.max()+.006))/.006)**2);want=want+bd*below+bd*.35*must
        nas=(zz<ez+.25*pdm)&(zz>ez-.05*pdm);c0=np.nanmedian((want-cur)[nas]);dy=want-c0-cur;dy=np.where(np.isnan(dy),0,np.clip(dy,-.02,.02));dy=np.convolve(np.pad(dy,1,'edge'),[.25,.5,.25],'valid')
        if log and it in(0,5): print('PROFILE',h,it,'mean mm',round(float(np.abs(dy).mean()*1000),2),'max',round(float(np.abs(dy).max()*1000),1))
        zt,zb=zz[0],zz[-1];D=np.interp(o[:,2],np.r_[zb-.02,zz[::-1],zt+.04],np.r_[0,dy[::-1],0]);nt=C.back(np.array([[T['_mid'],np.array(T['nose'])[:,1].max()]]),yf)[0,2];ztip=zz[np.argmin(np.where((zz<ez-.2*pdm)&(zz>nt-.004),want,9))]
        sg=np.interp(o[:,2],[zb,lipz.min(),lipz.max(),nt,ztip,ez-.1*pdm,ez+.3*pdm,zt],[.026,.030,.028,.016,.0085,.0075,.020,.045])*pdm/.0625
        # nose tip to its painted height first, then depth; both spread over the skin so nothing pinches
        ctr=np.where(bodyv&(np.abs(o[:,0])<.004)&(o[:,2]<ez-.25*pdm)&(o[:,2]>nt-.006)&(o[:,1]<yf+.02))[0];mv=np.zeros((n,3))
        if len(ctr):
            tip=o[ctr[o[ctr,1].argmin()]];dz=np.clip(ztip-tip[2],-.006,.006)*(1 if it<3 else .25);rr=np.linalg.norm((o-tip)/[.012,.016,.009],axis=1);mv[:,2]=dz*.7*np.exp(-.5*rr**2)
        mv[:,1]=D*.8*np.exp(-.5*(o[:,0]/sg)**2)*(1-smooth(yf+.03,yf+.075,o[:,1]));mv[~bodyv]=0
        for _ in range(3): mv=np.where(bodyv[:,None],.4*mv+.6*G.avg(mv),0)
        o+=mv
    # iron out ripples left by the row-by-row corrections, keeping features (volume-preserving smoothing)
    fz=bodyv&(o[:,1]<yf+.06)&(o[:,2]>ez-(T['_chin']-T['_eye'])*mpp-.02)&(o[:,2]<ez+1.2*pdm);feat=np.concatenate([apos(o,q) for q in KEYS]);kd=np.full(n,9.)
    for i in np.where(fz)[0]: kd[i]=np.sqrt(((feat-o[i])**2).sum(1).min())
    sw=(fz*smooth(.002,.012,kd))[:,None]
    for _ in range(6): o+=sw*.55*(G.avg(o)-o)*fz[:,None];o-=sw*.57*(G.avg(o)-o)*fz[:,None]
    # neck as wide as painted: true neck only (behind the chin), narrowest level under the jaw
    zj=C.back(np.array([[T['_mid'],T['_chin']]]),yf)[0,2];half=NECK[h]*mpp*(C.D+.09)/C.D;nm=bodyv&(wsum(n,ARM)<.02)&(o[:,1]>yf+.055);lv=[]
    for zq in np.linspace(zj-.065,zj-.005,13):
        m=nm&(np.abs(o[:,2]-zq)<.006)
        if m.sum()>6: lv.append((np.abs(o[m,0]).max(),zq))
    cur,zm=min(lv);kn=np.clip(half/cur,.8,1.3);wn=np.exp(-((o[:,2]-zm)/.045)**2)*smooth(yf+.03,yf+.075,o[:,1])*(wsum(n,ARM)<.2)*(o[:,2]<zj+.05);o[bodyv,0]*=(1+(kn-1)*wn)[bodyv]
    if log: print('NECK',h,'half mm',round(cur*1000),'painted',round(half*1000),'used x',round(float(kn),2))
    # eyeballs: round, just behind the lids
    for q,v in eyes.items():
        c=o[v].mean(0);r=np.linalg.norm(o[v]-c,axis=1).max();sd='r' if q>0 else 'l';lid=np.r_[apos(o,sd+'up')[2:9],apos(o,sd+'lo')[2:9]];i=EYE[h]['ri' if q>0 else 'li'];pc=C.back(np.array([[i[0],i[1]]]),yf)[0]
        c1=np.array([pc[0]*.55+lid[:,0].mean()*.45,0,pc[2]*.5+lid[:,2].mean()*.5]);R=.0122*pdm/.0625*1.03;ys=lid[:,1]+np.sqrt(np.maximum(R**2-(lid[:,0]-c1[0])**2-(lid[:,2]-c1[2])**2,0));c1[1]=np.percentile(ys,55)+.0004;o[v]=c1+(o[v]-c)/r*R
        if h in people.P: # the skin round the eye lies on the ball, never inside it
            from dress import pip
            L_=EYE[h]['ru' if q>0 else 'lu']+EYE[h]['rl' if q>0 else 'll'][::-1];w_=o-c1;d_=np.linalg.norm(w_,axis=1);k_=np.where(bodyv&(d_<R+.0009)&(w_[:,1]<-.15*R))[0];px_=C.to(o[k_]);k_=k_[~pip(L_,px_[:,0],px_[:,1])];o[k_]=c1+w_[k_]/d_[k_][:,None]*(R+.0009);print('LIDS',h,len(k_))
    return o,C,T
def residual(o,C,T):
    key=list(KEYS);A=C.to(np.concatenate([apos(o,q) for q in key]));return A,np.concatenate([T[q] for q in key])

def ysolde_head(o,f,eyes,C,T,bodyv,n,J,yf,mpp,ez):
    """her approved face is kept as it is; only its camera is worked out again, for the approved painting"""
    e=np.array([o[eyes[q]].mean(0) for q in(1,-1)]);A=AN['lm'];k=np.array(A['nose']+A['olips']);P=np.concatenate([apos(o,'nose'),apos(o,'olips')]);
    # least squares for centre, focal length and eye row, distance fixed
    d=C.D+P[:,1]-yf;M=np.zeros((2*len(P),4));b=np.zeros(2*len(P));M[0::2,0]=P[:,0]/d;M[0::2,1]=1;b[0::2]=k[:,0];M[1::2,0]=-(P[:,2]-ez)/d;M[1::2,2]=1;b[1::2]=k[:,1];q=np.linalg.lstsq(M[:,:3],b,rcond=None)[0];C2=Cam(q[1],q[2],C.D/q[0],ez,yf);r=C2.to(P)-k;print('YSOLDE camera, landmark error px',round(float(np.abs(r).mean()),2),'max',round(float(np.abs(r).max()),1));return o,C2,T
