"""one-piece things (stone, bale, barrel, bush, crown of a tree, sack, pot): carved out of the four views of the sheet and painted with them. No work for the agent"""
import bpy,numpy as np,math
A=np.array
def img(p):
    im=bpy.data.images.load(p);W,H=im.size;a=np.empty(W*H*4,np.float32);im.pixels.foreach_get(a);bpy.data.images.remove(im);return a.reshape(H,W,4)[::-1,:,:3].astype(float)
def soft(v,k,n=1):
    for _ in range(n): v=np.convolve(np.r_[np.full(k,v[0]),v,np.full(k,v[-1])],np.ones(2*k+1)/(2*k+1),'valid')
    return v
def calm(e,k):
    """even outline without steps: a kink must not become a ring round the thing; ends keep their place"""
    if k<2: return soft(e,1)
    m=np.median(np.lib.stride_tricks.sliding_window_view(np.pad(e,k,'edge'),2*k+1),1);o=soft(m,k,2);t=np.minimum(np.arange(len(e)),np.arange(len(e))[::-1])/(2*k);t=np.clip(t,0,1);return o*t+(.5*m+.5*e)*(1-t)
def grow(C,M,n=60):
    """colours of the thing run out over its edge, so that no background gets painted on"""
    C=C*M[...,None];K=M.astype(float)
    E=M.copy();E[1:]&=M[:-1];E[:-1]&=M[1:];E[:,1:]&=M[:,:-1];E[:,:-1]&=M[:,1:]
    if E.sum()>.6*M.sum(): C=C*E[...,None];K=E.astype(float)
    for i in range(n):
        s=1 if i<20 else 3;c=C.copy();k=K.copy()
        for ax,d in((0,s),(0,-s),(1,s),(1,-s)): c+=np.roll(C,d,ax);k+=np.roll(K,d,ax)
        e=(K==0)&(k>0);C[e]=c[e]/k[e][:,None];K[e]=1
        if K.all(): break
    return C
def views(p):
    a=img(p);H,W=a.shape[:2];bg=np.median(np.r_[a[:10].reshape(-1,3),a[-10:].reshape(-1,3)],0);V={}
    for k,(i,j) in dict(front=(0,0),right=(0,1),back=(1,0),top=(1,1)).items():
        q=a[i*H//2:(i+1)*H//2,j*W//2:(j+1)*W//2];d=np.abs(q-bg);M=(d.sum(2)>.13)|((q.max(2)-q.min(2))>.10);r,c=M.sum(1)>2,M.sum(0)>2;y,x=np.where(r)[0],np.where(c)[0];y0,y1,x0,x1=y[0],y[-1]+1,x[0],x[-1]+1;V[k]=(grow(q[y0:y1,x0:x1],M[y0:y1,x0:x1]),M[y0:y1,x0:x1])
    return V
def pick(C,u,v):
    """u right, v down, both 0..1"""
    H,W=C.shape[:2];x=np.clip(u*W-.5,0,W-1.001);y=np.clip(v*H-.5,0,H-1.001);i,j=y.astype(int),x.astype(int);f,g=(y-i)[...,None],(x-j)[...,None];i1,j1=np.minimum(i+1,H-1),np.minimum(j+1,W-1)
    return (C[i,j]*(1-g)+C[i,j1]*g)*(1-f)+(C[i1,j]*(1-g)+C[i1,j1]*g)*f
def edges(M):
    """left and right edge of every row, 0..1, gaps closed"""
    H,W=M.shape;l=np.full(H,np.nan);r=l.copy()
    for i in range(H):
        x=np.where(M[i])[0]
        if len(x): l[i],r[i]=x[0]/W,(x[-1]+1)/W
    k=np.arange(H);o=np.isfinite(l);return np.interp(k,k[o],l[o]),np.interp(k,k[o],r[o])
def shell(X,F,R,B,T,w,d,out,want=64):
    """low-poly stone: the convex shell in a few dozen big faces, each in one colour of the sheet"""
    import bmesh
    lo=X[X[:,2]<.3]*[1,1,0];X=np.r_[X,lo]
    bm=bmesh.new();[bm.verts.new(p) for p in X];r=bmesh.ops.convex_hull(bm,input=bm.verts);bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS');me=bpy.data.meshes.new('Carved');bm.to_mesh(me);bm.free();o=bpy.data.objects.new('Carved',me);bpy.context.scene.collection.objects.link(o);bpy.context.view_layer.objects.active=o;o.select_set(True)
    m=o.modifiers.new('few','DECIMATE');m.ratio=min(1,want/len(me.polygons));bpy.ops.object.modifier_apply(modifier='few');me=o.data
    for v in me.vertices:
        if v.co.z<.12: v.co.z=0
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.dissolve_limit(bm,angle_limit=.14,verts=bm.verts,edges=bm.edges);bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>5]);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free()
    n=len(me.polygons);k=int(np.ceil(np.sqrt(n)));px=np.ones((k*16,k*16,4),np.float32);uv=me.uv_layers.new(name='UVMap')
    for i,f in enumerate(me.polygons):
        V=A([me.vertices[j].co for j in f.vertices]);c=V.mean(0);q=np.vstack([c+(V-c)*t for t in(0,.3,.6)]);N=A(f.normal);s=[max(N[0],0),max(N[1],0),max(-N[0],0),max(-N[1],0),max(N[2],0)*1.1];a=int(np.argmax(s));u,y,z=q[:,0]/w+.5,q[:,1]/d+.5,1-q[:,2];g=[(R[0],y,z),(B[0],1-u,z),(R[0],y,z),(F[0],u,z),(T[0],u,1-y)][a];C=np.median(pick(g[0],np.clip(g[1],.03,.97)[None],np.clip(g[2],.03,.97)[None])[0],0)*(1-.3*max(-N[2],0));r_,c_=divmod(i,k);px[r_*16:r_*16+16,c_*16:c_*16+16,:3]=C
        for l in f.loop_indices: uv.data[l].uv=((c_+.5)/k,(r_+.5)/k)
    im=bpy.data.images.new('paint',k*16,k*16);im.pixels.foreach_set(px.ravel());im.filepath_raw=out[:-6]+'.png';im.file_format='PNG';im.save();im.pack();m=bpy.data.materials.new('Carved');m.use_nodes=True;t=m.node_tree;b=t.nodes['Principled BSDF'];b.inputs['Roughness'].default_value=.85;b.inputs['Specular IOR Level'].default_value=.15;x=t.nodes.new('ShaderNodeTexImage');x.image=im;t.links.new(x.outputs[0],b.inputs['Base Color']);me.materials.append(m);bpy.ops.wm.save_as_mainfile(filepath=out,compress=True);return n
def carve(sheet,out,kind='smooth',rows=90,cols=120):
    relief,even,round_=dict(facets=(0.,1,1),smooth=(0.,1,1),rough=(.010,5,4),leafy=(.05,3,3)).get(kind,(0.,1,1))
    flat=kind=='facets'
    V=views(sheet);F,R,B,T=[V[k] for k in('front','right','back','top')];h=1.;w=F[1].shape[1]/F[1].shape[0];d=R[1].shape[1]/R[1].shape[0]
    # shape seen from above, as a distance for every direction, made to fill -1..1
    M=T[1];H,W=M.shape;th=np.linspace(0,2*np.pi,cols,endpoint=False);rad=np.empty(cols);t=np.linspace(0,1.5,300)
    for i,a in enumerate(th): x=((1+t*np.cos(a))*.5*W).astype(int);y=((1-t*np.sin(a))*.5*H).astype(int);ok=(x>=0)&(x<W)&(y>=0)&(y<H);k=np.where(ok)[0];m=M[y[k],x[k]];rad[i]=t[k[np.where(m)[0][-1]]] if m.any() else 1.
    n=max(1,cols//60)*round_ if not flat else 0;rad=rad if flat else np.convolve(np.r_[rad[-n:],rad,rad[:n]],np.ones(2*n+1)/(2*n+1),'valid');U=np.c_[rad*np.cos(th),rad*np.sin(th)];U/=np.abs(U).max(0)
    (fl,fr),(rl,rr),(bl,br)=edges(F[1]),edges(R[1]),edges(B[1]);v=np.linspace(0,1,rows);q=lambda e:np.interp(v,(np.arange(len(e))+.5)/len(e),e)
    x0=(q(fl)+1-q(br))/2-.5;x1=(q(fr)+1-q(bl))/2-.5;y0,y1=q(rl)-.5,q(rr)-.5;x0,x1,y0,y1=[calm(e,even) for e in(x0*w,x1*w,y0*d,y1*d)];z=h*(1-v)
    P=np.stack([np.stack([(x0+x1)/2+U[i,0]*(x1-x0)/2,(y0+y1)/2+U[i,1]*(y1-y0)/2,z],1) for i in range(cols)],1) # rows x cols
    if flat: return shell(P.reshape(-1,3),F,R,B,T,w,d,out)
    # --- close the top: rings that shrink to the middle
    n=10 if not flat else 2
    if flat: P[1:-1]+=np.random.default_rng(len(sheet)).normal(size=P[1:-1].shape)*[.012*w,.012*d,.02];P[-1,:,:2]=P[-2,:,:2]*1.04
    ring=[P[0]*[0,0,1]+(P[0]-P[0].mean(0))*[1,1,0]*(k/n)+P[0].mean(0)*[1,1,0] for k in range(n)];P=np.concatenate([A(ring),P]);nr=len(P)
    # --- paint: every place takes the views it faces
    TW,TH=1536,1024;s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=2).mean(1))];s=.5*s/s[-1]+.5*np.linspace(0,1,nr)
    g=np.interp((np.arange(TH)+.5)/TH,s,np.arange(nr));i0=np.minimum(g.astype(int),nr-2);f=(g-i0)[:,None,None];Q=P[i0]*(1-f)+P[i0+1]*f;c=(np.arange(TW)+.5)/TW*cols;j0=c.astype(int)%cols;j1=(j0+1)%cols;fc=(c-c.astype(int))[None,:,None];X=Q[:,j0]*(1-fc)+Q[:,j1]*fc
    k=TH//rows+2;du=np.roll(X,-9,1)-np.roll(X,9,1);dv=np.concatenate([X[k:],np.repeat(X[-1:],k,0)])-np.concatenate([np.repeat(X[:1],k,0),X[:-k]]);N=np.cross(dv,du);N/=np.linalg.norm(N,axis=2,keepdims=True)+1e-9
    if (N[TH//2]*(X[TH//2]-X[TH//2].mean(0))).sum()<0: N=-N
    u,y_,z_=X[...,0]/w+.5,X[...,1]/d+.5,1-X[...,2];ww=[np.maximum(N[...,a]*g_,0)**4 for a,g_ in((1,-1),(0,1),(1,1),(0,-1),(2,1))];ww[4]=ww[4]*1.5
    C=[pick(F[0],u,z_),pick(R[0],y_,z_),pick(B[0],1-u,z_),pick(R[0],y_,z_),pick(T[0],u,1-y_)];S=sum(ww)+1e-6;I=sum(c_*(w_/S)[...,None] for c_,w_ in zip(C,ww))
    down=np.clip(-N[...,2],0,1)[...,None];I=I*(1-.35*down) # the underside lies in shadow
    if flat: # one colour for every facet
        e=np.r_[0,(s[1:]*TH).astype(int)];e[-1]=TH
        for i in range(nr-1):
            for j in range(cols): a,b=int(j*TW/cols),int((j+1)*TW/cols);q=I[e[i]:max(e[i+1],e[i]+1),a:b];q[:]=np.median(q.reshape(-1,3),0)
    if relief: # bright places stand out
        L=I.mean(2);sm=L.copy()
        for ax,n_ in((0,TH//14),(1,TW//18)): sm=np.apply_along_axis(lambda e:np.convolve(np.pad(e,n_,'wrap' if ax else 'edge'),np.ones(2*n_+1)/(2*n_+1),'valid'),ax,sm)
        D=np.clip((L-sm)/(L.std()+1e-6),-1.5,1.5)
        bi=np.clip((s*TH).astype(int),0,TH-1);bj=((np.arange(cols)+.5)/cols*TW).astype(int);n_=np.stack([D[np.clip(bi+a,0,TH-1)][:,(bj+b)%TW] for a in(-9,0,9) for b in(-9,0,9)]).mean(0);P=P+N[bi][:,bj]*(relief*n_*np.clip(1-P[...,2:3].repeat(1,2)[...,0]*0,0,1))[...,None]
    im=bpy.data.images.new('paint',TW,TH);a=np.ones((TH,TW,4),np.float32);a[...,:3]=np.clip(I,0,1)[::-1];im.pixels.foreach_set(a.ravel());im.filepath_raw=out[:-6]+'.png';im.file_format='PNG';im.save();im.pack()
    me=bpy.data.meshes.new('Carved');nv=nr*cols;VV=np.r_[P.reshape(-1,3),[P[-1].mean(0)]];Fc=[(i*cols+j,(i+1)*cols+j,(i+1)*cols+(j+1)%cols,i*cols+(j+1)%cols) for i in range(nr-1) for j in range(cols)];Fc+=[((nr-1)*cols+j,nv,(nr-1)*cols+(j+1)%cols) for j in range(cols)];me.from_pydata(VV.tolist(),[],Fc);uv=me.uv_layers.new(name='UVMap');lp=0;co=[]
    for i in range(nr-1):
        for j in range(cols): co+=[((j)/cols,1-s[i]),(j/cols,1-s[i+1]),((j+1)/cols,1-s[i+1]),((j+1)/cols,1-s[i])]
    for j in range(cols): co+=[(j/cols,.001),((j+.5)/cols,.001),((j+1)/cols,.001)]
    co=A(co,np.float32)
    if flat: k=4*(nr-1)*cols;co[:k]=np.repeat(co[:k].reshape(-1,4,2).mean(1),4,0)
    uv.data.foreach_set('uv',co.ravel())
    if not flat: me.shade_smooth()
    m=bpy.data.materials.new('Carved');m.use_nodes=True;nt=m.node_tree;b=nt.nodes['Principled BSDF'];b.inputs['Roughness'].default_value=.85;b.inputs['Specular IOR Level'].default_value=.15;t=nt.nodes.new('ShaderNodeTexImage');t.image=im;nt.links.new(t.outputs[0],b.inputs['Base Color']);me.materials.append(m)
    import bmesh;bm=bmesh.new();bm.from_mesh(me);bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free()
    o=bpy.data.objects.new('Carved',me);bpy.context.scene.collection.objects.link(o);bpy.ops.wm.save_as_mainfile(filepath=out,compress=True);return len(Fc)
