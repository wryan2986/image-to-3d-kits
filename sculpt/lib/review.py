"""Looks at the movements: strips of pictures from several sides, and faults in numbers."""
import bpy,numpy as np,math,os,subprocess,json,time,pickle,hashlib
import moves_look as Lk,look as L
VIEW=dict(left=90,front=0,quarter=35,back=180,right=-90)
class Strip:
    """quick pictures (Workbench) of the moving light mesh on a floor with stripes that travels at the speed of the move: a foot that stands stays on its stripe"""
    def __init__(s,b,tex):
        s.b=b;s.S=Lk.Show(b.js,b.P,8,tex);Sc=bpy.context.scene;Sc.render.engine='BLENDER_WORKBENCH';d=Sc.display.shading;d.light='STUDIO';d.color_type='TEXTURE' if tex else 'VERTEX';d.show_specular_highlight=False;d.show_cavity=True;d.cavity_type='SCREEN';d.show_shadows=False;Sc.display.render_aa='8';Sc.view_settings.exposure=.95;d.background_type='VIEWPORT';d.background_color=(.36,.37,.39)
        g=b.js.get('scale',2.)/2;s.step=.5*g;v=[];f=[]
        for i in range(-60,60): y=i*s.step;k=len(v);v+=[(-1.6*g,y,0),(1.6*g,y,0),(1.6*g,y+s.step/2,0),(-1.6*g,y+s.step/2,0)];f.append((k,k+1,k+2,k+3))
        me=bpy.data.meshes.new('stripes');me.from_pydata(v,[],f);m=bpy.data.materials.new('stripes');m.diffuse_color=(.10,.12,.17,1);me.materials.append(m);s.o=bpy.data.objects.new('stripes',me);bpy.context.scene.collection.objects.link(s.o);s.S.floor.location.z=-.004*g;s.S.floor.data.materials[0].diffuse_color=(.20,.21,.23,1)
        for q in(s.o,s.S.floor): # plain floor also where the figure shows its pictures
            a=q.data.color_attributes.new('Col','FLOAT_COLOR','POINT');c=q.data.materials[0].diffuse_color;a.data.foreach_set('color',list(c)*len(q.data.vertices))
    def row(s,Ro,po,K,speed,view,c,size,asp,px,tag):
        r=[]
        for k in K: s.S.put(s.b.skin(Ro[k],po[k]));s.o.location.y=(speed*k/60)%s.step;r.append(s.S.shot(f'{tag}-{view}-{k}.png',VIEW[view],c,size,px,8 if view!='left' else 5,asp))
        return r
def strips(b,D,names,tex,out,rows=(('left',12),('front',6),('quarter',6)),px=400,per=6,only=None):
    S=Strip(b,tex);os.makedirs(out,exist_ok=True);O=[];tmp=D+'/shots/s';os.makedirs(D+'/shots',exist_ok=True)
    for q in names:
        Ro,po,i=b.m.clip(q);N=len(Ro);v=float(i.get('speed',0) or 0);ks=sorted({int(round(j*(N if i['loop'] else N-1)/(24 if i['loop'] else 23))) for j in range(24)});V=[b.skin(Ro[k],po[k]) for k in ks if k<N];lo=np.min([x.min(0) for x in V],0);hi=np.max([x.max(0) for x in V],0);c=(lo+hi)/2;R=[];T=[];h=float(hi[2]-lo[2])*1.08
        for w,n in rows:
            K=[min(N-1,int(round(j*N/n if i['loop'] else j*(N-1)/(n-1)))) for j in range(n)];wd=float((hi-lo)[1] if w=='left' else (hi-lo)[0] if w=='front' else np.hypot(*(hi-lo)[:2])*.8)*1.05;asp=max(.62,min(1.25,wd/h));r=S.row(Ro,po,K,v,w,c,max(h,wd/asp),asp,px,tmp)
            for a in range(0,n,per): R.append(r[a:a+per]);T.append([f'{q}  {w}  {k/60:.2f} s' for k in K[a:a+per]])
        p=f'{out}/{q.replace(":","-").replace(" ","_")}.jpg';Lk.sheet(R,p,T);O.append(p)
    return O
# ---- faults in numbers
from mathutils.bvhtree import BVHTree
import bones as Bo
def base(n):
    import re
    return re.sub(r'( R)?( \d+)?$','',n)
import re
CUFF=re.compile('cuff|sleeve|hand|glove|jacket|scarf|tail|fringe');FOOT=re.compile('boot|sole|toe|shoe|clog|heel|foot')
class Fault:
    """one fault of a move. size: how bad, 1 = just worth a line. knob: which setting helps, and in which direction"""
    def __init__(s,kind,move,t,size,text,knob='',where='',p=None): s.kind,s.move,s.t,s.size,s.text,s.knob,s.where,s.p=kind,move,t,float(size),text,knob,where,p
class Measure:
    """what must be true of every move, measured on the light mesh. The figure as it stands in the picture is the measure: what overlaps there already is not a fault"""
    def __init__(s,b):
        s.b=b;sk=b.sk;s.sc=b.m.sc;s.V=V=b.V.astype(float);s.tall=float(np.ptp(V[:,2]));W=b.raw.astype(float).copy()
        for x,w,c in b.bones.riders: W[:,:len(w)]+=W[:,x.id:x.id+1]*w[None];W[:,x.id]=0
        ids=lambda f:[q.id for q in sk.B if q.limb is not None and f(q)];sum_=lambda I:W[:,I].sum(1) if len(I) else np.zeros(len(V))
        s.trunk=sum_(ids(lambda q:q.limb.type in('spine','neck','head')));s.cloth=sum_([x.id for x in sk.X if x.name.startswith('skirt')])
        off=np.cumsum([0]+[len(p['v']) for p in b.P]);s.pid=np.repeat(np.arange(len(b.P)),np.diff(off));s.name=[p['name'] for p in b.P];s.F=np.concatenate([p['f']+o for p,o in zip(b.P,off)]);s.fp=s.pid[s.F[:,0]];s.kind=[b.kind.get(n,'') for n in s.name];n,c=s.normals(V);s.n0,s.c0=n,c
        A=np.linalg.norm(np.cross(V[s.F[:,1]]-V[s.F[:,0]],V[s.F[:,2]]-V[s.F[:,0]]),axis=1)/2;s.area=A;vn=np.zeros_like(V)
        for i in range(3): np.add.at(vn,s.F[:,i],n*A[:,None])
        s.vn=vn/np.maximum(np.linalg.norm(vn,axis=1,keepdims=True),1e-12)
        # sides
        s.arm={};s.leg={}
        for l in sk.L:
            if l.type=='arm':
                k=[q.id for q in l.bones[1:]]+[q.id for d in b.m.dig[l] for q in d.bones];s.arm['left' if l.side>0 else 'right']=(sum_(k),l)
            if l.type=='leg':
                k=[q.id for q in l.bones]+[q.id for d in sk.L if d.on is l for q in d.bones];s.leg['left' if l.side>0 else 'right']=(sum_(k),sum_([q for q in k if q not in(l.bones[0].id,)]),l)
        t=(s.trunk+s.cloth)[s.F].mean(1);zc=c[:,2];g=t>.6;mid=np.zeros((len(c),2))
        if g.any():
            z=np.linspace(zc[g].min(),zc[g].max(),24);m=[]
            for q in z: k=g&(np.abs(zc-q)<.05*s.sc);m.append((np.quantile(c[k][:,:2],.05,0)+np.quantile(c[k][:,:2],.95,0))/2 if k.sum()>4 else np.zeros(2))
            m=np.array(m);mid=np.stack([np.interp(zc,z,m[:,i]) for i in(0,1)],1)
        s.out=(n[:,:2]*(c[:,:2]-mid)).sum(1)>-.02*s.sc;s.body=np.where(g&(s.out|(np.abs(n[:,2])>.6)))[0];s.core=s.body[s.trunk[s.F[s.body]].mean(1)>.6]
        r=np.random.default_rng(3);pick=lambda g,k:g if len(g)<=k else np.sort(r.choice(g,k,replace=False));s.pick=pick
        s.P_arm={k:pick(np.where(w>.85)[0],700) for k,(w,l) in s.arm.items()};s.P_low={k:pick(np.where(lo>.9)[0],500) for k,(w,lo,l) in s.leg.items()};s.F_leg={k:np.where(w[s.F].mean(1)>.7)[0] for k,(w,lo,l) in s.leg.items()}
        tr=s.tree(V,s.body);s.R_arm={k:s.depth(tr,V[g],s.body)[0] for k,g in s.P_arm.items()};s.R_low={}
        for k,g in s.P_low.items():
            o=[q for q in s.leg if q!=k];s.R_low[k]=s.depth(s.tree(V,s.F_leg[o[0]]),V[g],s.F_leg[o[0]])[0] if o else np.zeros(len(g))
        tc=s.tree(V,s.core);s.R_lift={k:s.depth(tc,V[g],s.core)[0] for k,g in s.P_low.items()}
        s.covers();s.parts();s.joints();s.feet()
        s.probe=pick(np.arange(len(V)),500)
    def normals(s,V):
        a,b,c=(V[s.F[:,i]] for i in range(3));n=np.cross(b-a,c-a);return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12),(a+b+c)/3
    def tree(s,V,ix):
        if not len(ix): return None
        u=np.unique(s.F[ix]);return BVHTree.FromPolygons(V[u].tolist(),np.searchsorted(u,s.F[ix]).tolist(),all_triangles=True)
    def depth(s,tr,P,ix,far=.25,need=0,least=.008):
        """how deep points are under the surface (0: outside), and which face is nearest"""
        d=np.zeros(len(P));f=np.full(len(P),-1)
        if tr is None: return d,f
        for i,p in enumerate(P):
            q,n,k,e=tr.find_nearest(p,far*s.sc)
            if q is None: continue
            x=(p[0]-q[0])*n[0]+(p[1]-q[1])*n[1]+(p[2]-q[2])*n[2]
            if x<0 and -x>.8*e and (not need or -x<least*s.sc or s.inside(tr,p,need)): d[i]=-x;f[i]=ix[k]
        return d,f
    VOTE=[(1,0,.05),(-1,.03,0),(0,1,.04),(.03,-1,0),(.7,.7,.02),(-.7,.7,0),(.7,-.7,0),(-.7,-.7,.03),(.05,.02,1)]
    def inside(s,tr,p,need=8):
        """is a point really in the trunk? Looks in nine directions; the trunk has holes where arms and legs begin"""
        no=0
        for d in s.VOTE:
            q,n,k,e=tr.ray_cast(p,d,2.*s.sc)
            if q is None or n[0]*d[0]+n[1]*d[1]+n[2]*d[2]<0: no+=1
            if no>9-need: return False
        return True
    def covers(s):
        """points that lie under another layer in the picture, with the layer that covers them"""
        # away from the middle of the limb or the trunk: the inner side of cloth is not covered by anything that matters
        lim={};L=[l for l in s.b.sk.L if l.type in('spine','neck','head','arm','leg','digit')];w=np.stack([s.b.raw[:,[q.id for q in l.bones]].sum(1) for l in L],1);wh=w.argmax(1);ax=np.zeros_like(s.V)
        for j,l in enumerate(L):
            k=wh==j
            if not k.any(): continue
            P=s.V[k];d,u=l.dist(P);ax[k]=np.stack([np.interp(u,l.arc,l.C[:,q]) for q in range(3)],1)
            if l.type in('spine',): ax[k,2]=P[:,2]
        k=s.cloth>.3;ax[k]=np.stack([np.zeros(k.sum()),np.full(k.sum(),np.median(s.V[k,1]) if k.any() else 0),s.V[k,2]],1)
        dr=s.V-ax;dr/=np.linalg.norm(dr,axis=1,keepdims=True)+1e-9;outw=np.einsum('ij,ij->i',dr,s.vn)>.15;big=np.array([np.ptp(p['v'],axis=0).max() for p in s.b.P])
        g=s.pick(np.where(outw)[0],9000);tr=s.tree(s.V,np.arange(len(s.F)));o=[];lg=np.max([w for w,_,_ in s.leg.values()],0) if s.leg else np.zeros(len(s.V));lf=np.array([lg[p].mean() for p in [np.where(s.pid==k)[0] for k in range(len(s.name))]])
        for i in g:
            p=s.V[i];n=s.vn[i];x=p+n*1e-4*s.sc;left=.06*s.sc
            for _ in range(5):
                q,m,k,e=tr.ray_cast(x,n,left)
                if q is None: break
                if s.fp[k]!=s.pid[i] and m.dot(n)>.35 and not(s.cloth[i]>.3 and lf[s.fp[k]]>.4): o.append((i,k,s.fp[k]));break
                x=np.array(q)+n*1e-4*s.sc;left-=e+1e-4*s.sc
                if left<=0: break
        s.cov=np.array(o,int).reshape(-1,3);s.cset={}
        ng=np.einsum('ij,ij->i',s.n0,s.c0) # only the outer side of the layer
        for c in np.unique(s.cov[:,2]):
            f=np.where(s.fp==c)[0];tr=s.tree(s.V,f);a=s.cov[s.cov[:,2]==c]
            if len(f)<40 or big[c]<.12*s.sc: continue
            hit=np.unique(a[:,1]);ok=np.zeros(len(s.F),bool);ok[hit]=True
            # spread to neighbours that look the same way
            vf=np.zeros(len(s.V),bool);vf[s.F[hit].ravel()]=True
            nv=np.zeros((len(s.V),3));np.add.at(nv,s.F[hit].ravel(),np.repeat(s.n0[hit],3,0))
            for _ in range(6): add=f[vf[s.F[f]].any(1)&(np.einsum('ij,ij->i',s.n0[f],nv[s.F[f]].sum(1))>0)];ok[add]=True;vf[s.F[add].ravel()]=True;np.add.at(nv,s.F[add].ravel(),np.repeat(s.n0[add],3,0)*.2)
            s.cset[c]=(a[:,0],np.where(ok)[0])
        s.rcov={c:s.above(s.tree(s.V,f),s.V[p]) for c,(p,f) in s.cset.items()}
    def above(s,tr,P,far=.09):
        """how far points stand out over a surface: minus = still covered"""
        o=np.full(len(P),-9.)
        for i,p in enumerate(P):
            q,n,k,e=tr.find_nearest(p,far*s.sc)
            if q is None: continue
            x=(p[0]-q[0])*n[0]+(p[1]-q[1])*n[1]+(p[2]-q[2])*n[2]
            if abs(x)>.85*e: o[i]=x
        return o
    def point_normals(s,V):
        n,_=s.normals(V);o=np.zeros_like(V)
        for i in range(3): np.add.at(o,s.F[:,i],n)
        return o/np.maximum(np.linalg.norm(o,axis=1,keepdims=True),1e-9)
    def open(s,tr,p,n):
        t=np.cross(n,[0,0,1.]);t/=np.linalg.norm(t)+1e-9
        for d in(n,n+.6*t,n-.6*t):
            if tr.ray_cast(p+n*.002*s.sc,d,.6*s.sc)[0] is None: return True
        return False
    def parts(s):
        """loose parts of the mesh and what they sit on"""
        s.isl=[];sc=s.sc;tall=s.tree(s.V,np.arange(len(s.F)));at=0
        for k,p in enumerate(s.b.P):
            n=len(p['v']);o=at;at+=n
            I=Bo.islands(n,p['f'])
            if len(I)>60: continue
            for g in I:
                g=g+o;size=float(np.ptp(s.V[g],axis=0).max())
                if len(g)<6 or size>.6*s.tall: continue
                f=np.where(s.fp!=k)[0] if False else None;s.isl.append([k,g,size])
        # nearest place on another piece
        P_=s.V;out=[]
        trees={}
        for k,g,size in s.isl:
            if k not in trees: f=np.where(s.fp!=k)[0];trees[k]=(s.tree(P_,f),f)
            tr,f=trees[k];q=s.pick(g,40);r=[]
            for i in q:
                x,n,j,e=tr.find_nearest(P_[i],.02*sc)
                if x is None: continue
                tri=s.F[f[j]];a,b,c=P_[tri];M=np.stack([a,b,c],1);w=np.linalg.lstsq(np.r_[M,[[1,1,1]]],np.r_[np.array(x),1],rcond=None)[0];r.append((e,i,*tri,*w))
            if len(r)>=3: r=sorted(r)[:12];r=np.array(r);out.append((k,g,size,r[:,1:5].astype(int),r[:,5:],r[:,0]))
        s.sits=out
    def joints(s):
        """edges of the skin near a joint, to see folds and tears"""
        E=np.sort(np.concatenate([s.F[:,[0,1]],s.F[:,[1,2]],s.F[:,[2,0]]]),1);E=np.unique(E,axis=0);L=np.linalg.norm(s.V[E[:,0]]-s.V[E[:,1]],axis=1);g=L>.004*s.sc;s.E,s.EL=E[g],L[g]
    def feet(s):
        s.foot={};s.g0=float(s.V[:,2].min())
        for k,(w,lo,l) in s.leg.items():
            if len(l.bones)<3: continue
            sk=s.b.sk;ids=[q.id for q in sk.B if (q.limb is l and q.i>=2) or (q.limb is not l and q.parent is not None and q.parent.limb is l)];w=s.b.raw[:,ids].sum(1);z=s.V[w>.8][:,2]
            if len(z)<8: continue
            z0=z.min();g=np.where((w>.8)&(s.V[:,2]<z0+.02*s.sc))[0];s.foot[k]=(s.pick(g,300),z0)
    # ---- one move
    def look(s,name,Ro,po,i,dense=16):
        b,sc,O=s.b,s.sc,[];N=len(Ro);v=float(i.get('speed',0) or 0);loop=i['loop'];sec=lambda k:k/60;add=lambda *a:O.append(Fault(a[0],name,*a[1:]));st={};K=sorted({min(N-1,int(round(j*N/dense if loop else j*(N-1)/(dense-1)))) for j in range(dense)});kv=(b.V,b.k,b.w)
        def some(g):
            b.V,b.k,b.w=kv[0][g],kv[1][g],kv[2][g];r=np.array([b.skin(Ro[k],po[k]) for k in range(N)]);b.V,b.k,b.w=kv;return r
        gait=v>0;fly=name.startswith(('run','jump')) # moves that may leave the floor
        # feet
        low={};n_=lambda a:np.roll(a,-1,0) if loop else np.r_[a[1:],a[-1:]]
        for k,(g,z0) in s.foot.items():
            P=some(g);lo=P[...,2].min(1)-z0;low[k]=lo;d=(n_(P)-P)[...,:2]*60;d[...,1]-=v;t=(P[...,2]-z0<.004*sc)&(n_(P)[...,2]-z0<.004*sc);on=t.sum(1)>2;sp=np.array([np.linalg.norm(np.median(d[f][t[f]],0)) if on[f] else 0. for f in range(N)]);st['slide '+k]=float(sp[on].mean()) if on.any() else 0.
            # how far it slips while it stands: the longest run of frames
            run=0.;w0=(0.,0);f=0;q=list(range(N))
            if loop and (~on).any(): a=int(np.where(~on)[0][0]);q=[(a+j)%N for j in range(N)]
            vec=np.zeros(2)
            for f in q:
                if on[f]: vec=vec+np.median(d[f][t[f]],0)/60;w0=max(w0,(float(np.linalg.norm(vec)),f))
                else: vec=np.zeros(2)
            st['slip '+k]=w0[0]/s.tall
            if w0[0]>.012*s.tall: add('slide',sec(w0[1]),w0[0]/(.012*s.tall),f'{k} foot slides {100*w0[0]/s.tall:.1f}% of the body height while it stands','stride -' if gait else 'stance -',k+' foot')
            f=int(lo.argmin())
            if lo[f]<-.006*sc: add('sink',sec(f),-lo[f]/(.006*sc),f'{k} foot is {100*-lo[f]/s.tall:.1f}% of the body height under the floor','step_height +',k+' foot')
        if low:
            m=np.min(list(low.values()),0);f=int(m.argmax())
            if not fly and m[f]>.016*sc: add('float',sec(f),m[f]/(.016*sc),f'both feet hang {100*m[f]/s.tall:.1f}% of the body height above the floor','bounce -','feet')
            if fly and m.min()>.02*sc: add('float',0,2,'the feet never reach the floor','crouch +','feet')
        # parts of the body in each other, cloth, loose pieces
        worst={}
        def keep(key,size,k,text,knob,where,p=None):
            if size>worst.get(key,(0,))[0]: worst[key]=(size,k,text,knob,where,p)
        for k in K:
            gaps={};V=b.skin(Ro[k],po[k]);tr=s.tree(V,s.body);tc=s.tree(V,s.core);seen=None
            for side,g in s.P_arm.items():
                d,f=s.depth(tr,V[g],s.body,need=7);x=d-np.maximum(s.R_arm[side],0);h=x>.010*sc
                if h.mean()>.012: q=float(np.quantile(x[h],.9));p=base(s.name[np.bincount(s.fp[f[h]]).argmax()]);hand=np.mean([s.name[s.pid[j]] for j in g[h]]==0) if False else base(s.name[np.bincount(s.pid[g[h]]).argmax()]);keep(('arm',side),q/(.010*sc)*(.6+min(1.,h.mean()*6)*.4),k,f'{side} {hand} is {100*q/s.tall:.1f}% of the body height inside the {p}','arms_out +',f'{side} {hand}',V[g[h]].mean(0))
            for side,g in s.P_low.items():
                o=[q for q in s.P_low if q!=side]
                if o: d,f=s.depth(s.tree(V,s.F_leg[o[0]]),V[g],s.F_leg[o[0]],need=7);x=d-s.R_low[side];h=x>.010*sc
                if o and h.mean()>.012: q=float(np.quantile(x[h],.9));keep(('legs',),q/(.010*sc),k,f'the {side} leg goes {100*q/s.tall:.1f}% of the body height into the other leg','stance +',f'{side} {base(s.name[np.bincount(s.pid[g[h]]).argmax()])}',V[g[h]].mean(0))
                d,f=s.depth(tc,V[g],s.core,need=8);x=d-s.R_lift[side];h=x>.030*sc # a foot may touch the belly
                if h.mean()>.08: q=float(np.quantile(x[h],.9));keep(('lift',side),q/(.030*sc),k,f'the {side} {base(s.name[np.bincount(s.pid[g[h]]).argmax()])} goes {100*q/s.tall:.1f}% of the body height up into the {base(s.name[np.bincount(s.fp[f[h]]).argmax()])}','step_height -',f'{side} leg',V[g[h]].mean(0))
            pl=.011*sc if not b.m.stiff else .030*sc # blocks may cut into each other a little
            for c,(p,f) in s.cset.items():
                # layers of one boot or one sleeve may shift a little
                foot=FOOT.match(base(s.name[c])) and FOOT.match(base(s.name[s.pid[p[0]]]));cu=CUFF.match(base(s.name[c])) and CUFF.match(base(s.name[s.pid[p[0]]]));pl_=pl*(2.8 if foot else 2.4 if cu else 1);x=s.above(s.tree(V,f),V[p]);r=np.maximum(s.rcov[c],0);h=(x-r>pl_)&(s.rcov[c]<.002*sc)
                if h.sum()>=max(4,.02*len(p)): # only what one can see from outside counts
                    if seen is None: seen=s.tree(V,np.arange(len(s.F)));vn=s.point_normals(V)
                    for j in np.where(h)[0]: h[j]=s.open(seen,V[p[j]],vn[p[j]])
                if h.sum()>=max(4,.02*len(p)):
                    q=float(np.quantile((x-r)[h],.85));u=base(s.name[np.bincount(s.pid[p[h]]).argmax()]);w=V[p[h]].mean(0);leg=max(s.leg[l][0][p[h]].mean() for l in s.leg) if s.leg else 0;arm=max([s.arm[l][0][p[h]].mean() for l in s.arm] or [0])
                    keep(('poke',u,base(s.name[c])),q/pl_*min(1.5,.4+h.sum()/20),k,f'{u} comes {100*q/s.tall:.1f}% of the body height through the {base(s.name[c])}','stride -' if leg>.4 and gait else 'size -' if not gait else 'arm_swing -',f'{u}, {s.place(w,V)}',V[p[h]][(x-r)[h].argmax()])
            for kk,g,size,ix,w,e in s.sits:
                a=V[ix[:,0]];q=V[ix[:,1]]*w[:,:1]+V[ix[:,2]]*w[:,1:2]+V[ix[:,3]]*w[:,2:];gap=np.linalg.norm(a-q,axis=1)-e;x=float(np.median(gap));shown=x
                if s.kind[kk]=='rigid' and size<.25*s.sc or b.bones.total and s.b.m.stiff:
                    al=.010*sc if not s.b.m.stiff else .030*sc;lim=(.030 if not CUFF.match(base(s.name[kk])) else .07)*sc if not s.b.m.stiff else 9.*sc
                    if al<x<=lim: # still there, but is there air under it?
                        if kk not in gaps: gaps[kk]=s.tree(V,np.where(s.fp!=kk)[0])
                        air=min((q_[3] if q_[0] is not None else 9.) for q_ in(gaps[kk].find_nearest(V[j],.1*sc) for j in s.pick(g,30)));air=min(air,.1*sc);shown=air;x=lim*air/al if air>al else 0
                    if x>lim: keep(('loose',base(s.name[kk])),x/lim,k,f'{base(s.name[kk])} leaves its place by {100*shown/s.tall:.1f}% of the body height','fix',f'{base(s.name[kk])}, {s.place(a.mean(0),V)}',a.mean(0))
                if size<.14*s.sc and s.kind[kk]=='rigid':
                    z=np.ptp(V[g],axis=0);r=np.linalg.norm(V[g]-V[g].mean(0),axis=1).max()/max(1e-9,np.linalg.norm(s.V[g]-s.V[g].mean(0),axis=1).max())
                    if r>1.3: keep(('bent',base(s.name[kk])),(r-1)/.3,k,f'{base(s.name[kk])} is pulled to {r:.1f} times its size','fix',f'{base(s.name[kk])}, {s.place(V[g].mean(0),V)}',V[g].mean(0))
            L=np.linalg.norm(V[s.E[:,0]]-V[s.E[:,1]],axis=1);r=L/s.EL;h=(r>3.)&(L>.03*sc)
            if h.sum()>=6:
                if seen is None: seen=s.tree(V,np.arange(len(s.F)));vn=s.point_normals(V)
                for j in np.where(h)[0][:300]: q=s.E[j,0];h[j]=s.open(seen,V[q],vn[q])
            if h.sum()>=10:
                e=s.E[h];nm=np.bincount(s.pid[e[:,0]]).argmax();c=V[e[:,0]][s.pid[e[:,0]]==nm].mean(0);keep(('tear',base(s.name[nm])),min(4,h.sum()/10),k,f'{base(s.name[nm])} is torn long: {int(h.sum())} edges more than 3 times their length','size -' if not gait else 'arm_swing -',f'{base(s.name[nm])}, {s.place(c,V)}',c)
        for key,(size,k,text,knob,where,p) in worst.items(): add(key[0],sec(k),size,text,knob,where,p)
        # jumps between two frames, also from the last to the first
        P=some(s.probe);e=lambda j:np.roll(P,j,0);q=np.linalg.norm(-e(2)+4*e(1)-6*P+4*e(-1)-e(-2),axis=2)/6 if N>6 else np.zeros((N,1))
        if not loop: q[:2]=0;q[-2:]=0
        j=np.quantile(q,.97,axis=1);f=int(j.argmax());st['jump']=float(j.max()/s.tall)
        jl=.006*sc*(2.5 if name.startswith('jump') else 1)
        if j[f]>jl: w=P[f][q[f]>=j[f]].mean(0);add('jump',sec(f),j[f]/jl,f'{"the end does not meet the beginning" if loop and f in(0,1,N-1,N-2) else "a jerk"}: a jump of {100*j[f]*1.5/s.tall:.1f}% of the body height between two frames','fix',s.place(w,P[f]),w)
        s.shape(name,Ro,po,i,add,st,low);return O,st
    def place(s,p,V):
        lo,hi=V[:,2].min(),V[:,2].max();z=(p[2]-lo)/max(1e-9,hi-lo);w=.12*np.ptp(V[:,0]);h='at the feet' if z<.1 else 'at the lower legs' if z<.28 else 'at the upper legs' if z<.42 else 'at the hips' if z<.52 else 'at the belly' if z<.62 else 'at the chest' if z<.78 else 'at the head';return h+(', left side' if p[0]>w else ', right side' if p[0]<-w else ', middle')+(', front' if p[1]<np.median(V[:,1])-.03*s.sc else ', back' if p[1]>np.median(V[:,1])+.03*s.sc else '')
    def shape(s,name,Ro,po,i,add,st,low):
        """how it moves: ankles, hips, arms, head, direction"""
        b=s.b;sk=b.sk;gait=float(i.get('speed',0) or 0)>0;N=len(Ro);sec=lambda k:k/60;R_,p=Ro[:,:sk.n],po[:,:sk.n];deg=np.degrees;legs=sk.rig.legs;run=name.startswith('run')
        fw=lambda Q:Q@np.array([0,-1.,0]);yaw=lambda Q:deg(np.arctan2(fw(Q)[:,0],-fw(Q)[:,1]));pit=lambda Q:deg(np.arcsin(np.clip(-fw(Q)[:,2],-1,1)));rol=lambda Q:deg(np.arcsin(np.clip((Q@np.array([1.,0,0]))[:,2],-1,1)));sp=next(l for l in sk.L if l.type=='spine');hip,chest=R_[:,sp.bones[0].id],R_[:,sp.bones[-1].id];hd=next((l for l in sk.L if l.type=='head'),None);rg=lambda a:float(np.ptp(a))
        st['hips turn'],st['hips tilt'],st['chest turn'],st['chest tilt']=rg(yaw(hip)),rg(rol(hip)),rg(yaw(chest)),rg(rol(chest))
        if hd is not None: q=R_[:,hd.bones[0].id];st['head nod'],st['head tilt'],st['head turn']=rg(pit(q)),rg(rol(q)),rg(yaw(q))
        z=p[:,sp.bones[0].id,2];st['bob']=rg(z)/s.tall;up=chest@np.array([0,0,1.]);st['lean']=float(deg(np.arctan2(-up[:,1],up[:,2])).mean()) # forward is plus
        for q in b.m.arms: # the upper arm against the chest
            a=q.bones[0].id;v=np.einsum('nji,nj->ni',chest,p[:,q.bones[1].id]-p[:,a]) if len(q.bones)>1 else None
            if v is not None: st['upper arm']=max(st.get('upper arm',0),float(deg(np.arccos(np.clip((v/np.linalg.norm(v,axis=1,keepdims=True)@(v/np.linalg.norm(v,axis=1,keepdims=True)).T).min(),-1,1)))))
            h=p[:,q.bones[-1].id,2]-p[:,a,2];st['hand up']=max(st.get('hand up',-9),float(h.max()/max(1e-6,np.linalg.norm(q.P[-1,:3]-q.P[0,:3]))))
        if not gait: return
        lm=23 if run or name.split(':')[-1] in('old','sneak','zombie') or i.get('style') in('old','sneak','zombie') else 14
        if st['lean']>lm: add('lean',0,2+(st['lean']-lm)/3,f'the body leans too far forward: {st["lean"]:.0f} degrees','lean -','body')
        if st['lean']<-7: add('lean',0,2+(-7-st['lean'])/3,f'the body leans backward: {-st["lean"]:.0f} degrees','lean +','body')
        am=78 if run else 56
        if st.get('upper arm',0)>am: add('wild',0,2+(st['upper arm']-am)/12,f'the arms swing too wildly: {st["upper arm"]:.0f} degrees','arm_swing -','arms')
        an=[];kn=[]
        for l in legs:
            if len(l.bones)<4: continue
            a,b_,c=(l.bones[j] for j in(0,1,2));u=p[:,b_.id]-p[:,a.id];v=p[:,c.id]-p[:,b_.id];f=np.einsum('nij,j->ni',R_[:,c.id],c.b-c.a);ang=lambda x:np.arctan2(x[:,1],-x[:,2]);an.append(rg(np.unwrap(ang(f)-ang(v)))*57.3);kn.append(rg(np.unwrap(ang(v)-ang(u)))*57.3)
            back=(ang(v)-ang(u)+np.pi)%(2*np.pi)-np.pi # the knee must not bend the wrong way
            r0=(np.arctan2((c.a-b_.a)[1],-(c.a-b_.a)[2])-np.arctan2((b_.a-a.a)[1],-(b_.a-a.a)[2]))
            if (back-min(r0,0)).min()<-.12: k=int(back.argmin());add('knee',sec(k),-(back-min(r0,0)).min()/.12,f'{"left" if l.side>0 else "right"} knee bends the wrong way','stride -','knee')
        if an:
            st['ankle'],st['knee']=min(an),min(kn);lim=16 if not run else 18
            if st['ankle']<lim: add('stiff',0,1+(lim-st['ankle'])/8,f'the ankles are stiff: they turn only {st["ankle"]:.0f} degrees','step_height +','ankles')
            if st['knee']<18: add('stiff',0,1+(18-st['knee'])/8,f'the knees are stiff: they bend only {st["knee"]:.0f} degrees','step_height +','knees')
        if max(st['hips turn'],st['hips tilt'],st['chest turn'],st['chest tilt'])<4.5: add('stiff',0,1.5,'hips and chest hardly move','sway +','hips and chest')
        if hd is not None and (st['head nod']>14 or st['head tilt']>16): add('head',0,max(st['head nod']/14,st['head tilt']/16),f'the head wobbles: nods {st["head nod"]:.0f} degrees, tilts {st["head tilt"]:.0f}','sway -' if st['head tilt']>16 else 'bounce -','head')
        # arms swing against the legs
        hy=lambda l:p[:,l.bones[-1].id,1]-p[:,sp.bones[-1].id,1];fy={l.side:p[:,l.bones[2].id,1] for l in legs if len(l.bones)>2}
        for q in b.m.arms:
            if q.side in fy:
                a=hy(q);f=fy[q.side];st['arm swing']=min(st.get('arm swing',9),rg(a)/s.tall)
                if rg(a)>.03*s.tall and np.corrcoef(a,f)[0,1]>.3: add('phase',0,2,f'{"left" if q.side>0 else "right"} arm swings together with the leg of the same side','fix','arms')
        # a foot on the floor goes back, one in the air goes forward: otherwise it seems to walk backwards
        for k,lo in low.items():
            l=s.leg[k][2];y=p[:,l.bones[2].id,1];d=np.roll(y,-1)-y;on=lo<.006*s.sc
            if on.any() and (~on).any() and not (d[on].mean()>0>d[~on].mean()): add('backwards',0,5,f'the {k} foot moves the wrong way: it seems to walk backwards','fix',k+' foot')
        L=np.mean([np.linalg.norm(np.diff(l.P[:3,:3],axis=0),axis=1).sum() for l in legs]);v=float(i['speed']);T=N/60;st['stride']=v*T/L;st['pace']=v*v/(9.81*L)
        if st['stride']<.45 and not run: add('short',0,.45/max(.1,st['stride']),f'it walks almost on the spot: one stride is {st["stride"]:.2f} leg lengths','stride +','legs')
        if not run and st['pace']>.60: add('fast',0,st['pace']/.60,'it walks faster than a body of this size can walk','speed -','legs')
def closeups(b,D,F,clips,tex,out,most=12):
    """the worst faults from near, each from its own side"""
    S=Strip(b,tex);sc=b.m.sc;R=[];T=[];C={c[0]:c for c in clips};n=0
    for f in F:
        if f.p is None or n>=most: continue
        nm,Ro,po,i=C[f.move];k=min(len(Ro)-1,int(round(f.t*60)));v=b.skin(Ro[k],po[k]);S.S.put(v);p=np.asarray(f.p,float);c=(np.quantile(v,.05,0)+np.quantile(v,.95,0))/2;az=math.degrees(math.atan2(p[0]-c[0],-(p[1]-c[1])));S.o.location.y=0;r=[]
        for q in(0,1): r.append(S.S.shot(f'{D}/shots/c-{n}-{q}.png',az+(-22 if q else 22),p,.55*sc,340,8,1.))
        a=f'{f.move} {f.t:.2f} s: {f.kind} {f.where}'[:60];R.append(r);T.append([f'{n+1}. {a[:44]}',a[44:]]);n+=1
    if not R: return None
    R2=[];T2=[]
    for j in range(0,len(R),3): R2.append(sum(R[j:j+3],[]));T2.append(sum(T[j:j+3],[]))
    Lk.sheet(R2,out,T2);return out
def report(M,moves,say=None):
    """[(name,Ro,po,info)] -> faults and numbers"""
    F=[];S={}
    for nm,Ro,po,i in moves: f,st=M.look(nm,Ro,po,i);F+=f;S[nm]=st
    return F,S
def score(F): return float(sum(min(f.size,6) for f in F if f.size>=1))
def lines(F,least=1.):
    o=[]
    for f in sorted(F,key=lambda f:-f.size):
        if f.size>=least: o.append(f'{f.move} {f.t:.2f} s: {f.text} ({f.where}). '+(f'Try: {f.knob}' if f.knob and f.knob!='fix' else 'No setting for this: it is the figure or the kit'))
    return o

# ---- the review: rounds, comparison, tested advice
STEP=dict(stride=.15,step_height=.3,arm_swing=.3,arms_out=8,elbows=15,stance=.15,lean=5,bounce=.3,sway=.4,weight=.25,speed=.1,crouch=.04,size=.2)
EYES=[('Does a hand, a claw or an arm go into the body or the clothes?','arms_out: 8 more'),('Do the steps look too long or too short for these legs?','stride: 0.15 less or more'),('Does a foot vanish in the body or in the clothes when it comes up?','step_height: 0.3 less'),('Do the arms swing too wildly, or hang still?','arm_swing: 0.3 less or more'),('Does the figure seem to fall over forward or backward?','lean: 5 less or more'),('Should this body look heavier (slow, sinks into the knees) or lighter?','weight: 0.25 more or less'),('Do body and head sway too much, or is the body stiff like a board?','sway: 0.4 less or more'),('Is a piece torn off, left behind or floating in the air?','no setting helps: write it into your report')]
def merged(F):
    """one line for the same fault in several moves"""
    G={}
    for f in F:
        if f.size>=1: G.setdefault((f.kind,f.where.split(',')[0].replace('left ','').replace('right ',''),f.knob),[]).append(f)
    o=[]
    for L in G.values(): L=sorted(L,key=lambda f:-f.size);m=[q for q in dict.fromkeys(f.move for f in L) if q!=L[0].move];o.append((L[0],m))
    return sorted(o,key=lambda x:-x[0].size)
def review(b,D,names,tex,tunef,Wk,say,again=False,look=True,yes=False):
    """one round. tunef: where moves.json lies"""
    part=names!=getattr(b,'every',names);out=D+'/review';os.makedirs(out,exist_ok=True);sf=out+'/state.json';M=Measure(b);T=b.m.tune;key=b.key(D+'/light.npz')
    st=json.load(open(sf)) if os.path.exists(sf) and not again else None
    if st and st.get('key')!=key: say('The figure or its bones have changed: the review starts again at round 1.');st=None
    st=st or dict(key=key,round=0,best={});eff=lambda q:Wk.settings(T,q);plain={k:v[0] for k,v in Wk.KNOBS.items()};short=lambda K:{k:round(v,3) for k,v in K.items() if abs(v-plain[k])>1e-6};names=list(dict.fromkeys(names))
    if yes:
        T={q:dict(v) for q,v in T.items()}
        for q,v in st.get('advice',{}).items(): T.setdefault(q,{}).update(v);say(f'  taken over: {q} {json.dumps(v)}')
        b.m.tune=T
    mf=out+'/memo.pkl';H=lambda x:hashlib.md5(x).hexdigest();code=H(b''.join(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),f),'rb').read() for f in('review.py','bones.py','moves.py','moves_walk.py','moves_act.py'))+(str(key)+json.dumps(b.js.get('rig',{}),sort_keys=True)).encode())
    try: memo=pickle.load(open(mf,'rb'));memo=memo if memo['code']==code else dict(code=code)
    except Exception: memo=dict(code=code)
    def one(q): # what was measured with the same settings is not measured again
        k=json.dumps([q,Wk.settings(b.m.tune,q)],sort_keys=True)
        if k not in memo: Ro,po,i=b.m.clip(q);F,S=M.look(q,Ro,po,i);memo[k]=(F,S);pickle.dump(memo,open(mf,'wb'))
        F,S=memo[k];return F,S,score(F)
    now={};best=st['best'];changed=[q for q in names if q not in best or best[q]['settings']!=short(eff(q))]
    if st['round'] and not changed: say(f'Nothing has changed in moves.json since round {st["round"]}. Change a setting first, or you are finished.')
    elif st['round']>=3: say('Three rounds are done: this change is not used any more. The best version stays.')
    if st['round']>=3: changed=[]
    if changed: st['round']+=1
    say(f'ROUND {st["round"]} of 3');allF=[]
    for q in names:
        F,S,x=one(q);allF+=F;now[q]=x
        if q not in best: best[q]=dict(settings=short(eff(q)),score=x);continue
        if q in changed:
            o=best[q]
            if x<=o['score']*1.03+.5: say(f'  {q}: faults {o["score"]:.1f} -> {x:.1f}, '+('better' if x<o['score']-.05 else 'about the same')+'. The new settings stay.');best[q]=dict(settings=short(eff(q)),score=x)
            else:
                say(f'  {q}: faults {o["score"]:.1f} -> {x:.1f}, that is worse. The old settings come back: {json.dumps(o["settings"])}');allF=[f for f in allF if f.move!=q];b.m.tune={**T,q:{**plain,**o['settings']}};F,S,x=one(q);allF+=F;now[q]=x;b.m.tune=T
    new={q:v for q,v in T.items() if q not in best and v} # what is written for "all" or for other moves stays
    for q,v in best.items():
        up={**new.get('all',{}),**(best.get(q.split(':')[0],{}).get('settings',{}) if ':' in q else {})};e={**{k:plain[k] for k in up},**v['settings']}
        if e: new[q]=e
    T=new;b.m.tune=T;json.dump(new,open(tunef,'w'),indent=1);json.dump(st,open(sf,'w'),indent=1)
    G=merged(allF);can=[g for g in G if g[0].knob and g[0].knob!='fix'];no=[g for g in G if g not in can];tot=sum(now.values());say(f'All faults together: {tot:.1f} ('+', '.join(f'{q} {x:.1f}' for q,x in now.items())+')')
    advice={}
    if st['round']<3:
        for q in names: # try the advice before giving it
            if now[q]<2.5: continue
            K=[]
            for f in sorted([f for f in allF if f.move==q and f.size>=1],key=lambda f:-f.size):
                if f.knob and f.knob!='fix' and f.knob not in K: K.append(f.knob)
            own={f.knob for f in allF if f.move==q and f.kind in('lean','wild')};z=Wk.settings(T,q);cur=now[q];got={}
            for kn in K[:3]: # one setting after the other, up to two steps each
                k,sg=kn.split();lo,hi=Wk.KNOBS[k][1:3]
                for _ in range(2):
                    v=round(float(np.clip(z[k]+STEP[k]*(1 if sg=='+' else -1),lo,hi)),3)
                    if abs(v-z[k])<1e-6: break
                    b.m.tune={**T,q:{**z,k:v}};x=one(q)[2]
                    least=cur-.5 if kn in own else .75*cur-1 if k in('size','arm_swing','stride') else .93*cur-.3 # a smaller movement always has fewer faults: only when it helps a lot
                    if x>=least: break
                    z[k]=v;cur=x;got[k]=v
            if got: advice[q]=(cur,got)
            b.m.tune=T
    st['advice']={q:g for q,(x,g) in advice.items()};json.dump(st,open(sf,'w'),indent=1)
    say('');say('MEASURED (nothing to do here: the kit tries the settings for these by itself, what helps stands under TRIED OUT):' if can else 'MEASURED: nothing that a setting could help.')
    for f,m in can[:8]: say(f'  {f.move} {f.t:.2f} s: {f.text} ({f.where})'+(f'. Also in: {", ".join(m)}' if m else ''))
    if len(can)>8: say(f'  and {len(can)-8} smaller ones')
    if advice:
        say('');say('TRIED OUT, this makes it better:')
        for q,(x,g) in advice.items(): say(f'  "{q}": {json.dumps(g)}      faults {now[q]:.1f} -> {x:.1f}')
        say(f'  To take all of these over and run the next round: ./move review {b.n}{" "+",".join(names) if part else ""} yes')
    elif st['round']<3: say('TRIED OUT: no setting makes the numbers better.')
    if no:
        say('');say('NOT for you to fix (the figure or the kit). Copy these lines into your report:')
        for f,m in no[:6]: say(f'  {f.move} {f.t:.2f} s: {f.text} ({f.where})'+(f'. Also in: {", ".join(m)}' if m else ''))
    if look:
        P=strips(b,D,names,tex,out);say('');say(f'NOW LOOK at these {len(P)} pictures, one after the other. They lie in the folder {out}/');say('  '+'  '.join(os.path.basename(p) for p in P));say('Answer for every picture, yes or no:')
        for j,(q,a) in enumerate(EYES): say(f'  {j+1}. {q}   If yes: {a}')
    say('');say(f'Settings: {tunef}')
    if st['round']>=3: say('This was round 3, the last one: change nothing more. What you still see goes into your report. The best version is kept. Next: ./move finish '+b.n)
    else: say(f'Changed something? Then run the same command again (round {st["round"]+1}). Nothing to change? Then: ./move finish {b.n}')
