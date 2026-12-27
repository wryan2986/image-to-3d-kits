"""were the numbers read from the picture at another size? Compares all boxes with where things really are"""
import json,subprocess
import numpy as np
def grey(p):
    W,H=map(int,subprocess.run(['magick','identify','-format','%w %h',p],capture_output=True,text=True).stdout.split());return np.frombuffer(subprocess.run(['magick',p,'-blur','0x1','-depth','8','gray:-'],capture_output=True).stdout,np.uint8).reshape(H,W).astype(float)
def fit(g,B):
    """moves every box onto its thing: most often the whole box was read at another scale, then its four sides are set exactly"""
    B=np.asarray(B,float);H,W=g.shape;gy,gx=np.gradient(g);E=(np.hypot(gx,gy)>5).astype(float);I=np.pad(E.cumsum(0).cumsum(1),((1,0),(1,0)))
    def dens(b):
        b=np.round(b).astype(int);l,t,r,m=np.clip(b[...,0],0,W),np.clip(b[...,1],0,H),np.clip(b[...,2],0,W),np.clip(b[...,3],0,H);return I[m,r]-I[t,r]-I[m,l]+I[t,l],np.maximum((r-l)*(m-t),1)
    def score(b): # each side: just inside is busy, just outside is empty
        w=np.maximum(5,.05*np.sqrt(np.maximum((b[...,2]-b[...,0])*(b[...,3]-b[...,1]),1)));o=0
        for side in range(4):
            sg=-1 if side<2 else 1;p,q=b.copy(),b.copy();a,z=side%2,side%2+2;p[...,a]=np.where(sg<0,b[...,a]-w,b[...,z]);p[...,z]=np.where(sg<0,b[...,a],b[...,z]+w);q[...,a]=np.where(sg<0,b[...,a],b[...,z]-w);q[...,z]=np.where(sg<0,b[...,a]+w,b[...,z])
            x,y=dens(p);u,v=dens(q);o=o+np.minimum(u/v,.12)-1.3*np.minimum(x/y,.12)
        return o
    k=np.arange(.9,1.1201,.004);al=np.stack([score(B*f) for f in k]);one=score(B);top=np.array([np.maximum(a,one).sum() for a in al])-.02*len(B)*(np.abs(k-1)>.007);f=k[top.argmax()];out=[] # one common reading error f; a box that was right without it keeps its place
    for b in B:
        S=[]
        for g,cost in((1.,.0),(f,.0)):
            c=b*g;fine=max(2,.05*np.sqrt((c[2]-c[0])*(c[3]-c[1])))
            for r in(8,4,2,1,1):
                D=np.stack(np.meshgrid(*[np.array([-r,0,r])]*4,indexing='ij'),-1).reshape(-1,4);D=D[(np.abs(c+D-b*g)<=min(fine,14)).all(1)];s=score(c+D)-.0008*np.abs(D).sum(1);c=c+D[s.argmax()]
            S.append((score(c)-.0015*np.abs(c-b*g).sum(),tuple(c)))
        out.append(max(S)[1])
    return np.array(out),float(f)
def move(J,B):
    """boxes to their new places; everything read at the thing itself goes along"""
    K=[]
    for l,n in zip(J['places'],B):
        b=np.array(l['box'],float);sx,sy=(n[2]-n[0])/(b[2]-b[0]),(n[3]-n[1])/(b[3]-b[1]);p=lambda c:[round(float(n[0]+(c[0]-b[0])*sx)),round(float(n[1]+(c[1]-b[1])*sy))];K.append(((b[0]+b[2])/2,(b[1]+b[3])/2,(n[0]+n[2])/2,(n[1]+n[3])/2));l['box']=[round(float(v)) for v in n]
        if l.get('edge'): l['edge']=[l['edge'][0],p(l['edge'][1]),p(l['edge'][2])]
        if l.get('arrow'): l['arrow']=[p(c) for c in l['arrow']]
    K=np.array(K);q=np.median(K[:,2]/K[:,0]),np.median(K[:,3]/K[:,1]) # path and ground were read from the whole picture, like most of the boxes
    if max(abs(q[0]-1),abs(q[1]-1))<.008: return
    p=lambda c:[round(c[0]*q[0]),round(c[1]*q[1])];g=J.get('ground') or {}
    for r in g.get('paths') or []: r['line']=[[*p(c),round(c[2]*q[0])] for c in r['line']]
    for k in('colour_at','flowers'):
        if g.get(k): g[k]=[p(c) for c in g[k]]
    if g.get('ends_at'): g['ends_at']=round(g['ends_at']*q[1])
    if J.get('sun'): J['sun']=[p(c) for c in J['sun']]
def text(J):
    c=json.dumps;L=[f' "look": {c(J.get("look",""))}',' "things": {\n'+',\n'.join(f'  {c(k)}: {c(t)}' for k,t in J['things'].items())+'\n }',' "places": [\n'+',\n'.join('  '+c(l) for l in J['places'])+'\n ]']+[f' {c(k)}: {c(v)}' for k,v in J.items() if k not in('look','things','places')];return '{\n'+',\n'.join(L)+'\n}\n'
