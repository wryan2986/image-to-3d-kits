# sheets 7 (arms up: left side, right side, front): the side of the clothes with no arm in front of it.
# lines both side views up with the side view of sheet 5 and writes <name>-5m.png (sheet 5 with that side view) and <name>-5r.png (the other side, mirrored so it lies the same way)
import numpy as np,ref,os
from skin2 import sample
def save(a,p):
    import OpenImageIO as oiio
    a=np.ascontiguousarray(np.clip(a,0,1).astype(np.float32));b=oiio.ImageBuf(oiio.ImageSpec(a.shape[1],a.shape[0],3,'uint8'));b.set_pixels(oiio.ROI(),a);b.write(p)
def cuts(M,n):
    """n figures side by side: the emptiest columns between them"""
    c=ref.blur(M[12:-12].sum(0)[None].astype(np.float32),3)[0];W=len(c);x=np.where(c>12)[0];e=c<6;g=[];i=x[0]
    while i<x[-1]:
        if e[i]:
            j=i
            while j<W and e[j]: j+=1
            g.append((j-i,(i+j)//2));i=j
        i+=1
    g=sorted(sorted(g,reverse=True)[:n-1],key=lambda q:q[1])
    if len(g)<n-1: return [round(W*k/n) for k in range(n+1)]
    return [0]+[q[1] for q in g]+[W]
def backdrop(I):
    """the empty studio behind the figure, as a smooth surface"""
    h,w=I.shape[:2];yy,xx=np.mgrid[0:h,0:w]/max(h,w);F=np.stack([np.ones_like(xx),xx,yy,xx*xx,yy*yy,xx*yy],-1);B=~(ref.blur(ref.mask(I).astype(np.float32),6)>.01);q=np.linalg.lstsq(F[B][::7],I[B][::7],rcond=None)[0];return (F@q).astype(np.float32)
def warp(I,X,Y): h,w=X.shape;return sample(I,X.ravel(),Y.ravel()).reshape(h,w,-1)
def fit(A,mA,B,mB,arm,log=''):
    """scale and shift that lay picture B on picture A, then small local shifts row by row. arm: rows of A in which the arm hides the clothes"""
    fA,fB=np.where(mA.any(1))[0][-1],np.where(mB.any(1))[0][-1];k=4;sm=lambda I:ref.blur(I,2.)[::k,::k];a=sm(A);ma=mA[::k,::k];Yg,Xg=np.mgrid[0:A.shape[0]:k,0:A.shape[1]:k].astype(np.float32);low=(Yg>arm[1])&(Yg<fA+8);Ab=ref.blur(A,2.);Bb=ref.blur(B,2.);mb=mB.astype(np.float32)[...,None];best=None
    cx=lambda m,y0,y1:(lambda q:(q[0]+q[-1])/2)(np.where(m[int(y0):int(y1)].any(0))[0]);h_=fA-arm[1];ca=cx(mA,arm[1],fA)
    def cost(s,dx,dy):
        X=(Xg-dx)/s;Y=(Yg-fA-dy)/s+fB;W=warp(Bb,X,Y);m=warp(mb,X,Y)[...,0]>.5;d=np.minimum(np.abs(W-a).max(2),.35);u=low&(ma|m);return np.where(ma!=m,.35,d)[u].mean()
    for s in np.linspace(.85,1.5,40):
        cb=cx(mB,fB-h_/s,fB)
        for e in range(-24,25,6):
            c=cost(s,ca-cb*s+e,0)
            if best is None or c<best[0]: best=(c,s,ca-cb*s+e,0.)
    for st in((.012,4,3),(.004,1.5,1.5),(.0015,.7,.7)):
        for _ in range(6):
            b0=best
            for q in((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)):
                p=(best[1]+q[0]*st[0],best[2]+q[1]*st[1],best[3]+q[2]*st[2]);c=cost(*p)
                if c<best[0]: best=(c,*p)
            if best is b0: break
    _,s,dx,dy=best;H,W=A.shape[:2];Y,X=np.mgrid[0:H,0:W].astype(np.float32)
    # the two drawings never agree exactly: bands of rows may slide a little
    C0=warp(Bb,(X-dx)/s,(Y-fA-dy)/s+fB);M0=warp(mb,(X-dx)/s,(Y-fA-dy)/s+fB)[...,0]>.5;ys=np.arange(int(arm[1])+20,fA-10,24);V=[]
    for y in ys:
        a0=slice(max(0,y-34),y+34);b=None
        for ey in range(-20,21,4):
            for ex in range(-14,15,2):
                sl=slice(max(0,y-34)-ey,min(H,y+34)-ey)
                if sl.stop>H: continue
                P=np.roll(C0[sl],ex,1);m=np.roll(M0[sl],ex,1);A_=Ab[a0][:P.shape[0]];mA_=mA[a0][:P.shape[0]];u=mA_|m;c=np.where(mA_!=m,.35,np.minimum(np.abs(P-A_).max(2),.35))[u][::3].mean()+.0006*(abs(ex)+abs(ey))
                if b is None or c<b[0]: b=(c,ex,ey)
        V.append(b[1:])
    V=np.array(V,float)
    V=np.array([np.median(V[max(0,i-2):i+3],0) for i in range(len(V))])
    for _ in range(3): V[1:-1]=.25*V[:-2]+.5*V[1:-1]+.25*V[2:]
    ex=np.interp(np.arange(H),ys,V[:,0])[:,None];ey=np.interp(np.arange(H),ys,V[:,1])[:,None];X1=(X-ex-dx)/s;Y1=(Y-ey-fA-dy)/s+fB;O=warp(B,X1,Y1);M=warp(mb,X1,Y1)[...,0]>.5
    print('POSE FIT',log,'scale',round(s,3),'left over',round(best[0],3),'slides',V.round().astype(int).tolist());return O,M,best[0]
def merge(h):
    I=ref.sheet(h,5);M=ref.mask(I);bs=sorted(ref.lm(h,5)['bodies'],key=lambda b:np.median([v[0] for v in b.values()]));cx=[np.median([v[0] for v in b.values()]) for b in bs];col=ref.blur(M.sum(0)[None].astype(np.float32),2)[0];c=[0]+[int(a+np.argmin(col[int(a):int(b)])) for a,b in zip(cx[:-1],cx[1:])]+[I.shape[1]];x0,x1=c[1],c[2];A=I[:,x0:x1];mA=ref.clean(M[:,x0:x1])
    J=bs[1];g=lambda k,d:J[k][1] if k in J else d;F=bs[0];sh=np.mean([F[k][1] for k in('left_shoulder_1_joint','right_shoulder_1_joint') if k in F]);hp=np.mean([F[k][1] for k in('left_upLeg_joint','right_upLeg_joint') if k in F]);hand=max([F[k][1] for k in('left_hand_joint','right_hand_joint') if k in F]+[hp])+.10*(hp-sh)*2
    P=ref.sheet(h,7);mP=ref.mask(P);q=cuts(mP,3);T=[]
    # picture 1 looks left and picture 2 looks right; sheet 5 may look either way
    from concurrent.futures import ThreadPoolExecutor as TP
    def job(i,fl):
        B=P[:,q[i]:q[i+1]];m=ref.clean(mP[:,q[i]:q[i+1]])
        if fl: B,m=B[:,::-1],m[:,::-1]
        return fit(A,mA,B,m,(sh,hand),f'{h} picture {i+1}'+(' mirrored' if fl else ''))
    with TP(4) as ex: L=list(ex.map(lambda z:job(*z),((0,0),(1,1),(1,0),(0,1))))
    R=L[:2] if L[0][2]+L[1][2]<=L[2][2]+L[3][2] else L[2:];turned=R[0] is L[2]
    # the arm leaves the picture just below the armpit
    pit=sh+.24*(hp-sh);w=np.clip((np.arange(len(A))-pit)/10,0,1)[:,None]
    out=I.copy();bg=backdrop(I)[:,x0:x1]
    def lay(O,m): k=np.clip(ref.blur(m.astype(np.float32),1.),0,1)[...,None];K=np.where(ref.blur(m.astype(np.float32),1.5)[...,None]>.03,O,bg);return K
    O=lay(*R[0][:2]);out[:,x0:x1]=A*(1-w[...,None])+O*w[...,None];Q=lay(*R[1][:2]);Q=A*(1-w[...,None])+Q*w[...,None]
    save(out,f'{ref.ROOT}/refs/{h}/{h}-5m.png');save(Q,f'{ref.ROOT}/refs/{h}/{h}-5r.png');import json;json.dump(dict(x0=x0,x1=x1,pit=float(pit),left=float(R[0][2]),right=float(R[1][2]),turned=bool(turned)),open(f'{ref.ROOT}/refs/{h}/{h}-5m.json','w'))
