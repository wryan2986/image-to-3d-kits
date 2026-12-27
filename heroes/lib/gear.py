# solid props read straight from the painted gear sheet: slabs (swords, shields, banners), lofts (lantern, falcon, bell, arm), turned poles
import bpy,numpy as np,math,ref
from skin2 import fblur,sample,save,smooth
from dress import normals
def frame(p,z,x=(1,0,0)):
    """matrix whose third axis is z and whose first leans towards x; origin p"""
    z=np.array(z,float);z/=np.linalg.norm(z);x=np.array(x,float);x-=z*(x@z);x/=np.linalg.norm(x);M=np.eye(4);M[:3,0]=x;M[:3,1]=np.cross(z,x);M[:3,2]=z;M[:3,3]=p;return M
def biggest(M):
    """the largest connected patch, so bits of neighbouring drawings are left out"""
    from collections import deque
    L=np.zeros(M.shape,int);k=0;sz=[0]
    for y,x in zip(*np.where(M)):
        if L[y,x]: continue
        k+=1;q=deque([(y,x)]);L[y,x]=k;c=0
        while q:
            a,b=q.popleft();c+=1
            for i,j in((a+1,b),(a-1,b),(a,b+1),(a,b-1)):
                if 0<=i<M.shape[0] and 0<=j<M.shape[1] and M[i,j] and not L[i,j]: L[i,j]=k;q.append((i,j))
        sz.append(c)
    return L==int(np.argmax(sz)) if k else M
def grip(G,s):
    """middle of the closed fist and the direction from little finger to index finger"""
    P=G['PJ'];c=np.mean([P[f'{f}_02_{s}'] for f in('index','middle','ring','pinky')]+[P[f'{f}_02_{s}.tail'] for f in('index','middle','ring','pinky')]+[P[f'middle_01_{s}'],P[f'ring_01_{s}']],0);a=P[f'index_02_{s}']-P[f'pinky_02_{s}'];return c,a/np.linalg.norm(a)
class Gear:
    def __init__(s,D,G,n=6):
        s.D,s.G,s.h,s.n=D,G,G['h'],n;im=s.im=ref.sheet(s.h,n);s.M=ref.mask(im).astype(np.float32);m=fblur(s.M,1.2)>.93;w=m.astype(np.float32);r=np.zeros_like(im)
        for sg in(40,12,4): ww=fblur(w,sg)[...,None];a=np.clip(ww*5,0,1);r=r*(1-a)+fblur(im*w[...,None],sg)/np.maximum(ww,1e-3)*a
        F=np.where(m[...,None],im,r);H,W=w.shape;k=2;Y,X=np.mgrid[0:H*k,0:W*k].astype(np.float32);U=sample(F,(X+.5)/k-.5,(Y+.5)/k-.5);U=np.clip(U+.8*(U-fblur(U,1.8)),0,1);s.tex=save(U,f"{G['OUT']}gear{n}.png");L=F@np.array([.3,.59,.11],np.float32);s.rl=save(sample(np.clip(.5+(fblur(L,.6)-fblur(L,6))*1.2*w,0,1),(X+.5)/k-.5,(Y+.5)/k-.5)[...,0],f"{G['OUT']}gear{n}r.png");s.sz=(W,H);s.sm=fblur(s.M,1.);s.gy,s.gx=np.gradient(s.sm)
    def mat(s,name,rough=.45,metal=0.,bump=.5,glow=0.,tint=1.,sat=1.):
        m=bpy.data.materials.new(name);m.use_nodes=True;n=m.node_tree.nodes;L=m.node_tree.links;b=n['Principled BSDF'];t=n.new('ShaderNodeTexImage');t.image=bpy.data.images.load(s.tex,check_existing=True);t.extension='EXTEND';hs=n.new('ShaderNodeHueSaturation');hs.inputs['Saturation'].default_value=sat;hs.inputs['Value'].default_value=tint;L.new(t.outputs[0],hs.inputs['Color']);L.new(hs.outputs[0],b.inputs['Base Color']);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal;r=n.new('ShaderNodeTexImage');r.image=bpy.data.images.load(s.rl,check_existing=True);r.image.colorspace_settings.name='Non-Color';u=n.new('ShaderNodeBump');u.inputs['Strength'].default_value=bump;u.inputs['Distance'].default_value=.006;L.new(r.outputs[0],u.inputs['Height']);L.new(u.outputs[0],b.inputs['Normal'])
        if glow:
            sp=n.new('ShaderNodeSeparateColor');sp.mode='HSV';L.new(t.outputs[0],sp.inputs[0]);a=n.new('ShaderNodeMapRange');a.inputs[1].default_value=.45;a.inputs[2].default_value=.75;L.new(sp.outputs[2],a.inputs[0]);q=n.new('ShaderNodeMapRange');q.inputs[1].default_value=.55;q.inputs[2].default_value=.75;L.new(sp.outputs[1],q.inputs[0]);x=n.new('ShaderNodeMath');x.operation='MULTIPLY';L.new(a.outputs[0],x.inputs[0]);L.new(q.outputs[0],x.inputs[1]);y=n.new('ShaderNodeMath');y.operation='MULTIPLY';y.inputs[1].default_value=glow;L.new(x.outputs[0],y.inputs[0]);L.new(y.outputs[0],b.inputs['Emission Strength']);L.new(t.outputs[0],b.inputs['Emission Color'])
        return m
    def put(s,name,V,F,uv,mat,M,sub=0,flat=False,only=None):
        V=np.asarray(V)@M[:3,:3].T+M[:3,3]
        if only: V=s.G['MOVE'](V,only) if s.G['MOVE'] else V
        me=bpy.data.meshes.new(name);me.from_pydata([tuple(x) for x in V],[],[tuple(int(i) for i in a) for a in F]);li=np.empty(len(me.loops),np.int32);me.loops.foreach_get('vertex_index',li);u=me.uv_layers.new(name='UV');u.data.foreach_set('uv',np.stack([uv[li,0]/s.sz[0],1-uv[li,1]/s.sz[1]],1).astype(np.float32).ravel());me.materials.append(mat);ob=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(ob)
        if not flat: me.shade_smooth()
        if sub: q=ob.modifiers.new('s','SUBSURF');q.levels=sub;q.render_levels=sub
        s.D.parts.append(ob);return ob
    def slab(s,name,rect,height,depth,mat,M,edge=6.,step=2.,back=None,pw=.5,bend=None,org=(.5,1.),only=None,hgt=None):
        """anything flat: outline and picture from the sheet, thickness rounding off towards the edge. rect in sheet px (x0,y0,x1,y1); origin at org of it; back: rect of the rear view"""
        x0,y0,x1,y1=rect;xs=np.arange(x0-step,x1+step*1.01,step);ys=np.arange(y0-step,y1+step*1.01,step);X,Y=np.meshgrid(xs,ys);v=sample(s.sm,X,Y)[...,0]*((X>=x0-1)&(X<=x1+1)&(Y>=y0-1)&(Y<=y1+1));ins=v>.5;ny,nx=X.shape;ins=biggest(ins);c=ins[:-1,:-1].astype(int)+ins[1:,:-1]+ins[:-1,1:]+ins[1:,1:];qy,qx=np.where(c>=2);ix=lambda a,b:a*nx+b;F=np.stack([ix(qy,qx),ix(qy+1,qx),ix(qy+1,qx+1),ix(qy,qx+1)],1);use,inv=np.unique(F,return_inverse=True);F=inv.reshape(F.shape);p=np.stack([X.ravel()[use],Y.ravel()[use]],1);cnt={}
        for a in F:
            for i in range(4): e=(a[i],a[(i+1)%4]);k=(min(e),max(e));cnt.setdefault(k,[]).append(e)
        be=[v_[0] for v_ in cnt.values() if len(v_)==1];rim=np.unique(np.array(be))
        for _ in range(6): q=p[rim];d=sample(s.sm,q[:,0],q[:,1])[:,0];g=np.stack([sample(s.gx,q[:,0],q[:,1])[:,0],sample(s.gy,q[:,0],q[:,1])[:,0]],1);l=(g**2).sum(1)+1e-3;p[rim]=q+np.clip(g*((.5-d)/l)[:,None],-1.5,1.5)
        from mathutils.kdtree import KDTree
        kd=KDTree(len(rim));[kd.insert((p[i,0],p[i,1],0),i) for i in rim];kd.balance();e=np.array([kd.find((a[0],a[1],0))[2] for a in p]);t=np.clip(e/edge,0,1)**pw*depth/2
        if hgt is not None: t=t+hgt(p)
        k=height/(y1-y0);ox,oy=x0+(x1-x0)*org[0],y0+(y1-y0)*org[1];n=len(p);bx=lambda P:P if bend is None else bend(P);A=np.stack([(p[:,0]-ox)*k,-t,(oy-p[:,1])*k],1);B=A.copy();B[:,1]=t if hgt is None else depth/2;V=np.r_[bx(A),bx(B)];uv=p.copy()
        if back is not None: a0,b0,a1,b1=back;ub=np.stack([a1-(p[:,0]-x0)/(x1-x0)*(a1-a0),b0+(p[:,1]-y0)/(y1-y0)*(b1-b0)],1)
        else: ub=p.copy()
        FF=[tuple(a) for a in F]+[tuple(a[::-1]+n) for a in F]+[(b,a,a+n,b+n) for a,b in be];return s.put(name,V,FF,np.r_[uv,ub],mat,M,only=only)
    def rows(s,rect):
        x0,y0,x1,y1=[int(a) for a in rect];W=[]
        for y in range(y0,y1):
            R=np.where(s.M[y,x0:x1]>.5)[0];W.append((x0+R[0],x0+R[-1]+1) if len(R) else (np.nan,np.nan))
        W=np.array(W,float);i=np.arange(len(W));g=~np.isnan(W[:,0]);return np.stack([np.interp(i,i[g],W[g,k]) for k in(0,1)],1)
    def loft(s,name,rect,height,mat,M,side=None,sides=32,sect=None,step=3,depth=1.,sq=2.,smooth_=2,flat=False,sub=0,bend=None,sflip=1,only=None,uvin=.92,org=1.,keep=None,W=None):
        """round things: widths from the front view, depth from the side view (or the same)"""
        W=s.rows(rect) if W is None else np.stack([np.interp(np.arange(int(rect[1]),int(rect[3])),W[0],W[k]) for k in(1,2)],1);n=len(W);S=None
        if keep is not None: W=keep(W,np.arange(n)/n)
        if side is not None: S=s.rows(side);S=np.stack([np.interp(np.linspace(0,1,n),np.linspace(0,1,len(S)),S[:,k]) for k in(0,1)],1)
        ker=np.hanning(2*smooth_+3)[1:-1];ker/=ker.sum();f=lambda A:np.stack([np.convolve(np.pad(A[:,k],smooth_,'edge'),ker,'valid') for k in(0,1)],1);W=f(W);S=f(S) if S is not None else None;rr=np.unique(np.r_[np.arange(0,n,step),n-1]);k=height/n;cx=(rect[0]+rect[2])/2 if sect is None or sect=='mid' else None;cx=np.median(W.mean(1));V=[];uv=[];uvs=[];a=np.arange(sides)/sides*2*np.pi
        for i in rr:
            c,w=W[i].mean(),(W[i,1]-W[i,0])/2;sn,cs=np.sin(a),-np.cos(a)
            if sect and callable(sect) and sect(i/n)=='hex': b=(a+np.pi/6)%(np.pi/3)-np.pi/6;r=math.cos(math.pi/6)/np.cos(b);r=r
            else: r=(np.abs(sn)**sq+np.abs(cs)**sq)**(-1/sq)
            if S is None: dy,dc=w*depth,0
            else: dy=(S[i,1]-S[i,0])/2;dc=(S[i].mean()-np.median(S.mean(1)))*sflip
            V+=[((c-cx+w*r_*x)*k,(dc+dy*r_*y)*k,(n*org-i)*k) for r_,x,y in zip(r,sn,cs)];uv+=[(c+w*uvin*r_*x,rect[1]+i) for r_,x in zip(r,sn)]
        V=np.array(V);uv=np.array(uv)
        if bend: V=bend(V)
        m=len(rr);F=[(i*sides+j,(i+1)*sides+j,(i+1)*sides+(j+1)%sides,i*sides+(j+1)%sides) for i in range(m-1) for j in range(sides)]+[tuple(range(sides)),tuple((m-1)*sides+j for j in range(sides))[::-1]]
        ob=s.put(name,V,F,uv,mat,M,sub=sub,flat=flat,only=only)
        if flat: ob.data.set_sharp_from_angle(angle=.5)
        return ob
    def bird(s,name,fr,sd,height,mat,M,sides=40,step=4,belly=.62):
        """perched falcon: widths from the front view, depth from the side view, each side painted from the view that shows it"""
        W=s.rows(fr);S=s.rows(sd);n=len(W);S=np.stack([np.interp(np.linspace(0,1,n),np.linspace(0,1,len(S)),S[:,k]) for k in(0,1)],1);i0=int(belly*n);i1=n-1;j=np.arange(i0,n);lead=S[i0,0]+(S[i1,1]-14-S[i0,0])*((j-i0)/(i1-i0))**1.1;S[i0:,0]=np.maximum(S[i0:,0],lead);w0=W[i0,1]-W[i0,0];lim=np.interp(j,[i0,i1],[w0,W[i1-3,1]-W[i1-3,0]]);c=W[i0:].mean(1);W[i0:]=np.stack([c-lim/2,c+lim/2],1)
        ker=np.hanning(9)[1:-1];ker/=ker.sum();f=lambda A:np.stack([np.convolve(np.pad(A[:,k],3,'edge'),ker,'valid') for k in(0,1)],1);W,S=f(W),f(S);rr=np.unique(np.r_[np.arange(0,n,step),n-1]);k=height/n;cx=np.median(W.mean(1));cs_=np.median(S.mean(1));a=np.arange(sides)/sides*2*np.pi;V=[];uf=[];us=[]
        for i in rr:
            c,w=W[i].mean(),(W[i,1]-W[i,0])/2;d,e=S[i].mean(),(S[i,1]-S[i,0])/2;sn,cs=np.sin(a),-np.cos(a);V+=[((c-cx+w*x)*k,(d-cs_+e*y)*k,(n-i)*k) for x,y in zip(sn,cs)];uf+=[(c+w*.9*x,fr[1]+i) for x in sn];us+=[(d+e*.92*y,sd[1]+i*(sd[3]-sd[1])/n) for y in cs]
        m=len(rr);F=[(i*sides+j,(i+1)*sides+j,(i+1)*sides+(j+1)%sides,i*sides+(j+1)%sides) for i in range(m-1) for j in range(sides)]+[tuple(range(sides)),tuple((m-1)*sides+j for j in range(sides))[::-1]]
        ob=s.put(name,V,F,np.array(uf),mat,M,sub=1);uv=ob.data.uv_layers[0].data;us=np.array(us)
        for p in ob.data.polygons:
            if len(p.vertices)==4:
                jm=(p.vertices[0]%sides+.5)/sides*360
                if 38<jm<322:
                    for l in p.loop_indices: v=ob.data.loops[l].vertex_index;uv[l].uv=(us[v,0]/s.sz[0],1-us[v,1]/s.sz[1])
        return ob
    def box(s,name,a,b,w,d,mat,up=(0,1,0),bev=.004,uvr=None):
        """beam from a to b, w wide, d deep"""
        a,b=np.array(a,float),np.array(b,float);z=b-a;L=np.linalg.norm(z);M=frame(a,z,np.cross(up,z));V=np.array([(x*w/2,y*d/2,q*L) for q in(0,1) for x,y in((-1,-1),(1,-1),(1,1),(-1,1))])@M[:3,:3].T+a;F=[(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)];return s.D.solid(name,V,F,mat,move=False,smooth_=False,bev=bev)
    def turned(s,name,prof,mat,M,sides=28,bev=False):
        """prof: (radius,height) pairs, bottom to top"""
        a=np.arange(sides)/sides*2*np.pi;V=[(r*math.cos(t),r*math.sin(t),z) for r,z in prof for t in a];m=len(prof);F=[(i*sides+j,i*sides+(j+1)%sides,(i+1)*sides+(j+1)%sides,(i+1)*sides+j) for i in range(m-1) for j in range(sides)]+[tuple(range(sides))[::-1],tuple((m-1)*sides+j for j in range(sides))];V=np.array(V)@M[:3,:3].T+M[:3,3];ob=s.D.solid(name,V,F,mat,move=False);ob.data.set_sharp_from_angle(angle=.7);return ob
