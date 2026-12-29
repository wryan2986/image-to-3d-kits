"""the chest of a woman under a bodice, a dress, a breastplate: two soft volumes with a dip between them, instead of one plain oval trunk.
Waist, height and how far forward it reaches are measured in the rows of the trunk (z, x0, x1, y0, y1; y0 = front)."""
import numpy as np, sdf as S
def measure(R):
    R=np.asarray(R,float);R=R[np.argsort(R[:,0])];z=R[:,0];w=(R[:,2]-R[:,1])/2;H=np.ptp(z);k=np.ones(5)/5;ws=np.convolve(np.pad(w,2,'edge'),k,'valid');yf=np.convolve(np.pad(R[:,3],2,'edge'),k,'valid')
    # the waist: the narrowest place that has something wider above it, and more than a fifth of the trunk above it
    c=[i for i in range(1,len(z)) if z[-1]-z[i]>.2*H and ws[i:].max()>1.06*ws[i]];n=min(c,key=lambda i:ws[i]) if c else 0
    a=np.arange(n,len(z));wide=n+int(np.argmax(ws[n:]));top=next((i for i in range(wide,len(z)) if ws[i]<.62*ws[wide]),len(z)-1) # where the neck begins
    if z[top]-z[n]<.06: raise ValueError('the trunk is too short between waist and neck for the word `bust`')
    t=(z-z[n])/(z[top]-z[n]);line=np.interp(t,[0,1],[yf[n],yf[top]]);out=line-yf;i=np.arange(n,top+1);i=i[(t[i]>.3)&(t[i]<.72)];b=i[int(np.argmax(out[i]-.10*ws[n]*np.abs(t[i]-.5)/.2))]
    wb=min(ws[b],1.38*ws[n] if n else ws[b]);return dict(z=float(z[b]),waist=float(z[n]),neck=float(z[top]),x=float((R[b,1]+R[b,2])/2),w=float(wb),front=float(yf[b]),out=float(max(out[b],0)),deep=float((R[b,4]-R[b,3])/2),R=R)
def rows(R,m):
    """the ribs lie a little further back than the outline of the side picture, which shows the chest"""
    R=np.array(m['R']);d=float(np.clip(.7*m['out']+.10*m['w'],.12*m['w'],.42*m['w']));u=(R[:,0]-m['z'])/np.where(R[:,0]>m['z'],m['neck']-m['z'],m['z']-m['waist']);B=np.where(np.abs(u)<1,np.cos(np.clip(u,-1,1)*np.pi/2)**2,0);R[:,3]+=d*B;m['d']=d;return R
def add(shape,m,say=print):
    f,lo,hi=shape;w=m['w'];c,rx=.43*w,.57*w;up=min(1.5*rx,.8*(m['neck']-m['z']));dn=min(1.05*rx,.95*(m['z']-m['waist']));ry=float(np.clip(m['d']+.55*rx,.6*rx,min(1.05*rx,.62*m['deep'])));y=m['front']+ry
    def one(p,s):
        q=p-np.float32([m['x']+s*c,y,m['z']]);rz=np.where(q[:,2]>0,up,dn);q=q/np.stack([np.full(len(q),rx),np.full(len(q),ry),rz],1);k=np.linalg.norm(q,axis=1);return ((k-1)*min(rx,ry)).astype(np.float32)
    def g(p):
        p=np.asarray(p,np.float32);a=np.asarray(f(p),np.float32);n=(np.abs(p[:,2]-m['z'])<1.6*max(up,dn))&(a<1.2*w)
        if n.any():
            q=p[n];b=S.smin(one(q,-1),one(q,1),.15*rx);a=a.copy();a[n]=S.smin(a[n],b,.46*rx)
        return a.astype(np.float32)
    say(f"  bust: middle at {m['z']:.3f}, waist at {m['waist']:.3f}, {2*w:.3f} wide, {m['out']:.3f} in front of the line from waist to neck")
    return g,np.minimum(lo,np.float32([m['x']-w*1.05,m['front']-.02,m['z']-dn])),np.maximum(hi,np.float32([m['x']+w*1.05,y,m['z']+up]))
