"""From pictures to a body: cut the animal out, give every picture metres, measure widths, bend the skin until its outline
fits the pictures, and lay the colours of the pictures on it. Views: side (nose left), front, back, top (nose left), and the head large."""
import copy
import numpy as np, subprocess, os, json, math
from shape import A,nrm
def mag(*a,data=None): r=subprocess.run(['magick',*map(str,a)],input=data,capture_output=True);return r.stdout
def read(p,w=None):
    g=mag('identify','-format','%w %h',p).split() if False else subprocess.run(['magick','identify','-format','%w %h',p],capture_output=True,text=True).stdout.split();W,H=int(g[0]),int(g[1])
    if w and w<W: H=round(H*w/W);W=w
    b=mag(p,'-background','white','-alpha','remove','-resize',f'{W}x{H}!','-depth','8','rgb:-');return np.frombuffer(b,np.uint8).reshape(H,W,3).astype(np.float32)/255
def save(p,im,q=92): im=np.clip(im,0,1);h,w,c=im.shape;mag('-size',f'{w}x{h}','-depth','8','rgba:-' if c==4 else 'rgb:-','-quality',q,p,data=(im*255+.5).astype(np.uint8).tobytes())
def blur(M,r):
    """soft blur, three box blurs"""
    M=M.astype(np.float32);r=max(1,int(round(r)))
    for _ in range(3):
        for ax in(0,1):
            P=np.concatenate([np.repeat(M.take([0],ax),r+1,ax),M,np.repeat(M.take([-1],ax),r,ax)],ax).cumsum(ax,dtype=np.float64);n=M.shape[ax];M=((P.take(np.arange(2*r+1,2*r+1+n),ax)-P.take(np.arange(0,n),ax))/(2*r+1)).astype(np.float32)
    return M
def grow(M,r): return blur(M,r)>.02 if r>2 else np.max([np.roll(np.roll(M,i,0),j,1) for i in range(-r,r+1) for j in range(-r,r+1)],0)
def shrink(M,r): return ~grow(~M,r)
def thick(M,r):
    """only what a disc of radius r (pixels) fits into"""
    f=max(1,int(r/7));h,w=M.shape;s=M[f//2::f,f//2::f];k=max(1,int(round(r/f)));B=np.pad(s,k+1);O=[(i,j) for i in range(-k,k+1) for j in range(-k,k+1) if i*i+j*j<=k*k+.5];A_=B.copy()
    for i,j in O: A_&=np.roll(np.roll(B,i,0),j,1)
    C_=np.zeros_like(B)
    for i,j in O: C_|=np.roll(np.roll(A_,i,0),j,1)
    C_=C_[k+1:-k-1,k+1:-k-1];return C_[np.minimum(np.arange(h)//f,C_.shape[0]-1)][:,np.minimum(np.arange(w)//f,C_.shape[1]-1)]&M
def label(M):
    """connected pieces of a mask, by growing the smallest number"""
    h,w=M.shape;L=np.where(M,np.arange(1,h*w+1).reshape(h,w),0)
    while True:
        o=L.copy()
        for ax in(0,1):
            for back in(0,1): # carry the largest number along each run
                X=L if ax else L.T;m=M if ax else M.T;X=X[:,::-1] if back else X;m=m[:,::-1] if back else m;run=np.cumsum(~m,1)+np.arange(m.shape[0])[:,None]*(m.shape[1]+1);Y=np.where(m,np.maximum.accumulate(X+run.astype(np.int64)*(h*w+2),1)-run.astype(np.int64)*(h*w+2),0);Y=Y[:,::-1] if back else Y;L=Y if ax else Y.T
        if (L==o).all(): return L
def cut(im):
    """what is the animal and what is the plain ground behind it (with its soft shadow)"""
    H,W,_=im.shape;y,x=np.mgrid[0:H,0:W];e=max(3,W//80);E=np.zeros((H,W),bool);E[:e]=E[:,:e]=E[:,-e:]=True;E[-e:]=True;xs,ys=x/W-.5,y/H-.5;B=np.stack([np.ones_like(xs),xs,ys,xs*ys,xs**2,ys**2],-1);c0=np.median(im[E],0);ok=E&(np.abs(im-c0).max(-1)<.12);S=np.stack([np.linalg.lstsq(B[ok][::7],im[ok][::7,k],rcond=None)[0] for k in range(3)],1);bg=B@S
    d=im-bg;lum=d.mean(-1);chroma=np.abs(d-lum[...,None]).max(-1);F=(np.abs(d).max(-1)>.055)|(chroma>.028);rows=np.where(shrink(F,2).sum(1)>W*.01)[0];b=rows.max() if len(rows) else H;t=rows.min() if len(rows) else 0
    shade=(chroma<.045)&(lum<0)&(lum>-.36*bg.mean(-1))&(y>b-.20*(b-t));g=np.abs(np.diff(blur(im.mean(-1),1),axis=1,prepend=0));shade&=blur(g,3)<.022
    F&=~shade;F=blur(F,1)>.5;L=label(F);ids,n=np.unique(L[F],return_counts=True);big=ids[n>=.02*n.max()] if len(n) else ids;F=np.isin(L,big)&F;G=label(~F);out=set(np.unique(np.r_[G[0],G[-1],G[:,0],G[:,-1]]));ids,n=np.unique(G[~F],return_counts=True);close=np.abs(d).max(-1)<.05
    for i,k in zip(ids,n):
        if i in out: continue
        m=G==i
        if k<.00025*F.sum()*4 or close[m].mean()<.8: F|=m # small holes and light spots belong to the animal, real gaps do not
    return F
def spread(im,M,keep=None):
    """carry the colours of the animal over its edge, so that no grey ground gets on the skin"""
    r=2;I=shrink(M,2) if M.sum()>400 else M;rb=max(3,int(.006*M.shape[1]));Ib=shrink(M,rb);I=Ib|(I&~grow(Ib,2*rb)) if M.sum()>4000 else I;O=im*I[...,None];W=I.astype(np.float32);out=O.copy();have=I.copy()
    for r in(2,4,9,20,45,100):
        a=blur(W,r);b=np.stack([blur(O[...,k],r) for k in range(3)],-1);n=(~have)&(a>.02);out[n]=(b/np.maximum(a,1e-6)[...,None])[n];have|=n
    out[~have]=im[I].mean(0) if I.any() else .5;return out
def pieces(M):
    c=np.where(M.sum(0)>=2)[0];S=[[c[0],c[0]]]
    for i in c[1:]:
        if i-S[-1][1]<=3: S[-1][1]=i
        else: S.append([i,i])
    return [s for s in S if s[1]-s[0]>.03*M.shape[1]]
def bbox(M): y=np.where(M.sum(1)>=2)[0];x=np.where(M.sum(0)>=2)[0];return x[0],x[-1]+1,y[0],y[-1]+1
def axis(M):
    """the line down the middle of a front or back view: where it mirrors best"""
    x0,x1,y0,y1=bbox(M);S=M[y0:y1:3].astype(np.float32);best=(-1,0);W=M.shape[1]
    for c in np.arange(x0+.3*(x1-x0),x0+.7*(x1-x0),.5):
        k=int(min(c-0,W-1-c));i=np.arange(1,k);l=S[:,np.clip((c-i).round().astype(int),0,W-1)];r=S[:,np.clip((c+i).round().astype(int),0,W-1)];s=(l*r).sum()/max(1,np.maximum(l,r).sum())
        if s>best[0]: best=(s,c)
    return best[1]
class View:
    """a picture with metres: b = left, right, bottom, top"""
    def __init__(s,k,im,M,b): s.k,s.im,s.M,s.b=k,im,M,b;s.h,s.w=M.shape;s.px=(b[1]-b[0])/s.w
    def ij(s,a,c): return (a-s.b[0])/(s.b[1]-s.b[0])*s.w-.5,(s.b[3]-c)/(s.b[3]-s.b[2])*s.h-.5
    def look(s,F,a,c):
        x,y=s.ij(a,c);x=np.clip(x,0,s.w-1.001);y=np.clip(y,0,s.h-1.001);i,j=x.astype(int),y.astype(int);fx,fy=x-i,y-j
        if F.ndim==3: fx,fy=fx[...,None],fy[...,None]
        return (F[j,i]*(1-fx)+F[j,i+1]*fx)*(1-fy)+(F[j+1,i]*(1-fx)+F[j+1,i+1]*fx)*fy
def uv(k,p):
    """where a point in space is in a view"""
    x,y,z=p[:,0],p[:,1],p[:,2];return {'side':(y,z),'front':(x,z),'back':(-x,z),'top':(y,-x),'headside':(y,z),'headfront':(x,z),'armside':(y,z)}[k]
def on(P,v):
    """the same, for a picture where a part is held a little differently"""
    return uv(P.k,P.off(v) if getattr(P,'off',None) else v)
TOWARDS={'side':[1,0,0],'front':[0,-1,0],'back':[0,1,0],'top':[0,0,1],'headside':[1,0,0],'headfront':[0,-1,0],'armside':[1,0,0]}
def match(big,Mb,sm,Ms,scales):
    """find a close-up inside a larger picture: scale and place (in pixels of the larger one)"""
    G=lambda im,M:(im.mean(-1)-im.mean(-1)[M].mean())*M;best=(-9,);h,w=Mb.shape;f=360/max(h,w);R=lambda X,k:X[np.ix_(np.clip(((np.arange(int(X.shape[0]*k))+.5)/k).astype(int),0,X.shape[0]-1),np.clip(((np.arange(int(X.shape[1]*k))+.5)/k).astype(int),0,X.shape[1]-1))]
    b=blur(G(big,Mb),max(1,.4/f));B=R(b,f);MB=R(blur(Mb,max(1,.4/f)),f);n=(720,720);FB=np.fft.rfft2(B,n);FM=np.fft.rfft2(MB-.5*0,n);FB2=np.fft.rfft2(B*B,n)
    s0=blur(G(sm,Ms),3);m0=Ms.astype(np.float32)
    for s in scales:
        k=s*f;T=R(s0,k);m=(R(m0,k)>.5).astype(np.float32)
        if min(T.shape)<12 or T.shape[0]>700 or T.shape[1]>700: continue
        cc=lambda F,X:np.fft.irfft2(F*np.conj(np.fft.rfft2(X,n)),n);t=T*m;ov=cc(FM,m)/m.sum();num=cc(FB,t);den=np.sqrt(np.maximum(cc(FB2,m),1e-6)*(t*t).sum());sc=num/den*.5+ov # the same light and dark, and the same outline
        x0,x1,y0,y1=bbox(m>0);out=np.zeros_like(m);keep=slice(0,int(y1*.8));ring=(grow(m>0,3)&~(m>0)).astype(np.float32);ring[int(y1*.80):]=0;sc=sc-cc(FM,ring)/max(1,ring.sum())*.6
        i=np.unravel_index(np.argmax(sc),sc.shape);v=float(sc[i])
        if v>best[0]: y,x=[q if q<n[0]-300 else q-n[0] for q in i];best=(v,s,x/f,y/f)
    return best
def prepare(src,out,length=None,height=None):
    """reads the pictures of a subject; writes cut-outs with metres to out/pics/ and returns the views"""
    os.makedirs(out+'/pics',exist_ok=True);V={};I={}
    P=lambda k:f'{src}/{k}.png'
    if not os.path.exists(P('side')) and os.path.exists(P('dressed')): # one sheet of a standing figure: front, side, back. length is then the height
        im=read(P('dressed'));M=cut(im);S=pieces(M)
        if len(S)!=3: raise ValueError(f'dressed.png should show three figures apart from each other (front, side, back), {len(S)} found')
        H=length or height or 1.8;mid_=[0]+[(S[i][1]+S[i+1][0])//2 for i in(0,1)]+[im.shape[1]]
        for i,k_ in enumerate(('front','side','back')):
            p=int(.03*im.shape[1]);a,b=max(mid_[i],S[i][0]-p),min(mid_[i+1],S[i][1]+p);i2,m2=im[:,a:b],M[:,a:b];x0,x1,yy0,yy1=bbox(m2);k=H/(yy1-yy0);c=(x0+x1)/2 if k_=='side' else axis(m2)+.5;V[k_]=View(k_,i2,m2,[(0-c)*k,(b-a-c)*k,(yy1-im.shape[0])*k,yy1*k])
        Lg=V['side'].M.any(0).sum()*V['side'].px
    elif not os.path.exists(P('side')): raise ValueError(f'there is no side.png or dressed.png in {src}')
    else:
      im=read(P('side'));M=cut(im);x0,x1,y0,y1=bbox(M);k=length/(x1-x0) if length else height/(y1-y0);w,h=im.shape[1],im.shape[0];c=(x0+x1)/2;V['side']=View('side',im,M,[(0-c)*k,(w-c)*k,(y1-h)*k,y1*k]);H=(y1-y0)*k;Lg=(x1-x0)*k
    if os.path.exists(P('frontback')):
        im=read(P('frontback'));M=cut(im);S=pieces(M)
        if len(S)>2: # two halves of the picture are two views
            m=im.shape[1]/2;S=[[min(s[0] for s in S if (s[0]+s[1])/2<m),max(s[1] for s in S if (s[0]+s[1])/2<m)],[min(s[0] for s in S if (s[0]+s[1])/2>=m),max(s[1] for s in S if (s[0]+s[1])/2>=m)]]
        for k_,s in zip(('front','back'),S):
            p=int(.02*im.shape[1]);a,b=max(0,s[0]-p),min(im.shape[1],s[1]+p);i2=im[:,a:b];m2=M[:,a:b].copy();m2[:,:max(0,s[0]-a)]=False;_,_,yy0,yy1=bbox(m2);k=H/(yy1-yy0);c=axis(m2)+.5;V[k_]=View(k_,i2,m2,[(0-c)*k,(b-a-c)*k,(yy1-im.shape[0])*k,yy1*k])
    if os.path.exists(P('top')):
        im=read(P('top'));M=cut(im);x0,x1,y0,y1=bbox(M);k=Lg/(x1-x0);c=axis(M.T)+.5;w,h=im.shape[1],im.shape[0]
        if 'front' in V: # as wide as the body is from the front; the tail may hang down in one picture and lie flat in the other
            f=V['front'];r=np.where(f.M)[0];up=f.M[int(r.min()+.12*(r.max()-r.min())):int(r.min()+.55*(r.max()-r.min()))].sum(1).max()*f.px;mid=np.median(M[:,int(x0+.3*(x1-x0)):int(x0+.6*(x1-x0))].sum(0));k=float(np.clip(up/mid,.8*k,1.35*k))
        o=-Lg/2/k-x0;V['top']=View('top',im,M,[(0+o)*k,(w+o)*k,(c-h)*k,c*k])
    if os.path.exists(P('head')):
        im=read(P('head'));M=cut(im);S=pieces(M)
        if len(S)==3: S=S[:2] # front, side, back
        if len(S)==2:
            for k_,s,big in zip(('headfront','headside'),S,('front','side')):
                if big not in V: continue
                i2,m2=im[:,s[0]:s[1]+1],M[:,s[0]:s[1]+1];_,_,yy0,yy1=bbox(m2);i2,m2=i2[yy0:yy1],m2[yy0:yy1];B=V[big];r=(.012*300/max(m2.shape)); lo,hi=.10*max(B.M.shape)/max(m2.shape),1.0*min(B.M.shape)/min(m2.shape);b=match(B.im,B.M,i2,m2,np.geomspace(lo,hi,46));b=match(B.im,B.M,i2,m2,b[1]*np.geomspace(.94,1.065,11));_,s_,x,y=b
                L=B.b[0]+x*B.px;T=B.b[3]-y*B.px;V[k_]=View(k_,i2,m2,[L,L+m2.shape[1]*s_*B.px,T-m2.shape[0]*s_*B.px,T]);V[k_].score=float(b[0])
        if 'headfront' in V and 'front' in V: # the figure goes on far above the head of the large picture: it wears a hat there
            h_,f_=V['headfront'],V['front'];hr=np.where(h_.M.any(1))[0];ht=h_.b[3]-hr[0]*h_.px;hh=np.ptp(hr)*h_.px;m_=np.abs(f_.b[0]+(np.arange(f_.w)+.5)*f_.px)<.12*hh;rw=np.where(f_.M[:,m_].mean(1)>.5)[0]
            if len(rw) and f_.b[3]-rw[0]*f_.px>ht+.22*hh: [V.pop(k_,None) for k_ in('headfront','headside')];V['side'].nohead=True
    for k,v in V.items(): save(f'{out}/pics/{k}.png',np.dstack([v.im,v.M]))
    json.dump({k:dict(b=[float(q) for q in v.b],score=getattr(v,'score',None)) for k,v in V.items()},open(out+'/pics/views.json','w'));return V
def load(out):
    J=json.load(open(out+'/pics/views.json'));V={}
    for k,d in J.items():
        p=f'{out}/pics/{k}.png';g=subprocess.run(['magick','identify','-format','%w %h',p],capture_output=True,text=True).stdout.split();w,h=int(g[0]),int(g[1]);I=np.frombuffer(mag(p,'-depth','8','rgba:-'),np.uint8).reshape(h,w,4).astype(np.float32)/255;V[k]=View(k,I[...,:3],I[...,3]>.5,d['b'])
    return V
FONT=next((f for f in('/System/Library/Fonts/Supplemental/Arial.ttf','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf','C:/Windows/Fonts/arial.ttf') if os.path.exists(f)),'Helvetica')
def nice(x):
    for s in(.01,.02,.05,.1,.2,.5,1,2,5):
        if x/s<=16: return s
    return 10
COL=['#ff3b30','#34c759','#0a84ff','#ffcc00','#ff2dd4','#00e5ff','#ff9500','#bf5af2','#ffffff','#7dff6b']
def grid(v,p,L=None,box=None,size=1500,lumps=()):
    """a view with numbers on its edges, and the chains on it"""
    b=box or v.b;x0,y0=v.ij(b[0],b[3]);x1,y1=v.ij(b[1],b[2]);x0,y0,x1,y1=[int(round(q)) for q in(max(0,x0),max(0,y0),min(v.w,x1+1),min(v.h,y1+1))];im=v.im*(.35+.65*v.M[...,None])+.25*(~v.M)[...,None];im=im[y0:y1,x0:x1];k=size/max(im.shape[:2]);w,h=int(im.shape[1]*k),int(im.shape[0]*k);b=[v.b[0]+x0*v.px,v.b[0]+x1*v.px,v.b[3]-y1*v.px,v.b[3]-y0*v.px];X=lambda a:(a-b[0])/(b[1]-b[0])*w;Y=lambda c:(b[3]-c)/(b[3]-b[2])*h;D=[];s=nice(max(b[1]-b[0],b[3]-b[2]));f='%.2f' if s<.1 else '%.1f'
    names={'side':('y','z'),'front':('x','z'),'back':('-x','z'),'top':('y','-x'),'headside':('y','z'),'headfront':('x','z')}[v.k]
    for a in np.arange(math.ceil(b[0]/s)*s,b[1],s): D+=['-stroke','#ffffff55' if abs(a)>1e-6 else '#ffff00aa','-strokewidth','1','-draw',f'line {X(a):.0f},0 {X(a):.0f},{h}','-stroke','none','-fill','#ffff66','-draw',f"text {X(a)+3:.0f},{h-6} '{f%(a if v.k!='back' else -a)}'"]
    for c in np.arange(math.ceil(b[2]/s)*s,b[3],s): D+=['-stroke','#ffffff55' if abs(c)>1e-6 else '#ffff00aa','-strokewidth','1','-draw',f'line 0,{Y(c):.0f} {w},{Y(c):.0f}','-stroke','none','-fill','#ffff66','-draw',f"text 4,{Y(c)-3:.0f} '{f%(c if v.k!='top' else -c)}'"]
    for l in L or []: # how thick everything is
        if l.side<0 and v.k in('side','headside'): continue
        a,c=uv(v.k,l.C);r=l.C[:,4] if v.k in('side','headside') else l.C[:,3];D+=['-stroke','none','-fill','#00d0ff26']+sum([['-draw',f'circle {X(a_):.0f},{Y(c_):.0f} {X(a_+r_):.0f},{Y(c_):.0f}'] for a_,c_,r_ in zip(a[::3],c[::3],r[::3])],[])
    for m in lumps:
        if m.cut: continue
        a,c=uv(v.k,m.c[None]);r=m.r[1] if v.k in('side','headside') else m.r[0];D+=['-stroke','#ffffff90','-strokewidth','1','-fill','#ff80ff22','-draw',f'circle {X(a[0]):.0f},{Y(c[0]):.0f} {X(a[0]+r):.0f},{Y(c[0]):.0f}']
    i=0
    for l in L or []:
        if l.side<0 and v.k in('side','headside'): continue
        col=COL[i%len(COL)];i+=1;q=uv(v.k,l.C);P=uv(v.k,l.P);pts=' '.join(f'{X(a):.0f},{Y(c):.0f}' for a,c in zip(*q));D+=['-fill','none','-stroke',col,'-strokewidth','3','-draw',f'polyline {pts}']
        for j,(a,c) in enumerate(zip(*P)):
            if not(-20<X(a)<w+20 and -20<Y(c)<h+20): continue
            D+=['-fill',col,'-stroke','black','-strokewidth','1','-draw',f'circle {X(a):.0f},{Y(c):.0f} {X(a)+5:.0f},{Y(c):.0f}','-stroke','none','-draw',f"text {X(a)+7:.0f},{Y(c)-7:.0f} '{j+1}'"]
        a,c=q[0][len(q[0])//2],q[1][len(q[0])//2]
        if 0<X(a)<w and 0<Y(c)<h: D+=['-stroke','none','-fill',col,'-undercolor','#000000aa','-draw',f"text {X(a)+10:.0f},{Y(c)+18:.0f} '{l.name}'",'-undercolor','none']
    t=p+'.tmp.png';save(t,im);mag(t,'-resize',f'{w}x{h}!','-font',FONT,'-pointsize','17',*D,'-stroke','none','-fill','#66ffcc','-draw',f"text 8,20 '{v.k}: across = {names[0]}, up = {names[1]} (metres)'",'-quality','90',p);os.remove(t)
def edge(M):
    """points on the outline (pixels) and the direction outwards"""
    g=blur(M,2);gy,gx=np.gradient(g);E=M&~(np.roll(M,1,0)&np.roll(M,-1,0)&np.roll(M,1,1)&np.roll(M,-1,1));y,x=np.where(E);n=-np.stack([gx[y,x],gy[y,x]],1);return x,y,nrm(n)
def half(V):
    """half the width of the body, from the front"""
    f=V['front'];r=np.where(f.M)[0];return float(np.percentile(f.M[int(r.min()+.12*(r.max()-r.min())):int(r.min()+.55*(r.max()-r.min()))].sum(1),90)*f.px/2)
def measure(J,V):
    """points written as [x, y, z] get their widths from the pictures"""
    s=V['side'];X,Y,_=edge(s.M);ea,ec=s.b[0]+(X+.5)*s.px,s.b[3]-(Y+.5)*s.px;t=V.get('top') or V.get('front');done=0
    if 'top' in V: X,Y,_=edge(V['top'].M);ta,tc=V['top'].b[0]+(X+.5)*V['top'].px,V['top'].b[3]-(Y+.5)*V['top'].px
    for l in J['limbs']:
        P=l['points'];R=[]
        for p in P:
            if len(p)>3: R.append(None);continue
            ins=s.look(s.M.astype(np.float32),A([p[1]]),A([p[2]]))[0]>.5;r=float(np.hypot(ea-p[1],ec-p[2]).min()) if ins else .012*(s.b[1]-s.b[0]);R.append(max(r,.004*(s.b[1]-s.b[0])));done+=1
        if l.get('type')=='leg' and J.get('stand')=='up':
            if R[0] and R[1]: R[0]=min(R[0],1.25*R[1])
        elif l.get('type')=='leg':
            for i in range(len(R)-2,-1,-1):
                if R[i] and R[i+1]: R[i]=min(R[i],R[i+1]*(1.75 if i>1 else 2.1))
        for p,r in zip(P,R):
            if r is None: continue
            w=(.85 if l.get('type')!='tail' else 1.)*r
            if 'top' in V and l.get('type') in('spine','neck','head') and abs(p[0])<1e-6:
                k=np.abs(ta-p[1])<.012*(s.b[1]-s.b[0]);hf=V.get('headfront')
                if k.any(): w=float(np.clip(np.percentile(np.abs(tc[k]),70),.45*r,2.6*r));w=min(w,.86*half(V)) if 'front' in V else w
                if hf is not None and l.get('type')=='head' and hf.b[2]<p[2]<hf.b[3]: # as wide as the face at this height
                    j=int((hf.b[3]-p[2])/hf.px);w=min(w,max(.45*r,.92*hf.M[np.clip(j,0,hf.h-1)].sum()*hf.px/2))
            if J.get('stand')=='up' and 'front' in V and l.get('type') in('spine','neck','head') and abs(p[0])<1e-6: # upright: as wide as in the front picture at this height
                f_=V['front'];o=f_.M[np.clip(int((f_.b[3]-p[2])/f_.px),0,f_.h-1)];i_=int(-f_.b[0]/f_.px);m_=np.where(~o[i_:])[0];n_=np.where(~o[:i_][::-1])[0];w=.94*f_.px*((m_[0] if len(m_) else f_.w-i_)+(n_[0] if len(n_) else i_))/2;w=max(w,.3*r)
                if l.get('type')=='head': w=min(w,(2.4-1.0*P.index(p)/max(1,len(P)-1))*r) # the snout is narrower than the head behind it
            if l.get('across') and l.get('type')=='leg': w=float(np.clip(.95*l['across'][P.index(p)],w,2.4*r)) # as wide as seen from the front
            if l.get('least'): w=max(w,l['least'][P.index(p)])
            p+=[round(w,4),round(r,4)]
    sp=sorted([p for p in J['limbs'][0]['points']],key=lambda p:p[1])
    if J['limbs'][0].get('type')=='spine' and sp[-1][1]-sp[0][1]>.25*(s.b[1]-s.b[0]):
        for l in J['limbs']: # the hip sits inside the body, or the leg would hang in the air
            if l.get('type')=='leg' and done:
                p=l['points'][0];m=.62*float(np.interp(p[1],[q[1] for q in sp],[q[3] for q in sp]));p[0]=round(min(p[0],max(m,.1*p[0])),4)
    return done
def cover(J,X,Z):
    """is a place in the side picture already inside a chain or a lump"""
    from shape import spline
    C=np.zeros(X.shape,bool)
    for l in J['limbs']:
        c,_=spline([list(p)+[p[3]]*(5-len(p)) for p in l['points']],8)
        for q in c: C|=(X-q[1])**2+(Z-q[2])**2<(q[4]*1.04)**2
    for m in J.get('lumps',[]):
        if m.get('tower'): T=A(m['tower']);C|=(Z>T[0,0])&(Z<T[-1,0])&(X>np.interp(Z,T[:,0],T[:,2])-.006)&(X<np.interp(Z,T[:,0],T[:,3])+.006);continue
        if not m.get('cut'):
            r=m['size'] if isinstance(m['size'],list) else [m['size']]*3;C|=((X-m['at'][1])/r[1])**2+((Z-m['at'][2])/r[2])**2<1.25
    return C
def belly(J,V):
    """height of the belly line: the lowest edge of the body where there is no leg"""
    s=V['side'];sp=J['limbs'][0]['points'];lo,hi=min(q[1] for q in sp),max(q[1] for q in sp);G=[l['points'] for l in J['limbs'] if l.get('type')=='leg'];xx=s.b[0]+(np.arange(s.w)+.5)*s.px;ok=(xx>lo)&(xx<hi)
    if not G: return None
    for g in G: ys=[q[1] for q in g];w=max(q[3] if len(q)>3 else 0 for q in g[1:]) if len(g)>1 else 0;ok&=(xx<min(ys)-1.2*w)|(xx>max(ys)+1.2*w)
    R=[];zs=np.interp(xx,*zip(*sorted((q[1],q[2]) for q in sp)))
    for i in np.where(ok)[0][::3]:
        j=int(np.clip((s.b[3]-zs[i])/s.px,0,s.h-1));c=np.where(~s.M[j:,i])[0]
        if s.M[j,i] and len(c): R.append(s.b[3]-(j+c[0])*s.px)
    top=np.mean([q[2] for q in sp]);R=[r for r in R if r>.25*top];return float(np.percentile(R,30)) if len(R)>5 else float(np.mean([g[1][2] for g in G]))
def dehorn(s,M0,H):
    MM=M0
    for a_,b_,w_ in H: # horns are parts of their own, the skin must not be drawn out to them
        y,x=np.mgrid[0:s.h,0:s.w];P=np.stack([s.b[0]+(x+.5)*s.px,s.b[3]-(y+.5)*s.px],-1);a_,b_=A(a_,float),A(b_,float);d=b_-a_;t=((P-a_)@d)/(d@d);k=np.linalg.norm(P-a_-np.clip(t,0,1.1)[...,None]*d,axis=2)<w_*.62+.004*(s.b[1]-s.b[0]);r_=max(2,int(.62*w_/s.px));M0=M0&~(k&(t>-.1)&~grow(shrink(MM,r_),r_+1))
    return M0
def near(J,V):
    """the side picture without the legs of the other side"""
    from shape import spline
    s=V['side'];b=belly(J,V)
    M0=s.M.copy()
    M0=dehorn(s,M0,J.get('horned',[]))
    if J.get('hangs'): # feelers hang from the outline, the skin must not be drawn out to them
        y,x=np.mgrid[0:s.h,0:s.w];X=s.b[0]+(x+.5)*s.px;Z=s.b[3]-(y+.5)*s.px;ln_=s.b[1]-s.b[0]
        a_=A([p for h_ in J['hangs'] for p in h_[:2]],float);w_=max(h_[2] for h_ in J['hangs']);r_=max(2,int(1.7*w_/s.px));op=grow(shrink(M0,r_),r_+1);M0=M0&(op|~((X>a_[:,0].min()-.05*ln_)&(X<a_[:,0].max()+.05*ln_)&(Z<a_[:,1].max()-.005*ln_)&(Z>a_[:,1].min()-.03*ln_)))
    if J.get('ears'): # the ear of the other side peeps out behind the near one
        from shape import spline as sp_
        r_,t_=[A(k_,float) for k_ in J['ears']];l_=np.hypot(*(t_-r_));y,x=np.mgrid[0:s.h,0:s.w];X=s.b[0]+(x+.5)*s.px;Z=s.b[3]-(y+.5)*s.px;own=np.zeros(X.shape,bool);ew_=max([abs(q[0]) for e_ in J['limbs'] if e_.get('type')=='ear' for q in e_['points']]+[.02])
        for e_ in J['limbs']:
            if e_.get('type')=='ear':
                for q in sp_([list(p_) for p_ in e_['points']],8)[0]: own|=(X-q[1])**2+(Z-q[2])**2<(max(q[3],q[4])*1.35)**2
        zc=r_[1]+.42*(t_[1]-r_[1]);F_=V.get('headfront') or V.get('front')
        if F_ is not None: # between the ears the front picture shows how high the head is
            cx=int((0-F_.b[0])/F_.px);wd=max(2,int(.12*ew_/F_.px));rows=np.where(F_.M[:,max(0,cx-wd):cx+wd].mean(1)>.5)[0]
            if len(rows): zc=float(np.clip(F_.b[3]-rows[0]*F_.px,r_[1]-.35*l_,t_[1]))
        R2=np.hypot(X-r_[0],Z-r_[1]);ca=M0&(Z>zc)&(R2<1.6*l_);jj,ii=np.where(ca)
        if len(jj): # a piece that runs on into the neck is no ear
            j0,j1,i0,i1=jj.min(),jj.max()+1,ii.min(),ii.max()+1;ax_=(X[j0:j1,i0:i1]-r_[0])*(t_[1]-r_[1])-(Z[j0:j1,i0:i1]-r_[1])*(t_[0]-r_[0])<0;cb=ca[j0:j1,i0:i1];Lf,Lh=label(cb&ax_),label(cb&~ax_);Lb=np.where(Lf>0,Lf,np.where(Lh>0,Lh+Lf.max()+1,0));own=own[j0:j1,i0:i1];far=R2[j0:j1,i0:i1]>1.6*l_-2.5*s.px
            for c_ in np.unique(Lb[Lb>0]):
                if (far&(Lb==c_)).sum()<4: M0[j0:j1,i0:i1]&=Lb!=c_
            M0[j0:j1,i0:i1]&=~own # nor does the head reach up to the tip of its own ear
    s.M=M0
    if b is None or J.get('stance'): return s.M
    y,x=np.mgrid[0:s.h,0:s.w];X=s.b[0]+(x+.5)*s.px;Z=s.b[3]-(y+.5)*s.px;K=np.zeros(s.M.shape,bool)
    for l in J['limbs']:
        c,_=spline([list(p_)+[p_[3]]*(5-len(p_)) for p_ in l['points']],8);f=1.06 if l.get('type') in('spine','neck') else 1.25 if l.get('type')=='leg' else 1.6
        for q in c:
            r=q[4]*f+.006*(s.b[1]-s.b[0]);i0,i1=[int(np.clip((q[1]+d*r-s.b[0])/s.px,0,s.w)) for d in(-1,1)];j0,j1=[int(np.clip((s.b[3]-q[2]-d*r)/s.px,0,s.h)) for d in(1,-1)];K[j0:j1,i0:i1]|=(X[j0:j1,i0:i1]-q[1])**2+(Z[j0:j1,i0:i1]-q[2])**2<r*r
    sp=J['limbs'][0]['points'];zone=(X>min(q[1] for q in sp)-.15*(s.b[1]-s.b[0]))&(X<max(q[1] for q in sp)+.08*(s.b[1]-s.b[0]));ly,lz=zip(*sorted((q[1],q[2]) for q in sp));return s.M&(K|(Z>np.interp(X,ly,lz))|~zone|(Z>b+.012*(s.b[1]-s.b[0]))) # below the spine only what a chain claims: the rest is the other leg
def wide_at(V,y,z):
    """half the width of the head at a place: not wider than seen from above, nor than seen from the front"""
    f,t=V.get('headfront'),V.get('top')
    if f is None or t is None or not f.b[2]<z<f.b[3] or not t.b[0]<y<t.b[1]: return None
    i=int((y-t.b[0])/t.px);c=t.b[3]-(np.arange(t.h)+.5)*t.px;a=np.abs(c[t.M[:,min(i,t.w-1)]]);b=f.M[min(int((f.b[3]-z)/f.px),f.h-1)].sum()*f.px/2
    return float(min(np.percentile(a,95) if len(a) else 9e9,b))*1.05
def ear_at(V,x,z):
    """middle and half width of the ear at a height, from the front picture"""
    f=V.get('headfront')
    if f is None or not f.b[2]<z<f.b[3]: return None
    r=f.M[min(int((f.b[3]-z)/f.px),f.h-1)].astype(int);e=np.diff(np.r_[0,r,0]);R=[(f.b[0]+a*f.px,f.b[0]+b*f.px) for a,b in zip(np.where(e==1)[0],np.where(e==-1)[0])];R=[q for q in R if q[0]>.004*(f.b[1]-f.b[0]) and q[1]-q[0]<1.6*x]
    if not R: return None
    q=min(R,key=lambda q:max(q[0]-x,x-q[1],0));return ((q[0]+q[1])/2,(q[1]-q[0])/2) if max(q[0]-x,x-q[1],0)<.5*x else None
def tower(J,V):
    """trunk and head of a standing figure from the two outlines. Thin things that stick out (nose, ears, a pony tail) are left to others"""
    s,f=V['side'],V['front'];H=(np.where(f.M.any(1))[0].size)*f.px;op=lambda v,r:thick(v.M,r*H/v.px);Ms,Mf=op(s,.046),op(f,.036);Mh=None;zn=J.get('chinline') or max([l['points'][-1][2] for l in J['limbs'] if l.get('type')=='neck'] or [9e9]);fh=V.get('headfront',f);Mh=noears(fh,zn,J.get('earroot')) if zn<9e8 else Mf;C=sorted([(q[2],q[1]) for l in J['limbs'] if l.get('type') in('spine','neck','head') for q in l['points'][:3 if l.get('type')=='head' else None]]);zz=[c[0] for c in C];yy=[c[1] for c in C];zb=J['stance'][1];R=[]
    jl=lambda v,z:int(np.clip((v.b[3]-z)/v.px,0,v.h-1))
    for z in np.arange(zb-.01*H,f.b[3],.005*H):
        g=fh if z>zn and fh.b[2]<z<fh.b[3] and Mh[jl(fh,z)].any() else f;o=(Mh if g is fh and z>zn else Mf)[jl(g,z)];m=int(np.clip(-g.b[0]/g.px,0,g.w-1));p=Ms[jl(s,z)]
        if not o[m] or not p.any(): 
            if R and z>zb+.5*H: break
            continue
        l=(~o[:m][::-1]).argmax() if (~o[:m]).any() else m;r=(~o[m:]).argmax() if (~o[m:]).any() else g.w-m;i=int(np.clip((np.interp(z,zz,yy)-s.b[0])/s.px,0,s.w-1));k=np.where(p)[0]
        if not p[i]: i=int(k[np.abs(k-i).argmin()])
        q=np.where(~p[:i])[0];a=q[-1]+1 if len(q) else 0;q=np.where(~p[i:])[0];b=i+q[0] if len(q) else s.w;R.append([z,(l+r)/2*g.px,s.b[0]+a*s.px,s.b[0]+b*s.px])
    R=A(R)
    if len(R)<12: return []
    for l in J['limbs']: # where the tail begins the back runs straight on
        if l.get('type')=='tail':
            q=l['points'][1];r=1.5*max(q[3:] or [.04*H]);m=np.abs(R[:,0]-q[2])<r+.02*H
            if m.any() and (~m).sum()>5: R[m,3]=np.minimum(R[m,3],np.interp(R[m,0],R[~m,0],R[~m,3]))
    for k in(1,2,3): c=np.pad(R[:,k],3,mode='edge');R[:,k]=np.median(np.stack([c[i:len(c)-6+i] for i in range(7)]),0);c=np.pad(R[:,k],1,mode='edge');R[:,k]=.25*c[:-2]+.5*c[1:-1]+.25*c[2:]
    lo,hi=A([-R[:,1].max(),R[:,2].min(),R[0,0]]),A([R[:,1].max(),R[:,3].max(),R[-1,0]]);return [dict(at=[round(float(q),4) for q in(lo+hi)/2],size=[round(float(q),4) for q in(hi-lo)/2],blend=round(.012*H,4),tower=[[round(float(q),4) for q in r]+[round(.5+.12*h_,3),round(2.35-.3*h_,3)] for r in R for h_ in [float(np.clip((r[0]-zn)/(.05*H),0,1))]])]
def pack(J,V):
    """what the tower leaves over: the largest balls that fit into the outline"""
    s,f=V['side'],V['front'];X,Z=np.meshgrid(s.b[0]+(np.arange(s.w)+.5)*s.px,s.b[3]-(np.arange(s.h)+.5)*s.px);H=np.ptp(Z[s.M]);U=s.M&~cover(J,X,Z)&(Z>J['stance'][1]+.03*H);x,y,_=edge(s.M);ea,ec=s.b[0]+(x+.5)*s.px,s.b[3]-(y+.5)*s.px;O=[]
    for _ in range(26):
        k=np.argwhere(U)
        if len(k)<.0006*s.M.sum(): break
        k=k[::max(1,len(k)//500)];a,c=X[k[:,0],k[:,1]],Z[k[:,0],k[:,1]];r=np.sqrt(((a[:,None]-ea)**2+(c[:,None]-ec)**2).min(1));i=int(r.argmax())
        if r[i]<.008*H: break
        o=f.M[np.clip(int((f.b[3]-c[i])/f.px),0,f.h-1)];m=int(-f.b[0]/f.px);w=.46*f.px*min(((~o[m:]).argmax() if (~o[m:]).any() else f.w-m)*2,((~o[:m][::-1]).argmax() if (~o[:m]).any() else m)*2);w=float(np.clip(w,.6*r[i],1.25*r[i]));O.append(dict(at=[0,round(float(a[i]),4),round(float(c[i]),4)],size=[round(w,4),round(float(r[i]),4),round(float(r[i]),4)],blend=round(float(.6*r[i]),4)));U&=((X-a[i])**2+(Z-c[i])**2)>(1.12*r[i])**2
    return O
def fill(J,V):
    """parts of the body in the side picture that no chain covers (chest, rump, cheeks) get a soft lump. Legs of the other side do not"""
    if J.get('stance') and 'front' in V: t_=tower(J,V);return t_+pack(dict(J,lumps=J.get('lumps',[])+t_),V)
    s=V['side'];n=300;k=n/s.w;h=int(s.h*k);xx=s.b[0]+(np.arange(n)+.5)/k*s.px;zz=s.b[3]-(np.arange(h)+.5)/k*s.px;X,Z=np.meshgrid(xx,zz);M=s.look(s.M.astype(np.float32),X.ravel(),Z.ravel()).reshape(h,n)>.5;ln=s.b[1]-s.b[0];sp=J['limbs'][0]['points'];belly_=belly(J,V);belly_=-1e9 if belly_ is None else belly_
    lo=min(q[1] for l in J['limbs'] if l.get('type') in('spine','neck') for q in l['points']);hi=max(q[1] for q in sp);hw=half(V) if 'front' in V else .2*ln;e=edge(M);bx,bz=X[e[1],e[0]],Z[e[1],e[0]];O=[]
    lg=sorted([[q[1] for q in l['points'][1:]] for l in J['limbs'] if l.get('type')=='leg'],key=np.mean);f=lg[0] if lg else [0];h_=lg[-1] if lg else [0]
    jl_=[l for l in J['limbs'] if l.get('type')=='jaw'];mo_=J['pins'][0][1]+.03*ln if J.get('pins') and jl_ else -9e9;jawc=np.zeros(X.shape,bool)
    if jl_: jp=jl_[0]['points'];jawc=(X<max(q[1] for q in jp))&(Z<max(q[2]+q[-1] for q in jp))
    hd_=[l for l in J['limbs'] if l.get('type')=='head'];hp=sorted(hd_[0]['points'],key=lambda q:q[1]) if hd_ else None;R_=[]
    ck=np.zeros(X.shape,bool)
    if hp: # the cheeks: a row of lumps on the lower edge of the head, as wide as the head
        ys=np.arange(max(mo_,hp[0][1]),hp[-1][1],.006*ln);C_=[];last=None
        for y in ys:
            i=int(np.clip((y-s.b[0])/s.px*k,0,n-1));zc=np.interp(y,[q[1] for q in hp],[q[2] for q in hp]);j=int(np.clip((s.b[3]-zc)/s.px*k,0,h-1))
            if not M[j,i]: continue
            j0=j1=j
            while j1<h-1 and M[j1+1,i]: j1+=1
            while j0>0 and M[j0-1,i]: j0-=1
            z0,z1=zz[j1],zz[j0]
            C_.append([y,z0,z1])
            if len(C_)>5 and C_[-6][1]-z0>1.1*(y-C_[-6][0]): C_=C_[:-5];break # it falls steeply: here the neck begins
        if len(C_)>5:
            C_=A(C_,float);kr=np.ones(5)/5;lo_=np.convolve(np.pad(C_[:,1],2,mode='edge'),kr,'valid')
            for i_ in range(0,len(C_),2):
                y=C_[i_,0];r=.30*(C_[i_,2]-lo_[i_]);w_=np.interp(y,[q[1] for q in hp],[q[3] if len(q)>3 else .05*ln for q in hp]);w_=wide_at(V,y,lo_[i_]+r) or w_;R_.append(dict(at=[0,round(float(y),4),round(float(lo_[i_]+r),4)],size=[round(.80*w_,4),round(1.05*r,4),round(r,4)],blend=round(.8*r,4),auto=True))
            ck=(X<C_[-1,0]+.02*ln)&(Z<np.interp(X,[q[1] for q in hp],[q[2] for q in hp]))
        ck|=X<hp[-1][1] # the forehead follows the outline by itself
    for _ in range(14):
        U=M&~ck&~cover(dict(J,lumps=J.get('lumps',[])+O,limbs=[l for l in J['limbs'] if l.get('type')!='jaw']),X,Z)&~(jawc&(X<mo_))&(Z>belly_+.01*ln)&(X>lo-.10*ln)&(X<hi+.06*ln);j,i=np.where(U)
        if len(j)<12: break
        a,b=X[j,i],Z[j,i];free=~U;fj,fi=np.where(free&(np.abs(np.roll(U,1,0).astype(int)+np.roll(U,-1,0)+np.roll(U,1,1)+np.roll(U,-1,1))>0));d=np.sqrt(((a[:,None]-X[fj,fi][None])**2+(b[:,None]-Z[fj,fi][None])**2).min(1));t=int(d.argmax())
        if d[t]<.022*ln: break # the outline does the small things
        r=float(min(np.hypot(bx-a[t],bz-b[t]).min(),b[t]-belly_+.015*ln));yy,zz_=round(float(a[t]),4),round(float(b[t]),4);under=b[t]<np.interp(a[t],*zip(*sorted((q[1],q[2]) for q in sp)))
        if under: M&=(X-a[t])**2+(Z-b[t])**2>(1.3*r)**2;continue
        if len(O)>=14: break
        O.append(dict(at=[0,yy,zz_],size=[round(min(1.15*r,.75*hw),4),round(r,4),round(r,4)],blend=round(r,4),auto=True))
    return O+R_
def pin(v,nv,q,P,size,side=None):
    """P: points that lie on the skin, read from two pictures ([x, y, z]). The skin is pushed in or out until it goes through them, so that front and side picture meet"""
    from shape import normals
    if side is not None: # the line of the face stays where the side picture has it
        P=list(P)
        for p in [p for p in P if abs(p[0])>1e-6]:
            j=int(np.clip((side.b[3]-p[2])/side.px,0,side.h-1));i=np.where(side.M[j])[0]
            if len(i): P.append([0.,side.b[0]+i[0]*side.px,p[2]])
    P=A([p for p in P]+[[-p[0],p[1],p[2]] for p in P if abs(p[0])>1e-6],float)
    for _ in range(3):
        c=[]
        for p in P: # the skin seen from the front at this place
            d=np.hypot(v[:,0]-p[0],v[:,2]-p[2]);m=(d<max(.008*size,d.min()*1.5))&(nv[:,1]<.35)
            if not m.any(): m=d<=d.min()*1.5
            i=np.where(m)[0];i=i[v[i,1]<v[i,1].min()+.03*size];c.append(np.r_[p[0],v[i,1].mean(),p[2]])
        c=A(c);D=np.linalg.norm(P[:,None]-P[None],axis=2);s=np.clip(np.where(D>1e-6,D,9e9).min(1)*.75,.012*size,.035*size) if len(P)>1 else A([.03*size]);K=np.exp(-(D/s[None])**2);w=np.linalg.solve(K+1e-3*np.eye(len(P)),np.clip(P[:,1]-c[:,1],-.09*size,.09*size));K2=np.exp(-(np.linalg.norm(v[:,None]*[1,.6,1]-c[None]*[1,.6,1],axis=2)/s[None])**2) if len(v)*len(P)<6e6 else np.stack([np.exp(-(np.linalg.norm((v-c_)*[1,.6,1],axis=1)/s_)**2) for c_,s_ in zip(c,s)],1);v=v.copy();v[:,1]+=K2@w*.9;nv=normals(v,q)
    return v,nv
def splat(v,q,V,n=560):
    """the outline of the model in a view, as a mask of about n pixels"""
    a,c=uv(V.k,v);k=n/max(V.b[1]-V.b[0],V.b[3]-V.b[2]);w,h=int((V.b[1]-V.b[0])*k),int((V.b[3]-V.b[2])*k);X=(a-V.b[0])*k;Y=(V.b[3]-c)*k;M=np.zeros((h+2,w+2),bool);Q=[X[q],Y[q]]
    for s in(0,.25,.5,.75):
        for t in(0,.25,.5,.75):
            W=A([(1-s)*(1-t),s*(1-t),s*t,(1-s)*t]);i=np.clip(Q[0]@W,0,w).astype(int);j=np.clip(Q[1]@W,0,h).astype(int);M[j,i]=True
    M=M[:h,:w];M=shrink(grow(M,1),1);return M,X,Y,k
def noears(P,z,cap=None):
    """the head above height z without ears, horns and tufts: what a disc of 3/4 of the head's own size fits into"""
    M=P.M.copy();j=int(np.clip((P.b[3]-z)/P.px,1,P.h));M[j:]=False;r=.5*max(M.sum(1).max(),4)
    while r>3 and not thick(M,r).any(): r*=.92
    j2=int(min(P.h,j+r));M=P.M.copy();M[j2:]=False;O=thick(M,.74*r)
    if cap: O[:,np.abs(P.b[0]+(np.arange(P.w)+.5)*P.px)>cap]=False # the ears begin here
    return O
def earless(P,H,z,cap=None):
    """a picture from the front whose outline above height z has no ears, horns or tufts: only what is at least as thick as a head"""
    O=noears(P,z,cap);M=P.M.copy();j=int(np.clip((P.b[3]-z)/P.px,0,P.h));M[:j]=O[:j];c=copy.copy(P);c.M=M;return c
def bend(v,q,nv,V,which,reach,keep=(1,1),rounds=5,part=None,legs=None,hold=None,solid=None):
    """moves the skin until its outline is that of the picture. The outline moves, the skin between follows"""
    E=np.unique(np.sort(np.vstack([q[:,[0,1]],q[:,[1,2]],q[:,[2,3]],q[:,[3,0]]]),1),axis=0);deg=np.maximum(np.bincount(E.ravel(),minlength=len(v)),1);from shape import normals
    P=V[which];Ax={'side':(1,2),'headside':(1,2),'front':(0,2),'back':(0,2),'headfront':(0,2),'top':(1,0)}[which];sg={'back':(-1,1),'top':(1,-1)}.get(which,(1,1));res=[]
    for r in range(rounds):
        M,X,Y,k=splat(v,q if solid is None else solid,P);h,w=M.shape;yy=np.clip(((np.arange(h)+.5)*P.h/h).astype(int),0,P.h-1);xx=np.clip(((np.arange(w)+.5)*P.w/w).astype(int),0,P.w-1);T=blur(P.M,max(1,.8*P.w/w,.004*P.w))[np.ix_(yy,xx)]>.5;res.append(float((M&T).sum()/max(1,(M|T).sum())))
        if r==rounds-1: break
        x,y,n=edge(M);Tb=blur(T,1);rc=int(max(3,reach*k*(1-.12*r)));o=np.arange(-rc,rc+1);sx=np.clip(x[:,None]+n[:,:1]*o,0,w-1).astype(int);sy=np.clip(y[:,None]+n[:,1:]*o,0,h-1).astype(int);S=Tb[sy,sx];cr=(S[:,:-1]>=.5)&(S[:,1:]<.5);at=np.abs(o[:-1]+.5);cst=np.where(cr,at,1e9);i=cst.argmin(1);ok=cst[np.arange(len(x)),i]<1e8;d=(o[i]+.5)*ok
        gy,gx=np.gradient(blur(T,2));tx=np.clip(x+n[:,0]*d,0,w-1).astype(int);ty=np.clip(y+n[:,1]*d,0,h-1).astype(int);tn=nrm(-np.stack([gx[ty,tx],gy[ty,tx]],1));ok&=(tn*n).sum(1)>.55;ok&=(which not in('top',))|(np.abs(n[:,1])>.8);x,y,n,d=x[ok],y[ok],n[ok],d[ok]
        if len(x)<20: break
        dz=[] # the outline moves as a smooth line, not hair by hair
        for c in np.array_split(np.arange(len(x)),max(1,len(x)//800)): W_=np.exp(-((x[c][:,None]-x[None])**2+(y[c][:,None]-y[None])**2)/50.)*((n[c]@n.T)>.5);dz.append((W_*d[None]).sum(1)/W_.sum(1))
        d=np.concatenate(dz);G=np.full((h,w),-1);G[y,x]=np.arange(len(x)) # each vertex on the outline takes the move of the outline point next to it
        view=np.abs(nv@A(TOWARDS[which],float));c=np.where((view<.45)&(X>=1)&(X<w-1)&(Y>=1)&(Y<h-1))[0]
        if part is not None: c=c[part[c]>.5]
        if hold is not None: c=c[hold[c]>.5]
        hit=np.full(len(c),-1)
        for dx,dy in((0,0),(1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,-1),(1,-1),(-1,1)): g=G[np.clip(Y[c]+dy,0,h-1).astype(int),np.clip(X[c]+dx,0,w-1).astype(int)];hit=np.where(hit<0,g,hit)
        c=c[hit>=0];hit=hit[hit>=0];mv=np.stack([n[hit,0]*d[hit]/k,-n[hit,1]*d[hit]/k],1);U=np.zeros((len(v),2));w0=np.zeros(len(v));same=(nv[c][:,Ax[0]]*sg[0]*n[hit,0]-nv[c][:,Ax[1]]*sg[1]*n[hit,1])>.3;c,mv=c[same],mv[same]
        if legs is not None: far=(legs[c]>.5)&(np.hypot(*mv.T)>.55*reach);c,mv=c[~far],mv[~far] # the leg on the other side must not pull
        U[c]=mv;w0[c]=1.
        if which=='side': g0=v[:,2].min();sole=(v[:,2]<g0+.022*np.ptp(v[:,2]))&(nv[:,2]<-.2);U[sole]=0;w0[sole]=1. # soles stay on the ground
        it=int(260 if r<2 else 120);F=U.copy()
        for _ in range(it): # spread over the skin, held at the outline
            s=np.stack([np.bincount(E[:,0],F[E[:,1],j],len(v))+np.bincount(E[:,1],F[E[:,0],j],len(v)) for j in(0,1)],1)/deg[:,None];F=np.where(w0[:,None]>0,.55*U+.45*s,s*.9985)
        if part is not None: F*=part[:,None]
        if hold is not None: F*=hold[:,None]
        v=v.copy();v[:,Ax[0]]+=F[:,0]*sg[0]*keep[0]*.8;v[:,Ax[1]]+=F[:,1]*sg[1]*keep[1]*.8
        s=np.zeros_like(v);np.add.at(s,E[:,0],v[E[:,1]]);np.add.at(s,E[:,1],v[E[:,0]]);v=v+.25*(s/deg[:,None]-v)*(1. if hold is None else hold[:,None]);nv=normals(v,q)
    return v,nv,res
def seen(v,nv,q,k,box,n=700):
    """which vertices can be seen in a view (1) and which are behind something (0)"""
    a,c=uv(k,v);d=v@A(TOWARDS[k],float);s=n/max(box[1]-box[0],box[3]-box[2]);X=np.clip((a-box[0])*s,0,n).astype(int);Y=np.clip((box[3]-c)*s,0,n).astype(int);Z=np.full((n+1,n+1),-1e9);f=q
    for W in([1,0,0,0],[.25]*4,[.5,.5,0,0],[0,.5,.5,0],[0,0,.5,.5],[.5,0,0,.5]):
        W=A(W);i=np.tensordot(X[f],W,1).astype(int);j=np.tensordot(Y[f],W,1).astype(int);np.maximum.at(Z,(j,i),d[f]@W)
    for _ in range(2): Z=np.max([np.roll(np.roll(Z,i,0),j,1) for i in(-1,0,1) for j in(-1,0,1)],0)
    return (d>Z[Y,X]-.02*max(box[1]-box[0],box[3]-box[2])).astype(float)
J_edge=.42
def weights(v,nv,q,V,headpart=None,sharp=4.,legs=None,tail=None,arms=None,crisp=False,eye=None):
    """how much of each picture goes on each vertex"""
    W={};E=np.unique(np.sort(np.vstack([q[:,[0,1]],q[:,[1,2]],q[:,[2,3]],q[:,[3,0]]]),1),axis=0);deg=np.maximum(np.bincount(E.ravel(),minlength=len(v)),1)
    for k,P in V.items():
        if k=='armside': W[k]=np.clip((np.abs(nv[:,0])-.35)/.65,0,1)**2*np.clip(P.look(blur(P.M,max(1,.004*P.w)),*on(P,v))*2-.5,0,1)*arms;continue
        fc=nv@A(TOWARDS[k],float);fc=np.abs(fc) if k in('side','headside') else np.maximum(fc,0);sv=v*[1,1,1];vis=seen(v*np.where(k in('side','headside'),[1,1,1],[1,1,1]),nv,q,k,P.b) if k not in('side','headside') else np.maximum(seen(v,nv,q,k,P.b),0)
        if k in('side','headside'): m=v*[-1,1,1];vis=np.where(v[:,0]>=0,vis,seen(m,nv,q,k,P.b))
        if k not in('side','headside'):
            for _ in range(2): np.maximum.at(vis,E[:,0],vis[E[:,1]].copy());np.maximum.at(vis,E[:,1],vis[E[:,0]].copy())
            for _ in range(5): np.minimum.at(vis,E[:,0],vis[E[:,1]].copy());np.minimum.at(vis,E[:,1],vis[E[:,0]].copy())
        vis=np.maximum(vis,.7*legs) if legs is not None and k in('side','headside') else vis;ins=P.look(blur(P.M,max(1,.004*P.w)),*uv(k,v));w=np.clip((fc-.12)/.88 if k in('side','headside') else (fc-.24)/.76,0,1)**sharp*((.02 if k in('side','headside') else .0)+.98*vis)*np.clip(ins*2-.5,0.02,1)
        if k in('headside','headfront'):
            a,c=uv(k,v);t=np.clip(np.minimum((P.b[1]-a)/(.22*(P.b[1]-P.b[0])) if k=='headside' else 1.,(c-P.b[2])/(.25*(P.b[3]-P.b[2]))),0,1);w*=t*5*(headpart if headpart is not None else 1)
        elif k=='top': w*=.8*np.clip((fc-.55)/.3,0,1)
        elif k=='back' and tail is not None: w=w*(1-tail) # in the picture from behind the tail hangs before the body
        W[k]=w*(1-arms) if arms is not None and k in('side','top') else w
    if crisp: # one picture in one place: two that differ a little would show everything twice
        for k in('front','back'):
            if k in W: W[k]=W[k]*1.8*(1+1.2*(headpart if headpart is not None and k=='front' else 0))
        if eye is not None and 'front' in W and 'side' in W and headpart is not None: # the face up to behind the eye belongs to the picture from the front, or the eye would be there twice
            H_=np.ptp(v[:,2]);t=np.clip((eye[0]+.030*H_-v[:,1])/(.012*H_)+.5,0,1)*np.clip(headpart,0,1)*np.clip((nv[:,1]*-1+.30)/.2,0,1);F_='headfront' if 'headfront' in W else 'front';S_='headside' if 'headside' in W else 'side';ins=np.clip(V[F_].look(blur(V[F_].M,2),*uv(F_,v))*2-.8,0,1);t=t*ins
            for k in W: W[k]=W[k]*(1-t)
            W[F_]=W[F_]+t
        m_=np.maximum(np.max(list(W.values()),0),1e-9)
        for k in W: W[k]=W[k]*(W[k]/m_)**5
    for k in W:
        for _ in range(3): W[k]=.5*W[k]+.5*(np.bincount(E[:,0],W[k][E[:,1]],len(v))+np.bincount(E[:,1],W[k][E[:,0]],len(v)))/deg
    if 'headfront' in W and 'headside' in W:
        f=np.maximum(-nv[:,1],0);sd=np.abs(nv[:,0]);t=np.clip((f/(f+sd+np.maximum(nv[:,2],0)*.3+1e-6)-J_edge)/.10+.5,0,1)
        hf=V['headfront'];rw=hf.M.sum(1)*hf.px/2;hw_=np.maximum(np.interp(v[:,2],hf.b[3]-(np.arange(hf.h)[::-1]+.5)*hf.px,rw[::-1]),1e-4);t=np.maximum(t,np.clip((np.where(v[:,2]>getattr(hf,'eyez',-9e9),.62,-1.)-np.abs(v[:,0])/hw_)/.12,0,1)*np.clip((f-.10)/.12,0,1))
        for _ in range(12): t=.4*t+.6*(np.bincount(E[:,0],t[E[:,1]],len(v))+np.bincount(E[:,1],t[E[:,0]],len(v)))/deg
        if crisp and eye is not None: H_=np.ptp(v[:,2]);t=np.clip((eye[0]+.030*H_-v[:,1])/(.012*H_)+.5,0,1)*np.clip((nv[:,1]*-1+.30)/.2,0,1)
        a=W['headside']+W['headfront'];W['headfront']=np.where(V['headfront'].look(blur(V['headfront'].M,2),*uv('headfront',v))>.4,a*t,0);W['headside']=a-W['headfront']
    if headpart is not None and 'headside' in W: # the large pictures of the head win over the small ones
        t=np.clip((W['headside']+W['headfront'] if 'headfront' in W else W['headside'])*8,0,1)
        for k in W:
            if not k.startswith('head'): W[k]=W[k]*(1-.9*t)
    return W,E,deg
def lin(c): return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def colours(v,V,W,E,deg,base):
    """colour of every vertex, and of the places no picture shows, from what lies next to them"""
    T=sum(W.values());C=sum(lin(V[k].look(V[k].fill,*on(V[k],v)))*W[k][:,None] for k in W)/np.maximum(T,1e-6)[:,None];ok=np.clip(T/.012,0,1)[:,None];D=np.where(ok>.5,C,C.mean(0));
    for _ in range(300): s=np.stack([np.bincount(E[:,0],D[E[:,1],j],len(v))+np.bincount(E[:,1],D[E[:,0],j],len(v)) for j in range(3)],1)/deg[:,None];D=C*ok+s*(1-ok)
    return np.clip(D,0,1),T
