import bpy,sys,os,json,time,math,traceback
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, shape as S, look as K, rig as R, photo as Ph, wing as Wg, arm as Am, style as Y, marks as Mk
from shape import A,nrm
from mathutils import Matrix
HERE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));WORK=HERE+'/work';OUT=HERE+'/out'
def say(*a): print('>>',*a,flush=True)
def mesh(name,v,f,uv=None,col=None,nor=None,smooth=True):
    f=np.asarray(f);tri=f.shape[1]==4 and (f[:,2]==f[:,3])
    m=bpy.data.meshes.new(name)
    if f.shape[1]==4 and tri.any(): m.from_pydata(np.asarray(v).tolist(),[],[list(x[:3]) if t else list(x) for x,t in zip(f.tolist(),tri)])
    else:
        k=f.shape[1];m.vertices.add(len(v));m.vertices.foreach_set('co',np.asarray(v,np.float32).ravel());m.loops.add(f.size);m.loops.foreach_set('vertex_index',f.ravel().astype(np.int32));m.polygons.add(len(f));m.polygons.foreach_set('loop_start',np.arange(len(f),dtype=np.int32)*k);m.update(calc_edges=True)
    li=np.empty(len(m.loops),np.int32);m.loops.foreach_get('vertex_index',li)
    if uv is not None: u=m.uv_layers.new(name='UV');u.data.foreach_set('uv',np.asarray(uv,np.float32)[li].ravel())
    if col is not None: c=m.color_attributes.new('Col','FLOAT_COLOR','POINT');c.data.foreach_set('color',np.c_[col,np.ones(len(col))].astype(np.float32).ravel());m.color_attributes.active_color=c
    m.polygons.foreach_set('use_smooth',np.full(len(m.polygons),smooth))
    if nor is not None: m.normals_split_custom_set_from_vertices(np.asarray(nor).tolist())
    o=bpy.data.objects.new(name,m);bpy.context.scene.collection.objects.link(o);return o
def bind(o,arm,k,w,B):
    G=[None]*len(B)
    for b in np.unique(k[w>.004]): G[b]=o.vertex_groups.new(name=B[b].name)
    for c in range(k.shape[1]):
        for b in np.unique(k[:,c]):
            i=np.where((k[:,c]==b)&(w[:,c]>.004))[0]
            if len(i)==0: continue
            q=np.round(w[i,c],2)
            for x in np.unique(q): G[b].add(i[q==x].tolist(),float(x),'ADD')
    o.parent=arm;m=o.modifiers.new('Skeleton','ARMATURE');m.object=arm
def rigid(o,arm,b,B): n=len(o.data.vertices);bind(o,arm,np.full((n,1),b.id),np.ones((n,1)),B)
def nearest_bone(L,p,on=None):
    best=None
    for l in L:
        if on and l.name!=on and l.d['name']!=on: continue
        d,u=l.dist(p[None]);k=int(np.clip(np.searchsorted(l.jarc,u[0],'right')-1,0,len(l.bones)-1))
        if best is None or d[0]<best[0]: best=(d[0],l.bones[k],l,u[0])
    if best is None: raise ValueError(f'nothing is called "{on}"')
    return best
def extras(J,L,M,arm,B,size,field):
    """eyes, horns, claws, teeth, spikes, wing skins, feathers"""
    O=[];MT={}
    def hard(name,c,**k):
        if c not in MT: MT[c]=K.plain('Hard '+c.lstrip('#'),c,k.get('rough',.34),tip=True,clear=.25)
        return MT[c]
    def put(name,P,colour,on=None,tip=None,ridge=0,bone=None,pic=False):
        v,f,u=S.tube(P,ridge=ridge)
        if pic and extras.V: # painted by the picture itself
            hs_=extras.V.get('headside');s_=hs_ if hs_ is not None and hs_.b[0]<v[:,1].min() and hs_.b[1]>v[:,1].max() and hs_.b[2]<v[:,2].min() and hs_.b[3]>v[:,2].max()-.01 else extras.V['side'];m_='Horn '+s_.k
            if m_ not in MT: MT[m_]=bpy.data.materials.new(m_);n_=K.N(MT[m_]);b_=n_.n['Principled BSDF'];n_.l.new(n_('TexImage',image=K.image(m_,np.flipud(Ph.spread(s_.im,Ph.shrink(s_.M1,2))).copy())).outputs[0],b_.inputs['Base Color']);b_.inputs['Roughness'].default_value=.5
            o=mesh(name,v,f,uv=np.stack([(v[:,1]-s_.b[0])/(s_.b[1]-s_.b[0]),(v[:,2]-s_.b[2])/(s_.b[3]-s_.b[2])],1));o.data.materials.append(MT[m_]);b=bone or nearest_bone(L,A(P[0][:3],float),on)[1];rigid(o,arm,b,B);O.append(o);return
        c0,c1=K.hexc(colour),K.hexc(tip or colour);C=c0+(c1-c0)*S.A(K.step(.25,1.,u))[:,None];C=C*(.62+.38*K.step(0,.25,u))[:,None];o=mesh(name,v,f,col=C);o.data.materials.append(hard(name,colour));b=bone or nearest_bone(L,A(P[0][:3],float),on)[1];rigid(o,arm,b,B);O.append(o)
    for d in J.get('hard',[]):
        for q in ((1,-1) if d.get('mirror') else (1,)):
            P=[[p[0]*q,*p[1:]] for p in d['points']] if 'points' in d else None;n=d['name']+('' if not d.get('mirror') else ' L' if q>0 else ' R');on=d.get('on')
            if on and d.get('mirror'): on={l.name for l in L} & {on+(' L' if q>0 else ' R')} and on+(' L' if q>0 else ' R') or on
            if d['type']=='hoof':
                r=d['size']*1.18;h=r*1.45;ya=math.radians(d['yaw'])*q;c=A(d['at'],float)*[q,1,1];t=np.linspace(0,2*math.pi,41)[:-1];V=[];ns=9
                for i in range(ns):
                    u=i/(ns-1);k_=(1-.30*u)*(1.+.02*math.sin(u*22));x=np.sin(t)*r*k_*.96;y=-np.cos(t)*r*k_*np.where(np.cos(t)>0,1.12,.88)+u*r*.42;V.append(np.c_[x,y,np.full(40,u*h)*(1-.28*(np.cos(t)<0)*(-np.cos(t))*u)])
                V.append(V[-1]*[.8,.8,1]+[0,r*.42*.2,-.05*h]);V=np.concatenate(V);V=np.c_[V[:,0]*math.cos(ya)-V[:,1]*math.sin(ya),V[:,0]*math.sin(ya)+V[:,1]*math.cos(ya),V[:,2]]+c;f=[[i*40+j,i*40+(j+1)%40,(i+1)*40+(j+1)%40,(i+1)*40+j] for i in range(ns) for j in range(40)];m0=len(V);V=np.vstack([V,[c]]);f+=[[m0,(j+1)%40,j,j] for j in range(40)];C=K.hexc(d.get('colour','#3a322b'))*(.75+.5*np.clip((V[:,2]-c[2])/h,0,1))[:,None]*(1+.12*np.sin(V[:,2]/h*40))[:,None];o=mesh(n,V,f,col=np.clip(C,0,1));o.data.materials.append(hard(n,d.get('colour','#3a322b'),rough=.45));l_=next((x for x in L if x.name==on),None) or next(x for x in L if x.d['name']==d['on']);rigid(o,arm,l_.bones[-1],B);O.append(o)
            elif d['type']=='horn': put(n,P,d.get('colour','#3a332c'),on,d.get('tip'),d.get('ridge',0),pic=bool(d.get('marked')))
            elif d['type']=='eye':
                r=d['size'];c=A(d['at'],float)*[q,1,1];look=nrm(A(d.get('look',[0,-1,0]),float)*[q,1,1]);a=np.linspace(0,math.pi,33);h=np.linspace(0,2*math.pi,49)[:-1];up=nrm(np.cross(np.cross(look,[0,0,1]),look));sd=np.cross(look,up);v=(np.cos(a)[:,None,None]*look+np.sin(a)[:,None,None]*(np.cos(h)[None,:,None]*sd+np.sin(h)[None,:,None]*up));bulge=1+.05*np.exp(-(a/.55)**4);uv=np.stack([.5+.5*(np.minimum(a/1.25,1.35)[:,None]*np.cos(h)[None])/1.0*.9,.5+.5*(np.minimum(a/1.25,1.35)[:,None]*np.sin(h)[None])*.9],-1);v=c+r*v*bulge[:,None,None];f=[[i*48+j,i*48+(j+1)%48,(i+1)*48+(j+1)%48,(i+1)*48+j] for i in range(32) for j in range(48)];key='eye'+json.dumps([d.get(x) for x in('colour','pupil','white','glow')])
                if key not in MT: MT[key]=K.eyemat('Eye '+d['name'],d.get('colour','#b07a1c'),d.get('pupil','round'),d.get('white','#e9e2d4'),d.get('glow',0.))
                o=mesh(n,v.reshape(-1,3),f,uv=np.clip(uv.reshape(-1,2),.01,.99));o.data.materials.append(MT[key]);rigid(o,arm,nearest_bone(L,c,on)[1],B);O.append(o)
            elif d['type']=='row': # teeth or claws in a row along a line
                C,U=S.spline([p[:3]+[1] for p in P],24);arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C[:,:3],axis=0),axis=1))];k=d['count'];rng=np.random.default_rng(4)
                for i in range(k):
                    t=(i+.5)/k*arc[-1];p=A([np.interp(t,arc,C[:,x]) for x in range(3)]);dr=nrm(A(d.get('to',[0,0,-1]),float)*[q,1,1]+rng.normal(0,.05,3));z=d['size']*rng.uniform(.8,1.1)*(1 if i not in d.get('big',[]) else d.get('bigger',2.));w=d.get('wide',.26)*z;cu=A(d.get('curve',[0,.18,0]),float)*[q,1,1]*z;put(f'{n} {i+1}',[[*(p-dr*z*.35),w],[*(p+dr*z*.3),w*.92],[*(p+dr*z*.7+cu*.4),w*.55],[*(p+dr*z+cu),w*.10]],d.get('colour','#e6dcc3'),on,d.get('tip'))
            elif d['type']=='spikes': # along the back of a chain
                l=next((x for x in L if x.name==on or x.d['name']==d['on']),None)
                if l is None: raise ValueError(f'spikes "{n}": no limb is called "{d["on"]}"')
                k=d['count'];a0,a1=d.get('from',0),d.get('to',1);up=nrm(A(d.get('up',[0,0,1]),float)*[q,1,1])
                for i in range(k):
                    u=(a0+(a1-a0)*(i+.5)/k)*l.len;p=A([np.interp(u,l.arc,l.C[:,x]) for x in range(5)]);T=nrm(A([np.interp(u,l.arc,l.T[:,x]) for x in range(3)]));n_=nrm(up-(up@T)*T);s=0.;
                    for _ in range(24): s+=max(1e-4,-float(field((p[:3]+n_*s)[None])[0]))*.9
                    z=d['size']*(.45+.55*math.sin(math.pi*(i+.7)/(k+.4)));back=T*(1 if d.get('lean','far')=='far' else -1)*z*d.get('leaning',.45);b0=p[:3]+n_*(s-.12*z);w=d.get('wide',.24)*z;fl=d.get('flat',1.)
                    v=[[*b0,w*fl,w],[*(b0+n_*z*.45+back*.2),w*.72*fl,w*.8],[*(b0+n_*z*.8+back*.6),w*.36*fl,w*.42],[*(b0+n_*z*1.05+back),w*.05,w*.06]];put(f'{n} {i+1}',v,d.get('colour','#4a4038'),None,d.get('tip'),bone=nearest_bone([l],p[:3])[1])
            elif d['type']=='membrane': # wing skin between chains, in the order given
                N=[next((x for x in L if x.name==y+(' L' if q>0 else ' R') or x.name==y),None) for y in d['between']]
                if None in N: raise ValueError(f'membrane "{n}": not all of {d["between"]} exist')
                nu,nw=26,12;V=[];kk=[];ww=[];F=[];uv=[]
                fr=[x if isinstance(x,list) else [x,1] for x in d.get('parts',[[0,1]]*len(N))]
                lead=next((x for x in L if x.name==str(d.get('lead'))+(' L' if q>0 else ' R')),None) # the arm that carries the skin: its front edge follows this limb
                def at(l,u):
                    u=u*l.len;p=A([np.interp(u,l.arc,l.C[:,x]) for x in range(5)]);b=nearest_bone([l],p[:3])[1].id
                    return p[:3]+(A([q*p[3]*.80,0,p[4]*.42]) if l.type=='spine' else 0),b
                for a in range(len(N)-1):
                    o0=len(V)
                    for i in range(nu+1):
                        s=i/nu;p0,b0=at(N[a],fr[a][0]+(fr[a][1]-fr[a][0])*s);p1,b1=at(N[a+1],fr[a+1][0]+(fr[a+1][1]-fr[a+1][0])*s)
                        for j in range(nw+1):
                            t=j/nw;m_=4*t*(1-t);sc=1-d.get('scallop',.16)*m_*s**2;q0,b0_=at(N[a],fr[a][0]+(fr[a][1]-fr[a][0])*s*sc);q1,b1_=at(N[a+1],fr[a+1][0]+(fr[a+1][1]-fr[a+1][0])*s*sc);x=q0*(1-t)+q1*t-A([0,0,1])*d.get('sag',.03)*m_*s*np.linalg.norm(q1-q0);k_,w_=[b0_,b1_,b0_],[1-t,t,0.]
                            if lead and N[a+1].type=='spine':
                                le,lb=at(lead,1-t);h=(1-s)**2;x=x+(le-(p0*(1-t)+p1*t))*h;k_,w_=[b0_,b1_,lb],[(1-t)*(1-h),t*(1-h),h]
                            V.append(x);kk.append(k_);ww.append(w_);uv.append([s*sc,(a+t)/(len(N)-1)])
                    F+=[[o0+i*(nw+1)+j,o0+i*(nw+1)+j+1,o0+(i+1)*(nw+1)+j+1,o0+(i+1)*(nw+1)+j] for i in range(nu) for j in range(nw)]
                V,uv=A(V),A(uv);v_=1+.18*S.noise(V,.05*size,3)+.1*S.noise(V,.015*size,5);edge=np.abs((uv[:,1]*(len(N)-1))%1-.5)*2;C=K.hexc(d.get('colour','#5a2b22'))*(v_*(.72+.4*(1-edge**3)))[:,None];ki=A(kk);wi=A(ww)
                o=mesh(n,V,F,uv=uv,col=np.clip(C,0,1));m=K.plain('Membrane',d.get('colour','#5a2b22'),.55,tip=True);bs=m.node_tree.nodes['Principled BSDF'];bs.inputs['Subsurface Weight'].default_value=.15;o.data.materials.append(m);bind(o,arm,ki,wi,B);O.append(o)
            else: raise ValueError(f'"{n}": there is no type "{d["type"]}". Use horn, eye, row, spikes, hoof or membrane')
    return O
FEET=('hoof','paw','claws','bird','web','none')
def feet(J):
    """"foot" on a leg grows the whole foot at its end: hoof, paw, claws, bird, web"""
    J=json.loads(json.dumps(J));J.setdefault('lumps',[]);J.setdefault('hard',[])
    for l in J.get('limbs',[]):
        k=l.get('foot','none')
        if k=='none' or len(l.get('points',[]))<3: continue
        if k not in FEET: raise ValueError(f'"{l["name"]}": there is no foot "{k}". Use one of: '+', '.join(FEET))
        m=bool(l.get('mirror'));B,T=A(l['points'][-2][:3],float),A(l['points'][-1][:3],float);w=l['points'][-1][3]*l.get('foot_size',1.);f=T-B;f[2]=0;f=f/max(1e-6,np.linalg.norm(f));yaw=math.degrees(math.atan2(f[0],-f[1]));z0=0.;nm=l['name'];col=l.get('claw','#2a2420')
        if k=='hoof': J['hard'].append(dict(name=nm+' hoof',type='hoof',mirror=m,on=nm,at=[float(T[0]),float(T[1]),z0],size=w,yaw=yaw,colour=l.get('claw','#3a322b')));continue
        n,sp,ln,th=dict(paw=(l.get('toes',4),13,1.15,.42),claws=(l.get('toes',5),24,2.1,.30),bird=(l.get('toes',3),30,3.0,.30),web=(l.get('toes',4),24,2.4,.26))[k];ln*=l.get('toe_long',1.)
        for i in range(n+(1 if k=='bird' else 0)):
            back=i==n;g=0 if n==1 else (i-(n-1)/2)/((n-1)/2) if not back else 0;a=math.radians(yaw+g*sp*(n-1)/2*(1 if k!='paw' else .5)+(180 if back else 0));d=A([math.sin(a),-math.cos(a),0]);s=A([math.cos(a),math.sin(a),0]);L=w*ln*(1-.18*abs(g)**2)*(.6 if back else 1);r=w*th
            root=(T if k=='paw' else B*.35+T*.65)+(A([f[1]*-1,f[0],0])*g*w*.62 if k=='paw' else 0);root=root*[1,1,0]+[0,0,z0+r*.92];tip=root+d*L*(.75 if k=='paw' else 1.)
            if k=='paw' and J.get('pictures'): # the picture shows the toes: one round paw is enough
                sd=A([f[1]*-1,f[0],0]);c_=T+sd*g*w*.80+f*w*(.42-.22*g*g);r_=w*.52;J['lumps'].append(dict(at=[float(c_[0]),float(c_[1]),float(r_*.98)],size=[r_*.92,w*.85,r_],turn=[0,0,yaw+g*6],mirror=m,blend=w*.22))
                if not l.get('claws'): continue
            elif k=='paw': J['lumps'].append(dict(at=(root+d*L*.25).tolist(),size=[r,L*.55,r*1.02],turn=[0,0,math.degrees(a)],mirror=m,blend=r*.45,on=None));J['lumps'][-1].pop('on')
            else:
                for q,rr in((.30,1.),(.68,.86),(.98,.62)): J['lumps'].append(dict(at=(root+d*L*q+[0,0,(.25 if q==.68 else 0)*r-(1-rr)*r*.9]).tolist(),size=[r*rr,L*.24,r*rr],turn=[0,0,math.degrees(a)],mirror=m,blend=r*.7))
            c=w*{'paw':.42,'claws':.75,'bird':.9,'web':.35}[k]*l.get('claw_long',1.);e=root+d*L*(.70 if k=='paw' else 1.05);cr=r*(.42 if k=='paw' else .5);J['hard'].append(dict(name=f'{nm} claw {i+1}',type='horn',mirror=m,on=nm,colour=col,tip=l.get('claw_tip'),points=[[*(e+[0,0,r*.12]),cr],[*(e+d*c*.45+[0,0,r*.10]),cr*.72],[*(e+d*c*.8-[0,0,r*.25]),cr*.38],[*(e+d*c-[0,0,r*.72]),cr*.08]]))
            if J['hard'][-1]['tip'] is None: J['hard'][-1].pop('tip')
    return J
TYPES=('spine','neck','head','jaw','fang','leg','arm','hand','digit','tail','ear','feeler','tentacle','hang','wing','finger','limb')
def check(J):
    """plain words for the usual slips, before anything is built"""
    E=[];W=[]
    if not J.get('limbs'): raise ValueError('creature.json needs "limbs": a list of chains. Look at work/wolf/creature.json')
    if J.get('pictures'): J.setdefault('skin',{}).setdefault('colour','#806a50')
    if 'colour' not in J.get('skin',{}): raise ValueError('creature.json needs "skin": {"like": "hide", "colour": "#7a6a55"}')
    if J['limbs'][0].get('type')!='spine': E.append('the first limb must have "type": "spine"')
    for l in J['limbs']:
        n=l.get('name','?');P=l.get('points',[])
        if l.get('type','limb') not in TYPES: E.append(f'"{n}": there is no type "{l.get("type")}". Use one of: {", ".join(TYPES)}')
        if len(P)<2: E.append(f'"{n}" needs at least 2 points');continue
        bad=[i+1 for i,q in enumerate(P) if len(q) not in(4,5) or min(q[3:])<=0]
        if bad: E.append(f'"{n}": point {bad[0]} must be [x, y, z, half width, half height] with widths above 0');continue
        if l.get('type')!='spine' and not l.get('on'): E.append(f'"{n}" needs "on": the name of the limb it grows from')
        if l.get('mirror') and P[-1][0]<0: E.append(f'"{n}": with "mirror" write the left one, so x must be above 0')
        if any(math.dist(a[:3],b[:3])<1e-4 for a,b in zip(P,P[1:])): E.append(f'"{n}": two points in a row are at the same place')
    if E: raise ValueError('; '.join(E))
    L=S.limbs(J);g=[l for l in L if l.type=='leg'];low=[(l.P[-1,2]-l.P[-1,4],l) for l in g]
    for z,l in low:
        if l.side>=0 and abs(z-min(a for a,_ in low))>.03*max(l.P[0,2],.1): W.append(f'"{l.d["name"]}" ends at z {l.P[-1,2]:.3f}, another leg reaches lower. All feet should touch z 0')
        if l.side>=0 and len(l.P)==4 and len({x.d["name"] for x in g})==2: W.append(f'"{l.d["name"]}" has 4 points. A four-legged animal needs 5: hip, knee, heel or wrist, ball of the foot, toe tip. Otherwise its ankle stays stiff')
    for l in L:
        if l.on is not None and l.side>=0:
            d=l.on.dist(l.P[:1,:3])[0][0]
            if d>.3*l.P[0,3:].max() and not J.get('pictures'): W.append(f'"{l.d["name"]}" starts {d:.3f} m outside "{l.on.d["name"]}". Move its first point inside, or it will look stuck on')
        if l.type=='head' and l.P[-1,1]>l.P[0,1]+.5*l.len: W.append('the head points backwards. The front is minus y')
    for x in W: say('FIX:',x)
def fit(J,L,Lb,v,q,nv,V):
    """bends the skin to the outlines: the side first, then the width from above and in front"""
    ln=V['side'].b[1]-V['side'].b[0];out=[];r=float(J.get('reach',.05))
    if J.get('stance'): ln=max(ln,.6*float(np.ptp(v[:,2]))) # a standing body is high, not long
    D=np.stack([l.dist(v)[0] for l in L if l.d.get('skin') is not False],1);N=[l for l in L if l.d.get('skin') is not False];trunk=np.array([l.type in('spine','neck','head','jaw','ear') for l in N]);t=np.clip(.5+(np.where(trunk,1e9,D).min(1)-np.where(trunk,D,1e9).min(1))/(.03*ln),0,1)
    ea=np.array([l.type in('ear','feeler','tentacle','hang') for l in N]);ho=np.clip(.5+(np.where(ea,D,1e9).min(1)-np.where(ea,1e9,D).min(1))/(.012*ln),0,1) if ea.any() else None;lg=np.array([l.type in('leg','arm') for l in N]);lm=(np.where(lg,D,1e9).min(1)<=np.where(lg,1e9,D).min(1)).astype(float);lx=[np.mean([abs(p_[0]) for p_ in l.d['points'][1:]]) for l in N if l.type=='leg' and l.side>=0];apart=len(lx)>1 and max(lx)-min(lx)>.03*ln
    am=np.array([l.type=='arm' and 'marked' in l.d for l in N]);sq=None
    if am.any(): aw=np.clip(.5+(np.where(am,1e9,D).min(1)-np.where(am,D,1e9).min(1))/(.03*ln),0,1)
    if am.any(): ho=np.minimum(1. if ho is None else ho,1-aw);sq=q[(aw[q]<.5).all(1)]
    VF=V;sf=None
    if J.get('stance') and any(l.type=='ear' for l in N): # ears are limbs of their own; the outline of the head goes without them
        zn=J.get('chinline') or max([l.d['points'][-1][2] for l in N if l.type=='neck'] or [9e9]);e_=np.array([l.type=='ear' for l in N]);on_=np.where(e_,D,1e9).min(1)<np.where(e_,1e9,D).min(1);VF=dict(V,**{k:Ph.earless(V[k],np.ptp(v[:,2]),zn,J.get('earroot')) for k in('front','headfront') if k in V});sf=(sq if sq is not None else q);sf=sf[~on_[sf].any(1)]
    v,nv,s=Ph.bend(v,q,nv,V,'side',r*ln,legs=lm,hold=ho,solid=sq);out.append(('side',s))
    if 'top' in V and 'front' in V: # legs that stick out sideways are not the body
        T=V['top'];c_=T.b[3]-(np.arange(T.h)+.5)*T.px;T.M=T.M&(np.abs(c_)<=Ph.half(V))[:,None]
    if 'top' in V: v,nv,s=Ph.bend(v,q,nv,V,'top',r*ln,keep=(1,0),part=t,rounds=4,hold=ho,solid=sq);out.append(('top',s))
    if 'front' in V: v,nv,s=Ph.bend(v,q,nv,VF,'front',r*ln*.8,keep=(1,0),rounds=4,hold=ho,solid=sf,part=(1-np.clip(1.5-(D[:,[i for i,l in enumerate(N) if l.type=='tail']].min(1)-D.min(1))/(.01*ln),0,1) if any(l.type=='tail' for l in N) else np.ones(len(v)))*(1-lm*apart));out.append(('front',s))
    hdn=np.array([l.type in('head','jaw') for l in N])
    if am.any(): f_=V['front'];v,nv,s=Ph.bend(v,q,nv,{'front':Ph.View('front',f_.im,f_.full,f_.b)},'front',.6*r*ln,rounds=5,part=aw);out.append(('arms',s))
    if 'headfront' in V and hdn.any(): # the head as wide as in its own large picture
        ph=np.clip(.5+(np.where(hdn,1e9,D).min(1)-np.where(hdn,D,1e9).min(1))/(.02*ln),0,1);v,nv,s=Ph.bend(v,q,nv,VF,'headfront',.5*r*ln,keep=(1,0),rounds=4,part=ph,hold=ho,solid=sf if sf is not None else sq);out.append(('face',s))
    v,nv,s=Ph.bend(v,q,nv,V,'side',.4*r*ln,rounds=3,legs=lm,hold=ho,solid=sq);out.append(('side',s))
    v0_=v.copy()
    for _ in range(9): v=S.relax(S.relax(v,q,1,.5),q,1,-.53) # rough edges of the pictures are hair, not shape
    if ho is not None: v=v0_+(v-v0_)*ho[:,None]
    nv=S.normals(v,q)
    pn=[d['at'] for d in J.get('hard',[]) if d['type']=='eye' and d['at'][0] is not None]+J.get('pins',[])
    ey=[d['at'] for d in J.get('hard',[]) if d['type']=='eye' and 'at' in d]
    if ey and 'headfront' in V: V['headfront'].eyez=ey[0][2]-.004*ln
    if pn: v,nv=Ph.pin(v,nv,q,pn,ln,V['side'])
    say('outline like the picture: '+', '.join(f'{k} {s[0]:.0%} -> {s[-1]:.0%}' for k,s in out));return v,nv
def place(J,L,v,nv):
    """eyes and the like written as [null, y, z] are put on the skin"""
    for d in J.get('hard',[]):
        if 'at' in d and d['at'][0] is not None and J.get('pictures') and d['type']=='eye': # [x, y, z]: x and z from the front picture, sunk into the skin from the front and the side
            x,y,z=d['at'];r=d.get('size',.03);d.setdefault('deep',.72);flat_=(J['style'] if isinstance(J.get('style'),str) else (J.get('style') or {}).get('like')) in('facets','paper');d['deep']=.40 if flat_ else d['deep'];m=(np.hypot(v[:,0]-x,v[:,2]-z)<max(.8*r,.006))&(nv[:,1]<.2)
            if m.any(): i=np.where(m)[0];i=i[v[i,1]<v[i,1].min()+3*r];n=S.nrm(nv[i].mean(0));c=np.r_[x,np.median(v[i,1]),z]-n*r*d.get('deep',.72);d['at']=c.tolist();d.setdefault('look',[float(n[0])*.6,-1.,float(n[2])*.3])
        elif 'at' in d and d['at'][0] is None:
            y,z=d['at'][1:];r=d.get('size',.03);m=(np.hypot(v[:,1]-y,v[:,2]-z)<max(.7*r,.006))&(v[:,0]>0)
            if not m.any(): raise ValueError(f'"{d["name"]}": there is no skin at y {y}, z {z}')
            i=np.where(m)[0];x=float(np.percentile(v[i,0],80));n=S.nrm(nv[i].mean(0));d['at']=[x-r*d.get('deep',.62),y,z];d.setdefault('look',[float(n[0]),float(n[1])-.25,float(n[2])*.5])
def build(J,quality='final',tex=4096):
    V=None;Js=J
    if J.get('pictures'):
        V=Ph.load(f'{WORK}/{J["name"]}');[setattr(x,'M1',x.M) for x in V.values()];Js=json.loads(json.dumps(J));Wg.hide(J.get('wings'),V);Am.hide(json.loads(json.dumps(J.get('arms') or [])),V,J);Am.stance(J,V);Ph.measure(Js,V);V['side'].M=Ph.near(Js,V);Js['lumps']=Js.get('lumps',[])+(Ph.fill(Js,V) if J.get('filled',True) else []);J=Js
    J=feet(J);check(J)
    extras.V=V;t0=time.time();bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.world=bpy.data.worlds.new('w')
    if (J.get('style') or {}).get('like')=='blocks': # stiff thin things are made of cubes too
        ho_=[d for d in J.get('hard',[]) if d['type']=='horn' and max(p[3] for p in d['points'])>0];w_=.9*float(np.ptp([p[2] for l in J['limbs'] for p in l['points']]))/int(J['style'].get('cells',56))
        J=dict(J,hard=[d for d in J.get('hard',[]) if d not in ho_],limbs=J['limbs']+[dict(name=d['name'],type='limb',on=d.get('on','spine'),mirror=bool(d.get('mirror')),points=[[*p[:3],max(p[3],w_),max(p[4],w_)] for p in d['points']]) for d in ho_])
        J=dict(J,lumps=[dict(m,corner=9.) if m.get('tower') else m for m in J.get('lumps',[])])
    L=S.limbs(J);M=S.mirrored(J.get('lumps',[]),S.Lump);B=R.skeleton(L);fine=195 if quality=='final' else 170;jl={l for l in L if l.type=='jaw'} # a jaw is a piece of its own, or the mouth could not open
    for l in L:
        if l.on in jl: jl.add(l)
    jn={l.name for l in jl}|{l.d['name'] for l in jl};Lb=[l for l in L if l not in jl];Mb=[m for m in M if m.on not in jn];v,q,h,loose=S.skin(J,Lb,Mb,fine);v=S.relax(v,q,4)
    if jl:
        v2,q2,_,_=S.skin(dict(J,finer=1),sorted(jl,key=lambda l:L.index(l)),[m for m in M if m.on in jn],70 if quality=='final' else 50);v2=S.relax(v2,q2,4);q=np.vstack([q,q2+len(v)]);v=np.vstack([v,v2])
    nv=S.normals(v,q);W2=None
    if V: v,nv=fit(J,L,Lb,v,q,nv,V);place(J,L,v,nv)
    size=float(np.ptp(v,axis=0).max());F=lambda p:S.field(L,M,p)
    if loose>1: say(f'WARNING: the body is in {loose} separate pieces. A limb does not touch the limb it is on')
    thick=5.2*float(np.median(sorted([max(l.C[:,3:].max(1)) for l in L if l.type in('spine','head','neck','leg','arm','limb','tail')])[-3:]));thick=min(size,thick);C,info=K.paint(J,v,nv,L,thick)
    if V:
        er_=np.array([l.type=='ear' for l in L if l.d.get('skin') is not False]);er_=np.clip(1.2-(info[0][:,er_].min(1)-info[0].min(1))/(.01*size),0,1) if er_.any() else 0.
        hd=[i for i,l in enumerate([l for l in L if l.d.get('skin') is not False]) if l.type in('head','jaw','ear','fang')];d0=info[0];hp=np.clip(1.4-(d0[:,hd].min(1)-d0.min(1))/(.02*size),0,1) if hd else None
        tl_=np.array([l.type=='tail' for l in L if l.d.get('skin') is not False]);tl_=np.clip(.5+(np.where(tl_,1e9,d0).min(1)-np.where(tl_,d0,1e9).min(1))/(.01*size),0,1) if tl_.any() else None
        if tl_ is not None and next(l for l in L if l.type=='tail').len<.15*size: tl_=None # a stump hides nothing
        if tl_ is not None and 'back' in V:
            b_=V['back'];t_=next(l for l in L if l.type=='tail');y_,x_=np.mgrid[0:b_.h,0:b_.w];z_=b_.b[3]-(y_+.5)*b_.px;b_.paint=b_.M&~((np.abs(b_.b[0]+(x_+.5)*b_.px)<1.25*t_.C[:,3].max())&(z_<t_.C[0,2]+t_.C[0,4]))
        aw_=None;am_=np.array([l.type=='arm' and 'marked' in l.d for l in L if l.d.get('skin') is not False])
        if am_.any():
            aw_=np.clip(.5+(np.where(am_,1e9,d0).min(1)-np.where(am_,d0,1e9).min(1))/(.015*size),0,1);s_=V['side'];V['armside']=Ph.View('armside',s_.im,s_.full,s_.b);ar_=json.loads(json.dumps(J['arms']));ia_=[l.d['marked'] for l in L if l.d.get('skin') is not False and l.type=='arm' and 'marked' in l.d];wh_=np.array(ia_)[d0[:,am_].argmin(1)];S_=[a['side'] for a in ar_];f_=V['front']
            for a in ar_: F_=np.abs(np.array(a['front'],float));a['w'],a['c']=Am.widths(Ph.View('front',f_.im,f_.full,f_.b),Am.path(F_))
            def off(p,ar_=ar_,wh_=wh_):
                o=p.copy()
                for i in range(len(ar_)): m=wh_==i;o[m]=Am.shift(ar_,p[m],i)
                return o
            V['armside'].off=off
            for k_ in('front','back'):
                if k_ in V: V[k_].M=V[k_].full;V[k_].__dict__.pop('paint',None) if k_=='front' or tl_ is None else None
        for x in V.values(): x.fill=Ph.spread(x.im,getattr(x,'paint',x.M));x.node=K.image('pic '+x.k,np.flipud(x.fill).copy())
        lg=np.array([l.type in('leg','arm') for l in L if l.d.get('skin') is not False]);W2,E_,dg=Ph.weights(v,nv,q,V,hp,legs=(np.where(lg,d0,1e9).min(1)<np.where(lg,1e9,d0).min(1)).astype(float) if lg.any() else None,tail=tl_,arms=aw_,crisp=bool(J.get('stance')),eye=J.get('eyeline'));C,T_=Ph.colours(v,V,W2,E_,dg,C);say('pictures cover %.0f%% of the skin'%(100*(T_>.012).mean()))
    st=J.get('style') or {};st=dict(like=st) if isinstance(st,str) else st;sl=st.get('like');nj=len(v2) if jl else 0;cell=None
    if sl and sl not in Y.KINDS: say(f'FIX: style "{sl}" is not known. Use one of: '+', '.join(Y.KINDS));sl=None
    flat=sl in('facets','blocks','paper')
    engine.true=bool(sl);engine.light=-.45 # drawn styles keep the exact colours of the picture
    if sl in('facets','paper'):
        for d in J.get('hard',[]): # the eye is a part of its own, its dark surround must not colour the faces
            if d['type']=='eye' and d['at'][0] is not None:
                for g_ in((1,-1) if d.get('mirror') else (1,)): r_=float(np.max(d['size']));e_=np.linalg.norm(v-A([d['at'][0]*g_,*d['at'][1:]]),axis=1);ri=(e_>2.1*r_)&(e_<2.9*r_);C=np.where((e_<2.1*r_)[:,None],np.median(C[ri],0) if ri.any() else C,C)
        v,q,src,fc,nb_=Y.facets(st,v,q,C,len(v)-nj,fine=np.maximum(hp,2.2*er_) if V and hd else None);nj=len(v)-nb_ if nj else 0;q=np.c_[q,q[:,2]];nv=S.normals(v,q[:,:3]);C=C[src]
        W2={a_:b_[src] for a_,b_ in W2.items()} if W2 and sl=='paper' else None
    ad=bpy.data.armatures.new('Skeleton');arm=bpy.data.objects.new(J['name'],ad);bpy.context.scene.collection.objects.link(arm);bpy.context.view_layer.objects.active=arm;bpy.ops.object.mode_set(mode='EDIT')
    for b in B:
        e=ad.edit_bones.new(b.name);e.head=b.a;e.tail=b.b if np.linalg.norm(b.b-b.a)>1e-4 else b.a+[0,0,.01]
        if b.parent: e.parent=ad.edit_bones[b.parent.name]
    bpy.ops.object.mode_set(mode='OBJECT');E=np.unique(np.sort(np.vstack([q[:,[0,1]],q[:,[1,2]],q[:,[2,3]],q[:,[3,0]]]),1),axis=0);E=E[E[:,0]!=E[:,1]];W=R.weights(L,B,v)
    if J.get('stance'): # the chest belongs to the spine, not to the arm: the arm begins at the shoulder joint
        tb=[b for l in L if l.type in('spine','neck') for b in l.bones];al=[l for l in L if l.type=='arm' and l.bones]
        if tb and al:
            near_=np.argmin([np.abs(v[:,2]-(b.a[2]+b.b[2])/2) for b in tb],0);ids_=A([b.id for b in tb])
            for l in al:
                x0=abs(float(l.P[0,0]));t=np.clip((np.abs(v[:,0])-.70*x0)/(.34*x0+1e-6),0,1);t=t*t*(3-2*t);ab=[b.id for b in l.bones];got=W[:,ab]*(1-t)[:,None];W[:,ab]-=got;np.add.at(W,(np.arange(len(v)),ids_[near_]),got.sum(1))
    if jl: ids=[b.id for l in jl for b in l.bones];W[:-nj,ids]=0;W[-nj:,[i for i in range(len(B)) if i not in ids]]=0;W/=np.maximum(W.sum(1,keepdims=True),1e-9)
    W=R.smooth(W,E,6 if not flat else 2);k,w=R.top4(W);sk=J['skin']
    if sl=='facets': i_=q[:,:3].ravel();v,k,w,C,nv=v[i_],k[i_],w[i_],np.repeat(fc,3,0),nv[i_];q=np.arange(len(v)).reshape(-1,3)
    if sl=='blocks': v,q,fc,bo,cell=Y.blocks(st,v,q,C,W,size,[(A([d['at'][0]*g_,*d['at'][1:]]),float(np.max(d['size'])),K.hexc(d.get('colour','#101010')) if d.get('pupil')=='none' else A([.01,.01,.012])) for d in J.get('hard',[]) if d['type']=='eye' for g_ in((1,-1) if d.get('mirror') else (1,))]);C=np.repeat(fc,4,0);k=np.repeat(bo,4)[:,None];w=np.ones((len(k),1));W2=None
    o=mesh('Body',v,q,col=C,smooth=not flat)
    if cell is not None: o.data.uv_layers.new(name='p_cell').data.foreach_set('uv',cell.astype(np.float32).ravel())
    if W2:
        tot=sum(W2.values());rest=np.clip(1-tot/.012,0,1);f_=(1-rest)/np.maximum(tot,1e-9);li=np.empty(len(o.data.loops),np.int32);o.data.loops.foreach_get('vertex_index',li)
        for k_,w_ in list(W2.items())+[('rest',None)]:
            at=o.data.attributes.new('w_'+k_,'FLOAT','POINT');at.data.foreach_set('value',np.asarray(w_*f_ if w_ is not None else rest,np.float32))
            if w_ is not None: a_,c_=Ph.on(V[k_],v);b_=V[k_].b;u=o.data.uv_layers.new(name='p_'+k_);u.data.foreach_set('uv',np.stack([(a_-b_[0])/(b_[1]-b_[0]),(c_-b_[2])/(b_[3]-b_[2])],1).astype(np.float32)[li].ravel())
    mat=K.skinmat('plain' if flat or sl=='painted' else 'clay' if sl=='clay' else 'skin' if sl in('ink','cel','painted') and sk.get('like')=='coat' else sk.get('like','hide'),thick,sk.get('grain',1.),sk.get('shine'),sk.get('dirt',.35),(V,W2) if W2 else None,sk.get('relief',1.) if sl not in('ink','cel','painted') else 0)
    if flat: mat.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.12
    if cell is not None: Y.grout(mat,st.get('edge',.3))
    bpy.context.view_layer.objects.active=o;o.select_set(True)
    if quality=='final':
        [setattr(o.data.uv_layers,'active',u) for u in [o.data.uv_layers.new(name='UV')] if u] if W2 or cell is not None else None
        bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(angle_limit=math.radians(62),island_margin=.0015);bpy.ops.object.mode_set(mode='OBJECT');say(f'skin: {len(q)} faces, unwrapped after {time.time()-t0:.0f} s');K.bake(o,mat,tex);[o.data.uv_layers.remove(o.data.uv_layers['p_'+k_]) for k_ in (W2 or {})];[o.data.attributes.remove(o.data.attributes['w_'+k_]) for k_ in (list(W2)+['rest'] if W2 else [])];o.data.uv_layers.remove(o.data.uv_layers['p_cell']) if cell is not None else None;say(f'surface baked after {time.time()-t0:.0f} s')
    else: o.data.materials.append(mat)
    bind(o,arm,k,w,B);O=[o]+extras(dict(J,hard=[d for d in J.get('hard',[]) if d['type']!='eye']) if sl=='blocks' else J,L,M,arm,B,size,F)
    for i_,w_ in enumerate(J.get('wings') or []):
        if i_==0: wm=None;wv=np.array([c_.co for c_ in o.data.vertices])
        im_=K.image('Wing picture',np.flipud(Ph.spread(V['side'].im,V['side'].wings[i_])).copy());wm=bpy.data.materials.new('Wing');wn=K.N(wm);wb=wn.n['Principled BSDF'];wn.l.new(wn('TexImage',image=im_).outputs[0],wb.inputs['Base Color']);wb.inputs['Roughness'].default_value=.7;wb.inputs['Specular IOR Level'].default_value=.25
        sv,sf,su=Wg.sheet(w_,V,i_,wv,size,110 if not flat else 60)
        if flat: sv,sf,su=Y.fold(sv,sf,su,int(st.get('wing_faces',160)))
        for l in [l for l in L if l.type=='wing' and l.d.get('sheet')==i_]:
            g_=l.side or 1;v3=sv*[g_,1,1];f3=sf if g_>0 else sf[:,[0,2,1,1]] if flat else sf[:,::-1];wo=mesh(l.name,v3,f3,uv=su,smooth=not flat);wo.data.materials.append(wm);wk,ww=Wg.bones(l,B,v3,None);bind(wo,arm,wk,ww,B);O.append(wo)
            if sl=='ink' or st.get('line'): hv,hf=Y.hull(v3,S.normals(v3,f3),f3,None,float(st.get('line',.003))*size);wi=mesh(l.name+' line',hv,hf);wi.visible_shadow=wi.visible_diffuse=wi.visible_glossy=False;wi.data.materials.append(Y.inkmat(quality!='final'));bind(wi,arm,wk,ww,B);O.append(wi)
        if sl in('ink','cel'): Y.glow(wm,st.get('glow',.35))
    if sl in('ink','cel'): Y.glow(o.data.materials[0],st.get('glow',.35))
    if sl=='ink' or st.get('line'):
        hv,hf=Y.hull(v,S.normals(v,q[:,:4]) if len(q[0])==4 else S.normals(v,q),q,E if not flat else None,float(st.get('line',.003))*size);io=mesh('Ink line',hv,hf);io.visible_shadow=io.visible_diffuse=io.visible_glossy=False;io.data.materials.append(Y.inkmat(quality!='final'));bind(io,arm,k,w,B);O.append(io)
    if flat:
        for x in O[1:]: x.data.polygons.foreach_set('use_smooth',np.zeros(len(x.data.polygons),bool))
    if J.get('hair'):
        hv,hf,hu,hc,hn,hs=K.locks(v,Lb,J['hair'],lambda p:S.field(L,Mb,p),thick);ho=mesh('Long hair',hv,hf,uv=hu,col=hc,nor=hn);ho.data.materials.append(K.furmat(.48));bind(ho,arm,k[hs],w[hs],B);O.append(ho)
    if (J.get('fur') or {}).get('like') and not flat: # hair by one word
        F_=J['fur'];u_={'short':.006,'long':.016,'shaggy':.026}.get(F_['like'],.012)*size*F_.get('times',1.);has=lambda *t:[l.d['name'] for l in L if l.type in t and l.side>=0]
        wh=[dict(on=has('neck'),long=1.35*u_,stand=.34),dict(on=has('tail'),long=1.3*u_),dict(on=has('leg','arm'),long=.7*u_,stand=.12)]+[dict(on=[n_],**{'from':.72},long=0) for n_ in has('leg')]+[dict(on=has('head','jaw'),long=.40*u_,stand=.12),dict(on=has('head'),**{'from':.24},long=0),dict(on=has('jaw'),long=0),dict(on=has('ear'),long=.30*u_,stand=.12)]
        for d in J.get('hard',[]):
            if d['type']=='eye' and d['at'][0] is not None: wh.append(dict(near=d['at'],size=2.0*float(np.max(d['size'])),mirror=True,long=0))
        hd_=next((l for l in L if l.type=='head'),None)
        if hd_ is not None: wh.append(dict(near=hd_.P[-1,:3].tolist(),size=float(1.5*hd_.P[-1,3:].max()),long=0))
        J['fur']=dict(long=u_,stand=.22,tufts=int(F_.get('tufts',90000 if F_['like']!='short' else 130000)),where=[w_ for w_ in wh if w_.get('on',1)]+F_.get('where',[]),light=1.75)
    if J.get('fur'):
        fv,ff,uv,fc,fn,src=K.fur(v,q,nv,np.clip(C*J['fur'].get('light',1.),0,1),L,J['fur'] if quality=='final' else dict(J['fur'],tufts=int(J['fur'].get('tufts',42000)*.6)),info,thick);fo=mesh('Hair',fv,ff,uv=uv,col=fc,nor=fn);fo.data.materials.append(K.furmat());bind(fo,arm,k[src],w[src],B);O.append(fo)
    say(f'{J["name"]}: {len(B)-1} bones, {sum(len(x.data.polygons) for x in O)} faces, {size:.2f} m, {time.time()-t0:.0f} s');return L,M,B,arm,O,size
def together(O):
    G={}
    for o in O:
        if o.name in('Body','Hair') or len(o.data.materials)!=1: continue
        G.setdefault((o.data.materials[0].name,bool(o.data.uv_layers)),[]).append(o)
    out=[o for o in O if not any(o in g for g in G.values())]
    for (mn,_),g in G.items():
        bpy.ops.object.select_all(action='DESELECT');[o.select_set(True) for o in g];bpy.context.view_layer.objects.active=g[0]
        if len(g)>1: bpy.ops.object.join()
        g[0].name=mn;out.append(g[0])
    return out
def cutout(p):
    """hair is cut out, not see-through: otherwise engines draw the body over it"""
    import struct
    b=open(p,'rb').read();k=struct.unpack('<I',b[12:16])[0];J=json.loads(b[20:20+k]);rest=b[20+k:]
    for m in J['materials']:
        if m.get('alphaMode')=='BLEND': m['alphaMode']='MASK';m['alphaCutoff']=.35
    j=json.dumps(J,separators=(',',':')).encode();j+=b' '*(-len(j)%4);open(p,'wb').write(b[:8]+struct.pack('<III',20+len(j)+len(rest),len(j),0x4E4F534A)+j+rest)
def animate(L,B,arm,want=None):
    rg=R.Rig(L,B);C=R.clips(rg,want);arm.animation_data_create();rest={b.name:arm.data.bones[b.name].matrix_local.copy() for b in B};info=[]
    for fr,inf in C:
        a=bpy.data.actions.new(inf['name']);a.use_fake_user=True;arm.animation_data.action=a;last={}
        fr_=fr+([fr[0]] if inf['loop'] else [])
        for f,(Rm,p) in enumerate(fr_):
            pose={}
            for b in B:
                T=Matrix.Translation(p[b.id].tolist())@Matrix(np.asarray(Rm[b.id]).tolist()).to_4x4()@Matrix.Translation((-b.a).tolist());pose[b.name]=T@rest[b.name]
            for b in B:
                pb=arm.pose.bones[b.name];pb.rotation_mode='QUATERNION';par=b.parent
                bm=(rest[par.name].inverted()@rest[b.name]).inverted()@(pose[par.name].inverted()@pose[b.name]) if par else rest[b.name].inverted()@pose[b.name];loc,qu,_=bm.decompose()
                if b.name in last and qu.dot(last[b.name])<0: qu.negate()
                last[b.name]=qu.copy();pb.rotation_quaternion=qu;pb.keyframe_insert('rotation_quaternion',frame=f)
                if b.parent is None or b.parent.parent is None: pb.location=loc;pb.keyframe_insert('location',frame=f)
        info.append(dict(inf,frames=len(fr_)-1))
    return info,rg
def play(arm,name):
    a=bpy.data.actions[name];arm.animation_data.action=a
    if hasattr(arm.animation_data,'action_slot') and a.slots: arm.animation_data.action_slot=a.slots[0]
# ---- pictures
def studio(size,centre):
    sc=bpy.context.scene;w=sc.world;w.use_nodes=True;n=w.node_tree;bg=n.nodes.get('Background') or n.nodes.new('ShaderNodeBackground');ow=n.nodes.get('World Output') or n.nodes.new('ShaderNodeOutputWorld');n.links.new(bg.outputs[0],ow.inputs[0]);t=n.nodes.new('ShaderNodeMix');t.data_type='RGBA';lp=n.nodes.new('ShaderNodeLightPath');n.links.new(lp.outputs[0],t.inputs[0]);t.inputs[6].default_value=(.23,.26,.30,1);t.inputs[7].default_value=(.085,.083,.082,1);n.links.new(t.outputs[2],bg.inputs[0]);bg.inputs[1].default_value=1.
    def area(p,e,s,c):
        l=bpy.data.lights.new('l','AREA');l.energy=e*size*size;l.size=s*size;l.color=c;o=bpy.data.objects.new('l',l);o.location=A(centre)+A(p)*size;o.rotation_euler=(-A(p)).tolist() and __import__('mathutils').Vector((-A(p)).tolist()).to_track_quat('-Z','Y').to_euler();sc.collection.objects.link(o)
    area([-1.1,-1.5,1.5],62,.7,(1,.95,.88));area([1.6,-.9,.7],20,1.2,(.82,.9,1));area([.9,1.6,1.3],58,.6,(1,.9,.78));area([-1.4,1.2,.9],30,.6,(.8,.9,1))
    v=A([[-9,-9,0],[9,-9,0],[9,9,0],[-9,9,0]],float)*size;f=mesh('Floor',v,A([[0,1,2,3]]));m=K.plain('floor','#6b655e',.9);n=K.N(m);r=n.math('DIVIDE',n('VectorMath',operation='LENGTH',i={0:n('TexCoord').outputs['Object']}).outputs['Value'],float(size));n.l.new(n.ramp(r,1.1,4.,1.,0.),n.n['Principled BSDF'].inputs['Alpha']);f.data.materials.append(m);return f
def frame(O): lo,hi=box(O);e=hi-lo;return max(float(max(e[0],e[1])),float(e[2])*1.36)
def camera(size,centre,az,el=8,dist=2.7,lens=70,aim=None):
    sc=bpy.context.scene;c=sc.camera
    if c is None: c=bpy.data.objects.new('cam',bpy.data.cameras.new('cam'));sc.collection.objects.link(c);sc.camera=c
    a,e=math.radians(az),math.radians(el);t=A(aim if aim is not None else centre,float);d=A([math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)])*dist*size;c.location=t+d;c.data.lens=lens;c.data.clip_start=.002*size;c.data.clip_end=60*size;c.rotation_euler=__import__('mathutils').Vector((-d).tolist()).to_track_quat('-Z','Y').to_euler();return c
def engine(samples,w,h,fast=False):
    sc=bpy.context.scene;sc.render.resolution_x,sc.render.resolution_y=w,h;true=getattr(engine,'true',False);sc.view_settings.view_transform='Standard' if true else 'AgX';sc.view_settings.look='None' if true else 'AgX - Medium High Contrast';sc.view_settings.exposure=getattr(engine,'light',0.) if true else 0.;sc.render.image_settings.file_format='JPEG';sc.render.image_settings.quality=92
    sc.render.engine='CYCLES';sc.cycles.samples=samples;sc.cycles.use_denoising=True;sc.cycles.transparent_max_bounces=24;p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='METAL';p.get_devices();[setattr(d,'use',d.type=='METAL') for d in p.devices];sc.cycles.device='GPU'
def shot(path): bpy.context.scene.render.filepath=path;bpy.ops.render.render(write_still=True)
def box(O):
    P=[]
    for o in O: x=np.empty(len(o.data.vertices)*3,np.float32);o.data.vertices.foreach_get('co',x);P.append(x.reshape(-1,3))
    P=np.vstack(P);return P.min(0),P.max(0)
def load(n):
    p=f'{WORK}/{n}/creature.json'
    try: return json.load(open(p))
    except json.JSONDecodeError as e: raise ValueError(f'{p} is not valid JSON: line {e.lineno}, {e.msg}')
def cmd_pictures(n,src,length=None,height=None):
    """cuts the pictures out and gives them metres. src: the folder with side.png, frontback.png, top.png, head.png"""
    d=f'{WORK}/{n}';os.makedirs(d,exist_ok=True);src=src if os.path.isabs(src) else os.path.join(HERE,src);V=Ph.prepare(src,d,float(length) if length not in(None,'-') else None,float(height) if height else None);L=None
    for k,v in V.items(): Ph.grid(v,f'{d}/pics/grid-{k}.jpg')
    b=V['side'].b;x0,x1,y0,y1=Ph.bbox(V['side'].M);say(f'{n}: {(x1-x0)*V["side"].px:.2f} m long, {(y1-y0)*V["side"].px:.2f} m high. Look at work/{n}/pics/grid-*.jpg: '+', '.join(V))
    if getattr(V['side'],'nohead',False): say('head.png does not show the same head as the whole figure (it wears a hat there), so it is not used')
    for k in V:
        if getattr(V[k],'score',None) is not None: say(f'{k}: found in the large picture, sure {V[k].score:.2f}')
def cmd_frompics(kind='',n='',src='',length=None,height=None):
    """begin from pictures: cut them out, and lay the skeleton of a similar animal over them as a first guess"""
    T={f[:-5]:f'{HERE}/starters/{f}' for f in sorted(os.listdir(HERE+'/starters')) if f.endswith('.json')};T.update({k:f'{WORK}/{k}/creature.json' for k in('wolf','dragon','spider','ogre','serpent') if os.path.exists(f'{WORK}/{k}/creature.json')})
    if kind not in T or not src: say('STOP: write ./kit frompics SKELETON NAME PICTURE-FOLDER LENGTH, for example ./kit frompics horse mypony ../picturekit/subjects/mypony/pictures 2.4   Skeletons: '+', '.join(T));return
    p=f'{WORK}/{n}/creature.json'
    if os.path.exists(p): say(f'STOP: work/{n}/creature.json exists already. Choose another name, or change that file');return
    cmd_pictures(n,src,length,height);V=Ph.load(f'{WORK}/{n}');s=V['side'];x0,x1,y0,y1=Ph.bbox(s.M);J=json.load(open(T[kind]));ps=[q for l in J['limbs'] for q in l['points']];a0,a1=min(q[1]-q[-1]*.7 for q in ps),max(q[1]+q[-1]*.7 for q in ps);z1=max(q[2]+q[-1] for q in ps);b0,b1=s.b[0]+x0*s.px,s.b[0]+x1*s.px;h=(y1-y0)*s.px;O=[]
    for l in J['limbs']:
        l={k:v for k,v in l.items() if k in('name','type','on','mirror','move','voice','spring','foot','toes','claw','blend')};l['points']=next(m for m in J['limbs'] if m['name']==l['name'])['points'];k=h/z1
        if 'blend' in l: l['blend']=round(l['blend']*k,3)
        l['points']=[[round(q[0]*k,3),round(b0+(q[1]-a0)/(a1-a0)*(b1-b0),3),round(q[2]*k,3)]+([round(q[3]*k,3),round(q[4]*k,3) if len(q)>4 else round(q[3]*k,3)] if l.get('type') in('jaw','ear','fang') else []) for q in l['points']];O.append(l)
    e=next((d for d in J.get('hard',[]) if d['type']=='eye'),None);D=[dict(name='eye',type='eye',mirror=True,on='head',at=[None,round(b0+(e['at'][1]-a0)/(a1-a0)*(b1-b0),3),round(e['at'][2]*k,3)],size=round(e['size']*k,3),colour=e.get('colour','#6b4a1c'),pupil=e.get('pupil','round'),white=e.get('white','#1c130c'))] if e else []
    write(dict(title=n,pictures=True,skin=dict(like=J['skin'].get('like','hide') if J['skin'].get('like')!='fur' else 'coat',colour='#806a50'),limbs=O,pins=[],hard=D),p);cmd_overlay(n);say(f'work/{n}/creature.json has the skeleton of a {kind}, only stretched to the length of your animal. Now move its points until they sit right: see PICTURES.md')
def cmd_begin(n='',src='',length=None,legs='paw',pairs='2'):
    """cut the pictures out and write marks.json, the list of places to read"""
    if not src or legs not in Mk.LEGS: say('STOP: write ./kit begin NAME PICTURE-FOLDER LENGTH LEGS, for example ./kit begin pony ../picturekit/subjects/pony/pictures 2.4 hoof   LEGS is one of: '+', '.join(Mk.LEGS));return
    p=f'{WORK}/{n}/marks.json'
    if os.path.exists(p): say(f'STOP: work/{n}/marks.json exists already. Change that file, or choose another name');return
    cmd_pictures(n,src,length);V=Ph.load(f'{WORK}/{n}');K_=Mk.guess(V,legs,int(pairs));marks_write(K_,p);say(f'{len(K_["feet"])} feet of the near side found. Wrote work/{n}/marks.json. Now read the places that are null from the grid pictures: see PICTURES.md');[say('  '+x) for x in Mk.check(K_,V)]
def marks_write(K_,p): open(p,'w').write('{\n'+',\n'.join(f' {json.dumps(k)}: {json.dumps(v)}' for k,v in K_.items())+'\n}\n')
def cmd_marks(n):
    """from the marks to the skeleton"""
    try: K_=json.load(open(f'{WORK}/{n}/marks.json'))
    except ValueError as e: say(f'STOP: work/{n}/marks.json is not valid JSON: {e}');return
    V=Ph.load(f'{WORK}/{n}');no_=[a.get('far')=='none' for a in K_.get('arms') or [] if isinstance(a,dict)];[a.update(far=None) for a in K_.get('arms') or [] if isinstance(a,dict) and a.get('far')=='none'];S_=Mk.check(K_,V)+Wg.problems(K_)+Am.problems(K_)
    if not S_ and K_.get('arms') and not any(no_): V2=Ph.load(f'{WORK}/{n}');Am.hide(json.loads(json.dumps(K_['arms'])),V2,K_);S_=Am.forgotten(K_,V2)
    p=f'{WORK}/{n}/creature.json'
    if S_: [say('FIX '+x) for x in S_];say(f'STOP: {len(S_)} marks to correct in work/{n}/marks.json, then run ./kit marks {n} again');return
    J=json.load(open(p)) if os.path.exists(p) else dict(title=n,pictures=True,skin=dict(like='coat',colour='#806a50'),limbs=[],hard=[]);Wg.hide(K_.get('wings'),V);ar_=json.loads(json.dumps(K_.get('arms') or []));Am.hide(ar_,V,K_);J=Mk.limbs(K_,V,J);J['arms']=K_.get('arms',[]);J.update({k:K_[k] for k in('stand','hip','skull') if k in K_});J['limbs']+=Am.chains(ar_,V);J['wings']=K_.get('wings',[]);J['limbs']+=Wg.chains(J['wings'],J['limbs']);write(J,p);cmd_overlay(n);say(f'skeleton written to work/{n}/creature.json: '+', '.join(l['name'] for l in J['limbs']))
def cmd_overlay(n,view=None,*box):
    """your chains drawn on the pictures, in seconds"""
    J=load(n);J['name']=n;V=Ph.load(f'{WORK}/{n}');Wg.hide(J.get('wings'),V);Am.hide(json.loads(json.dumps(J.get('arms') or [])),V,J);Am.stance(J,V);Ph.measure(J,V);V['side'].M=Ph.near(J,V);J['lumps']=J.get('lumps',[])+Ph.fill(J,V);L=S.limbs(J)
    for k in ([view] if view else V): Ph.grid(V[k],f'{WORK}/{n}/pics/over-{k}.jpg' if not box else f'{WORK}/{n}/pics/zoom.jpg',L,[float(x) for x in box] or None,lumps=S.mirrored(J['lumps'],S.Lump))
    say(f'look at work/{n}/pics/'+('zoom.jpg' if box else ', over-'.join(['over-'+k+'.jpg' for k in ([view] if view else V)]).replace('over-over-','over-')))
def cmd_start(kind='',n='',size='1'):
    """copies a finished animal to begin with"""
    D=HERE+'/starters';T=sorted(f[:-5] for f in os.listdir(D) if f.endswith('.json'))
    if kind not in T or not n: say('STOP: write ./kit start ANIMAL NAME, for example ./kit start horse mypony. Animals: '+', '.join(T));return
    p=f'{WORK}/{n}/creature.json'
    if os.path.exists(p): say(f'STOP: work/{n}/creature.json exists already. Choose another name, or change that file');return
    J=json.load(open(f'{D}/{kind}.json'));os.makedirs(os.path.dirname(p),exist_ok=True);write(J,p);say(f'work/{n}/creature.json is a finished {kind}. Now change it into yours, then ./kit build {n}')
def write(J,p):
    """one line for each part, so that it is easy to read and change"""
    o=['{'];ks=list(J)
    for i,k in enumerate(ks):
        c=',' if i<len(ks)-1 else ''
        if isinstance(J[k],list) and J[k] and isinstance(J[k][0],dict): o.append(f' "{k}": [');o+=['  '+json.dumps(x)+(',' if j<len(J[k])-1 else '') for j,x in enumerate(J[k])];o.append(' ]'+c)
        else: o.append(f' "{k}": {json.dumps(J[k])}{c}')
    open(p,'w').write('\n'.join(o+['}'])+'\n')
def compare(n,d,size,c):
    """the pictures above, the model below, same scale and same cut"""
    V=Ph.load(f'{WORK}/{n}');sc=bpy.context.scene;R_=[]
    for k in ('side','front','back','headside','headfront'):
        if k not in V: continue
        b=V[k].b;w,h=b[1]-b[0],b[3]-b[2];f=680/max(w,h*1.3);W_,H_=int(w*f),int(h*f);t=Ph.TOWARDS[k];m=((b[0]+b[1])/2,(b[2]+b[3])/2);aim=[c[0],m[0],m[1]] if k in('side','headside') else [m[0] if k!='back' else -m[0],c[1],m[1]]
        camera(size,c,{'side':90,'headside':90,'front':0,'headfront':0,'back':180}[k],0,3,aim=aim);sc.camera.data.type='ORTHO';sc.camera.data.ortho_scale=max(w,h);engine(32,W_,H_);sc.world.node_tree.nodes['Background'].inputs[1].default_value=2.6;shot(f'{d}/c_{k}.jpg');sc.world.node_tree.nodes['Background'].inputs[1].default_value=1.;sc.camera.data.type='PERSP'
        os.system(f'cd "{d}" && magick ../pics/{k}.png -background "#777" -flatten -resize {W_}x{H_}! p_{k}.jpg && magick p_{k}.jpg c_{k}.jpg -append -bordercolor "#222" -border 3 r_{k}.jpg');R_.append(f'r_{k}.jpg')
    os.system(f'cd "{d}" && magick montage {" ".join(x for x in R_ if "head" not in x)} -tile {len([x for x in R_ if "head" not in x])}x -geometry +2+2 -gravity south -background "#222" -resize 1900x compare-body.jpg; '+(f'magick montage {" ".join(x for x in R_ if "head" in x)} -tile 2x -geometry +2+2 -background "#222" compare-head.jpg; ' if any('head' in x for x in R_) else '')+'rm -f p_*.jpg c_*.jpg r_*.jpg')
def cmd_build(n,q='draft'):
    J=load(n);J['name']=n;d=f'{WORK}/{n}/shots';os.makedirs(d,exist_ok=True);L,M,B,arm,O,size=build(J,q);lo,hi=box(O);c=(lo+hi)/2;fl=studio(size,c);fl.location.z=min(lo[2],0);engine(48,900,700)
    head=next((l for l in L if l.type=='head'),None)
    if J.get('pictures'): compare(n,d,size,c);engine(48,900,700)
    V={'side':(90,5),'front':(0,6),'quarter':(38,14),'back':(205,16)}
    if J.get('pictures'): V={'quarter':(38,14),'back':(205,16)}
    for k,(a,e) in V.items(): camera(frame(O),c,a,e,2.35);shot(f'{d}/{k}.jpg')
    if head: hc=head.C[:,:3].mean(0);r=max(head.len,.16*size);camera(r,hc,42,8,4.2);shot(f'{d}/face.jpg')
    os.system(f'cd "{d}" && magick montage {" ".join(x+".jpg" for x in V)} {"face.jpg" if head else ""} -tile 3x -geometry 800x622+4+4 -background "#222" sheet.jpg');bpy.ops.wm.save_as_mainfile(filepath=f'{WORK}/{n}/{n}.blend',compress=True);say(f'pictures: creatures/work/{n}/shots/sheet.jpg'+(', compare-body.jpg and compare-head.jpg (above: the picture, below: yours)' if J.get('pictures') else ''))
def cmd_moves(n,*want):
    """a strip of pictures of each movement, quickly. cat:run shows the run in another style"""
    J=load(n);J['name']=n;tag=''
    if want and ':' in want[0]: tag=want[0].split(':')[0]+'_';J['limbs'][0]['move']=tag[:-1];want=[w.split(':')[-1] for w in want]
    d=f'{WORK}/{n}/moves';os.makedirs(d,exist_ok=True);L,M,B,arm,O,size=build(J,'draft');inf,rg=animate(L,B,arm,want or None);lo,hi=box(O);c=(lo+hi)/2;fl=studio(size,c);fl.location.z=rg.ground;engine(12,460,360);rows=[]
    for i in inf:
        play(arm,i['name'])
        for k in range(8 if i['loop'] else 12): bpy.context.scene.frame_set(int(round(i['frames']*k/(8 if i['loop'] else 11))));camera(frame(O),c,62,9,2.9);shot(f'{d}/{tag}{i["name"]}{k}.jpg')
        os.system(f'cd "{d}" && magick montage {" ".join(tag+i["name"]+str(k)+".jpg" for k in range(8 if i['loop'] else 12))} -tile 4x -geometry +3+3 -background "#222" {tag}{i["name"]}.jpg && rm {tag}{i["name"]}[0-9].jpg; rm -f {tag}{i["name"]}1[01].jpg');say(f'{i["name"]}: {i["seconds"]} s, {i["speed"]} m/s -> creatures/work/{n}/moves/{tag}{i["name"]}.jpg')
def cmd_poses(n):
    """a standing figure in its own pose, in T pose and in A pose: shows whether the arms bend well at the shoulder"""
    J=load(n);J['name']=n;d=f'{WORK}/{n}/shots';os.makedirs(d,exist_ok=True);L,M,B,arm,O,size=build(J,'draft');lo,hi=box(O);c=(lo+hi)/2;fl=studio(size,c);fl.location.z=min(lo[2],0);engine(32,620,720);X=[l for l in L if l.type=='arm' and l.bones];F=[]
    if not X: say('STOP: this creature has no arms');return
    wide=max([frame(O)]+[2.*(abs(float(l.C[0,0]))+float(l.len)) for l in X])
    for k,down in(('own',None),('T',0.),('A',45.)):
        for b in arm.pose.bones: b.matrix_basis=Matrix.Identity(4)
        bpy.context.view_layer.update()
        for l in X if down is not None else []:
            t=A([(1 if l.C[-1,0]>=0 else -1)*math.cos(math.radians(down)),0,-math.sin(math.radians(down))])
            for i,b in enumerate(l.bones):
                pb=arm.pose.bones[b.name];m=(Matrix(R.between(b.b-b.a,t).tolist())@arm.data.bones[b.name].matrix_local.to_3x3()).to_4x4();m.translation=pb.head.copy() if i==0 else arm.pose.bones[l.bones[i-1].name].tail.copy();pb.matrix=m;bpy.context.view_layer.update()
        for v,a in(('front',0),('quarter',38)): camera(wide,c,a,6,2.6);shot(f'{d}/pose_{k}_{v}.jpg');F.append(f'pose_{k}_{v}.jpg')
    os.system(f'cd "{d}" && magick montage {" ".join(F[::2]+F[1::2])} -tile 3x -geometry +4+4 -background "#222" poses.jpg && rm pose_*.jpg');say(f'its own pose, T pose, A pose: creatures/work/{n}/shots/poses.jpg')
def cmd_final(n,tex=None):
    J=load(n);J['name']=n;tex=tex or ('2048' if (J.get('style') or {}).get('like') in('blocks','facets','paper') else '4096');L,M,B,arm,O,size=build(J,'final',int(tex));O=together(O);inf,rg=animate(L,B,arm);d=f'{OUT}/{n}';os.makedirs(d,exist_ok=True);bpy.ops.object.select_all(action='DESELECT');[o.select_set(True) for o in O+[arm]];bpy.context.scene.render.fps=60
    bpy.ops.export_scene.gltf(filepath=f'{d}/{n}.glb',export_format='GLB',use_selection=True,export_animations=True,export_animation_mode='ACTIONS',export_force_sampling=True,export_image_format='WEBP' if False else 'JPEG',export_jpeg_quality=88,export_vertex_color='MATERIAL',export_yup=True,export_def_bones=False,export_optimize_animation_size=True)
    cutout(f'{d}/{n}.glb')
    lp=f'{OUT}/list.json';ls=[x for x in (json.load(open(lp)) if os.path.exists(lp) else []) if x['name']!=n]+[dict(name=n,title=J.get('title',n))];json.dump(ls,open(lp,'w'))
    json.dump(dict(name=J.get('title',n),size=size,ground=float(rg.ground),clips=inf,bones=len(B)-1),open(f'{d}/info.json','w'));play(arm,'idle');bpy.context.scene.frame_set(0);lo,hi=box(O);c=(lo+hi)/2;fl=studio(size,c);fl.location.z=rg.ground;engine(96,1500,1100);[Y.inkview(m) for m in bpy.data.materials if m.name.startswith('Ink')];camera(frame(O),c,38,10,2.35);shot(f'{d}/{n}.jpg');bpy.ops.wm.save_as_mainfile(filepath=f'{d}/{n}.blend',compress=True);say(f'done: creatures/out/{n}/{n}.glb, {os.path.getsize(f"{d}/{n}.glb")/1e6:.1f} MB, moves: '+', '.join(i['name'] for i in inf))
def cmd_styles(n):
    """the same creature with every way of moving, as one small file without the body: out/NAME/styles.glb"""
    import gaits
    J=load(n);bpy.ops.wm.read_factory_settings(use_empty=True);L=S.limbs(J);B=R.skeleton(L);rg=R.Rig(L,B)
    kd=R.kind_(rg);TB=gaits.BODIES[kd];cl=(['walk','trot','run'] if kd=='four' else ['walk','run'])+(['attack'] if kd!='none' else [])
    ad=bpy.data.armatures.new('Skeleton');arm=bpy.data.objects.new(n,ad);bpy.context.scene.collection.objects.link(arm);bpy.context.view_layer.objects.active=arm;bpy.ops.object.mode_set(mode='EDIT')
    for b in B:
        e=ad.edit_bones.new(b.name);e.head=b.a;e.tail=b.b if np.linalg.norm(b.b-b.a)>1e-4 else b.a+[0,0,.01]
        if b.parent: e.parent=ad.edit_bones[b.parent.name]
    bpy.ops.object.mode_set(mode='OBJECT');own=R.style(rg)[1].get('style','wolf');base=L[0].d.get('move') or {};base=dict(base) if isinstance(base,dict) else {};out=[]
    for st in TB:
        L[0].d['move']=dict(base,style=st);inf,_=animate(L,B,arm,cl)
        for i in inf: a=bpy.data.actions[i['name']];a.name=f'{st} {i["name"]}';out.append(dict(i,name=f'{st} {i["name"]}'))
    arm.select_set(True);bpy.context.scene.render.fps=60;d=f'{OUT}/{n}';os.makedirs(d,exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=f'{d}/styles.glb',export_format='GLB',use_selection=True,export_animations=True,export_animation_mode='ACTIONS',export_force_sampling=True,export_yup=True,export_optimize_animation_size=True)
    json.dump(dict(clips=out,styles=[dict(name=k,about=v['about']) for k,v in TB.items()],own=own),open(f'{d}/styles.json','w'));say(f'done: creatures/out/{n}/styles.glb, {os.path.getsize(f"{d}/styles.glb")/1e6:.1f} MB: '+', '.join(TB))
if __name__=='__main__':
    a=sys.argv[sys.argv.index('--')+1:]
    try: globals()['cmd_'+a[0]](*a[1:])
    except FileNotFoundError as e: say('STOP: there is no',str(e.filename).split('creatures/')[-1],'yet. Make it first')
    except KeyError as e: traceback.print_exc();say(f'STOP: something in creature.json lacks {e}')
    except Exception as e: traceback.print_exc();say('STOP:',e)
