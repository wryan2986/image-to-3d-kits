"""Colour, surface, hair, and baking everything into ordinary pictures that every game engine can read."""
import bpy, numpy as np, math
from shape import A,nrm,noise,cells_
def hexc(h):
    h=h.lstrip('#');c=A([int(h[i:i+2],16)/255 for i in(0,2,4)]);return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def step(a,b,x): t=np.clip((x-a)/np.where(abs(b-a)<1e-9,1e-9,b-a),0,1);return t*t*(3-2*t)
def where(w,v,nv,info,size):
    """how strongly (0..1) a rule applies to each vertex"""
    m=np.ones(len(v));s=w.get('soft',.03*size)
    if 'on' in w:
        N=w['on'] if isinstance(w['on'],list) else [w['on']];best,U,names=info;k=np.zeros(len(v))
        for i,(n,f) in enumerate(names):
            if n in N or f in N: u=U[:,i];d=best[:,i]-best.min(1);k=np.maximum(k,np.clip(1-d/max(s,1e-6),0,1)*step(w.get('from',-1)-.04,w.get('from',-1)+.04,u)*(1-step(w.get('to',2)-.04,w.get('to',2)+.04,u)))
        m*=k
    if 'above' in w: m*=step(w['above']-s,w['above']+s,v[:,2])
    if 'below' in w: m*=1-step(w['below']-s,w['below']+s,v[:,2])
    if 'before' in w: m*=1-step(w['before']-s,w['before']+s,v[:,1])
    if 'behind' in w: m*=step(w['behind']-s,w['behind']+s,v[:,1])
    if 'near' in w:
        x=w['near'];r=w.get('size',.05);r=A(r if isinstance(r,list) else [r]*3,float);P=[A(x,float)]+([A(x,float)*[-1,1,1]] if w.get('mirror') else []);m*=np.max([1-step(1-w.get('edge',.35),1+w.get('edge',.35),np.linalg.norm((v-p)/r,axis=1)) for p in P],axis=0)
    if 'facing' in w: d=A({'up':[0,0,1],'down':[0,0,-1],'front':[0,-1,0],'back':[0,1,0],'side':[1,0,0]}[w['facing']]);k=nv@d;k=np.abs(k) if w['facing']=='side' else k;m*=step(w.get('least',.1),w.get('least',.1)+.6,k)
    p=w.get('pattern')
    if p:
        sc=w.get('scale',.1*size);a=w.get('amount',.5)
        if p=='patches': m*=step(.55-a-.12,.55-a+.12,noise(v,sc,w.get('seed',1)))
        elif p=='mottled': m*=np.clip(.5+.9*noise(v,sc,w.get('seed',1),4)+(a-.5),0,1)
        elif p=='spots': d,_=cells_(v+.25*sc*noise(v,sc*.7,3)[:,None],sc,w.get('seed',1));m*=1-step(.30+.35*a-.07,.30+.35*a+.07,d)
        elif p=='giraffe': d,e=cells_(v+.15*sc*noise(v,sc*.6,3)[:,None],sc,w.get('seed',1));m*=step(.05,.13,e-d)
        elif p=='stripes': # across the body, wandering a little, some of them ending
            ax=A(w.get('along',[0,1,0]),float);q=v@nrm(ax)+.32*sc*noise(v,sc*2.2,5);m*=step(.5-.5*a-.18,.5-.5*a+.18,.5*np.cos(2*math.pi*q/sc)+.5+.28*noise(v,sc*1.6,9)-.35)
        elif p=='rings': raise ValueError('use "on" with "stripes"')
    return np.clip(m*w.get('strength',1),0,1)
def paint(J,v,nv,L,size):
    s=J['skin'];C=np.tile(hexc(s['colour']),(len(v),1));V=[l for l in L if l.d.get('skin') is not False];D=np.zeros((len(v),len(V)));U=np.zeros((len(v),len(V)))
    for i,l in enumerate(V): d,u=l.dist(v);D[:,i]=d;U[:,i]=u/l.len
    info=(D,U,[(l.name,l.d['name']) for l in V]);C*=(1+.13*noise(v,.12*size,2)+.09*noise(v,.03*size,4))[:,None]
    for w in s.get('paint',[]):
        m=where(w,v,nv,info,size)[:,None];C=C*(1-m)+hexc(w['colour'])*m
    return np.clip(C,0,1),info
# ---- node helper
class N:
    def __init__(s,m): m.use_nodes=True;s.t=m.node_tree;s.n=s.t.nodes;s.l=s.t.links
    def __call__(s,kind,**k):
        n=s.n.new('ShaderNode'+kind);inp=k.pop('i',{})
        for a,b in k.items(): setattr(n,a,b)
        for a,b in inp.items():
            q=n.inputs[a]
            if hasattr(b,'links'): s.l.new(b,q)
            else: q.default_value=b
        return n
    def math(s,op,a,b=0.,c=0.): n=s('Math',operation=op,i={0:a,1:b,2:c});return n.outputs[0]
    def ramp(s,x,a,b,lo=0.,hi=1.): return s('MapRange',interpolation_type='SMOOTHSTEP',i={0:x,1:a,2:b,3:lo,4:hi}).outputs[0]
    def noise(s,co,scale,detail=5,rough=.55,dist=0.): return s('TexNoise',i={'Vector':co,'Scale':scale,'Detail':detail,'Roughness':rough,'Distortion':dist}).outputs[0]
    def vor(s,co,scale,feature='F1',rnd=1.): n=s('TexVoronoi',feature=feature,i={'Vector':co,'Scale':scale,'Randomness':rnd});return n
    def mixc(s,f,a,b,mode='MIX'): n=s('Mix',data_type='RGBA',blend_type=mode,i={0:f,6:a,7:b});return n.outputs[2]
#            rough, depth
SKINS={'clay':(.72,.8),'coat':(.66,.30),'hide':(.62,1.),'skin':(.48,.45),'fur':(.8,.5),'scales':(.42,1.),'chitin':(.30,.7),'slime':(.42,.4),'stone':(.9,1.3),'bone':(.55,.7),'bark':(.9,1.4),'metal':(.32,.3),'plain':(.6,0.)}
def pictures(n,V,W):
    """the colour of the pictures, each with its weight, where the skin faces it"""
    tot=None
    for i,(k,P) in enumerate(V.items()):
        u=n('UVMap',uv_map='p_'+k);t=n('TexImage',image=P.node,extension='EXTEND',interpolation='Cubic',i={'Vector':u.outputs[0]});a=n('Attribute',attribute_name='w_'+k);c=n('VectorMath',operation='SCALE',i={0:t.outputs[0],'Scale':a.outputs['Fac']}).outputs[0];tot=c if tot is None else n('VectorMath',operation='ADD',i={0:tot,1:c}).outputs[0]
    a=n('Attribute',attribute_name='w_rest');c=n('VectorMath',operation='SCALE',i={0:n('VertexColor',layer_name='Col').outputs[0],'Scale':a.outputs['Fac']}).outputs[0];return n('VectorMath',operation='ADD',i={0:tot,1:c}).outputs[0]
def skinmat(kind,size,grain=1.,shine=None,dirt=.35,photo=None,relief=1.):
    """size: height or length of the animal; grain: size of the pattern, 1 is normal"""
    m=bpy.data.materials.new('skin');m.use_nodes=True;n=N(m);b=n.n['Principled BSDF'];co=n('TexCoord').outputs['Object'];col=n('VertexColor',layer_name='Col').outputs[0] if photo is None else pictures(n,*photo);fm=1. if photo is None else .22;f=1/(size*grain);ro,dp=SKINS[kind];hs=[];rough=ro if shine is None else 1-shine
    wrinkle=n.noise(co,14*f,8,.62,.6);fine=n.noise(co,120*f,6,.6);var=n.noise(co,7*f,6,.6);pore=n.vor(co,190*f);geo=n('NewGeometry');cav=n.ramp(geo.outputs['Pointiness'],.44,.56)
    if kind in('hide','skin','slime','fur'):
        cr=n.vor(n.mixc(.12,co,n('TexNoise',i={'Vector':co,'Scale':30*f}).outputs[1]),105*f,'DISTANCE_TO_EDGE').outputs[0];cr2=n.vor(co,40*f,'DISTANCE_TO_EDGE').outputs[0];k=1. if kind=='hide' else .35;hs=[(n.ramp(cr,0,.10),.55*k),(n.ramp(cr2,0,.06),.6*k),(fine,.35),(n.ramp(pore.outputs[0],0,.5),.25*k),(wrinkle,1.1*k)];cavc=n.ramp(cr,0,.10,.80 if kind=='hide' else .93,1.)
    elif kind=='coat': # short glossy hair: fine streaks that run along the body
        st=n('Mapping',i={'Vector':co,'Scale':(1.,.13,.45)}).outputs[0];hair=n.noise(st,330*f,4,.6,.4);tuft=n.noise(st,60*f,5,.6,.5);hs=[(hair,.8),(tuft,.7),(wrinkle,.25)];cavc=n.math('MULTIPLY',n.ramp(hair,.3,.7,.86,1.08),n.ramp(tuft,.3,.7,.92,1.05))
    elif kind=='scales':
        w=n.mixc(.03,co,n('TexNoise',i={'Vector':co,'Scale':9*f}).outputs[1]);s1=n.vor(w,58*f,'DISTANCE_TO_EDGE',.62);s2=n.vor(w,58*f,'F1',.62);e=n.ramp(s1.outputs[0],0,.16);hs=[(e,1.5),(s2.outputs[0],-.9),(fine,.22),(wrinkle,.35)];cavc=n.math('MULTIPLY',n.ramp(s1.outputs[0],0,.14,.45,1.),n.ramp(n('SeparateColor',i={0:s2.outputs['Color']}).outputs[0],0,1,.78,1.15))
    elif kind=='chitin': pit=n.vor(co,75*f);hs=[(n.ramp(pit.outputs[0],.05,.38),.45),(fine,.12),(wrinkle,.45)];cavc=n.ramp(pit.outputs[0],.0,.3,.75,1.)
    elif kind in('stone','bark'):
        ck=n.vor(n.mixc(.25,co,n('TexNoise',i={'Vector':co,'Scale':6*f,'Detail':6}).outputs[1]),9*f,'DISTANCE_TO_EDGE').outputs[0];big=n.noise(co,5*f,10,.68);hs=[(n.ramp(ck,0,.05),1.6),(big,2.4),(fine,.8)];cavc=n.ramp(ck,0,.06,.35,1.)
    elif kind=='clay': # finger marks pressed into modelling clay
        pr=n('TexWave',i={'Vector':n.mixc(.35,co,n('TexNoise',i={'Vector':co,'Scale':5*f}).outputs[1]),'Scale':26*f,'Distortion':6.,'Detail':1.}).outputs[0];dent=n.noise(co,11*f,3,.5);hs=[(n.math('MULTIPLY',pr,n.ramp(var,.5,.62)),.35),(dent,1.5),(fine,.25)];cavc=n.ramp(dent,.3,.6,.93,1.04)
    elif kind=='bone': hs=[(wrinkle,.5),(fine,.3)];cavc=n.ramp(wrinkle,.3,.6,.7,1.)
    elif kind=='metal': hs=[(fine,.08)];cavc=n.ramp(var,.2,.7,.8,1.1);b.inputs['Metallic'].default_value=.9
    else: cavc=None
    if cavc is not None:
        c=n.mixc(fm,col,cavc,'MULTIPLY');c=n.mixc(fm,c,n.ramp(var,.25,.75,.82,1.16),'MULTIPLY');c=n.mixc(fm,c,n.math('ADD',n.math('MULTIPLY',cav,dirt),1-dirt*.6),'MULTIPLY')
        h=None
        for x,k in hs: y=n.math('MULTIPLY',x,k);h=y if h is None else n.math('ADD',h,y)
        nb=n('Bump',i={'Strength':min(1,.85*dp*(1. if photo is None else .45)),'Distance':.0042*size*grain,'Height':h}).outputs[0]
        if photo is not None and relief: nb=n('Bump',i={'Strength':.5*min(relief,2.),'Distance':.012*size*min(1.,relief),'Height':n('RGBToBW',i={0:col}).outputs[0],'Normal':nb}).outputs[0]
        n.l.new(nb,b.inputs['Normal']);n.l.new(n.math('ADD',n.ramp(var,.25,.75,rough-.07,rough+.10),n.math('MULTIPLY',cav,-.05)),b.inputs['Roughness'])
    else: c=col;b.inputs['Roughness'].default_value=rough
    n.l.new(c,b.inputs['Base Color']);return m
def plain(name,colour,rough=.5,metal=0.,bump=0.,scale=60.,clear=0.,glow=0.,tip=None):
    m=bpy.data.materials.new(name);n=N(m);b=n.n['Principled BSDF'];c=n('VertexColor',layer_name='Col').outputs[0] if tip else None;b.inputs['Base Color'].default_value=(*hexc(colour),1);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal;b.inputs['Coat Weight'].default_value=clear
    if c is not None: n.l.new(c,b.inputs['Base Color'])
    if glow: b.inputs['Emission Color'].default_value=(*hexc(colour),1);b.inputs['Emission Strength'].default_value=glow
    return m
def image(name,px,colour=True):
    h,w=px.shape[:2];i=bpy.data.images.new(name,w,h,alpha=px.shape[2]==4);i.colorspace_settings.name='sRGB' if colour else 'Non-Color';o=np.ones((h,w,4),np.float32);o[...,:px.shape[2]]=px;i.pixels.foreach_set(o.ravel());i.pack();return i
def srgb(c): c=np.clip(c,0,1);return np.where(c<=.0031308,c*12.92,1.055*c**(1/2.4)-.055)
def eyemat(name,iris='#b07a1c',pupil='round',white='#e9e2d4',glow=0.,n=512):
    """an eye drawn from in front: the middle of the picture looks forward"""
    y,x=np.mgrid[0:n,0:n]/(n-1)*2-1;r=np.hypot(x,y);a=np.arctan2(y,x);rng=np.random.default_rng(3);fib=np.zeros_like(r)
    for k in(23,41,67,97): fib+=np.sin(a*k+rng.random()*6+3*np.sin(a*5)+r*7)/4
    I=hexc(iris);R=.62;ir=I*(.75+.35*fib[...,None])*(1.25-.75*step(.25,R,r)[...,None]);W=hexc(white)*(1-.35*step(.65,1.1,r)[...,None])*[1,.97,.94];C=np.where((r<R)[...,None],ir,W);ring=np.exp(-((r-R)/.045)**2)[...,None];C=C*(1-.85*ring)
    if pupil!='none':
        q={'round':r/.27,'slit':np.hypot(x/.085,y/.52),'flat':np.hypot(x/.42,y/.13)}[pupil];C=C*step(.86,1.08,q)[...,None]
    m=bpy.data.materials.new(name);N_=N(m);b=N_.n['Principled BSDF'];t=N_('TexImage',image=image(name,srgb(C)));N_.l.new(t.outputs[0],b.inputs['Base Color']);b.inputs['Roughness'].default_value=.07;b.inputs['Coat Weight'].default_value=1.;b.inputs['Coat Roughness'].default_value=.02
    if glow: N_.l.new(t.outputs[0],b.inputs['Emission Color']);b.inputs['Emission Strength'].default_value=glow
    return m
def strands(name,thin=1.,seed=1,W=512,H=512):
    """a picture of a tuft: many tapering hairs on a clear ground, brighter towards the tips"""
    rng=np.random.default_rng(seed);a=np.zeros((H,W),np.float32);c=np.zeros((H,W),np.float32);y=np.linspace(0,1,H);k=int(46*thin)
    for i in range(k):
        x0=rng.uniform(.10,.90);lean=(x0-.5)*rng.uniform(-.55,.15)+rng.normal(0,.05);cur=rng.normal(0,.07);top=rng.uniform(.62,1.)*(1-.35*abs(x0-.5));w0=rng.uniform(2.6,5.4)*W/512;sh=rng.uniform(.62,1.12);xc=(x0+lean*y+cur*np.sin(y*3.1))*W;w=w0*np.clip(1-y/top,0,1)**.55
        for r in range(int(top*H)):
            lo,hi=int(max(0,xc[r]-w[r]-1)),int(min(W,xc[r]+w[r]+2));xs=np.arange(lo,hi);cov=np.clip(w[r]+.5-np.abs(xs-xc[r]),0,1);z=cov>.3;a[r,lo:hi]=np.maximum(a[r,lo:hi],cov);c[r,lo:hi]=np.where(z,sh*(1-.35*(np.abs(xs-xc[r])/max(w[r],.5))**2),c[r,lo:hi])
    c=np.where(c>0,c,.8);sh=c*(.50+.62*y[:,None]);px=np.dstack([np.clip(sh,0,1.)]*3+[a]);return image(name,px.astype(np.float32),True)
def furmat(rough=.62):
    m=bpy.data.materials.new('hair');n=N(m);b=n.n['Principled BSDF'];t=n('TexImage',image=strands('tuft'));v=n('VertexColor',layer_name='Col');n.l.new(n.mixc(1.,t.outputs[0],v.outputs[0],'MULTIPLY'),b.inputs['Base Color']);n.l.new(t.outputs[1],b.inputs['Alpha']);b.inputs['Roughness'].default_value=rough;b.inputs['Specular IOR Level'].default_value=.25;return m
def fur(v,f,nv,C,L,F,info,size,seed=5):
    """tufts of hair as thin bent cards that follow the body. Returns vertices, quads, uv, colours, normals and the skin vertex each one hangs on"""
    rng=np.random.default_rng(seed);a,b,c,d=[v[f[:,i]] for i in range(4)];ar=.5*np.linalg.norm(np.cross(c-a,d-b),axis=1);D,U,names=info
    ln=np.full(len(v),float(F.get('long',.03*size)));dn=np.ones(len(v));up=np.full(len(v),float(F.get('stand',.28)))
    C=C.copy()
    for w in F.get('where',[]):
        m=where(w,v,nv,info,size)
        if 'colour' in w: C=C*(1-m[:,None])+hexc(w['colour'])*m[:,None]
        if 'long' in w: ln=ln*(1-m)+w['long']*m
        if 'thick' in w: dn=dn*(1-m)+w['thick']*m
        if 'stand' in w: up=up*(1-m)+w['stand']*m
    num=int(F.get('tufts',42000));lm=ln[f].mean(1);p=ar*dn[f].mean(1)*(1/np.maximum(lm,.10*ln.mean()))**1.35*(lm>.0015*size);p=p/p.sum();q=rng.choice(len(f),num,p=p);s,t=rng.random((2,num))[...,None];r=lambda X:(X[f[q,0]]*(1-s)*(1-t)+X[f[q,1]]*s*(1-t)+X[f[q,2]]*s*t+X[f[q,3]]*(1-s)*t)
    P=r(v);Nn=nrm(r(nv));Cc=r(C);l=r(ln[:,None])[:,0]*rng.uniform(.72,1.22,num);st=r(up[:,None])[:,0];keep=l>.0015*size;P,Nn,Cc,l,st,q=[x[keep] for x in(P,Nn,Cc,l,st,q)];num=len(P)
    # hair lies along the chain it grows on, towards its far end; on the spine towards the tail
    V=[x for x in L if x.d.get('skin') is not False];near=D[f[q,0]].argmin(1);dirs=np.zeros((num,3))
    for i,x in enumerate(V):
        g=near==i
        if g.any():
            u=U[f[q[g],0],i]*x.len;T=np.stack([np.interp(u,x.arc,x.T[:,k]) for k in range(3)],1);flip=-1 if x.type in('spine','neck') and x.P[-1,1]<x.P[0,1] else -1 if x.type in('head','jaw') else 1;dirs[g]=T*flip
    sm=.5*np.stack([noise(P,.10*size,s_) for s_ in(11,12,13)],1);G=dirs+[0,0,-F.get('hang',.30)]+.35*sm;G=nrm(G-(G*Nn).sum(1,keepdims=True)*Nn);S=nrm(np.cross(G,Nn));tw=rng.normal(0,.5,num)[:,None];S=nrm(S*np.cos(tw)+Nn*np.sin(tw));wd=np.maximum(F.get('wide',.38)*l,.0045*size)*rng.uniform(.8,1.25,num);wd=np.minimum(wd,.03*size)
    K=4;rows=[];cur=P+Nn*(.004*size-.05*np.maximum(l-.05*size,0))[:,None]*.5
    for k in range(K):
        rows.append(cur.copy());e=st*(1.15-.55*k/(K-1))+.13;cur=cur+(G*np.cos(e)[:,None]+Nn*np.sin(e)[:,None]-A([0,0,1.])*(F.get('hang',.30)*.35*k/(K-1)))*(l/(K-1))[:,None]
    Vv=[];uv=[];Cl=[];Nr=[];lk=np.clip(l/(.035*size),.0,1)[:,None];br=1+(rng.uniform(.78,1.2,num)[:,None]-1)*(.35+.65*lk);hs=rng.integers(0,2,num)
    for k in range(K):
        for e in(-.5,.5):
            Vv.append(rows[k]+S*(e*wd)[:,None]);Cl.append(Cc*br*(1.12-lk*.30+lk*.62*k/(K-1)+(1-lk)*.55));Nr.append(nrm(Nn+.35*S*e*2));u=np.where(hs==0,e+.5,.5-e);uv.append(np.stack([u,np.full(num,k/(K-1)*.985+.005)],1))
    Vv,uv,Cl,Nr=[np.stack(x,1).reshape(-1,len(x[0][0])) for x in(Vv,uv,Cl,Nr)];o=np.arange(num)[:,None]*2*K;Q=np.concatenate([o+[2*k,2*k+1,2*k+3,2*k+2] for k in range(K-1)]);return Vv,Q,uv,np.clip(Cl,0,1),Nr,np.repeat(f[q,0],2*K)
def locks(v,L,H,field,size,seed=9):
    """long hair: manes, tails, beards. Strands start on a chain, fall with their weight and never go through the body"""
    rng=np.random.default_rng(seed);O=[];n0=0
    for d in H:
        ls=[l for l in L if l.name==d.get('on') or l.d['name']==d.get('on')]
        if not ls: raise ValueError(f'hair: no limb is called "{d.get("on")}"')
        for l in ls:
            n=int(d.get('count',260));u=np.sort(rng.uniform(d.get('from',0),d.get('to',1),n));side=d.get('side','top');base=nrm(A({'top':[0,0,1],'under':[0,0,-1],'front':[0,-1,0],'back':[0,1,0],'all':[0,0,1]}[side],float));at=lambda q,X:np.stack([np.interp(q*l.len,l.arc,X[:,i]) for i in range(X.shape[1])],1)
            p=at(u,l.C)[:,:3];T=nrm(at(u,l.T));N=nrm(base-(T@base)[:,None]*T);S=np.cross(T,N);a=rng.uniform(-math.pi,math.pi,n) if side=='all' else np.radians(rng.normal(0,d.get('spread',12),n));N=N*np.cos(a)[:,None]+S*np.sin(a)[:,None];q=p.copy()
            for _ in range(28): q=q+N*np.maximum(1e-4,-field(q))[:,None]*.9
            r_=at(u,l.C)[:,3:].max(1);ok=np.linalg.norm(q-p,axis=1)<2.2*r_+.01*size;p,q,N,T,u=p[ok],q[ok],N[ok],T[ok],u[ok];n=len(u) # where the chain is still deep in the body, no hair
            if n<4: raise ValueError(f'hair on "{d["on"]}": this part of it lies inside the body. Use "from" to start further out')
            ln=d.get('long',.2)*rng.uniform(.65,1.12,n);prof=d.get('shape',[1,1]);ln=ln*np.interp((u-d.get('from',0))/max(1e-6,d.get('to',1)-d.get('from',0)),np.linspace(0,1,len(prof)),prof);K=9;ang=d.get('lean',0)
            lean=np.where(rng.random(n)<d.get('one_side',.85),1,-1)*ang;dr=nrm(N*d.get('stand',.8)+T*d.get('along',.0)*1.+np.c_[lean,np.zeros((n,2))]);rows=[q-N*.006*size];cur=q;wav=rng.uniform(0,6.28,n);gap=.004*size+rng.uniform(0,.012*size,n)*d.get('puff',1.)
            for k in range(K-1):
                dr=nrm(dr+A([0,0,-1.])*d.get('weight',.55)+np.c_[np.sin(wav+k*.9),np.cos(wav*1.7+k*.8),0*wav]*d.get('wavy',.10));cur=cur+dr*(ln/(K-1))[:,None]
                for _ in range(2):
                    D=field(cur);e=.004*size;m=D<gap
                    if m.any(): c=cur[m];g=nrm(np.stack([field(c+A(x)*e)-field(c-A(x)*e) for x in((1.,0,0),(0,1.,0),(0,0,1.))],1));cur=cur.copy();cur[m]=c+g*(gap[m]-D[m])[:,None];dr[m]=nrm(dr[m]-g*np.minimum(0,(dr[m]*g).sum(1))[:,None])
                rows.append(cur)
            R=np.stack(rows,1);tan=nrm(np.gradient(R,axis=1));e=.006*size;P=R.reshape(-1,3);g=nrm(np.stack([field(P+A(x)*e)-field(P-A(x)*e) for x in((1.,0,0),(0,1.,0),(0,0,1.))],1)).reshape(R.shape);W=nrm(np.cross(tan,g)+rng.normal(0,.28,(n,1,3)));wd=(d.get('wide',.14)*d.get('long',.2)*rng.uniform(.7,1.3,n))[:,None,None]*np.linspace(1.,.75,K)[None,:,None]
            V=np.stack([R-W*wd/2,R+W*wd/2],2).reshape(-1,3);col=hexc(d.get('colour','#1a1412'))*rng.uniform(.6,1.5,n)[:,None];tk=np.linspace(0,1,K);Cl=np.clip(col[:,None,None]*(.7+.5*tk)[None,:,None,None],0,1)*np.ones((n,K,2,3));fl=rng.integers(0,2,n)[:,None]
            uv=np.stack([np.stack([np.where(fl==0,s_,1-s_)*np.ones((n,K)),np.tile(tk*.985+.005,(n,1))],-1) for s_ in(0.,1.)],2).reshape(-1,2);nn=nrm(g[:,:,None]+W[:,:,None]*A([-.35,.35])[None,None,:,None]).reshape(-1,3);o=np.arange(n)[:,None]*2*K;Q=np.concatenate([o+[2*k,2*k+1,2*k+3,2*k+2] for k in range(K-1)])
            src=np.concatenate([np.argmin(((v[None]-c[:,None])**2).sum(-1),1) for c in np.array_split(q,max(1,n//40))]);O.append((V,Q+n0,uv,Cl.reshape(-1,3),nn,np.repeat(src,2*K)));n0+=len(V)
    return [np.concatenate(x) for x in zip(*O)]
def bake(ob,mat,size=4096,samples=6,out=None):
    """one colour, one surface and one roughness picture for the whole body"""
    sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=samples;ob.data.materials.clear();ob.data.materials.append(mat);bpy.ops.object.select_all(action='DESELECT');ob.select_set(True);bpy.context.view_layer.objects.active=ob
    n=mat.node_tree;t=n.nodes.new('ShaderNodeTexImage');I={}
    for k,ty in(('colour','DIFFUSE'),('normal','NORMAL'),('rough','ROUGHNESS'),('shade','AO')):
        s=size if k!='shade' else size//2;i=bpy.data.images.new(f'{k}',s,s,alpha=False);i.colorspace_settings.name='sRGB' if k=='colour' else 'Non-Color';t.image=i;n.nodes.active=t;sc.cycles.samples=samples if k!='shade' else 24
        met=n.nodes['Principled BSDF'].inputs['Metallic'];mv=met.default_value;met.default_value=0. if k=='colour' else mv;bpy.ops.object.bake(type=ty,pass_filter={'COLOR'} if ty=='DIFFUSE' else set(),margin=12,use_clear=True);met.default_value=mv;I[k]=i;i.pack()
    m=bpy.data.materials.new('Skin');q=N(m);b=q.n['Principled BSDF'];w=lambda k:q('TexImage',image=I[k]);c=w('colour').outputs[0];ao=w('shade').outputs[0];q.l.new(c,b.inputs['Base Color'])
    # shade goes into the colour a little, because most engines light creases too brightly
    px=np.empty(size*size*4,np.float32);I['colour'].pixels.foreach_get(px);px=px.reshape(size,size,4);s2=size//2;ap=np.empty(s2*s2*4,np.float32);I['shade'].pixels.foreach_get(ap);ap=ap.reshape(s2,s2,4)[...,:1].repeat(2,0).repeat(2,1);px[...,:3]*=.45+.55*np.clip(ap,0,1);I['colour'].pixels.foreach_set(px.ravel());I['colour'].update();I['colour'].pack();q.n.remove(q.n[[x.name for x in q.n if x.type=='TEX_IMAGE' and x.image==I['shade']][0]])
    q.l.new(w('rough').outputs[0],b.inputs['Roughness']);q.l.new(q('NormalMap',i={'Color':w('normal').outputs[0]}).outputs[0],b.inputs['Normal']);b.inputs['Metallic'].default_value=mat.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value;ob.data.materials.clear();ob.data.materials.append(m);return m
