"""Pieces of a figure -> light meshes for games, with their own flat pictures (colour, normal, roughness/metal), and the finished GLB. The GLB is written here, not by Blender, so every number in it is known."""
import re,bpy,numpy as np,math,os,json,time,struct,subprocess
import sdf as S,look as L
from sdf import A,norm
def tri(q): return np.concatenate([q[:,[0,1,2]],q[:,[0,2,3]]])
def arr(o):
    """points, three-sided faces, colour of an object after its modifiers"""
    dg=bpy.context.evaluated_depsgraph_get();e=o.evaluated_get(dg);m=e.to_mesh();m.calc_loop_triangles();v=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get('co',v);f=np.empty(len(m.loop_triangles)*3,np.int32);m.loop_triangles.foreach_get('vertices',f);c=np.zeros(len(m.vertices)*4,np.float32);a=m.attributes.get('Col');a and a.data.foreach_get('color',c);e.to_mesh_clear();return v.reshape(-1,3),f.reshape(-1,3),c.reshape(-1,4)
def area(v,f): return float(np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1).sum()/2)
def buried(F,U,v,n,sc):
    """places that lie under a layer worn over this piece, and the inner side of such a layer: nobody ever sees them"""
    o=np.zeros(len(v),bool);names=lambda W:{n_ for c in W.q['shapes'] for k in('on','over') if c.get(k) for n_ in([c[k]] if isinstance(c[k],str) else c[k]) if n_!='self'}
    mine=names(U)
    for W in F.P:
        if W is U or not(U.name in names(W) or W.name in mine): continue
        if W.name in mine and U.q['shapes'][0].get('type') not in('wear','strap'): continue
        d=S.many(W,v+n*.012*sc);e=S.many(W,v+n*.030*sc);o|=(d<-.001)|(e<-.004*sc)&(d<.012*sc)
    if U.q['shapes'][0].get('type')=='wear' and mine: # cloth and its lining made over the same form: where they touch, both sides are inside
        for W in F.P:
            if W is not U and W.q['shapes'][0].get('type')=='wear' and names(W)&mine: o|=S.many(W,v)<-.0004*sc
    if re.match('(left_?|right_?|l_|r_)?(hand|glove|wrist|forearm|arm)',U.name): # the part of an arm that is deep inside its sleeve
        for W in F.P:
            if re.match('(upper|fore)?_?sleeve',W.name) and W.name.endswith(' R')==U.name.endswith(' R'): o|=S.many(W,v)<-.022*sc
    H=[W for W in F.P if any(F.F[m].q.get('hidden') for m in names(W) if m in F.F)] # what hangs over the hips hides the upper legs
    if H and not mine and U not in H:
        z0,z1=min(W.lo[2] for W in H),max(W.hi[2] for W in H);g=np.where((v[:,2]>z0+.55*(z1-z0))&(v[:,2]<z1)&(n[:,2]<.8))[0];big=[W for W in H if np.ptp(W.hi[:2]-W.lo[:2])+float((W.hi-W.lo).max())>.45*sc]
        if len(g) and np.ptp(v[:,2])<1.2*sc and (U.lo[2]<z0+.2*(z1-z0)):
            for t in np.linspace(.015,.12,8)*sc:
                for W in big: o[g]|=S.many(W,v[g]+n[g]*t)<0
    return o
def grow(f,o,k):
    """takes away k rings of a selection"""
    for _ in range(k): b=~o[f].all(1);o=o.copy();o[f[b].ravel()]=False
    return o
def share(P,total,head):
    """how many faces each piece may have: by size, small things and the head get more than their share"""
    w=np.array([(p['area']**.65)*(2.2 if p['z']>head else 1.)*(1.4 if p['hand'] else 1.)*(2.4 if sum(9 if c.get('type')=='locks' else c.get('type')=='rope' for c in p['U'].q['shapes'])>3 else 1.) for p in P]);n=w/w.sum()*total
    for _ in range(12):
        n=np.clip(n,90,[p['faces'] for p in P]);r=total-n.sum()
        if abs(r)<total*.01: break
        free=(n>90)&(n<[p['faces'] for p in P]);n[free]+=r*w[free]/w[free].sum()
    return n.astype(int)
def cubes(F,U,fine=True):
    """a piece made only of boxes of cubes: drawn straight from the numbers, flat faces, one small slope at every edge and seam. None: it is made of other things too"""
    import make as K
    Q=[]
    for c in U.q['shapes']:
        if c.get('type')!='blocks' or c.get('op','add')!='add' or set(c)&{'k','at','soft'}: return None
        Q+=[c]+([K.mirrored(c)] if c.get('mirror') else [])
    Vs=[];Fs=[];Ns=[];n0=0;import bones as B_;limb=lambda n:bool(B_.ARM.search(re.sub(r'( R)?( \d+)?$','',n)) or re.match('thigh|knee|shin|boot|toe|sole|shoe|foot|hip|leg|calf',n));near=[W for W in F.P if W is U or not(limb(W.name) or limb(U.name)) and (W.lo<U.hi+.01).all() and (W.hi+.01>U.lo).all()];every=lambda p:np.min([S.many(W,p) for W in near],0)
    for q in Q:
        a,b=np.minimum(q['from'],q['to']).astype(float),np.maximum(q['from'],q['to']).astype(float);c=(a+b)/2;cell=q.get('cell',.0628);n=q.get('count') or [max(1,round(float(w)/cell)) for w in b-a];r=q.get('round',.006);Ro=np.asarray(S.turnm(q['turn']),float) if 'turn' in q else np.eye(3);le=np.r_[q.get('lean',[0,0]),0.].astype(float);le[0]*=1. if q['from'][0]<=q['to'][0] else -1.;h=b[2]-a[2]
        E=[np.asarray(sorted([a[i],*(q.get('lines',{}).get('xyz'[i]) or np.linspace(a[i],b[i],n[i]+1)[1:-1]),b[i]]),float)-c[i] for i in range(3)]
        if not fine: E=[e[[0,-1]] for e in E]
        def axis(e): # place, how far in at the rim, seam?
            t=[(e[0],1,1)]
            for k in range(len(e)-1): t+=[(e[k]+r,0,0),(e[k+1]-r,0,0),(e[k+1],-1 if k==len(e)-2 else 0,1)]
            return np.array([x[0] for x in t]),np.array([x[1] for x in t]),np.array([x[2] for x in t],bool)
        for i in range(3):
            j,k=(i+1)%3,(i+2)%3;ej,rj,sj=axis(E[j]);ek,rk,sk=axis(E[k]);J,K_=len(ej),len(ek);RJ,SJ=rj[:,None]*np.ones(K_),sj[:,None]&np.ones(K_,bool);RK,SK=rk[None]*np.ones((J,1)),sk[None]&np.ones((J,1),bool);sm=(SJ&(RJ==0))|(SK&(RK==0));rim=(RJ!=0)|(RK!=0);dp=np.where(sm,.7*r,np.where(rim,.293*r,0.));pj=ej[:,None]+RJ*dp;pk=ek[None]+RK*dp
            for g in(1,-1):
                u=np.zeros((J,K_,3));u[...,j]=pj;u[...,k]=pk;u[...,i]=g*(max(-E[i][0],E[i][-1])-dp);nn=np.zeros((J,K_,3));nn[...,i]=g;nn[...,j]=-RJ;nn[...,k]=-RK;nn/=np.linalg.norm(nn,axis=-1,keepdims=True);I=np.arange(J*K_).reshape(J,K_);f=np.stack([I[:-1,:-1],I[1:,:-1],I[1:,1:],I[:-1,1:]],-1).reshape(-1,4);f=f if g>0 else f[:,::-1]
                u=u.reshape(-1,3);nn=nn.reshape(-1,3);u=u+np.outer(u[:,2]/h,le);p=u@Ro.T+c;nn=nn@Ro.T;m=p[f].mean(1)+nn[f].mean(1)*.003;cor=(p[f]*.96+p[f].mean(1,keepdims=True)*.04+nn[f]*.003).reshape(-1,3);hid=(every(A(m))<0)&(every(A(cor)).reshape(-1,4)<0).all(1);f=f[~hid]
                if not len(f): continue
                w=np.unique(f);ix=np.full(len(p),-1);ix[w]=np.arange(len(w));Vs.append(p[w]);Ns.append(nn[w]);Fs.append(ix[f]+n0);n0+=len(w)
    if not Vs: return None
    return np.concatenate(Vs).astype(np.float32),np.concatenate(Fs),np.concatenate(Ns).astype(np.float32)
def near_colour(o,v):
    from mathutils.kdtree import KDTree
    me=o.data;V=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',V);V=V.reshape(-1,3);C=np.empty(len(V)*4,np.float32);me.color_attributes['Col'].data.foreach_get('color',C);g=np.arange(0,len(V),max(1,len(V)//20000));t=KDTree(len(g));[t.insert(V[i],int(i)) for i in g];t.balance();return C.reshape(-1,4)[[t.find(q)[1] for q in v]]
def unseen(O):
    """what no eye outside can see: from many places of every piece rays go out in all directions"""
    from mathutils.bvhtree import BVHTree
    V=[];Q=[];o_=[];at=0
    for U,o in O:
        me=o.data;v=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',v);n=np.empty(len(v),np.float32);me.vertices.foreach_get('normal',n);q=np.empty(len(me.loops),np.int32);me.loops.foreach_get('vertex_index',q);V.append(v.reshape(-1,3));Q.append(q.reshape(-1,4)+at);o_.append(n.reshape(-1,3));at+=len(v)//3
    t=BVHTree.FromPolygons(np.concatenate(V).tolist(),np.concatenate(Q).tolist());k=np.arange(60)+.5;ph=np.arccos(1-2*k/60);th=np.pi*(1+5**.5)*k;D=np.stack([np.cos(th)*np.sin(ph),np.sin(th)*np.sin(ph),np.cos(ph)],1);R=[]
    from mathutils.kdtree import KDTree
    for v,n in zip(V,o_):
        g=np.arange(0,len(v),max(1,len(v)//1500));K=KDTree(len(g));H=np.zeros(len(g),bool)
        for i,j in enumerate(g):
            K.insert(v[j],i);p=v[j]+n[j]*.0025;H[i]=all(t.ray_cast(p.tolist(),d.tolist())[0] is not None for d in D[D@n[j]>.05])
        K.balance();N=n[g]
        def dark(p,m): # only places that look the same way count: the other side of thin cloth is close, but hidden
            c=[i for _,i,_ in K.find_n(p,16)];c=[i for i,s in zip(c,N[c]@m) if s>.3][:4];return len(c)>2 and all(H[i] for i in c)
        R.append(np.array([dark(p,m) for p,m in zip(v.tolist(),n)]) if H.any() else np.zeros(len(v),bool))
    return R
def facing(o,p,e):
    """the full piece's own normals at free places; on thin cloth those of the right side"""
    from mathutils.kdtree import KDTree
    me=o.data;v=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',v);v=v.reshape(-1,3);n=np.empty(v.size,np.float32);me.vertices.foreach_get('normal',n);n=n.reshape(-1,3);K=KDTree(len(v));[K.insert(q,i) for i,q in enumerate(v.tolist())];K.balance();r=np.empty_like(p)
    for i,(q,d) in enumerate(zip(p.tolist(),e)):
        c=[j for _,j,_ in K.find_n(q,12)];s=n[c]@d;r[i]=n[c[int(np.argmax(s>.2))]] if (s>.2).any() else d
    return r
def lighten(F,O,total,head,hands=()):
    """the light pieces; what is made of cubes is drawn, the rest is thinned"""
    B={}
    for fine in(True,False):
        B={}
        for U,o in O:
            q=cubes(F,U,fine) if any(c.get('type')=='blocks' for c in U.q['shapes']) else None
            if q: B[U.name]=q
        if sum(len(q[1])*2 for q in B.values())<=total*1.05 or not B: break
    if not B: return thin(F,O,total,head,hands)
    rest=[(U,o) for U,o in O if U.name not in B];T={r['name']:r for r in (thin(F,rest,max(4000,min(total-sum(len(q[1])*2 for q in B.values()),3000*len(rest))),head,hands) if rest else [])};R=[]
    for U,o in O:
        if U.name in T: R.append(T[U.name])
        elif U.name in B: v,f,n=B[U.name];R.append(dict(name=U.name,v=v,f=tri(f).astype(np.int32),c=near_colour(o,v),n=n,material=U.q['material'],gone=0.,cubes=True))
    return R
def thin(F,O,total,head,hands=()):
    """a lighter copy of every piece, without what is never seen"""
    sc=F.js.get('scale',2.)/2;I=[]
    new=hasattr(F,'map')
    if new and not hasattr(F,'dark'): F.dark={o.name:h for (_,o),h in zip(O,unseen(O))}
    for U,o in O:
        me=o.data;v=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',v);v=v.reshape(-1,3);q=np.empty(len(me.loops),np.int32);me.loops.foreach_get('vertex_index',q);q=q.reshape(-1,4);n=None if new else S.many(lambda p:S.grad(U,p,.003),v);b=grow(q,F.dark[o.name] if new else buried(F,U,v,n,sc),4);k=~b[q].all(1);f=q[k];I.append(dict(U=U,o=o,v=v,q=f,gone=1-k.mean(),area=area(v,tri(f)) if len(f) else 0.,z=float(v[:,2].mean()),hand=U.name in hands,faces=len(f)*2))
    I=[i for i in I if len(i['q'])];T=share(I,total,head);R=[]
    for i,t in zip(I,T):
        u=np.unique(i['q']);ix=np.full(len(i['v']),-1);ix[u]=np.arange(len(u));me=bpy.data.meshes.new('l');q=ix[i['q']];me.vertices.add(len(u));me.vertices.foreach_set('co',i['v'][u].ravel());me.loops.add(q.size);me.loops.foreach_set('vertex_index',q.ravel().astype(np.int32));me.polygons.add(len(q));me.polygons.foreach_set('loop_start',np.arange(len(q),dtype=np.int32)*4);me.update(calc_edges=True)
        C=np.empty(len(i['v'])*4,np.float32);i['o'].data.color_attributes['Col'].data.foreach_get('color',C);c=me.color_attributes.new('Col','FLOAT_COLOR','POINT');c.data.foreach_set('color',C.reshape(-1,4)[u].ravel());o=bpy.data.objects.new('l',me);bpy.context.scene.collection.objects.link(o);m=o.modifiers.new('d','DECIMATE');m.ratio=min(1.,t/(2*len(q)));m.use_collapse_triangulate=True
        for _ in range(4): # thin locks can turn inside out when they lose too many faces: then this piece keeps more
            v,f,c=arr(o);e=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);a_=np.linalg.norm(e,axis=1)+1e-12;
            if new: g=None;break
            g=norm(S.many(lambda p:S.grad(i['U'],p,.004),v[f].mean(1).astype(np.float32)));bad=float(a_[((e/a_[:,None])*g).sum(1)<-.3].sum()/a_.sum())
            if bad<.004 or m.ratio>=1: break
            m.ratio=min(1.,m.ratio*1.5);bpy.context.view_layer.update()
        if not new: w=((e/a_[:,None])*g).sum(1)<-.05;f=np.where(w[:,None],f[:,::-1],f) # the last few folded faces look outward again, or they are holes
        bpy.data.objects.remove(o);bpy.data.meshes.remove(me)
        if new: vn=np.zeros_like(v);[np.add.at(vn,f[:,x],e) for x in range(3)];n=norm(facing(i['o'],v,norm(vn)))
        else: n=norm(S.many(lambda p:S.grad(i['U'],p,.004),v))
        R.append(dict(name=i['U'].name,v=v,f=f,c=c,n=n,material=i['U'].q['material'],gone=i['gone']))
    return R
def save(p,R): np.savez(p,names=json.dumps([dict(name=r['name'],material=r['material'],gone=float(r['gone'])) for r in R]),**{f'{k}{i}':r[k] for i,r in enumerate(R) for k in('v','f','c','n','uv') if k in r})
def load(p): z=np.load(p);return [dict(d,**{k:z[f'{k}{i}'] for k in('v','f','c','n','uv') if f'{k}{i}' in z}) for i,d in enumerate(json.loads(str(z['names'])))]

# ---- pictures for the light mesh
def low(R,off):
    """all pieces as one mesh, every piece standing free of the others"""
    n=np.cumsum([0]+[len(r['v']) for r in R]);v=np.concatenate([r['v']+o for r,o in zip(R,off)]);f=np.concatenate([r['f']+k for r,k in zip(R,n)]);N=np.concatenate([r['n'] for r in R]);me=bpy.data.meshes.new('low');me.vertices.add(len(v));me.vertices.foreach_set('co',v.astype(np.float32).ravel());me.loops.add(f.size);me.loops.foreach_set('vertex_index',f.ravel().astype(np.int32));me.polygons.add(len(f));me.polygons.foreach_set('loop_start',np.arange(len(f),dtype=np.int32)*3);me.update(calc_edges=True);me.polygons.foreach_set('use_smooth',np.ones(len(f),bool));me.normals_split_custom_set_from_vertices(N.tolist());o=bpy.data.objects.new('low',me);bpy.context.scene.collection.objects.link(o);return o
def only(o):
    bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
def charts(me,start,flat):
    """parts of the skin that look the same way become one flat patch each. start: first face of every piece. Returns the edges to cut"""
    nf=len(me.polygons);le=np.empty(len(me.loops),np.int32);me.loops.foreach_get('edge_index',le);fa=np.repeat(np.arange(nf),3);o=np.argsort(le,kind='stable');e,f=le[o],fa[o];i=np.where(e[1:]==e[:-1])[0];i=i[np.r_[True,i[1:]!=i[:-1]+1]] if len(i) else i;E,F0,F1=e[i],f[i],f[i+1]
    N=np.empty(nf*3,np.float32);me.polygons.foreach_get('normal',N);N=N.reshape(-1,3).astype(float);Ar=np.empty(nf,np.float32);me.polygons.foreach_get('area',Ar);M=N*Ar[:,None];ln=np.empty(len(me.edges));V=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',V);V=V.reshape(-1,3);ev=np.empty(len(me.edges)*2,np.int32);me.edges.foreach_get('vertices',ev);ev=ev.reshape(-1,2);ln=np.linalg.norm(V[ev[:,0]]-V[ev[:,1]],axis=1)
    add=lambda X:np.stack([np.bincount(F0,X[F1,k],nf)+np.bincount(F1,X[F0,k],nf) for k in range(3)],1)
    for _ in range(14): M=(M+add(M))/4
    M/=np.linalg.norm(M,axis=1,keepdims=True)+1e-12;Dr=np.r_[np.eye(3),-np.eye(3)];lab=(M@Dr.T).argmax(1);lab[flat]=0;pc=np.searchsorted(start,np.arange(nf),'right')-1;PA=np.bincount(pc,Ar)
    def comps(lab):
        c=np.arange(nf);k=lab[F0]==lab[F1];x,y=F0[k],F1[k]
        while True:
            m=np.minimum(c[x],c[y]);n=c.copy();np.minimum.at(n,c[x],m);np.minimum.at(n,c[y],m);n=n[n];n=n[n]
            if (n==c).all(): return c
            c=n
    for lim in(.004,.012,.02,.02):
        c=comps(lab);CA=np.bincount(c,Ar,nf);small=(CA[c]<lim*PA[pc]);k=(c[F0]!=c[F1]);x,y,l=np.r_[F0[k],F1[k]],np.r_[F1[k],F0[k]],np.r_[ln[E[k]],ln[E[k]]];g=small[x]&(CA[c[y]]>=CA[c[x]]);x,y,l=x[g],y[g],l[g]
        if not len(x): break
        key=c[x].astype(np.int64)*8+lab[y];u,inv=np.unique(key,return_inverse=True);sm=np.bincount(inv,l);o=np.lexsort((-sm,u//8));u=u[o];_,first=np.unique(u//8,return_index=True);to=np.full(nf,-1);to[u[first]//8]=u[first]%8;t=to[c];lab=np.where(t>=0,t,lab)
    c=comps(lab);cut=np.zeros(len(me.edges),bool);cut[E[c[F0]!=c[F1]]]=True;return cut,len(np.unique(c)),(E,F0,F1)
def unwrap(o,R,big,size,say=print):
    """flat pattern; big: how much more room each piece gets"""
    only(o);me=o.data;cut,n,(E,F0,F1)=charts(me,np.cumsum([0]+[len(r['f']) for r in R])[:-1],np.concatenate([np.full(len(r['f']),bool(r.get('cubes'))) for r in R]));me.edges.foreach_set('use_seam',cut);me.uv_layers.new(name='UV');u=np.empty(len(me.loops)*2,np.float32);k=np.repeat(np.concatenate([np.full(len(r['f']),b) for r,b in zip(R,big)]),3)
    def ed(*f):
        bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.select_all(action='SELECT');[q() for q in f];bpy.ops.object.mode_set(mode='OBJECT')
    for _ in range(5): # faces that fold over in the flat pattern would share their place with others: they get a patch of their own
        ed(lambda:bpy.ops.uv.unwrap(method='CONFORMAL',fill_holes=True,margin=0.));me.uv_layers.active.data.foreach_get('uv',u);t=u.reshape(-1,3,2);a,b=t[:,1]-t[:,0],t[:,2]-t[:,0];bad=(a[:,0]*b[:,1]-a[:,1]*b[:,0])<0
        if bad.sum()<3: break
        cut=cut.copy();cut[E[bad[F0]!=bad[F1]]]=True;me.edges.foreach_set('use_seam',cut);n+=1
    ed(bpy.ops.uv.average_islands_scale);me.uv_layers.active.data.foreach_get('uv',u);u=u.reshape(-1,2);u*=k[:,None];me.uv_layers.active.data.foreach_set('uv',u.ravel());ed(lambda:bpy.ops.uv.pack_islands(rotate=True,margin_method='FRACTION',margin=4./size,scale=True));me.uv_layers.active.data.foreach_get('uv',u.reshape(-1));t=u.reshape(-1,3,2);a,b=t[:,1]-t[:,0],t[:,2]-t[:,0];sg=(a[:,0]*b[:,1]-a[:,1]*b[:,0])/2;say(f'  {n} patches fill {100*np.abs(sg).sum():.0f}% of the picture, {100*min((sg<0).mean(),(sg>0).mean()):.1f}% of the faces lie the wrong way round');return u
def gpu(Sc):
    try: import look as L_;L_.gpu(Sc)
    except Exception: pass
def bake(O,R,big,size,out,say=print,glow=0.):
    """colour, small relief and shine of the full pieces -> pictures for the light ones"""
    t=time.time();Sc=bpy.context.scene;Sc.render.engine='CYCLES';gpu(Sc);w=math.ceil(math.sqrt(len(O)));off={U.name:A([(i%w)*3.,(i//w)*3.,0]) for i,(U,_) in enumerate(O)}
    J=[]
    for o in bpy.data.objects:
        if o.name.startswith('ink '): o.hide_render=True
    for U,o in O: # one single thing to shine through is much faster than a hundred
        q=o.copy();q.data=o.data.copy();q.location=off[U.name].tolist();Sc.collection.objects.link(q);J.append(q);o.hide_render=True
    bpy.ops.object.select_all(action='DESELECT');[q.select_set(True) for q in J];bpy.context.view_layer.objects.active=J[0]
    if len(J)>1: bpy.ops.object.join()
    hi=bpy.context.view_layer.objects.active;O0=O;O=[(None,hi)]
    lo=low(R,[off[r['name']] for r in R]);uv=unwrap(lo,R,big,size,say);say(f'  flat pattern after {time.time()-t:.0f} s');M=bpy.data.materials.new('bake');M.use_nodes=True;lo.data.materials.append(M);T=M.node_tree.nodes.new('ShaderNodeTexImage');M.node_tree.nodes.active=T
    ms={o.data.materials[0] for _,o in O0};keep={}
    for m in ms:
        N=m.node_tree.nodes;Lk=m.node_tree.links;ou=next(n for n in N if n.type=='OUTPUT_MATERIAL');b=next(n for n in N if n.type=='BSDF_PRINCIPLED');c=b.inputs['Base Color'];E=N.new('ShaderNodeEmission');E2=N.new('ShaderNodeEmission');mg=next((n.inputs[0].default_value for n in N if n.type=='MIX_SHADER'),0.) if glow else 0.;E2.inputs[0].default_value=(min(1,2*b.inputs['Specular IOR Level'].default_value*(1-mg)),b.inputs['Roughness'].default_value,b.inputs['Metallic'].default_value,1);c.links and Lk.new(c.links[0].from_socket,E.inputs[0]);keep[m]=(ou,ou.inputs[0].links[0].from_socket,E,E2,b)
    bpy.ops.object.select_all(action='DESELECT');[o.select_set(True) for _,o in O];lo.select_set(True);bpy.context.view_layer.objects.active=lo;I={}
    for k,kind,spp in(('colour','EMIT',8),('surface','EMIT',1),('normal','NORMAL',8)):
        for m,(ou,s0,E,E2,b) in keep.items(): m.node_tree.links.new((E if k=='colour' else E2 if k=='surface' else b).outputs[0],ou.inputs[0])
        i=bpy.data.images.new(k,size,size,alpha=False,float_buffer=False);i.colorspace_settings.name='sRGB' if k=='colour' else 'Non-Color';T.image=i;Sc.cycles.samples=spp;Sc.cycles.use_denoising=False;bpy.ops.object.bake(type=kind,use_selected_to_active=True,cage_extrusion=.014,max_ray_distance=.034,margin=32,margin_type='EXTEND',use_clear=True);i.filepath_raw=f'{out}-{k}.png';i.file_format='PNG';i.save();I[k]=i;say(f'  {k} after {time.time()-t:.0f} s')
    for m,(ou,s0,*_) in keep.items(): m.node_tree.links.new(s0,ou.inputs[0])
    # the small folds that the light mesh no longer has threw little shadows: these go into the colour
    wd=Sc.world or bpy.data.worlds.new('w');Sc.world=wd;wd.light_settings.distance=.10;Q=[]
    for k,two in(('ao1',True),('ao0',False)):
        i=bpy.data.images.new(k,size//2,size//2,alpha=False,float_buffer=True);i.colorspace_settings.name='Non-Color';T.image=i;Sc.cycles.samples=96
        for _,o in O: o.hide_render=not two;o.select_set(two)
        bpy.ops.object.bake(type='AO',use_selected_to_active=two,cage_extrusion=.014,max_ray_distance=.034,margin=16,margin_type='EXTEND',use_clear=True);q=np.empty((size//2)**2*4,np.float32);i.pixels.foreach_get(q);Q.append(q.reshape(size//2,size//2,4)[...,0])
    for _,o in O: o.hide_render=False
    ra=np.clip(Q[0]/np.maximum(Q[1],.08),.25,1.25)
    if any(U.q.get('armpit') for U,_ in O0): ra[Q[0]<.15]=1. # inside the thin cut under the arm the rays start in the opposite wall and see nothing
    ra=sum(np.roll(ra,(y,x),(0,1))*w for y,x,w in((0,0,.4),(0,1,.15),(0,-1,.15),(1,0,.15),(-1,0,.15)));ra=ra.repeat(2,0).repeat(2,1);ra=(ra+np.roll(ra,1,0)+np.roll(ra,1,1)+np.roll(ra,(1,1),(0,1)))/4;q=np.empty(size*size*4,np.float32);I['colour'].pixels.foreach_get(q);q=q.reshape(size,size,4);c=q[...,:3];c=np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)*ra[...,None];q[...,:3]=np.clip(np.where(c<=.0031308,c*12.92,1.055*np.maximum(c,1e-9)**(1/2.4)-.055),0,1);I['colour'].pixels.foreach_set(q.ravel());I['colour'].update();I['colour'].save();say(f'  small shadows after {time.time()-t:.0f} s, on average {100*(1-ra.mean()):.0f}% darker')
    bpy.data.objects.remove(hi)
    for _,o in O0: o.hide_render=False
    bpy.data.objects.remove(lo);at=0
    for r in R: # points are doubled where the pattern is cut
        q=uv[at:at+len(r['f'])*3];at+=len(r['f'])*3;c=r['f'].ravel();key=np.c_[c,np.round(q*size*4).astype(np.int64)];_,i,inv=np.unique(key,axis=0,return_index=True,return_inverse=True);src=c[i]
        for x in('v','n','c'): r[x]=r[x][src]
        r['uv']=q[i];r['f']=inv.reshape(-1,3).astype(np.int32)
    return R
# ---- the finished file
YUP=np.array([[1,0,0],[0,0,1],[0,-1,0.]])
def quat(R):
    """many rotations -> quaternions x y z w, without jumps along the first axis"""
    m=R;t=np.stack([1+m[...,0,0]-m[...,1,1]-m[...,2,2],1-m[...,0,0]+m[...,1,1]-m[...,2,2],1-m[...,0,0]-m[...,1,1]+m[...,2,2],1+m[...,0,0]+m[...,1,1]+m[...,2,2]],-1);k=t.argmax(-1);a,b,c=m[...,2,1]-m[...,1,2],m[...,0,2]-m[...,2,0],m[...,1,0]-m[...,0,1];d,e,f=m[...,0,1]+m[...,1,0],m[...,0,2]+m[...,2,0],m[...,1,2]+m[...,2,1]
    Q=np.stack([np.stack([t[...,0],d,e,a],-1),np.stack([d,t[...,1],f,b],-1),np.stack([e,f,t[...,2],c],-1),np.stack([a,b,c,t[...,3]],-1)],-2);q=np.take_along_axis(Q,k[...,None,None],-2)[...,0,:];q=q/np.linalg.norm(q,axis=-1,keepdims=True)
    for i in range(1,len(q)): q[i]*=np.where((q[i]*q[i-1]).sum(-1,keepdims=True)<0,-1,1)
    return q
def bonename(n):
    w=n.split();sd={'L':'Left','R':'Right'};s_=next((sd[q] for q in w if q in sd),'');b=[q for q in w if q not in sd];k=b[-1] if b[-1].isdigit() else '1';h=b[0]
    T=dict(spine=['Hips','Spine','Chest','UpperChest'],neck=['Neck','Neck2'],head=['Head','HeadTop'],collar=['Shoulder'],arm=['Arm','ForeArm','Hand'],leg=['UpLeg','Leg','Foot','ToeBase'])
    if h=='root': return 'Root'
    if h in T and int(k)<=len(T[h]): return s_+T[h][int(k)-1]
    if h.startswith('finger'): return f'{s_}HandFinger{h[6:]}_{k}'
    return '_'.join([s_]*bool(s_)+b)
def glb(p,name,B,V,n,uv,F,K,Wt,tex,clips,glow=0.,fps=30,ink=None):
    """B: bones. clips: [(name, R, p)] at fps. tex: {colour, normal, surface}: picture files"""
    buf=bytearray();views=[];acc=[]
    def add(a,ty,ct,target=None,norm_=False,mm=False):
        a=np.ascontiguousarray(a)
        while len(buf)%4: buf.append(0)
        views.append(dict(buffer=0,byteOffset=len(buf),byteLength=a.nbytes,**({'target':target} if target else {})));buf.extend(a.tobytes());q=dict(bufferView=len(views)-1,componentType=ct,count=len(a),type=ty);norm_ and q.update(normalized=True);mm and q.update(min=np.atleast_1d(a.min(0)).tolist(),max=np.atleast_1d(a.max(0)).tolist());acc.append(q);return len(acc)-1
    f4=lambda a:np.asarray(a,np.float32);C=YUP;j=np.array([b.a for b in B])@C.T;par=[b.parent.id if b.parent is not None else -1 for b in B];n=n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9)
    w=np.round(Wt*65535).astype(np.int64);w[:,0]+=65535-w.sum(1);at=dict(POSITION=add(f4(V@C.T),'VEC3',5126,34962,mm=True),NORMAL=add(f4(n@C.T),'VEC3',5126,34962),TEXCOORD_0=add(f4(np.c_[uv[:,0],1-uv[:,1]]),'VEC2',5126,34962),JOINTS_0=add(np.where(Wt>0,K,0).astype(np.uint8),'VEC4',5121,34962),WEIGHTS_0=add(w.astype(np.uint16),'VEC4',5123,34962,True));idx=add(F.ravel().astype(np.uint32),'SCALAR',5125,34963)
    prims=[dict(attributes=at,indices=idx,material=0)]
    if ink: # the drawn line: the same points moved a little outward, seen only from inside
        g=ink['f'];u=np.unique(g);ix=np.zeros(len(V),int);ix[u]=np.arange(len(u));prims.append(dict(attributes=dict(POSITION=add(f4((V[u]+n[u]*ink['wide'][u,None])@C.T),'VEC3',5126,34962,mm=True),JOINTS_0=add(np.where(Wt>0,K,0).astype(np.uint8)[u],'VEC4',5121,34962),WEIGHTS_0=add(w.astype(np.uint16)[u],'VEC4',5123,34962,True)),indices=add(ix[g[:,::-1]].ravel().astype(np.uint32),'SCALAR',5125,34963),material=1))
    ib=np.tile(np.eye(4),(len(B),1,1));ib[:,:3,3]=-j;ibm=add(f4(ib.transpose(0,2,1).reshape(-1,16)),'MAT4',5126);nodes=[]
    for i,b in enumerate(B): nodes.append(dict(name=bonename(b.name),translation=[float(x) for x in(j[i]-(j[par[i]] if par[i]>=0 else 0))]))
    for i,q in enumerate(par): q>=0 and nodes[q].setdefault('children',[]).append(i)
    roots=[i for i,q in enumerate(par) if q<0];nodes.append(dict(name=name,mesh=0,skin=0));mi=len(nodes)-1;im=[];tx=[]
    for k in('colour','normal','surface'):
        d=open(tex[k],'rb').read()
        while len(buf)%4: buf.append(0)
        views.append(dict(buffer=0,byteOffset=len(buf),byteLength=len(d)));buf.extend(d);im.append(dict(bufferView=len(views)-1,mimeType='image/png' if tex[k].endswith('png') else 'image/jpeg',name=k));tx.append(dict(source=len(im)-1,sampler=0))
    mat=dict(name=name,pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),metallicRoughnessTexture=dict(index=2),baseColorFactor=[1-glow]*3+[1]),normalTexture=dict(index=1),extensions=dict(KHR_materials_specular=dict(specularFactor=1.,specularTexture=dict(index=2))))
    if glow: mat.update(emissiveTexture=dict(index=0),emissiveFactor=[glow]*3)
    an=[];times={}
    for nm,R_,p_ in clips:
        N=len(R_)
        if N not in times: times[N]=add(f4(np.arange(N)/fps),'SCALAR',5126,mm=True)
        Rg=C@R_@C.T;pg=p_@C.T;ch=[];sm=[]
        for i,q in enumerate(par):
            Rl=Rg[:,i] if q<0 else Rg[:,q].transpose(0,2,1)@Rg[:,i];tl=pg[:,i] if q<0 else np.einsum('nji,nj->ni',Rg[:,q],pg[:,i]-pg[:,q]);t0=np.array(nodes[i]['translation'])
            if np.abs(Rl-np.eye(3)).max()>2e-4: sm.append(dict(input=times[N],output=add(np.round(quat(Rl)*32767).astype(np.int16),'VEC4',5122,norm_=True),interpolation='LINEAR'));ch.append(dict(sampler=len(sm)-1,target=dict(node=i,path='rotation')))
            if np.abs(tl-t0).max()>2e-4: sm.append(dict(input=times[N],output=add(f4(tl),'VEC3',5126),interpolation='LINEAR'));ch.append(dict(sampler=len(sm)-1,target=dict(node=i,path='translation')))
        if not ch: sm.append(dict(input=times[N],output=add(f4(np.tile(nodes[0]['translation'],(N,1))),'VEC3',5126),interpolation='LINEAR'));ch.append(dict(sampler=0,target=dict(node=0,path='translation')))
        an.append(dict(name=nm,channels=ch,samplers=sm))
    while len(buf)%4: buf.append(0)
    J=dict(asset=dict(version='2.0',generator='sculpt kit'),extensionsUsed=['KHR_materials_specular']+(['KHR_materials_unlit'] if ink else []),scene=0,scenes=[dict(nodes=roots+[mi])],nodes=nodes,meshes=[dict(name=name,primitives=prims)],skins=[dict(joints=list(range(len(B))),inverseBindMatrices=ibm,skeleton=roots[0])],materials=[mat]+([dict(name='ink',pbrMetallicRoughness=dict(baseColorFactor=[*ink['colour'],1.],metallicFactor=0.,roughnessFactor=1.),extensions=dict(KHR_materials_unlit={}))] if ink else []),textures=tx,images=im,samplers=[dict(magFilter=9729,minFilter=9987,wrapS=33071,wrapT=33071)],accessors=acc,bufferViews=views,buffers=[dict(byteLength=len(buf))],animations=an);j_=json.dumps(J,separators=(',',':')).encode();j_+=b' '*(-len(j_)%4);open(p,'wb').write(struct.pack('<4sII',b'glTF',2,28+len(j_)+len(buf))+struct.pack('<II',len(j_),0x4E4F534A)+j_+struct.pack('<II',len(buf),0x004E4942)+bytes(buf));return len(j_)+len(buf)+28
