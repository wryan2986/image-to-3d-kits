"""the scene as one GLB for game engines: every thing once, with its colours (and its fine relief) baked into pictures, placed as often as the scene has it"""
import bpy,os,math,time
import numpy as np
from mathutils import Matrix,Vector
A=np.array
def srgb(c): c=np.clip(c,0,1);return np.where(c<=.0031308,c*12.92,1.055*c**(1/2.4)-.055)
def image(name,a):
    """h x w x 3 painted colours, row 0 at the bottom"""
    h,w=a.shape[:2];i=bpy.data.images.new(name,w,h);i.pixels.foreach_set(np.dstack([a,np.ones((h,w))]).astype(np.float32).ravel());i.pack();return i
def plain(name,col,nor=None,rough=.85):
    m=bpy.data.materials.new(name);m.use_nodes=True;N=m.node_tree;b=N.nodes['Principled BSDF'];b.inputs['Roughness'].default_value=rough;b.inputs['Specular IOR Level'].default_value=.3
    t=N.nodes.new('ShaderNodeTexImage');t.image=col;N.links.new(t.outputs[0],b.inputs['Base Color'])
    if nor: t=N.nodes.new('ShaderNodeTexImage');t.image=nor;k=N.nodes.new('ShaderNodeNormalMap');N.links.new(t.outputs[0],k.inputs['Color']);N.links.new(k.outputs[0],b.inputs['Normal'])
    return m
def only(o):
    bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
def bake(o,size,relief):
    S=bpy.context.scene;out=[]
    for kind in ('EMIT','NORMAL') if relief else ('EMIT',):
        im=bpy.data.images.new(f'{o.name} {kind.lower()}',size,size,float_buffer=False)
        if kind=='NORMAL': im.colorspace_settings.name='Non-Color'
        undo=[]
        for sl in o.material_slots:
            m=sl.material
            if m is None: continue
            m.use_nodes=True;T=m.node_tree;n=T.nodes.new('ShaderNodeTexImage');n.image=im;T.nodes.active=n;undo.append((T,n,None,None))
            if kind=='EMIT':
                u=next((x for x in T.nodes if x.type=='OUTPUT_MATERIAL' and x.is_active_output),None);p=next((x for x in T.nodes if x.type=='BSDF_PRINCIPLED'),None)
                if not u: continue
                was=u.inputs[0].links[0].from_socket if u.inputs[0].links else None;e=T.nodes.new('ShaderNodeEmission')
                if p:
                    i=p.inputs['Base Color']
                    if i.links: T.links.new(i.links[0].from_socket,e.inputs[0])
                    else: e.inputs[0].default_value=i.default_value
                    g=p.inputs['Emission Color']
                    if not i.links and p.inputs['Emission Strength'].default_value>.5 and not g.links: e.inputs[0].default_value=g.default_value
                T.links.new(e.outputs[0],u.inputs[0]);undo[-1]=(T,n,e,(was,u.inputs[0]))
        S.cycles.samples=8 if kind=='EMIT' else 4;bpy.ops.object.bake(type=kind,margin=8,use_clear=True)
        for T,n,e,w in undo:
            T.nodes.remove(n)
            if e:
                T.nodes.remove(e)
                if w[0]: T.links.new(*w)
        out.append(im)
    return out
def export(d,J,K,opt):
    t0=time.time();f=d+'/scene.blend'
    if not os.path.exists(f): K.say(f'STOP: no scene.blend. First: ./kit build {os.path.basename(d)} good');return
    bpy.ops.wm.open_mainfile(filepath=f);S=bpy.context.scene;S.cycles.use_denoising=False
    big=[int(a) for a in opt if a.isdigit()];top=big[0] if big else 2048
    E=sorted([o for o in S.objects if o.type=='EMPTY' and o.name[:2].isdigit()],key=lambda o:o.name);done={};keep=[];faces=0
    for e in E:
        k=e.name.split(' ',1)[1].split('.')[0]
        if k not in done:
            C=[o for o in e.children if o.type=='MESH'];N=[]
            for o in C: # everything of this thing as one mesh, in the thing's own frame
                q=o.copy();q.data=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()));q.modifiers.clear();q.parent=None;q.matrix_world=e.matrix_world.inverted()@o.matrix_world;S.collection.objects.link(q);N.append(q)
            if not N: continue
            carved=bool(J['things'].get(k,{}).get('carve'));bpy.ops.object.select_all(action='DESELECT');[q.select_set(True) for q in N];bpy.context.view_layer.objects.active=N[0]
            if len(N)>1: bpy.ops.object.join()
            o=bpy.context.view_layer.objects.active;o.name=k;o.data.name=k;bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
            if not carved: # a second map of the skin; the first one drives the grain of the materials
                u=o.data.uv_layers.new(name='baked');
                if u is None: K.say(f'LOOK {k}: no room for a map');continue
                o.data.uv_layers.active=u;bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(angle_limit=math.radians(66),island_margin=.002);bpy.ops.object.mode_set(mode='OBJECT')
            big_=max(o.dimensions)*e.scale.x;size=top if big_>2.5 else max(512,top//2)
            if carved and len(o.data.polygons)>3000: g=o.modifiers.new('light','DECIMATE');g.ratio=.5 if big_>2.5 else .22;bpy.ops.object.modifier_apply(modifier='light')
            for q in S.objects: q.hide_render=q is not o
            im=bake(o,size,not carved);m=plain(k,*im)
            for u in [u.name for u in o.data.uv_layers if not carved and u.name!='baked']: o.data.uv_layers.remove(o.data.uv_layers[u])
            for a in [a.name for a in o.data.color_attributes]: o.data.color_attributes.remove(o.data.color_attributes[a])
            o.data.materials.clear();o.data.materials.append(m);o.data.polygons.foreach_set('material_index',np.zeros(len(o.data.polygons),np.int32));o.data.calc_loop_triangles();done[k]=(o,len(o.data.loop_triangles));K.say(f'{k}: {done[k][1]} triangles, {size} points')
        o,n=done[k];q=bpy.data.objects.new(e.name,o.data);S.collection.objects.link(q);q.matrix_world=e.matrix_world.copy();keep.append(q);faces+=n
    # the ground: a light mesh with its colours as a picture
    for g in [o for o in S.objects if o.type=='MESH' and o.name.startswith('Ground')]:
        me=g.data;v=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',v);v=v.reshape(-1,3);c=np.empty(len(v)*4,np.float32);me.color_attributes['Col'].data.foreach_get('color',c);c=c.reshape(-1,4)[:,:3];nx=1+int(np.argmax(np.diff(v[:,1])!=0)) if len(v)>4 else 2;ny=len(v)//nx
        if len(v)<=4 or nx*ny!=len(v): keep.append(g);continue
        V=v.reshape(ny,nx,3);H=c.reshape(ny,nx,3);s=max(1,round(nx/160));jx=np.unique(np.r_[np.arange(0,nx,s),nx-1]);jy=np.unique(np.r_[np.arange(0,ny,s),ny-1]);W=V[np.ix_(jy,jx)];a,b=W.shape[:2];i=np.arange(a*b).reshape(a,b);F=np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4)
        T=max(top,4096);fy=np.clip((np.arange(T)+.5)/T*ny-.5,0,ny-1);fx=np.clip((np.arange(T)+.5)/T*nx-.5,0,nx-1);y0=np.minimum(fy.astype(int),ny-2);x0=np.minimum(fx.astype(int),nx-2);ty=(fy-y0)[:,None,None];tx=(fx-x0)[None,:,None];q=lambda a,b:H[np.ix_(y0+a,x0+b)];G=(q(0,0)*(1-tx)+q(0,1)*tx)*(1-ty)+(q(1,0)*(1-tx)+q(1,1)*tx)*ty;im=image('ground',srgb(G))
        me=bpy.data.meshes.new('ground');me.from_pydata(W.reshape(-1,3).tolist(),[],F.tolist());u=me.uv_layers.new(name='baked');uv=np.stack(np.meshgrid(jx/(nx-1),jy/(ny-1)),-1).reshape(-1,2);u.data.foreach_set('uv',uv[F.ravel()].astype(np.float32).ravel());me.polygons.foreach_set('use_smooth',np.ones(len(F),bool));me.materials.append(plain('ground',im,rough=.95));o=bpy.data.objects.new('ground',me);S.collection.objects.link(o);keep.append(o);faces+=2*len(F)
    P=[o for o in S.objects if o.type=='MESH' and o.name.startswith('Pebble')]
    if P: only(P[0]);[p.select_set(True) for p in P];bpy.ops.object.join();P[0].name='pebbles';keep.append(P[0]);faces+=len(P[0].data.polygons)
    for n in ('Grass','Flowers'):
        o=bpy.data.objects.get(n)
        if not o: continue
        if n=='Grass':
            if 'nograss' in opt: continue
            me=o.data;v=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',v);v=v.reshape(-1,3,3);c=np.empty(len(me.vertices)*4,np.float32);me.color_attributes['Col'].data.foreach_get('color',c);c=c.reshape(-1,3,4);r=np.random.default_rng(1).random(len(v))<min(1,60000/len(v));v,c=v[r].reshape(-1,3),c[r].reshape(-1,4);me=bpy.data.meshes.new('grass');me.from_pydata(v.tolist(),[],np.arange(len(v)).reshape(-1,3).tolist());me.color_attributes.new('Col','BYTE_COLOR','POINT').data.foreach_set('color',c.ravel());m=bpy.data.materials.new('grass');m.use_nodes=True;m.use_backface_culling=False;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Roughness'].default_value=1;x=m.node_tree.nodes.new('ShaderNodeVertexColor');x.layer_name='Col';m.node_tree.links.new(x.outputs[0],b.inputs['Base Color']);me.materials.append(m);me.normals_split_custom_set_from_vertices(np.tile([0,0,1.],(len(v),1)).tolist());o=bpy.data.objects.new('grass',me);S.collection.objects.link(o)
        keep.append(o);o.data.calc_loop_triangles();faces+=len(o.data.loop_triangles)
    bpy.ops.object.select_all(action='DESELECT')
    for o in keep: o.hide_render=False;o.hide_set(False);o.select_set(True)
    out=d+f'/{os.path.basename(d)}.glb';bpy.ops.export_scene.gltf(filepath=out,export_format='GLB',use_selection=True,export_image_format='JPEG',export_jpeg_quality=88,export_animations=False,export_cameras=False,export_lights=False,export_vertex_color='ACTIVE',export_apply=False)
    K.say(f'{out.split("/work/")[1]}: {os.path.getsize(out)/1e6:.1f} MB, {len(done)} things placed {len(E)} times, {faces} triangles in all, {time.time()-t0:.0f} s')
