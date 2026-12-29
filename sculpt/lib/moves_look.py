"""Pictures of the moving light mesh: many small ones on a sheet."""
import bpy,numpy as np,math,os,subprocess
import look as L,sdf as S
FONT=next((q for q in('/System/Library/Fonts/Helvetica.ttc','C:/Windows/Fonts/arial.ttf','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf') if __import__('os').path.exists(q)),'')
class Show:
    def __init__(s,js,P,spp=20,tex=None):
        """P: light pieces (name, v, f, c, material). One object for every material"""
        js=dict(js);js.pop('pictures',None);s.js=js;L.studio(js,spp);s.O=[];at=0;s.at=[]
        for p in P: s.at.append(at);at+=len(p['v'])
        if tex: # the pictures of the finished file
            tm=baked(tex,js)
        for k in(['all'] if tex else dict.fromkeys(p['material'] for p in P)):
            g=[i for i,p in enumerate(P) if tex or p['material']==k];v=np.concatenate([P[i]['v'] for i in g]);c=np.concatenate([P[i]['c'] for i in g]);ix=np.concatenate([np.arange(len(P[i]['v']))+s.at[i] for i in g]);f=[];n=0
            for i in g: f.append(P[i]['f']+n);n+=len(P[i]['v'])
            f=np.concatenate(f);me=bpy.data.meshes.new(k);me.vertices.add(len(v));me.vertices.foreach_set('co',v.astype(np.float32).ravel());me.loops.add(f.size);me.loops.foreach_set('vertex_index',f.ravel().astype(np.int32));me.polygons.add(len(f));me.polygons.foreach_set('loop_start',np.arange(len(f),dtype=np.int32)*3);me.update(calc_edges=True);a=me.color_attributes.new('Col','FLOAT_COLOR','POINT');a.data.foreach_set('color',(c if c.shape[1]==4 else np.c_[c,np.ones(len(c))]).astype(np.float32).ravel());r=me.attributes.new('Rest','FLOAT_VECTOR','POINT');r.data.foreach_set('vector',v.astype(np.float32).ravel());me.polygons.foreach_set('use_smooth',np.ones(len(f),bool));me.materials.append(tm if tex else L.material(k,js['materials'].get(k,dict(like='plain',colour='#ff00ff')),js)[0]);tex and uvs(me,f,np.concatenate([P[i]['uv'] for i in g]));o=bpy.data.objects.new(k,me);bpy.context.scene.collection.objects.link(o);s.O.append((me,ix))
        fl=bpy.data.meshes.new('floor');q=200.;fl.from_pydata([(-q,-q,0),(q,-q,0),(q,q,0),(-q,q,0)],[],[(0,1,2,3)]);m=bpy.data.materials.new('floor');m.use_nodes=True;m.node_tree.nodes['Principled BSDF'].inputs[0].default_value=(.42,.42,.43,1);fl.materials.append(m);o=bpy.data.objects.new('floor',fl);bpy.context.scene.collection.objects.link(o);s.floor=o
    def put(s,v):
        for me,ix in s.O: me.vertices.foreach_set('co',v[ix].astype(np.float32).ravel());me.update()
    def shot(s,p,az,c,size,px=420,el=6,asp=.8): L.photo(p,az,c,size,px,el,asp);return p
def uvs(me,f,uv): u=me.uv_layers.new(name='UV');u.data.foreach_set('uv',uv[f.ravel()].astype(np.float32).ravel())
def baked(tex,js):
    m=bpy.data.materials.new('baked');m.use_nodes=True;N=m.node_tree.nodes;K=m.node_tree.links;b=N['Principled BSDF'];O=N['Material Output'];T={}
    for k,p in tex.items(): t=N.new('ShaderNodeTexImage');t.image=bpy.data.images.load(p);t.image.colorspace_settings.name='sRGB' if k=='colour' else 'Non-Color';T[k]=t
    K.new(T['colour'].outputs[0],b.inputs['Base Color']);q=N.new('ShaderNodeSeparateColor');K.new(T['surface'].outputs[0],q.inputs[0]);K.new(q.outputs[1],b.inputs['Roughness']);K.new(q.outputs[2],b.inputs['Metallic']);z=N.new('ShaderNodeMath');z.operation='MULTIPLY';z.inputs[1].default_value=.5/(1-js.get('glow',.5)) if js.get('light')=='flat' else .5;K.new(q.outputs[0],z.inputs[0]);K.new(z.outputs[0],b.inputs['Specular IOR Level']);n=N.new('ShaderNodeNormalMap');K.new(T['normal'].outputs[0],n.inputs['Color']);K.new(n.outputs[0],b.inputs['Normal'])
    if js.get('light')=='flat': E=N.new('ShaderNodeEmission');K.new(T['colour'].outputs[0],E.inputs[0]);x=N.new('ShaderNodeMixShader');x.inputs[0].default_value=js.get('glow',.5);K.new(b.outputs[0],x.inputs[1]);K.new(E.outputs[0],x.inputs[2]);K.new(x.outputs[0],O.inputs[0])
    return m
def sheet(R,out,texts=None):
    """rows of pictures -> one picture"""
    a=['magick',*(['-font',FONT] if FONT else [])]
    for i,r in enumerate(R):
        a.append('(')
        for j,p in enumerate(r): a+=['(',p]+(['-gravity','north','-pointsize','17','-fill','#222','-annotate','+0+4',texts[i][j]] if texts and texts[i][j] else [])+[')']
        a+=['+append',')']
    subprocess.run(a+['-append','-quality','90',out],check=True)
def bonespic(p,out,B,c,size,px,asp,side,names=()):
    """draws the bones over a straight picture (front or side)"""
    k=px/size if asp<=1 else px*asp/(size*asp);w=int(px*asp);X=lambda q:((q[0] if not side else q[1])-(c[0] if not side else c[1]))*k*(1)+w/2;Y=lambda q:px/2-(q[2]-c[2])*k;d=[]
    for b in B:
        if b.parent is None: continue
        col='#ffd400' if ' L' in b.name else '#00d0ff' if ' R' in b.name else '#ff3030'
        d+=['-stroke',col,'-strokewidth','2.5','-draw',f'line {X(b.a):.1f},{Y(b.a):.1f} {X(b.b):.1f},{Y(b.b):.1f}','-stroke','#000','-strokewidth','1','-fill',col,'-draw',f'circle {X(b.a):.1f},{Y(b.a):.1f} {X(b.a)+4:.1f},{Y(b.a):.1f}']
    d+=['-stroke','none','-fill','#fff','-undercolor','#0009','-pointsize','15']
    for n,q in names: d+=['-draw',f'text {X(q)+8:.1f},{Y(q)-4:.1f} "{n}"']
    subprocess.run(['magick',*(['-font',FONT] if FONT else []),p]+d+[out],check=True)
