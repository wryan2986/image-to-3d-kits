"""ground, light, sky and all things of a scene, placed and photographed as in the picture"""
import bpy,os,math,json,subprocess,time
import numpy as np,solve as S
from mathutils import Matrix,Vector
A=np.array
def lin(c): c=np.asarray(c,float);return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def picture(p):
    im=bpy.data.images.load(p);W,H=im.size;a=np.empty(W*H*4,np.float32);im.pixels.foreach_get(a);bpy.data.images.remove(im);return a.reshape(H,W,4)[::-1,:,:3].astype(float) # colours as painted (sRGB)
def noise(x,y,seed,s):
    """soft random hills, 0..1"""
    r=np.random.default_rng(seed);G=r.random((64,64));u,v=x/s,y/s;i,j=np.floor(u).astype(int),np.floor(v).astype(int);f,g=u-i,v-j;f,g=f*f*(3-2*f),g*g*(3-2*g);q=lambda a,b:G[a%64,b%64]
    return (q(i,j)*(1-f)+q(i+1,j)*f)*(1-g)+(q(i,j+1)*(1-f)+q(i+1,j+1)*f)*g
def material(name,rough=.95,up=False,flat=None):
    m=bpy.data.materials.new(name);m.use_nodes=True;N=m.node_tree;b=N.nodes['Principled BSDF'];b.inputs['Roughness'].default_value=rough;b.inputs['Specular IOR Level'].default_value=.1
    if flat is None: c=N.nodes.new('ShaderNodeVertexColor');c.layer_name='Col';N.links.new(c.outputs[0],b.inputs['Base Color'])
    else: b.inputs['Base Color'].default_value=(*flat,1)
    if up: # thin blades: light goes through them
        f=N.nodes.new('ShaderNodeBsdfDiffuse');t=N.nodes.new('ShaderNodeBsdfTranslucent');a=N.nodes.new('ShaderNodeAddShader');[N.links.new(c.outputs[0],q.inputs[0]) for q in(f,t)];N.links.new(f.outputs[0],a.inputs[0]);N.links.new(t.outputs[0],a.inputs[1]);N.links.new(a.outputs[0],N.nodes['Material Output'].inputs['Surface'])
    return m
def mesh(name,V,F,C=None,mat=None,smooth=False):
    m=bpy.data.meshes.new(name);F=np.asarray(F);k=F.shape[1];m.vertices.add(len(V));m.vertices.foreach_set('co',np.asarray(V,np.float32).ravel());m.loops.add(F.size);m.loops.foreach_set('vertex_index',F.astype(np.int32).ravel());m.polygons.add(len(F));m.polygons.foreach_set('loop_start',np.arange(0,F.size,k,dtype=np.int32));m.update(calc_edges=True)
    if C is not None: a=m.color_attributes.new('Col','FLOAT_COLOR','POINT');a.data.foreach_set('color',np.c_[C,np.ones(len(C))].astype(np.float32).ravel())
    if smooth: m.polygons.foreach_set('use_smooth',np.ones(len(F),bool))
    if mat: m.materials.append(mat)
    o=bpy.data.objects.new(name,m);bpy.context.scene.collection.objects.link(o);return o
def dense(L,step=.1):
    """points along a line of ground places with widths"""
    L=A(L,float);t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(L[:,:2],axis=0),axis=1))];n=max(4,int(t[-1]/step));u=np.linspace(0,t[-1],n);P=np.stack([np.interp(u,t,L[:,k]) for k in range(L.shape[1])],1);k=max(1,n//(3*len(L)))
    for _ in range(3*k): P[1:-1]=.25*P[:-2]+.5*P[1:-1]+.25*P[2:]
    return P
def build(n,J,K,opt):
    t0=time.time();bpy.ops.wm.read_factory_settings(use_empty=True);Sc=bpy.context.scene;d=K.D(n);src=d+'/concept.png';im=picture(src);H,W=im.shape[:2];rng=np.random.default_rng(3)
    M={};G={};miss=[]
    for k,t in J['things'].items():
        p=K.modelfile(n,k,t)
        if not p: miss.append(k);continue
        O=K.bring(p);v=[K.verts(o) for o in O];q=np.vstack(v);lo,hi=q.min(0),q.max(0);c=A([(lo[0]+hi[0])/2,(lo[1]+hi[1])/2,lo[2]]);h=hi[2]-lo[2];M[k]=S.extremes((q-c)/h);G[k]=(O,c,h)
    C,P,Z,e,T=K.solved(n,J,M)
    # ---- ground
    gr=J.get('ground') or {};bx=A([l['box'] for l in J['places']],float);free=np.ones((H,W),bool)
    for b in bx.astype(int): free[max(0,b[1]-8):b[3]+8,max(0,b[0]-8):b[2]+8]=False
    def tone(pts,r=9): return A([np.median(im[max(0,int(y)-r):int(y)+r,max(0,int(x)-r):int(x)+r].reshape(-1,3),0) for x,y in pts])
    hz=H/2-C.f*math.tan(C.p);base=gr.get('colour_at') or []
    if not base: yy=[(x,y) for x in range(40,W-40,60) for y in range(int(max(hz+60,H*.45)),H-20,50) if free[y,x]];tn=tone(yy);md=np.median(tn,0);base=[q for q,c in zip(yy,tn) if np.abs(c-md).sum()<.18] or yy
    g0=tone(base);pt=A([p['at'] for p in P]);R=max(14.,np.abs(pt).max()*1.15);st=.05 if R<20 else R/400;xs=np.arange(-R,R,st);ys=np.arange(-2,1.9*R,st);X,Y=np.meshgrid(xs,ys);X,Y=X.ravel(),Y.ravel()
    k=np.clip((noise(X,Y,1,.9)*.35+noise(X*.55,Y,2,.22)*.65)*1.7-.35,0,1);srt=g0[np.argsort(g0.sum(1))];col=srt[(k*(len(srt)-1)).astype(int)];Zg=.05*noise(X,Y,4,2.6);end=gr.get('ends_at');de=float(C.ground(W/2,max(end,hz+4))[1]) if end else None;fall=lambda x,y:0. if de is None else -.035*np.maximum(np.hypot(x,y)-de,0)**2;path=np.full(len(X),9.);LN=[];clean=bool(gr.get('clean'));row=None
    if clean: # plain ground: only the soft change of colour from near to far, as the picture has it
        fp=free.copy()
        for q in gr.get('paths',[]):
            for x,y,b in dense(q['line'],8.): fp[max(0,int(y)-12):int(y)+12,max(0,int(x-b*.7)):int(x+b*.7)]=False
        ry=[y for y in range(6,H-6,12) if y>hz+10 and fp[y-6:y+6].sum()>400];rc=A([np.median(im[y-6:y+6][fp[y-6:y+6]],0) for y in ry]);n_=max(1,len(ry)//16);rc=np.stack([np.convolve(np.pad(rc[:,k_],n_,'edge'),np.ones(2*n_+1)/(2*n_+1),'valid') for k_ in range(3)],1);rd=A([float(C.ground(W/2,y)[1]) for y in ry]);so=np.argsort(rd);row=lambda y:np.stack([np.interp(y,rd[so],rc[so,k_]) for k_ in range(3)],1);col=row(Y)*(.985+.03*noise(X,Y,1,1.3))[:,None]
        bas=np.stack([np.interp(np.arange(H),ry,rc[:,k_]) for k_ in range(3)],1);soft=np.cumsum(np.pad(im/np.maximum(bas[:,None],.02),((0,0),(4,3),(0,0)),'edge'),1);soft=(soft[:,7:]-np.pad(soft,((0,0),(1,0),(0,0)))[:,:W])/7;soft=soft[:,:W]
        for q in gr.get('paths',[]): # the line was read at a few places; between them the path itself shows the way
            D=dense(q['line'],12.);t_=np.median([soft[int(min(H-1,max(0,y))),int(min(W-1,max(0,x)))] for x,y,_ in q['line']],0);o=[]
            for x,y,b in D[::2]:
                y_=int(min(H-1,max(0,y)));z=soft[y_]-1;d_=t_-1;on=(z@d_)/max(d_@d_,1e-9)>.5;on&=free[y_]|(np.abs(np.arange(W)-x)<b*.3);w0=np.r_[0,np.where(np.diff(on.astype(int))!=0)[0]+1,W];rn=[(a_,b_) for a_,b_ in zip(w0[:-1],w0[1:]) if on[a_] and b_-a_>.3*b]
                rn=[(max(0,x-(a_+b_)/2 if x>b_ else a_-x if x<a_ else 0),a_,b_) for a_,b_ in rn]
                if rn and min(rn)[0]<1.6*b: _,a_,b_=min(rn);o.append([(a_+b_)/2,y,min(b_-a_,1.5*b)])
            if len(o)>=.5*len(D[::2]): q['line']=o
    for q in gr.get('paths',[]):
        L=A(q['line'],float);w=C.ground(L[:,0],np.maximum(L[:,1],hz+12));wd=L[:,2]*np.linalg.norm(np.c_[w,np.full(len(w),-C.h)],axis=1)/C.f
        if L[-1,1]>H-60 or L[0,1]>H-60: e_=0 if L[0,1]>H-60 else -1;o_=1 if e_==0 else -2;x_=w[e_]+(w[e_]-w[o_])/np.linalg.norm(w[e_]-w[o_])*3;w=np.insert(w,0 if e_==0 else len(w),x_,0);wd=np.insert(wd,0 if e_==0 else len(wd),wd[e_]);L=np.insert(L,0 if e_==0 else len(L),L[e_],0) # runs on out of the picture
        D=dense(np.c_[w,wd]);LN.append(D);dist=np.full(len(X),9.)
        for a in range(0,len(D),40): b=D[a:a+41];near=np.where((X>b[:,0].min()-3)&(X<b[:,0].max()+3)&(Y>b[:,1].min()-3)&(Y<b[:,1].max()+3))[0];dd=np.sqrt((X[near][:,None]-b[:,0])**2+(Y[near][:,None]-b[:,1])**2);i=dd.argmin(1);dist[near]=np.minimum(dist[near],dd[np.arange(len(near)),i]-b[i,2]/2)
        c=tone([(min(W-12,max(12,x)),min(H-12,y)) for x,y,_ in L]);c=c[np.argsort(c.sum(1))][len(c)//4:];rag=dist+(.22*(noise(X,Y,7,.35)-.5)+.12*(noise(X,Y,8,.13)-.5))*(.35 if clean else 1);u=np.clip(.5-rag/(.08 if clean else .035),0,1)[:,None];kk=np.clip(noise(X,Y,9,.6)*1.4-.2,0,1);pc=c[(kk*(len(c)-1)).astype(int)]*(.97+.05*noise(X,Y,10,.16))[:,None]
        if clean: ra=tone([(min(W-12,max(12,x)),min(H-12,y)) for x,y,_ in L])/np.maximum(row(w[:,1]),.02);ra=np.median(ra[np.argsort(-np.abs(ra-1).sum(1))][:max(2,len(ra)//2)],0);pc=col*ra
        edge=0*u if clean else np.exp(-(rag/.045)**2)[:,None]*.2;col=(col*(1-u)+pc*u)*(1-edge);Zg-=.035*np.clip(.5-dist/.25,0,1);path=np.minimum(path,dist)
        if q.get('what')=='water': Zg-=.12*np.clip(.5-dist/.2,0,1)
    z_m=float(Zg.mean());ny,nx=len(ys),len(xs);i=np.arange((ny-1)*(nx-1));r,c_=i//(nx-1),i%(nx-1);a=r*nx+c_;gm=material('Ground');mesh('Ground',np.c_[X,Y,Zg-z_m+fall(X,Y)],np.c_[a,a+1,a+nx+1,a+nx],lin(np.clip(col,0,1)),gm,True)
    far=np.median(g0,0) if row is None else row(A([1e4]))[0];b=400;zf=-.12
    if de is None: mesh('GroundFar',[(-b,-b,zf),(b,-b,zf),(b,b,zf),(-b,b,zf)],[(0,1,2,3)],np.tile(lin(far),(4,1)),gm)
    def ground(x,y): return .05*noise(x,y,4,2.6)-z_m+fall(x,y)
    # ---- grass, flowers, pebbles
    if gr.get('grass',True):
        m=int(gr.get('tufts',16000));y=C.h*.6+(R*1.7)*rng.random(m*3)**1.6;x=(rng.random(m*3)-.5)*2*(W/2/C.f*y*1.25+1.5);i=np.clip(((y-ys[0])/st).astype(int),0,ny-1)*nx+np.clip(((x-xs[0])/st).astype(int),0,nx-1);ok=(path[i]>.03)&(noise(x,y,12,1.1)>.42);x,y,i=x[ok][:m],y[ok][:m],i[ok][:m];nb=7;s=.05+.07*rng.random(len(x))
        for l,p in zip(J['places'],P): # grass round the feet of things
            if J['things'][l['thing']].get('clean'): continue
            q=(M[l['thing']] if l['thing'] in M else T[l['thing']]['pts'])*p['high'];q=S.spin(q[q[:,2]<.12*p['high']],p['turn'])[:,:2]
            if len(q)<3: continue
            a=np.arctan2(*(q-q.mean(0)).T[::-1]);q=q[np.argsort(a)];q=np.vstack([q,q[:1]]);le=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))];n_=int(np.clip(le[-1]*7,8,130));t=rng.random(n_)*le[-1];g=np.stack([np.interp(t,le,q[:,j]) for j in(0,1)],1)*1.04+rng.normal(size=(n_,2))*.05+p['at'];ig=np.clip(((g[:,1]-ys[0])/st).astype(int),0,ny-1)*nx+np.clip(((g[:,0]-xs[0])/st).astype(int),0,nx-1);ok=path[ig]>0;g,ig=g[ok],ig[ok];x,y,i=np.r_[x,g[:,0]],np.r_[y,g[:,1]],np.r_[i,ig];s=np.r_[s,np.minimum(.1+.12*rng.random(len(g)),.35*p['high'])]
        V=[];V=[];q=np.repeat(np.arange(len(x)),nb);an=rng.random(len(q))*6.28;le=s[q]*(.7+.6*rng.random(len(q)));lean=.55*le*rng.random(len(q));w_=.016+.15*le;bx_,by_=x[q]+.05*rng.normal(size=len(q))*s[q]/.1,y[q]+.05*rng.normal(size=len(q))*s[q]/.1;z0=ground(bx_,by_)-.01;cx,sx=np.cos(an),np.sin(an)
        V=np.stack([np.c_[bx_-sx*w_/2,by_+cx*w_/2,z0],np.c_[bx_+sx*w_/2,by_-cx*w_/2,z0],np.c_[bx_+cx*lean,by_+sx*lean,z0+le]],1).reshape(-1,3);cc=col[i][q]*(.93+.16*rng.random(len(q)))[:,None];CC=np.stack([cc*.72,cc*.72,np.clip(cc*.98,0,1)],1).reshape(-1,3);mesh('Grass',V,np.arange(len(V)).reshape(-1,3),lin(np.clip(CC,0,1)),material('Grass',up=True))
    F=gr.get('flowers',[])
    if F:
        V=[];Q=[];CC=[]
        for (x,y) in F:
            g=C.ground(x,max(y,hz+12))
            for _ in range(2):
                px,py=g+rng.normal(size=2)*.13;z=.13+.07*rng.random();z0=float(ground(A([px]),A([py]))[0])
                for a in np.arange(7)*2*np.pi/7: k=len(V);r=.045;V+=[(px,py,z0+z),(px+r*math.cos(a-.35),py+r*math.sin(a-.35),z0+z+.012),(px+1.25*r*math.cos(a),py+1.25*r*math.sin(a),z0+z+.008),(px+r*math.cos(a+.35),py+r*math.sin(a+.35),z0+z+.012)];Q.append((k,k+1,k+2,k+3));CC+=[(.96,.95,.9)]*4
                k=len(V);V+=[(px-.017,py-.017,z0+z+.02),(px+.017,py-.017,z0+z+.02),(px+.017,py+.017,z0+z+.02),(px-.017,py+.017,z0+z+.02)];Q.append((k,k+1,k+2,k+3));CC+=[(.95,.75,.15)]*4;k=len(V);V+=[(px-.006,py,z0),(px+.006,py,z0),(px+.004,py,z0+z),(px-.004,py,z0+z)];Q.append((k,k+1,k+2,k+3));CC+=[tuple(far*.8)]*4
        mesh('Flowers',V,Q,lin(A(CC)),material('Flowers'))
    if LN and gr.get('pebbles',not clean):
        import bmesh
        for D in LN:
            for _ in range(int(len(D)*.1*1.6)):
                q=D[rng.integers(len(D))];o_=(rng.random()-.5)*.8*q[2];x,y=q[0]+o_,q[1]+(rng.random()-.5)*.3;b=bmesh.new();bmesh.ops.create_icosphere(b,subdivisions=1,radius=1);r=.03+.05*rng.random()**2
                me=bpy.data.meshes.new('Pebble');[setattr(v,'co',Vector((v.co.x*r*1.3,v.co.y*r,v.co.z*r*.55))*(.85+.3*rng.random())) for v in b.verts];b.to_mesh(me);b.free();ob=bpy.data.objects.new('Pebble',me);Sc.collection.objects.link(ob);ob.location=(x,y,float(ground(A([x]),A([y]))[0])-.02);ob.rotation_euler[2]=rng.random()*6;m_=bpy.data.materials.get('Pebble') or material('Pebble',flat=lin(A([.60,.55,.48])));me.materials.append(m_)
    # ---- things
    rep=[];grey=material('Missing',flat=(.5,.5,.5))
    for i,(l,p) in enumerate(zip(J['places'],P)):
        k=l['thing'];g=float(ground(A([p['at'][0]]),A([p['at'][1]]))[0]);rt=p['turn']+(i*1.9 if J['things'][k].get('tree') else 0);em=bpy.data.objects.new(f'{i+1:02d} {k}',None);Sc.collection.objects.link(em);em.location=(*p['at'],g);em.rotation_euler[2]=rt
        if k in G:
            O,c,h=G[k];s=p['high']/h;em.scale=(s,s,s)
            for o in O: q=o.copy();Sc.collection.objects.link(q);q.parent=em;q.matrix_parent_inverse=Matrix();q.matrix_basis=Matrix.Translation(-Vector(c))@o.matrix_basis
        else: q=S.stand_in(J['things'][k]['size'],J['things'][k].get('round'))*p['high'];m_=len(q)//2;F_=[(j,(j+1)%m_,(j+1)%m_+m_,j+m_) for j in range(m_)];o=mesh('missing '+k,q,F_,None,grey);o.parent=em
        rep.append(dict(thing=k,at=[round(v,3) for v in p['at']]+[round(g,3)],turn=round(math.degrees(rt),1),high=round(p['high'],3)))
    # ---- light: a white sheet on the ground is as bright as its colour, so the picture's own colours come out
    sun=J.get('sun');el=math.radians(48);az=math.radians(-60) # where the light comes from, seen from above
    if sun: q=C.ground(A([sun[0][0],sun[1][0]],float),np.maximum(A([sun[0][1],sun[1][1]],float),hz+12));v=q[0]-q[1];az=math.atan2(v[1],v[0])
    else: az=math.radians(-35)
    dv=Vector((math.cos(az)*math.cos(el),math.sin(az)*math.cos(el),math.sin(el)));li=bpy.data.lights.new('Sun','SUN');li.energy=math.pi*.66/math.sin(el);li.color=(1,.97,.91);li.angle=math.radians(2);o=bpy.data.objects.new('Sun',li);Sc.collection.objects.link(o);o.rotation_euler=dv.to_track_quat('Z','Y').to_euler()
    w=bpy.data.worlds.new('Sky');Sc.world=w;w.use_nodes=True;N=w.node_tree;bg=N.nodes['Background'];bg.inputs[0].default_value=(.86,.93,1,1);bg.inputs[1].default_value=.44;up=[im[y][free[y]].mean(0) for y in(4,14) if free[y].any()];sk=lin(up[0] if up else A([.75,.85,.97]));lp=N.nodes.new('ShaderNodeLightPath');b2=N.nodes.new('ShaderNodeBackground');b2.inputs[0].default_value=(*sk,1);mx=N.nodes.new('ShaderNodeMixShader');N.links.new(lp.outputs['Is Camera Ray'],mx.inputs[0]);N.links.new(bg.outputs[0],mx.inputs[1]);N.links.new(b2.outputs[0],mx.inputs[2]);N.links.new(mx.outputs[0],N.nodes['World Output'].inputs[0])
    cm=bpy.data.cameras.new('Picture');cm.sensor_width=36;cm.lens=36*C.f/W;cm.clip_end=2000;co=bpy.data.objects.new('Picture',cm);Sc.collection.objects.link(co);Sc.camera=co;co.location=(0,0,C.h);co.rotation_euler=(math.pi/2-C.p,0,0)
    Sc.render.engine='CYCLES';pr=bpy.context.preferences.addons['cycles'].preferences;pr.compute_device_type='METAL';pr.get_devices();[setattr(x,'use',x.type=='METAL') for x in pr.devices];Sc.cycles.device='GPU';Sc.cycles.samples=48 if 'good' in opt else 16;Sc.cycles.use_denoising=True;Sc.view_settings.view_transform='Standard'
    # ---- colours: every thing gets the mean colour of its own sheet, in this light
    def flat_ids():
        em=bpy.data.materials.new('ids');em.use_nodes=True;N=em.node_tree;e=N.nodes.new('ShaderNodeEmission');q=N.nodes.new('ShaderNodeObjectInfo');N.links.new(q.outputs['Color'],e.inputs[0]);N.links.new(e.outputs[0],N.nodes['Material Output'].inputs[0]);return em
    names=sorted(k for k in G if os.path.exists(f'{d}/pictures/{k}-sheet.png'))
    if names:
        q=dict(s=Sc.cycles.samples,f=Sc.cycles.pixel_filter_type if hasattr(Sc.cycles,'pixel_filter_type') else None);z_=.5;Sc.render.resolution_x=int(W*z_);Sc.render.resolution_y=int(H*z_);f=d+'/tmp.png';Sc.render.filepath=f;Sc.cycles.samples=12;bpy.ops.render.render(write_still=True);a=lin(picture(f))
        for o in bpy.data.objects:
            if o.type=='MESH': k=o.parent.name.split(' ',1)[1] if o.parent else '';o.color=((names.index(k)+1)/(len(names)+1) if k in names else 0,0,0,1)
        vl=Sc.view_layers[0];vl.material_override=flat_ids();Sc.cycles.samples=1;Sc.cycles.use_denoising=False;Sc.cycles.filter_width=.01;Sc.view_settings.view_transform='Raw';bpy.ops.render.render(write_still=True);b=picture(f);b=np.where(b[:,:,1:].max(2)<.02,b[:,:,0],0);vl.material_override=None;Sc.cycles.samples=q['s'];Sc.cycles.use_denoising=True;Sc.cycles.filter_width=1.5;Sc.view_settings.view_transform='Standard';os.remove(f)
        b=lin(b) if abs(b.max()*(len(names)+1)-round(b.max()*(len(names)+1)))>.2 else b;ID=np.round(b*(len(names)+1)).astype(int)
        for j,k in enumerate(names):
            m=ID==j+1
            if m.sum()<60: continue
            sh=picture(f'{d}/pictures/{k}-sheet.png');bgc=np.median(sh[:12].reshape(-1,3),0);w_=np.abs(sh-bgc).sum(2)>.16;w_[:,-1]=False;want=lin(sh[w_][::7]).mean(0);got=a[m].mean(0);g_=np.clip(want/np.maximum(got,1e-3),*((.8,1.45) if J['things'][k].get('carve') else (.55,2.4)));hi_=np.percentile(a[m],96,axis=0);g_=g_*min(1,float(np.min(np.maximum(.86/np.maximum(hi_*g_,1e-3),.5))));seen=set()
            for o in G[k][0]:
                for sl in o.data.materials:
                    if sl is None or sl.name in seen or not sl.use_nodes: continue
                    seen.add(sl.name);T_=sl.node_tree
                    for n_ in list(T_.nodes):
                        if n_.type!='BSDF_PRINCIPLED': continue
                        i_=n_.inputs['Base Color'];x_=T_.nodes.new('ShaderNodeMix');x_.data_type='RGBA';x_.blend_type='MULTIPLY';x_.inputs[0].default_value=1;x_.inputs[7].default_value=(*g_,1)
                        if i_.links: T_.links.new(i_.links[0].from_socket,x_.inputs[6])
                        else: x_.inputs[6].default_value=i_.default_value
                        T_.links.new(x_.outputs[2],i_)
            print('COLOUR',k,np.round(want,3),np.round(got,3),np.round(g_,2),flush=True)
    def shot(f,z=1.): Sc.render.resolution_x=int(W*z);Sc.render.resolution_y=int(H*z);Sc.render.filepath=f;bpy.ops.render.render(write_still=True)
    shot(d+'/render.png',1. if 'good' in opt else .75);K.run('magick',src,'(',d+'/render.png','-resize',f'{W}x{H}!',')','+append','-quality','90',d+'/compare.jpg')
    mid=Vector((float(np.median(pt[:,0])),float(np.median(pt[:,1])),1.));dd=max(mid.y*1.05,1.25*float(np.percentile(np.hypot(pt[:,0]-mid.x,pt[:,1]-mid.y),90))*C.f/(W/2));views=[]
    for nm,az_,el_ in(('left',-50,20),('right',50,24),('above',0,58)): a_,b_=math.radians(az_),math.radians(el_);q=Vector((math.sin(a_)*math.cos(b_),-math.cos(a_)*math.cos(b_),math.sin(b_)));co.location=mid+q*dd;co.rotation_euler=q.to_track_quat('Z','Y').to_euler();shot(f'{d}/view-{nm}.png',.6);views.append(f'{d}/view-{nm}.png')
    K.run('magick',*views,'+append','-quality','88',d+'/views.jpg');co.location=(0,0,C.h);co.rotation_euler=(math.pi/2-C.p,0,0)
    json.dump(dict(camera=dict(height=C.h,down=math.degrees(C.p),lens=C.f/W),places=rep),open(d+'/placed.json','w'),indent=1)
    if 'good' in opt: bpy.ops.wm.save_as_mainfile(filepath=d+'/scene.blend',compress=True)
    if miss: K.say('no model yet, grey blocks instead: '+', '.join(miss))
    for i,(l,p) in enumerate(zip(J['places'],P)):
        sz=math.sqrt((l['box'][2]-l['box'][0])*(l['box'][3]-l['box'][1]))
        if p['off']>.2*sz: K.say(f'LOOK place {i+1} ({l["thing"]}): {p["off"]:.0f} points away from its box in the picture')
    K.say(f'{len(P)} things placed, {time.time()-t0:.0f} s. Look at work/{n}/compare.jpg (left the picture, right yours) and work/{n}/views.jpg')
