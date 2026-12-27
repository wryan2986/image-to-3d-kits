# turns a saved character into files for the web viewer.  blender -b X.blend --python web.py -- OUTDIR NAME [size]
import bpy,numpy as np,sys,os,time
A=sys.argv[sys.argv.index('--')+1:];OUT,NAME=A[0],A[1];SZ=int(A[2]) if len(A)>2 else 4096;os.makedirs(OUT,exist_ok=True);T0=time.time();sc=bpy.context.scene;say=lambda *a:print('WEB',*a,round(time.time()-T0),flush=True)
KEEP=('Floor','Wall','Pillar','PBase')
for o in list(bpy.data.objects):
    if o.name.split('.')[0] in KEEP or o.type in('LIGHT',): bpy.data.objects.remove(o)
bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
# hair and fur: fewer, slightly wider strands
def strands(o,n,pts,wide,fn,lo_,hi_): # pts: keep one of this many points along a strand
    d=o.data;N=len(d.points);P=np.empty(N*3,np.float32);d.attributes['position'].data.foreach_get('vector',P);P=P.reshape(-1,3);R=np.empty(N,np.float32);d.attributes['radius'].data.foreach_get('value',R);a=d.attributes['Col'];m=N if a.domain=='POINT' else len(d.curves);C=np.empty(m*4,np.float32);a.data.foreach_get('color',C);C=C.reshape(-1,4)[:,:3]
    of=np.empty(len(d.curves)+1,np.int32);d.curve_offset_data.foreach_get('value',of);k=np.random.RandomState(1).permutation(len(d.curves))[:n];st,ln=of[k],of[k+1]-of[k];M=np.array(o.matrix_world)
    print('WEB points per strand',fn,np.percentile(ln,[5,25,50,75,95,100]))
    m_=np.clip(np.round(ln/pts).astype(int),lo_,hi_);m_=np.minimum(m_,np.maximum(ln,2));off=np.r_[0,np.cumsum(m_)];tot=off[-1];own=np.repeat(np.arange(len(k)),m_);kk=np.arange(tot)-off[own];f=st[own]+kk/(m_[own]-1)*(ln[own]-1);i=np.minimum(f.astype(int),(st+ln-2)[own]);u=(f-i)[:,None]
    Q=P[i]*(1-u)+P[i+1]*u;W=(R[i]*(1-u[:,0])+R[i+1]*u[:,0])*wide;Cc=C[i]*(1-u)+C[i+1]*u if a.domain=='POINT' else C[k][own];Q=Q@M[:3,:3].T+M[:3,3]
    # soft shadows: from each point look out in 14 directions and add up the strands in the way
    g=.0035;F=Q.reshape(-1,3);lo=F.min(0)-.04;S=tuple(np.ceil((F.max(0)+.04-lo)/g).astype(int));ix=((F-lo)/g).astype(int);D=np.zeros(S,np.float32);np.add.at(D,tuple(ix.T),1.);D=np.minimum(D/np.percentile(D[D>0],60),2.)
    def soft(X,r):
        for ax in range(3): c=np.cumsum(np.pad(X,[(r+1,r) if q==ax else (0,0) for q in range(3)]),ax,dtype=np.float64);X=((np.take(c,range(2*r+1,c.shape[ax]),ax)-np.take(c,range(0,c.shape[ax]-2*r-1),ax))/(2*r+1)).astype(np.float32)
        return X
    B=soft(D,1);gr=np.stack(np.gradient(soft(B,1)),-1)[tuple(ix.T)];nn=-gr/(np.linalg.norm(gr,axis=1)[:,None]+1e-9)
    dirs=[np.array(v,float)/np.linalg.norm(v) for v in ([1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1],*[(x,y,z) for x in(1,-1) for y in(1,-1) for z in(1,-1)])];ao=np.zeros(len(F),np.float32);lim=np.array(S)-1
    for v in dirs:
        q=np.zeros(len(F),np.float32)
        for st_ in (1.5,2.5,3.5,5,7,9): j=np.clip((ix+v*st_).round().astype(int),0,lim);q+=B[tuple(j.T)]
        ao+=np.exp(-q*.55)*(1+.35*v[2])
    ao/=len(dirs);ao=np.clip(ao/np.percentile(ao,93),0,1)**.62;ao=.30+.70*ao
    Cc=np.clip(Cc,0,1)**(.56 if fn=='hair' else .52)*1.06 # blender's hair shader brightens its colour, a web page does not
    dat=np.concatenate([Q,W[...,None],np.clip(Cc,0,1)*ao[...,None],nn],-1).astype(np.float32);dat.tofile(f'{OUT}/{NAME}-{fn}.bin');off.astype(np.uint32).tofile(f'{OUT}/{NAME}-{fn}.off');say(fn,dat.shape,'width mm',round(float(W.mean()*1000),3));return dict(n=len(k))
import json;info={}
for o in list(bpy.data.objects):
    if o.type=='CURVES': fn=o.name.split('.')[0].lower();info[fn]=strands(o,*((56000,2,1.6,fn,8,110) if fn=='hair' else (125000,2,1.25,fn,4,5)));bpy.data.objects.remove(o)
# plain meshes
if 'only_hair' in A: json.dump(json.load(open(f'{OUT}/{NAME}.json'))|info,open(f'{OUT}/{NAME}.json','w'));say('DONE');sys.exit()
for o in [q for q in bpy.data.objects if q.type=='MESH']:
    for m in o.modifiers:
        if m.type=='SUBSURF': m.levels=1 if len(o.data.vertices)<6000 or o.name=='Body' else 0
bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();G=dict(body=[],eyes=[],lash=[],cloth=[])
for o in [q for q in bpy.data.objects if q.type=='MESH']:
    me=bpy.data.meshes.new_from_object(o.evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg);me.transform(o.matrix_world);n=bpy.data.objects.new('W_'+o.name,me);sc.collection.objects.link(n);b=o.name.split('.')[0];G['body' if b=='Body' else 'eyes' if b=='Eyes' else 'lash' if b=='Lashes' else 'cloth'].append(n)
for o in list(bpy.data.objects):
    if not o.name.startswith('W_') and o.type!='CAMERA': bpy.data.objects.remove(o)
def pick(L):
    bpy.ops.object.select_all(action='DESELECT');[o.select_set(True) for o in L];bpy.context.view_layer.objects.active=L[0]
pick(G['cloth']);bpy.ops.object.join();cl=bpy.context.view_layer.objects.active;cl.name='Clothes';body=G['body'][0];body.name='Body'
for m in bpy.data.materials: # pictures that lean on "the" uv map need its name, a second map is coming
    if m.name.startswith('Prop_'):
        nt=m.node_tree;uv=nt.nodes.new('ShaderNodeUVMap');uv.uv_map='UV'
        for n in nt.nodes:
            if n.type=='TEX_IMAGE' and not n.inputs['Vector'].is_linked: nt.links.new(uv.outputs[0],n.inputs['Vector'])
say('joined',len(cl.data.polygons),len(body.data.polygons))
u=cl.data.uv_layers.new(name='Atlas');cl.data.uv_layers.active=u;pick([cl]);bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(angle_limit=1.25,island_margin=.0008,area_weight=.3);bpy.ops.object.mode_set(mode='OBJECT');say('unwrapped')
sc.render.engine='CYCLES';cp=bpy.context.preferences.addons['cycles'].preferences;cp.compute_device_type='METAL';cp.get_devices();[setattr(d,'use',d.type=='METAL') for d in cp.devices];sc.cycles.device='GPU';sc.cycles.use_denoising=False;sc.render.bake.margin=10
def bake(o,kind,fn,spp,srgb=False,size=SZ):
    im=bpy.data.images.new(fn,size,size,alpha=False);im.colorspace_settings.name='sRGB' if srgb else 'Non-Color';im.generated_color=(.5,.5,1,1) if kind=='NORMAL' else (0,0,0,1);un=[]
    for m in {s.material for s in o.material_slots if s.material}:
        nt=m.node_tree;t=nt.nodes.new('ShaderNodeTexImage');t.image=im;nt.nodes.active=t;b=next((n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'),None);out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL');e=None;old=out.inputs[0].links[0].from_socket
        if kind in('Base Color','Metallic','Roughness') and b:
            e=nt.nodes.new('ShaderNodeEmission');s=b.inputs[kind]
            if s.is_linked: nt.links.new(s.links[0].from_socket,e.inputs[0])
            else: v=s.default_value;e.inputs[0].default_value=tuple(v) if hasattr(v,'__len__') else (v,v,v,1)
            nt.links.new(e.outputs[0],out.inputs[0])
        un.append((nt,t,e,old,out))
    sc.cycles.samples=spp;pick([o]);bpy.ops.object.bake(type='NORMAL' if kind=='NORMAL' else 'AO' if kind=='AO' else 'EMIT',margin=10)
    for nt,t,e,old,out in un: nt.links.new(old,out.inputs[0]);nt.nodes.remove(t);e and nt.nodes.remove(e)
    say('baked',fn);return im
def px(im): a=np.empty(im.size[0]*im.size[1]*4,np.float32);im.pixels.foreach_get(a);return a.reshape(im.size[1],im.size[0],4)
def save(im,fn,q=90): im.filepath_raw=f'{OUT}/{NAME}-{fn}.jpg';im.file_format='JPEG';im.save(quality=q)
def orm(o,tag):
    a,r,m=px(bake(o,'AO',tag+'ao',24,size=SZ//2)),px(bake(o,'Roughness',tag+'r',1,size=SZ//2)),px(bake(o,'Metallic',tag+'m',1,size=SZ//2));i=bpy.data.images.new(tag+'orm',SZ//2,SZ//2,alpha=False);i.colorspace_settings.name='Non-Color';b=np.ones_like(a);b[...,0]=a[...,0];b[...,1]=r[...,0];b[...,2]=m[...,0];i.pixels.foreach_set(b.ravel());save(i,tag+'orm')
for o,tag in((cl,'cloth_'),(body,'skin_')):
    save(bake(o,'Base Color',tag+'color',1,True),tag+'color',92);save(bake(o,'NORMAL',tag+'normal',4),tag+'normal',92);orm(o,tag)
eye=next((n.image for n in bpy.data.materials['Eye'].node_tree.nodes if n.type=='TEX_IMAGE'));eye.filepath_raw=f'{OUT}/{NAME}-eye.png';eye.file_format='PNG';eye.save()
# geometry, plain numbers: position, normal, uv
def geo(o,uv,fn,col=None):
    me=o.data;me.calc_loop_triangles();n=len(me.loop_triangles);L=np.empty(n*3,np.int32);me.loop_triangles.foreach_get('loops',L);vi=np.empty(len(me.loops),np.int32);me.loops.foreach_get('vertex_index',vi);co=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',co);no=np.empty(len(me.loops)*3,np.float32);me.corner_normals.foreach_get('vector',no)
    if uv: q=np.empty(len(me.loops)*2,np.float32);me.uv_layers[uv].data.foreach_get('uv',q);q=q.reshape(-1,2)
    else: q=np.zeros((len(me.loops),2),np.float32)
    D=np.c_[co.reshape(-1,3)[vi],no.reshape(-1,3),q].astype(np.float32);K=np.round(D*[2e4]*1).astype(np.int64) if 0 else np.round(D*np.array([5e4]*3+[200]*3+[16384]*2)).astype(np.int64);_,f,inv=np.unique(K,axis=0,return_index=True,return_inverse=True);D[f].tofile(f'{OUT}/{NAME}-{fn}.v');inv.ravel()[L].astype(np.uint32).tofile(f'{OUT}/{NAME}-{fn}.i');info[fn]=dict(v=len(f),t=n);say('mesh',fn,len(f),n)
geo(cl,'Atlas','cloth');geo(body,'UVMap','skin');[geo(o,'UVMap','eyes') for o in G['eyes']];[geo(o,None,'lash') for o in G['lash']]
json.dump(info,open(f'{OUT}/{NAME}.json','w'));say('DONE')
