# puts all pictures of one figure into the same numbers, without anyone reading anything off them
import math,numpy as np
def resize(a,s):
    h,w=a.shape[:2];H,W=max(2,int(round(h*s))),max(2,int(round(w*s)))
    if s<1: # average first, so thin things do not flicker
        k=max(1,int(1/s));a=a[:h//k*k,:w//k*k].reshape(h//k,k,w//k,k,-1).mean((1,3));h,w=a.shape[:2]
    y,x=np.linspace(0,h-1.001,H),np.linspace(0,w-1.001,W);j,i=y.astype(int),x.astype(int);g,f=(y-j)[:,None,None],(x-i)[None,:,None];q=lambda b,c:a[np.minimum(j+b,h-1)][:,np.minimum(i+c,w-1)];return q(0,0)*(1-f)*(1-g)+q(0,1)*f*(1-g)+q(1,0)*(1-f)*g+q(1,1)*f*g
def ncc(A,t):
    """how well the small picture t fits at every place in A, -1 to 1"""
    H,W=A.shape[:2];h,w=t.shape[:2]
    if h>=H or w>=W: return None
    n=h*w*3;S=(H+h,W+w);num=0;ss=0;su=0;one=np.fft.rfft2(np.ones((h,w)),S);tm=t.mean((0,1));off=0;t=t-t.mean()
    for c in range(3):
        a=np.fft.rfft2(A[...,c],S);num=num+np.fft.irfft2(a*np.conj(np.fft.rfft2(t[...,c],S)),S);l=np.fft.irfft2(a*np.conj(one),S);off=off+abs(l/(h*w)-tm[c]);su=su+l;ss=ss+np.fft.irfft2(np.fft.rfft2(A[...,c]**2,S)*np.conj(one),S)
    v=np.maximum(ss-su**2/n,1e-3*n/1000);return (num/np.sqrt(v*(t**2).sum())-.8*off/3)[:H-h+1,:W-w+1]
def over(im): return im[...,:3]*im[...,3:4]+.87*(1-im[...,3:4])
def find(src,box,dst,scales,small=230,row=None,big=0.):
    """box (y0,y1,x0,x1) of picture src: where is it in dst? -> (fit, scale dst px per src px, y0, x0 in dst)"""
    k=small/dst.shape[0];D=resize(over(dst),k);y0,y1,x0,x1=box;P=over(src)[y0:y1,x0:x1];best=(-1,)
    def go(L):
        nonlocal best
        for s in L:
            t=resize(P,s*k)
            if min(t.shape[:2])<8: continue
            r=ncc(D,t)
            if r is None: continue
            if row is not None: y=np.arange(len(r))/k-row(s);r=np.where(abs(y)[:,None]<dst.shape[0]*.03,r,-1)
            r=r+big*math.log2(s)
            j,i=np.unravel_index(r.argmax(),r.shape)
            if r[j,i]>best[0]: best=(float(r[j,i]),s,j/k,i/k)
    go(scales)
    if best[0]>0: k=min(1.,2*k);D=resize(over(dst),k);b=best;best=(-1,);go([b[1]*q for q in np.linspace(.95,1.05,11)])
    return best
def views(im,M,n):
    """cuts a row of views apart -> list of (picture with clear background, left edge, top edge)"""
    col=M.sum(0)>1;e=np.where(~col)[0];g=[q for q in np.split(e,np.where(np.diff(e)>1)[0]+1) if len(q) and q[0]>0 and q[-1]<len(col)-1];g=sorted(sorted(g,key=len)[::-1][:n-1],key=lambda q:q[0])
    if len(g)<n-1: return None
    x=[0]+[int(q.mean()) for q in g]+[len(col)];o=[]
    for a,b in zip(x[:-1],x[1:]):
        m=M[:,a:b];y_,x_=np.where(m);y0,y1,x0,x1=y_.min(),y_.max()+1,x_.min(),x_.max()+1;c=im[y0:y1,a+x0:a+x1].copy();mm=m[y0:y1,x0:x1];c[...,3]=mm;c[~mm,:3]=1;o.append((c,a+x0,y0))
    return o
