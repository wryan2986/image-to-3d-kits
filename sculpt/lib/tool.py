import sys,os,json,math,time,subprocess,shutil
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy,numpy as np,sdf as S,make as K,look as L,pics as P
HERE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));A=sys.argv[sys.argv.index('--')+1:];FIT='--fitted' in A;ONLY=next((a[7:].split(',') for a in A if a.startswith('--only=')),None);A=[a for a in A if a!='--fitted' and not a.startswith('--only=')]
class Stop(Exception): pass
def say(*a): print('>>',*a,flush=True)
D=lambda n:f'{HERE}/work/{n}'
def read(n):
    p=D(n)+('/figure-fitted.json' if FIT else '/figure.json')
    if not os.path.exists(p): raise Stop(f'there is no work/{n}/figure.json')
    try: return json.load(open(p))
    except json.JSONDecodeError as e: q=open(p).read().split('\n');raise Stop(f'figure.json is not valid. Line {e.lineno}: {e.msg}: {q[e.lineno-1].strip()[:120]}')
def boot(n,only=None,h=None,tell=False):
    bpy.ops.wm.read_factory_settings(use_empty=True);js=read(n);t=time.time();F=K.Figure(js,P.fitted(P.Pics(n),js) if os.path.exists(D(n)+'/figure-pictures.json') else None).all();O,k=L.objects(F,h,only=only or ONLY,keep=D(n)+'/.keep',tell=tell);say(f'{len(O)} pieces, {k} faces, {time.time()-t:.0f} s');[say('  WRONG:',e) for e in F.err];F.box=[np.min([U.lo for U in F.P],0),np.max([U.hi for U in F.P],0)];O+=joined(js,F,h,tell,list(O)) if not only and not ONLY else [];kept(n,O) if not only and not ONLY else 0;return js,F,O
def kept(n,O):
    """the finished shapes, so that a question about them needs no new build"""
    z={}
    for i,(_,b) in enumerate(O):
        m=b.data;v=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get('co',v);m.calc_loop_triangles();f=np.empty(len(m.loop_triangles)*3,np.int32);m.loop_triangles.foreach_get('vertices',f);z[f'v{i}']=v.reshape(-1,3);z[f'f{i}']=f.reshape(-1,3)
    np.savez(D(n)+'/.last.npz',names=np.array([b.name for _,b in O]),**z)
def scraps(O,own):
    """long hair or a beard that goes down into the clothes: the tips that come out again further down are cut off, they look like torn paper"""
    from mathutils.bvhtree import BVHTree
    def co(b): V=np.empty(len(b.data.vertices)*3,np.float32);b.data.vertices.foreach_get('co',V);return V.reshape(-1,3)
    T_=[]
    for U,b in own:
        if any(c.get('type') in('hang','rod','cage','glasses','ring','bell','trim','open') for c in (getattr(U,'q',None) or {}).get('shapes',[])): continue
        V=co(b)
        if len(V)<2000: continue
        T_.append((V.min(0),V.max(0),b))
    for U,b in O:
        if not any(c.get('type') in('mass','locks') for c in (getattr(U,'q',None) or {}).get('shapes',[])): continue
        V=co(b);n=len(V);inn=np.zeros(n,bool)
        for lo,hi,o in T_:
            k=np.where(((V>lo)&(V<hi)).all(1)&~inn)[0]
            if not len(k): continue
            t=BVHTree.FromObject(o,bpy.context.evaluated_depsgraph_get())
            for i in k:
                p,q,_,d=t.find_nearest(V[i])
                if p is not None and (V[i]-np.array(p))@np.array(q)<0: inn[i]=True
        if not inn.any(): continue
        e=np.empty(len(b.data.edges)*2,np.int32);b.data.edges.foreach_get('vertices',e);e=e.reshape(-1,2);g=e[~inn[e].any(1)];L=np.arange(n)
        while True:
            m=L[g].min(1);K=L.copy();np.minimum.at(K,L[g[:,0]],m);np.minimum.at(K,L[g[:,1]],m);np.minimum.at(K,g[:,0],m);np.minimum.at(K,g[:,1],m);K=K[K]
            if (K==L).all(): break
            L=K
        c=np.bincount(L[~inn],minlength=n);x=e[inn[e].sum(1)==1];cut=np.zeros(n,bool);cut[L[np.where(inn[x[:,0]],x[:,1],x[:,0])]]=True;bad=cut&(c>0)&(c<.05*c.max())
        out=~inn&bad[L]
        if not out.any(): continue
        import bmesh
        B=bmesh.new();B.from_mesh(b.data);B.verts.ensure_lookup_table();bmesh.ops.delete(B,geom=[B.verts[int(i)] for i in np.where(out)[0]],context='VERTS');B.to_mesh(b.data);B.free();b.data.update();say(f'    {b.name}: {int(bad.sum())} loose tips that came out of the clothes again are cut off')
def joined(js,F,h,tell,own=(),given=None):
    """other figures that sit on this one, like a head built on its own: join('NAME_head')"""
    from mathutils import Matrix;o=[]
    if os.environ.get('KIT_BODY'): return o # ./build NAME --body: the head is left away, for quick rounds on the body
    for j in js.get('joins',[]):
        n=j['name'];q=dict(read(n));t=time.time();old_={b.name for b in bpy.data.objects};q.get('ink') and q.update(ink=dict(q['ink'],wide=(js['ink']['wide'] if js.get('ink') and q.get('glow')==js.get('glow')==.6 else .0022)/j['scale']));G=(given or {}).get(n);I=G.pics if G else P.fitted(P.Pics(n),q);G=G or K.Figure(q,I).all();was=L.QUICK;L.QUICK=max(was,1.7);O,k=L.objects(G,h,keep=D(n)+'/.keep',tell=tell);L.QUICK=was;s=j['scale'];M=Matrix.Translation(j['at'])@Matrix.Scale(s,4);say(f'  + {n}: {len(O)} pieces, {k} faces, {time.time()-t:.0f} s');[say('  WRONG:',e) for e in G.err]
        for b in bpy.data.objects: # its drawn outlines come along
            if b.name.startswith('ink ') and b.name not in old_: b.data.transform(M)
        if any(c.get('type')=='cutout' for p in js.get('pieces',[]) for c in p.get('shapes',[])): # a flat body goes on up behind the head: the round neck of the head picture is not needed
            for U,b in O: b.name.split(' ')[0]=='neck' and bpy.data.objects.remove(b)
            O=[(U,b) for U,b in O if U.name.split(' ')[0]!='neck']
        cut_=lambda U:any(c.get('type')=='cutout' for c in (getattr(U,'q',None) or {}).get('shapes',[]));mine=[b for U,b in own or [] if cut_(U)];its=[b for U,b in O if cut_(U)]
        if mine and its: # one flat sheet: the head is as thick as the body and lies in one plane with it
            def co(b): V=np.empty(len(b.data.vertices)*3,np.float32);b.data.vertices.foreach_get('co',V);return V.reshape(-1,3)
            A_=co(max(mine,key=lambda b:len(b.data.vertices)));A_=A_[A_[:,2]>np.quantile(A_[:,2],.75)];B_=co(max(its,key=lambda b:len(b.data.vertices)));a0,a1=np.quantile(A_[:,1],[.02,.98]);b0,b1=np.quantile(B_[:,1],[.02,.98])*s+j['at'][1];k_=float(np.clip((a1-a0)/(b1-b0),.6,1.5));M=Matrix.Translation((0,float((a0+a1)/2-k_*(b0+b1)/2),0))@Matrix.Diagonal((1,k_*1.02,1,1))@M;say(f'    the flat head is made as thick as the flat body: x {k_:.2f}')
        moved=0
        for U,b in O:
            b.data.transform(M);b.name=n+' '+b.name
            if getattr(F,'tuck',None): V=np.empty(len(b.data.vertices)*3,np.float32);b.data.vertices.foreach_get('co',V);e=np.empty(len(b.data.edges)*2,np.int32);b.data.edges.foreach_get('vertices',e);V,k_=F.tuck(V.reshape(-1,3).astype(float),E=e.reshape(-1,2));moved+=k_;k_ and (b.data.vertices.foreach_set('co',V.astype(np.float32).ravel()),b.data.update())
        if moved: say(f'    {moved} dots of it pushed in behind this figure')
        if getattr(F,'give',None) and own:
            H=[]
            for _,b in O: V=np.empty(len(b.data.vertices)*3,np.float32);b.data.vertices.foreach_get('co',V);H.append(V.reshape(-1,3))
            H=np.concatenate(H);gone=0
            for _,b in own:
                V=np.empty(len(b.data.vertices)*3,np.float32);b.data.vertices.foreach_get('co',V);e=np.empty(len(b.data.edges)*2,np.int32);b.data.edges.foreach_get('vertices',e);V,k_=F.give(H,V.reshape(-1,3).astype(float),e.reshape(-1,2));gone+=k_;k_ and (b.data.vertices.foreach_set('co',V.astype(np.float32).ravel()),b.data.update())
            if gone: say(f'    {gone} dots of this figure pushed in behind it')
        if own: scraps(O,own)
        a=np.array(j['at']);F.box=[np.minimum(F.box[0],np.min([U.lo for U in G.P],0)*s+a),np.maximum(F.box[1],np.max([U.hi for U in G.P],0)*s+a)];o+=O
    return o
VIEW=dict(front=0,left=90,back=180,right=-90,quarter=28,quarter2=-28,three=40)
def look(a):
    """./kit look NAME view,view [x,y,z size] [pixels]"""
    n=a[0];vs=(a[1] if len(a)>1 else 'front,left,back,quarter').split(',');js,F,O=boot(n);L.studio(js);lo,hi=F.box;c=(lo+hi)/2;size=float((hi-lo).max())*1.08;px=900;asp=.9
    if len(a)>2 and ',' in a[2]: q=[float(z) for z in a[2].split(',')];c=q[:3];size=q[3];asp=1.
    if len(a)>3: px=int(a[3])
    os.makedirs(D(n)+'/shots',exist_ok=True);o=[]
    for v in vs: e=0 if v in('front','left','back','right') else 8;p=f'{D(n)}/shots/{v}.png';L.photo(p,VIEW[v] if v in VIEW else float(v),c,size,px,e,asp);o.append(p)
    subprocess.run(['magick',*o,'+append','-quality','92',D(n)+'/look.jpg'],check=True);say(f'look at work/{n}/look.jpg')
def clay(a):
    """./kit clay NAME [x,y,z,size] [angles]: the bare shapes, every piece in a plain colour of its own, no paint. Shows torn rims, gaps, shelves and pieces in the wrong place that the paint hides"""
    import colorsys
    n=a[0];r_=subprocess.run([os.environ.get('KIT_PYTHON','python3'),D(n)+'/make.py'],capture_output=True,text=True)
    if r_.returncode: raise Stop('make.py: '+r_.stderr.strip().splitlines()[-1][:300])
    js,F,O=boot(n);L.studio(js);lo,hi=F.box;q=[float(z) for z in a[1].split(',')] if len(a)>1 and ',' in a[1] else [*((lo+hi)/2),float((hi-lo).max())*1.08];o=[]
    for i,(_,b) in enumerate(O):
        m=bpy.data.materials.new('c');m.use_nodes=True;p=m.node_tree.nodes['Principled BSDF'];p.inputs[0].default_value=(*colorsys.hsv_to_rgb((i*.381966)%1,.45,.75),1);p.inputs['Roughness'].default_value=.7;b.data.materials.clear();b.data.materials.append(m)
    os.makedirs(D(n)+'/shots',exist_ok=True)
    for v in (a[2] if len(a)>2 else '0,35,90,145').split(','): p=f'{D(n)}/shots/clay{v}.png';L.photo(p,float(v),q[:3],q[3],700,6,1.);o.append(p)
    subprocess.run(['magick',*o,'-background','#c9c8c8','-alpha','remove','+append','-quality','92',D(n)+'/clay.jpg'],check=True);say(f'look at work/{n}/clay.jpg')
def new(a):
    """./kit new NAME PICTURE-FOLDER"""
    n,src=a[:2];d=D(n)
    if os.path.exists(d+'/figure-pictures.json') and '--again' not in a: raise Stop(f'work/{n} exists already')
    P.new(n,src,say,Stop)
def place(a):
    """./kit place NAME SHEET LEFT RIGHT TOP"""
    P.place(a[0],a[1],*map(float,a[2:5]));say(f'moved. Look at work/{a[0]}/grid-{a[1]}-front.png')
def big(a):
    """./kit big NAME FRONT.png SIDE.png BACK.png [HEAD-FRONT.png HEAD-SIDE.png HEAD-BACK.png]: large pictures, one view each, on plain green"""
    V=('front','side','back');P.big(a[0],dict(zip(V,a[1:4])),dict(zip(V,a[4:7])));say(f'done. Look at work/{a[0]}/grid-dressed-front.png')
def seat(a):
    """./kit seat NAME: the place of the big head pictures on the figure"""
    P.seat(a[0],say)
def info(a): raise Stop('')
def zoom(a):
    T=P.figkit();n=a[0];shutil.copy(D(n)+'/figure-pictures.json',D(n)+'/.fp');T.info=lambda n:json.load(open(D(n)+'/figure-pictures.json'))
    try: T.zoom(a)
    except T.Stop as e: raise Stop(str(e))
def near(s,v,t,p):
    """how far the model's colours and outline are from the picture, in numbers"""
    X=[]
    for f in(t,p):
        i=bpy.data.images.load(f);w,h=i.size;q=np.empty(w*h*4,np.float32);i.pixels.foreach_get(q);X.append(q.reshape(h,w,4));bpy.data.images.remove(i)
    h,w=np.minimum(X[0].shape[:2],X[1].shape[:2]);a,b=(x[:h,:w] for x in X);m,k=a[...,3]>.6,b[...,3]>.5;e=m.copy()
    for ax in(0,1): e&=np.roll(m,1,ax)&np.roll(m,-1,ax) # the cut-out has a light rim of a dot or so
    g=e&k;d=(b-a)[g][:,:3];say(f'  {s} {v}: outline {100*(1-((e&~k).sum()+(k&~m).sum())/max(m.sum(),1)):.1f}% the same; colour off by {np.abs(d).mean()*255:.0f} of 255 (red {d[:,0].mean()*255:+.0f}, green {d[:,1].mean()*255:+.0f}, blue {d[:,2].mean()*255:+.0f})')
    for f in(t,p): subprocess.run(['magick',f,'-background','#c9c8c8','-flatten',f],check=True)
def compare(a):
    """./kit compare NAME [sets]: picture above, model below, same scale"""
    n=a[0];js,F,O=boot(n,tell=True);L.studio(js,32);bpy.context.scene.render.film_transparent=True;bpy.context.scene.render.image_settings.color_mode='RGBA';I=P.fitted(P.Pics(n),js);os.makedirs(D(n)+'/shots',exist_ok=True);sets=a[1].split(',') if len(a)>1 else ['body'];R=[]
    for s in sets:
        s,_,only=s.partition(':');tp=[];bt=[];ov=[]
        for v in ([only] if only else [v for v in('front','side','back') if v in I.I['sets'][s]]):
            a0,a1,b0,b1=I.box(s,v);H=(b1-b0)*1.06;W=abs(a1-a0)*1.06;asp=W/H;cx,cz=(a0+a1)/2,(b0+b1)/2;c=(cx,0,cz) if v!='side' else (0,cx,cz);px=1000 if only else 760;p=f'{D(n)}/shots/c-{s}-{v}.png';L.photo(p,dict(front=0,side=90,back=180)[v],c,H,px,0,asp);t=f'{D(n)}/shots/r-{s}-{v}.png';subprocess.run(['magick',f'{D(n)}/{s}/{v}.png','-background','none','-resize',f'x{int(px/1.06)}','-gravity','center','-extent',f'{int(px*asp)}x{px}',t],check=True);tp.append(t);bt.append(p);near(s,v,t,p);q=f'{D(n)}/shots/o-{s}-{v}.png';subprocess.run(['magick','(',p,'-colorspace','gray','+level','25%,100%',')','(',t,'-colorspace','gray','-canny','0x1.2+6%+16%','-fill','#ff2010','-opaque','white','-transparent','black',')','-composite',q],check=True);ov.append(q)
        r=f'{D(n)}/shots/both-{s}.png';subprocess.run(['magick','(',*tp,'+append',')','(',*bt,'+append',')','(',*ov,'+append',')','-append' if not only else '+append',r],check=True);R.append(r)
    subprocess.run(['magick',*R,'+append','-quality','92',D(n)+'/compare.jpg'],check=True);say(f'look at work/{n}/compare.jpg')
def font():
    f=next((q for q in('/System/Library/Fonts/Menlo.ttc','/System/Library/Fonts/Helvetica.ttc','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf','C:/Windows/Fonts/arial.ttf') if os.path.exists(q)),None);return ['-font',f] if f else []
STAY=False
def see(a):
    """./kit see NAME ["VIEW ACROSS UP SIZE" ...]: the whole comparison and close-ups of these places in one go: work/NAME/see.jpg"""
    global STAY
    n=a[0];d=D(n);os.path.exists(d+'/see.jpg') and os.remove(d+'/see.jpg');compare([n,'dressed']);STAY=True;o=[]
    subprocess.run(['magick',d+'/compare.jpg','-crop','100%x66.7%+0+0','+repage','-resize','1500x',d+'/shots/s0.jpg'],check=True);o.append(d+'/shots/s0.jpg')
    for i,q in enumerate(a[1:],1): close([n,*q.split()]);t=f'{d}/shots/s{i}.jpg';subprocess.run(['magick',d+'/close.jpg','-resize','1500x',t],check=True);o.append(t)
    turned(n,d+'/shots/turned.jpg');subprocess.run(['magick',d+'/shots/turned.jpg','-resize','1500x',d+'/shots/s9.jpg'],check=True);o.append(d+'/shots/s9.jpg')
    subprocess.run(['magick',*o,'-append','-quality','90',d+'/see.jpg'],check=True);say(f'look at work/{n}/see.jpg')
def turned(n,out):
    """the model turned a quarter to both sides and a little from behind: a face that is right in front and wrong at the side shows here"""
    from mathutils import Vector as V3;V=[tuple(b.matrix_world@V3(v)) for b in bpy.context.scene.objects if b.type=='MESH' and not b.hide_render for v in b.bound_box];V=np.array(V);lo,hi=V.min(0),V.max(0);c=(lo+hi)/2;size=float((hi-lo).max())*1.06;o=[]
    bpy.context.view_layer.material_override=None;bpy.context.scene.cycles.samples=(12 if L.QUICK>1 else 32);bpy.context.scene.cycles.use_denoising=True
    for v in(-45,30,60,135): p=f'{D(n)}/shots/t{v}.png';L.photo(p,float(v),c,size,900,4,.9);o.append(p)
    subprocess.run(['magick',*o,'-background','#c9c8c8','-alpha','remove','+append','-quality','92',out],check=True)
def close(a):
    """./kit close NAME front|side|back ACROSS UP SIZE: one place, large: the picture, the model, the picture with the model's outline. With fine lines and numbers"""
    if len(a)<5: raise Stop('Use it like this: ./kit close NAME front 0 1.75 .5   (view, middle across, middle up, size). In the side view "across" is y')
    n,v=a[:2];cx,cz,H=map(float,a[2:5]);d=D(n)+'/shots';os.makedirs(d,exist_ok=True);js=read(n) if os.path.exists(D(n)+'/figure.json') else {};I=P.fitted(P.Pics(n),js);im=I.img('dressed',v);a0,a1,b0,b1=I.box('dressed',v);h,w=im.shape[:2];N=900;g=-1 if v=='back' else 1
    q=(np.arange(N)+.5)/N-.5;U=cx+g*q*H;V=cz-q*H;ix=((U-a0)/(a1-a0)*w);iy=((b1-V)/(b1-b0)*h)
    fx=np.clip(ix-.5,0,w-1.001);fy=np.clip(iy-.5,0,h-1.001);x0=fx.astype(int);y0=fy.astype(int);tx=(fx-x0)[None,:,None];ty=(fy-y0)[:,None,None];S_=lambda yy,xx:im[np.ix_(yy,xx)];pic=(S_(y0,x0)*(1-tx)+S_(y0,x0+1)*tx)*(1-ty)+(S_(y0+1,x0)*(1-tx)+S_(y0+1,x0+1)*tx)*ty
    out=((ix<0)|(ix>w))[None,:]|((iy<0)|(iy>h))[:,None];pic[out]=0;bg=np.array([.79,.785,.785]);flat=lambda z:z[...,:3]*z[...,3:]+bg*(1-z[...,3:]);T_=[flat(pic)]
    if js:
        if STAY: bpy.context.view_layer.material_override=None;bpy.context.scene.cycles.samples=(12 if L.QUICK>1 else 32);bpy.context.scene.cycles.use_denoising=True
        else: js,F,O=boot(n);L.studio(js,32);bpy.context.scene.render.film_transparent=True;bpy.context.scene.render.image_settings.color_mode='RGBA'
        c=(cx,0,cz) if v!='side' else (0,cx,cz);p=d+'/close-model.png';L.photo(p,dict(front=0,side=90,back=180)[v],c,H,N,0,1.);m=P.load(p);T_.append(flat(m))
        X=bpy.data.materials.new('id');X.use_nodes=True;n_=X.node_tree.nodes;l_=X.node_tree.links;n_.clear();oi=n_.new('ShaderNodeObjectInfo');cr=n_.new('ShaderNodeCombineColor');cr.mode='HSV';cr.inputs[1].default_value=1.;cr.inputs[2].default_value=1.;l_.new(oi.outputs['Random'],cr.inputs[0]);em=n_.new('ShaderNodeEmission');l_.new(cr.outputs[0],em.inputs[0]);l_.new(em.outputs[0],n_.new('ShaderNodeOutputMaterial').inputs[0]);bpy.context.view_layer.material_override=X;bpy.context.scene.cycles.samples=4;bpy.context.scene.cycles.use_denoising=False;L.photo(p+'.id.png',dict(front=0,side=90,back=180)[v],c,H,N,0,1.) # every piece in a colour of its own
        k=P.load(p+'.id.png');e=np.zeros(k.shape[:2],bool)
        for ax in(0,1): e|=np.abs(np.roll(k,1,ax)-k).max(2)>.02;e|=np.abs(np.roll(k,-1,ax)-k).max(2)>.02
        o=flat(pic)*.75+.2;o[e]=[.05,.25,1.];T_.append(o)
    st=next(x for x in(.01,.02,.05,.1,.2) if H/x<=14);dr=[]
    for i,t in enumerate(T_):
        for ax,mid,sg in((1,cx,g),(0,cz,-1)):
            for j in range(int(math.ceil((mid-H/2)/st)),int(math.floor((mid+H/2)/st))+1):
                u=j*st;pos=int(((u-mid)*sg/H+.5)*N)
                if not 0<=pos<N: continue
                if ax: t[:,pos]=t[:,pos]*.55+.45*(np.array([1,.2,.2]) if j==0 else 1.);dr+=['-annotate',f'+{i*N+pos+2}+{N-4}',f'{u:g}']
                else: t[pos]=t[pos]*.55+.45*(np.array([1,.2,.2]) if j==0 else 1.);dr+=['-annotate',f'+{i*N+3}+{max(pos-2,14)}',f'{u:g}']
    A_=np.clip(np.concatenate(T_,1),0,1);subprocess.run(['magick','-size',f'{A_.shape[1]}x{N}','-depth','8','rgb:-',*font(),'-pointsize','17','-stroke','#000000b0','-strokewidth','3',*dr,'-stroke','none','-fill','#ffff60',*dr,'-quality','92',D(n)+'/close.jpg'],input=(A_*255+.5).astype(np.uint8).tobytes(),check=True)
    say(f'look at work/{n}/close.jpg  (left: picture'+(', middle: model, right: picture with the edges of your pieces in blue' if js else '')+f'). Lines every {st:g}')
def parts(a):
    """./kit parts NAME: reads the parts maps"""
    import pmap as PT
    if not a: raise Stop('Use it like this: ./kit parts NAME')
    try: O,t=PT.read(a[0])
    except ValueError as e: raise Stop(str(e))
    [say(x) for x in t];say('part                     across from-to    up from-to      middle          depth from the side picture')
    for k,p in O['parts'].items(): say(f"{k:24s} {p['u'][0]:+.3f} {p['u'][1]:+.3f}   {p['z'][0]:.3f} {p['z'][1]:.3f}   {p['mid'][0]:+.3f} {p['mid'][1]:.3f}   "+(f"y {p['y'][0]:+.3f} {p['y'][1]:+.3f} ({p['side']})" if 'y' in p else ''))
    say(f'look at work/{a[0]}/map/parts-front1.jpg, parts-side1.jpg, parts-back1.jpg')
def prompt(a):
    import pmap as PT
    try: open(D(a[0])+f'/map/prompt{a[1]}.txt','w').write(PT.prompt(a[0],int(a[1])));say(f'map {a[1]}: {sum(q[0]==int(a[1]) for q in PT.table(a[0]))} items')
    except ValueError as e: raise Stop(str(e))
def draft(a):
    """./kit draft NAME: writes the first make.py from the parts maps"""
    import pmap as PT;p=D(a[0])+'/make.py'
    if os.path.exists(p) and '--again' not in a: raise Stop(f'work/{a[0]}/make.py exists already. Add --again to write a new one (the old one is kept as make-before.py)')
    if os.path.exists(p): shutil.copy(p,D(a[0])+'/make-before.py')
    try: t=PT.draft(a[0])
    except ValueError as e: raise Stop(str(e))
    open(p,'w').write(t);say(f'work/{a[0]}/make.py is written')
CMD=dict(seat=seat,clay=clay,draft=draft,prompt=prompt,parts=parts,close=close,place=place,big=big,look=look,new=new,zoom=zoom,compare=compare,see=see)
if __name__=='__main__':
    try:
        if not A or A[0] not in CMD: raise Stop('commands: '+' '.join(CMD))
        CMD[A[0]](A[1:])
    except Stop as e: say('STOP:',e)
    except Exception as e: import traceback;traceback.print_exc();say('STOP: the tool itself failed:',str(e)[:300])
