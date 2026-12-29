"""Pieces -> Blender meshes with their surface, and pictures of them. Colours come from the piece, the grain from a close-up picture laid on from all sides."""
import bpy,numpy as np,math,os,subprocess
import sdf as S
from sdf import A,norm
from mathutils import Vector
HERE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def gpu(Sc):
    """the graphics card of this computer, whatever kind it is; without one the processor draws the pictures"""
    p=bpy.context.preferences.addons['cycles'].preferences
    for t in('METAL','OPTIX','CUDA','HIP','ONEAPI'):
        try: p.compute_device_type=t;p.get_devices()
        except TypeError: continue # this Blender does not know that kind
        if any(d.type==t for d in p.devices): [setattr(d,'use',d.type==t) for d in p.devices];Sc.cycles.device='GPU';return
    Sc.cycles.device='CPU'

def lin(h): c=np.array([int(h[i:i+2],16) for i in(1,3,5)])/255 if isinstance(h,str) else np.asarray(h,float);return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
# grain: which close-up, how large one picture is on a figure 2 high, how deep its relief, how much of its light and dark shows. rough, metal, sheen, soft light under the surface
SURF=dict(
 clay=dict(grain='clay',size=1.1,relief=.7,show=.9,press=.006,rough=.82,cavity=.3),
 smoothclay=dict(grain='clay',size=1.3,relief=.12,show=.25,rough=.55),
 painted=dict(grain='skin_painted',size=.7,relief=.06,show=1.,rough=.75,edge=.25,cavity=.9,form=.8),
 leather=dict(grain='leather_painted',size=.7,relief=.12,show=1.,rough=.62,edge=.9,cavity=.8),
 iron=dict(grain='metal_painted',size=.7,relief=.1,show=1.,rough=.42,metal=.35,edge=1.,cavity=.8),
 cloth=dict(grain='cloth_painted',size=.8,relief=.1,show=.9,rough=.9,edge=.35,cavity=.8),
 cotton=dict(grain='cotton',size=.35,relief=.10,show=.5,rough=.95,sheen=.25,cavity=.35),
 knit=dict(grain='knit',size=.5,relief=.30,show=.45,rough=.95,sheen=.3,cavity=.4), # stitches of knitted wool
 felt=dict(grain='felt',size=.5,relief=.35,show=.8,rough=.95,sheen=.3),
 oilcloth=dict(grain='oilcloth',size=.6,relief=.25,show=.6,rough=.32),
 skin=dict(rough=.5,soft=.12,cavity=.25),
 hair=dict(rough=.45,cavity=.7,strands=1.),
 hairpaint=dict(rough=.6,edge=.5,cavity=.9,strands=.8),
 rubber=dict(grain='cotton',size=.2,relief=.06,show=.15,rough=.42),
 metal=dict(rough=.28,metal=1.,cavity=.4),
 gloss=dict(rough=.06),
 eye=dict(rough=.4),
 plain=dict(rough=.55),
 wood=dict(grain='wood',size=.55,relief=.10,show=.8,rough=.6,cavity=.5),
 cork=dict(grain='cork',size=.5,relief=.35,show=.9,rough=.92,cavity=.5),
 tin=dict(grain='tin',size=.6,relief=.08,show=.8,rough=.36,metal=.45,edge=.5,cavity=.7),
 paper=dict(grain='paper',size=.5,relief=.10,show=.7,rough=.95,cavity=.35),
 wax=dict(rough=.42,soft=.18,cavity=.2),
 glass=dict(rough=.04,coat=.6,cavity=.15), # solid, not see-through
 horn=dict(rough=.35,soft=.05,cavity=.3))
_img={}
import hashlib as _h;LOOK=_h.md5(open(os.path.abspath(__file__)).read().encode()).hexdigest()
def grain(n):
    """a close-up with its own colour taken out: 0.5 = as the piece colour"""
    if n in _img: return _img[n]
    p=f'{HERE}/surfaces/{n}.png'
    if not os.path.exists(p):
        r=f'{HERE}/surfaces/raw/{n}.png'
        if not os.path.exists(r): return None
        subprocess.run(['magick',r,'-gravity','center','-crop','92%x92%+0+0','+repage','-resize','1024x1024!',p],check=True)
    i=bpy.data.images.load(p);q=np.empty(len(i.pixels),np.float32);i.pixels.foreach_get(q);q=q.reshape(-1,4)[:,:3];q=np.where(q<=.04045,q/12.92,((q+.055)/1.055)**2.4);_img[n]=(i,np.maximum(q.mean(0),.02),float((q@[.3,.59,.11]).mean()));return _img[n]
def material(name,m,js):
    """m: like, colour, and any number of SURF to change"""
    q=dict(SURF[m.get('like','plain')]);q.update({k:v for k,v in m.items() if k not in('like','colour','colours','own')})
    if 'cavity' in q: q['cavity']*=js.get('depth',1.)
    bare=q.get('metal',0)>.4 and m.get('picture') is False # metal without paint of the picture: it lives from what it mirrors
    if js.get('pictures') and not m.get('own') and not bare: # the picture brings its own edges, strokes and shine: ours only fill in where it shows nothing
        t=float(js['pictures']);q.update({k:q[k]*(1-c*t) for k,c in(('soft',.85),('edge',.55),('form',.5),('show',.35),('metal',.8)) if k in q});q['rough']=q['rough']+(max(q['rough'],.72)-q['rough'])*t if q['rough']>.1 else q['rough'];q['spec']=.5-.3*t if q['rough']>.1 else .5
    M=bpy.data.materials.new(name);M.use_nodes=True;N=M.node_tree.nodes;L=M.node_tree.links;N.clear();O=N.new('ShaderNodeOutputMaterial');B=N.new('ShaderNodeBsdfPrincipled');L.new(B.outputs[0],O.inputs[0])
    col=N.new('ShaderNodeAttribute');col.attribute_name='Col';c=col.outputs['Color'];B.inputs['Roughness'].default_value=q['rough'];B.inputs['Metallic'].default_value=q.get('metal',0.);B.inputs['Specular IOR Level'].default_value=q.get('spec',.5)
    if q.get('sheen'): B.inputs['Sheen Weight'].default_value=q['sheen'];B.inputs['Sheen Roughness'].default_value=.5
    if q.get('soft'): B.inputs['Subsurface Weight'].default_value=1.;B.inputs['Subsurface Radius'].default_value=(1.,.45,.3);B.inputs['Subsurface Scale'].default_value=q['soft']*.25
    if q.get('coat'): B.inputs['Coat Weight'].default_value=q['coat'];B.inputs['Coat Roughness'].default_value=.15
    g=grain(q['grain']) if q.get('grain') else None
    if g:
        rest=N.new('ShaderNodeAttribute');rest.attribute_name='Rest';mp=N.new('ShaderNodeVectorMath');mp.operation='MULTIPLY_ADD';mp.inputs[1].default_value=(1/q['size'],)*3;mp.inputs[2].default_value=(.37,.41,.33);L.new(rest.outputs['Vector'],mp.inputs[0]);t=N.new('ShaderNodeTexImage');t.image=g[0];t.projection='BOX';t.projection_blend=.35;t.extension='REPEAT' if q['grain']=='knit' else 'MIRROR';L.new(mp.outputs[0],t.inputs[0])
        dv=N.new('ShaderNodeMix');dv.data_type='RGBA';dv.blend_type='DIVIDE';dv.inputs[0].default_value=1.;L.new(t.outputs[0],dv.inputs[6]);dv.inputs[7].default_value=(*g[1],1);dv.clamp_result=False
        mu=N.new('ShaderNodeMix');mu.data_type='RGBA';mu.blend_type='MULTIPLY';mu.inputs[0].default_value=q['show'];mu.clamp_result=False;L.new(c,mu.inputs[6]);L.new(dv.outputs[2],mu.inputs[7]);c=mu.outputs[2]
        b=N.new('ShaderNodeBump');b.inputs['Strength'].default_value=1.;b.inputs['Distance'].default_value=.06*q['relief']*q['size'];L.new(t.outputs[0],b.inputs['Height']);L.new(b.outputs[0],B.inputs['Normal'])
    if js.get('light')=='flat' and not bare:
        E=N.new('ShaderNodeEmission');L.new(c,E.inputs[0]);X=N.new('ShaderNodeMixShader');X.inputs[0].default_value=js.get('glow',.5)*(.45 if m.get('own') else 1);L.new(B.outputs[0],X.inputs[1]);L.new(E.outputs[0],X.inputs[2]);L.new(X.outputs[0],O.inputs[0])
    L.new(c,B.inputs['Base Color']);return M,q
def shade(U,v,n,every,h,q,m,js):
    """colours of one piece: its paint, dark in hollows, light on edges"""
    N=len(v);C=np.tile(lin(m.get('colour','#888888')),(N,1)).astype(np.float32)
    va=q.get('vary',0.)
    if va: C=C*np.exp(va*noise(v*(2/js.get('scale',2.)),R0=9,f=q.get('vary_size',14.)))[:,None]
    for p in U.q.get('paint',[]): C=paint(U,v,n,C,p,js)
    e=js.get('scale',2.)*.012;cav=np.zeros(N,np.float32);ed=np.zeros(N,np.float32)
    if q.get('cavity') or q.get('edge'):
        for t in(e*.6,e*1.7,e*4): cav+=np.clip((t-every(v+n*t))/t,0,1)/3
        T=norm(np.cross(n,A([.3,.2,.9])));W=np.cross(n,T);bend=lambda a:np.mean([U(v+k*a) for k in(T,-T,W,-W)],0)/a # + bends away, - is a hollow
        ed=np.clip(np.maximum(bend(e*.45),bend(e*.9)*.9)*3.4-.30,0,1)*np.clip(1.0+.75*noise(v*(2/js.get('scale',2.)),R0=3,f=17.),.25,1.5)
        if q.get('form'): bf=bend(e*3.2);cav=cav+np.clip(-bf*1.6,0,.6)*q['form'];up=np.clip((bf-.10)*3.2,0,1)*np.clip(.55+n[:,2]*.6-n[:,1]*.35,0,1)*q['form']
    if q.get('seam'): k=q.get('seam_size',.004);bn=np.mean([U(v+k*d) for d in(lambda T:(T,-T,np.cross(n,T),-np.cross(n,T)))(norm(np.cross(n,A([.3,.2,.9]))))],0)/k;seam=np.clip(-bn*2.6-.12,0,1)*q['seam'] # narrow grooves, as between bricks, planks and cubes
    ca=m.get('dark');li=m.get('light');dk=lin(ca) if ca else C*[.30,.26,.30];lt=lin(li) if li else np.minimum(C*1.9+.05,1)
    if q.get('cavity'): w=np.clip(cav*q['cavity']*1.15,0,1)[:,None];C=C*(1-w)+dk*w
    if q.get('form'): w=np.clip(up,0,.8)[:,None];C=C*(1-w)+lt*w
    if q.get('edge'): w=np.clip(ed*q['edge'],0,.85)[:,None]*(1-np.clip(cav*1.5,0,1)[:,None]);C=C*(1-w)+lt*w
    if q.get('top'): w=(n[:,2:]*.5*q['top']);C=np.where(w>0,C*(1-w)+lt*w,C*(1+w)-dk*w)
    if q.get('seam'): C=C*(1-seam[:,None])+dk*seam[:,None]
    return np.c_[np.clip(C,0,4),1-np.clip(cav,0,1)].astype(np.float32) # last: how open the place is, 0 in deep hollows
def paint(U,v,n,C,p,js):
    """colour laid on part of a piece. ball: at, size. Or z / x / y ranges, line, check, stripes. soft: width of the edge"""
    c=lin(p['colour']);s=p.get('soft',.01);w=np.ones(len(v),np.float32);one=lambda V: _paint1(V,p,s)
    w=one(v)
    if p.get('mirror'): w=np.maximum(w,one(v*A([-1,1,1])))
    if p.get('facing'): d=dict(front=(0,-1,0),back=(0,1,0),up=(0,0,1),down=(0,0,-1))[p['facing']];w=w*np.clip((n@A(d))*3,0,1)
    w=(np.clip(w,0,1)*p.get('strength',1.))[:,None];return C*(1-w)+c*w
def _paint1(v,p,s):
    w=np.ones(len(v),np.float32);st=lambda d:1/(1+np.exp(np.clip(d/(s*.25+1e-5),-40,40)))
    if 'at' in p:
        r=np.array(p['size'] if isinstance(p['size'],list) else [p['size']]*3,float)/2;c=p['at']
        if len(c)==2: q=np.stack([(v[:,0]-c[0])/r[0],(v[:,2]-c[1])/r[-1]],1)
        else: q=(v-A(c))/r
        w*=st((np.linalg.norm(q,axis=1)-1)*r.min())
    for i,k in enumerate('xyz'):
        if k in p: a,b=p[k];w*=st(a-v[:,i])*st(v[:,i]-b)
    if 'line' in p:
        P=np.asarray(p['line'],float);seen=p.get('seen','front');u=v
        if P.shape[1]==2:
            i=1 if seen in('left','right') else 0;K=np.zeros((len(P),3));K[:,i]=P[:,0];K[:,2]=P[:,1];u=v.copy();u[:,1-i]=0;P=K
            if 'half' not in p and seen in('front','back'): w*=(v[:,1]<p.get('ymid',0.)) if seen=='front' else (v[:,1]>p.get('ymid',0.))
        L=A(S.spline(P,60,p.get('closed',False)));i,t,d=S.nearest(u,L);W=np.interp((i+t)/60,np.linspace(0,1,len(np.atleast_1d(p['wide']))),np.atleast_1d(p['wide']))/2;w*=st(d-W)
    if 'outline' in p:
        g=S.poly2(p['outline'],p.get('smooth',False))[0];i=1 if p.get('seen') in('left','right') else 0;w*=st(g(v[:,[i,2]]))
        if i==0: w*=(v[:,1]<p.get('ymid',0.)) if p.get('seen','front')=='front' else (v[:,1]>p.get('ymid',0.))
    if 'check' in p: # squares of cloth: size, and which of the two layers this paint is
        c=p['check'];a=np.arctan2(v[:,0]-np.sign(v[:,0])*p.get('axis',0.),-(v[:,1]-p.get('yaxis',0.)))*p.get('radius',.3);h=lambda t:(np.sin(t/c*math.pi)>0).astype(np.float32);w*=(h(a)+h(v[:,2]))/2 if p.get('weave',True) else (h(a)!=h(v[:,2]))
    if 'stripes' in p: q=p['stripes'];w*=(np.sin(v@norm(A(q.get('way',[0,0,1])))/q['size']*math.pi*2)>q.get('share',0.)).astype(np.float32)
    return w
def objects(F,h=None,say=lambda *a:print('>>',*a,flush=True),only=None,keep=None,tell=False):
    """keep: folder with finished pieces; only what changed is made again"""
    import hashlib,json;keep and os.makedirs(keep,exist_ok=True);hs=lambda *a:hashlib.md5(json.dumps(a,sort_keys=True,default=str).encode()).hexdigest()
    from concurrent.futures import ThreadPoolExecutor
    js=F.js;every=F.every();sc=js.get('scale',2.);h0=h or sc/2*.0075;M={};U_=[U for U in F.P if not only or U.name in only or U.name.split(' R')[0] in only]
    for U in F.P if js.get('pictures') else []: # materials only used for little hard things get no picture paint, so they keep all of their own look
        m=js['materials'].get(U.q['material'])
        if m is not None: m['own']=bool(m.get('own',True) and not U.q.get('item') and (U.q.get('picture')==False or float((U.hi-U.lo).max())<.17*sc/2+.03))
    for U in U_:
        key=U.q['material'];m=js['materials'].get(key)
        if m is None: F.err.append(f'"{U.name}": there is no material "{key}"');m=js['materials'][key]=dict(like='plain',colour='#ff00ff')
        if m.get('like','plain') not in SURF: F.err.append(f'material "{key}": "like" must be one of {", ".join(SURF)}');m['like']='plain'
        if key not in M: M[key]=material(key,m,js)
    def solid(U):
        ms=M[U.q['material']][1];U.mk=hs(U.key,h0,QUICK,U.q.get('lumpy'),ms.get('lumpy'),ms.get('press'),ms.get('grain'),ms['size'] if ms.get('press') else 0);p=f'{keep}/{U.mk}.npz'
        if keep and os.path.exists(p): z=np.load(p);os.utime(p);r=(z['v'],z['f'],z['n'],float(z['h']))
        else:
            r=solid_(U)
            if keep and r: np.savez(p,v=r[0],f=r[1],n=r[2],h=r[3])
        if r: U.lo,U.hi=np.maximum(U.lo,r[0].min(0)-.004),np.minimum(U.hi,r[0].max(0)+.004)
        return r
    def solid_(U):
        q=U.q;size=float((U.hi-U.lo).max());hh=min(h0*q.get('fine',1.),max(size/46,h0*.12)) if 'step' not in q else q['step'];hh=min(hh*QUICK,max(hh,size/40)) # a look in between needs fewer faces; small things keep theirs
        if q['shapes'] and q['shapes'][0].get('type')=='human': import human as HM;v,f,n=HM.surface(F.pics.d);return v,f,n,hh
        if q['shapes'] and q['shapes'][0].get('type')=='humanhand': import hands as HD,json as JS;g_=q['shapes'][0];v,f,n=HD.surface(F.pics,JS.load(open(F.pics.d+'/parts.json')),g_['item'],g_['half'],g_.get('sex','man'));return v,f,n,hh
        v,f=S.mesh(U,U.lo,U.hi,hh)
        if len(v)==0: return None
        v,f,k=S.islands(v,f,.15 if len(q['shapes'])==1 and q['shapes'][0].get('type') in('turned','hang') else .02)
        G=lambda p,e:S.many(lambda q:S.grad(U,q,e),p)
        v0=v
        if QUICK>1: # one step and the slope from one side only: half the questions
            def one(q,e=hh*.4): f0=U(q);g=np.stack([U(q+A([e*(i==a) for i in range(3)]))-f0 for a in range(3)],1);return q-np.asarray(f0)[:,None]*norm(g)
            v=S.many(one,A(v))
        else:
            for _ in range(2): v=v-S.many(U,v)[:,None]*G(v,hh*.4)*.8 # onto the true surface
        if q.get('item'): # never further than the grid was wide, else ragged places grow spikes
            d_=v-v0;l_=np.linalg.norm(d_,axis=1);v=v0+d_*np.minimum(1,hh*.8/np.maximum(l_,1e-9))[:,None]
        n=G(v,hh*.6);lump=q.get('lumpy',M[q['material']][1].get('lumpy',0.))
        if lump: v=v+n*(noise(v*(2/sc),R0=5)*lump)[:,None]
        ms=M[q['material']][1]
        if ms.get('press') and grain(ms['grain']): v=v+n*(relief(ms['grain'],v/ms['size']+A([.37,.41,.33]),n)*ms['press'])[:,None];lump=1
        return v,f,n,hh
    def col(a):
        U,(v,n,hh)=a;return shade(U,v,n,every,hh,M[U.q['material']][1],js['materials'][U.q['material']],js)
    with ThreadPoolExecutor(10) as X:
        import time;t0=time.time();R=[solid(U) for U in U_];t1=time.time()
        for U in F.P: U.reach=max(U.reach,.10)
        mg=sc*.03
        for U,r in zip(U_,R):
            if r: U.ck=hs(U.mk,U.q.get('paint'),U.q['material'],js['materials'][U.q['material']],LOOK,sc,sorted(W.key for W in F.P if (W.lo-mg<U.hi).all() and (W.hi+mg>U.lo).all()))
        old={i:np.load(f'{keep}/{U.ck}.npy') for i,(U,r) in enumerate(zip(U_,R)) if r and keep and os.path.exists(f'{keep}/{U.ck}.npy')}
        J=[(i,s) for i,r in enumerate(R) if r and i not in old for s in range(0,len(r[0]),12000)];Cs=list(X.map(col,[(U_[i],(R[i][0][s:s+12000],R[i][2][s:s+12000],R[i][3])) for i,s in J]))
    say(f'  shapes {t1-t0:.0f} s, colours {time.time()-t1:.0f} s');O=[];tot=0;PO=None;todo=[]
    if not only and F.pics is not None and getattr(F.pics,'parts',None) and js.get('order',True): import order;t2=time.time();R=order.settle(F.pics,js,U_,R,say,F);say(f'  order {time.time()-t2:.0f} s')
    if js.get('pictures') and F.pics is not None: import pictures_on as PO;PO.DEPTH=float(js.get('depth',1.));pt=PO.Paint(F.pics,js,[(U.name,r[0],r[2],U.q['material']) for U,r in zip(U_,R) if r],[r[1] for r in R if r] if any(U.q.get('item') for U in U_) else None)
    for i,(U,r) in enumerate(zip(U_,R)):
        if not r: F.err.append(f'"{U.name}" is empty: nothing of it is left after cutting');continue
        C=old[i] if i in old else np.concatenate([c for (j,_),c in zip(J,Cs) if j==i]);keep and i not in old and np.save(f'{keep}/{U.ck}.npy',C.astype(np.float32));
        g=None
        if PO:
            C=C.copy();g=pt.piece(U,r[0],r[2],C,say if tell else (lambda *a:0),r[1])
        O.append((U,mesh(U.name,r[0],r[1],C,M[U.q['material']][0],None if U.q.get('lumpy') or M[U.q['material']][1].get('press') else r[2])));tot+=len(r[1])
        if g: todo.append((O[-1][1],U.q['material'],g))
    if js.get('ink'): inkline(js['ink'],[(U,r) for U,r in zip(U_,R) if r],js)
    for o,mk,g in todo: PO.dress(o,M[mk][0],g,float(js['pictures']),pt.tint(g[2]))
    if keep: # old pieces go after a while: those used last stay, up to 400 MB
        import re,time as T_
        H=sorted(((os.path.getmtime(q),os.path.getsize(q),q) for q in (f'{keep}/{x}' for x in os.listdir(keep) if re.fullmatch(r'[0-9a-f]{32}\.np[yz]',x))),reverse=True);n_=0
        for t_,b_,q in H:
            n_+=b_
            if n_>4e8 and T_.time()-t_>1800:
                try: os.remove(q)
                except OSError: pass
    return O,tot
_rel={}
def relief(name,p,n):
    """height of the close-up picture at these places, laid on from three sides; about -1 to 1"""
    if name not in _rel:
        i=grain(name)[0];w,h=i.size;q=np.empty(w*h*4,np.float32);i.pixels.foreach_get(q);g=q.reshape(h,w,4)[:,:,:3]@A([.3,.59,.11]);k=max(1,w//256);g=g[:h//k*k,:w//k*k].reshape(h//k,k,w//k,k).mean((1,3));b=g.copy()
        for ax in(0,1): b=np.mean([np.roll(b,s,ax) for s in range(-34,35)],0)
        g=g-b;_rel[name]=g/(np.quantile(np.abs(g),.97)+1e-6)
    g=_rel[name];H,W=g.shape;w=np.abs(n)**4;w/=w.sum(1,keepdims=True);o=np.zeros(len(p),np.float32)
    for ax,(a,b) in enumerate(((1,2),(0,2),(0,1))):
        fd=lambda t:1-np.abs((t%2)-1);x=fd(p[:,a])*(W-1.01);y=fd(p[:,b])*(H-1.01);i,j=x.astype(int),y.astype(int);s,t=x-i,y-j;i1,j1=np.minimum(i+1,W-1),np.minimum(j+1,H-1);o+=w[:,ax]*((g[j,i]*(1-s)+g[j,i1]*s)*(1-t)+(g[j1,i]*(1-s)+g[j1,i1]*s)*t)
    return np.clip(o,-1.6,1.6)
def noise(p,R0=0,f=4.):
    g=np.random.default_rng(R0);o=np.zeros(len(p),np.float32)
    for k in range(3):
        for _ in range(5): d=norm(A(g.normal(size=3)));o+=np.sin(p@d*f*(1.9**k)*g.uniform(.8,1.25)+g.uniform(0,6.3))/(1.8**k)
    return o/5.5
def mesh(name,v,f,C,mt,n=None):
    me=bpy.data.meshes.new(name);me.vertices.add(len(v));me.vertices.foreach_set('co',A(v).ravel());me.loops.add(f.size);me.loops.foreach_set('vertex_index',f.ravel().astype(np.int32));me.polygons.add(len(f));me.polygons.foreach_set('loop_start',np.arange(len(f),dtype=np.int32)*4);me.update(calc_edges=True);c=me.color_attributes.new('Col','FLOAT_COLOR','POINT');c.data.foreach_set('color',(C if C.shape[1]==4 else np.c_[C,np.ones(len(C))]).astype(np.float32).ravel());r=me.attributes.new('Rest','FLOAT_VECTOR','POINT');r.data.foreach_set('vector',A(v).ravel());me.polygons.foreach_set('use_smooth',np.ones(len(f),bool));me.materials.append(mt);n is not None and me.normals_split_custom_set_from_vertices(n.tolist());o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o);return o
# ---- light and camera
QUICK=1. if os.environ.get('KIT_FINE') else 1.7 # how much coarser than the finished model (./build NAME --fine)
def studio(js,spp=48,back='#c9c8c8'):
    if QUICK>1: spp=min(spp,12)
    Sc=bpy.context.scene;Sc.render.engine='CYCLES';sc=js.get('scale',2.)/2
    try: gpu(Sc)
    except Exception: pass
    Sc.cycles.samples=spp;Sc.cycles.use_denoising=True;Sc.render.use_persistent_data=True;Sc.view_settings.view_transform='Standard';Sc.view_settings.look='None';w=bpy.data.worlds.new('w');Sc.world=w;w.use_nodes=True;N=w.node_tree.nodes;L=w.node_tree.links;b=N['Background'];b.inputs[0].default_value=(*lin('#dcdee6'),1);b.inputs[1].default_value=js.get('ambient',.75);lp=N.new('ShaderNodeLightPath');b2=N.new('ShaderNodeBackground');b2.inputs[0].default_value=(*lin(back),1);mx=N.new('ShaderNodeMixShader');L.new(lp.outputs['Is Camera Ray'],mx.inputs[0]);tc=N.new('ShaderNodeTexCoord');sx=N.new('ShaderNodeSeparateXYZ');L.new(tc.outputs['Generated'],sx.inputs[0]);mr=N.new('ShaderNodeMapRange');mr.inputs[1].default_value=-1.;L.new(sx.outputs[2],mr.inputs[0]);cr=N.new('ShaderNodeValToRGB');L.new(mr.outputs[0],cr.inputs[0]);E_=cr.color_ramp.elements;E_[0].position=0.;E_[0].color=(.10,.09,.09,1);E_[1].position=1.;E_[1].color=(1.,1.,1.,1)
    for z,v in((.44,.13),(.52,.30),(.60,1.),(.70,1.),(.78,.38)): e=E_.new(z);e.color=(v,v,v*1.02,1)
    b3=N.new('ShaderNodeBackground');L.new(cr.outputs[0],b3.inputs[0]);b3.inputs[1].default_value=1.25;mg=N.new('ShaderNodeMixShader');L.new(lp.outputs['Is Glossy Ray'],mg.inputs[0]);L.new(b.outputs[0],mg.inputs[1]);L.new(b3.outputs[0],mg.inputs[2]);L.new(mg.outputs[0],mx.inputs[1]) # mirrors see a studio: dark floor, bright bands
    L.new(b2.outputs[0],mx.inputs[2]);L.new(mx.outputs[0],N['World Output'].inputs[0])
    for l,e,s in(((-3.,-4.2,4.8),260,2.6),((4.,-2.6,2.2),60,3.),((.5,4.4,4.),150,2.5)): q=bpy.data.lights.new('l','AREA');q.energy=e*js.get('lamp',1.)*sc*sc;q.size=s*sc;o=bpy.data.objects.new('l',q);o.location=Vector(l)*sc;o.rotation_euler=(Vector((0,0,sc))-o.location).to_track_quat('-Z','Y').to_euler();o.parent=rig();Sc.collection.objects.link(o)
def rig():
    o=bpy.data.objects.get('rig')
    if o is None: o=bpy.data.objects.new('rig',None);bpy.context.scene.collection.objects.link(o)
    return o
def photo(out,az,c,size,px,el=0.,asp=1.,lens=0.):
    """lens 0: no perspective. az 0 front, 90 the figure's own left side, -35 as concept pictures usually are (we see its right half nearer... turn the sign to match)"""
    Sc=bpy.context.scene;cm=bpy.data.cameras.get('c') or bpy.data.cameras.new('c');o=bpy.data.objects.get('c')
    if o is None: o=bpy.data.objects.new('c',cm);Sc.collection.objects.link(o)
    a,e=math.radians(az),math.radians(el);d=Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)));dist=12*max(size,.2)
    if lens: cm.type='PERSP';cm.lens=lens;cm.sensor_width=36;dist=size*max(1,asp)*lens/36*(1 if asp>=1 else 1)
    else: cm.type='ORTHO';cm.ortho_scale=max(size,size*asp)
    cm.clip_end=200;o.location=Vector([float(q) for q in c])+d*dist;o.rotation_euler=d.to_track_quat('Z','Y').to_euler();Sc.camera=o;rig().rotation_euler=(0,0,a);Sc.render.resolution_x=int(px*asp);Sc.render.resolution_y=px;Sc.render.image_settings.file_format='PNG';Sc.render.filepath=out;bpy.ops.render.render(write_still=True)
def inkline(q,R,js):
    """a thin dark line round every piece, as in drawn styles: a second skin a little larger, seen only from inside. Game engines can use the same meshes. q: {wide, colour, not:[pieces]}"""
    M=bpy.data.materials.new('inkline');M.use_nodes=True;N=M.node_tree.nodes;L=M.node_tree.links;N.clear();O=N.new('ShaderNodeOutputMaterial');E=N.new('ShaderNodeEmission');E.inputs[0].default_value=(*lin(q.get('colour','#1c1626')),1);T=N.new('ShaderNodeBsdfTransparent');G=N.new('ShaderNodeNewGeometry');P=N.new('ShaderNodeLightPath');mx=N.new('ShaderNodeMixShader')
    a=N.new('ShaderNodeMath');a.operation='SUBTRACT';a.inputs[0].default_value=1.;L.new(G.outputs['Backfacing'],a.inputs[1]);b=N.new('ShaderNodeMath');b.operation='MULTIPLY';L.new(a.outputs[0],b.inputs[0]);L.new(P.outputs['Is Camera Ray'],b.inputs[1]);L.new(b.outputs[0],mx.inputs[0]);L.new(T.outputs[0],mx.inputs[1]);L.new(E.outputs[0],mx.inputs[2]);L.new(mx.outputs[0],O.inputs[0])
    w=q.get('wide',.002);no=set(q.get('not',[]))
    for U,r in R:
        if U.name.split(' R')[0] in no or U.q['material'] in no: continue
        hx_=str(js['materials'][U.q['material']].get('color') or js['materials'][U.q['material']].get('main') or '')
        if hx_.startswith('#') and max(int(hx_[i:i+2],16) for i in(1,3,5))<48: continue # it is as dark as the line itself
        v,f,n=r[:3];k=min(w,float((U.hi-U.lo).max())*.045)
        if w>.004: # a thick line: over a tiny step in the surface it would fold and show as a scratch
            for _ in range(12):
                m_=n[f].mean(1);q_=np.zeros_like(n)
                for c_ in range(3):
                    for x_ in range(3): q_[:,x_]+=np.bincount(f[:,c_],m_[:,x_],len(n))
                n=q_/np.maximum(np.linalg.norm(q_,axis=1),1e-9)[:,None]
        mesh('ink '+U.name,v+n*k,f[:,::-1],np.zeros((len(v),3),np.float32),M)
    bpy.context.scene.cycles.transparent_max_bounces=48
