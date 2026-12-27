import json,numpy as np
import os as _os;D=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))+'/mpfb/rigs/standard/'
def rot(a,b):
    a=a/np.linalg.norm(a);b=b/np.linalg.norm(b);v=np.cross(a,b);c=a@b;K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]);return np.eye(3)+K+K@K/(1+c)
def axis(v,t):
    v=v/np.linalg.norm(v);K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]);return np.eye(3)+np.sin(t)*K+(1-np.cos(t))*K@K
from mathutils import Vector
from mathutils.kdtree import KDTree
def pose(o,f,want):
    rig=json.load(open(D+'rig.game_engine.json'));rig=rig.get('bones',rig);W=json.load(open(D+'weights.game_engine.json'))['weights']
    cube={}
    for g,a,_ in f:
        if g.startswith('joint-'): cube.setdefault(g,set()).update(a)
    J={};Tl={}
    for b,i in rig.items():
        for k,d in(('head',J),('tail',Tl)):
            q=i[k]; d[b]=o[list(cube[q['cube_name']])].mean(0) if q.get('cube_name') in cube else o[q['vertex_indices']].mean(0) if q.get('vertex_indices') else o[q['vertex_index']] if 'vertex_index' in q else None
    M={}
    def par(b): p=rig[b]['parent'];return M.get(p,(np.eye(3),np.zeros(3)))
    def put(b,R): # rotation R applied (world) after the parent's motion, about the joint
        A,t=par(b);h=A@J[b]+t;M[b]=(R@A,h-R@A@J[b])
    order=['clavicle','upperarm','lowerarm','hand']
    for s,w in want.items():
        for b,k in(('upperarm','u'),('lowerarm','l'),('hand','h')):
            b=f'{b}_{s}';A,_=par(b);cur=A@((J['middle_01_'+s] if k=='h' else Tl[b])-J[b]);put(b,rot(cur,np.array(w[k],float)))
        if w.get('palm') is not None: # turn the palm down, sharing the twist with the forearm
            hR=M['hand_'+s][0];fd=hR@(J['middle_01_'+s]-J['hand_'+s]);fd/=np.linalg.norm(fd);acr=hR@(J['index_01_'+s]-J['pinky_01_'+s]);acr-=fd*(acr@fd);acr/=np.linalg.norm(acr);tg=np.array(w['palm'],float);tg-=fd*(tg@fd);tg/=np.linalg.norm(tg)
            an=np.arctan2(np.cross(acr,tg)@fd,acr@tg);print('TWIST',np.degrees(an));A,t=M['lowerarm_'+s];dv=A@(Tl['lowerarm_'+s]-J['lowerarm_'+s]);h0=A@J['lowerarm_'+s]+t;Rt=axis(dv,an*.5);M['lowerarm_'+s]=(Rt@A,h0-Rt@A@J['lowerarm_'+s])
            A,_=par('hand_'+s);cur=A@(J['middle_01_'+s]-J['hand_'+s]);put('hand_'+s,rot(cur,np.array(w['h'],float)));hR=M['hand_'+s][0];acr=hR@(J['index_01_'+s]-J['pinky_01_'+s]);acr-=fd*(acr@fd);acr/=np.linalg.norm(acr);an=np.arctan2(np.cross(acr,tg)@fd,acr@tg)
            A,_=par('hand_'+s);put('hand_'+s,axis(fd,an)@rot(cur,np.array(w['h'],float)))
        hR=M['hand_'+s][0];acr=hR@(J['index_01_'+s]-J['pinky_01_'+s]);
        fd=hR@(J['middle_01_'+s]-J['hand_'+s]);pal=np.cross(fd,acr);
        # palm faces the body on both sides
        for fi in('index','middle','ring','pinky'):
            for n,(ang) in enumerate(w['curl']):
                b=f'{fi}_0{n+1}_{s}';A,_=par(b);sg=1 if s=='l' else -1
                put(b,axis(acr,-np.radians(ang*(1+.08*'imrp'.index(fi[0])))*sg))
        for n in range(3):
            b=f'thumb_0{n+1}_{s}';put(b,axis(acr,np.radians(-6)*(1 if s=='l' else -1)))
    out=np.zeros_like(o);tw=np.zeros(len(o));names=set(W)
    for b,l in W.items():
        if not l: continue
        i=np.array([x[0] for x in l]);k=np.array([x[1] for x in l]);p=b
        while p and p not in M: p=rig[p]['parent'] if p in rig else ''
        A,t=M.get(p,(np.eye(3),np.zeros(3)));out[i]+=(o[i]@A.T+t)*k[:,None];tw[i]+=k
    r=tw>1e-4;res=o.copy();res[r]=out[r]/tw[r][:,None]
    P={}
    for b in rig:
        p=b
        while p and p not in M: p=rig[p]['parent'] if p in rig else ''
        A,t=M.get(p,(np.eye(3),np.zeros(3)))
        if J[b] is not None: P[b]=A@J[b]+t
        if Tl[b] is not None: P[b+'.tail']=A@Tl[b]+t
    names=[b for b in W if W[b]];mats=[]
    for b in names:
        p=b
        while p and p not in M: p=rig[p]['parent'] if p in rig else ''
        mats.append(M.get(p,(np.eye(3),np.zeros(3))))
    n=len(o);WT=np.zeros((n,len(names)),np.float32)
    for k,b in enumerate(names):
        for i,w in W[b]: WT[i,k]=w
    WT/=np.maximum(WT.sum(1),1e-6)[:,None];bv=sorted({i for g,a,_ in f if g=='body' for i in a});kd=KDTree(len(bv));[kd.insert(Vector(o[i]),i) for i in bv];kd.balance();RA=np.array([m[0] for m in mats]);RT=np.array([m[1] for m in mats])
    aw=WT[:,[i for i,b in enumerate(names) if any(q in b for q in('upperarm','lowerarm','hand','index','middle','ring','pinky','thumb'))]].sum(1);bt=[i for i in bv if aw[i]<.25];kt=KDTree(len(bt));[kt.insert(Vector(o[i]),i) for i in bt];kt.balance()
    def MOVE(X,only=None):
        """carry any points of the rest pose along with the skin nearest to them"""
        X=np.asarray(X,float);w=np.zeros((len(X),len(names)))
        for i,x in enumerate(X):
            q=(kt if only=='torso' else kd).find_n(Vector(x),6);d=np.array([1/(a[2]+.003)**2 for a in q]);w[i]=(WT[[a[1] for a in q]]*d[:,None]).sum(0)/d.sum()
        if only and only!='torso': w[:]=0;w[:,names.index(only)]=1
        return np.einsum('nk,kij,nj->ni',w,RA,X)+w@RT
    return res,P,MOVE
