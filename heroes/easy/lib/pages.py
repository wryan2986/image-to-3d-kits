# people kit: the pictures the helpers get, and what the kit can see by itself (no AI)
import os,json,subprocess
import numpy as np
KIND='person';TASK_PICK='task-pick.txt'
F='/System/Library/Fonts/Supplemental/Arial.ttf'
T=None # the names inside tool.py, set by tool.py
MOD=(.497,.048,.968) # where the figure stands in the kit's own pictures: middle, top, bottom, as share of the page. The camera is the same for everyone
# part, view, top and bottom as share of body height, half width as share of body height
PARTS=[('head\nand hair','front',-.01,.2,.12),('chest\nand shoulders','front',.14,.37,.2),('waist\nand hips','front',.35,.58,.2),('legs\nand boots','front',.6,1.01,.23),('head\nand hair','back',-.01,.2,.12),('shoulders\nand back','back',.14,.37,.2),('waist\nand hips','back',.35,.58,.2),('legs\nand boots','back',.6,1.01,.23)]
CHEST=(.155,.335,.125)
def mk(*a): subprocess.run(['magick',*map(str,a)],check=True)
def size(p): return [int(q) for q in subprocess.run(['magick','identify','-format','%w %h',p],capture_output=True,text=True).stdout.split()[:2]]
def fig(n): return json.load(open(T.folder(n)+'/figure.json')) # written by build
def remember(n,D):
    """where the painted figure stands on the sheet: middle, top, bottom in pixels of the 1536 wide sheet"""
    o={}
    for v in('front','back'): w=D.view[v];y=np.where(w['m'].sum(1)>3)[0];o[v]=[float(w['c']),float(y[0]),float(y[-1])]
    json.dump(o,open(T.folder(n)+'/figure.json','w'))
def cut(p,m,t,b,q,out,W=440):
    H=b-t;w,h=size(p);a,z,c=q;y0=max(0,t+a*H);y1=min(h,t+z*H);mk(p,'-crop',f'{int(2*c*H)}x{int(y1-y0)}+{int(m-c*H)}+{int(y0)}','+repage','-resize',f'{W}x{W}','-background','white','-gravity','center','-extent',f'{W+8}x{W+8}',out)
def page(n,models,d,heads):
    s=f'{T.HERO}/refs/{n}/{n}-5.png';w,_=size(s);g=w/1536;P=fig(n);t=[];o=[];W=448
    for i,(nm,v,a,z,c) in enumerate(PARTS):
        r=[f'{d}/c{i}_{k}.png' for k in range(len(models)+1)];m,y0,y1=[q*g for q in P[v]];cut(s,m,y0,y1,(a,z,c),r[0])
        for k,b in enumerate(models): p=f'{T.folder(n)}/shots/{b:03d}_{v}.png';w_,h_=size(p);cut(p,MOD[0]*w_,MOD[1]*h_,MOD[2]*h_,(a,z,c),r[k+1])
        q=f'{d}/row{i}.png';mk(*r,'+append','-gravity','west','-background','white','-splice','150x0','-font',F,'-pointsize','20','-annotate','+6+0',f'{i+1}\n{nm}\n({v})',q);t.append(q);[os.remove(x) for x in r]
    an=[]
    for k,h in enumerate(heads): an+=['-annotate',f'+{150+W*k+190}+6',h]
    for j in(0,4): f=f'{d}/page-{j//4+1}.jpg';mk(*t[j:j+4],'-append','-gravity','northwest','-background','white','-splice','0x34','-font',F,'-pointsize','24',*an,'-quality','90',f);o.append(f)
    [os.remove(q) for q in t];return o
def rowviews(K,n): return [q[1] for q in PARTS]
def check(K,n,k,d): return page(n,[k],d,('PICTURE','MODEL'))
def blind(K,n,a,b,d,swap): return page(n,[b,a] if swap else [a,b],d,('PICTURE','A','B'))
# ---- what lies over what. The picture's squares are named once by two helpers; the model's side the kit knows by itself
C='ABCDEF'
def box(P): m,t,b=P;H=b-t;a,z,c=CHEST;return m-c*H,t+a*H,2*c*H,(z-a)*H
def grid(n,d):
    s=f'{T.HERO}/refs/{n}/{n}-5.png';w,_=size(s);o=[]
    for v in('front','back'):
        x,y,X,Y=[q*w/1536 for q in box(fig(n)[v])];S=1200;H=int(S*Y/X);l=[];t=[]
        for i in range(1,6): l+=['-draw',f'line {S*i/6},0 {S*i/6},{H}']
        for j in range(1,5): l+=['-draw',f'line 0,{H*j/5} {S},{H*j/5}']
        for i in range(6):
            for j in range(5): t+=['-annotate',f'+{int(S*i/6)+5}+{int(H*j/5)+3}',f'{C[i]}{j+1}']
        f=f'{d}/{v}.jpg';mk(s,'-crop',f'{int(X)}x{int(Y)}+{int(x)}+{int(y)}','+repage','-resize',f'{S}x{H}!','-stroke','#ff00ff','-strokewidth','2','-fill','none',*l,'-stroke','none','-fill','#ffff00','-undercolor','#000000','-gravity','northwest','-font',F,'-pointsize','24',*t,'-quality','92',f);o.append(f)
    return o
HARD={'metal','leather'};MADE={'medallion':'metal','boots':'leather','belt':'leather'}
def after_build(n,k,d,D,R,names):
    """called by build: remember what is in front in every square"""
    import dress
    remember(n,D);ty={q['name']:q for q in d['parts']};o={}
    def what(p):
        if p=='bare skin': return 'skin'
        q=ty.get(p,{});return 'other' if q.get('type')=='held' else q.get('material') or MADE.get(q.get('type'),'?')
    for v in('front','back'):
        X,Y,Q,_=R[v];x0,y0,W,H=box(fig(n)[v]);xx,yy=np.meshgrid(X,Y);fur=np.zeros(Q.shape,bool);c0=D.view[v]['c'];o[v]={}
        for f in d['parts']: # fur grows on a part, inside its outline, and hangs down by its length
            if f['type']!='fur' or not f.get(v) or f.get('on') not in names: continue
            z=np.zeros(Q.shape,bool)
            for P in [f[v]]+([[[2*c0-x,y] for x,y in f[v]]] if f.get('outline','pair')!='whole' else []): z|=dress.pip([tuple(t) for t in P],xx.ravel().astype(float),yy.ravel().astype(float)).reshape(Q.shape)
            z&=Q==names.index(f['on'])+1;e=z.copy()
            for i in range(1,max(1,int(.75*f.get('length',.034)*D.view[v]['px']/max(1,Y[1]-Y[0])))+1): e[i:]|=z[:-i]
            fur|=e
        for i in range(6):
            for j in range(5):
                ix=np.ix_((Y>=y0+H*j/5)&(Y<y0+H*(j+1)/5),(X>=x0+W*i/6)&(X<x0+W*(i+1)/6));q,u=Q[ix],fur[ix]
                if q.size: o[v][f'{C[i]}{j+1}']=[['fur','fur',round(float(u.mean()),2)]]+[[names[p-1],what(names[p-1]),round(float(((q==p)&~u).mean()),2)] for p in np.unique(q) if p]
    json.dump(o,open(f'{T.folder(n)}/squares-{k:03d}.json','w'))
def mapped(n): return os.path.exists(T.folder(n)+'/map.json')
def facts(K,n,k):
    p=f'{T.folder(n)}/squares-{k:03d}.json'
    if not(mapped(n) and os.path.exists(p)): return []
    M=json.load(open(T.folder(n)+'/map.json'));S=json.load(open(p));g={}
    for v in M:
        for q,pic in M[v].items():
            for part,kind,s in S.get(v,{}).get(q,[]):
                if kind=='fur':
                    if s>=.25 and 'fur' not in pic: g.setdefault((v,'fur over',tuple(sorted(set(pic)-{'background'}))),[]).append(q)
                    if pic==['fur'] and s<.3: g.setdefault((v,'no fur',('fur',)),[]).append(q)
                elif s>=.35 and kind not in pic and kind not in('other','?') and not(kind in HARD and HARD&set(pic)) and pic!=['fur']: g.setdefault((v,f'"{part}" ({kind}) over',tuple(sorted(set(pic)-{'background'}))),[]).append(q)
    return [(f'{v} {w} {q}',f'{v}, {w} '+('where the picture has fur' if w=='no fur' else f'what is {" or ".join(p) or "empty"} in the picture')+f' (square {q})') for (v,w,p),L in g.items() for q in L]
