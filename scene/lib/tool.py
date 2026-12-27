"""scene kit: one picture -> list of things -> every thing built once -> all placed as in the picture"""
import sys,os,json,math,subprocess,shutil
HERE=os.path.dirname(os.path.abspath(__file__));KIT=os.path.dirname(HERE);ROOT=os.path.dirname(KIT);ENV=ROOT+'/environment';sys.path.insert(0,HERE)
import numpy as np,solve as S
A=np.array;FONT='/System/Library/Fonts/Helvetica.ttc';ARG=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
class Stop(Exception): pass
def say(*a): print('>>',*a,flush=True)
def run(*c): return subprocess.run([str(k) for k in c],check=True,capture_output=True,text=True).stdout
def D(n): return f'{KIT}/work/{n}'
def size(p): return tuple(int(k) for k in run('magick','identify','-format','%w %h',p).split()[:2])
def load(n):
    p=D(n)+'/scene.json'
    if not os.path.exists(p): raise Stop(f'There is no scene {n}. Begin with ./kit new {n} PICTURE.png')
    try: return json.load(open(p))
    except json.JSONDecodeError as e: raise Stop(f'{p} is not valid JSON: line {e.lineno}, {e.msg}')
def grid(src,out,box,k):
    """crop with the numbers of the big picture on its edges"""
    x0,y0,x1,y1=[int(v) for v in box];w,h=(x1-x0)*k,(y1-y0)*k;st=next(s for s in(5,10,20,50,100) if s*k>=45);dr=[]
    for x in range(-(-x0//st)*st,x1+1,st): X=(x-x0)*k;dr+=['-stroke','#ffffff90' if x%(2*st) else '#ffff00b0','-draw',f'line {X:.0f},0 {X:.0f},{h:.0f}','-stroke','none','-fill','yellow','-undercolor','#000000a0','-draw',f"text {X+2:.0f},11 '{x}'"]
    for y in range(-(-y0//st)*st,y1+1,st): Y=(y-y0)*k;dr+=['-stroke','#ffffff90' if y%(2*st) else '#ffff00b0','-draw',f'line 0,{Y:.0f} {w:.0f},{Y:.0f}','-stroke','none','-fill','yellow','-undercolor','#000000a0','-draw',f"text 2,{Y-2:.0f} '{y}'"]
    run('magick',src,'-crop',f'{x1-x0}x{y1-y0}+{x0}+{y0}','+repage','-resize',f'{w:.0f}x{h:.0f}!','-font',FONT,'-pointsize','12',*dr,out)
def new(a):
    if len(a)<2: raise Stop('Use it like this: ./kit new farmyard PICTURE.png')
    n,p=a[:2];d=D(n);os.makedirs(d,exist_ok=True)
    if os.path.exists(d+'/scene.json'): raise Stop(f'work/{n}/scene.json exists already. Change that file, or choose another name')
    if os.path.abspath(p)!=d+'/concept.png': run('magick',p,'-resize','1500x',d+'/concept.png') # the grid picture has the same size, so its numbers are its own pixels
    elif size(p)[0]!=1500: raise Stop('keep your picture under another name than concept.png and run this again')
    W,H=size(d+'/concept.png');grid(d+'/concept.png',d+'/grid.jpg',(0,0,W,H),1500/W)
    open(d+'/scene.json','w').write('''{
 "look": "",
 "things": {
  "example_barrel": {"what": "wooden barrel with two iron hoops", "size": [0.7, 0.7, 0.9], "round": true}
 },
 "places": [
  {"thing": "example_barrel", "box": [100, 100, 150, 170]}
 ],
 "ground": {"colour_at": [], "paths": []},
 "sun": null
}
''');say(f'the picture is {W} wide and {H} high. Look at work/{n}/grid.jpg, then fill in work/{n}/scene.json (INSTRUCTIONS.md, step 2)')
def zoom(a):
    n=a[0];b=[float(v) for v in a[1:5]];W,H=size(D(n)+'/concept.png')
    if len(b)<4 or b[2]<=b[0] or b[3]<=b[1]: raise Stop('Use it like this: ./kit zoom farmyard LEFT TOP RIGHT BOTTOM, in the numbers on grid.jpg')
    b=[max(0,b[0]),max(0,b[1]),min(W,b[2]),min(H,b[3])];grid(D(n)+'/concept.png',D(n)+'/zoom.jpg',b,min(1300/(b[2]-b[0]),1000/(b[3]-b[1])));say(f'look at work/{n}/zoom.jpg')
def checked(n,J):
    W,H=size(D(n)+'/concept.png');E=[];T=J.get('things') or {}
    pt=lambda q:isinstance(q,list) and len(q)==2 and all(isinstance(v,(int,float)) for v in q)
    for k,t in T.items():
        if not isinstance(t.get('size'),list) or len(t['size'])!=3 or min(t['size'])<=0: E.append(f'thing "{k}": "size" needs [wide, deep, high] in metres')
        if not t.get('what'): E.append(f'thing "{k}": say in "what" what it is, in one line')
        if not any(l.get('thing')==k for l in J.get('places',[])): E.append(f'thing "{k}" stands nowhere: give it a line in "places" or take it out')
    if len(J.get('places',[]))<3: E.append('"places" needs at least 3 lines, or the camera cannot be worked out')
    for i,l in enumerate(J.get('places',[])):
        w=f'place {i+1} ({l.get("thing")})';b=l.get('box')
        if l.get('thing') not in T: E.append(f'{w}: there is no thing with that name. Things: '+', '.join(T));continue
        if not isinstance(b,list) or len(b)!=4 or b[2]<=b[0] or b[3]<=b[1]: E.append(f'{w}: "box" needs [left, top, right, bottom], numbers from grid.jpg');continue
        if b[2]>W*1.3 or b[3]>H*1.3: E.append(f'{w}: the box lies outside the picture ({W} x {H})')
        e=l.get('edge');r=l.get('arrow')
        if e and not(isinstance(e,list) and len(e)==3 and e[0] in S.TURN and pt(e[1]) and pt(e[2])): E.append(f'{w}: "edge" needs ["front", [x, y], [x, y]]: which side you see (front, right, back, left), then the two places where that side meets the ground, first the one more to the left in the picture')
        elif e and e[1][0]>e[2][0]: E.append(f'{w}: "edge": the first of the two places must be the one more to the left in the picture')
        if r and not(isinstance(r,list) and len(r)==2 and pt(r[0]) and pt(r[1])): E.append(f'{w}: "arrow" needs [[x, y], [x, y]]: from the middle of the thing on the ground, towards where its front points')
        if not e and not r and not T[l['thing']].get('round'): E.append(f'{w}: is not round, so it needs "edge" or "arrow", or the kit does not know which way it is turned')
    if E: [say('FIX '+e) for e in E];raise Stop(f'{len(E)} things to correct in work/{n}/scene.json, then again')
    return W,H
def modelfile(n,k,t):
    if t.get('carve') and os.path.exists(f'{D(n)}/models/{k}.blend'): return f'{D(n)}/models/{k}.blend'
    for p in([t['model'] if os.path.isabs(t['model']) else ROOT+'/'+t['model']] if t.get('model') else [])+[f'{ENV}/out/{n}_{k}/{n}_{k}.blend',f'{ENV}/work/{n}_{k}/draft.blend']:
        if os.path.exists(p): return p
def bring(p):
    """meshes of a model, without ground, camera, lights"""
    import bpy
    if p.endswith('.blend'):
        with bpy.data.libraries.load(p) as (a,b): b.objects=[o for o in a.objects if not o.startswith('Ground')]
        O=[o for o in b.objects if o and o.type=='MESH' and len(o.data.polygons)]
    else: q=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=p);O=[o for o in bpy.data.objects if o not in q and o.type=='MESH' and len(o.data.polygons)]
    return O
def verts(o):
    v=np.empty(len(o.data.vertices)*3);o.data.vertices.foreach_get('co',v);M=A(o.matrix_basis);v=v.reshape(-1,3);return v@M[:3,:3].T+M[:3,3]
def solved(n,J,models=None):
    T={}
    for k,t in J['things'].items():
        z=[float(v) for v in t['size']];p=S.stand_in(z,t.get('round'))
        if models and k in models: p=models[k]
        T[k]=dict(size=z,pts=p,differ=t.get('differ'))
    W,H=size(D(n)+'/concept.png');return (*S.solve(T,J['places'],W,H),T)
def check(a):
    n=a[0];J=load(n);W,H=checked(n,J);import fit
    if len(J['places'])>=5 and 'asis' not in a:
        B,f=fit.fit(fit.grey(D(n)+'/concept.png'),[l['box'] for l in J['places']])
        if abs(f-1)>.007: run('cp',D(n)+'/scene.json',D(n)+'/scene-as-read.json');fit.move(J,B);open(D(n)+'/scene.json','w').write(fit.text(J));say('CORRECTED: many of your numbers were off in the same way, as if read from a picture of another size. The numbers in scene.json are moved now: read the file again before you change anything in it')
    C,P,Z,e,T=solved(n,J);src=D(n)+'/concept.png';dr=[];bad=0
    col=['#ff4040','#40c0ff','#ffd020','#ff60ff','#40ff90','#ff9030','#b0a0ff','#ffffff']
    for i,(l,p) in enumerate(zip(J['places'],P)):
        q=S.stand_in(J['things'][l['thing']]['size'],J['things'][l['thing']].get('round'));k=len(q)//2;u=C.see(S.spin(q*p['high'],p['turn'])+[*p['at'],0]);c=col[i%len(col)];L=[(j,(j+1)%k) for j in range(k)]+[(j+k,(j+1)%k+k) for j in range(k)]+[(j,j+k) for j in range(0,k,max(1,k//4))]
        dr+=['-stroke',c,'-strokewidth','2','-fill','none']+[x for i0,i1 in L for x in('-draw',f'line {u[i0][0]:.0f},{u[i0][1]:.0f} {u[i1][0]:.0f},{u[i1][1]:.0f}')]
        if not J['things'][l['thing']].get('round'): g=C.see(S.spin(A([[0,0,0],[0,-.5*q[:,1].ptp()*p['high'] if hasattr(q,'ptp') else -(np.ptp(q[:,1])*.5+.35)*p['high'],0]]),p['turn'])+[*p['at'],0]);dr+=['-strokewidth','5','-draw',f'line {g[0][0]:.0f},{g[0][1]:.0f} {g[1][0]:.0f},{g[1][1]:.0f}','-strokewidth','2']
        dr+=['-stroke','none','-fill',c,'-undercolor','#000000b0','-font',FONT,'-pointsize','17','-draw',f"text {max(2,l['box'][0]):.0f},{max(18,l['box'][1]-4):.0f} '{i+1} {l['thing']} {p['high']:.1f} m'"]
        sz=math.sqrt((l['box'][2]-l['box'][0])*(l['box'][3]-l['box'][1]))
        if p['off']>.22*sz: bad+=1;say(f'LOOK place {i+1} ({l["thing"]}): the block does not fit its box, {p["off"]:.0f} points off. Check the box, the size [wide, deep, high] and the edge or arrow')
    run('magick',src,*dr,'-quality','90',D(n)+'/check.jpg')
    for k,z in Z.items():
        if not .72<z<1.4 and not J['things'][k].get('differ'): say(f'LOOK thing "{k}": you said {J["things"][k]["size"][2]} m high, beside the others it looks like {J["things"][k]["size"][2]*z:.1f} m')
    say(f'camera: {C.h:.1f} m above the ground, looks {math.degrees(C.p):.0f} degrees down, sees {2*math.degrees(math.atan(W/2/C.f)):.0f} degrees wide');say(f'look at work/{n}/check.jpg: every block must sit on its thing, and the thick line must point out of its FRONT'+('' if bad else '. All blocks fit their boxes'))
SHEET='''Make one reference sheet, 1536x1024, of ONE thing from the attached pictures: {what}. The first attached picture is the scene, the second one shows the thing larger. It must be exactly the same thing: same shape, proportions, materials, colours and details, in the same style of painting{look}.

Show four views of it, all at the same scale, in a 2x2 grid:
top left: straight-on FRONT view, camera level with the middle of the thing{front}
top right: straight-on RIGHT SIDE view, camera level, so that the front of the thing points to the LEFT edge of the picture
bottom left: straight-on BACK view, camera level
bottom right: view from directly ABOVE, front at the bottom

No perspective: flat, like an architect's drawing, but fully painted. Even soft light, no cast shadows. Plain light grey background. Nothing cropped, no overlap between views, the complete thing also where the scene hides a part of it. No ground, no grass, no plants around it, no people, no text, no labels, no frame.'''
def pictures(a):
    """a sheet with four views for every thing, drawn by Codex side by side (only if the user has said yes to that) or as prompts"""
    n=a[0];J=load(n);checked(n,J);d=D(n)+'/pictures';os.makedirs(d,exist_ok=True);draw='--draw' in a;W,H=size(D(n)+'/concept.png');jobs=[]
    for k,t in J['things'].items():
        if t.get('model') or os.path.exists(f'{d}/{k}-sheet.png'): continue
        b=max((l['box'] for l in J['places'] if l['thing']==k),key=lambda b:(b[2]-b[0])*(b[3]-b[1]));m=.12*max(b[2]-b[0],b[3]-b[1]);x0,y0,x1,y1=max(0,b[0]-m),max(0,b[1]-m),min(W,b[2]+m),min(H,b[3]+m)
        run('magick',D(n)+'/concept.png','-crop',f'{x1-x0:.0f}x{y1-y0:.0f}+{x0:.0f}+{y0:.0f}','+repage','-resize','900x900',f'{d}/{k}-crop.png');open(f'{d}/{k}-prompt.txt','w').write(SHEET.format(what=t['what'],look=f' ({J["look"]})' if J.get('look') else '',front=f'. Its front is {t["front"]}' if t.get('front') else ''));jobs.append(k)
    if not jobs: say('every thing has its sheet');return
    if not draw: say(f'{len(jobs)} prompts written to work/{n}/pictures/*-prompt.txt. Each needs concept.png and its -crop.png attached; save the result as THING-sheet.png. If the user allowed Codex to draw: ./kit pictures {n} --draw');return
    P={k:subprocess.Popen(['zsh',ROOT+'/picturekit/draw.sh',f'{d}/{k}-sheet.png',f'{d}/{k}-prompt.txt',D(n)+'/concept.png',f'{d}/{k}-crop.png'],stdout=subprocess.PIPE,text=True) for k in jobs}
    for k,p in P.items(): o=p.communicate()[0].strip().splitlines();say(k+': '+(o[0].split()[0]+' '+' '.join(o[0].split()[-2:]) if o else 'no answer'))
def carve(a):
    """makes all things with "carve" out of their sheets"""
    import bpy,carve as C
    n=a[0];J=load(n);os.makedirs(D(n)+'/models',exist_ok=True);L=[k for k,t in J['things'].items() if t.get('carve') and (len(a)<2 or k in a[1:])]
    if not L: raise Stop('no thing in scene.json has "carve"')
    for k in L:
        s=f'{D(n)}/pictures/{k}-sheet.png'
        if not os.path.exists(s): say(f'{k}: needs its sheet first');continue
        bpy.ops.wm.read_factory_settings(use_empty=True);c=J['things'][k]['carve'];say(f'{k}: {C.carve(s,f"{D(n)}/models/{k}.blend",c)} faces')
def things(a):
    n=a[0];J=load(n)
    for k,t in J['things'].items():
        p=modelfile(n,k,t);s=f'{D(n)}/pictures/{k}-sheet.png';say(f'{k}: '+('READY '+os.path.relpath(p,ROOT) if p else 'to build: cd ../environment/easy, ./kit new '+f'{n}_{k} ../../scene/work/{n}/pictures/{k}-sheet.png' if os.path.exists(s) else 'needs its sheet: ./kit pictures '+n))
def build(a):
    n=a[0];J=load(n);checked(n,J);import world;world.build(n,J,sys.modules[__name__],a[1:])
def game(a):
    n=a[0];J=load(n);import export;export.export(D(n),J,sys.modules[__name__],a[1:])
CMD=dict(export=game,new=new,zoom=zoom,check=check,pictures=pictures,things=things,carve=carve,build=build)
if __name__=='__main__':
    try:
        if len(ARG)<2 or ARG[0] not in CMD: raise Stop('Commands: ./kit new | zoom | check | pictures | carve | things | build | export, then the name of the scene (see INSTRUCTIONS.md)')
        CMD[ARG[0]](ARG[1:])
    except Stop as e: say('STOP:',e)
    except Exception as e:
        import traceback;traceback.print_exc();say('STOP: the tool itself failed. Do not edit the tool. Tell the user this message:',str(e)[:200])
