"""wings (and fins, sails, capes) from the pictures: a thin bent sheet cut out along the outline in the side picture, with its own bones"""
import numpy as np
A=np.asarray
def inside(P,X,Z):
    """which places lie inside a closed line"""
    k=np.zeros(X.shape,bool);P=A(P,float)
    for (a,b),(c,d) in zip(P,np.roll(P,-1,0)):
        if b==d: continue
        k^=((b>Z)!=(d>Z))&(X<(c-a)*(Z-b)/(d-b)+a)
    return k
def problems(K):
    O=[]
    for i,w in enumerate(K.get('wings',[]) or []):
        n=f'wing {i+1}'
        for k in('root','wrist','tip'):
            if not isinstance(w.get(k),list) or len(w[k])!=3: O.append(f'{n}: "{k}" must be [across, up, out]: the first two from grid-side.jpg, "out" = distance from the 0 line in grid-front.jpg')
        if len(w.get('outline',[]))<5: O.append(f'{n}: "outline" needs 6 to 14 places [across, up] round the near wing, in order, from grid-side.jpg')
        if len(w.get('back',[]))!=2: O.append(f'{n}: "back" needs two places [across, up] on the line of the BACK of the body: where the back goes under the wing in front, and where it comes out behind')
        if not w.get('body'): O.append(f'{n}: "body" is missing: half the width of the BODY without wings, in metres, from grid-front.jpg')
        if not O:
            y=[p[0] for p in w['outline']];z=[p[1] for p in w['outline']];m=.12*(max(y)-min(y))
            for k in('root','wrist','tip'):
                if not(min(y)-m<=w[k][0]<=max(y)+m and min(z)-m<=w[k][1]<=max(z)+m): O.append(f'{n}: {k} {w[k][:2]} lies outside your own outline')
    return O
def hide(W,V):
    """takes the wings out of the pictures, so that the body is built and painted without them"""
    if not W: return
    from photo import grow
    s=V['side'];y,x=np.mgrid[0:s.h,0:s.w];X=s.b[0]+(x+.5)*s.px;Z=s.b[3]-(y+.5)*s.px;s.wings=[];M=s.M.copy();P=np.zeros(M.shape,bool)
    for w in W:
        k=inside(w['outline'],X,Z);up=np.cumsum(k[::-1],0)[::-1]>0;k|=grow(k,int(.03*s.w))&s.M&up&(Z>np.median(Z[k])) # an outline drawn a little too tight does not cut off the top of the wing
        s.wings.append(k&s.M);(a,b),(c,d)=sorted(w['back']);line=b+(d-b)*np.clip((X-a)/max(c-a,1e-6),0,1);M&=~(k&((Z>line)|(X<a)|(X>c)));P|=k
    for w in W:
        if w.get('far'): k=inside(w['far'],X,Z)&~P;M&=~k;P|=k # the wing of the other side
    s.M0=s.M;s.M=M;s.paint=M&~P;V.pop('top',None)
    for n in('front','back'):
        if n in V:
            f=V[n];y,x=np.mgrid[0:f.h,0:f.w];X=np.abs(f.b[0]+(x+.5)*f.px);Z=f.b[3]-(y+.5)*f.px
            for w in W: z=[p[1] for p in w['outline']];f.M=f.M&~((X>w['body'])&(Z>min(z))&(Z<max(max(z),w['wrist'][1])+.02))
def chains(W,L):
    """the bones: root, wrist, tip"""
    O=[]
    for i,w in enumerate(W or []):
        P=A([w['root'],w['wrist'],w['tip']],float);P=np.stack([P[:,2],P[:,0],P[:,1]],1);d=P[1:]-P[:-1];Q=[P[0],P[1],P[1]+d[1]*.5,P[2]];l=np.linalg.norm(d,axis=1).sum()
        O.append(dict(name='wing' if len(W)==1 else f'wing {i+1}',type='wing',on='spine',mirror=True,skin=False,sheet=i,points=[[round(float(c),3) for c in q]+[round(.02*l,4)]*2 for q in Q]))
    return O
def sheet(w,V,i,v,size,n=110):
    """the wing of the left side: places, faces, places in the picture"""
    from photo import blur
    s=V['side'];M=s.wings[i];y,x=np.where(M);a0,a1=s.b[0]+x.min()*s.px,s.b[0]+(x.max()+1)*s.px;c0,c1=s.b[3]-(y.max()+1)*s.px,s.b[3]-y.min()*s.px;h=max(a1-a0,c1-c0)/n;F=blur(M.astype(np.float32),max(2,.55*h/s.px));look=lambda p:s.look(F,p[:,0],p[:,1])
    gx=np.arange(a0-h,a1+2*h,h);gz=np.arange(c0-h,c1+2*h,h);X,Z=np.meshgrid(gx,gz,indexing='ij');p=np.stack([X.ravel(),Z.ravel()],1);id_=np.arange(len(p)).reshape(X.shape);c=np.stack([(X[:-1,:-1]+h/2).ravel(),(Z[:-1,:-1]+h/2).ravel()],1);on=(look(c)>.45).reshape(X.shape[0]-1,-1)
    import collections
    seen=np.zeros(on.shape,int);best=(0,0);k=0 # only the largest piece
    for st in np.argwhere(on):
        if seen[tuple(st)]: continue
        k+=1;q=collections.deque([tuple(st)]);seen[tuple(st)]=k;m=0
        while q:
            u=q.popleft();m+=1
            for d in((1,0),(-1,0),(0,1),(0,-1)):
                t=(u[0]+d[0],u[1]+d[1])
                if 0<=t[0]<on.shape[0] and 0<=t[1]<on.shape[1] and on[t] and not seen[t]: seen[t]=k;q.append(t)
        best=max(best,(m,k))
    on=seen==best[1];f=np.stack([id_[:-1,:-1][on],id_[1:,:-1][on],id_[1:,1:][on],id_[:-1,1:][on]],1);u,f=np.unique(f,return_inverse=True);f=f.reshape(-1,4);p=p[u]
    E=np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,3]],f[:,[3,0]]]),1);ue,ct=np.unique(E,axis=0,return_counts=True);rim=np.zeros(len(p),bool);be=ue[ct==1];rim[be.ravel()]=True;e=.5*h
    for _ in range(6): # the rim slides onto the true outline
        g=np.stack([look(p+[e,0])-look(p-[e,0]),look(p+[0,e])-look(p-[0,e])],1)/(2*e);p=p+(np.clip((.5-look(p))/np.maximum((g*g).sum(1),(.15/h)**2),-h*h*4,h*h*4)[:,None]*g*rim[:,None])*.7
        nb=np.zeros_like(p);nc=np.zeros(len(p));[(np.add.at(nb,be[:,a],p[be[:,b]]),np.add.at(nc,be[:,a],1)) for a,b in((0,1),(1,0))];p=np.where(rim[:,None],p*.75+.25*nb/np.maximum(nc,1)[:,None],p)
    nb=np.zeros_like(p)
    for _ in range(8): # and the inside spreads evenly
        nb=np.zeros_like(p);nc=np.zeros(len(p));[(np.add.at(nb,ue[:,a],p[ue[:,b]]),np.add.at(nc,ue[:,a],1)) for a,b in((0,1),(1,0))];p=np.where(rim[:,None],p,nb/np.maximum(nc,1)[:,None])
    # how far out: as far as the nearest part of the arm, softly blended, and never inside the body
    R=A([w['root'],w['wrist'],w['tip']],float);l=np.ptp(A(w['outline'],float),axis=0).max();ch=np.vstack([R[0]+(R[1]-R[0])*np.linspace(0,1,20)[:,None],R[1]+(R[2]-R[1])*np.linspace(0,1,30)[1:,None]]);d_=np.hypot(p[:,None,0]-ch[None,:,0],p[:,None,1]-ch[None,:,1]);wt=np.exp(-(d_-d_.min(1,keepdims=True))/(.10*l));out=(wt*ch[None,:,2]).sum(1)/wt.sum(1);out=np.clip(out,0,R[:,2].max()*1.25+.02*l)
    q=.012*size;b=v[v[:,0]>0];lo=b[:,1:].min(0)-3*q;n2=np.ceil((b[:,1:].max(0)-lo)/q).astype(int)+4;H=np.zeros(n2);ij=((b[:,1:]-lo)/q).astype(int);np.maximum.at(H,(ij[:,0],ij[:,1]),b[:,0]);H=np.max([np.roll(np.roll(H,a,0),c,1) for a in(-1,0,1) for c in(-1,0,1)],0);ij=np.clip(((p-lo)/q).astype(int),0,n2-1);free=H[ij[:,0],ij[:,1]]+.012*size;rt=np.hypot(*(p-R[0,:2]).T)/l;out=np.maximum(out,free*(rt>.12)+(free-.03*size)*(rt<=.12));raw=out.copy()
    for _ in range(40): t=np.zeros(len(p));[np.add.at(t,ue[:,a],out[ue[:,b]]) for a,b in((0,1),(1,0))];out=np.maximum(t/np.maximum(nc,1),raw-.006*size)
    # a little thickness, thin at the rim
    D=np.full(len(p),9e9);r=p[rim]
    for c in np.array_split(np.arange(len(p)),max(1,len(p)//2000)): D[c]=np.sqrt(((p[c][:,None]-r[None])**2).sum(2).min(1))
    T=.010*l*np.clip(D/(.05*l),0,1)**.5;N=len(p);P=np.c_[out,p];top,bot=P+np.c_[T,T*0,T*0],P-np.c_[T,T*0,T*0];ix=np.full(N,-1);ix[~rim]=N+np.arange((~rim).sum());ix[rim]=np.where(rim)[0];vv=np.vstack([top,bot[~rim]]);uv=np.vstack([p,p[~rim]]);uv=np.stack([(uv[:,0]-s.b[0])/(s.b[1]-s.b[0]),(uv[:,1]-s.b[2])/(s.b[3]-s.b[2])],1);return vv,np.vstack([f,ix[f][:,::-1]]),uv
def bones(l,B,v,spine):
    """each place follows the nearest wing bones, soft at the joints"""
    J=A([b.a for b in l.bones]+[l.bones[-1].b]);n=len(l.bones);d=[]
    for a,b in zip(J[:-1],J[1:]): t=np.clip((v-a)@(b-a)/max((b-a)@(b-a),1e-9),0,1);d.append(np.linalg.norm(v-a-t[:,None]*(b-a),axis=1))
    d=A(d).T;L=np.linalg.norm(np.diff(J,axis=0),axis=1).sum();w=np.exp(-(d-d.min(1,keepdims=True))/(.07*L));w/=w.sum(1,keepdims=True);return np.tile([b.id for b in l.bones],(len(v),1)),w
