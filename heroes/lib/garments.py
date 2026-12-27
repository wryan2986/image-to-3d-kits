# outfit from people/<name>/person.json: every number is a pixel read off the outfit sheet (sheet 5) or the props sheet (sheet 6)
import numpy as np,math,difflib
class Bad(Exception): pass
POSES=dict(
 arms_down=dict(r=dict(u=(-.46,.02,-1),l=(-.30,-.30,-1),h=(-.12,-.26,-1),curl=(18,20,12)),l=dict(u=(.46,.02,-1),l=(.30,-.30,-1),h=(.12,-.26,-1),curl=(18,20,12))),
 fists_down=dict(r=dict(u=(-.46,.02,-1),l=(-.30,-.30,-1),h=(-.12,-.26,-1),curl=(48,58,34),palm=(0,-1,.2)),l=dict(u=(.46,.02,-1),l=(.30,-.30,-1),h=(.12,-.26,-1),curl=(48,58,34),palm=(0,-1,.2))),
 hold_right=dict(r=dict(u=(-.42,-.10,-1),l=(-.42,-.95,.16),h=(-.05,-1,.04),curl=(62,74,44),palm=(0,0,1)),l=dict(u=(.42,.04,-1),l=(.26,-.22,-1),h=(.10,-.20,-1),curl=(14,16,10))),
 hold_both=dict(r=dict(u=(-.42,-.10,-1),l=(-.42,-.95,.20),h=(-.05,-1,.04),curl=(62,74,44),palm=(0,0,1)),l=dict(u=(.34,.02,-1),l=(.10,-.42,-1),h=(.02,-.40,-1),curl=(62,74,44),palm=(0,-1,.35))),
 offer_right=dict(r=dict(u=(-.40,.02,-1),l=(-.28,-1,.10),h=(-.10,-1,.12),curl=(26,30,20),palm=(-1,0,.05)),l=dict(u=(.48,.18,-1),l=(-.10,-.55,-1),h=(-.10,-.8,-.7),curl=(46,56,30),palm=(.35,-.6,.6))),
 as_painted=None)
SHOW=dict( # only for looking at someone from all round: empty hands, nothing in the way
 t=dict(r=dict(u=(-1,.03,0),l=(-1,-.04,0),h=(-1,-.02,-.02),curl=(6,8,5),palm=(0,-1,0)),l=dict(u=(1,.03,0),l=(1,-.04,0),h=(1,-.02,-.02),curl=(6,8,5),palm=(0,-1,0))),
 a=dict(r=dict(u=(-1,.02,-1),l=(-1,-.08,-1),h=(-.9,-.05,-1),curl=(10,12,8),palm=(0,-1,0)),l=dict(u=(1,.02,-1),l=(1,-.08,-1),h=(.9,-.05,-1),curl=(10,12,8),palm=(0,-1,0))))
class Col(tuple): pass
def hexed(v):
    """'#8A5A2B' or '#8A5A2B metal' read off the picture"""
    import re
    m=re.fullmatch(r'#([0-9a-fA-F]{6})( metal| shiny)?',v.strip()) if isinstance(v,str) else None
    if not m: return None
    c=[int(m[1][i:i+2],16)/255 for i in(0,2,4)];c=tuple(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in c);return c,m[2]
COLOURS=dict(gold=((.80,.48,.13),.28,1),silver=((.62,.63,.66),.25,1),iron=((.10,.085,.075),.42,.85),dark_leather=((.075,.036,.018),.5,0),brown_leather=((.22,.10,.045),.5,0),black=((.015,.014,.014),.5,0),white=((.70,.66,.58),.8,0),linen=((.58,.46,.32),.85,0),dark_red=((.10,.012,.010),.55,0),red=((.40,.03,.02),.6,0),blue=((.02,.05,.22),.6,0),green=((.05,.09,.025),.7,0),rope=((.42,.24,.08),.8,0),wood=((.16,.070,.028),.5,0))
FURS=dict(white=((.40,.33,.26),(.93,.88,.80)),brown=((.050,.022,.010),(.30,.16,.08)),grey=((.10,.095,.09),(.55,.52,.48)),blond=((.150,.050,.017),(.90,.53,.33)))
PAINT=dict(cloth=dict(rough=.84,micro='cloth',gold=0,bump=.7,sheen=.12,spec=.25),velvet=dict(rough=.82,micro='leather',bump=.6,spec=.15),leather=dict(rough=.52,micro='leather',spec=.45),metal=dict(rough=.34,metal=.9,micro='steel',spec=.5),fine_cloth=dict(rough=.60,micro='fine',bump=.6,sheen=.1))
LOOSE=dict(tight=.006,normal=.010,loose=.017,thick=.024)
NUM,INT='number','whole number'
PT='[x, y]';PTS='list of [x, y]';ROWS='[top y, bottom y]';RECT='[left, top, right, bottom]'
PC='name of one of the pieces';VIEW=('front','side','back');COL=Col(COLOURS);FCOL=Col(FURS);PNT=tuple(PAINT);LS=tuple(LOOSE);ZN=('body','arms','legs')
# type: (what it is, needed fields, optional fields with defaults)
CAT={
 'fitted':('Cloth or armour that follows the body: shirt, bodice, vest, trousers, sleeve, bracer. Give its outline on the front picture and on the back picture. side is an extra outline on the side picture, for the edge under the arm; most pieces do not need it.',dict(zone=ZN,material=PNT),dict(front=(PTS,None),back=(PTS,None),side=(PTS,None),outline=(('whole','half','pair'),'whole'),fit=(LS,'normal'),piece=(PC,None),folds=(NUM,1.0),trim=(COL,None),covers_shoulder=(bool,False))),
 'trousers':('Trousers, leggings or tights: both whole legs, all round. No outline needed. top is the row of the waist; bottom is the row of the hem (leave it out when boots cover the hem).',dict(top=INT,material=PNT),dict(bottom=(INT,None),fit=(LS,'normal'),folds=(NUM,1.0))),
 'sleeves':('A pair of sleeves or bracers, all round the arm. Give only two short lines across an arm in the FRONT picture: top_edge is the line nearest the shoulder, bottom_edge the line nearest the hand. Each line is two points, one on each side of the arm. Are the two arms different? Make one part for each arm, with "arms": "one", and draw the lines on the arm you mean.',dict(top_edge='[[x, y], [x, y]]',bottom_edge='[[x, y], [x, y]]',material=PNT),dict(arms=(('both','one'),'both'),piece=(PC,None),fit=(LS,'normal'),folds=(NUM,1.0),trim=(COL,None))),
 'gloves':('Gloves that cover the whole hand and all fingers. top_edge is one short line across the arm in the FRONT picture, where the glove begins: two points, one on each side of the arm. Only one glove? Use "arms": "one" and draw the line on that arm. A long cuff over it is a "sleeves" part.',dict(top_edge='[[x, y], [x, y]]',material=PNT),dict(arms=(('both','one'),'both'),trim=(COL,None))),
 'skirt':('Cloth that hangs loose from the waist or hips: skirt, coat tails, robe. The tool reads the outer edges off the picture. Outlines are only needed if it does not go all the way round, or if its hem is not straight: then give front, back and side, following every point of the hem.',dict(rows=ROWS,material=PNT),dict(front=(PTS,None),back=(PTS,None),side=(PTS,None),outline=(('whole','half','pair'),'whole'),left_edge=(PTS,None),piece=(PC,None),right_edge=(PTS,None),folds=(NUM,1.0),trim=(COL,None))),
 'panel':('An extra layer lying on something you already made: flap, collar piece, pocket, armour plate, rolled cuff.',dict(on='name',material=PNT),dict(front=(PTS,None),back=(PTS,None),outline=(('whole','half','pair'),'whole'),raise_=(NUM,.006),piece=(PC,None),puffy=(NUM,0.),trim=(COL,None))),
 'belt':('A belt round the waist.',dict(front_rows=ROWS,material=PNT),dict(back_rows=(ROWS,None))),
 'boots':('A pair of boots. top is the row where they start. cuff is the turned-down part, if any.',dict(top=INT),dict(piece=(PC,None),cuff=(ROWS,None),heel=(bool,True),sole=(COL,'dark_leather'))),
 'shoes':('A pair of low shoes.',dict(),dict(heel=(bool,False),sole=(COL,'dark_leather'))),
 'shirt_collar':('A folded, open shirt collar. front_y and back_y are the rows where it meets the neck.',dict(front_y=INT,back_y=INT,colour=COL),dict(size=(NUM,1.0))),
 'strap':('A flat strap through points on one picture. Use 3 or more points.',dict(view=VIEW,points=PTS,width=NUM,colour=COL),dict(twin=(bool,False))),
 'rope':('A twisted rope or braid through points on one picture.',dict(view=VIEW,points=PTS,width=NUM,colour=COL),dict(twin=(bool,False))),
 'laces':('Criss-cross lacing. left and right are the holes, top to bottom, the same number on each side.',dict(view=VIEW,left=PTS,right=PTS,colour=COL),dict(holes=(COL,None),width=(NUM,2.4),twin=(bool,False))),
 'buckle':('A square buckle.',dict(view=VIEW,at=PT,size='[width, height]',colour=COL),dict(twin=(bool,False))),
 'ring':('A metal ring lying on the clothes.',dict(view=VIEW,at=PT,size=NUM,colour=COL),dict(twin=(bool,False))),
 'studs':('Round studs or buttons. One point for each.',dict(view=VIEW,points=PTS,size=NUM,colour=COL),dict(twin=(bool,False))),
 'medallion':('One big round ornament. painted: true takes its pattern from the picture under it; then colour is only the colour of its edge.',dict(view=VIEW,at=PT,size=NUM,colour=COL),dict(ring=(COL,None),painted=(bool,False),twin=(bool,False))),
 'fur':('Fur growing on something you already made. Give the outline of the furry area.',dict(on='name',colour=FCOL),dict(front=(PTS,None),back=(PTS,None),outline=(('whole','half','pair'),'whole'),length=(NUM,.045))),
 'pouch':('A round thing hanging on the clothes, cut out of the props sheet: bag, bottle, horn. from_props is the box round it on grid-props.png; at is its top middle; height is how tall it is on the outfit picture.',dict(from_props=RECT,view=VIEW,at=PT,height=NUM),dict(finish=(('leather','metal','cloth'),'leather'),twin=(bool,False))),
 'held':('A weapon or tool in a hand, cut out of the props sheet. grip is how far down from its top the hand holds it (0 = top, 1 = bottom). length_cm is its real length. strapped: true for a shield: it lies in front of the hand instead of going through it. curved_cm bends a shield round the arm.',dict(from_props=RECT,hand=('right','left'),length_cm=NUM,grip=NUM),dict(shape=(('flat','round'),'flat'),thick_cm=(NUM,3.),points=(('up','down','forward'),'up'),finish=(('leather','metal','cloth'),'metal'),piece=(PC,None),strapped=(bool,False),curved_cm=(NUM,0.))),
}
def kind(t): return t if isinstance(t,str) else 'true or false' if t is bool else ('a colour read off the picture ("#8A5A2B"'+(', or "#C9A24B metal" for metal' if 'gold' in t else '')+') or a ready one: ' if isinstance(t,Col) else 'one of: ')+', '.join(map(str,t))
isn=lambda v:isinstance(v,(int,float)) and not isinstance(v,bool)
def near(x,L): m=difflib.get_close_matches(str(x),[str(a) for a in L],1,.5);return f' Did you mean "{m[0]}"?' if m else ''
def okay(v,t):
    if t in(NUM,INT): return isn(v)
    if t is bool: return isinstance(v,bool)
    if isinstance(t,tuple): return v in t or (isinstance(t,Col) and hexed(v) is not None)
    if t in(PT,ROWS,'[width, height]'): return isinstance(v,list) and len(v)==2 and all(isn(a) for a in v) and (t!=ROWS or v[0]<v[1])
    if t=='[[x, y], [x, y]]': return isinstance(v,list) and len(v)==2 and all(okay(p,PT) for p in v)
    if t==RECT: return isinstance(v,list) and len(v)==4 and all(isn(a) for a in v) and v[0]<v[2] and v[1]<v[3]
    if t==PTS: return isinstance(v,list) and len(v)>0 and all(okay(p,PT) for p in v)
    return isinstance(v,str)
def check(parts):
    E=[];names=set()
    if not isinstance(parts,list): return ['"parts" must be a list']
    for i,d in enumerate(parts):
        w=f'part {i+1}'
        if not isinstance(d,dict): E.append(f'{w} must be written {{ ... }}');continue
        n=d.get('name');w=f'"{n}"' if n else w
        if not n: E.append(f'{w} has no "name"')
        elif n in names: E.append(f'two parts are called {w}. Give each its own name')
        t=d.get('type')
        if t not in CAT: E.append(f'{w}: there is no type "{t}".{near(t,CAT)} See CLOTHES.md');names.add(n);continue
        _,need,opt=CAT[t];al={**need,**{k.rstrip('_'):v[0] for k,v in opt.items()}}
        for k in need:
            if k not in d: E.append(f'{w} ({t}) needs "{k}": {kind(need[k])}')
        for k,v in d.items():
            if k in('name','type','note') or k[0]=='_': continue
            if k not in al: E.append(f'{w} ({t}) cannot have "{k}".{near(k,al)} It can have: {", ".join(al)}')
            elif v is None: pass
            elif not okay(v,al[k]): E.append(f'{w}: "{k}" must be {kind(al[k])}. You wrote {str(v)[:70]}')
        if al.get('front')==PTS and t!='skirt' and not d.get('front') and not d.get('back'): E.append(f'{w} ({t}) needs an outline: "front", "back" or both')
        for k in('front','back'):
            if al.get(k)==PTS and isinstance(d.get(k),list) and len(d[k])<3: E.append(f'{w}: "{k}" needs at least 3 points to make a shape')
        if 'on' in need and 'on' in d and d['on'] not in names: E.append(f'{w}: "on" says "{d["on"]}", but no part before it has that name.{near(d["on"],names)}')
        if t=='laces' and isinstance(d.get('left'),list) and isinstance(d.get('right'),list) and len(d['left'])!=len(d['right']): E.append(f'{w}: "left" has {len(d["left"])} holes and "right" has {len(d["right"])}. They must match')
        names.add(n)
    return E
def doc():
    L=[]
    for t,(what,need,opt) in CAT.items():
        L.append(f'### {t}\n{what}\n');L+= [f'- `{k}` **needed**: {kind(v)}' for k,v in need.items()]+[f'- `{k.rstrip("_")}`: {kind(v[0])}'+('' if v[1] is None else f' (normally {str(v[1]).lower() if isinstance(v[1],bool) else v[1]})') for k,v in opt.items()]+['']
    return '\n'.join(L)
def widen(D,v,P):
    """points close to the edge of the painted figure are moved past it, so no strip of skin is left bare at the sides"""
    if not P: return P
    w=D.view[v];m=w['m'];c=w['c'];Q=[]
    for (x0,y0),(x1,y1) in zip(P,P[1:]+P[:1]):
        n=max(1,int(max(abs(x1-x0),abs(y1-y0))//16));Q+=[(x0+(x1-x0)*i/n,y0+(y1-y0)*i/n) for i in range(n)]
    out=[]
    for x,y in Q:
        r=m[int(np.clip(y,0,m.shape[0]-1))].copy();o=[u for k,q in D.view.items() if k!=v for u in [q['c']]];lo=max([0]+[(c+u)/2 for u in o if u<c]);hi=min([len(r)]+[(c+u)/2 for u in o if u>c]);g=np.where(r)[0];g=g[(g>lo)&(g<hi)]
        if len(g) and abs(x-c)>4:
            R=np.split(g,np.where(np.diff(g)>2)[0]+1);R=[(q[0],q[-1]) for q in R if len(q)>5]
            if R:
                k=min(range(len(R)),key=lambda i:0 if R[i][0]<=x<=R[i][1] else min(abs(x-R[i][0]),abs(x-R[i][1])));a,b=R[k]
                if x-a<17 and x-a>-34: x=max(a-30,(R[k-1][1]+a)/2 if k else a-30)
                elif b-x<17 and b-x>-34: x=min(b+30,(R[k+1][0]+b)/2 if k<len(R)-1 else b+30)
        out.append((x,y))
    return out
def sides(D,v,P):
    """a top whose outline comes near the side of the trunk goes all the way round, also where an arm hides that edge in the painting"""
    if not P: return P
    w=D.view[v];c=w['c'];T=D.to(v,D.V[D.arm<.3]);Q=[];out=[]
    for (x0,y0),(x1,y1) in zip(P,P[1:]+P[:1]):
        n=max(1,int(max(abs(x1-x0),abs(y1-y0))//16));Q+=[(x0+(x1-x0)*i/n,y0+(y1-y0)*i/n) for i in range(n)]
    for x,y in Q:
        r=T[np.abs(T[:,1]-y)<9][:,0]
        if len(r)>8 and abs(x-c)>4:
            a,b=float(r.min()),float(r.max())
            if x<c and -40<x-a<26: x=a-32
            elif x>c and -40<b-x<26: x=b+32
        out.append((x,y))
    return out
def narrow(D,d):
    """a skirt outline that stops short of the painted edge leaves the hip open"""
    for v in('front','back'):
        P=d.get(v)
        if not P: continue
        w=D.view[v];c=w['c'];y=int(d['rows'][0]+.35*(d['rows'][1]-d['rows'][0]));g=np.where(w['m'][y])[0];R=np.split(g,np.where(np.diff(g)>2)[0]+1);R=[q for q in R if len(q) and q[0]<=c<=q[-1]]
        if not R: continue
        e=int(R[0][0]);xs=[]
        for (x0,y0),(x1,y1) in zip(P,P[1:]+P[:1]):
            if min(y0,y1)<=y<=max(y0,y1) and y0!=y1: xs.append(x0+(x1-x0)*(y-y0)/(y1-y0))
        if xs and min(xs)-e>24: raise Bad(f'the {v} outline stops at x {min(xs):.0f} in row {y}, but the painted skirt goes out to about x {e} there. Move the outer points to the edge of the figure. If it goes all the way round, leave out "front" and "back" and give only "rows"')
def edge(P,top):
    """upper or lower edge of an outline, left to right, without the steep ends"""
    P=np.array(P,float);y0,y1=P[:,1].min(),P[:,1].max();S=list(zip(P,np.roll(P,-1,0)));cut=lambda k,c:[a[c^1]+(b[c^1]-a[c^1])*(k-a[c])/(b[c]-a[c]) for a,b in S if (a[c]>k)!=(b[c]>k)]
    w=[]
    for y in (np.linspace(y0+.02*(y1-y0),y0+.10*(y1-y0),7) if top else np.linspace(y0+.6*(y1-y0),y1-.02*(y1-y0),15)):
        xs=cut(y,1)
        if xs: w.append((min(xs),max(xs)))
    a,b=min(q[0] for q in w),max(q[1] for q in w);m=.035*(b-a);X=np.linspace(a+m,b-m,40);return [(float(x),float(min(cut(x,0)) if top else max(cut(x,0)))) for x in X if cut(x,0)]
def ring(P,top=True,bottom=True,far=60):
    """the outline of something that goes all the way round: only its upper and lower edge count, the sides run on"""
    if not P: return None
    ys=[p[1] for p in P];T=edge(P,True) if top else [(min(p[0] for p in P),min(ys)-40),(max(p[0] for p in P),min(ys)-40)];B=edge(P,False) if bottom else [(min(p[0] for p in P),1080.),(max(p[0] for p in P),1080.)]
    T=[(T[0][0]-far,T[0][1])]+T+[(T[-1][0]+far,T[-1][1])];B=[(B[0][0]-far,B[0][1])]+B+[(B[-1][0]+far,B[-1][1])];lo=min(T[0][0],B[0][0]);hi=max(T[-1][0],B[-1][0]);T[0]=(lo,T[0][1]);B[0]=(lo,B[0][1]);T[-1]=(hi,T[-1][1]);B[-1]=(hi,B[-1][1]);return T+B[::-1]
def simple(D,d):
    """trousers and sleeves: no outline needed, only where they begin and end"""
    cf,cb=D.view['front']['c'],D.view['back']['c'];t=d['type']
    if t=='trousers':
        a,b=d['top'],d.get('bottom') or 960;q=lambda c:[(c-240,a),(c,a),(c+240,a),(c+240,b),(c,b),(c-240,b)];return dict(d,type='fitted',zone='legs',front=q(cf),back=q(cb),outline='whole',_auto=1)
    if t=='sleeves':
        def ends(e,far):
            (x0,y0),(x1,y1)=sorted(e);u=np.array([x1-x0,y1-y0],float);u/=np.linalg.norm(u)+1e-9;return np.array([x0,y0])-u*far,np.array([x1,y1])+u*far
        A,B=ends(d['top_edge'],26);C,E=ends(d['bottom_edge'],26);f=[tuple(A),tuple(B),tuple(E),tuple(C)];return dict(d,type='fitted',zone='arms',front=f,back=[(2*cb-(x-cf+cb),y) for x,y in f],outline='whole' if d.get('arms')=='one' else 'pair',_auto=1)
    return d
def paintwrap(D,A,B,f0,b0,low=None):
    """where a top goes round the side, the painting shows an arm there. Take the colour from the painted cloth beside it instead: mirror the point back over the drawn outline"""
    from dress import normals,near as nearest,pip
    N=normals(A,B);low=low or zero_;sc=(.80,.93) if low is zero_ else (.62,.86)
    def wrap(U):
        if len(U)!=len(A): return None,D.weights(U,normals(U,B),low,sc)
        wq={'side':D.to('side',U)}
        for v,P in(('front',f0),('back',b0)):
            q=D.to(v,U).astype(float)
            q=D.unroll(v,q,U,normals(U,B))
            if P:
                c=np.array([D.view[v]['c'],np.mean([p[1] for p in P])]);side=np.abs(q[:,0]-c[0])>.35*(max(p[0] for p in P)-min(p[0] for p in P))/1.
                g,ds=nearest(P,q);ins=pip(P,q[:,0],q[:,1]);m=11.
                k=(~ins|(ds<m))&side
                if k.any():
                    d=np.where(ins,-ds,ds)[k];e=np.minimum(np.abs(d+m)+m,60.) # how far inside the outline to look
                    x=g[k,0]+np.sign(c[0]-g[k,0])*e;q[k,0]=x;q[k,1]=np.clip(q[k,1],min(p[1] for p in P)+8,max(p[1] for p in P)-8)
            wq[v]=q
        return wq,D.weights(U,N,low,sc)
    return wrap
zero_=lambda p:np.zeros(len(p))
def polys(D,d,raw=False):
    """front and back outlines as a list of (front, back) pieces, twins worked out here so nobody has to flip numbers"""
    cf,cb=D.view['front']['c'],D.view['back']['c'];f,b=d.get('front'),d.get('back');o=d.get('outline') or 'whole';fl=lambda P,c:[(2*c-x,y) for x,y in P];tp=lambda P:[tuple(p) for p in P] if P else None;f,b=tp(f),tp(b)
    WD=('fitted','skirt','fur') if getattr(D,'flat',False) else ('fitted','skirt')
    if o!='half' and not raw and d.get('type') in WD and not d.get('_auto'): f,b=widen(D,'front',f),widen(D,'back',b)
    bod=not raw and d.get('type')=='fitted' and d.get('zone')=='body' and d.get('wrap',True)
    if bod and o=='whole': f,b=sides(D,'front',f),sides(D,'back',b)
    if o=='whole': return [(f,b)]
    if o=='half':
        if not raw and d.get('type') in WD: f,b=[[(c if x>c-26 else x,y) for x,y in P] if P else None for P,c in((f,cf),(b,cb))];f,b=widen(D,'front',f),widen(D,'back',b)
        if bod: f,b=sides(D,'front',f),sides(D,'back',b)
        sn=lambda P,c:[(c if x>c-26 else x,y) for x,y in P];h=lambda P,c:sn(P,c)+fl(sn(P,c),c)[::-1] if P else None;return [(h(f,cf),h(b,cb))]
    if f and b and (np.mean([p[0] for p in f])-cf)*(np.mean([p[0] for p in b])-cb)>0: b=fl(b,cb) # the same arm is on the other side of the back picture
    return [(f,b),(fl(f,cf) if f else None,fl(b,cb) if b else None)]
def module(m,h,js):
    m.POSE=POSES.get(js.get('pose') or 'arms_down');H=js.get('hide') or [];m.HIDE=[[tuple(p) for p in q['shape']] for q in H if q.get('shape')];m.FILL={}
    import ref
    if any(q.get('colour_from') for q in H):
        I=ref.outfit(h)[0];k=0
        for q in H:
            if not q.get('shape'): continue
            if q.get('colour_from'): x,y=[int(v) for v in q['colour_from']];m.FILL[k]=tuple(float(v) for v in np.median(I[max(y-5,0):y+6,max(x-5,0):x+6].reshape(-1,3),0))
            k+=1
    def go(D,G):
        import pieces
        return build(D,G,dict(js,parts=pieces.fill(h,js.get('parts') or [])[0]))
    m.build=go
def build(D,G,js,log=None):
    from dress import smooth,normals,smoothline,loops,Vector,near as nearest,pip
    from mathutils.bvhtree import BVHTree
    z=D.z;H=D.H;cf,cb=D.view['front']['c'],D.view['back']['c'];mats={};bad=[];surf={};RAISED={};BRIDGED=set();OWN=D.OWN={};lay=[];one=lambda p:np.ones(len(p));zero=lambda p:np.zeros(len(p))
    zh=float(D.V[D.hand>.7][:,2].min())-.012 if (D.hand>.7).any() else .5*H;low=lambda p:smooth(zh,zh-.045,p[:,2]);clear=D.other is not None;SC=(.62,.86) if clear else (.80,.93);top_=float(D.Z(D.pose['pit'],'side')) if clear else 0 # the side picture is only used below the hands: higher up the arm is in front
    if clear: low=lambda p:smooth(top_-.030,top_-.075,p[:,2]) # sheet 7 shows the side with the arm lifted out of the way
    bt=[(q['cuff'][0] if q.get('cuff') else q['top']) for q in js['parts'] if q.get('type')=='boots'];bt=min(bt) if bt else None
    arm_=lambda p:G['armv'] if len(p)==len(G['armv']) else D.arm
    def paint(k):
        if k not in mats: mats[k]=D.mat('Paint_'+k,**PAINT[k])
        return mats[k]
    def plain(k):
        if 'c_'+k not in mats:
            x=hexed(k);b,r,m=COLOURS[k] if not x else (x[0],.30,1) if x[1]==' metal' else (x[0],.25,0) if x[1] else (x[0],.6,0);k_=k;k=k.strip('#').replace(' ','_');mats['c_'+k_]=D.plain('Plain_'+k,b,r,m,90,.55,.2);k=k_
        return mats['c_'+k]
    def yr(P): y=[p[1] for a in P for q in a if q for p in q];return min(y),max(y)
    def offset(zone,y0,y1,base):
        k=[o for zn,a,b,o in lay if zn==zone and a<y1-6 and b>y0+6];return max([base]+[o+.0055 for o in k])
    def hideskin(zone,f,b,y0,y1):
        def pred(p):
            q=D.to('front',p);r=D.to('back',p);k=(q[:,1]>y0+14)&(q[:,1]<y1-14)&((arm_(p)>.45) if zone=='arms' else (arm_(p)<.3))
            for P,Q in((f,q),(b,r)):
                if P is None: return np.zeros(len(p),bool)
                k&=pip(P,Q[:,0],Q[:,1])&(nearest(P,Q)[1]>9)
            return k
        D.hide(pred)
    tp_=lambda P:[tuple(p) for p in P] if P else None
    def twin(d,v,P):
        P=[tuple(p) for p in P]
        if not d.get('twin') or v=='side': return [P]
        c=D.view[v]['c'];return [P,[(2*c-x,y) for x,y in P]]
    def one_(d):
        d=simple(D,d);t=d['type'];n=d['name'];zone=d.get('zone','body');mt=d.get('material');tr=d.get('trim');fo=d.get('folds',1.);k0=len(D.parts)
        if t=='fitted':
            PP=polys(D,d);y0,y1=yr(PP);base=LOOSE[d.get('fit') or 'normal'];off=offset(zone,y0,y1,base);zt,zb=z(y0-26),z(y1+26);D.reg=None if zone=='arms' else 'torso'
            lim=.92 if d.get('covers_shoulder') else .45
            if zone=='arms': keep=lambda p:(D.arm>.03)&(D.hand<.35)&(p[:,2]<zt)&(p[:,2]>zb)
            elif zone=='legs': keep=lambda p:(p[:,2]<zt)&(p[:,2]>max(zb,.03 if bt is None else z(bt+24)))&(D.arm<.3)
            else: keep=lambda p:(p[:,2]<zt)&(p[:,2]>zb)&(D.arm<np.where(p[:,2]<z(y0+.42*(y1-y0)),.42,lim))
            U,F=D.shell(keep,off,8 if base<.008 else 14,.2 if zone=='body' else 0)
            if not F: raise Bad('the outline does not touch the body there. Check the numbers against the grid')
            if zone=='legs': U,F=D.hug(U,F,zone=lambda v,x,y:max(y0,D.Y(zh))+8<y<(y1-4 if bt is None else min(y1-4,bt-16)),lim=20)
            if zone=='arms' and base>=.010: xs=[p[0] for a in PP for q in a[:1] if q for p in q];U,F=D.hug(U,F,zone=lambda v,x,y:v=='front' and y0+30<y<y1 and abs(x-cf)>.30*(max(xs)-min(xs)),views=('front',),lim=20)
            if fo: U=D.folds(U,F,.010*fo)
            got=0
            RW=polys(D,d,raw=True)
            if D.flat and zone=='body': BRIDGED.add(n)
            for (a,b),(a0,b0) in zip(PP,RW):
                A,B=D.cut(U,F,a,b,side=tp_(d.get('side')),even=5,bridge=D.flat and zone=='body')
                if not B: continue
                got+=1;D.add(n,A,B,paint(mt),.004 if mt!='metal' else .005,side=low if zone=='legs' else zero,sc=SC,wrap=paintwrap(D,A,B,a0,b0,low if clear else None) if zone=='body' and d.get('wrap',True) else None);D.cover(A,B);surf.setdefault(n,[]).append((A,B))
                if tr: D.rim(n+'_trim',A,B,plain(tr),.0030,.8)
                hideskin(zone,a,b,*yr([(a,b)]))
            if not got: raise Bad('nothing is left inside the outline. Check that the points go round the shape in order')
            lay.append((zone,y0,y1,off));surf[n+'/all']=[(U,F)]
        elif t=='gloves':
            D.reg=None;(x0,y0),(x1,y1)=[np.array(p,float) for p in sorted(d['top_edge'])];w=D.view['front'];sg=1 if (x0+x1)/2>cf else -1;P0,P1=[np.array([abs(x-w['c'])/w['px'],z(y)]) for x,y in((x0,y0),(x1,y1))];nn=np.array([-(P1-P0)[1],(P1-P0)[0]]);nn/=np.linalg.norm(nn)+1e-9
            hc=np.array([np.abs(D.V[D.hand>.8][:,0]).mean(),D.V[D.hand>.8][:,2].mean()]);nn=nn if (hc-P0)@nn>0 else -nn
            for sd_ in([sg,-sg] if d.get('arms')!='one' else [sg]):
                keep=lambda p:(D.arm>.3)&(p[:,0]*sd_>0)&(((np.c_[np.abs(p[:,0]),p[:,2]]-P0)@nn)>0);U=D.V+D.N*np.where(D.hand>.5,.0022,.0045)[:,None];k_=keep(D.V);F=[a for a in D.F if all(k_[i] for i in a)]
                if not F: raise Bad('the line is not on the arm. Check the numbers against the grid')
                A,B,_=D.compact(U,F)
                for lp in loops(B): A[lp]=smoothline(A[lp],5,True)
                D.add(n,A,B,paint(mt),.0012,sub=1,side=zero,inset=3.);D.cover(A,B);surf.setdefault(n,[]).append((A,B));surf.setdefault(n+'/all',[]).append((A,B))
                if tr: D.rim(n+'_trim',A,B,plain(tr),.0026,.8)
                D.hide(lambda p,sd_=sd_:(p[:,0]*sd_>0)&(arm_(p)>.3)&(((np.c_[np.abs(p[:,0]),p[:,2]]-P0)@nn)>.012))
        elif t=='skirt':
            D.reg='torso';y0,y1=d['rows'];L,R=d.get('left_edge'),d.get('right_edge')
            wid=None
            if L and R: I=lambda P,y:np.interp(y,[q[1] for q in sorted(P,key=lambda q:q[1])],[q[0] for q in sorted(P,key=lambda q:q[1])]);f=D.view['front'];wid=lambda zz:((I(L,float(D.Y(zz)))-f['c'])/f['px'],(I(R,float(D.Y(zz)))-f['c'])/f['px'])
            U,F=D.lathe(z(y0),z(y1),74,300,0.,2.25,wid=wid,fold=0,fall=.10);off=offset('body',y0,y1,.013);U=D.clear(U,300,off,.35);U=D.folds(U,F,.013*fo) if fo else U;U=D.clear(D.follow(U,300,.010),300,.006) if D.flat else U;PP=polys(D,d) if d.get('front') or d.get('back') else [(None,None)];narrow(D,d);surf[n+'/all']=[(U,F)];got=0
            for a,b in PP:
                A,B=D.cut(U,F,a if a or b else 'all',b if a or b else 'all',side=tp_(d.get('side')),even=2) if a or b or d.get('side') else (U,F)
                if not B: continue
                got+=1;D.add(n,A,B,paint(mt),.005,side=low,sc=SC);D.cover(A,B);surf.setdefault(n,[]).append((A,B))
                if tr: D.rim(n+'_trim',A,B,plain(tr),.0030,.8)
            if not got: raise Bad('nothing is left inside the outline. Check that the points go round the shape in order')
        elif t=='panel':
            D.reg=OWN.get(d['on'],'torso')
            if d['on']+'/all' not in surf: raise Bad(f'"{d["on"]}" is not something a panel can lie on. Choose a fitted or skirt part')
            got=0
            for a,b in polys(D,d):
                for U,F in surf[d['on']+'/all']:
                    A,B=D.patch(n,U,F,paint(mt),a,b,(lambda r:min(r,.007+.4*max(r-.007,0)) if D.flat else r)(float(d.get('raise') or .006)),.004,float(d.get('puffy') or 0),side=low if clear else zero,sc=SC)
                    if B:
                        got+=1;surf.setdefault(n,[]).append((A,B))
                        if tr: D.rim(n+'_trim',A,B,plain(tr),.0028,.8)
            if not got: raise Bad(f'the outline does not touch "{d["on"]}"')
            surf[n+'/all']=surf[d['on']+'/all'];RAISED[n]=max(RAISED.get(d['on'],0.),float(d.get('raise') or .006))+.003 # fur on a panel starts on top of it
        elif t=='belt':
            D.reg='torso';a,b=d['front_rows'];p,q=d.get('back_rows') or d['front_rows'];y0,y1=min(a,p),max(b,q);off=max(offset('body',y0,y1,.012),.020);U,F=D.shell(lambda P:(P[:,2]>z(y1+28))&(P[:,2]<z(y0-28))&(D.arm<.3),off,22,.3);A,B=D.patch(n,U,F,paint(d['material']),[(cf-190,a),(cf,a),(cf+190,a),(cf+190,b),(cf,b),(cf-190,b)],[(cb-190,p),(cb,p),(cb+190,p),(cb+190,q),(cb,q),(cb-190,q)],.002,.006,side=low if clear else zero,sc=SC)
            if not B: raise Bad('the rows are not on the body')
            surf[n]=[(A,B)];surf[n+'/all']=[(U,F)];lay.append(('body',y0,y1,off+.004))
        elif t in('boots','shoes'):
            D.reg='torso';sole=plain(d.get('sole') or 'dark_leather');lea=paint('leather');V=D.V;yh=V[V[:,2]<.05][:,1].max()
            if t=='boots':
                top=d['top'];cu=d.get('cuff');U,F=D.shell(lambda p:(p[:,2]<z(top))&((p[:,2]>.045)|((p[:,2]>.012)&(p[:,1]>yh-.062))),.016,20);U,F=D.hug(U,F,zone=lambda v,x,y:(cu[1] if cu else top)+8<y<915,lim=22);U=D.folds(U,F,.008)
                if d.get('_ring'):
                    fr,ba=d['_ring'];fr2=[(2*cf-x,y) for x,y in fr][::-1];ba2=[(2*cb-x,y) for x,y in ba][::-1];U,F=halves(U,F,(fr,ba),(fr2,ba2))
                D.add(n,U,F,lea,.005,side=one);D.cover(U,F);surf[n]=surf[n+'/all']=[(U,F)]
                if cu: U,F=D.shell(lambda p:(p[:,2]<z(cu[0]))&(p[:,2]>z(cu[1])),.029,16);U,F=D.hug(U,F,zone=lambda v,x,y:cu[0]+4<y<cu[1]-4,lim=20);D.add(n+'_cuff',U,F,lea,.006,side=one);D.rim(n+'_rim',U,F,plain('dark_leather'),.003,.8);D.cover(U,F)
                ht=z(cu[1] if cu else top+26) if not d.get('_ring') else z(max(p[1] for r in d['_ring'] for p in r if p[1]<min(q[1] for q in r)+.25*(1080-top))+18);D.hide(lambda p:(p[:,2]<ht)&(np.abs(p[:,0])<.5))
            else: D.hide(lambda p:(p[:,2]<.040)&(np.abs(p[:,0])<.5))
            D.shoes(lea,n+'_foot');D.soles(sole,.010,.016,.013 if d.get('heel',t=='boots') else 0.,.012,n+'_sole')
        elif t=='shirt_collar':
            D.reg='torso';lin=plain(d['colour']);k=float(d.get('size') or 1.);fy,by=d['front_y'],d['back_y'];th=np.linspace(40,320,110);an=np.where(th>180,360-th,th);yc=G['PJ0']['neck_01'][1];tr_=D.trees();R=[]
            for t_,a_ in zip(np.radians(th),an):
                dr=np.array([math.sin(t_),-math.cos(t_),0]);zu=np.interp(a_,[40,70,110,180],[z(fy),z(fy-(fy-by)*.75),z(by),z(by,'back')]);hh=D.tree.ray_cast(Vector(np.array([0,yc,zu])+dr*.4),Vector(-dr));p0=(np.array(hh[0]) if hh[0] else np.array([0,yc,zu])+dr*.07)+dr*.007;w=k*np.interp(a_,[40,52,62,80,110,180],[.026,.082,.070,.050,.046,.050]);col=[p0-dr*.002-[0,0,.012],p0]
                for f in np.linspace(.12,1,9):
                    q=p0+dr*w*f;zz=[r[0].z for r in(T_.ray_cast(Vector((q[0],q[1],zu+.05)),Vector((0,0,-1))) for T_ in tr_) if r[0]];fl=(max(zz) if zz else zu-.06)+.0085;q[2]=min(zu+.004-.25*w*f*f,max(fl,zu-.115*f)) if fl<zu else fl;q[2]=max(q[2],fl);col.append(q)
                R.append(col)
            R=np.array(R)
            for _ in range(5): R[1:-1]=.25*R[:-2]+.5*R[1:-1]+.25*R[2:];R[:,2:-1]=.25*R[:,1:-2]+.5*R[:,2:-1]+.25*R[:,3:]
            n_,k_=R.shape[:2];ob=D.solid(n,R.reshape(-1,3),[(i*k_+j,(i+1)*k_+j,(i+1)*k_+j+1,i*k_+j+1) for i in range(n_-1) for j in range(k_-1)],lin,sub=1);q=ob.modifiers.new('t','SOLIDIFY');q.thickness=.0035;q.offset=0
        elif t in('strap','rope'):
            v=d['view']
            if len(d['points'])<2: raise Bad('needs at least 2 points')
            for P in twin(d,v,d['points']):
                D.reg=regof(v,P[len(P)//2])
                if not all(D.on(v,*p) for p in P): raise Bad('some of its points are off the body. Check them against the grid')
                if t=='strap': D.strap(n,P,float(d['width']),plain(d['colour']),v,.005,.22)
                else: q_=np.array(P,float);l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q_,axis=0),axis=1))];s=np.linspace(0,l[-1],24);w=D.px(float(d['width']))/2;D.rope(n,[D.on(v,np.interp(a,l,q_[:,0]),np.interp(a,l,q_[:,1]),w)[0] for a in s],w,plain(d['colour']),pitch=w*6)
        elif t=='laces':
            for L,R in zip(twin(d,d['view'],d['left']),twin(d,d['view'],d['right'])): D.reg=regof(d['view'],L[0]);D.lace(d['view'],L,R,plain(d['colour']),plain(d['holes']) if d.get('holes') else None,float(d.get('width') or 2.4))
        elif t in('buckle','ring','medallion','studs','pouch'):
            v=d['view'];P=d['points'] if t=='studs' else [d['at']]
            for Q in twin(d,v,P):
                for p in Q:
                    D.reg=regof(v,p);r=D.on(v,p[0],p[1],.004)
                    if not r: raise Bad(f'the point {list(p)} is not on the body in the {v} picture')
                    if t=='buckle': D.buckle(r[0],r[1],np.array([0,0,1.]),D.px(d['size'][0]/2),D.px(d['size'][1]/2),plain(d['colour']),.0040)
                    elif t=='ring': D.ring(v,p[0],p[1],float(d['size'])/2,plain(d['colour']),name=n)
                    elif t=='medallion': badge(n,r,D.px(float(d['size'])/2),plain(d['colour'])) if d.get('painted') else D.disc(n,r[0],r[1],D.px(float(d['size'])/2),plain(d['colour']),.010,1.,plain(d['ring']) if d.get('ring') else None)
                    elif t=='studs': D.disc(n,r[0]-r[1]*.003,r[1],D.px(float(d['size'])/2),plain(d['colour']),.004,1.,None,18)
                    else:
                        from gear import frame
                        boxed(d)
                        h=D.px(float(d['height']));r=D.on(v,p[0],p[1]+float(d['height'])*.3,0.) or r;c=r[0]+r[1]*.028;c[2]=z(p[1],v)-h;gm=gear(d.get('finish') or 'leather');GR().loft(n,tuple(d['from_props']),h,gm,frame(c,(0,0,1),np.cross(r[1],[0,0,-1.])),depth=.72,step=5,sides=32,uvin=.95)
        elif t=='fur':
            x_=hexed(d['colour'])
            if x_: t_=max(x_[0]);x_=(tuple(t_*(v/t_)**1.8 for v in x_[0]),x_[1]) # thin hairs lose colour in the light
            c0,c1=FURS[d['colour']] if not x_ else (tuple(v*.35 for v in x_[0]),tuple(min(1.,v*1.25) for v in x_[0]));D.reg=OWN.get(d['on'],'torso');got=0;D.furown=(n,d['on']);up_=RAISED.get(d['on'],0.)
            if d['on']+'/all' not in surf: raise Bad(f'fur cannot grow on "{d["on"]}". Choose a fitted, skirt or panel part')
            for a,b in polys(D,d):
                for U,F in surf[d['on']+'/all']:
                    A,B=D.cut(U,F,a,b,bridge=d['on'] in BRIDGED)
                    if not B: continue
                    if up_: A=A+normals(A,B)*up_
                    got+=1;ar=sum(np.linalg.norm(np.cross(A[f[1]]-A[f[0]],A[f[2]]-A[f[0]])) for f in B);D.add(n,A,B,paint('cloth'),.003,side=zero);D.fur(A,B,int(np.clip(ar*42000,150,5200)),float(d.get('length') or .045),lambda P,N:np.c_[N[:,0]*.4,N[:,1]*.4,-np.ones(len(P))],c0=c0,c1=c1,hug=D.flat and D.reg in('torso','skirt'));G['_fur']=True
            if not got: raise Bad(f'the outline does not touch "{d["on"]}"')
        elif t=='held' and G.get('SHOW'): pass
        elif t=='held':
            from gear import frame,grip
            boxed(d)
            if D.MOVE:
                s=d['hand'][0];c,a=grip(G,s);L=float(d['length_cm'])/100;zv={'up':np.array([0,0,1.]),'down':np.array([.08*(1 if s=='l' else -1),-.36,-1.]),'forward':np.array([0,-1.,.12])}[d.get('points') or 'up'];zv/=np.linalg.norm(zv);x=(1,0,0);g=float(d['grip']);gm=gear(d.get('finish') or 'metal');rc=tuple(d['from_props'])
                if (d.get('shape') or 'flat')=='flat':
                    th=float(d.get('thick_cm') or 3)/100;bk=tuple(d['_back']) if d.get('_back') else None;cu=float(d.get('curved_cm') or 0)/100;w_=L*(rc[2]-rc[0])/(rc[3]-rc[1])/2
                    if d.get('strapped'): ya=math.radians(16 if s=='l' else -16);x=(math.cos(ya),math.sin(ya),0);out_=np.array([math.sin(ya),-math.cos(ya),0]);c=c+out_*(.034+th/2);c[2]=max(c[2],-G['FLOOR']+.012+L*(1-g)) if abs(zv[2])>.9 else c[2]
                    GR().slab(n,rc,L,th,gm,frame(c,zv,x),edge=10,org=(.5,g),back=bk,bend=(lambda P_:P_+np.c_[0*P_[:,0],cu*(P_[:,0]/w_)**2,0*P_[:,0]]) if cu else None)
                else: GR().loft(n,rc,L,gm,frame(c-zv*L*(1-g),zv,x),step=5)
                G['SPAN']=max(G.get('SPAN',1.),1.+max(0,(c[2]+zv[2]*L*g)-H)/H*1.15)
        OWN[n]=D.reg
        for ob in D.parts[k0:]:
            ob['part']=n
            if t=='held': ob['held']=1
    def badge(n,r,R,edge):
        """a domed plate that carries the picture in front of it"""
        nn=r[1]/np.linalg.norm(r[1]);a=np.cross(nn,[0,0,1.]);a/=np.linalg.norm(a);b=np.cross(nn,a);k=48;t=np.arange(k)/k*2*np.pi;pr=[(1.,-.2),(1.,.55),(.93,.85),(.7,1.),(.35,1.1),(.05,1.12)];V=np.array([r[0]+R*q*(np.cos(u)*a+np.sin(u)*b)+nn*R*.22*w for q,w in pr for u in t]);F=[(i*k+j,i*k+(j+1)%k,(i+1)*k+(j+1)%k,(i+1)*k+j) for i in range(len(pr)-1) for j in range(k)]+[tuple((len(pr)-1)*k+j for j in range(k))]
        c=np.cross(V[F[0][1]]-V[F[0][0]],V[F[0][3]]-V[F[0][0]]);o=V[F[0][0]]-r[0]
        if c@o<0: F=[f[::-1] for f in F]
        D.add(n,V,F,paint('metal'),0,sub=0,side=zero,inset=1.);D.tube(n+'_edge',np.array([r[0]+R*(np.cos(u)*a+np.sin(u)*b)+nn*R*.10 for u in t]),R*.08,edge,1.,up=nn,closed=True,sides=8)
    def halves(U,F,A,B):
        """a pair cut one leg at a time, so that an outline never reaches the other leg"""
        V=[];G_=[]
        for (a,b),sg in((A,-1),(B,1)):
            q=[f for f in F if np.mean([U[i][0] for i in f])*sg>0];a,b=(a,b) if (np.mean([p[0] for p in a])-cf)*(np.mean([p[0] for p in b])-cb)<0 else (a,[(2*cb-x,y) for x,y in b][::-1]);X,Y=D.cut(U,q,a,b,even=3);k=sum(len(v) for v in V);V.append(X);G_+=[tuple(i+k for i in f) for f in Y]
        return np.concatenate(V),G_
    def regof(v,p):
        """does this point sit on an arm or on the trunk? the arm's own motion then carries it"""
        q=D.on(v,p[0],p[1],0.);
        if not q: return 'torso'
        i=int(np.argmin(((D.V-q[0])**2).sum(1)));return None if D.arm[i]>.6 else 'torso'
    def GR():
        import gear as g
        if '_g' not in mats: mats['_g']=g.Gear(D,G)
        return mats['_g']
    def boxed(d):
        """the box on the props sheet must hold one whole thing"""
        x0,y0,x1,y1=[int(v) for v in d['from_props']];M=GR().M>.5;H_,W_=M.shape;x0,y0,x1,y1=max(x0,0),max(y0,0),min(x1,W_),min(y1,H_);B=M[y0:y1,x0:x1]
        if B.size==0 or B.mean()<.03: raise Bad('the "from_props" box is empty. Read the numbers off grid-props.png again')
        cut=[n_ for n_,e in(('left',B[:,0]),('top',B[0]),('right',B[:,-1]),('bottom',B[-1])) if e.mean()>.04]
        if cut: raise Bad(f'the "from_props" box cuts through the thing on its {" and ".join(cut)} side. Make the box bigger there, but keep other things out')
        r_=np.where(B.any(1))[0]
        if r_[0]>.12*len(B) or r_[-1]<.88*len(B): raise Bad('the "from_props" box has a lot of empty space above or below the thing. Make it fit closely')
    def gear(k):
        if 'g_'+k not in mats: mats['g_'+k]=GR().mat('Prop_'+k,**dict(leather=dict(rough=.5,metal=.1,bump=.8),metal=dict(rough=.30,metal=.75,bump=.7),cloth=dict(rough=.8,metal=0.,bump=.6))[k])
        return mats['g_'+k]
    for d in js.get('parts') or []:
        try: one_(d)
        except Bad as e: bad.append(f'"{d.get("name")}": {e}')
        except Exception as e:
            if log is None: raise
            import traceback;traceback.print_exc();bad.append(f'"{d.get("name")}" could not be built ({type(e).__name__}). Check that its points go round the shape in order and are in the right picture')
    if G.get('_fur'): D.furdone()
    G['BAD']=bad
    if bad and log is None: print('OUTFIT PROBLEMS',bad)
    return bad
