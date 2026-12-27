# skin, eyes and painted detail for any hero: paintings projected through the fitted cameras
import bpy,numpy as np,os,json,ref
from ref import blur as _b
from eyes import E as EYE
from bodyfit import smooth,wsum,ARM,HAND,fillmesh,MEN
import people
import importlib.util
R=ref.ROOT+'/'
def fblur(a,s):
    """fast gaussian (FFT) for big radii"""
    a=np.asarray(a,np.float32);r=int(3*s)+1;k=np.exp(-.5*(np.arange(-r,r+1)/s)**2);k/=k.sum()
    for ax in(0,1):
        pad=[(0,0)]*a.ndim;pad[ax]=(r,r);b=np.pad(a,pad,mode='edge');L=b.shape[ax];sh=[1]*a.ndim;sh[ax]=-1;kk=np.zeros(L);kk[:r+1]=k[r:];kk[-r:]=k[:r]
        c=np.fft.irfft(np.fft.rfft(b,axis=ax)*np.fft.rfft(kk).reshape(sh),n=L,axis=ax);a=np.take(c,range(r,L-r),axis=ax).astype(np.float32)
    return a
def sample(a,x,y):
    h,w=a.shape[:2];x=np.clip(x,0,w-1.001);y=np.clip(y,0,h-1.001);i=x.astype(int);j=y.astype(int);u=(x-i)[...,None];v=(y-j)[...,None]
    if a.ndim==2: a=a[...,None]
    return (a[j,i]*(1-u)+a[j,i+1]*u)*(1-v)+(a[j+1,i]*(1-u)+a[j+1,i+1]*u)*v
def save(a,p,fl=False):
    h,w=a.shape[:2];o=np.ones((h,w,4),np.float32);o[...,:3]=a if a.ndim==3 else a[...,None];i=bpy.data.images.new(os.path.basename(p),w,h,float_buffer=fl);i.pixels.foreach_set(o[::-1].ravel());i.filepath_raw=p;i.file_format='OPEN_EXR' if fl else 'PNG';i.save();bpy.data.images.remove(i);return p
def noise(p,f,seed):
    r=np.random.RandomState(seed);o=0
    for k in range(5): d=r.normal(size=3);d*=f/np.linalg.norm(d);o=o+np.sin(p@d+r.rand()*6.28+1.7*np.sin(p@(r.normal(size=3)*f*.35)))
    return o/5
def raster(o,vt,f,N,groups=('body',)):
    """rest position and normal of the surface at every texel"""
    q=[(a,b) for g,a,b in f if g in groups];tv=[];tu=[]
    for a,b in q:
        tv.append((a[0],a[1],a[2]));tu.append((b[0],b[1],b[2]))
        if len(a)>3: tv.append((a[0],a[2],a[3]));tu.append((b[0],b[2],b[3]))
    V=np.array(tv);U=vt[np.array(tu)]*N;fn=np.cross(o[V[:,1]]-o[V[:,0]],o[V[:,2]]-o[V[:,0]]);no=np.zeros_like(o)
    for k in range(3): np.add.at(no,V[:,k],fn)
    no/=np.linalg.norm(no,axis=1)[:,None]+1e-12;P=np.full((N,N,3),np.nan,np.float32);Q=np.zeros((N,N,3),np.float32);I=np.zeros((N,N),np.int32)
    lo=np.floor(U.min(1)-1).astype(int);hi=np.ceil(U.max(1)+1).astype(int);sz=np.maximum((hi-lo).max(1),1)
    for s in np.unique(sz):
        t_=np.where(sz==s)[0];gx,gy=np.meshgrid(np.arange(s+1),np.arange(s+1));gx=gx.ravel();gy=gy.ravel()
        for c in np.array_split(t_,len(t_)*len(gx)//4000000+1):
            X=lo[c,0][:,None]+gx;Y=lo[c,1][:,None]+gy;a,b,d=U[c,0],U[c,1],U[c,2];den=((b[:,1]-d[:,1])*(a[:,0]-d[:,0])+(d[:,0]-b[:,0])*(a[:,1]-d[:,1]))[:,None];den=np.where(np.abs(den)<1e-9,1e-9,den);x=X+.5-d[:,0][:,None];y=Y+.5-d[:,1][:,None]
            w0=((b[:,1]-d[:,1])[:,None]*x+(d[:,0]-b[:,0])[:,None]*y)/den;w1=((d[:,1]-a[:,1])[:,None]*x+(a[:,0]-d[:,0])[:,None]*y)/den;w2=1-w0-w1;e=-.35/max(1,s/4);ok=(w0>=e)&(w1>=e)&(w2>=e)&(X>=0)&(Y>=0)&(X<N)&(Y<N);t,_=np.where(ok);t=c[t];W=np.stack([w0[ok],w1[ok],w2[ok]],1)[...,None];P[Y[ok],X[ok]]=(o[V[t]]*W).sum(1);Q[Y[ok],X[ok]]=(no[V[t]]*W).sum(1);I[Y[ok],X[ok]]=V[t,0]
    return P,Q,I
def skinlike(I):
    r,g,b=I[...,0],I[...,1],I[...,2];return (r-b>.17)&(r>.40)&(g/np.maximum(r,.01)>.50)&(g/np.maximum(r,.01)<.86)
def fillin(C,M):
    """unknown areas take the colour of the known skin around them"""
    out=C*M[...,None];w=M.astype(np.float32);mean=(C*M[...,None]).sum((0,1))/M.sum();r=np.tile(mean,C.shape[:2]+(1,)).astype(np.float32);
    for s in(60,18,6):
        ww=fblur(w,s)[...,None];cc=fblur(out,s)/np.maximum(ww,1e-3);a=np.clip(ww*4,0,1);r=r*(1-a)+cc*a
    m=np.clip(fblur(w,1.2)*2-1,0,1)[...,None];return r*(1-m)+C*m
def even(C,M,s,k):
    w=M.astype(np.float32);L=C@np.array([.3,.59,.11],np.float32);lo=fblur(L*w,s)/np.maximum(fblur(w,s),.02);mean=(L*w).sum()/w.sum();g=np.clip(mean/np.maximum(lo,.05),.6,1.7)**k;return np.clip(C*g[...,None],0,1),L,lo
def bodyviews(h,o,f,I):
    B=ref.body(h);n=len(o);arm=wsum(n,ARM);T=np.array([a[:3] for g,a,_ in f if g=='body' and max(arm[a])>.45]+[[a[0],a[2],a[3]] for g,a,_ in f if g=='body' and len(a)>3 and max(arm[a])>.45]);V={}
    bx=B['back_m'][600:].any(0);bx=np.where(bx)[0].mean();V_=(('front',I['mx'],1,I['gy']),('back',bx,-1,I['gy']))
    for v,cx,sg,gy in V_:
        im=B[v];m=B[v+'_m'];p=np.stack([cx+sg*o[:,0]/I['s'],gy-o[:,2]/I['s']],1);am=fillmesh(p,T,*m.shape);sk=skinlike(im)
        if people.like(h)=='ashka': am&=im.max(2)>.42
        z=(gy-np.arange(im.shape[0]))*I['s'];rows=np.ones_like(m)
        if h in MEN: rows[(z>.28*I['H'])&(z<.62*I['H'])]=0
        rows[z>I['ez']-.07]=0
        M=(sk&rows.astype(bool)|am)&m
        if h in people.P and h not in MEN: # braids beside the waist have nearly the colour of skin: there, only trust paint well inside the body
            tr=np.array([t for g,a,_ in f if g=='body' and max(arm[a])<=.45 for t in([a[0],a[1],a[2]],[a[0],a[2],a[-1]])]);tm=fblur(fillmesh(p,tr,*m.shape).astype(np.float32),5.)>.93;ws=((z>.55*I['H'])&(z<.72*I['H']))[:,None];M&=~ws|tm|am
        M=fblur(M.astype(np.float32),2.2)>.86;C,L,lo=even(im,M,34,.55);C=fillin(C,M);D=np.where(M,L-lo,0);V[v]=(C,fblur(D,1.0)*np.clip(fblur(M.astype(np.float32),5)*2-1,0,1),cx,sg,gy)
    return V
ck_=lambda yy,ey,hh,rr,sk:(yy>ey+.35*hh)&(yy<ey+.60*hh)&(rr>.35*hh)&(rr<.70*hh)&sk
def bake(h,o,vt,f,C,I,N=4096,tag='',rel=None):
    P,Nn,V0=raster(o,vt,f,N);ok=~np.isnan(P[...,0]);p=P[ok].astype(np.float64);n=Nn[ok].astype(np.float64);n/=np.linalg.norm(n,axis=1)[:,None]+1e-9;vi=V0[ok];V=bodyviews(h,o,f,I);s=I['s'];ny=n[:,1]
    cf,df=[],[]
    for v in('front','back'):
        c,d,cx,sg,gy=V[v];x=cx+sg*p[:,0]/s;y=gy-p[:,2]/s;cf.append(sample(c,x,y));df.append(sample(d,x,y)[:,0])
    w=smooth(-.35,.35,-ny)[:,None];c=cf[0]*w+cf[1]*(1-w);dt=(df[0]*w[:,0]+df[1]*(1-w[:,0]))
    # hands and feet: too few painted pixels for clean fingers, so keep only the soft colour there
    # face
    F=ref.load(R+'refs/ysolde_v3/face.png') if h=='ysolde' else ref.sheet(h,1)
    if h=='ysolde': k=1100/860;F=sample(F,*np.meshgrid(82+np.arange(1100)/k,40+np.arange(1100)/k))
    q=C.to(p);hh=abs(EYE[h]['ri'][0]-EYE[h]['li'][0]);ey=(EYE[h]['ri'][1]+EYE[h]['li'][1])/2
    if h=='ysolde': ey=C.cy
    j=ref.lm(h,1)['faces'][0] if h!='ysolde' else json.load(open(R+'lib/anchors.json'))['lm'];ct=np.array(j['contour']);hh=267. if h=='ysolde' else hh;ct=ct[np.argsort(ct[:,1])];mid=C.cx;chin=ct[:,1].max()
    top=ey-1.0*hh;yy,xx=np.mgrid[0:F.shape[0],0:F.shape[1]].astype(np.float32);sk=skinlike(F)&(F.max(2)>.45)
    # clear skin of the face: inside the jaw and hairline
    rr=np.abs(xx-mid);cy=np.linspace(ey-1.4*hh,chin+1.0*hh,60);wd=[]
    for y0 in cy:
        a=ct[(ct[:,0]>mid)&(np.abs(ct[:,1]-y0)<.16*hh)];wd.append(np.abs(a[:,0]-mid).mean() if len(a) else np.nan)
    wd=np.array(wd);gd=~np.isnan(wd);wd=np.interp(cy,cy[gd],wd[gd]);lim=np.interp(yy[:,0],cy,wd)[:,None]
    fm=((rr<lim*.97)&(yy>top-.35*hh)&(yy<chin-.02*hh)).astype(np.float32);lum=F.mean(2);wt=fm*(sk|(yy>ey-.25*hh))*(yy>ey-(1.25 if people.like(h)=='ansel' else .70)*hh);Fe=F+.45*(F-fblur(F,1.5));Fe,_,_=even(np.clip(Fe,0,1),wt>.5,42*hh/300,.40)
    from eyes import NECK
    # the neck of the same painting carries on below the jaw, so there is no seam there
    nk=210*1.02 if h=='ysolde' else NECK[h];yb=F.shape[0]-.10*hh;nm_=((rr<nk*.93)&(yy>=chin-.25*hh)&(yy<yb)).astype(np.float32)
    if h=='ysolde': nm_*=(yy<chin+.55*hh)
    ln_=Fe@np.array([.3,.59,.11],np.float32);nw=nm_*sk;Fn,_,_=even(Fe,nw>.5,.5*hh,.6);kn_=np.clip(np.median(Fe[ck_(yy,ey,hh,rr,sk)],0)/np.maximum(np.median(Fn[nw>.5],0),.05),.8,1.35);Fn=np.clip(Fn*kn_,0,1);jy=np.interp(xx[0],ct[np.argsort(ct[:,0])][:,0],ct[np.argsort(ct[:,0])][:,1])[None];tn=np.clip((yy-jy+.02*hh)/(.05*hh),0,1)[...,None]*(nm_>0)[...,None];Fe=Fe*(1-tn)+Fn*tn
    bot=np.interp(yy[:,0],[yb-.45*hh,yb],[1,0])[:,None] if h!='ysolde' else np.interp(yy[:,0],[chin+.15*hh,chin+.5*hh],[1,0])[:,None];fm=np.maximum(fm,nm_*bot)
    if people.like(h)=='ansel': # a bare head: keep the studio background off the skin, and fade out well before the scalp
        bg=np.median(np.concatenate([F[:40,:40].reshape(-1,3),F[:40,-40:].reshape(-1,3)]),0);fg=fblur((np.abs(F-bg).max(2)>.10).astype(np.float32),.03*hh)>.97;fm=fm*fg*smooth(ey-1.30*hh,ey-.80*hh,yy)
    s1=sample(Fe,q[:,0],q[:,1]);a=sample(fblur(fm,.045*hh),q[:,0],q[:,1])[:,0]*smooth(.10,.45,-ny)*smooth(ey-1.75*hh,ey-1.45*hh,q[:,1]);a=np.clip(a*1.15,0,1)*(p[:,2]>I['ez']-.30)*(p[:,1]<C.yf+.17)
    # the two paintings meet on the neck: bring the body to the face's own skin tone
    ck=(yy>ey+.35*hh)&(yy<ey+.60*hh)&(rr>.35*hh)&(rr<.70*hh)&sk;tone_f=np.median(Fe[ck],0);cm=(p[:,2]>.70*I['H'])&(p[:,2]<.80*I['H'])&(ny<-.4)&(np.abs(p[:,0])<.10);tone_b=np.median(c[cm],0);rt=np.clip(tone_f/tone_b,.75,1.3);lr=float(rt@np.array([.3,.59,.11]));c=c*(lr**.8)*(rt/lr)**.25
    head=smooth(I['ez']-.20,I['ez']-.15,p[:,2]);Ff=fillin(Fe,(fm>.85)&(yy>ey-.62*hh)&((yy>chin-.05*hh)|(rr<lim*.93)));flat=sample(fblur(Ff,.05*hh),q[:,0],q[:,1])*.97;wb_=smooth(C.yf+.08,C.yf+.13,p[:,1])[:,None];wb_=np.maximum(wb_,smooth(I['ez']-.01,I['ez']+.02,p[:,2])[:,None]) if people.like(h)=='ansel' else wb_;flat=flat*(1-wb_)+tone_f*.95*wb_;c=c*(1-head[:,None])+flat*head[:,None]
    c*=(1+.014*noise(p,70,1)+.012*noise(p,240,2))[:,None];red=np.clip(.5+.5*noise(p,26,3),0,1)[:,None];c*=1+red*np.array([.018,-.014,-.016])
    ear=(np.abs(p[:,0])>.060)&(p[:,2]>I['ez']-.05)&(p[:,2]<I['ez']+.03);c[ear]*=np.array([1.02,.92,.90]) if people.like(h)!='ansel' else 1.
    c=c*(1-a[:,None])+s1*a[:,None]
    # one skin: neck, chest and limbs take the hue of the cheeks (lightness kept a touch under it)
    rg=lambda k:np.median(c[k],0);lwt=np.array([.3,.59,.11]);nk=(np.abs(p[:,0])<.045)&(ny<-.3)&(np.abs(p[:,2]-(I['ez']-.16))<.02);chs=(p[:,2]>.70*I['H'])&(p[:,2]<.80*I['H'])&(ny<-.4)&(np.abs(p[:,0])<.10)
    def fix(k,aim): m_=rg(k);r_=tone_f/m_;l_=float((m_*r_)@lwt)/float(m_@lwt);hu=r_/l_;return hu**.9*(aim*float(tone_f@lwt)/float(m_@lwt))
    fn_,fc_=fix(nk,1.0),fix(chs,1.0);wn=(smooth(I['ez']-.125,I['ez']-.150,p[:,2]))[:,None];wc=smooth(I['ez']-.17,I['ez']-.215,p[:,2])[:,None];c=c*(1-wn+wn*(fn_*(1-wc)+fc_*wc));print('SKIN',h,np.round(fn_,2),np.round(fc_,2))
    np.savez(f'{R}out/{h}_facemask.npz',tone=tone_f)
    if rel is not None:
        g=sample(rel['rel'],q[:,0],q[:,1]);kf=(smooth(-.1,.35,-ny)*smooth(I['ez']-.22,I['ez']-.15,p[:,2]))[:,None]
        if people.like(h)=='ansel': kf=kf*sample(fblur((fg&(yy>ey-1.0*hh)).astype(np.float32),.10*hh),q[:,0],q[:,1])**2
        far=rel['tone'][None]*np.ones((len(p),1))
        if people.like(h)=='ansel': # bare scalp and temples take the forehead's own correction, not the body's
            b_=(a>.9)&(p[:,2]>I['ez']+.02)&(p[:,2]<I['ez']+.055);tg=np.median(g[b_],0);hw=smooth(I['ez']-.12,I['ez']-.05,p[:,2])[:,None];far=far*(1-hw)+tg*hw;print('SCALP',tg,rel['tone'],int(b_.sum()))
        c=c*(g*kf+far*(1-kf))
    # relief: painted grooves, pores, fine creases
    fd=sample((F.mean(2)-fblur(F.mean(2),.02*hh)),q[:,0],q[:,1])[:,0]*a;pore=noise(p,1900,5)*.5+noise(p,3300,6)*.5
    H_=.5+np.clip(dt*(1-a)*(1-head)*(1.0 if h in MEN else .35),-.3,.25)*1.0+np.clip(fd,-.2,.2)*.10+pore*.008
    out=np.zeros((N,N,3),np.float32);out[:]=tone_f;mx=c.max(1,keepdims=True);out[ok]=np.clip(c*np.where(mx>.88,(.88+.08*np.tanh((mx-.88)/.25))/np.maximum(mx,1e-3),1),0,1);hm=np.full((N,N),.5,np.float32);hm[ok]=H_
    okf=ok.reshape(N,N).astype(np.float32);wp=fblur(okf,3.)[...,None];pad=(~ok.reshape(N,N))&(wp[...,0]>.004);out[pad]=(fblur(out*okf[...,None],3.)/np.maximum(wp,1e-4))[pad];hm[pad]=(fblur((hm*okf)[...,None] if fblur(okf[...,None],1.).ndim==3 else hm*okf,3.).reshape(N,N)/np.maximum(wp[...,0],1e-4))[pad]
    save(out[::-1],f'{R}out/{h}_skin{tag}.png');save(hm[::-1],f'{R}out/{h}_height{tag}.exr',True);return f'{R}out/{h}_skin{tag}.png',f'{R}out/{h}_height{tag}.exr'
def eyetex(h,C,gain=1.):
    """iris, white and lash shadow from the painting; what the lids hide is completed"""
    if h=='ysolde': F=ref.load(R+'refs/ysolde_v3/face.png');k=1100/860;F=sample(F,*np.meshgrid(82+np.arange(1100)/k,40+np.arange(1100)/k));Z=json.load(open(R+'refs/ysolde_v3/eyes.json'))
    else: F=ref.sheet(h,1);Z=EYE[h]
    x0=min(p[0] for p in Z['lu'])-40;x1=max(p[0] for p in Z['ru'])+40;y0=min(p[1] for p in Z['lu']+Z['ru'])-40;y1=max(p[1] for p in Z['ll']+Z['rl'])+40;k=5;W,H=int((x1-x0)*k),int((y1-y0)*k);yy,xx=np.mgrid[0:H,0:W].astype(np.float32);fx=x0+(xx+.5)/k;fy=y0+(yy+.5)/k;c=sample(F,fx,fy);c=np.clip(c+.55*(c-fblur(c,k*1.6)),0,1);out=np.zeros_like(c);wh=[];
    for s,u,l,i in((-1,'lu','ll','li'),(1,'ru','rl','ri')):
        cx,cy,r=Z[i];U=np.array(Z[u]);B=np.array(Z[l]);sd=(fx>C.cx) if s>0 else (fx<=C.cx);d=np.hypot(fx-cx,fy-cy);t=np.interp(fx,U[:,0],U[:,1],left=9e3,right=9e3);b=np.interp(fx,B[:,0],B[:,1],left=0,right=0);inn=(fy>t+4)&(fy<b-3)&sd;w_=inn&(d>r+5);ir=inn&(d<r*.85)&(d>r*.55);wc=np.percentile(c[w_],70,axis=0)*np.array([1,.97,.95]) if w_.sum()>50 else np.array([.72,.66,.62]);ic=np.median(c[ir],0)*.8
        a=(1-smooth(r-1.5,r+1,d))[...,None];lim=smooth(r*.80,r,d)[...,None];base=wc*(1-.18*smooth(r,r*2.2,d))[...,None]*(1-a)+ic*(1-.55*lim)*a;pu=(1-smooth(r*.40,r*.46,d))[...,None];base=base*(1-pu)+.02*pu;m=(smooth(-1.,2.5,fy-t)*smooth(-1.,2.0,b-fy))[...,None]*sd[...,None];out=np.where(sd[...,None],base*(1-m)+c*m,out)
    save(np.clip(out*gain,0,1),f'{R}out/{h}_eye.png');return f'{R}out/{h}_eye.png',(x0,y0,x1,y1)
