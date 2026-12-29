"""Short words for work/NAME/make.py:  import sys;sys.path.insert(0,'lib');from words import *   Numbers: x to the figure's own left (right in the front picture), y minus = front, z up; the figure is 2.0 high."""
import json,math,os,random,sys
P=[];MAT={};SET=dict(scale=2.,ambient=.8,depth=.7,pictures=1.,light='flat',glow=.35);M=dict(mirror=True);R=random.Random(1)
def mat(name,like,colour,dark=None,light=None,**k): MAT[name]=dict(like=like,colour=colour,**({'dark':dark} if dark else {}),**({'light':light} if light else {}),**k)
def small(q): # the thinnest measure of a small shape, so that it comes out round
    t=q['type'];return q['size'] if t=='stud' else q['r']*2.2 if t=='ring' else min(q['size']) if t=='ball' and not isinstance(q['size'],(int,float)) else q['thick']*3.6 if t=='strap' else None
def pc(name,material,shapes,**k):
    S=[q for s in shapes for q in(s if isinstance(s,list) else [s])]
    if 'step' not in k and 'fine' not in k and S and all(small(q) for q in S): n=min(small(q) for q in S);n<.08 and k.update(step=round(max(.0012,min(.004,n/16)),4))
    P.append(dict(name=name,material=material,shapes=S,**k))
def generated():
    """stands before the lines of extra.py: what is new or has other shapes after it was made by hand"""
    global AUTO;AUTO={p['name']:json.dumps(p['shapes'],sort_keys=True,default=str) for p in P}
AUTO=None
def piece(name):
    """a piece the kit has made, to change it in extra.py: piece('strap')['shapes']=[tube(...)]"""
    q=next((p for p in P if p['name']==name),None)
    if q is None: sys.exit(f'STOP: extra.py: there is no piece "{name}". There are: '+', '.join(p['name'] for p in P))
    return q
def remove(*names):
    """takes pieces out again that the kit has made"""
    for n in names: P.remove(piece(n))
def save(**k):
    if AUTO is not None:
        for p in P:
            if AUTO.get(p['name'])!=json.dumps(p['shapes'],sort_keys=True,default=str): p['hand']=True
    SET.update(k);d=os.path.dirname(os.path.abspath(sys.argv[0]));n=[p['name'] for p in P];two={x for x in n if n.count(x)>1}
    if two: sys.exit(f'STOP: two pieces have the same name: {two}')
    bad={p['material'] for p in P}-set(MAT)
    if bad: sys.exit(f'STOP: no mat(...) line for: {bad}')
    json.dump(dict(SET,materials=MAT,pieces=P),open(d+'/figure.json','w'),indent=0);print(len(P),'pieces ->',d+'/figure.json')
def join(name):
    """sets another figure on this one, at the place ./kit seat found: join('NAME_head')"""
    h=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(sys.argv[0]))),name);q=json.load(open(h+'/figure-pictures.json'))['seat'];SET.setdefault('joins',[]).append(dict(name=name,**q))
def ball(at,size,**k): return dict(type='ball',at=at,size=size,**k)
def tube(points,r,**k): return dict(type='tube',points=points,r=r,**k)
def rope(points,r,**k): return dict(type='rope',points=points,r=r,phase=round(R.uniform(0,6),2),**k)
def rings(*r,**k): return dict(type='rings',rings=[list(q) for q in r],**k)
def box(at,size,**k): return dict(type='box',at=at,size=size,**k)
def blocks(a,b,count,**k): return dict(type='blocks',**{'from':a,'to':b},count=count,**k)
def ring(at,radius,r,normal=None,**k): return dict(type='ring',at=at,radius=radius,r=r,**({'normal':normal} if normal else {}),**k)
def plate(outline,at,thick,**k): return dict(type='plate',outline=outline,at=at,thick=thick,**k)
def stud(at,size,on,**k): return dict(type='stud',at=at,size=size,on=on,**k)
def strap(on,points,wide,thick,**k):
    if k.get('stitch'): k['stitch']=min(float(k['stitch']),thick*.25) # how deep the seam groove is, never deeper than the strap
    return dict(type='strap',on=on,points=points,wide=wide,thick=thick,**k)
def wear(over,thick,outline=None,**k): return dict(type='wear',over=over,thick=thick,**({'outline':outline} if outline else {}),**k)
def traced(over,thick,area,view='front',gap=0.,**k):
    """a flat ornament cut out exactly as the picture shows it. area: [across from, across to, up from, up to] or an outline round it"""
    t={q:k.pop(q) for q in('grow','calm','match','also','colour','picture') if q in k};a=area if isinstance(area[0],list) else [[area[0],area[2]],[area[1],area[2]],[area[1],area[3]],[area[0],area[3]]]
    return wear(over,thick,a,gap=gap,round=.0012,seen=dict(front='front',back='back',side='left')[view],traced=dict(view=view,**t),**k)
def circle(x,z,r,n=32): return [[x+r*math.cos(a*2*math.pi/n),z+r*math.sin(a*2*math.pi/n)] for a in range(n)]
def oval(cx,cy,cz,rx,ry,n=20,a0=0,a1=360,tilt=0.): return [[cx+rx*math.sin(math.radians(a0+(a1-a0)*i/n)),cy-ry*math.cos(math.radians(a0+(a1-a0)*i/n)),cz-tilt*math.cos(math.radians(a0+(a1-a0)*i/n))] for i in range(n+1)]
def stitches(on,line,step=.038,long=.62,r=.0052):
    """hand stitches along a line of 3D points; every stitch lies on the piece "on" """
    L=[0.]
    for a,b in zip(line,line[1:]): L.append(L[-1]+math.dist(a,b))
    def at(s):
        for i in range(len(L)-1):
            if s<=L[i+1] or i==len(L)-2: t=(s-L[i])/(L[i+1]-L[i]+1e-9);return [x+(y-x)*t for x,y in zip(line[i],line[i+1])]
    n=max(1,round(L[-1]/step));return [tube([at((i+.5+k*long/2)*L[-1]/n) for k in(-1,0,1)],[r*.8,r,r*.8],on=on,hug=True,lift=[-.001,.0035,-.001]) for i in range(n)]
def measured(z0,z1,x=None,y=None,**k):
    """a body whose width and depth are read off the pictures between two heights. x, y: [from, to] = look only there (one leg, the trunk without the arms). skip=[[z,z],...]: heights where something else sticks out in the front picture, skip_side the same for the side picture. calm=1 keeps every fold, 20 = smooth"""
    k.setdefault('calm',3.);k.setdefault('picture','dressed');return dict(type='measured',z=[z0,z1],**({'x':x} if x else {}),**({'y':y} if y else {}),**k)
def band(on,z0,z1,thick,**k):
    """a belt or cuff all the way round"""
    return wear(on,thick,z=[z0,z1],gap=k.pop('gap',.002),**k)
def _n(v): l=math.sqrt(sum(a*a for a in v)) or 1.;return [a/l for a in v]
def _x(a,b): return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def hand(wrist,tips,wide,thumb=(0,-1,0),fat=1.,curl=.35,fingers=4,spread=.12):
    """a whole hand from the wrist to the finger tips. wide: across the knuckles. thumb: the side the thumb is on (front = [0,-1,0]). The palm looks to the body. curl 0 = flat, 1 = fist"""
    A=[b-a for a,b in zip(wrist,tips)];ln=math.sqrt(sum(a*a for a in A));D=_n(A);t=sum(a*b for a,b in zip(thumb,D));S=_n([a-t*b for a,b in zip(thumb,D)]);N=_x(D,S);N=[-a for a in N] if N[0]*(1 if wrist[0]>=0 else -1)>0 else N # N: where the palm looks, to the body
    at=lambda d,s,n:[round(wrist[i]+D[i]*d*ln+S[i]*s*wide+N[i]*n*wide,4) for i in range(3)];r=wide/fingers*.56*fat;o=[tube([at(-.06,0,0),at(.16,0,0)],[wide*.33*fat,wide*.36*fat],flat=.78,up=N),tube([at(.14,0,0),at(.34,.02,.02),at(.50,0,.03)],[wide*.40,wide*.47,wide*.44],flat=.52*fat,up=N,melt=wide*.12)]
    for i in range(fingers):
        s=(i-(fingers-1)/2)/fingers;L=[.94,1.,.97,.84][i] if fingers==4 else 1.;c=curl;s2=s*(1+spread) # i=0: little finger side
        L=L if fingers!=4 else [.84,.96,1.,.94][i];o.append(tube([at(.40,s,.02),at(.50,s,.0),at(.50+.24*L,s2,.05+.10*c),at(.50+.36*L,s2,.10+.38*c),at(.50+.50*L-.10*c,s2,.14+.80*c)],[r*.95,r*1.08,r*1.0,r*.98,r*.78],melt=wide*.035 if i else wide*.06))
    o.append(tube([at(.16,.30,.10),at(.34,.52,.22),at(.52,.60,.34),at(.66,.56,.44)],[r*1.15,r*1.22,r*1.08,r*.82],melt=wide*.10));return o
def buckle(on,at,w,h,r=None,seen='front',lift=.006):
    """a frame with its pin, lying on a strap. at: [across, up]"""
    r=r or min(w,h)*.10;return [ring(at,[w/2-r,h/2-r],r,on=on,seen=seen,lift=lift+r*.6,square=6),tube([[at[0]-w*.45,at[1]],[at[0]+w*.42,at[1]]],r*.7,on=on,seen=seen,lift=lift+r*1.6)]
def rivets(on,line,count,size,seen='front'):
    """rivets at even distances along a line [[across, up], ...]"""
    L=[0.]
    for a,b in zip(line,line[1:]): L.append(L[-1]+math.dist(a,b))
    o=[]
    for i in range(count):
        s=L[-1]*(i/(count-1) if count>1 else .5);j=next(k for k in range(len(L)-1) if s<=L[k+1]+1e-9);t=(s-L[j])/(L[j+1]-L[j]+1e-9);o.append(stud([line[j][m]+(line[j+1][m]-line[j][m])*t for m in(0,1)],size,on,seen=seen))
    return o
# ---- items of the parts maps (./map NAME, ./kit parts NAME). A part is called item.f1 (front), item.s1 (side), item.b1 (back); item.f = all of them, item.fL / item.fR = those on the figure's own left / right
def _here(): return os.path.dirname(os.path.abspath(sys.argv[0]))
def _parts(): return json.load(open(os.path.join(_here(),'parts.json')))['parts']
def body(part,side=None,x=None,**k):
    """a round body, measured: width from the front picture, depth from the side picture, at 70 heights"""
    k.setdefault('calm',3.);i=part.split('.')[0]
    if k.get('rim'): k['v']=_stamp()
    return dict(type='measured',of=part,side=side if side is not None else i+'.s' if any(q.startswith(i+'.s') for q in _parts()) else None,**({'x':x} if x else {}),**k)
def droop(part,side,r=.055):
    """a wide sleeve on an arm that is held out: cloth that hangs down from the line between shoulder and hand. side: the piece of the sleeve that the side picture shows. r: half its thickness"""
    return dict(type='droop',front=part,side=side,r=r)
def hang(part,side=None,thick=.02,board=False):
    """cloth that hangs free (the end of a sash, a cape, a loincloth): a thin curved sheet, outline from the front or back picture, its way round the body from the side"""
    return dict(type='hang',front=part,side=side or part.split('.')[0]+'.s',thick=thick,**({'board':True} if board else {}))
def _stamp():
    import hashlib
    return hashlib.md5(str(os.path.getmtime(os.path.join(_here(),'parts.json'))).encode()+open(os.path.join(_here(),'parts.txt'),'rb').read()).hexdigest()
def bell(item,trim=None,half='',thick=.014,under=()):
    """cloth that ends open, seen into: a wide sleeve (half 'L' or 'R'), a shoulder cape, a free skirt. A thin hollow wall with a clean rim"""
    return dict(type='bell',what=item,trim=trim,half=half,thick=thick,under=list(under),v=_stamp())
def belltrim(item,trim,out=.006,half='',thick=.014,under=()):
    """the band along the rim of a bell"""
    return dict(type='belltrim',what=item,trim=trim,half=half,thick=thick,out=out,under=list(under),v=_stamp())
def hem(on,out=.01,belt=None):
    """a band along the lower edge of a body(..., rim=...). belt: the item that runs round the middle of the body instead"""
    return dict(type='hem',on=on,out=out,v=_stamp(),**({'belt':belt} if belt else {}))
def within(shape,skirt):
    """legs under a skirt that is open in front: they stay inside it"""
    return dict(type='within',shape=shape,skirt=skirt,v=_stamp())
def standing(shape,brim,down=.1):
    """the crown of a hat, cut off along the brim it stands on"""
    return dict(type='standing',shape=shape,brim=brim,down=down,v=_stamp())
def cuff(item,on,half,thick=.016):
    """a wide stiff cuff round an arm: a short tube, open at both ends"""
    return dict(type='cuff',what=item,on=on,half=half,thick=thick,v=_stamp())
def forearm(shape,sleeve,trim,half):
    """a hand with an arm that runs up into a hollow sleeve"""
    return dict(type='forearm',shape=shape,sleeve=sleeve,trim=trim,half=half,v=_stamp())
def cutout(part,side=None,rim=.4,into=None):
    """a flat thing cut out of a sheet or baked: cookie, paper, felt, cardboard. Its outline from the front, its thickness from the side, a flat face and a rounded rim"""
    return dict(type='cutout',front=part,side=side or part.split('.')[0]+'.s',rim=rim,**({'into':into} if into else {}))
def human_hand(item,half,sex='man'):
    """a real hand with five fingers, posed to the joints that the pictures show"""
    return dict(type='humanhand',item=item,half=half,sex=sex)
def finger_rings(item,hand,half,thick=.006,sex='man'):
    return dict(type='fingerrings',item=item,hand=hand,half=half,thick=thick,sex=sex)
def human(sex='man',beard=.02):
    """a realistic person's head: real lids, sockets, nose, lips and ears, fitted to the pictures. beard: how far a beard stands off the skin"""
    return dict(type='human',sex=sex,beard=beard)
def join_to(shape,into,melt=.05):
    """flows into the piece `into`, which has the same skin: leg into belly, wrist into hand"""
    return {'type':'joined','shape':shape,'into':into,'melt':melt}
def tuck(shape,into,below):
    """the top of a leg that goes up inside the body: above the height 'below' nothing of it stands out of the piece 'into'"""
    return {'type':'tucked','shape':shape,'into':into,'from':below}
def sole(shape,under,top):
    """a sole: the shape, but only as wide as the boot above it"""
    return dict(type='footprint',shape=shape,under=under,top=top)
def heel(part,across,under,top):
    """a sole with a high heel: the outline of the side picture, as wide as the boot above it"""
    return dict(type='footprint',shape=slab(part,across,round=.006),under=under,top=0.,upto=top,out=.004)
def eyeballs(): return dict(type='eyeballs')
def lids(item,**k):
    """sockets and lids for the eyes on the maps, made in the face this stands in, before its nose. size: ball against opening (1.1), flat: 1 = round ball, lid: thickness"""
    return dict(type='lids',of=item,**k)
def eyeball(item,on): return dict(type='eyeball',of=item,on=on)
def turned(part,side=None,down=.12,**k):
    """a thing as if made on a lathe, also leaning: hat, bottle, pipe"""
    return dict(type='turned',front=part,side=side or part.split('.')[0]+'.s1',down=down,**k)
def _long(type,item,on,**k):
    import rods_v as RV
    return dict(type=type,item=item,on=on,v=RV.version(os.path.join(_here(),'parts.json')),**k)
def rod(item,on=(),**k):
    """a long round thing (handle, spout, wire arm, pipe, tail): its middle line, thickness and wires are measured. half: 'L' or 'R'. wires: how many lie side by side"""
    return _long('rod',item,on,**k)
def cage(item,on=(),**k):
    """thin wires round an axis: whisk, bird cage, lantern. wires: how many"""
    return _long('cage',item,on,**k)
def pot(item,**k):
    """a thing made on a lathe that stands upright: pot, bowl, bell, teapot body"""
    return _long('pot',item,(),**k)
def disc(item,on,**k):
    """round lids, buttons, coins that lie on something"""
    return _long('disc',item,on,**k)
def beads(item,on=(),**k):
    """a string of equal round beads that touch each other and lie on something. r: half the thickness of a bead"""
    return _long('beads',item,on,**k)
def balloon(item,on=(),**k):
    """smooth inflated bodies, one for every spot of the item: balls, sausages, lying rings"""
    return _long('balloon',item,on,**k)
def knob(item,on,**k):
    """beads, balls, knobs"""
    return _long('knob',item,on,**k)
def coil(item,on=(),**k):
    """wire wound round something, or a spring. wires: how many turns"""
    return _long('coil',item,on,**k)
def limb(part,side=None,**k):
    """an arm, a sleeve or a leg that leans: built along its own middle line. up, down: how far it goes on inside its neighbours"""
    return dict(type='limb',front=part,side=side or part.split('.')[0]+'.s1',**k)
def cushion(part): return dict(type='lone',of=part) # only one picture shows it: as thick as it is wide
def solid(part,side=None,soft=.8,**k): return dict(type='hull',of=part,side=side or part.split('.')[0]+'.s',soft=soft,**k)
def mass(item,on,soft=.9,**k):
    """thick hair or fur round a head: as big as its outlines in the front and the side picture, and nothing of it where a picture shows the pieces 'on' in front"""
    return dict(type='mass',of=item,on=on,soft=soft,**k)
def slab(part,deep,**k): return dict(type='slab',of=part,deep=deep,**k)
def layer(on,item,thick,views='fsb',puff=0.,holes=False,mend=.02,skip=(),under=(),**k):
    """what lies on something, with its exact outline from all pictures. on: piece or pieces. puff: rounded edges that wide. holes=True keeps its holes"""
    Q={a:q for a,q in _parts().items() if q['item']==item}
    same=lambda p,q:(min(p['z'][1],q['z'][1])-max(p['z'][0],q['z'][0]))/(max(p['z'][1],q['z'][1])-min(p['z'][0],q['z'][0]))
    F=[q for q in Q.values() if q['view']!='side'];there=lambda a,s:not F or any(max(q['u'][0]*s,q['u'][1]*s)>.2*(q['u'][1]-q['u'][0]) and same(Q[a],q)>.12 for q in F);N=lambda v:[a for a,q in Q.items() if q['view']==v];V={}
    if 'f' in views: V['front']=f'{item}.f' if N('front') else None
    if 'b' in views: V['back']=f'{item}.b' if N('back') else None
    if 's' in views:
        for s,n in((1,'left'),(-1,'right')): L=[a for a in N('side') if there(a,s) and a not in skip];V[n]=(f'{item}.s' if len(L)==len(N('side')) else L) or None
    if under: # what lies on this layer alone: the layer is there beneath it too
        U_={q['item']+'.'+q['view'][0] for q in _parts().values()}
        for v,p in V.items():
            m=[f'{u}.{"s" if v in("left","right") else v[0]}' for u in under if f'{u}.{"s" if v in("left","right") else v[0]}' in U_]
            if p and m: V[v]=([p] if isinstance(p,str) else list(p))+m
    return [dict(type='wrap',of=item,on=on,thick=thick,views=V,holes=holes,mend=0. if holes else mend,**({'puff':puff} if puff else {}),**k)]
def glasses(item,on,**k):
    """spectacles: round wire rims that stand free in front of the face, and the two arms that run back along the head"""
    return [dict(type='glasses',of=item,on=on,**k)]
def hoops(item,turn=35):
    """rings that hang free (earrings, a nose ring, a ring on a strap). turn: how far they stand turned, so that they are seen as rings from the front and from the side"""
    Q=[q for q in _parts().values() if q['item']==item];F=[q for q in Q if q['view']=='front'] or [q for q in Q if q['view']=='back'];S_=[q for q in Q if q['view']=='side'];o=[]
    hm=max(q['z'][1]-q['z'][0] for q in F)
    for q in F:
        h=q['z'][1]-q['z'][0]
        if h<hm*.5: continue
        R=h/2;x=sum(q['u'])/2;z=sum(q['z'])/2;s_=[p for p in S_ if min(p['z'][1],q['z'][1])>max(p['z'][0],q['z'][0])];y=sum(max(s_,key=lambda p:p['z'][1]-p['z'][0])['u'])/2 if s_ else 0.;r=R*.17;a=math.radians(turn)*(1 if x>0 else -1)
        o.append(ring([round(x,4),round(y,4),round(z,4)],round(R-r,4),round(r,4),[-round(math.sin(a),4),round(math.cos(a),4),0]))
    return o
def loop(part,on,fit,**k):
    """a closed ring or buckle frame worked out from the piece the picture shows. fit: across, up, half width, half height, turn, corner (2 round, 5 square), half the bar"""
    return dict(type='loop',of=part,on=on,loop=fit,**k)
def plates(on,item,thick=.02,inside=.5,skip=(),**k):
    """stiff flat things that stand off (window frames, shields, medals): outline from the picture that shows them face on, depth from the picture that shows them edge on"""
    Q={a:q for a,q in _parts().items() if q['item']==item};o=[];w=lambda q:q['u'][1]-q['u'][0]
    def same(p,q): return (min(p['z'][1],q['z'][1])-max(p['z'][0],q['z'][0]))/(max(p['z'][1],q['z'][1])-min(p['z'][0],q['z'][0]))>.6
    import pairs as PT
    tw=PT.twins(json.load(open(os.path.join(_here(),'parts.json'))))
    for a,p in Q.items():
        if a in tw or a in skip: continue
        E=[q for q in Q.values() if q['view']!=p['view'] and (p['view']=='side')!=(q['view']=='side') and same(p,q)]
        if p['view']=='front': E=[q for q in E if sum(q['u'])<0]
        if p['view']=='back': E=[q for q in E if sum(q['u'])>0]
        thin=[q for q in E if w(q)<w(p)*.7];wide=[q for q in E if w(q)*.7>w(p)]
        if thin and p['view']=='side':
            for s in(1,-1):
                q=next((q for q in thin if sum(q['u'])*s>0),None)
                if q: u=q['u'];o.append(dict(type='slab',of=a,deep=[u[0]-(w(q)*inside if s>0 else 0),u[1]+(w(q)*inside if s<0 else 0)],also=next(k_ for k_,v_ in Q.items() if v_ is q),holes=True,round=.006,**k))
        elif thin: q=thin[0];u=q['u'];f=p['view']=='front';o.append(dict(type='slab',of=a,deep=[u[0]-(0 if f else w(q)*inside),u[1]+(w(q)*inside if f else 0)],also=next(k_ for k_,v_ in Q.items() if v_ is q),holes=True,round=.006,**k))
        elif E and not wide and p['full']>.7: # as deep as it is wide: a knob
            if p['view']=='front': o.append(dict(type='hull',of=a,side=next(k_ for k_,v_ in Q.items() if v_ is E[0]),soft=.6))
        elif not wide:
            for m in ([False,True] if p['view']=='side' and any(sum(q['u'])<0 for q in E) else [False]): o.append(dict(type='wear',over=on,thick=thick,gap=.001,puff=thick*.6,facing=.5,traced=dict(part=a,view=p['view'],holes=True,flip=m)))
    return o
def studs(on,item,thick=.008,**k): return [dict(type='studs',of=item,on=on,thick=thick,**k)]
def glove(part,**k):
    """a hand from the parts of the maps: wrist, tips and width are read off the pictures"""
    i=part.split('.')[0];Q=_parts();s=1 if not part.endswith('R') else -1;f=max((q for q in Q.values() if q['item']==i and q['view']=='front' and sum(q['u'])*s>0),key=lambda q:q['area']);d=max((q for q in Q.values() if q['item']==i and q['view']=='side'),key=lambda q:q['area']);e=f['ends'];h=d['ends']
    k.setdefault('fat',1.);return hand([e['top'],h['top'],f['z'][1]],[e['low'],h['low'],f['z'][0]],h['wide']*.9,**k)
def loose(item):
    """loose things on a drawn head, by their kind in parts.txt: locks (ponytail, bun), ribbon, ornament"""
    import hashlib
    h=hashlib.md5()
    for q in('anime.py','locks.py','cloth.py'): h.update(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),q),'rb').read())
    h.update(str(os.path.getmtime(os.path.join(_here(),'parts.json'))).encode());h.update(open(os.path.join(_here(),'parts.txt'),'rb').read());return dict(type='loose',what=item,v=h.hexdigest())
def anime(part='face'):
    """an anime face fitted to the pictures. part: face (skin with pointed nose and chin), eyes, lashes, lines (mouth, nose mark and lid folds as thin ink)"""
    import hashlib
    h=hashlib.md5(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'anime.py'),'rb').read());h.update(str(os.path.getmtime(os.path.join(_here(),'parts.json'))).encode());return dict(type='anime',face=part,v=h.hexdigest()) # v: built again when the kit or the maps change
