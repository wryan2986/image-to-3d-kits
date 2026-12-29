"""strings of beads: pearls, rivets in a row, a rosary, berries on a wire, a string of lights. The item is a thin line on the maps; equal round balls that touch each other are threaded along it, each one lying on what the string lies on."""
import numpy as np
import sdf as S, rods as RO
A=RO.A
def along(P,step):
    """places at equal distances along a line"""
    l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];n=max(int(round(l[-1]/step)),1);g=np.linspace(0,l[-1],n+1);return np.stack([np.interp(g,l,P[:,k]) for k in range(P.shape[1])],1)
def thick(I,it,W,half):
    """half the width of the string: the middle value over all of it, in all pictures"""
    r=[np.repeat(np.median(l['r']),max(len(l['P']),1)) for v in W for l in RO.lines(I,it,v,half if v!='side' else '')]
    return float(np.median(np.concatenate(r))) if r else None
def joined(runs,Q,f0,r,lo,hi,far=.3):
    """the pictures do not quite agree on the height of a string: short bits from the side picture go, and ends that point at each other are joined over the surface"""
    big=max([len(c) for _,c in runs] or [0])
    if big<8: return Q
    keep=[(v,np.array(c)) for v,c in runs if len(c)>=(8 if v=='side' else 3)];Q=[x for _,c in keep for x in c];E=[]
    for n,(v,c) in enumerate(keep):
        m=min(4,len(c)-1)
        for a,b in((0,m),(-1,-1-m)):
            w=c[a]-c[b] if m else np.zeros(3);E.append((n,c[a],w/(np.linalg.norm(w)+1e-9)))
    P=[]
    for i in range(len(E)):
        for j in range(i+1,len(E)):
            if E[i][0]==E[j][0]: continue
            g=E[j][1]-E[i][1];l=np.linalg.norm(g)
            if not 2.3*r<l<far: continue
            g=g/l;a,b=E[i][2]@g,-(E[j][2]@g)
            if min(a,b)>(-.05 if l<.07 else .35 if l<.12 else .6): P.append((l*(2.4-a-b),i,j))
    used=set()
    for _,i,j in sorted(P):
        if i in used or j in used: continue
        used|={i,j};a,b=E[i][1],E[j][1];n=max(int(round(np.linalg.norm(b-a)/(1.96*r))),2);X=A(a[None]+(b-a)[None]*(np.arange(1,n)/n)[:,None])
        for _ in range(9): # onto the surface, half a bead out of it
            d=np.asarray(f0(X),float);N=np.stack([np.asarray(f0(A(X+np.eye(3)[k]*.004)))-np.asarray(f0(A(X-np.eye(3)[k]*.004))) for k in range(3)],1);N/=np.linalg.norm(N,axis=1)[:,None]+1e-9;X=A(X-N*np.clip(d-r*.55,-.03,.03)[:,None])
        Q+=[x for x in np.asarray(X,float) if np.min(np.linalg.norm(np.array(Q)-x,axis=1))>1.5*r]
    return Q
def build(s,q):
    I=s.pics;it,half=q['item'],q.get('half','');W=RO.views(I);f0,lo,hi=s.on(q['on']);r=q.get('r') or thick(I,it,W,half)
    if not r: raise ValueError(f'"{it}" is on none of the maps')
    r=float(np.clip(r,.0045,.05));Q=[];lost=0;runs=[]
    def ok_(c): return not Q or np.min(np.linalg.norm(np.array(Q)-c,axis=1))>1.5*r
    def bare(v,x):
        V=W.get(v)
        if V is None or it not in V.num: return False
        u=np.asarray(V.u(np.arange(V.w)));z=np.asarray(V.z(np.arange(V.h)));i=int(np.argmin(np.abs(u-x[0])));j=int(np.argmin(np.abs(z-x[2])));n=max(1,int(round(1.2*r/abs(u[1]-u[0]))))
        K=V.L[max(j-n,0):j+n+1,max(i-n,0):i+n+1];return V.L[j,i] in [V.num[a] for a in np.atleast_1d(q['on']) if a in V.num] and not (K==V.num[it]).any()
    for v in('front','back','side'):
        if v not in W: continue
        for l in RO.lines(I,it,v,half if v!='side' else ''):
            P=np.asarray(l['P'],float)
            if len(P)<2: continue
            G=along(P,1.96*r);sides=(1,) if v!='side' else (1,-1) # what the side picture shows is on the other side as well
            for sg in sides:
                if v=='side': o=A(np.c_[np.full(len(G),(hi[0]+.3) if sg>0 else lo[0]-.3),G]);d=A([[-sg,0,0]])
                else: f_=v=='front';o=A(np.c_[G[:,0],np.full(len(G),lo[1]-.3 if f_ else hi[1]+.3),G[:,1]]);d=A([[0,1 if f_ else -1,0]])
                X,hit=S.cast(f0,o,np.repeat(d,len(o),0));X=np.asarray(X,float);hit=np.asarray(hit)
                if not hit.any(): lost+=len(G);continue
                e=.004;N=np.stack([np.asarray(f0(A(X+np.eye(3)[k]*e)))-np.asarray(f0(A(X-np.eye(3)[k]*e))) for k in range(3)],1);N/=np.linalg.norm(N,axis=1)[:,None]+1e-9;look=-(N@d[0]);j=np.flatnonzero(hit)
                last=-9
                for i in range(len(G)):
                    if hit[i]:
                        if look[i]<(.2 if v!='side' else .6): continue # seen at a slant: another picture shows it better
                        if v=='side' and abs(N[i][1])>.3 and bare('front' if N[i][1]<0 else 'back',X[i]): continue # the front or back picture sees this very place, and there is no bead
                        c=X[i]+N[i]*r*.55
                    else: # it hangs free beside the thing: as deep as the nearest bead that lies on it
                        k=j[np.argmin(np.abs(j-i))]
                        if v=='side' or np.linalg.norm(G[i]-G[k])>.12: lost+=1;continue
                        c=np.array([o[i][0],X[k][1]+N[k][1]*r*.55,o[i][2]],float)
                    if ok_(c):
                        Q.append(c)
                        if last!=i-1: runs.append((v,[]))
                        runs[-1][1].append(c);last=i
    if not Q: raise ValueError(f'"{it}": none of its beads lies on {q["on"]}')
    Q=joined(runs,Q,f0,r,lo,hi)
    Q=np.array(Q,np.float32);print(f'  {it}: {len(Q)} beads {2*r:.3f} thick'+(f', {lost} hang where nothing is' if lost else ''),flush=True)
    c0,c1=Q.min(0)-r-.004,Q.max(0)+r+.004;cell=4*r;H={} # only the beads near a place count there
    for i,k in enumerate(np.floor((Q-c0)/cell).astype(int)): H.setdefault(tuple(k),[]).append(i)
    n_=np.floor((c1-c0)/cell).astype(int)+2;F=np.full((*n_,0),0) if False else None;near={}
    for k,I_ in H.items():
        for a in(-1,0,1):
            for b in(-1,0,1):
                for c in(-1,0,1): near.setdefault((k[0]+a,k[1]+b,k[2]+c),[]).extend(I_)
    def f(p):
        p=np.asarray(p,np.float32);o=np.full(len(p),2.5*r,np.float32);k=np.floor((p-c0)/cell).astype(np.int64)+2;m=n_+6;key=(k[:,0]*m[1]+k[:,1])*m[2]+k[:,2];ok=((k>=0)&(k<m)).all(1);key=np.where(ok,key,-1);s_=np.argsort(key,kind='stable');ks=key[s_];u,a=np.unique(ks,return_index=True);b=np.r_[a[1:],len(ks)]
        D={((x+2)*m[1]+y+2)*m[2]+z+2:v for (x,y,z),v in near.items()}
        for h,a_,b_ in zip(u,a,b):
            if h in D: j=s_[a_:b_];o[j]=np.minimum(o[j],np.sqrt(((p[j][:,None]-Q[D[h]][None])**2).sum(2).min(1))-r)
        return o
    return f,A(c0),A(c1)
