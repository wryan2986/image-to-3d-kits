# reads each hero's reference sheets: masks, outlines, landmarks. x right, y down, pixels
import numpy as np,json,os
import OpenImageIO as oiio
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def load(p):
    b=oiio.ImageBuf(p);a=b.get_pixels(oiio.FLOAT);return np.asarray(a)[...,:3].astype(np.float32)
def sheet(h,n): return load(f'{ROOT}/refs/{h}/{h}-{n}.png')
def outfit(h):
    """sheet 5, with the arm-free side view when sheet 7 was given; the mirrored other side; where they lie"""
    p=f'{ROOT}/refs/{h}/{h}-5m.'
    if not os.path.exists(p+'json'): return sheet(h,5),None,None
    return load(p+'png'),load(f'{ROOT}/refs/{h}/{h}-5r.png'),json.load(open(p+'json'))
def omask(h,I):
    """figure on the outfit sheet; exact when the kit laid the clothes on itself"""
    p=f'{ROOT}/refs/{h}/{h}-5k.png'
    return load(p)[...,0]>.5 if os.path.exists(p) else mask(I)
def lm(h,n): return json.load(open(f'{ROOT}/refs/{h}/{h}-{n}.json'))
def blur(a,s):
    r=max(1,int(3*s));k=np.exp(-.5*(np.arange(-r,r+1)/s)**2);k/=k.sum();a=np.asarray(a,np.float32)
    for ax in(0,1):
        pad=[(0,0)]*a.ndim;pad[ax]=(r,r);b=np.pad(a,pad,mode='edge');c=np.cumsum(b,ax) if False else None;out=0
        for i,w in enumerate(k): out=out+w*np.take(b,range(i,i+a.shape[ax]),axis=ax)
        a=out
    return a
def mask(img,thr=.045):
    """figure against the smooth studio background"""
    h,w=img.shape[:2];yy,xx=np.mgrid[0:h,0:w]/max(h,w);B=np.zeros((h,w),bool);m=10;B[:m]=B[-m:]=1;B[:,:m]=B[:,-m:]=1
    F=np.stack([np.ones_like(xx),xx,yy,xx*xx,yy*yy,xx*yy],-1);d0=None;bg=img
    for k in range(3):
        A=F[B];C=img[B];q=np.linalg.lstsq(A,C,rcond=None)[0];bg=F@q;d=np.abs(img-bg);dd=d.max(2)+np.abs((img[...,0]-img[...,2])-(bg[...,0]-bg[...,2]));B=dd<.05 if k<1 else dd<.04
    M=blur(dd.astype(np.float32),1.0)>thr
    k=int(h*.45);e=max(M[8:k,-1-j].mean() for j in(0,4)),max(M[8:k,j].mean() for j in(0,4))
    if max(e)>.5: # a figure cut off by the edge of the picture spoiled the guess: the top strip is always background, start from its colour
        t=np.median(img[2:12].reshape(-1,img.shape[2]),0);B=np.abs(img-t).max(2)<.05
        for k in range(3): q=np.linalg.lstsq(F[B],img[B],rcond=None)[0];bg=F@q;d=np.abs(img-bg);dd=d.max(2)+np.abs((img[...,0]-img[...,2])-(bg[...,0]-bg[...,2]));B=dd<.04
        M=blur(dd.astype(np.float32),1.0)>thr
    # drop everything reachable from the border, i.e. fill holes smaller than the outside
    return M
def clean(M,fill=True,minrow=0):
    """largest blob, by repeated spreading from the middle"""
    h,w=M.shape;L=np.zeros(M.shape,bool);c=np.argwhere(M);
    if not len(c): return M
    my=M.sum(1).argmax();mx=np.where(M[my])[0];L[my,mx[len(mx)//2]]=1
    def spread(L,M):
        while 1:
            n=L.sum()
            for ax,rev in((0,0),(0,1),(1,0),(1,1)):
                A=L if ax==0 else L.T;Q=M if ax==0 else M.T
                if rev: A=A[::-1];Q=Q[::-1]
                run=np.zeros(A.shape[1],bool)
                for i in range(A.shape[0]): run=(run|A[i])&Q[i];A[i]|=run
            if L.sum()==n: return L
    L=spread(L,M)
    if fill:
        O=np.zeros(M.shape,bool);N=~L;O[0]=O[-1]=1;O[:,0]=O[:,-1]=1;O&=N;L=~spread(O,N)
    return L
def outline(M,s=1.5):
    """boundary points (x,y) and outward normals"""
    b=blur(M.astype(np.float32),s);gy,gx=np.gradient(b);E=M&~(np.roll(M,1,0)&np.roll(M,-1,0)&np.roll(M,1,1)&np.roll(M,-1,1));y,x=np.where(E);n=-np.stack([gx[y,x],gy[y,x]],1);n/=np.linalg.norm(n,axis=1)[:,None]+1e-9;return np.stack([x+.5,y+.5],1)+n*.5,n
def fillmesh(P,T,h,w):
    """mask of projected triangles"""
    M=np.zeros((h,w),bool);t=P[T];lo=np.floor(t.min(1)).astype(int);hi=np.ceil(t.max(1)).astype(int);sz=np.maximum((hi-lo).max(1),1)
    for s in np.unique(sz):
        q=np.where(sz==s)[0];gx,gy=np.meshgrid(np.arange(s+1),np.arange(s+1));gx=gx.ravel();gy=gy.ravel()
        for c in np.array_split(q,len(q)*len(gx)//3000000+1):
            X=lo[c,0][:,None]+gx;Y=lo[c,1][:,None]+gy;a,b,d=t[c,0],t[c,1],t[c,2];x=X+.5;y=Y+.5
            e=lambda p,r:(r[:,0]-p[:,0])[:,None]*(y-p[:,1][:,None])-(r[:,1]-p[:,1])[:,None]*(x-p[:,0][:,None])
            e0,e1,e2=e(a,b),e(b,d),e(d,a);ok=((e0>=0)&(e1>=0)&(e2>=0))|((e0<=0)&(e1<=0)&(e2<=0));ok&=(X>=0)&(Y>=0)&(X<w)&(Y<h);M[Y[ok],X[ok]]=1
    return M
FACES={'R':('aldric','harrow','gideon','ansel')}
def body(h):
    """front, side and back panels of the body sheet"""
    c=f'{ROOT}/refs/{h}/{h}-body.npz'
    if os.path.exists(c): return dict(np.load(c,allow_pickle=True))
    I=sheet(h,4);M=mask(I);col=M.sum(0)>0;d=lm(h,4);xs=[];n=I.shape[1]
    bs=sorted(d['bodies'],key=lambda b:np.mean([v[0] for v in b.values()]));cx=[np.median([v[0] for v in b.values()]) for b in bs]
    # cut between figures at the emptiest columns
    s=blur(M.sum(0)[None].astype(np.float32),2)[0];cut=[0]+[int(a+np.argmin(s[int(a):int(b)])) for a,b in zip(cx[:-1],cx[1:])]+[n];out={}
    for i,v in enumerate(('front','side','back')):
        a,b=cut[i],cut[i+1];m=clean(M[:,a:b]);out[v]=I[:,a:b];out[v+'_m']=m;out[v+'_x']=a;j={k:np.array([p[0]-a,p[1]]) for k,p in bs[i].items()};out[v+'_j']=j
    f=[f for f in d['faces'] if cut[0]<f['lpup'][0][0]<cut[1]][0];out['eye_y']=(f['lpup'][0][1]+f['rpup'][0][1])/2;out['mid_x']=(f['lpup'][0][0]+f['rpup'][0][0])/2;out['pd']=abs(f['lpup'][0][0]-f['rpup'][0][0]);out['chin_y']=max(p[1] for p in f['contour'])
    np.savez(c,**out);return dict(np.load(c,allow_pickle=True))
if __name__=='__main__':
    import sys
    for h in sys.argv[sys.argv.index('--')+1:]:
        b=body(h);o=[]
        for v in('front','side','back'):
            I=b[v].copy();m=b[v+'_m'];p,n=outline(m);q=np.round(p).astype(int);I[np.clip(q[:,1],0,1023),np.clip(q[:,0],0,I.shape[1]-1)]=(1,0,0);r=np.where(m.any(1))[0];print(h,v,m.shape,'rows',r[0],r[-1],'eye',round(float(b['eye_y'])),'chin',round(float(b['chin_y'])),'pd',round(float(b['pd']),1));o.append(I)
        O=np.concatenate(o,1);b_=oiio.ImageBuf(oiio.ImageSpec(O.shape[1],O.shape[0],3,'uint8'));b_.set_pixels(oiio.ROI(),O);b_.write(f'{ROOT}/out/mask_{h}.png')
