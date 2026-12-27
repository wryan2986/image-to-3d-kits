"""art styles that are not realistic: the finished skin is remade as flat facets, blocks or folded paper, or gets ink lines"""
import numpy as np,bpy,math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
A=np.asarray
KINDS=('facets','blocks','paper','ink','cel','clay','painted')
def srgb(c): c=np.clip(c,0,1);return np.where(c<=.0031308,c*12.92,1.055*c**(1/2.4)-.055)
def lin(c): c=np.clip(c,0,1);return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def palette(C,n=6,w=None,seed=3):
    """n flat colours that make up the animal. Light and shade of one colour count as the same colour"""
    s=srgb(C);l=s.mean(1,keepdims=True);X=np.c_[(s-l)*1.6,l*.75];r=np.random.default_rng(seed);w=np.ones(len(X)) if w is None else w;P=[X[r.integers(len(X))]]
    auto=not n;n=n or 14 # as many colours as there really are: start with too many, then join the ones that look alike
    for _ in range(n-1): d=np.min([((X-p)**2).sum(1) for p in P],0);d=d**2 if auto else d;P.append(X[r.choice(len(X),p=d*w/(d*w).sum())])
    P=A(P)
    for _ in range(25):
        i=((X[:,None]-P[None])**2).sum(2).argmin(1);P=A([X[i==k].mean(0) if (i==k).any() else P[k] for k in range(n)])
    if auto:
        m=[int((i==k).sum()) for k in range(n)];P=[p for p,q in zip(P,m) if q];m=[q for q in m if q]
        while len(P)>3:
            D=((A(P)[:,None]-A(P)[None])**2).sum(2)**.5+np.eye(len(P))*9;a,b=np.unravel_index(D.argmin(),D.shape)
            if D[a,b]>.13 and len(P)<=9: break
            P[a]=(P[a]*m[a]+P[b]*m[b])/(m[a]+m[b]);m[a]+=m[b];P.pop(b);m.pop(b)
        P=A(P);n=len(P);i=((X[:,None]-P[None])**2).sum(2).argmin(1)
    out=A([np.percentile(s[i==k],62,axis=0) if (i==k).any() else [.5]*3 for k in range(n)]);return i,lin(out)
def decimate(v,q,n,sym=True,fine=None):
    if fine is not None and fine.max()>.5: # the head is blown up, thinned out with the rest, and brought back: so it keeps more faces
        v=A(v);h=fine>.5;c=v[h].mean(0);c[0]=0;D=(v-c)*(1.4*np.clip(fine,0,1))[:,None];v2,f=decimate(v+D,q,n,sym);t=kd(v+D);i=near(t,v2,3);d=np.linalg.norm((v+D)[i]-v2[:,None],axis=2);w=1/(d+1e-6);w/=w.sum(1,keepdims=True);return v2-(D[i]*w[...,None]).sum(1),f
    m=bpy.data.meshes.new('t');m.from_pydata(A(v).tolist(),[],A(q).tolist());m.update();o=bpy.data.objects.new('t',m);bpy.context.scene.collection.objects.link(o);t=len(q)*2;d=o.modifiers.new('d','DECIMATE');d.ratio=min(1.,n/t);d.use_symmetry=sym;d.symmetry_axis='X';d.use_collapse_triangulate=True
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh();v2=np.empty(len(e.vertices)*3);e.vertices.foreach_get('co',v2);f=A([list(p.vertices) for p in e.polygons if len(p.vertices)==3]);bpy.data.objects.remove(o);bpy.data.meshes.remove(m);return v2.reshape(-1,3),f
def kd(v):
    t=KDTree(len(v));[t.insert(p,i) for i,p in enumerate(A(v).tolist())];t.balance();return t
def near(t,P,n=1): return A([[x[1] for x in t.find_n(p,n)] for p in A(P).tolist()])
def fold(v,q,uv,n):
    """a sheet as a few flat folds"""
    v2,f=decimate(v,q,n,sym=False);t=kd(v);return v2,np.c_[f,f[:,2]],uv[near(t,v2)[:,0]]
def facets(st,v,q,C,split,fine=None):
    """fewer, flat triangles. Returns vertices, triangles, the old vertex nearest to each new one, and the colour of each triangle"""
    n=max(800,int(st.get('faces',900 if st['like']=='facets' else 2600)));F=[];O=[];base=0;V=[];src=[];parts=[(0,split),(split,len(v))] if split<len(v) else [(0,len(v))]
    for a,b in parts:
        k=(q[:,0]>=a)&(q[:,0]<b);share=k.mean();v2,f=decimate(v[a:b],q[k]-a,max(40,int(n*max(share,.05))),fine=None if fine is None else fine[a:b]);t=kd(v[a:b]);src.append(near(t,v2)[:,0]+a);w=A([[1/3]*3,[.6,.2,.2],[.2,.6,.2],[.2,.2,.6],[.45,.45,.1],[.1,.45,.45],[.45,.1,.45]]);P=(v2[f][:,None]*w[None,:,:,None]).sum(2);j=near(t,P.reshape(-1,3))[:,0].reshape(len(f),7)+a;O.append(j);V.append(v2);F.append(f+base);base+=len(v2)
    O=np.vstack(O);K=int(st.get('colours',6));i,p=palette(C,K);c=A([np.bincount(r,minlength=K).argmax() for r in i[O]]);return np.vstack(V),np.vstack(F),np.concatenate(src),p[c],len(V[0])
def blocks(st,v,q,C,W,size,eyes=()):
    """every cube belongs to one bone, as toy bricks do. Returns quads that share no corner, their colour, their bone and a small uv for the dark line between cubes"""
    h=size/int(st.get('cells',56));i,p=palette(C,int(st.get('colours',0)));K=len(p);t=kd(v);tr=BVHTree.FromPolygons(v.tolist(),q.tolist());lo=v.min(0)-h;n=np.ceil((v.max(0)-v.min(0))/h).astype(int)+2;lo[0]=-math.ceil(n[0]/2)*h;n[0]=2*math.ceil(n[0]/2);on=np.zeros(n,bool);G=np.stack(np.meshgrid(*[np.arange(k) for k in n],indexing='ij'),-1).reshape(-1,3);P=lo+(G+.5)*h
    for g,c in zip(G,P):
        a,nn,_,d=tr.find_nearest(Vector(c))
        if a is not None: on[tuple(g)]=(Vector(c)-a).dot(nn)<.12*h
    on|=on[::-1];g=np.argwhere(on);c=lo+(g+.5)*h;j=near(t,c,9);col=A([np.bincount(r,minlength=K).argmax() for r in i[j]]);T=np.full(n,-1);T[on]=col;V_=np.zeros((*n,K));V_[tuple(g.T)+(col,)]=1.6
    for a_ in range(3):
        for s_ in(1,-1): r_=np.roll(T,s_,a_);x_=np.argwhere(on&(r_>=0));V_[tuple(x_.T)+(r_[tuple(x_.T)],)]+=1
    col=V_[on].argmax(1)
    for e,r,hue in eyes: # an eye is one or more coloured cubes
        a_,_,_,_=tr.find_nearest(Vector(e));dd=np.linalg.norm(c-(A(a_)+(A(e)-A(a_))*.3),axis=1);p=np.vstack([p,hue]);col[(dd<=max(dd.min()*1.01,r*.9))]=len(p)-1
    bone=W[j[:,0]].argmax(1);B=np.full(n,-1);B[on]=bone;V=[];S=[];D=[(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)]
    for d in D:
        a=g+d;ins=((a>=0)&(a<n)).all(1);nb=np.where(ins,B[tuple(np.clip(a,0,n-1).T)],-1);k=nb!=bone;ax=int(np.argmax(np.abs(d)));u=np.eye(3)[(ax+1)%3];w=np.eye(3)[(ax+2)%3];s=sum(d);co=[(-1,-1),(1,-1),(1,1),(-1,1)];co=co if s>0 else co[::-1];V.append(c[k][:,None]+(A(d)*h/2)[None,None]+A([x*u*h/2+y*w*h/2 for x,y in co])[None]);S.append(np.where(k)[0])
    S=np.concatenate(S);V=np.vstack(V).reshape(-1,3);return V,np.arange(len(V)).reshape(-1,4),p[col[S]],bone[S],np.tile([[0,0],[1,0],[1,1],[0,1]],(len(S),1)).astype(float)
def hull(v,nv,q,E,line):
    """the ink line: a black skin a little larger, seen only from the inside"""
    if E is not None: # no scratches from small wrinkles
        c=np.maximum(np.bincount(E.ravel(),minlength=len(v)),1)[:,None];sm=lambda x:np.stack([np.bincount(E[:,0],x[E[:,1],j],len(v))+np.bincount(E[:,1],x[E[:,0],j],len(v)) for j in range(3)],1)/c;u=v
        for _ in range(14): u=sm(u)*.5+u*.5;nv=sm(nv)*.5+nv*.5
        nv=nv/np.maximum(np.linalg.norm(nv,axis=1,keepdims=True),1e-9);d=((u-v)*nv).sum(1);return v+nv*(line+np.minimum(d,0)[:,None]),q[:,::-1]
    return v+nv*line,q[:,::-1]
def inkmat(preview=True):
    m=bpy.data.materials.new('Ink');m.use_nodes=True;t=m.node_tree;b=t.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(.004,.004,.005,1);b.inputs['Roughness'].default_value=1;b.inputs['Specular IOR Level'].default_value=0;m.use_backface_culling=True
    if preview: inkview(m)
    return m
def inkview(m):
    """Cycles shows both sides of a face, game engines do not. Only for our own pictures"""
    t=m.node_tree;b=t.nodes['Principled BSDF'];o=next(x for x in t.nodes if x.type=='OUTPUT_MATERIAL');g=t.nodes.new('ShaderNodeNewGeometry');x=t.nodes.new('ShaderNodeMixShader');r=t.nodes.new('ShaderNodeBsdfTransparent');t.links.new(g.outputs['Backfacing'],x.inputs[0]);t.links.new(b.outputs[0],x.inputs[1]);t.links.new(r.outputs[0],x.inputs[2]);t.links.new(x.outputs[0],o.inputs[0])
def glow(m,k):
    """drawn styles carry their light in the colour, so the skin shines a little by itself"""
    t=m.node_tree;b=t.nodes['Principled BSDF'];l=b.inputs['Base Color'].links
    if l: t.links.new(l[0].from_socket,b.inputs['Emission Color']);b.inputs['Emission Strength'].default_value=k
    b.inputs['Specular IOR Level'].default_value=.1
def grout(m,k):
    """the thin dark line round each block"""
    t=m.node_tree;b=t.nodes['Principled BSDF'];src=b.inputs['Base Color'].links[0].from_socket;u=t.nodes.new('ShaderNodeUVMap');u.uv_map='p_cell';s=t.nodes.new('ShaderNodeSeparateXYZ');t.links.new(u.outputs[0],s.inputs[0]);M=None
    def ma(op,a,b_):
        n=t.nodes.new('ShaderNodeMath');n.operation=op
        for i,x in enumerate((a,b_)):
            if hasattr(x,'links'): t.links.new(x,n.inputs[i])
            else: n.inputs[i].default_value=x
        return n.outputs[0]
    e=[ma('ABSOLUTE',ma('SUBTRACT',s.outputs[i],.5),0) for i in(0,1)];f=ma('GREATER_THAN',ma('MAXIMUM',*e),.455);x=t.nodes.new('ShaderNodeMix');x.data_type='RGBA';x.blend_type='MULTIPLY';x.inputs[7].default_value=(1-k,)*3+(1,);t.links.new(f,x.inputs[0]);t.links.new(src,x.inputs[6]);t.links.new(x.outputs[2],b.inputs['Base Color'])
