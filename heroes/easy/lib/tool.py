# the people kit. every line meant for the user of the kit starts with >>
import sys,os,json,math,glob,time,subprocess,shutil,traceback
EASY=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));HERO=os.path.dirname(EASY);LIB=HERO+'/lib';sys.path.insert(0,LIB)
import numpy as np
T0=time.time();FONT='/System/Library/Fonts/Menlo.ttc'
def say(*a): print('>>',*a,flush=True)
class Stop(Exception): pass
SHEETS={1:'face',2:'head from three sides',3:'hair or head close-ups',4:'body front, side, back',5:'outfit front, side, back',6:'props'}
MORE={7:'arms straight up: left side, right side, front',8:'arms out: front, back',9:'four corners'}
START='''{
 "sex": "%s",
 "look": "%s",
 "hair_colour": "CHANGE ME",
 "beard": "%s",
 "pose": "arms_down",
 "eyes": {
  "left":  {"inner": [%d, %d], "outer": [%d, %d], "top": [%d, %d], "bottom": [%d, %d], "iris": [%s, %s, %s]},
  "right": {"inner": [%d, %d], "outer": [%d, %d], "top": [%d, %d], "bottom": [%d, %d], "iris": [%s, %s, %s]}
 },
 "neck": [%d, %d],
 "hide": [],
 "ignore": [],
%s "seen": [
%s
 ],
 "parts": [
 ]
}
'''
ASK=['shirt or top','sleeves','vest, jacket or armour on the chest','collar or neck piece','trousers or leggings','skirt, coat tails or robe','belt','boots or shoes','gloves or bracers','straps','buckles','buttons and studs','laces or ropes','bags and pouches','fur','jewellery','things in the hands']
def folder(n): return f'{HERO}/people/{n}'
def write(a,p):
    import OpenImageIO as oiio
    a=np.ascontiguousarray(np.clip(a,0,1).astype(np.float32));b=oiio.ImageBuf(oiio.ImageSpec(a.shape[1],a.shape[0],3,'uint8'));b.set_pixels(oiio.ROI(),a);b.write(p)
def js(n,strict=True):
    p=folder(n)+'/person.json'
    if not os.path.exists(p): raise Stop(f'There is no person called "{n}" yet. Start with: ./kit new {n} path/to/folder --man   (or --woman)\n   Started so far: '+(', '.join(sorted(os.path.basename(os.path.dirname(q)) for q in glob.glob(HERO+"/people/*/person.json"))) or 'none'))
    try: d=json.load(open(p))
    except json.JSONDecodeError as e:
        L=open(p).read().split('\n');raise Stop(f'person.json is not valid at line {e.lineno}: {e.msg}. Look for a missing comma, an extra comma or a missing bracket near:\n   '+'\n   '.join(L[max(0,e.lineno-2):e.lineno+1]))
    E=[]
    import people,garments
    if d.get('hair_colour') not in people.HAIR and not garments.hexed(d.get('hair_colour')): E.append(f'"hair_colour" must be a colour read off the picture, like "#5A3A22" (./kit colour {n} face left top right bottom), or one of: {", ".join(people.HAIR)}. You wrote {d.get("hair_colour")!r}')
    for k,L in(('sex',('man','woman')),('beard',('none','short','full')),('pose',tuple(garments.POSES))):
        if d.get(k) not in L: E.append(f'"{k}" must be one of: {", ".join(L)}. You wrote {d.get(k)!r}')
    LK={'man':('aldric','gideon','harrow','ansel'),'woman':('maud','kestrel','ashka','ysolde')}.get(d.get('sex'),())
    if LK and d.get('look') not in LK: E.append(f'"look" must be one of: {", ".join(LK)}. See looks.jpg')
    for s in('left','right'):
        for k,m in(('inner',2),('outer',2),('top',2),('bottom',2),('iris',3)):
            v=((d.get('eyes') or {}).get(s) or {}).get(k)
            if not(isinstance(v,list) and len(v)==m and all(garments.isn(x) for x in v)): E.append(f'"eyes" {s} "{k}" must be {m} numbers')
    nk=d.get('neck')
    if not garments.okay(nk,'[x, y]'): E.append('"neck" must be [left edge x, right edge x]')
    if not E:
        e=d['eyes']
        for s,g in(('left',-1),('right',1)):
            q=e[s];w=(q['outer'][0]-q['inner'][0])*g;r=q['iris'][2]
            if w<=0: E.append(f'the {s} eye: "inner" is the corner beside the nose and "outer" is the one beside the ear. They are swapped')
            elif not q['top'][1]<min(q['inner'][1],q['outer'][1])<q['bottom'][1]: E.append(f'the {s} eye: "top" must be higher (a smaller y) than the corners, and "bottom" lower')
            elif not .25*w<q['bottom'][1]-q['top'][1]<.62*w: E.append(f'the {s} eye is {w:.0f} wide and {q["bottom"][1]-q["top"][1]:.0f} tall. That is not an eye shape. Check it on eyes.png')
    if E and strict: raise Stop('person.json needs fixing:\n   '+'\n   '.join(E))
    return d
def lines(im,x0,y0,k,step,p,extra=()):
    """numbers of the original sheet along the edges of an enlarged piece"""
    h,w=im.shape[:2];ml,mb=52,26;T=np.ones((h+mb,w+ml,3),np.float32);T[:h,ml:]=im;lab=[]
    for q in range(math.ceil(x0/step)*step,int(x0+w/k)+1,step):
        i=ml+int((q-x0)*k);m=q%(step*5)==0
        if i<w+ml: T[:h,i]=T[:h,i]*(.45 if m else .78)+(.55 if m else .22)*np.array([1,.1,.1] if m else [1,1,1])
        if m or step*k>=44: lab.append((i-13,h+18,q))
    for q in range(math.ceil(y0/step)*step,int(y0+h/k)+1,step):
        i=int((q-y0)*k);m=q%(step*5)==0
        if i<h: T[i,ml:]=T[i,ml:]*(.45 if m else .78)+(.55 if m else .22)*np.array([1,.1,.1] if m else [1,1,1])
        if m or step*k>=22: lab.append((4,min(max(i+5,13),h),q))
    write(T,p);c=['magick',p,'-font',FONT,'-pointsize','14','-fill','black']
    for x,y,t in lab: c+=['-annotate',f'+{max(0,x)}+{y}',str(t)]
    c+=['-fill','none']
    for col,P in extra: c+=['-stroke',col,'-strokewidth','2','-draw','polyline '+' '.join(f'{ml+(x-x0)*k:.1f},{(y-y0)*k:.1f}' for x,y in P)]
    subprocess.run(c+[p],check=True)
def big(im,k):
    from skin2 import sample
    h,w=im.shape[:2];Y,X=np.mgrid[0:int(h*k),0:int(w*k)].astype(np.float32);return sample(im,(X+.5)/k-.5,(Y+.5)/k-.5)
def eyespic(n):
    import ref,eyes
    I=ref.sheet(n,1);e=eyes.E[n];x0=int(min(p[0] for p in e['lu']))-35;x1=int(max(p[0] for p in e['ru']))+35;ys=[p[1] for k in('lu','ll','ru','rl') for p in e[k]];y0,y1=int(min(ys))-45,int(max(ys))+45;mid=(x0+x1)//2;P=[]
    for i,(a,b,s) in enumerate(((x0,mid-20,'l'),(mid+20,x1,'r'))):
        k=900/(b-a);t=np.linspace(0,2*np.pi,60);c=e[s+'i'];p=f'{folder(n)}/_e{i}.png';lines(big(I[y0:y1,a:b],k),a,y0,k,10,p,[('#00ff40',e[s+'u']),('#00e0ff',e[s+'l']),('#ffff00',list(zip(c[0]+c[2]*np.cos(t),c[1]+c[2]*np.sin(t))))]);P.append(p)
    subprocess.run(['magick',*P,'-append',f'{folder(n)}/eyes.png'],check=True);[os.remove(p) for p in P]
def guess(n,man):
    """first guess at the eyes: iris by its dark disc, lids by the measured heroes' average"""
    import ref,eyes
    from skin2 import fblur,sample
    MEN=('aldric','harrow','gideon','ansel');G=[h for h in eyes.E if h!='ysolde' and h in MEN+('maud','kestrel','ashka') and (h in MEN)==man];d=ref.lm(n,1)['faces'][0];ip=abs(d['rpup'][0][0]-d['lpup'][0][0]);B=fblur(ref.sheet(n,1).mean(2),1.5);th=np.linspace(0,2*np.pi,48,endpoint=False);th=th[np.abs(np.sin(th))<.75];out={}
    for s,nm,g in(('l','left',-1),('r','right',1)):
        v=np.array(d[s+'pup'][0]);r=(.092 if man else .101)*ip;best=None
        for cy in np.arange(v[1]-12,v[1]+12):
            for cx in np.arange(v[0]-14,v[0]+14):
                for rr in(r*.94,r,r*1.06):
                    o=sample(B,cx+(rr+3)*np.cos(th),cy+(rr+3)*np.sin(th))[:,0];q=sample(B,cx+(rr-4)*np.cos(th),cy+(rr-4)*np.sin(th))[:,0];sc=np.minimum(o-q,.35).mean()
                    if best is None or sc>best[0]: best=(sc,cx,cy)
        cx,cy=best[1],best[2]-(4.6 if man else 2.2)*ip/310;K=[]
        for h in G:
            for t in 'lr':
                e=eyes.E[h];w=abs(e['ri'][0]-e['li'][0]);c=e[t+'i'];u,l=np.array(e[t+'u']),np.array(e[t+'l']);u,l=(u,l) if t=='r' else (u[::-1],l[::-1]);f=lambda p:[(p[0]-c[0])/w*(1 if t=='r' else -1),(p[1]-c[1])/w];K.append([f(u[0]),f(u[-1]),f(u[u[:,1].argmin()]),f(l[l[:,1].argmax()])])
        m=np.mean(K,0)*ip;out[nm]={k:[round(cx+g*p[0]),round(cy+p[1])] for k,p in zip(('inner','outer','top','bottom'),m)};out[nm]['iris']=[round(cx,1),round(cy,1),round(r,1)]
    return out,ip
def new(a):
    if len(a)<2: raise Stop('Use: ./kit new <name> <folder with the six sheets> --man   (or --woman)')
    n,src=a[0],a[1]
    if '--man' not in a and '--woman' not in a: raise Stop('Say which: add --man or --woman at the end')
    import people
    if n in people.LOOKS: raise Stop(f'"{n}" is one of the finished heroes. Choose another name')
    if not n.replace('_','').isalnum() or n!=n.lower(): raise Stop('The name must be lower-case letters, numbers and _ only')
    if os.path.exists(folder(n)+'/person.json') and '--again' not in a: raise Stop(f'"{n}" already exists. To load the pictures again but keep person.json, add --again')
    if not os.path.isdir(src): raise Stop(f'{src} is not a folder')
    F=[f for f in sorted(os.listdir(src)) if f.lower().endswith(('.png','.jpg','.jpeg','.webp'))];S={}
    PP=pieces_in(src)
    for i in range(1,5 if PP else 7):
        c=[f for f in F if os.path.splitext(f)[0].endswith(str(i)) and not os.path.splitext(f)[0][:-1].endswith(tuple('0123456789'))]
        if len(c)!=1: raise Stop(f'I need exactly one picture whose name ends in {i} ({SHEETS[i]}). Found: {c or "none"}. Files there: {", ".join(F)[:300]}')
        S[i]=c[0]
    for i in ({} if PP else MORE):
        c=[f for f in F if os.path.splitext(f)[0].endswith(str(i)) and not os.path.splitext(f)[0][:-1].endswith(tuple('0123456789'))]
        if len(c)==1: S[i]=c[0]
    R=f'{HERO}/refs/{n}';os.makedirs(R,exist_ok=True);os.makedirs(folder(n)+'/history',exist_ok=True)
    for f in glob.glob(f'{R}/*'): shutil.rmtree(f) if os.path.isdir(f) else os.remove(f)
    for i,f in S.items(): subprocess.run(['magick',os.path.join(src,f),'-strip','-colorspace','sRGB','-resize','1024x1536!' if i==1 else '1536x1024!','-depth','8','PNG24:'+f'{R}/{n}-{i}.png'],check=True)
    subprocess.run([EASY+'/lib/landmarks']+[f'{R}/{n}-{i}.png' for i in(1,2,3,4,5) if i in S],check=True)
    import ref,poses
    if PP: W=takepieces(n,src,PP,a)
    for i,nf,nb in((1,1,0),(2,3,0),(4,1,3),(5,1,3)):
        d=ref.lm(n,i)
        if len(d['faces'])<nf or len(d['bodies'])<nb: raise Stop(f'Sheet {i} ({SHEETS[i]}): I found {len(d["faces"])} faces and {len(d["bodies"])} bodies, and need {nf} and {nb}. The picture is probably the wrong one or cropped. Tell the user')
    if 7 in S:
        poses.merge(n);q=json.load(open(f'{R}/{n}-5m.json'))
        if max(q['left'],q['right'])>.19: [os.remove(f'{R}/{n}-5{z}') for z in('m.json','m.png','r.png')];say('sheet 7 (arms up) does not match the outfit on sheet 5, so it is not used. Tell the user')
        else: say('sheet 7 is used: in grid-side.png the arm is lifted out of the way below the armpit. grid-side2.png is the other side')
    man='--man' in a;g,ip=guess(n,man);c=(g['left']['iris'][0]+g['right']['iris'][0])/2;hw=ip*(1.05 if man else .73);v=lambda s:tuple(q for k in('inner','outer','top','bottom','iris') for q in g[s][k])
    if '--again' not in a or not os.path.exists(folder(n)+'/person.json'): open(folder(n)+'/person.json','w').write(START%('man' if man else 'woman','gideon' if man else 'maud','none',*v('left'),*v('right'),c-hw,c+hw,wearjs(W) if PP else '',',\n'.join('  {"thing": "%s", "count": "?", "parts": []}'%t for t in ASK)))
    people.P[n]=json.load(open(folder(n)+'/person.json'));import eyes;people.eyes(eyes.E,eyes.NECK,eyes.BEARD);eyespic(n);D=folder(n);I=ref.sheet(n,1);k=.9;lines(big(I,k),0,0,k,20,D+'/grid-face.png')
    grids(n);say(f'{n} is started. Settings file: ../people/{n}/person.json')
    if PP: say(f'the clothes came as separate pieces. The tool has laid them on the body as a first guess: ../people/{n}/wear.jpg')
    say(f'NEXT: look at ../people/{n}/eyes.png, then fix the eye points, "neck", "look", "hair_colour" and "beard" (step 2)')
def grids(n):
    import ref
    D=folder(n);I,I2,mg=ref.outfit(n);M=ref.omask(n,I);cx=[np.median([p[0] for p in b.values()]) for b in sorted(ref.lm(n,5)['bodies'],key=lambda b:np.median([p[0] for p in b.values()]))];col=M.sum(0);b=[0]+[int(p+np.argmin(np.convolve(col[int(p):int(q)],np.ones(5)/5,'same'))) for p,q in zip(cx[:-1],cx[1:])]+[1536];json.dump(b,open(D+'/cuts.json','w'))
    for i,vw in enumerate(('front','side','back')):
        r=np.where(M[:,b[i]:b[i+1]].any(0))[0];x0,x1=b[i]+max(r[0]-15,0),b[i]+min(r[-1]+15,b[i+1]-b[i]);[lines(big(I[:,x0:x1],1.5),x0,0,1.5,20,f'{D}/grid-{vw}.png')] if vw in sides_(n) else [os.remove(q) for q in [f'{D}/grid-{vw}.png'] if os.path.exists(q)]
    if I2 is not None: lines(big(I2,1.5),mg['x0'],0,1.5,20,D+'/grid-side2.png')
    lines(ref.sheet(n,6),0,0,1.,20,D+'/grid-props.png')
    mid=lambda i:int(round(float(np.median([(np.where(q)[0].min()+np.where(q)[0].max())/2 for q in M[330:900:6,b[i]:b[i+1]] if q.any()])+b[i])));say(f'the middle of the body is near x {mid(0)} in the front picture and near x {mid(2)} in the back picture. Use these for "half" outlines')
def pieces_in(src):
    """separate clothes: NAME-front.png and NAME-back.png in a folder called pieces"""
    p=src+'/pieces'
    if not os.path.isdir(p): return {}
    P={}
    for f in sorted(os.listdir(p)):
        b,e=os.path.splitext(f)
        if e.lower() not in('.png','.jpg','.jpeg','.webp'): continue
        if not b.lower().endswith(('-front','-back')): raise Stop(f'pieces/{f}: the name must end in -front or -back, for example boot-front.png')
        k,v=b.lower().rsplit('-',1);P.setdefault(k.replace(' ','_'),{})[v]=f'{p}/{f}'
    for k,q in P.items():
        if 'front' not in q: raise Stop(f'pieces: "{k}" has a back picture but no front picture')
    return P
def takepieces(n,src,PP,a):
    import pieces
    os.makedirs(pieces.folder(n))
    for k,q in PP.items():
        for v,f in q.items(): subprocess.run(['magick',f,'-strip','-colorspace','sRGB','-background','white','-alpha','remove','-resize','1100x1100>','-depth','8',f'PNG24:{pieces.folder(n)}/{k}-{v}.png'],check=True)
    for k in PP:
        if 'back' not in PP[k]: say(f'"{k}" has no back picture, so its front is used on the back too')
    pj=folder(n)+'/person.json';W=pieces.guess(n)
    if '--again' in a and os.path.exists(pj): W=js(n,False).get('wear') or W
    lay(n,W);return W
wearjs=lambda W:' "wear": [\n'+',\n'.join('  '+json.dumps(d) for d in W)+'\n ],\n'
def lay(n,W):
    import pieces
    E=pieces.check(n,W)
    if E: raise Stop('"wear" needs fixing:\n   '+'\n   '.join(E[:10]))
    try: pieces.dress(n,W)
    except pieces.Bad as e: raise Stop(str(e))
    pieces.props(n);json.dump(W,open(pieces.folder(n)+'/wear.json','w'));R=f'{HERO}/refs/{n}/{n}';I,O=pieces.figure(n);c=[]
    for v in('front','back'): x=np.where(O[v]['m'].any(0))[0];c+=['(',f'{R}-5x3.png','-crop',f'{int((np.ptp(x)+80)*3)}x3000+{max(0,int(x[0]-40)*3)}+30','+repage',')']
    subprocess.run(['magick',*c,'+append','-resize','1800x','-quality','90',folder(n)+'/wear.jpg'],check=True);un=[k for k in pieces.names(n) if k not in [d['piece'] for d in W]]
    if un: say('not worn on the body: '+', '.join(un)+'. If the person holds it, make it a "held" part. If it is clothing, add a line for it to "wear"')
def wearc(a):
    import pieces
    n=a[0];d=js(n,False)
    if not pieces.has(n): raise Stop(f'{n} was not started with separate pieces, so there is nothing to lay on')
    lay(n,d.get('wear'));grids(n);say(f'look at ../people/{n}/wear.jpg: every piece must sit where a person wears it and be the right size')
def eyesc(a): js(a[0]);eyespic(a[0]);say(f'redrawn: ../people/{a[0]}/eyes.png. Green must lie on the upper lid, blue on the lower lid, and the yellow circle on the edge of the iris')
WHICH=('face','outfit','side2','props')
def pic(n,w):
    import ref
    if w in('outfit','side2'):
        I,O,m=ref.outfit(n)
        if w=='outfit': return I
        if O is None: raise Stop('there is no picture of the other side')
        q=np.ones_like(I);q[:,m['x0']:m['x1']]=O;return q
    return ref.sheet(n,{'face':1,'props':6}[w])
def colourc(a):
    try: n,w=a[0],a[1];x0,y0,x1,y1=[int(float(v)) for v in a[2:6]];assert w in WHICH and x1>x0 and y1>y0
    except Exception: raise Stop('Use: ./kit colour <name> face|outfit|side2|props left top right bottom     for example: ./kit colour rolf props 210 340 240 360')
    js(n,False);P=pic(n,w)[max(y0,0):y1,max(x0,0):x1].reshape(-1,3)
    if len(P)<4: raise Stop('that box is empty')
    L=P.sum(1);h=lambda c:'#%02X%02X%02X'%tuple(int(round(float(v)*255)) for v in c);q=lambda a_,b_:h(np.median(P[(L>=np.quantile(L,a_))&(L<=np.quantile(L,b_))],0));say(f'the colour there: {q(.3,.7)}     darker parts {q(0,.25)}     lighter parts {q(.75,1)}');say('Use the first one. For metal write it like this: "'+q(.5,.9)+' metal"')
    if P.std(0).max()>.16: say('The box holds very different colours. Make it smaller, so that it shows only one thing')
def zoom(a):
    try: n,w=a[0],a[1];x0,y0,x1,y1=[int(float(v)) for v in a[2:6]]
    except Exception: raise Stop('Use: ./kit zoom <name> face|outfit|props left top right bottom     for example: ./kit zoom rolf outfit 200 380 460 580')
    import ref
    if w not in WHICH: raise Stop('Say which picture: '+', '.join(WHICH))
    if x1-x0<10 or y1-y0<10: raise Stop('The four numbers are left, top, right, bottom. Right must be bigger than left, and bottom bigger than top')
    js(n,False);I=pic(n,w);x0,y0=max(x0,0),max(y0,0);x1,y1=min(x1,I.shape[1]),min(y1,I.shape[0]);k=min(1100/(x1-x0),900/(y1-y0),8);lines(big(I[y0:y1,x0:x1],k),x0,y0,k,10 if k>=2.4 else 20,folder(n)+'/zoom.png');say(f'look at ../people/{n}/zoom.png')
def blend(s,*a):
    r=subprocess.run(['blender','-b','--factory-startup','--python',f'{LIB}/{s}.py','--',*map(str,a)],capture_output=True,text=True);o=r.stdout+r.stderr;print(o[-6000:])
    if 'Traceback' in o: raise Stop('Something broke inside '+s+'. This is not your mistake. Tell the user. Last line: '+[l for l in o.split('\n') if 'Error' in l][-1][:200])
    return o
def bodyc(a):
    n=a[0];js(n)
    for f in glob.glob(f'{HERO}/refs/{n}/{n}-body.npz'): os.remove(f)
    say('measuring the body and face. This takes about two minutes');o=blend('t_body',n);o2=blend('t_face',n);O=HERO+'/out/'
    subprocess.run(f'magick "{O}tb_{n}.png" -resize 1800x "{folder(n)}/body.jpg"',shell=True,check=True)
    import ref,eyes
    e=eyes.E[n];cx=int((e['li'][0]+e['ri'][0])/2);x=max(0,min(cx-450,ref.sheet(n,1).shape[1]-900));subprocess.run(['magick','(',f'{HERO}/refs/{n}/{n}-1.png','-crop',f'900x1024+{x}+200','+repage',')',f'{O}tf_{n}_f.png',f'{O}tf_{n}_s.png','+append','-resize','1800x',folder(n)+'/head-shape.jpg'],check=True)
    import re
    for l in(o+o2).split('\n'):
        if re.search(r'RESID|residual|FACE|BODY ',l): print('NOTE',l)
    say(f'look at ../people/{n}/body.jpg: each painted body stands beside the measured one, with the painted outline in red. The grey body must fill the red line');say(f'look at ../people/{n}/head-shape.jpg: the grey face must have the same eyes, nose, mouth and jaw as the painting');say('NEXT: if both look right, run: ./kit head '+n)
def need(n,f,cmd):
    if not os.path.exists(f'{HERO}/out/{n}_{f}.npz'): raise Stop(f'Do this first: ./kit {cmd} {n}')
def headc(a):
    n=a[0];js(n);need(n,'face','body');say('painting the skin and growing the hair. This takes a few minutes');blend('hero',n,'bake','N',2048,'fresh','match',2,'bare','rest','spp',24,'size',.8,'front','q','side');O=f'{HERO}/out/{n}';import ref,eyes
    subprocess.run(['magick','(',f'{HERO}/refs/{n}/{n}-1.png','-resize','x1000',')','(',f'{O}/front.png','-resize','x1000',')','(',f'{O}/q.png','-resize','x1000',')','(',f'{O}/side.png','-resize','x1000',')','+append','-resize','2000x',folder(n)+'/head.jpg'],check=True);say(f'look at ../people/{n}/head.jpg: painting on the left, your person on the right');say('Wrong hair shape: change "look". Wrong colour: change "hair_colour". Then run this again');say(f'NEXT: the clothes (step 4). Fill in "seen", then "parts", then run: ./kit build {n}')
class Rest: pass
def scene(n):
    """the person at rest, without hair or skin paint: enough to cut clothes on"""
    import bpy,people,outfit,facefit
    from base import mesh,read_obj
    from bodyfit import joints,wsum,ARM
    bpy.ops.wm.read_factory_settings(use_empty=True);z=np.load(f'{HERO}/out/{n}_face.npz');_,vt,f=read_obj();o=z['o'];I={k:float(z[k]) for k in z.files if k not in('o','cam')};OUT=f'{HERO}/out/{n}/easy/';os.makedirs(OUT,exist_ok=True)
    return dict(h=n,I=I,o=o,f=f,vt=vt,MOVE=None,PJ=None,PJ0=joints(o,f),OUT=OUT,armv=wsum(len(o),ARM),FLOOR=0.,ez=I['ez'],H=I['H'],R=HERO+'/')
PAL=[(.90,.30,.25),(.25,.55,.90),(.30,.72,.35),(.95,.75,.20),(.62,.38,.85),(.20,.75,.75),(.95,.50,.75),(.55,.42,.28),(.60,.80,.25),(.95,.58,.25),(.40,.40,.62),(.75,.75,.75)]
STEP=3
def rays(D):
    """what is in front at each place of the outfit sheet: 0 nothing, 1 bare body, 2.. parts"""
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    hd=np.zeros(len(D.V),bool)
    for q in D.G.get('HIDDEN') or []: hd|=q(D.V)
    B=[(D.V,[f for f in D.F if not all(hd[i] for i in f)])];names=['bare skin'];by={};onarm=set();free=D.other is not None # sheet 7: seen from the side, the arm is out of the way
    noarm=BVHTree.FromPolygons([tuple(x) for x in D.V],[f for f in D.F if all(D.arm[i]<.35 for i in f)])
    for ob in D.parts:
        if ob.type!='MESH': continue
        m=ob.data;n=len(m.vertices);V=np.empty(n*3);m.vertices.foreach_get('co',V);M=np.array(ob.matrix_world);V=V.reshape(-1,3)@M[:3,:3].T+M[:3,3];k=ob.get('part',ob.name)
        if k not in by:
            by[k]=len(B);B.append(([],[]));names.append(k)
            if D.OWN.get(k,'torso') is None: onarm.add(by[k])
        v,f=B[by[k]];s=sum(len(q) for q in v);v.append(V);f+=[tuple(i+s for i in p.vertices) for p in m.polygons]
    T=[BVHTree.FromPolygons([tuple(x) for x in (V if isinstance(V,np.ndarray) else np.concatenate(V))],F) for V,F in B];R={};T0=BVHTree.FromPolygons([tuple(x) for x in D.V],D.F);noside=BVHTree.FromPolygons([tuple(x) for x in D.V],[f for f in B[0][1] if all(D.arm[i]<.35 for i in f)]) if free else None
    for v in('front','side','back'):
        w=D.view[v];xs=np.where(w['m'].any(0))[0];X=np.arange(max(xs[0]-24,0),min(xs[-1]+24,1535),STEP);Y=np.arange(0,1023,STEP);Q=np.zeros((len(Y),len(X)),int);S=np.zeros(Q.shape,bool);d={'front':(0,1,0),'back':(0,-1,0),'side':(-1 if w['sg']>0 else 1,0,0)}[v];Z=D.Z(Y.astype(float),v)
        for i,z in enumerate(Z):
            for j,x in enumerate(X):
                a=(x-w['c'])/w['px']*w['sg'];p=Vector((a,-2 if v=='front' else 2,z)) if v!='side' else Vector((-2*d[0],a,z));b=9e9
                S[i,j]=(noarm if v=='side' and free else T0).ray_cast(p,Vector(d))[0] is not None
                for k,t in enumerate(T):
                    if v=='side' and free:
                        if k in onarm: continue
                        if k==0: t=noside
                    r=t.ray_cast(p,Vector(d))
                    if r[0] and r[3]<b-(1e-4 if k else 0): b=r[3];Q[i,j]=k+1
        R[v]=(X,Y,Q,S)
    return R,names
def blobs(M,least):
    M=M.copy();H,W=M.shape;out=[]
    for y0,x0 in zip(*np.where(M)):
        if not M[y0,x0]: continue
        M[y0,x0]=False;st=[(y0,x0)];q=[]
        while st:
            y,x=st.pop();q.append((y,x))
            for a,b in((y+1,x),(y-1,x),(y,x+1),(y,x-1)):
                if 0<=a<H and 0<=b<W and M[a,b]: M[a,b]=False;st.append((a,b))
        if len(q)>=least: out.append(np.array(q))
    return sorted(out,key=len,reverse=True)
def sides_(n):
    import pieces
    return ('front','back') if pieces.has(n) else ('front','side','back') # nobody painted loose pieces from the side
def judge(n,D,R,names,d):
    import ref
    from dress import pip
    I=ref.blur(D.img,1.2);f=[q for q in ref.lm(n,5)['faces']];f=min(f,key=lambda q:q['lpup'][0][0]);ey=(f['lpup'][0][1]+f['rpup'][0][1])/2;ip=abs(f['lpup'][0][0]-f['rpup'][0][0]);cx=(f['lpup'][0][0]+f['rpup'][0][0])/2;ch=max(p[1] for p in f['contour'])
    S=np.concatenate([I[int(ey+.35*ip):int(ey+.65*ip),int(cx+s*.42*ip)-4:int(cx+s*.42*ip)+5].reshape(-1,3) for s in(-1,1)]);sk=np.median(S,0);chroma=lambda c:np.stack([c[...,0]/(c.sum(-1)+1e-6),c[...,1]/(c.sum(-1)+1e-6)],-1);s0=chroma(sk);L0=sk.mean();rep=[];sc={};good=tot=0
    for v in sides_(n):
        X,Y,Q,S=R[v];yy,xx=np.meshgrid(Y,X,indexing='ij');P=D.view[v]['m'][yy,xx];C=I[yy,xx];dc=np.linalg.norm(chroma(C)-s0,axis=-1);l=C.mean(-1)/L0;skin=(dc<.035)&(l>.62)&(l<1.35);cloth=(dc>.055)|(l<.45);ok=yy>ch+6
        if D.flat: cloth=D.view[v]['cloth'][yy,xx];near_=ref.blur(cloth.astype(np.float32),1.)>.02;skin=P&~near_ # laid on by the kit, so it is known exactly
        for q in d.get('ignore') or []: ok&=~pip([tuple(p) for p in q],xx.ravel().astype(float),yy.ravel().astype(float)).reshape(xx.shape)
        if v=='front': hx=np.abs(xx-cx)<1.2*ip
        up=yy<ch+.35*(1024-ch) # long hair hanging down is not clothing
        if D.hairc is not None: hd=np.linalg.norm(C-D.hairc,axis=-1)<.13;top=yy<ch+2*ip;ok&=~(hd&up&(top|D.flat))
        g=S.copy() # where the body itself is bigger than this picture (the body sheet decides), clothes round it may be too
        for _ in range(3): g[1:]|=g[:-1].copy();g[:-1]|=g[1:].copy();g[:,1:]|=g[:,:-1].copy();g[:,:-1]|=g[:,1:].copy()
        ok&=~(g&~P)
        A=ok&P;miss=A&(Q==1)&cloth;over=A&(Q>1)&skin
        if v=='side': low=yy>(D.Y(D.V[np.asarray(D.arm)>.5][:,2].min(),'side')+4 if D.other is None else D.pose['pit']+12);miss&=low;over&=low # from the side the arm hangs in front of the clothes, never exactly where the painting has it
        gone=ok&P&(Q==0)&((yy>D.pose['pit']+12) if v=='side' and D.other is not None else True)&(cloth|(not D.flat));extra=ok&~P&(Q>0);u=(ok&(P|(Q>0))).sum();sc[v]=dict(shape=1-(gone|extra).sum()/max(u,1));good+=(A&~miss&~over&~gone).sum();tot+=A.sum()
        for kind,M in(('BARE',miss),('COVERED',over),('MISSING',gone),('STICKS OUT',extra)):
            for b in blobs(M,16):
                y,x=Y[b[:,0]],X[b[:,1]];w=min(np.ptp(b[:,0]),np.ptp(b[:,1]))+1;thin=len(b)/max(np.ptp(b[:,0])+1,np.ptp(b[:,1])+1)
                if kind in('MISSING','STICKS OUT') and thin<2.6: continue
                if thin<1.9: continue
                ks=Q[b[:,0],b[:,1]];ks=ks[ks>0];who=names[np.bincount(ks).argmax()-1] if len(ks) else None;bx=f'x {x.min()} to {x.max()}, y {y.min()} to {y.max()}'
                if who=='bare skin' and kind=='STICKS OUT': continue
                if kind=='MISSING' and v!='side' and abs(x.mean()-D.view[v]['c'])>125: continue
                t={'BARE':f'BARE in {v}: {bx} is bare skin on your person, but the picture shows clothing there','COVERED':f'COVERED in {v}: {bx} is skin in the picture, but your "{who}" covers it. Move its outline','MISSING':f'MISSING in {v}: {bx} is empty, but the picture has something there','STICKS OUT':f'STICKS OUT in {v}: {bx} your "{who}" is there, but the picture is empty'}[kind];rep.append((len(b)*(1.6 if kind=='BARE' else 1),t))
        sc[v].update(P=P,miss=miss,over=over,gone=gone,extra=extra,X=X,Y=Y,Q=Q)
    rep.sort(key=lambda q:-q[0]);return rep,sc,good/max(tot,1)
def picture(n,D,sc,names,rep=None):
    A,B,C=[],[],[]
    for v in sides_(n):
        q=sc[v];X,Y,Q=q['X'],q['Y'],q['Q'];yy,xx=np.meshgrid(Y,X,indexing='ij');I=D.img[yy,xx];M=np.ones(Q.shape+(3,),np.float32)*.95;M[Q==1]=(.86,.68,.56)
        for k in range(2,len(names)+1): M[Q==k]=PAL[(k-2)%12]
        e=np.zeros(Q.shape,bool);e[1:]|=Q[1:]!=Q[:-1];e[:,1:]|=Q[:,1:]!=Q[:,:-1];M[e]*=.45;W=np.where(q['P'][...,None],.80,.97)*np.ones(3);W[q['miss']]=(.9,.1,.1);W[q['gone']]=(.95,.5,.1);W[q['over']]=(.15,.3,.95);W[q['extra']]=(.5,.3,.95);A.append(I);B.append(M);C.append(W)
    O=np.concatenate([np.concatenate(z,1) for z in(A,B,C)],0);k=2;O=np.repeat(np.repeat(O,k,0),k,1);p=folder(n)+'/compare.png';write(O,p);h=len(Y)*k;c=['magick',p,'-gravity','NorthWest','-font',FONT,'-pointsize','17','-fill','black']
    for i,t in enumerate(('PICTURE','YOUR CLOTHES, each part in its own colour','DIFFERENCE  red: bare  orange: missing  blue: covers skin  purple: sticks out')): c+=['-annotate',f'+6+{i*h+4}',t]
    import re
    x=O.shape[1];off={};o_=0
    for v in sides_(n): off[v]=(o_,sc[v]['X']);o_+=len(sc[v]['X'])*k
    for v,(a0,X) in off.items():
        for row in(1,2):
            for px in range(int(math.ceil(X[0]/100)*100),int(X[-1]),100): u=a0+(px-X[0])/STEP*k;c+=['-stroke','#00000040','-draw',f'line {u:.0f},{row*h} {u:.0f},{(row+1)*h}','-stroke','none','-pointsize','13','-annotate',f'+{u+2:.0f}+{(row+1)*h-15}',str(px)]
    for row in(1,2):
        for py in range(100,1000,100): u=row*h+py/STEP*k;c+=['-stroke','#00000040','-draw',f'line 0,{u:.0f} {x},{u:.0f}','-stroke','none','-pointsize','13','-annotate',f'+2+{u:.0f}',str(py)]
    for i,(q,t) in enumerate((rep or [])[:7]):
        m_=re.search(r' in (front|side|back): x (\d+) to (\d+), y (\d+) to (\d+)',t)
        if m_:
            v=m_[1];a0,X=off[v];xs=[a0+(int(m_[j])-X[0])/STEP*k for j in(2,3)];ys=[2*h+int(m_[j])/STEP*k for j in(4,5)];c+=['-fill','none','-stroke','black','-strokewidth','2','-draw',f'rectangle {xs[0]:.0f},{ys[0]:.0f} {xs[1]:.0f},{ys[1]:.0f}','-strokewidth','1','-stroke','none','-fill','black','-pointsize','24','-annotate',f'+{xs[1]+3:.0f}+{ys[0]:.0f}',str(i+1)]
    c+=['-stroke','none','-fill','black']
    c+=['-background','white','-gravity','NorthEast','-splice','230x0','-gravity','NorthWest']
    for i,m in enumerate(names[1:]): r=PAL[i%12];c+=['-fill','rgb(%d,%d,%d)'%tuple(int(q*255) for q in r),'-draw',f'rectangle {x+10},{h+20+i*22} {x+26},{h+36+i*22}','-fill','black','-pointsize','14','-annotate',f'+{x+32}+{h+20+i*22}',m[:22]]
    subprocess.run(c+[p],check=True)
def seen(d):
    L=[];s=d.get('seen') or [];have={p.get('name') for p in d.get('parts') or [] if isinstance(p,dict)};used=set();open_=[]
    for i,q in enumerate(s):
        if not isinstance(q,dict) or 'thing' not in q: L.append(f'line {i+1} of "seen" must look like {{"thing": "belt", "count": 1, "parts": ["belt"]}}');continue
        c=q.get('count')
        if not isinstance(c,int) or isinstance(c,bool): open_.append(q['thing']);continue
        ps=q.get('parts') or [];used|=set(ps)
        if c>0 and not ps: L.append(f'you saw "{q["thing"]}" but no part makes it yet')
        for p in ps:
            if p not in have: L.append(f'"{q["thing"]}" names a part "{p}" that does not exist')
    if open_: L.insert(0,'not answered yet in "seen" (put 0 if there is none): '+', '.join(open_))
    if len(s)<len(ASK)-2: L.append('lines were deleted from "seen". Keep every line and use "count": 0')
    return L
QUEST=['Is every piece of clothing in the painting also on your person?','Is every edge clean, with no holes, no torn bits, and no skin showing through?','Do the layers lie in the right order (belt over vest, boots over trousers)?','Does the back look finished?','Is everything held or hanging in the right place and the right size?','Is the hair and face clearly the same person?']
NEED=dict(cloth=.91,view=.84)
def buildc(a):
    n=a[0];d=js(n);need(n,'face','body');import garments,people,pieces
    if pieces.has(n) and json.load(open(pieces.folder(n)+'/wear.json'))!=d.get('wear'): lay(n,d.get('wear'));grids(n);say('"wear" had changed, so the pieces were laid on again')
    d['parts'],E0=pieces.fill(n,d.get('parts'));E=E0+garments.check(d['parts'])
    if E: raise Stop('BROKEN PARTS, fix these first:\n   '+'\n   '.join(E[:14]))
    if not d['parts']: raise Stop('"parts" is still empty. Start with the biggest pieces of clothing (step 5)')
    import dress,pieces;G=scene(n);people.wear(n);D=dress.Dress(G);bad=garments.build(D,G,d,log=1);print('BUILT',round(time.time()-T0))
    import ref
    M=D.view['back']['m'];I=ref.blur(D.img,1.);r=np.where(M.any(1))[0];y=int(r[0]+.035*(r[-1]-r[0]));x=np.where(M[y])[0];D.hairc=np.median(I[y-6:y+7,x[len(x)//4]:x[3*len(x)//4]].reshape(-1,3),0) if d['look']!='ansel' else None
    R,names=rays(D);rep,sc,cl=judge(n,D,R,names,d);picture(n,D,sc,names,rep);s=seen(d);shape=min(sc[v]['shape'] for v in sc);score=round(100*(.6*cl+.4*np.mean([sc[v]['shape'] for v in sc]))-2*len(bad)-.5*len([1 for q in s if 'answered' not in q]),1);H=folder(n)+'/history';k=len(glob.glob(H+'/*.json'))+1;B=[float(os.path.basename(p).split('_')[1][:-5]) for p in glob.glob(H+'/*.json')];shutil.copy(folder(n)+'/person.json',f'{H}/{k:03d}_{score}.json');best=max(B) if B else None
    pages.after_build(n,k,d,D,R,names);RV.after_build(K,n);say(f'BUILD {k} of {n}: score {score} out of 100'+(f' (best before: {best})' if best else ''));say(f'  skin and clothing in the right places: {cl:.0%} (need {NEED["cloth"]:.0%})   outline: '+', '.join(f'{v} {sc[v]["shape"]:.0%}' for v in sc)+f' (need {NEED["view"]:.0%} each)')
    if best and score<best-.3: say(f'WORSE than your best. Undo your last change, or run: ./kit undo {n}')
    if bad: say('PARTS THAT FAILED:\n   '+'\n   '.join(bad))
    if s: say('YOUR LIST:\n   '+'\n   '.join(s[:10]))
    if rep: say('BIGGEST DIFFERENCES, worst first:\n   '+'\n   '.join(f'{i+1}. {t}' for i,(q,t) in enumerate(rep[:7])))
    hid=[q['name'] for q in d['parts'] if q['type']!='held' and q['name'] not in names[1:]]+[m for i,m in enumerate(names[1:]) if not any((sc[v]['Q']==i+2).any() for v in sc)]
    if hid: say('HIDDEN: these parts cannot be seen from any side, so something covers them: '+', '.join(sorted(set(hid))))
    ok=cl>=NEED['cloth'] and shape>=NEED['view'] and not s and not bad;json.dump(dict(score=score,passed=bool(ok),build=k),open(folder(n)+'/last.json','w'));say(f'look at ../people/{n}/compare.png')
    since=k-1-int(np.argmax(B+[score])) if B else 0
    if ok: say(f'PASS. Now run: ./kit look {n}   to see the real thing')
    elif k>=25 or since>=6: say(f'You have tried enough. Run: ./kit undo {n}   then: ./kit look {n}')
    else: say('NOT DONE YET. Fix the first things above and build again')
class K: pass
def has(n,i): return os.path.exists(f'{HERO}/refs/{n}/{n}-5m.json' if i==7 else f'{HERO}/refs/{n}/{n}-{i}.png')
def _builds(n): return [(int(os.path.basename(q).split('_')[0]),q) for q in sorted(glob.glob(folder(n)+'/history/*.json'))]
def _cuts(im):
    """left and right edge of the front, side and back figure on a plain grey sheet"""
    b=np.median(im[:20].reshape(-1,3),0);m=(np.abs(im-b).max(2)>.09).mean(0)>.004;x=np.where(m)[0];g=np.split(x,np.where(np.diff(x)>5)[0]+1);g=[(q[0],q[-1]) for q in g if len(q)>25]
    while len(g)>3: i=min(range(len(g)-1),key=lambda i:g[i+1][0]-g[i][1]);g[i:i+2]=[(g[i][0],g[i+1][1])]
    return g if len(g)==3 else [(0,int(len(m)*.4)),(int(len(m)*.4),int(len(m)*.6)),(int(len(m)*.6),len(m))]
def _shoot(n,k,v,out):
    d=folder(n)
    if k: subprocess.run(['magick',f'{d}/shots/{k:03d}_{"front" if v=="head" else v}.png',*(['-gravity','north','-crop','46%x24%+0+0','+repage'] if v=='head' else []),out],check=True);return
    import ref
    p=f'{HERO}/refs/{n}/{n}-5.png';im=ref.sheet(n,5)[...,:3];w=im.shape[1]
    if not os.path.exists(p): raise Stop('the outfit sheet is missing')
    if v in('side2','corner'):
        import poses
        i=7 if v=='side2' else 9;p=f'{HERO}/refs/{n}/{n}-{i}.png';im=ref.sheet(n,i);M=ref.mask(im);q=poses.cuts(M,3 if i==7 else 4);j=0 if i==9 or json.load(open(f'{HERO}/refs/{n}/{n}-5m.json'))['turned'] else 1;m=M[:,q[j]:q[j+1]];y=np.where(m[12:-12].sum(1)>3)[0]+12;x=np.where(m[12:-12].sum(0)>3)[0];x0=max(0,q[j]+x[0]-10);y0=max(0,y[0]-10);subprocess.run(['magick',p,'-crop',f'{x[-1]-x[0]+20}x{y[-1]-y[0]+20}+{x0}+{y0}','+repage',out],check=True);return
    a,b=_cuts(im)[('front','side','back').index('front' if v=='head' else v)];h=im.shape[0]
    if v=='head': c=(a+b)//2;box=f'{int(h*.25)}x{int(h*.21)}+{c-int(h*.125)}+0'
    else: box=f'{b-a+30}x{h}+{max(0,a-15)}+0'
    subprocess.run(['magick',p,'-resize',f'{w}x{h}!','-crop',box,'+repage',out],check=True)
def _shots(n):
    """keep the real pictures of this build, for before and after"""
    L=json.load(open(folder(n)+'/last.json'));os.makedirs(folder(n)+'/shots',exist_ok=True)
    for v in[q for q in K.views(n) if q!='head']: shutil.copy(f'{HERO}/out/{n}/a_{v}.png',f'{folder(n)}/shots/{L["build"]:03d}_{v}.png')
K.say,K.Stop,K.folder,K.builds,K.FONT=say,Stop,folder,_builds,FONT;K.views=lambda n:list(sides_(n))+(['side2'] if has(n,7) else [])+(['corner'] if has(n,9) else [])+['head'];K.source=lambda n:folder(n)+'/person.json'
def _shoot2(n,k,v,out):
    if k and not os.path.exists(f'{folder(n)}/shots/{k:03d}_front.png'): raise Stop(f'There is no real picture of build {k} yet. Run ./kit look {n} first')
    _shoot(n,k,v,out)
K.shoot=_shoot2
sys.path.insert(0,EASY+'/lib');import review as RV,pages
pages.T=sys.modules[__name__]
def undo(a):
    n=a[0];js(n,False);L=glob.glob(folder(n)+'/history/*.json')
    if not L: raise Stop('nothing to go back to yet')
    p=max(L,key=lambda q:(float(os.path.basename(q).split('_')[1][:-5]),q));p=RV.best(K,n,p);shutil.copy(p,folder(n)+'/person.json');say(f'person.json is back to your best build ({os.path.basename(p)[:-5]})')
def sheet5(n,p,shots,W=1900):
    top=[f'{HERO}/refs/{n}/{n}-5.png']
    if len(sides_(n))<3: # nobody painted the clothes from the side: show the painted body there, never the stretched stand-in
        import ref;B=ref.body(n);a,b=int(B['side_x']),int(B['back_x'])+30;top+=['(',f'{HERO}/refs/{n}/{n}-4.png','-crop',f'{b-a}x1024+{a}+0','+repage',')','-geometry',f'+{a}+0','-composite']
    O=f'{HERO}/out/{n}/';t=p+'_t.png';subprocess.run(['magick',*[O+s+'.png' for s in shots],'-resize','x1000','+append','-resize',f'{W}x',t],check=True);subprocess.run(['magick',*top,'-resize',f'{W}x',t,'-append',p],check=True);os.remove(t)
def lookc(a):
    n=a[0];d=js(n);need(n,'rel','head');say('making a real picture. This takes two or three minutes');W=['a_'+q for q in K.views(n)+['side']*(len(sides_(n))<3) if q!='head'];[os.remove(f'{HERO}/out/{n}/{v}.png') for v in W if os.path.exists(f'{HERO}/out/{n}/{v}.png')];o=blend('hero',n,'spp',14,'size',.55,*W)
    if 'OUTFIT PROBLEMS' in o: say('these parts failed: '+[l for l in o.split('\n') if 'OUTFIT PROBLEMS' in l][0][16:500])
    sheet5(n,folder(n)+'/look.jpg',('a_front','a_side','a_back'));_shots(n);say(f'look at ../people/{n}/look.jpg: painting on top, your person below.');say(f'Then go through it piece by piece with your own eyes: ./kit review {n}');say('When a review finds nothing more, answer these with yes or no:');[say(f'  {i+1}. {q}') for i,q in enumerate(QUEST)];say(f'All yes: ./kit final {n} yes yes yes yes yes yes     Any no: fix it and build again')
def posesc(a):
    n=a[0];js(n);need(n,'rel','head');say('making pictures in T pose and A pose, hands empty. This takes about four minutes');V=('front','side','back');P=[]
    for p in('t','a'):
        o=blend('hero',n,'pose',p,'spp',14,'size',.6,*['a_'+v for v in V])
        if 'OUTFIT PROBLEMS' in o: say('these parts failed: '+[l for l in o.split('\n') if 'OUTFIT PROBLEMS' in l][0][16:500])
        P.append([f'{HERO}/out/{n}/{p}pose_{v}.png' for v in V])
    subprocess.run(['magick','(',*P[0],'+append',')','(',*P[1],'+append',')','-append','-quality','90',folder(n)+'/poses.jpg'],check=True);say(f'look at ../people/{n}/poses.jpg: T pose on top, A pose below. Send this to the user too: nothing hides the sides here')
def final(a):
    n=a[0];d=js(n);need(n,'rel','head');p=folder(n)+'/last.json';L=json.load(open(p)) if os.path.exists(p) else dict(passed=False,build=0)
    if '--anyway' not in a:
        y=[q.lower() for q in a[1:] if q.lower() in('yes','no')];lk=folder(n)+'/look.jpg'
        if not os.path.exists(lk) or os.path.getmtime(lk)<os.path.getmtime(p): raise Stop(f'You have built again since the last real picture, or never made one. Run: ./kit look {n}')
        if len(y)!=6: raise Stop(f'Look closely at people/{n}/look.jpg and answer these six questions, in order:\n   '+'\n   '.join(f'{i+1}. {q}' for i,q in enumerate(QUEST))+f'\n   Then run: ./kit final {n} yes yes yes yes yes yes   (put no where the honest answer is no)')
        if 'no' in y: raise Stop('Not finished. Fix this, then build and look again: '+' / '.join(QUEST[i] for i,q in enumerate(y) if q=='no'))
    if not L['passed'] and '--anyway' not in a: raise Stop(f'{n} has not passed yet. Keep fixing. Only if the tool said you have tried enough: ./kit final {n} --anyway')
    if not L['passed'] and L['build']<12: raise Stop(f'only {L["build"]} builds so far. Keep fixing the things the tool lists. --anyway works from build 12')
    RV.gate(K,n,'--anyway' in a)
    say('final quality. This takes about ten minutes');blend('hero',n,'bake','N',4096,'fresh','match',3,'spp',64,'full','threeq','rear','port','blend');O=f'{HERO}/out/{n}';subprocess.run(['magick',*[f'{O}/{v}.png' for v in('port','full','threeq','rear')],'-resize','x1300','+append','-quality','92',f'{O}/{n}-final.jpg'],check=True);say(f'DONE. Show the user: heroes/out/{n}/{n}-final.jpg'+('' if L['passed'] else '   Say clearly that it did NOT pass'));say(f'the 3D file is heroes/out/{n}/{n}.blend')
def clothesdoc(a):
    import garments;t=open(EASY+'/lib/clothes-head.md').read().replace('{{COLOURS}}',', '.join(garments.COLOURS)).replace('{{PAINT}}',', '.join(garments.PAINT));open(EASY+'/CLOTHES.md','w').write(t+'\n'+garments.doc());say('CLOTHES.md written')
C=dict(new=new,eyes=eyesc,zoom=zoom,colour=colourc,body=bodyc,head=headc,build=buildc,undo=undo,look=lookc,poses=posesc,wear=wearc,final=final,clothesdoc=clothesdoc);C.update({k:(lambda a,g=g:g(K,a)) for k,g in RV.CMDS.items()})
A=sys.argv[sys.argv.index('--')+1:]
try:
    if not A or A[0] not in C: raise Stop('Commands: new, wear, eyes, zoom, colour, body, head, build, look, poses, review, judge, judged, fault, refault, check, fixed, leave, clean, pick, undo, final. See INSTRUCTIONS.md')
    if A[0]!='clothesdoc' and len(A)<2: raise Stop(f'Say which person: ./kit {A[0]} <name>')
    C[A[0]](A[1:])
except Stop as e: say('STOP:',e)
except Exception as e: traceback.print_exc();say(f'STOP: the tool itself broke ({type(e).__name__}: {str(e)[:160]}). This is not your mistake. Tell the user and name the newest file in easy/logs')
