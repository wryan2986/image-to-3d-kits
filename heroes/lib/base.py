import bpy,gzip,numpy as np,glob,os,math,json
from mathutils import Vector
import os as _os;D=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))+'/mpfb/'
def read_obj():
    v=[];vt=[];f=[];g=''
    for l in open(D+'3dobjs/base.obj'):
        p=l.split()
        if not p: continue
        if p[0]=='v': v.append([float(x) for x in p[1:4]])
        elif p[0]=='vt': vt.append([float(x) for x in p[1:3]])
        elif p[0]=='g': g=p[1]
        elif p[0]=='f':
            c=[q.split('/') for q in p[1:]]
            f.append((g,[int(q[0])-1 for q in c],[int(q[1])-1 for q in c]))
    return np.array(v),np.array(vt),f
_idx={}
for p in glob.glob(D+'targets/**/*.target.gz',recursive=True): _idx.setdefault(os.path.basename(p)[:-10],p)
def target(n):
    i=[];d=[]
    for l in gzip.open(_idx[n],'rt'):
        if l.startswith('#') or not l.strip(): continue
        p=l.split();i.append(int(p[0]));d.append([float(x) for x in p[1:4]])
    return np.array(i,int),np.array(d).reshape(-1,3)
def shape(params):
    v,vt,f=read_obj()
    for n,w in params.items():
        for nn in ([n] if n in _idx else ['l-'+n,'r-'+n]):
            i,d=target(nn); np.add.at(v,i,d*w)
    # MakeHuman: decimetres, Y up, faces +Z. Blender: metres, Z up, faces -Y
    g=v[[i for a,q,_ in f if a=='joint-ground' for i in q]][:,1].mean() if any(a=='joint-ground' for a,_,_ in f) else v[:13380,1].min()
    o=np.stack([v[:,0],-v[:,2],v[:,1]-v[:13380,1].min()],1)*.1
    return o,vt,f
def mesh(name,o,vt,f,groups,sub=2,smooth=True):
    q=[(a,b) for g,a,b in f if g in groups]
    used=sorted({i for a,_ in q for i in a});m={k:n for n,k in enumerate(used)}
    me=bpy.data.meshes.new(name);me.from_pydata([tuple(o[i]) for i in used],[],[[m[i] for i in a] for a,_ in q])
    uv=me.uv_layers.new(name='UVMap');uv.data.foreach_set('uv',np.array([vt[i] for _,b in q for i in b]).ravel())
    at=me.attributes.new('src','INT','POINT');at.data.foreach_set('value',used)
    me.shade_smooth();ob=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(ob)
    if sub: s=ob.modifiers.new('s','SUBSURF');s.levels=sub;s.render_levels=sub
    return ob
