# garments cut out of fitted surfaces along outlines measured on the outfit painting; colour, folds and trims read from it
import bpy,numpy as np,math,ref,os,importlib
from mathutils import Vector
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree
from skin2 import fblur,sample,save,smooth,noise
from bodyfit import wsum,ARM,HAND
from base import mesh
def pip(P,x,y):
    P=np.asarray(P,float);c=np.zeros(len(x),bool);j=len(P)-1
    for i in range(len(P)):
        a,b=P[i],P[j];k=((a[1]>y)!=(b[1]>y))&(x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1]+1e-12)+a[0]);c^=k;j=i
    return c
def near(P,q):
    """closest points on a closed outline"""
    P=np.asarray(P,float);best=np.full(len(q),9e9);out=q.copy()
    for a,b in zip(P,np.roll(P,-1,0)):
        u=b-a;t=np.clip(((q-a)@u)/(u@u+1e-9),0,1);r=a+t[:,None]*u;d=np.linalg.norm(q-r,axis=1);k=d<best;best[k]=d[k];out[k]=r[k]
    return out,best
class Dress:
    def __init__(s,G):
        s.G=G;h=s.h=G['h'];s.reg='torso';s.I=G['I'];s.o=G['o'];s.f=G['f'];s.H=s.I['H'];s.parts=[];s.MOVE=G['MOVE'];s.register()
        # dense copy of the fitted body
        q=mesh('tmp',s.o,G['vt'],s.f,['body'],1);dg=bpy.context.evaluated_depsgraph_get();m=q.evaluated_get(dg).to_mesh();n=len(m.vertices);V=np.empty(n*3);m.vertices.foreach_get('co',V);s.V=V.reshape(-1,3);N=np.empty(n*3);m.vertices.foreach_get('normal',N);s.N=N.reshape(-1,3);s.F=[tuple(p.vertices) for p in m.polygons];bpy.data.objects.remove(q)
        w=[wsum(len(s.o),ARM),wsum(len(s.o),HAND)];bv=sorted({i for g,a,_ in s.f if g=='body' for i in a});kd=KDTree(len(bv));[kd.insert(Vector(s.o[i]),i) for i in bv];kd.balance();ix=np.array([kd.find(Vector(v))[1] for v in s.V]);s.arm=w[0][ix];s.hand=w[1][ix];s.tree=BVHTree.FromPolygons([tuple(x) for x in s.V],s.F)
        E=set()
        for a in s.F:
            for i in range(len(a)): E.add((a[i],a[(i+1)%len(a)]));E.add((a[(i+1)%len(a)],a[i]))
        s.E=np.array(sorted(E))
        import people
        if h in people.P: s.settle()
        s.prep()
    def register(s):
        """lines the outfit sheet up with the fitted body, view by view"""
        h,I=s.h,s.I;im,s.other,s.pose=ref.outfit(h);M=ref.omask(h,im);s.flat=os.path.exists(f'{ref.ROOT}/refs/{h}/{h}-5x3.png');bs=sorted(ref.lm(h,5)['bodies'],key=lambda b:np.median([v[0] for v in b.values()]));cx=[np.median([v[0] for v in b.values()]) for b in bs];n=im.shape[1];col=ref.blur(M.sum(0)[None].astype(np.float32),2)[0];cut=[0]+[int(a+np.argmin(col[int(a):int(b)])) for a,b in zip(cx[:-1],cx[1:])]+[n];B=ref.body(h);s.view={}
        keys=['left_shoulder_1_joint','right_shoulder_1_joint','left_forearm_joint','right_forearm_joint','left_hand_joint','right_hand_joint','neck_1_joint','left_leg_joint','right_leg_joint']
        # front: pupils on the pupils; size from shoulders, elbows and wrists
        J=B['front_j'].item();K=bs[0];wx=[]
        for a,b in(('left_shoulder_1_joint','right_shoulder_1_joint'),('left_forearm_joint','right_forearm_joint'),('left_hand_joint','right_hand_joint')):
            if all(q in J and q in K for q in(a,b)): wx.append((K[a][0]-K[b][0])/(J[a][0]-J[b][0]))
        sc=float(np.clip(np.mean(wx),.93,1.07)) if wx else 1.;print('WIDTHS',h,np.round(wx,3));px=sc/I['s'];Z={}
        for i,v in enumerate(('front','side','back')): m=np.zeros(M.shape,bool);m[:,cut[i]:cut[i+1]]=ref.clean(M[:,cut[i]:cut[i+1]]);Z[v]=m
        f=[q for q in ref.lm(h,5)['faces'] if cut[0]<q['lpup'][0][0]<cut[1]][0];c=(f['lpup'][0][0]+f['rpup'][0][0])/2;g=(f['lpup'][0][1]+f['rpup'][0][1])/2+I['ez']*px
        ex=lambda m:np.where(m.any(0))[0][[0,-1]].mean()+.5;cb=ex(Z['back'])-(c-ex(Z['front']))*-1
        # side: nose tip on the nose tip
        o=s.o;ct=np.where((np.abs(o[:13380,0])<.004)&(o[:13380,2]<I['ez']-.012)&(o[:13380,2]>I['ez']-.055))[0];nt=o[ct[o[ct,1].argmin()]];sg=I['sgn'];y0=int(g-(nt[2]+.012)*px);y1=int(g-(nt[2]-.012)*px)+1;rw=[(np.where(Z['side'][y])[0][-1]+1 if sg<0 else np.where(Z['side'][y])[0][0]) for y in range(y0,y1)];q=int(np.argmax(rw) if sg<0 else np.argmin(rw));ys=float(np.mean(np.where(np.array(rw)==rw[q])[0])+y0)
        # heights joint by joint: the sheets are not drawn to one scale from head to foot
        p4=float(B['eye_y']);py=(f['lpup'][0][1]+f['rpup'][0][1])/2;kz=[I['ez']+.4,I['ez']];ky=[py-.4*px,py];mean=lambda D,q:np.mean([D[a+q][1] for a in('left_','right_') if a+q in D]);hz=lambda y:I['ez']-(y-p4)*I['s']
        for qn,w_ in(('shoulder_1_joint',1.),('upLeg_joint',.5),('leg_joint',.8),('foot_joint',1.)):
            try: y4,y5=mean(J,qn),mean(K,qn)
            except Exception: continue
            if np.isnan(y4) or np.isnan(y5): continue
            kz.append(hz(y4));ky.append(py+(y4-p4)*sc+w_*((y5-py)-(y4-p4)*sc))
        kz+=[0.,-.4];g0=ky[-1]+(kz[-3] if False else kz[len(ky)-1])*px;ky+=[g0,g0+.4*px];o_=np.argsort(kz);kz,ky=np.array(kz)[o_],np.array(ky)[o_]
        zz=np.linspace(kz[0],kz[-1],400);yy=np.interp(zz,kz,ky);kr=np.hanning(41);kr/=kr.sum();dl=yy-(g0-zz*px);dl=np.convolve(np.pad(dl,20,'edge'),kr,'valid');yy=g0-zz*px+dl;g=g0;off=ys-np.interp(nt[2],zz,yy)
        for v,c_,s_,g_,ax in(('front',c,1,g,0),('back',cb,-1,g,0),('side',rw[q]-sg*nt[1]*px,sg,ys+nt[2]*px,1)): s.view[v]=dict(m=Z[v],c=c_,sg=s_,g=g_,px=px,ax=ax,zz=zz,yy=yy+(off if v=='side' else 0));print('REG',h,v,'scale',round(sc,3),'centre',round(c_,1),'ground',round(g_,1))
        s.img=im
        if s.other is not None:
            x0=s.pose['x0'];R=np.zeros_like(im);R[:]=np.median(im[:30].reshape(-1,3),0);R[:,x0:x0+s.other.shape[1]]=s.other;m=np.zeros(M.shape,bool);m[:,x0:s.pose['x1']]=ref.clean(ref.mask(s.other));s.view['side']['m']=s.view['side']['m'];s.R=R;s.Rm=m
    def settle(s):
        """slides each view so that the bare body sits in the middle of the painted figure"""
        T=np.array([t for a in s.F for t in([a[0],a[1],a[2]],[a[0],a[2],a[3]] if len(a)>3 else [a[0],a[1],a[2]])]);nk=s.I['ez']-.24*s.H/1.7
        for v,lim in(('front',10),('back',40),('side',26)):
            w=s.view[v];q=s.to(v,s.V);M=ref.fillmesh(q,T,*w['m'].shape);yy=np.arange(1024);ok=(yy>float(s.Y(nk,v)))&(yy<float(s.Y(.10*s.H,v)));A,B=M[ok],w['m'][ok];best=max(range(-lim,lim+1),key=lambda d:(np.roll(A,d,1)&B).sum()-.5*(np.roll(A,d,1)&~B).sum()-.02*abs(d));w['c']+=best;s.view[v]['slid']=best;print('SETTLE',s.h,v,best)
    def to(s,v,p): w=s.view[v];p=np.asarray(p);return np.stack([w['c']+w['sg']*p[...,w['ax']]*w['px'],s.Y(p[...,2],v)],-1)
    def Y(s,z,v='front'): w=s.view[v];return np.interp(z,w['zz'],w['yy'])
    def Z(s,y,v='front'): w=s.view[v];return np.interp(-np.asarray(y,float),-w['yy'][::-1] if w['yy'][0]<w['yy'][-1] else -w['yy'],w['zz'][::-1] if w['yy'][0]<w['yy'][-1] else w['zz'])
    def prep(s):
        """evened, sharpened copy of the sheet (3x), relief from its shading, and where it shows gold"""
        G,h=s.G,s.h;M=s.view['front']['m']|s.view['side']['m']|s.view['back']['m'];im=s.img;W1=im.shape[1];s.wide=W1
        if h not in('aldric','harrow','ysolde') and not s.flat and not getattr(importlib.import_module('wear_'+h),'NOGAP',False): # studio background seen through gaps between straps and flaps
            bgc=np.median(im[:40].reshape(-1,3),0);gap=fblur((np.abs(im-bgc).max(2)<.07).astype(np.float32),1.)>.6;M=M&~gap
            for v in s.view: s.view[v]['m']=s.view[v]['m']&~gap
        if s.other is not None: # the other side is laid out to the right of the sheet
            x0,x1=s.pose['x0'],s.pose['x1'];s.jump=W1-x0;bgc=np.median(s.R[:40].reshape(-1,3),0);s.Rm=s.Rm&~(fblur((np.abs(s.R-bgc).max(2)<.07).astype(np.float32),1.)>.6);im=np.concatenate([im,s.R[:,x0:x1]],1);M=np.concatenate([M,s.Rm[:,x0:x1]],1);s.wide=im.shape[1]
        if s.flat: # only the clothes count: skin beside them is painted over with the cloth next to it
            q=ref.load(f'{ref.ROOT}/refs/{h}/{h}-5a3.png')[...,0];M=q.reshape(1024,3,1536,3).mean((1,3))>.9
            for v in s.view: s.view[v]['cloth']=s.view[v]['m']&M
        Mi=fblur(M.astype(np.float32),1.5)>.97;out=im*Mi[...,None];w=Mi.astype(np.float32);r=np.zeros_like(im);
        for sg in(40,12,4): ww=fblur(w,sg)[...,None];a=np.clip(ww*5,0,1);r=r*(1-a)+fblur(out,sg)/np.maximum(ww,1e-3)*a
        BG=getattr(importlib.import_module('wear_'+h),'BACKING',None) # colour just outside the outline, where skin would bleed in
        if BG: k_=np.clip((np.mgrid[0:im.shape[0],0:im.shape[1]][0]-BG[0])/30.,0,1)[...,None];r=r*(1-k_)+np.array(BG[1],np.float32)*k_
        # things painted in front of the clothes (arm in the side view, a braid) are filled from what is around them
        raw,Mraw=im,Mi
        mo=importlib.import_module('wear_'+h);FC=getattr(mo,'FILL',{});CP=getattr(mo,'COPY',{})
        def patchup(im,Mi,HL,FC,CP,TL):
            for iP,P in enumerate(HL):
                yy_,xx_=np.mgrid[0:im.shape[0],0:im.shape[1]];x0,y0=np.min(P,0);x1,y1=np.max(P,0);sl=(slice(int(y0)-60,int(y1)+60),slice(int(x0)-60,int(x1)+60));ho=pip(P,xx_[sl].ravel().astype(float),yy_[sl].ravel().astype(float)).reshape(xx_[sl].shape);ho=fblur(ho.astype(np.float32),5)>.10;sub=im[sl].copy();ok=(Mi[sl]&~ho).astype(np.float32);acc=np.zeros_like(sub)
                for sg in(28,12,5,2.5): ww=fblur(ok,sg)[...,None];a=np.clip(ww*6,0,1);acc=acc*(1-a)+fblur(sub*ok[...,None],sg)/np.maximum(ww,1e-3)*a
                if iP in FC: acc=np.broadcast_to(np.array(FC[iP],np.float32),acc.shape)
                if iP in CP: # borrow real cloth from beside the hidden part
                    dx,dy=CP[iP];cp=np.roll(np.roll(im,-dx,1),-dy,0)[sl];ck=np.clip(fblur(np.roll(np.roll(Mi,-dx,1),-dy,0)[sl].astype(np.float32),3.)*2-1,0,1)[...,None];acc=acc*(1-ck)+cp*ck
                if iP in TL: # lay a clean swatch of the same material, mirrored so it has no seams
                    u0,v0,u1,v1=TL[iP];sw=im[v0:v1,u0:u1];sw=np.concatenate([sw,sw[:,::-1]],1);sw=np.concatenate([sw,sw[::-1]],0);acc=sw[(yy_[sl]-v0)%sw.shape[0],(xx_[sl]-u0)%sw.shape[1]]
                gr=np.random.RandomState(3).normal(0,1,ho.shape).astype(np.float32);gr=fblur(gr,1.2)*.05+fblur(gr,4)*.08;soft=np.clip(fblur(ho.astype(np.float32),1.5)*1.6,0,1)[...,None];gr=gr*(iP not in CP and iP not in TL);im=im.copy();im[sl]=sub*(1-soft)+acc*(1+gr[...,None])*soft;Mi=Mi.copy();Mi[sl]|=ho
            return im,Mi
        im,Mi=patchup(im,Mi,getattr(mo,'HIDE',[]),FC,CP,getattr(mo,'TILE',{}))
        def maps(im,Mi,tag):
            F=np.where(Mi[...,None],im,r);L=F@np.array([.3,.59,.11],np.float32);lo=fblur(L*w,26)/np.maximum(fblur(w,26),.05);gm=np.clip((fblur(L*w,120)/np.maximum(fblur(w,120),.05)+.03)/(lo+.03),.75,1.5)**.5;F=np.clip(F*gm[...,None],0,1)
            k=3;H,W=L.shape;Y,X=np.mgrid[0:H*k,0:W*k].astype(np.float32);U=sample(F,(X+.5)/k-.5,(Y+.5)/k-.5);U=np.clip(U+1.1*(U-fblur(U,2.4)),0,1);U=s.fine(U,gm,k) if s.flat and not tag else U;s.tex=save(U,f"{G['OUT']}cloth{tag}.png")
            r_,g_,b_=F[...,0],F[...,1],F[...,2];gold=smooth(.34,.52,r_-b_)*smooth(.52,.66,g_/np.maximum(r_,.01))*smooth(.42,.55,r_);s.metal=save(sample(fblur(gold,.6),(X[::1]+.5)/k-.5,(Y+.5)/k-.5)[...,0],f"{G['OUT']}gold{tag}.png");Hh=np.clip(.5+(fblur(L,.6)-fblur(L,7))*1.1*Mi,0,1);s.hgt=save(sample(Hh,(X+.5)/k-.5,(Y+.5)/k-.5)[...,0],f"{G['OUT']}relief{tag}.png")
            return L
        if getattr(importlib.import_module('wear_'+h),'HIDE',[]): maps(raw,Mraw,'_raw');s.rawt=(s.tex,s.metal,s.hgt)
        if hasattr(mo,'ALT'): maps(*patchup(raw,Mraw,mo.ALT['HIDE'],{},{},mo.ALT['TILE']),'_alt');s.altt=(s.tex,s.metal,s.hgt)
        L=maps(im,Mi,'')
        s.L=L;s.fold=(fblur(L,4.)-fblur(L,20))*fblur(Mi.astype(np.float32),5)**2;s.mats={}
    def fine(s,U,gm,k):
        """clothes laid on from big pictures: use the big pictures themselves"""
        R=f'{ref.ROOT}/refs/{s.h}/{s.h}';B=ref.load(R+'-5x3.png');a=ref.load(R+'-5a3.png')[...,:1];a=np.clip(fblur(a,1.5)*3-2,0,1).reshape(a.shape);g=np.repeat(np.repeat(gm,k,0),k,1)[...,None];return U*(1-a)+np.clip((B+.5*(B-fblur(B,1.6)))*g,0,1)*a
    def mat(s,name,rough=.7,metal=0.,micro='cloth',tint=(1,1,1),gold=1.,bump=.6,sat=1.,plain=None,spec=.4,sheen=0.,raw=False):
        """material that reads the painting from front, side and back, plus fine weave or grain of its own"""
        m=bpy.data.materials.new(name);m.use_nodes=True;n=m.node_tree.nodes;L=m.node_tree.links;b=n['Principled BSDF'];mk=lambda t,**k:n.new('ShaderNode'+t)
        def tri(img,nc):
            i=bpy.data.images.load(img,check_existing=True)
            if nc: i.colorspace_settings.name='Non-Color'
            r=None
            for v in('front','side','back'):
                u=mk('UVMap');u.uv_map=v;t=mk('TexImage');t.image=i;t.extension='EXTEND';L.new(u.outputs[0],t.inputs[0]);a=mk('Attribute');a.attribute_name='w_'+v;x=mk('MixRGB');x.blend_type='MULTIPLY';x.inputs[0].default_value=1;L.new(t.outputs[0],x.inputs[1]);L.new(a.outputs['Color'],x.inputs[2])
                if r is None: r=x
                else: q=mk('MixRGB');q.blend_type='ADD';q.inputs[0].default_value=1;L.new(r.outputs[0],q.inputs[1]);L.new(x.outputs[0],q.inputs[2]);r=q
            return r
        T_=s.altt if raw=='alt' else s.rawt if raw and hasattr(s,'rawt') else (s.tex,s.metal,s.hgt);c=tri(T_[0],False);tn=mk('MixRGB');tn.blend_type='MULTIPLY';tn.inputs[0].default_value=1;tn.inputs[2].default_value=(*tint,1);L.new(c.outputs[0],tn.inputs[1]);hs=mk('HueSaturation');hs.inputs['Saturation'].default_value=sat;L.new(tn.outputs[0],hs.inputs['Color']);col=hs
        co=mk('TexCoord');nz=mk('TexNoise');nz.inputs['Detail'].default_value=8;nz.inputs['Roughness'].default_value=.65;nz.inputs['Scale'].default_value={'cloth':420,'leather':210,'steel':60,'fine':900}[micro];L.new(co.outputs['Object'],nz.inputs['Vector']);vr=mk('MapRange');vr.inputs[1].default_value=.3;vr.inputs[2].default_value=.7;vr.inputs[3].default_value={'cloth':.80,'leather':.72,'steel':.85,'fine':.9}[micro];vr.inputs[4].default_value={'cloth':1.18,'leather':1.25,'steel':1.12,'fine':1.1}[micro];L.new(nz.outputs[0],vr.inputs[0]);ml=mk('MixRGB');ml.blend_type='MULTIPLY';ml.inputs[0].default_value=1;L.new(col.outputs[0],ml.inputs[1]);L.new(vr.outputs[0],ml.inputs[2]);L.new(ml.outputs[0],b.inputs['Base Color'])
        gd=tri(T_[1],True);gm=mk('Math');gm.operation='MULTIPLY';gm.inputs[1].default_value=.85*gold;L.new(gd.outputs[0],gm.inputs[0]);mx=mk('Math');mx.operation='MAXIMUM';mx.inputs[1].default_value=metal;L.new(gm.outputs[0],mx.inputs[0]);L.new(mx.outputs[0],b.inputs['Metallic']);rr=mk('MapRange');rr.inputs[3].default_value=rough;rr.inputs[4].default_value=.36;L.new(gm.outputs[0],rr.inputs[0]);L.new(rr.outputs[0],b.inputs['Roughness'])
        rl=tri(T_[2],True);b1=mk('Bump');b1.inputs['Strength'].default_value=bump;b1.inputs['Distance'].default_value=.012;L.new(rl.outputs[0],b1.inputs['Height']);b2=mk('Bump');b2.inputs['Strength'].default_value={'cloth':.35,'leather':.45,'steel':.08,'fine':.2}[micro];b2.inputs['Distance'].default_value=.0012
        if micro in('cloth','fine'):
            wv=mk('TexWave');wv.inputs['Scale'].default_value=260;wv.inputs['Distortion'].default_value=1.2;wv.bands_direction='Z';wx=mk('TexWave');wx.inputs['Scale'].default_value=260;wx.inputs['Distortion'].default_value=1.2;wx.bands_direction='X';ad=mk('Math');ad.operation='MULTIPLY';[L.new(co.outputs['Object'],q.inputs['Vector']) for q in(wv,wx)];L.new(wv.outputs[1],ad.inputs[0]);L.new(wx.outputs[1],ad.inputs[1]);a2=mk('Math');a2.operation='ADD';L.new(ad.outputs[0],a2.inputs[0]);L.new(nz.outputs[0],a2.inputs[1]);L.new(a2.outputs[0],b2.inputs['Height'])
        else: L.new(nz.outputs[0],b2.inputs['Height'])
        L.new(b1.outputs[0],b2.inputs['Normal']);L.new(b2.outputs[0],b.inputs['Normal']);b.inputs['Specular IOR Level'].default_value=spec
        if sheen: b.inputs['Sheen Weight'].default_value=sheen
        return m
    def plain(s,name,base,rough=.4,metal=0.,scale=60,dark=.55,bump=.12,coat=0.):
        import stage
        m=stage.m_(name,base,rough,metal,scale,dark,bump);
        if coat: m.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value=coat
        return m
    # ---- surfaces
    def sm(s,U,it,w=.5,mask=None):
        k=np.bincount(s.E[:,0],minlength=len(s.V)).astype(float)
        for _ in range(it):
            A=np.stack([np.bincount(s.E[:,0],weights=U[s.E[:,1],c],minlength=len(s.V)) for c in range(3)],1)/k[:,None];U=U+w*(A-U)*(1 if mask is None else mask[:,None])
        return U
    def shell(s,keep,d,it=6,taut=0):
        """body surface pushed out by d (number or per-vertex), relaxed so it hangs like cloth, never under the skin"""
        d=np.broadcast_to(d(s.V) if callable(d) else d,(len(s.V),)).astype(float);U=s.V+s.N*d[:,None]
        if taut:
            for _ in range(4): U=s.sm(U,3,taut);dd=((U-s.V)*s.N).sum(1);U=U+s.N*np.maximum(d*.55-dd,0)[:,None]
        U=s.sm(U,it);dd=((U-s.V)*s.N).sum(1);U=U+s.N*np.maximum(d*.6-dd,0)[:,None];k=keep(s.V);return U,[a for a in s.F if all(k[i] for i in a)]
    def compact(s,U,F):
        u=sorted({i for a in F for i in a});m={k:n for n,k in enumerate(u)};return np.asarray(U)[u],[tuple(m[i] for i in a) for a in F],np.array(u)
    def cut(s,U,F,front=None,back=None,snap=9.,side=None,even=0,bridge=False):
        """keep what lies inside the painted outline of each view; pull the rim exactly on to it"""
        U,F,ix=s.compact(U,F);N=normals(U,F);q4=np.array([a if len(a)==4 else (a[0],a[1],a[2],a[2]) for a in F])
        for _ in range(7): # front or back is decided by the lie of the cloth, not by single folds
            fm=N[q4].mean(1);N=N*.2
            for k in range(4): np.add.at(N,q4[:,k],fm)
            N/=np.linalg.norm(N,axis=1)[:,None]+1e-12
        far=None;fr=N[:,1]<0;ins=np.ones(len(U),bool);U=U.copy();sd=np.abs(N[:,0])>.80 if side else np.zeros(len(U),bool);bk=~fr&~sd;fr=fr&~sd
        for v,P,sel in(('front',front,fr),('back',back,bk)):
            if P is None:
                ins[sel]=False
                if v=='front' and s.flat and s.reg=='torso': # a hollow of the chest that leans back is still the chest
                    B=s.V[(s.arm<.3)];zz=np.linspace(U[:,2].min(),U[:,2].max(),40);mid=np.interp(U[:,2],zz,[(lambda b:(b.min()+b.max())/2 if len(b) else 0.)(B[np.abs(B[:,2]-z)<.02][:,1]) for z in zz]);far=(np.abs(U[:,0])<.10)&(U[:,1]<mid-.03)
                continue
            if P=='all': continue
            q=s.to(v,U[sel]);ins[sel]=pip(P,q[:,0],q[:,1])
        if side: q=s.to('side',U[sd]);ins[sd]=pip(side,q[:,0],q[:,1])
        if far is not None: ins&=~far
        if bridge and front not in(None,'all') and back not in(None,'all'): # straps and shoulder seams: front and back meet on top of the shoulder
            gx=np.arange(0,.30,.006);b=np.clip((np.abs(U[:,0])/.006).astype(int),0,len(gx)-1);top=np.full(len(gx),-9.);np.maximum.at(top,b,U[:,2]);o_=np.argsort(U[:,2]);yt=np.zeros(len(gx));yt[b[o_]]=U[o_,1];near_=(np.abs(U[:,0])>.062)&(U[:,2]>top[b]-.05)&(U[:,2]>.78*s.H)
            for v,P in(('front',front),('back',back)):
                q=s.to(v,U[near_]);g=np.zeros(len(q),bool);h=g.copy();ry=s.Y(top[b])[near_]
                for dy in range(4,45,4): g|=pip(P,q[:,0],q[:,1]+dy);h|=pip(P,q[:,0],ry+dy)
                g&=h # only where the strap itself reaches (almost) up to the shoulder
                e=(U[:,1]-yt[b])[near_];k=np.where(near_)[0][g&(e<.004 if v=='front' else e>-.004)];ins[k]=True
        F2=[a for a in F if sum(ins[i] for i in a)>=(len(a)+1)//2]
        if not F2: return U,F2
        if bridge: # no loose crumbs beside the garment
            pa=list(range(len(U)))
            def root(i):
                while pa[i]!=i: pa[i]=pa[pa[i]];i=pa[i]
                return i
            for f in F2:
                for i in f[1:]: pa[root(i)]=root(f[0])
            n_={}
            for f in F2: k=root(f[0]);n_[k]=n_.get(k,0)+1
            F2=[f for f in F2 if n_[root(f[0])]>=.02*len(F2)]
        U,F2,ix=s.compact(U,F2);fr=fr[ix];bk=bk[ix];sd=sd[ix];rim=rims(F2);
        for v,P,sel in(('front',front,fr),('back',back,bk)):
            if P is None or P=='all': continue
            i=np.array([k for k in rim if sel[k]],int)
            if not len(i): continue
            w=s.view[v];q=s.to(v,U[i]);r,ds=near(P,q);k=ds<snap;U[i[k],0]+=w['sg']*(r-q)[k,0]/w['px'];U[i[k],2]-=(r-q)[k,1]/w['px']
        if side:
            i=np.array([k for k in rim if sd[k]],int);w=s.view['side']
            if len(i): q=s.to('side',U[i]);r,ds=near(side,q);k=ds<snap;U[i[k],1]+=w['sg']*(r-q)[k,0]/w['px'];U[i[k],2]-=(r-q)[k,1]/w['px']
        for lp in(loops(F2) if even else []): U[lp]=smoothline(U[lp],even,True)
        return U,F2
    def lathe(s,z0,z1,nz=70,na=220,grow=0.,sq=2.4,legs=False,wid=None,dep=None,fold=1.,fall=None,a0=0,a1=360,ymid=None):
        """cloth hanging round the hips: width from the front view's outline, depth from the side view's"""
        zs=np.linspace(z0,z1,nz);f,sd=s.view['front'],s.view['side'];W=[];D=[]
        for z in zs:
            y=int(np.clip(s.Y(z),0,1023));c=int(f['c']);r=f['m'][y];
            if wid: a,b=wid(z);W.append((a,b))
            else:
                R=np.where(r)[0]
                if not len(R): W.append(W[-1]);continue
                gaps=np.where(np.diff(R)>3)[0];runs=np.split(R,gaps+1);runs=[q for q in runs if len(q)>4];t=[q for q in runs if q[0]-14<=c<=q[-1]+14] or [min(runs,key=lambda q:abs(q.mean()-c))];W.append(((t[0][0]-f['c'])/f['px'],(t[-1][-1]+1-f['c'])/f['px']))
            y=int(np.clip(s.Y(z,'side'),0,1023));R=np.where(sd['m'][y])[0]
            if dep: D.append(dep(z))
            elif len(R): e=np.sort((np.array([R[0],R[-1]+1])-sd['c'])/sd['px']*sd['sg']);D.append((e[0],e[1]))
            else: D.append(D[-1])
        W,D=np.array(W),np.array(D)
        if fall is not None: # cloth hangs: below its hem the picture shows only legs, so it may draw in no faster than this
            for Q in(W,D):
                for i in range(1,nz): d_=abs(zs[i]-zs[i-1])*fall;Q[i,0]=min(Q[i,0],Q[i-1,0]+d_);Q[i,1]=max(Q[i,1],Q[i-1,1]-d_)
        ker=np.hanning(9);ker/=ker.sum();sm=lambda a:np.stack([np.convolve(np.pad(a[:,k],4,'edge'),ker,'valid') for k in(0,1)],1);W,D=sm(W),sm(D);th=np.radians(np.linspace(a0,a1,na,endpoint=a1-a0<360));sn,cs=np.sin(th),-np.cos(th)
        rr=(np.abs(sn)**sq+np.abs(cs)**sq)**(-1/sq);U=np.zeros((nz,na,3))
        for i,z in enumerate(zs):
            xm,ym=W[i].mean(),D[i].mean();hx=(W[i,1]-W[i,0])/2+grow;hy=(D[i,1]-D[i,0])/2+grow;U[i,:,0]=xm+hx*rr*sn;U[i,:,1]=ym+hy*rr*cs;U[i,:,2]=z
        cl=a1-a0>=360;F=[(i*na+j,(i+1)*na+j,(i+1)*na+(j+1)%na,i*na+(j+1)%na) for i in range(nz-1) for j in range(na if cl else na-1)];U=U.reshape(-1,3)
        if fold: U=s.folds(U,F,.020*fold)
        return U,F
    def folds(s,U,F,amt,keep=None):
        """raise the painted folds: light ridges out, dark valleys in"""
        N=normals(U,F);W=s.weights(U,N);d=0
        for v in('front','side','back'): q=s.pix(v,U);d=d+W[v]*sample(s.fold,q[:,0],q[:,1])[:,0]
        d=np.tanh(d/.10)*amt;q_=np.array([a if len(a)==4 else (a[0],a[1],a[2],a[2]) for a in F]);ct=np.zeros(len(U))+1e-9;[np.add.at(ct,q_[:,k],1.) for k in range(4)]
        for _ in range(5): fm=d[q_].mean(1);e=np.zeros(len(U));[np.add.at(e,q_[:,k],fm) for k in range(4)];d=.4*d+.6*e/ct
        if keep is not None: d=d*keep
        return U+N*d[:,None]
    side_ok=None
    inset_arm=6.
    def weights(s,U,N,side=None,sc=(.80,.93)):
        side=None if s.flat else s.side_ok if side is None else side;a=np.abs(N[:,0])/(np.linalg.norm(N[:,:2],axis=1)+1e-9);ws=smooth(sc[0],sc[1],a)*(side(U) if side else 0);wf=smooth(-.10,.10,-N[:,1]/(np.linalg.norm(N[:,:2],axis=1)+1e-9))*(1-ws);return dict(front=wf,side=ws,back=1-ws-wf)
    def add(s,name,U,F,mat,thick=.004,sub=1,only=None,side=None,off=-1.,smoothv=1,move=True,inset=3.,flip=None,sc=(.80,.93),wrap=None):
        """turn a cut surface into an object: paint coordinates in the rest pose, then follow the pose"""
        if not F: print('EMPTY',name);return None
        U,F,_=s.compact(U,F);N=normals(U,F);W=s.weights(U,N,side,sc);wq=None
        if wrap: wq,W=wrap(U)
        me=bpy.data.meshes.new(name);X=s.MOVE(U,only or s.reg) if s.MOVE and move else U;me.from_pydata([tuple(x) for x in X],[],F);li=np.empty(len(me.loops),np.int32);me.loops.foreach_get('vertex_index',li);sh=(float(s.wide),1024.)
        for v in('front','side','back'):
            q=s.unroll(v,s.to(v,U),U,N) if wq is None else wq[v];w=s.view[v]
            if flip and v in flip: sg_,c_=flip[v];e=(q[:,0]-c_)*sg_>0;q[e,0]=2*c_-q[e,0]
            q=s.inside(v,q,s.inset_arm if s.reg is None and inset==3. else inset);q=s.across(v,q,U,inset);uv=me.uv_layers.new(name=v);uv.data.foreach_set('uv',np.stack([q[li,0]/sh[0],1-q[li,1]/sh[1]],1).astype(np.float32).ravel());a=me.attributes.new('w_'+v,'FLOAT','POINT');a.data.foreach_set('value',W[v].astype(np.float32))
        me.shade_smooth();me.materials.append(mat);ob=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(ob)
        if thick: q=ob.modifiers.new('t','SOLIDIFY');q.thickness=thick;q.offset=off if off!=-1. else 1.;q.use_rim=True
        if sub: q=ob.modifiers.new('s','SUBSURF');q.levels=sub;q.render_levels=sub
        s.parts.append(ob);return ob
    def unroll(s,v,q,U,N):
        """nobody painted the sides: walk round the body and carry the painted pattern on, mirrored, instead of stretching its last column"""
        if not s.flat or s.reg is None or v=='side' or len(U)<8: return q
        w=s.view[v];sy=1. if v=='front' else -1.;px=w['px'];B=s.V[s.arm<.3];H=s.H;st=.012;q=np.array(q,float);own=N[:,1]*sy<.25
        rows=np.arange(U[:,2].min(),U[:,2].max()+st,st)
        for sg in(1.,-1.):
            C,R,Y=[],[],[]
            for z in rows:
                b=B[(np.abs(B[:,2]-z)<.012)&(B[:,0]*sg>0)];m=(np.abs(U[:,2]-z)<.012)&(U[:,0]*sg>0);u=U[m];x=np.abs(np.r_[b[:,0],u[:,0]])
                if len(x)<4: C.append(np.nan);R.append(np.nan);Y.append(np.nan);continue
                legs=z<.44*H and len(b)>3 and np.abs(b[:,0]).min()>.004;c=(x.min()+x.max())/2 if legs else 0.;r=x.max()-c;yy=np.nan
                for A,k in((u,own[m]),(b,b[:,1]*sy<np.median(b[:,1])*sy if len(b) else np.zeros(0,bool))):
                    e=k&(np.abs(np.abs(np.abs(A[:,0])-c)-.80*r)<.12*r)&((np.abs(A[:,0])-c>0)|legs) if len(A) else k
                    if e.sum()>1 and np.isnan(yy): yy=A[e,1].mean()
                C.append(c);R.append(r);Y.append(yy)
            C,R,Y=map(np.array,(C,R,Y));g=~np.isnan(Y)
            if g.sum()<2: continue
            f=lambda a:np.convolve(np.pad(np.interp(rows,rows[g],a[g]),2,mode='edge'),np.ones(5)/5,'valid');C,R,Y=f(C),f(R),f(Y);k=U[:,0]*sg>0;z=U[k,2];c,r,y=[np.interp(z,rows,a) for a in(C,R,Y)]
            dx=np.abs(U[k,0])-c;h=.80*r;o=np.abs(dx)-h;t=np.clip((U[k,1]-y)*sy,0,None)+np.clip(o,0,None);t=np.where(o>-.08*r,t*np.clip((o+.08*r)/(.08*r),0,1),0);n=h-np.minimum(np.where(t>1.5*h,3*h-t,t),1.5*h);x=np.where(t>0,np.sign(dx)*np.where(o>0,n,np.abs(dx)-t),dx);x=c+x
            q[k,0]=w['c']+w['sg']*sg*x*px
        return q
    def far(s,U):
        """which points lie on the side of the body that the side view does not show"""
        return (np.asarray(U)[...,0]*(-1 if s.view['side']['sg']<0 else 1)<0) if s.other is not None else np.zeros(len(U),bool)
    def across(s,v,q,U,k=None):
        if v!='side' or s.other is None: return q
        f=s.far(U)
        if k is not None and f.any(): q=q.copy();q[f]=s.inside('far',s.to('side',np.asarray(U)[f]),k)
        q=q.copy();q[f,0]+=s.jump;return q
    def pix(s,v,U): return s.across(v,s.to(v,U),U)
    def inside(s,v,q,k):
        """samples just outside the figure slide back in, so no background shows at the edges"""
        w=s.view[v] if v!='far' else s.__dict__.setdefault('farv',dict(m=s.Rm));D=w.get('sdf')
        if D is None: D=w['sdf']=fblur(w.get('cloth',w['m']).astype(np.float32),4.);gy,gx=np.gradient(D);w['gx'],w['gy']=gx,gy
        q=q.copy()
        for _ in range(4): d=sample(D,q[:,0],q[:,1])[:,0];g=np.stack([sample(w['gx'],q[:,0],q[:,1])[:,0],sample(w['gy'],q[:,0],q[:,1])[:,0]],1);l=np.linalg.norm(g,axis=1)+1e-6;q+=g/l[:,None]*(np.clip((.68-d)/.10,0,1)*k*(l>1e-4))[:,None]
        return q
    def tube(s,name,P,r,mat,flat=1.,up=None,sides=10,closed=False,move=True,n=None,only=None):
        """straps, piping, cords, rims"""
        P=np.asarray(P,float);k=len(P)
        if closed: T=np.roll(P,-1,0)-np.roll(P,1,0)
        else: T=np.gradient(P,axis=0)
        T/=np.linalg.norm(T,axis=1)[:,None]+1e-12;U=np.zeros((k,3)) if up is None else np.broadcast_to(up,(k,3)).astype(float).copy()
        if up is None:
            for i,p in enumerate(P): q=s.tree.find_nearest(Vector(p));U[i]=p-np.array(q[0])
            U/=np.linalg.norm(U,axis=1)[:,None]+1e-9
        U-=(U*T).sum(1)[:,None]*T;U/=np.linalg.norm(U,axis=1)[:,None]+1e-9;B=np.cross(T,U);a=np.arange(sides)/sides*2*np.pi;R=np.broadcast_to(r,(k,))[:,None,None];sq=lambda c:np.sign(c)*np.abs(c)**(.55 if flat<.6 else 1.);V=(P[:,None]+R*(sq(np.cos(a))[None,:,None]*B[:,None]+flat*sq(np.sin(a))[None,:,None]*U[:,None])).reshape(-1,3);F=[(i*sides+j,i*sides+(j+1)%sides,((i+1)%k)*sides+(j+1)%sides,((i+1)%k)*sides+j) for i in range(k if closed else k-1) for j in range(sides)]
        if not closed: F+=[tuple(range(sides))[::-1],tuple((k-1)*sides+j for j in range(sides))]
        return s.solid(name,V,F,mat,move=move,only=only)
    def solid(s,name,V,F,mat,move=True,smooth_=True,bev=0,sub=0,only=None):
        V=s.MOVE(V,only or s.reg) if s.MOVE and move else np.asarray(V);me=bpy.data.meshes.new(name);me.from_pydata([tuple(x) for x in V],[],[tuple(int(i) for i in a) for a in F]);me.update()
        if smooth_: me.shade_smooth()
        me.materials.append(mat);ob=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(ob)
        if bev: q=ob.modifiers.new('b','BEVEL');q.width=bev;q.segments=3;q.limit_method='ANGLE'
        if sub: q=ob.modifiers.new('s','SUBSURF');q.levels=sub;q.render_levels=sub
        s.parts.append(ob);return ob
    def rim(s,name,U,F,mat,r=.004,flat=.6,view=None,pick=None,lift=.0015):
        """raised trim running along the edges of a piece"""
        U,F,_=s.compact(U,F);N=normals(U,F)
        for lp in loops(F):
            P=U[lp]+N[lp]*lift
            if pick is not None:
                k=pick(P)
                if not k.any(): continue
                seg=np.split(np.arange(len(P)),np.where(np.diff(k.astype(int))!=0)[0]+1);seg=[q for q in seg if k[q[0]] and len(q)>3];cl=False
            else: seg=[np.arange(len(P))];cl=True
            for q in seg: Q=smoothline(P[q],5,cl);s.tube(name,Q,r,mat,flat,up=N[lp][q],closed=cl,sides=8)
    def on(s,v,x,y,lift=.004,tree=None):
        """3D point and direction of a painted pixel on the dressed figure"""
        w=s.view[v];d={'front':(0,1,0),'back':(0,-1,0),'side':(-1 if w['sg']*1>0 else 1,0,0)}[v];z=float(s.Z(y,v));a=(x-w['c'])/w['px']*w['sg'];p=Vector((a,-2 if v=='front' else 2,z)) if v!='side' else Vector((-2*d[0],a,z));best=None
        for t in(tree or s.trees()):
            r=t.ray_cast(p,Vector(d))
            if r[0] and (best is None or r[3]<best[3]): best=r
        if best is None: return None
        n=np.array(best[1]);n=n if n@np.array(d)<0 else -n;return np.array(best[0])+n*lift,n
    def trees(s):
        k=len(s.parts)
        if getattr(s,'_k',None)!=k:
            s._t=[s.tree];s._k=k
            for ob in s.parts:
                if s.MOVE is None or ob.get('rest'): pass
            for U,F in getattr(s,'surf',[]): s._t.append(BVHTree.FromPolygons([tuple(x) for x in U],F))
        return s._t
    def cover(s,U,F): s.__dict__.setdefault('surf',[]).append((np.asarray(U),F));s._k=None
    def wrapper(s,surf,a,b,mid,front,side,back):
        """lays one picture along the length of a panel, so nothing painted is repeated where two views meet.
        surf: the full lathe surface; a,b: panel edges as angles(row y) ; pictures as (x at edge a, x at edge b) functions of row y"""
        U0,na=surf;nz=len(U0)//na;R=U0.reshape(nz,na,3);z=R[:,:,2].mean(1)
        cl=np.concatenate([R,R[:,:1]],1);L=np.concatenate([np.zeros((nz,1)),np.cumsum(np.linalg.norm(np.diff(cl,axis=1),axis=2),1)],1)
        def f(U):
            kd=KDTree(nz*na);[kd.insert(Vector(p),i) for i,p in enumerate(U0)];kd.balance();q={v:np.zeros((len(U),2)) for v in('front','side','back')};W={v:np.zeros(len(U)) for v in q}
            for i,p in enumerate(U):
                near_=kd.find_n(Vector(p),4);d=np.array([1/(k[2]+1e-4)**2 for k in near_]);r=[divmod(k[1],na) for k in near_];y=float(s.Y(p[2]));tt=0
                for (ri,ci),w in zip(r,d):
                    T=L[ri,-1];ea,eb=a(y)/360*na,b(y)/360*na;g=lambda e:np.interp(e%na,np.arange(na+1),L[ri])+(T if e>=na else 0)-(T if e<0 else 0);A,B_,l=g(ea),g(eb),L[ri,ci]
                    if min(A,B_)<0 and l>T/2: l-=T
                    tt+=w*(l-A)/(B_-A)
                t=np.clip(tt/d.sum(),0,1);yy=lambda v:float(s.Y(p[2],v));ws=1-smooth(mid-.06,mid+.06,t)
                x0,x1=side(yy('side'));q['side'][i]=(x0+(x1-x0)*min(t/mid,1),yy('side'));x0,x1=back(yy('back'));q['back'][i]=(x1+(x0-x1)*min((1-t)/(1-mid),1),yy('back'));W['side'][i]=ws;W['back'][i]=1-ws;q['front'][i]=q['side'][i]
            return q,W
        return f
    def disc(s,name,p,n,r,mat,h=.005,dome=1.,ring=None,sides=40,only=None):
        """button, medallion, rivet"""
        n=n/np.linalg.norm(n);a=np.cross(n,[0,0,1.]);a=a/np.linalg.norm(a) if np.linalg.norm(a)>1e-3 else np.array([1.,0,0]);b=np.cross(n,a);pr=[(1,-.3),(1,.35),(.93,.55*dome+.1),(.75,.8*dome+.1),(.45,.95*dome+.1),(.12,1.*dome+.1)];th=np.arange(sides)/sides*2*np.pi;V=[p+r*q*(np.cos(t)*a+np.sin(t)*b)+n*h*z for q,z in pr for t in th];F=[(i*sides+j,i*sides+(j+1)%sides,(i+1)*sides+(j+1)%sides,(i+1)*sides+j) for i in range(len(pr)-1) for j in range(sides)]+[tuple((len(pr)-1)*sides+j for j in range(sides))];s.solid(name,np.array(V),F,mat,only=only)
        if ring is not None: s.tube(name+'R',np.array([p+n*h*.5+r*(np.cos(t)*a+np.sin(t)*b) for t in th[::1]]),r*.10,ring,1.,up=n,closed=True,sides=8,only=only)
    def buckle(s,p,n,up,w,hh,mat,r=.0028,only=None):
        """square frame with a prong"""
        n=n/np.linalg.norm(n);u=up-(up@n)*n;u/=np.linalg.norm(u);a=np.cross(u,n);t=np.linspace(0,2*np.pi,33)[:-1];sq=lambda c:np.sign(c)*np.abs(c)**.32;P=np.array([p+a*w*sq(np.cos(x))+u*hh*sq(np.sin(x))+n*r for x in t]);s.tube('Buckle',P,r,mat,1.,up=n,closed=True,sides=8,only=only);s.tube('Prong',np.array([p-a*w+n*r*1.4,p+n*r*2.2,p+a*w*1.05+n*r*1.6]),r*.7,mat,1.,up=n,sides=6,only=only)
    # ---- measured in the painting's pixels
    def lathe_px(s,y0,y1,L,R,Fd,Bk,nz=80,na=260,sq=2.3,fold=1.,grow=0.,gap=0.,snug=0.):
        """cloth round the body; L,R: left/right edge x at rows y (front view); Fd,Bk: front/back edge x at rows y (side view)"""
        f,sd=s.view['front'],s.view['side'];zf=lambda y:float(s.Z(y));yy=lambda z:float(s.Y(z));I=lambda P,y:np.interp(y,[q[0] for q in P],[q[1] for q in P])
        wid=lambda z:((I(L,yy(z))-f['c'])/f['px'],(I(R,yy(z))-f['c'])/f['px'])
        def dep(z):
            y=float(s.Y(z,'side'));a=(I(Fd,y)-sd['c'])/sd['px']*sd['sg'];b=(I(Bk,y)-sd['c'])/sd['px']*sd['sg'];return min(a,b),max(a,b)
        U,F=s.lathe(zf(y0),zf(y1),nz,na,grow,sq,wid=wid,dep=dep,fold=fold);return (s.clear(U,na,gap,snug),F) if gap else (U,F)
    def clear(s,U,na,gap,snug=0.):
        """cloth round the hips never sinks into the body: rays from outside find the skin at every angle"""
        if not hasattr(s,'trunk'): s.trunk=BVHTree.FromPolygons([tuple(x) for x in s.V],[a for a in s.F if all(s.arm[i]<.3 for i in a)])
        R=U.reshape(-1,na,3).copy();need=np.zeros(R.shape[:2]);c=np.array([R[...,0].mean(),R[...,1].mean()]);d=R[...,:2]-c;r=np.linalg.norm(d,axis=2);d/=r[...,None]
        for i in range(R.shape[0]):
            for j_ in range(na):
                h=s.trunk.ray_cast(Vector((*(c+d[i,j_]*.7),R[i,j_,2])),Vector((*-d[i,j_],0)),.7)
                if h[0]: need[i,j_]=math.hypot(h[0].x-c[0],h[0].y-c[1])+gap
        add=np.maximum(need-r,0);add=np.maximum.accumulate(add,0)
        for _ in range(10): sm=(np.roll(add,1,1)+np.roll(add,-1,1)+2*add)/4;add=np.maximum(sm,np.maximum(need-r,0))
        r=r+add
        if snug: t=np.linspace(0,1,len(R))[:,None];w=smooth(snug,0.,t);nd=np.where(need>0,need,r);r=r*(1-w)+np.minimum(r,nd)*w
        R[...,:2]=c+d*r[...,None];return R.reshape(-1,3)
    def follow(s,U,na,gap,rate=.55):
        """nobody painted the side: front and back of the skirt follow the body, and below the fullest point it comes back in"""
        R=U.reshape(-1,na,3).copy();c=np.array([R[...,0].mean(),R[...,1].mean()]);d=R[...,:2]-c;r=np.linalg.norm(d,axis=2);d/=r[...,None];need=np.zeros(r.shape);dz=np.abs(np.gradient(R[:,0,2]))
        for i in range(len(R)):
            for j in range(na):
                h=s.trunk.ray_cast(Vector((*(c+d[i,j]*.7),R[i,j,2])),Vector((*-d[i,j],0)),.7)
                if h[0]: need[i,j]=math.hypot(h[0].x-c[0],h[0].y-c[1])
        t=need+gap
        for i in range(1,len(t)): t[i]=np.maximum(t[i],t[i-1]-rate*dz[i])
        for _ in range(8):
            u=np.pad(t,((1,1),(0,0)),'edge');t=np.maximum((np.roll(t,1,1)+np.roll(t,-1,1)+u[:-2]+u[2:]+2*t)/6,need+gap*.7)
        w=smooth(.30,.75,np.abs(d[...,1]));r=r*(1-w)+t*w;R[...,:2]=c+d*r[...,None];return R.reshape(-1,3)
    def hug(s,U,F,it=6,lim=26,views=('front','side'),zone=None,lo=None,k=.85):
        """pull a garment's outline on to the painted one, as was done for the bodies"""
        from bodyfit import tree
        from ref import outline,fillmesh
        U,F,_=s.compact(U,F);T=np.array([t for a in F for t in([a[0],a[1],a[2]],[a[0],a[2],a[3]] if len(a)>3 else [a[0],a[1],a[2]])]);E=set()
        for a in F:
            for i in range(len(a)): E.add((a[i],a[(i+1)%len(a)]));E.add((a[(i+1)%len(a)],a[i]))
        E=np.array(sorted(E));n=len(U);kk=np.maximum(np.bincount(E[:,0],minlength=n),1).astype(float);avg=lambda u:np.stack([np.bincount(E[:,0],weights=u[E[:,1],c],minlength=n) for c in range(3)],1)/kk[:,None];rec={}
        for t in range(it):
            for v in views:
                w=s.view[v];A=w.get('ol')
                if A is None: a_,b_=outline(w['m']);A=w['ol']=(a_,b_,tree(a_))
                q=s.to(v,U);M=fillmesh(q,T,*w['m'].shape);pm,nm=outline(M);km=tree(pm);d=np.zeros((n,3));wt=np.zeros(n);l=np.interp(t,[0,it-1],[lim,7]);res=[]
                for i in range(n):
                    x=km.find((q[i,0],q[i,1],0))
                    if x[2]>2.: continue
                    if zone and not zone(v,q[i,0],q[i,1]): continue
                    nn=nm[x[1]];b=None
                    for co,j,ds in A[2].find_n((q[i,0],q[i,1],0),30):
                        if ds>l: break
                        if A[1][j]@nn>.72: b=j;break
                    if b is None: continue
                    r=(A[0][b]-q[i])@nn;res.append(abs(r));d[i,w['ax']]=w['sg']*nn[0]*r/w['px'];d[i,2]=-nn[1]*r/w['px'];wt[i]=.8
                if not res: continue
                u=d*wt[:,None];ww=wt[:,None]
                for _ in range(90): u=ww*d+(1-ww)*avg(u)*.985
                U=U+k*u;rec[v]=round(float(np.mean(res)),2)
        for i,x in enumerate(U):
            q=s.tree.find_nearest(Vector(x));n_=np.array(q[1]);dd=(x-np.array(q[0]))@n_
            if dd<.006 and q[3]<.06: U[i]=np.array(q[0])+n_*.006
        U=U+.5*(avg(U)-U);print('HUG',s.h,rec);return U,F
    def patch(s,name,U,F,mat,front=None,back=None,lift=.006,thick=.005,dome=0.,**q):
        """a separate layer lying on a surface: belts, flaps, pouches"""
        A,B=s.cut(U,F,front,back)
        if not B: print('EMPTY PATCH',name);return None,None
        A,B,_=s.compact(A,B);N=normals(A,B);h=np.full(len(A),lift)
        if dome:
            rm=np.array(rims(B));k=KDTree(len(rm));[k.insert(Vector(A[i]),i) for i in rm];k.balance();e=np.array([k.find(Vector(x))[2] for x in A]);h=h+dome*np.sqrt(np.clip(e/(dome*1.1),0,1))
        A=A+N*h[:,None];s.add(name,A,B,mat,thick=thick,**q);s.cover(A,B);return A,B
    def around(s,keys,lift,n=60,yc=None):
        """a line round the neck or a limb: keys are (angle from the front, height)"""
        a=np.array(keys,float);t=np.linspace(0,1,n);u=np.linspace(0,1,len(a));A=np.radians(np.interp(t,u,a[:,0]));Z=np.interp(t,u,a[:,1]);yc=s.G['PJ0']['neck_01'][1] if yc is None else yc;P=[]
        for x,z in zip(A,Z):
            d=np.array([math.sin(x),-math.cos(x),0]);r=s.tree.ray_cast(Vector((0,yc,z))+Vector(d)*.5,Vector(-d));P.append(np.array(r[0])+d*lift if r[0] else np.array([0,yc,z])+d*.06)
        return smoothline(np.array(P),3)
    def z(s,y,v='front'): return float(s.Z(y,v))
    def px(s,n): return n/s.view['front']['px']
    def strap(s,name,pts,w,mat,v='front',lift=.004,flat=.22,n=40,**q):
        """flat band through painted points"""
        from hair import resample
        q_=np.array(pts,float);l_=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q_,axis=0),axis=1))];t_=np.linspace(0,l_[-1],26);pts=[(np.interp(a,l_,q_[:,0]),np.interp(a,l_,q_[:,1])) for a in t_];P=[s.on(v,x,y,lift) for x,y in pts];P=[a for a in P if a];A=resample(np.array([a[0] for a in P]),n);N=np.stack([np.interp(np.linspace(0,1,n),np.linspace(0,1,len(P)),[a[1][k] for a in P]) for k in range(3)],1);return s.tube(name,A,s.px(w)/2,mat,flat,up=N,sides=12,**q)
    def hide(s,pred):
        """skin that a garment covers completely is taken away, so it can never poke through"""
        s.G.setdefault('HIDDEN',[]).append(pred)
    def rope(s,name,P,r,mat,closed=False,pitch=.055,move=True):
        """three twisted strands"""
        from hair import resample
        P=np.asarray(P,float);P=np.r_[P,P[:1]] if closed else P;L=np.linalg.norm(np.diff(P,axis=0),axis=1).sum();n=int(max(L/pitch*14,20));P=resample(P,n);T=np.gradient(P,axis=0);T/=np.linalg.norm(T,axis=1)[:,None]+1e-9;a=np.cross(T,[.3,.2,1.]);a/=np.linalg.norm(a,axis=1)[:,None];b=np.cross(T,a);w=np.arange(n)/14*2*np.pi
        for k in range(3): c=w+k*2*np.pi/3;s.tube(name,P+r*.52*(a*np.cos(c)[:,None]+b*np.sin(c)[:,None]),r*.56,mat,1.,up=a,sides=8,move=move)
    def tassel(s,top,L,r,mat,n=46):
        rr=np.random.RandomState(int(abs(top[0])*9999)%999);s.solid('TasselK',*s.ball(np.array(top)-[0,0,r*.9],r*1.05),mat)
        for i in range(n):
            a=rr.rand()*6.28;q=rr.rand()**.5;d=np.array([math.cos(a),math.sin(a),0]);u=np.linspace(0,1,7)[:,None];P=np.array(top)-[0,0,r*1.4]+d*q*r*(.55+.75*u**.7)-np.array([0,0,1.])*L*u*(.94+.06*rr.rand());s.tube('Tassel',P,r*.15,mat,1.,up=d,sides=5)
        t=np.linspace(0,2*np.pi,24)[:-1];s.tube('TasselR',np.array([np.array(top)-[0,0,r*1.9]+r*.92*np.array([math.cos(k),math.sin(k),0]) for k in t]),r*.2,mat,1.,up=np.array([0,0,1.]),closed=True,sides=8)
    def fur(s,U,F,n,L,dirn,w=.006,c0=(.150,.050,.017),c1=(.90,.53,.33),m=13,stand=.30,seed=1,hug=False):
        """pelt: tufts rooted all over a surface; dirn(points, normals) gives the lie"""
        import strands
        if not hasattr(s,'furS'): s.furS=strands.Strands()
        U,F,_=s.compact(U,F);X=s.MOVE(U,s.reg) if s.MOVE else U;N=normals(X,F);T=np.array([t for a in F for t in([a[0],a[1],a[2]],[a[0],a[2],a[3]] if len(a)>3 else [a[0],a[1],a[2]])]);ar=np.linalg.norm(np.cross(X[T[:,1]]-X[T[:,0]],X[T[:,2]]-X[T[:,0]]),axis=1);r=np.random.RandomState(seed);t=r.choice(len(T),n,p=ar/ar.sum());a,b=r.rand(2,n);k=a+b>1;a[k],b[k]=1-a[k],1-b[k];W=np.stack([1-a-b,a,b],1)[...,None]
        P=(X[T[t]]*W).sum(1);Nn=(N[T[t]]*W).sum(1);Nn/=np.linalg.norm(Nn,axis=1)[:,None]+1e-9;d=np.asarray(dirn(P,Nn),float)+r.normal(0,.20,(n,3));d-=.75*(d*Nn).sum(1)[:,None]*Nn;d/=np.linalg.norm(d,axis=1)[:,None]+1e-9;bb=np.cross(Nn,d);bb/=np.linalg.norm(bb,axis=1)[:,None]+1e-9
        q=np.linspace(0,1,8);Lt=L*r.uniform(.7,1.25,(n,1,1))*r.uniform(.62,1.12,(n,m,1));x=r.normal(0,1,(n,m,1));y=r.rand(n,m,1);cl=np.interp(q,[0,1],[1,.22]);wv=np.sin(q*r.uniform(2,6,(n,m,1))+r.rand(n,m,1)*6)*L*.04*q
        Q=P[:,None,None]+d[:,None,None]*(Lt*q)[...,None]+Nn[:,None,None]*(np.sin(q*2.3)*Lt*stand+.001+y*w*.7*cl)[...,None]+bb[:,None,None]*(x*w*.95*cl+wv)[...,None]+np.array([0,0,-1.])*(q**2*Lt*.25)[...,None]
        if hug: BT=BVHTree.FromPolygons([tuple(x) for x in s.o],[a for g,a,_ in s.f if g=='body'])
        if hug: # hanging fur falls back against whatever is under it instead of standing off in a point
            for i in range(n):
                c=Q[i].mean(0);hz=np.array([Nn[i,0],Nn[i,1],0.]);l=np.linalg.norm(hz)
                if l<.2: continue
                hz/=l;h0=BT.ray_cast(Vector(P[i]+hz*.02),Vector(-hz),.25)
                for k in(4,7):
                    h1=BT.ray_cast(Vector(c[k]+hz*.02),Vector(-hz),.25)
                    if h0[0] is None or h1[0] is None: continue
                    ex=(h1[3]-h0[3])*(.8 if k==7 else .0)
                    if k==7 and ex>0: Q[i]-=hz*(ex*q**2)[None,:,None]
        g=np.clip(q*1.45-.10,0,1)*r.uniform(.72,1.1,(n,m,1));tn=r.uniform(.80,1.05,(n,1,1));c0,c1=np.array(c0),np.array(c1);C_=c0+(c1-c0)*np.clip(g*tn,0,1)[...,None];J=(Q,(.00020*r.uniform(.7,1.2,(n,m,1))*np.interp(q,[0,.6,1],[1,.9,.2])),C_)
        if getattr(s,'furown',None): s.__dict__.setdefault('furQ',[]).append((s.furown,Nn)+J)
        else: s.furS.add(J[0].reshape(-1,8,3),J[1].reshape(-1,8),0,J[2].reshape(-1,8,3))
    def under(s):
        """fur that grows under leather or metal must not come out through it: leave out every tuft that something lies over"""
        L=getattr(s,'furQ',[]);furs={o for own,*_ in L for o in own[:1]};dg=bpy.context.evaluated_depsgraph_get();T={}
        for ob in s.parts:
            k=ob.get('part')
            if ob.type!='MESH' or k is None or k in furs or ob.name.split('.')[0].endswith(('_trim','_edge')): continue
            if ob.get('held'): continue
            e=ob.evaluated_get(dg);T.setdefault(k,[]).append(BVHTree.FromPolygons([e.matrix_world@v.co for v in e.data.vertices],[tuple(q.vertices) for q in e.data.polygons]))
        for own,Nn,Q,R,C in L:
            B=[b for k,v in T.items() if k not in own for b in v];n=len(Q);keep=np.ones(n,bool);M=Q.mean(1)
            for i in range(n):
                nn=Vector(Nn[i]);hit=lambda k:any(b.ray_cast(Vector(M[i,k])+nn*.0005,nn,.032)[0] is not None for b in B)
                keep[i]=not(hit(0) or (hit(3) and not hit(7)) or (hit(5) and not hit(7)))
            print('FUR',own[0],n,'tufts,',n-int(keep.sum()),'lay under something')
            s.furS.add(Q[keep].reshape(-1,8,3),R[keep].reshape(-1,8),0,C[keep].reshape(-1,8,3))
        s.furQ=[]
    def furdone(s):
        import styles
        s.under();m=styles.material(.55);m.name='Fur';s.parts.append(s.furS.build('Fur',m))
    def ball(s,c,r,sq=(1,1,1),m=18,k=12):
        V=[];F=[]
        for i in range(k+1):
            for j in range(m): a,b=np.pi*i/k,2*np.pi*j/m;V.append(np.array(c)+r*np.array([math.sin(a)*math.cos(b)*sq[0],math.sin(a)*math.sin(b)*sq[1],math.cos(a)*sq[2]]))
        for i in range(k):
            for j in range(m): F.append((i*m+j,(i+1)*m+j,(i+1)*m+(j+1)%m,i*m+(j+1)%m))
        return np.array(V),F
    def ring(s,v,x,y,r,mat,th=.0028,lift=.006,name='Ring'):
        q=s.on(v,x,y,lift)
        if not q: return
        n=q[1];a=np.cross(n,[0,0,1.]);a/=np.linalg.norm(a);b=np.cross(a,n);t=np.linspace(0,2*np.pi,29)[:-1];s.tube(name,np.array([q[0]+s.px(r)*(a*np.cos(k)+b*np.sin(k)) for k in t]),th,mat,1.,up=n,closed=True,sides=10)
    def studs(s,v,pts,r,mat,h=.004):
        for x,y in pts:
            q=s.on(v,x,y,.001)
            if q: s.disc('Stud',q[0],q[1],s.px(r),mat,h,1.,None,18)
    def frame_(s,v,x,y,w,h,mat,r=.0028,lift=.006,tilt=0.):
        q=s.on(v,x,y,lift)
        if q: s.buckle(q[0],q[1],np.array([tilt,0,1.]),s.px(w),s.px(h),mat,r)
    def lace(s,v,L,R,mat,eye=None,w=2.4):
        if eye is not None:
            for a in L+R:
                q=s.on(v,a[0],a[1],.002)
                if q: s.disc('Eyelet',q[0],q[1],.003,eye,.002,.5,None,12)
        for i in range(len(L)-1):
            for a,b in((L[i],R[i+1]),(R[i],L[i+1])): s.strap('Lace',[a,((a[0]+b[0])/2,(a[1]+b[1])/2),b],w,mat,v,.0045,.8,10)
    def limb(s,p0,p1,keys,lift,n=90,tree=None):
        """line wound round a limb: keys are (0..1 along p0-p1, angle; 0 = front)"""
        p0,p1=np.array(p0,float),np.array(p1,float);ax=p1-p0;ax/=np.linalg.norm(ax);f=np.array([0,-1.,0]);f-=ax*(f@ax);f/=np.linalg.norm(f);g=np.cross(ax,f);u=np.linspace(0,1,n);k=np.linspace(0,1,len(keys));T=np.interp(u,k,[a[0] for a in keys]);A=np.radians(np.interp(u,k,[a[1] for a in keys]));P=[]
        for t,a in zip(T,A):
            c=p0+(p1-p0)*t;d=f*math.cos(a)+g*math.sin(a);r=(tree or s.tree).ray_cast(Vector(c+d*.14),Vector(-d));P.append(np.array(r[0])+d*lift if r[0] else c+d*.05)
        return smoothline(np.array(P),3)
    def footshape(s,sd,grow=.010):
        """smooth outline of one foot from above: centre line and half widths along it"""
        V=s.V[(s.V[:,2]<.06)&(s.V[:,0]*sd>0)];y0,y1=V[:,1].min(),V[:,1].max();hl=V[V[:,1]>y1-.05][:,0].mean();tl=V[(V[:,1]<y0+.07)];tl=(tl[:,0].min()+tl[:,0].max())/2;Lh=y1-y0;u=np.linspace(0,1,34);ys=y1+grow-(Lh+2.2*grow)*u;cx=hl+(tl-hl)*smooth(.05,.85,u);w=[]
        for y,c in zip(ys,cx): k=np.abs(V[:,1]-y)<.012;w.append((np.ptp(V[k][:,0])/2 if k.sum()>3 else 0))
        w=np.array(w);mw=w.max()+grow;hw=mw*np.interp(u,[0,.03,.10,.22,.42,.62,.76,.88,.96,1],[.0,.55,.76,.82,.82,.97,1.0,.86,.52,.0]);return u,ys,cx,hw
    def shoes(s,mat,name='Shoe',h=((0,.060),(.03,.108),(.10,.135),(.24,.130),(.36,.118),(.50,.092),(.64,.068),(.80,.054),(.92,.043),(1,.024)),grow=.010,base=.0,side=None):
        """shaped shoe: a last lofted from heel to toe"""
        for sd in(1,-1):
            u,ys,cx,hw=s.footshape(sd,grow);u=u[1:-1];ys,cx,hw=ys[1:-1],cx[1:-1],hw[1:-1];hh=np.interp(u,[a[0] for a in h],[a[1] for a in h]);m=26;a=np.linspace(0,np.pi,m);U=np.zeros((len(u),m,3));k=np.interp(u,[.05,.35,.7],[2.0,2.0,2.5])
            c=np.sign(np.cos(a))[None]*np.abs(np.cos(a))[None]**(2/k[:,None]);sn=np.abs(np.sin(a))[None]**(2/k[:,None]);U[...,0]=cx[:,None]+hw[:,None]*c*sd;U[...,1]=ys[:,None];U[...,2]=base+hh[:,None]*sn
            F=[(i*m+j,i*m+j+1,(i+1)*m+j+1,(i+1)*m+j) for i in range(len(u)-1) for j in range(m-1)];F=[f if sd<0 else f[::-1] for f in F];V=U.reshape(-1,3);n0=len(V);V=np.r_[V,[U[0].mean(0)+[0,.004,-hh[0]*.2],U[-1].mean(0)-[0,.004,hh[-1]*.2]]]
            for i,q in((0,n0),(len(u)-1,n0+1)):
                for j in range(m-1): f=(i*m+j,i*m+j+1,q);F.append(f if (i>0)==(sd<0) else f[::-1])
            N=normals(V,F);F=F if (N[:,2].mean()>0) else [f[::-1] for f in F];s.add(name,V,F,mat,0,sub=1,side=side or (lambda p:np.ones(len(p))),sc=(.55,.8));s.cover(V,F)
    def soles(s,mat,top=.012,down=.022,heel=0.,grow=.012,name='Sole'):
        """a welted sole under each shoe, with a heel block"""
        for sd in(1,-1):
            u,ys,cx,hw=s.footshape(sd,grow);P=np.r_[np.c_[cx+hw,ys],np.c_[cx-hw,ys][::-1][1:-1]];m=len(P);c=P.mean(0);ln=[]
            for z,g in((top,-.004),(top-.003,0),(-down+.003,0),(-down,-.003)): d=np.linalg.norm(P-c,axis=1)[:,None];ln.append(np.c_[c+(P-c)*(1+g/d),np.full(m,z)])
            V=np.concatenate(ln);F=[(i*m+j,i*m+(j+1)%m,(i+1)*m+(j+1)%m,(i+1)*m+j) for i in range(3) for j in range(m)]+[tuple(range(m))[::-1],tuple(3*m+j for j in range(m))];s.solid(name,V,F,mat)
            if heel:
                k=u<.30;Q=np.r_[np.c_[cx[k]+hw[k],ys[k]],np.c_[cx[k]-hw[k],ys[k]][::-1][:-1]];m=len(Q);q=Q.mean(0);V=np.concatenate([np.c_[Q,np.full(m,-down+.002)],np.c_[q+(Q-q)*.96,np.full(m,-down-heel)]]);F=[(i,(i+1)%m,m+(i+1)%m,m+i) for i in range(m)]+[tuple(range(m))[::-1],tuple(m+i for i in range(m))];s.solid(name+'Heel',V,F,mat)
        s.G['FLOOR']=down+heel
def normals(U,F):
    N=np.zeros_like(U);q=np.array([a if len(a)==4 else (a[0],a[1],a[2],a[2]) for a in F]);n=np.cross(U[q[:,2]]-U[q[:,0]],U[q[:,3]]-U[q[:,1]])
    for k in range(4): np.add.at(N,q[:,k],n)
    return N/(np.linalg.norm(N,axis=1)[:,None]+1e-12)
def rims(F):
    c={}
    for a in F:
        for i in range(len(a)): e=(a[i],a[(i+1)%len(a)]);k=(min(e),max(e));c[k]=c.get(k,0)+1
    return sorted({i for k,v in c.items() if v==1 for i in k})
def loops(F):
    c={}
    for a in F:
        for i in range(len(a)): e=(a[i],a[(i+1)%len(a)]);k=(min(e),max(e));c.setdefault(k,[]).append(e)
    nx={}
    for v in c.values():
        if len(v)==1: nx.setdefault(v[0][0],[]).append(v[0][1])
    out=[]
    while nx:
        a=next(iter(nx));lp=[a];
        while lp[-1] in nx:
            b=nx[lp[-1]].pop()
            if not nx[lp[-1]]: del nx[lp[-1]]
            if b==lp[0]: break
            lp.append(b)
        if len(lp)>7: out.append(np.array(lp))
    return out
def smoothline(P,it=3,closed=False):
    P=P.copy()
    for _ in range(it):
        if closed: P=.25*np.roll(P,1,0)+.5*P+.25*np.roll(P,-1,0)
        elif len(P)>2: P[1:-1]=.25*P[:-2]+.5*P[1:-1]+.25*P[2:]
    return P
def mir(P,c): P=[tuple(p) for p in P];return P+[(2*c-x,y) for x,y in P[::-1]]
