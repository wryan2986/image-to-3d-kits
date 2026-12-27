# look, write down what is wrong, fix it, look again. The same file is used by the building kit and the people kit.
# K gives: say, Stop, folder(n), builds(n) -> [(number, file)], shoot(n, number, view, out) , views(n) -> [names], FONT
import os,json,subprocess,shutil
ROUNDS=4
def path(K,n): return K.folder(n)+'/faults.json'
def start(K,n): json.dump(dict(faults=[],reviews=[],clean=0),open(path(K,n),'w'))
def on(K,n): return os.path.exists(path(K,n))
def get(K,n):
    if not on(K,n): start(K,n)
    return json.load(open(path(K,n)))
def put(K,n,s): json.dump(s,open(path(K,n),'w'),indent=1)
def done(s): return len(s.get('verdicts',[])) # a round is finished when it was judged better or worse; the first look is not a round
def last(K,n):
    b=K.builds(n)
    if not b: raise K.Stop(f'Nothing is built yet. Run ./kit build {n}')
    k,f=b[-1]
    if open(f).read()!=open(K.source(n)).read(): raise K.Stop(f'You changed the file since the last build. Run ./kit build {n} first')
    return k
def changed(K,n,a,b):
    B=dict(K.builds(n))
    try: P=[{q.get('name'):q for q in json.load(open(B[i])).get('parts',[])} for i in(a,b)]
    except Exception: return []
    return [q for q in dict.fromkeys([*P[0],*P[1]]) if P[0].get(q)!=P[1].get(q)]
def opened(s): return [f for f in s['faults'] if f['status']=='open']
def line(f): return f'fault {f["id"]} ({f["view"]}): {f["text"]}'
def board(K,out,panes,h):
    c=['magick']
    for t,p in panes: c+=['(',p,'-resize',f'x{h}','-bordercolor','white','-border','10','-gravity','north','-background','white','-splice','0x34','-font',K.FONT,'-pointsize','22','-fill','black','-annotate','+0+6',t,')']
    subprocess.run(c+['+append',out],check=True)
def score(f): return float(os.path.basename(f).split('_')[1][:-5])
def same(K,n,k):
    q=dict(K.builds(n)).get(k);return bool(q) and open(q).read()==open(K.source(n)).read()
def closeups(K,n,g,k,d):
    """the places that changed most since the best round, large: picture, best, now"""
    if not getattr(K,'load',None): return None
    import numpy as np
    rows=[];c=[]
    for v in K.views(n):
        P=[f'{d}/c_{v}_{i}.png' for i in range(3)];K.shoot(n,None,v,P[0]);K.shoot(n,g,v,P[1]);K.shoot(n,k,v,P[2]);A=[K.load(p)[...,:3] for p in P]
        if A[1].shape==A[2].shape:
            q=abs(A[1]-A[2]).mean(2);h,w=q.shape;b=max(40,max(h,w)//4);S=np.pad(q.cumsum(0).cumsum(1),((1,0),(1,0)))
            for _ in range(2):
                y,x=np.mgrid[0:max(1,h-b):b//4,0:max(1,w-b):b//4];y1,x1=np.minimum(y+b,h),np.minimum(x+b,w);t=(S[y1,x1]-S[y,x1]-S[y1,x]+S[y,x])/b**2;i=np.unravel_index(t.argmax(),t.shape);c.append((float(t[i]),v,int(y[i]),int(x[i]),b,h,w))
                q[max(0,y[i]-b//2):y[i]+b+b//2,max(0,x[i]-b//2):x[i]+b+b//2]=0;S=np.pad(q.cumsum(0).cumsum(1),((1,0),(1,0)))
    c=[q for q in sorted(c,reverse=True) if q[0]>.012][:5]
    for j,(t,v,y,x,b,h,w) in enumerate(c):
        o=f'{d}/c_row{j}.png';pn=[]
        for i in range(3):
            p=f'{d}/c_{v}_{i}.png';a=K.load(p);H,W=a.shape[:2];z=f'{d}/c_cut{i}.png';fy,fx=(H/h,W/w);m=.25*b if i==0 and 'corner' in v else 0;X,Y,e=max(0,x-m),max(0,y-m),b+2*m;subprocess.run(['magick',p,'-crop',f'{int(e*fx)}x{int(e*fy)}+{int(X*fx)}+{int(Y*fy)}','+repage','-resize','420x420',z],check=True);pn.append((('PICTURE ','BEST ','NOW ')[i]+v,z))
        board(K,o,pn,400);[os.remove(z) for _,z in pn];rows.append(o)
    [os.remove(f'{d}/c_{v}_{i}.png') for v in K.views(n) for i in range(3)]
    if not rows: return None
    out=f'{d}/changed.jpg';subprocess.run(['magick',*rows,'-append',out],check=True);[os.remove(p) for p in rows];return out
def rounds(K,n,s,k):
    """is this round really better than the best one so far?"""
    d=K.folder(n);B=dict(K.builds(n));rows=[];g=s['best']
    for v in K.views(n):
        P=[f'{d}/r_{i}.png' for i in range(3)];K.shoot(n,None,v,P[0]);K.shoot(n,g,v,P[1]);K.shoot(n,k,v,P[2]);o=f'{d}/r_row_{v}.png';board(K,o,list(zip(('PICTURE',f'BEST SO FAR (build {g})',f'THIS ROUND (build {k})'),P)),430);rows.append(o);[os.remove(p) for p in P]
    out=f'{d}/round-{done(s)+1}.jpg';subprocess.run(['magick','montage','-font',K.FONT,*rows,'-tile','2x','-geometry','+14+10','-gravity','west',out],check=True);[os.remove(p) for p in rows]
    K.say(f'CAN YOU START HELPERS? Then run ./kit judge {n} now and let them compare. If you cannot, go on:');K.say(f'ROUND {done(s)+1} of {ROUNDS}. First: is it better than your best round? Look at {os.path.relpath(out,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))}')
    a,b=score(B[g]),score(B[k]);K.say(f'  numbers: best round {a}, this round {b}'+('   THE NUMBERS FELL. Look very carefully' if b<a-1 else '   (a difference under 1 means nothing)' if abs(a-b)<1 and a!=b else ''))
    q=closeups(K,n,g,k,d)
    if q: K.say(f'Then look at {os.path.relpath(q,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))}: the places that changed most, close up. Look before you answer. Small pieces often slip: tips, rims, straps, signs')
    K.say('Compare every view. Did anything get worse: something lost, bent, moved, a new hole, a wrong colour?')
    K.say('Go piece by piece: roof, walls, openings, small things. A piece that changed is not always better.' if 'head' not in K.views(n) else 'Go piece by piece: hair, face, top, arms, skirt, legs, boots, small things. A piece that changed is not always better.')
    K.say(f'  better or just as good, and nothing got worse: ./kit better {n}');K.say(f'  most is better, but one or two pieces got worse: ./kit putback {n} partname partname    (brings only those back)');K.say(f'  the round as a whole got worse:                                 ./kit worse {n} "what got worse, and where"    (this brings back your best round)')
def settled(K,n,s):
    if s.get('pending'): raise K.Stop(f'First say whether the last round got better. Look at round-{done(s)+1}.jpg, then ./kit better {n} or ./kit worse {n}')
def better(K,a):
    n=a[0];s=get(K,n);k=s.get('pending')
    if not k: raise K.Stop('There is no round waiting for an answer')
    if not same(K,n,k): raise K.Stop(f'You changed the file since this round was reviewed. Run ./kit build {n} and ./kit review {n}, look, and then answer')
    s['best']=k;s['pending']=0;s.setdefault('verdicts',[]).append([k,'better']);put(K,n,s);K.say(f'build {k} is now your best round');after_round(K,n,s)
def worse(K,a):
    n=a[0];s=get(K,n);k=s.get('pending')
    if not k: raise K.Stop('There is no round waiting for an answer')
    why=' '.join(a[1:]).strip()
    if len(why)<15: raise K.Stop(f'Say what got worse and where: ./kit worse {n} "...".  A slightly lower number alone is not worse. If you compared every view and cannot name anything that got worse, the answer is ./kit better {n}')
    g=s['best'];shutil.copy(dict(K.builds(n))[g],K.source(n));s['pending']=0;s['good']=g;s.setdefault('verdicts',[]).append([k,'worse',why]);b=[]
    for f in s['faults']:
        if f['status']=='fixed' and f['fixed']>g: f['status']='open';f['build']=g;f.pop('checked',None);b.append(f)
    put(K,n,s);K.say(f'thrown away. Your file is back to the best round, build {g}')
    if b: K.say('These faults are open again. Fix them in another way, one at a time:');[K.say('  '+line(f)) for f in b]
    after_round(K,n,s)
def neat(d): return '{\n'+',\n'.join(' '+json.dumps(k)+': '+('[\n'+',\n'.join('  '+json.dumps(x) for x in v)+'\n ]' if isinstance(v,list) and v and isinstance(v[0],dict) else json.dumps(v)) for k,v in d.items())+'\n}\n'
def putback(K,a):
    """keep the round, but bring single parts back from the best round"""
    n=a[0];s=get(K,n);k=s.get('pending') or 0;g=s.get('best')
    if not g or not k: raise K.Stop('putback works while a round is waiting for better or worse')
    src=K.source(n);now=json.load(open(src));old=json.load(open(dict(K.builds(n))[g]));O={q['name']:q for q in old['parts']};N={q['name']:q for q in now['parts']};want=[q.strip() for q in ' '.join(a[1:]).replace(',',' ').split()]
    if not same(K,n,k): raise K.Stop('You changed the file since this round was reviewed. Run build and review again')
    bad=[q for q in want if q not in O and q not in N]
    if bad or not want: raise K.Stop('Give the names of the parts to bring back. '+(f'Not found: {", ".join(bad)}. ' if bad else '')+'Parts that changed in this round: '+(', '.join(q for q in list(dict.fromkeys([*O,*N])) if O.get(q)!=N.get(q)) or 'none'))
    P=[O[q['name']] if q['name'] in want and q['name'] in O else q for q in now['parts'] if not(q['name'] in want and q['name'] not in O)];P+=[O[q] for q in want if q in O and q not in N];now['parts']=P;have={q['name'] for q in P}
    for q in now.get('seen',[]):
        if isinstance(q,dict) and isinstance(q.get('parts'),list): q['parts']=[p for p in q['parts'] if p in have]
    open(src,'w').write(neat(now));s['pending']=0;s['reviews']=[q for q in s['reviews'] if q!=k]
    s['good']=0;ro=[f for f in s['faults'] if f['status']=='fixed' and f['fixed']>g and set(f.get('names',[]))&set(want)]
    for f in ro: f['status']='open';f['build']=k;f.pop('checked',None);f['tries']=max(1,f.get('tries',0))
    put(K,n,s);K.say('back as they were in the best round: '+', '.join(q for q in want if q in O)+('   taken out, because they are new: '+', '.join(q for q in want if q not in O) if any(q not in O for q in want) else ''))
    K.say(f'Now ./kit build {n} and ./kit review {n}. This does not cost a round.')
    if ro: K.say('These faults were fixed with those parts, so they are open again:');[K.say('  '+line(f)) for f in ro]
def after_round(K,n,s):
    if done(s)>=ROUNDS: K.say(f'That was round {ROUNDS}, the last one. Do not change anything more. '+('' if same(K,n,K.builds(n)[-1][0]) else f'Run ./kit build {n} once, then ')+f'compare all your rounds one last time: ./kit pick {n}. Open faults go in your report')
    else: K.say('Now the review pictures: write down what is still wrong with ./kit fault, or, if there is nothing at all, ./kit clean '+n if same(K,n,K.builds(n)[-1][0]) else f'Go on with the open faults. Build after each change')
def review(K,a):
    """big pictures, the painting beside the model"""
    n=a[0];k=last(K,n);s=get(K,n);d=K.folder(n);o=[]
    if s.get('pending')==k: settled(K,n,s)
    if done(s)>=ROUNDS and k not in s['reviews']: raise K.Stop(f'You have done all {ROUNDS} rounds. Finish with ./kit final {n}')
    if s.get('pending') and s['pending']!=k: s['reviews']=[q for q in s['reviews'] if q!=s['pending']];s['pending']=0
    todo=[f for f in opened(s) if not f.get('tries')]
    if todo and s['reviews'] and k not in s['reviews']: raise K.Stop('Try every open fault at least once before the next round (one try each is enough here; three tries are only needed for leave) (change, build, ./kit check). Not tried yet: '+'; '.join(line(q) for q in todo)+f'.  If the kit has no part for it: ./kit leave {n} NUMBER "no part: what is missing"')
    new=k not in s['reviews']
    for v in K.views(n):
        p,m=f'{d}/r_pic.png',f'{d}/r_me.png';K.shoot(n,None,v,p);K.shoot(n,k,v,m);out=f'{d}/review-{v}.jpg';board(K,out,[('PICTURE '+v,p),('YOURS '+v,m)],760);o.append(out);os.remove(p);os.remove(m)
    if new:
        s['reviews'].append(k)
        if s.get('best') and not same(K,n,s['best']): s['pending']=k
        elif not s.get('best'): s['best']=k
    put(K,n,s)
    if s.get('pending'): rounds(K,n,s,k);K.say('After that answer, go on with the review:')
    K.say(f'CAN YOU START HELPERS? Then do not judge your own work: run ./kit judge {n} now and skip everything below. If you cannot, go on:')
    K.say(f'REVIEW of build {k}. Open these pictures one at a time and look at each for real:');[K.say('  '+os.path.relpath(q,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))) for q in o]
    K.say('Go from top to bottom of each picture. What would a player notice first? Look both ways: what is in the picture and not in your model, and what is in your model and NOT in the picture. Check the back too. Missing things, extra things, wrong shape, wrong size, wrong place, wrong material, holes, things that float.')
    K.say('Not faults: small bumps, paint texture, light and shadow, a missing leaf.')
    K.say(f'Write down each fault, worst first, five at most:  ./kit fault {n} {K.views(n)[0]} "what is wrong, where, and what it should be"')
    try: L=json.load(open(d+'/last.json'))
    except Exception: L={}
    if L.get('seen') and L.get('build')==k:
        K.say('The tool measured these on each side. It cannot tell which ones matter. Find each place in the picture and in yours, and say what the thing there really is:')
        for w,g in (('FRONT','front'),('RIGHT SIDE','side'),('LEFT SIDE','left'),('BACK','back'),('TOP','top')): [K.say(f'  {g}: '+q.split(' Something is missing')[0]) for q in [q for q in L['seen'] if f' in {w}:' in q][:2]]
    op=opened(s)
    if op: K.say('Still open from before:');[K.say('  '+line(f)) for f in op]
    K.say(f'Only if you find nothing at all and nothing is open:  ./kit clean {n}')
def fault(K,a):
    if len(a)<3 or a[1] not in K.views(a[0]): raise K.Stop(f'Use it like this: ./kit fault {a[0]} {K.views(a[0])[0]} "what is wrong, where, and what it should be".  The second word is one of: '+', '.join(K.views(a[0])))
    n=a[0];k=last(K,n);s=get(K,n);t=' '.join(a[2:]).strip()
    settled(K,n,s)
    if done(s)>=ROUNDS: raise K.Stop(f'That was the last round. Finish with ./kit final {n} and put this in your report')
    if len(t)<20: raise K.Stop('Say more: what is wrong, where on the picture, and what it should be')
    if not s['reviews'] or s['reviews'][-1]!=k: raise K.Stop(f'Look first: ./kit review {n}')
    if len(opened(s))>=5: raise K.Stop('Five faults are open already. Fix those first')
    f=dict(id=len(s['faults'])+1,view=a[1],text=t,status='open',build=k);s['faults'].append(f);put(K,n,s);K.say(f'written down as {line(f)}');K.say(f'When you have written down all of them, fix number {opened(s)[0]["id"]} first, then ./kit build {n}, then ./kit check {n} {opened(s)[0]["id"]}')
def refault(K,a):
    n,s,f=which(K,a,'./kit refault NAME NUMBER "the corrected words"');t=' '.join(a[2:]).strip()
    if len(t)<20: raise K.Stop('Say more: what is wrong, where on the picture, and what it should be')
    f['text']=t;put(K,n,s);K.say('changed to: '+line(f))
def cands(K,n,s):
    B=dict(K.builds(n));c=([s['reviews'][0]] if s['reviews'] else [])+[q[0] for q in s.get('verdicts',[]) if q[1]=='better'];c+=[s['first']] if s.get('first') else [];o=[];seen_=set()
    for k in sorted(set(c)):
        if k in B and open(B[k]).read() not in seen_: seen_.add(open(B[k]).read());o.append(k)
    return o
def mixed(n,c): import hashlib;return sorted(c,key=lambda k:hashlib.md5(f'{n}{k}'.encode()).hexdigest())
def pick(K,a):
    """at the very end: all rounds side by side without numbers. A later round is not always a better one"""
    n=a[0];s=get(K,n);c=cands(K,n,s);d=K.folder(n);L='ABCDEFGH'
    if not c: raise K.Stop(f'Nothing was reviewed yet. Run ./kit review {n}')
    settled(K,n,s);c=mixed(n,c)
    if len(a)<2:
        V=[v for v in K.views(n) if v in('front','head','corner','corner_front','side')][:3];rows=[]
        for v in V:
            P=[(f'PICTURE {v}',f'{d}/p_0.png')]+[(L[i],f'{d}/p_{i+1}.png') for i in range(len(c))];K.shoot(n,None,v,P[0][1]);[K.shoot(n,k,v,p) for k,(_,p) in zip(c,P[1:])];o=f'{d}/p_row_{v}.png';board(K,o,P,430);rows.append(o);[os.remove(p) for _,p in P]
        out=f'{d}/pick.jpg';subprocess.run(['magick',*rows,'-append',out],check=True);[os.remove(p) for p in rows];s['shown']=c;put(K,n,s);R=os.path.relpath(out,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        K.say(f'Look at {R}. These are your rounds in mixed order, without numbers.');K.say('Which one looks most like the picture as a whole, and which has something floating, bent or missing? Forget which one you made last.');K.say('If you can start a helper, let the helper choose: it only needs that picture and this question');K.say(f'Then: ./kit pick {n} LETTER');return
    if s.get('shown')!=c: raise K.Stop(f'Look first: ./kit pick {n}')
    q=a[1].upper()
    if q not in L[:len(c)]: raise K.Stop('Choose one of '+', '.join(L[:len(c)]))
    k=c[L.index(q)];s['best']=k;s['good']=k;s['picked']=[k,c];put(K,n,s);f=dict(K.builds(n))[k];new_=open(f).read()!=open(K.source(n)).read();shutil.copy(f,K.source(n))
    for f_ in s['faults']:
        if f_['status']=='fixed' and f_['fixed']>k: f_['status']='open'
    put(K,n,s);K.say(f'{q} is build {k}. Your file is set to it.');K.say((f'Now run ./kit build {n} once, then ' if new_ or K.builds(n)[-1][0]!=k else 'Now ')+f'./kit final {n} with your honest answers')
def which(K,a,use):
    n=a[0];s=get(K,n);f=next((q for q in s['faults'] if len(a)>1 and str(q['id'])==a[1]),None)
    if f is None: raise K.Stop(f'Use it like this: {use}.  Faults: '+('; '.join(line(q) for q in opened(s)) or 'none open'))
    if f['status']!='open': raise K.Stop(f'fault {f["id"]} is already closed ({f["status"]})')
    return n,s,f
def check(K,a):
    """picture, before, now"""
    n,s,f=which(K,a,'./kit check NAME NUMBER');k=last(K,n)
    if k<=f['build']: raise K.Stop(f'You have not built anything since you wrote this down. Fix it, run ./kit build {n}, then check')
    d=K.folder(n);P=[f'{d}/r_{i}.png' for i in range(3)];K.shoot(n,None,f['view'],P[0]);K.shoot(n,f['build'],f['view'],P[1]);K.shoot(n,k,f['view'],P[2]);out=f'{d}/check-{f["id"]}.jpg';board(K,out,list(zip(('PICTURE','BEFORE','NOW'),P)),700);[os.remove(p) for p in P]
    if f.get('checked')!=k: f['tries']=f.get('tries',0)+1
    f['checked']=k;put(K,n,s);K.say(line(f));K.say(f'look at {os.path.relpath(out,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))}: the picture, before, and now');K.say(f'Is this fault really gone in NOW?   gone: ./kit fixed {n} {f["id"]}     not gone: change something else, build and check again')
def fixed(K,a):
    n,s,f=which(K,a,'./kit fixed NAME NUMBER');k=last(K,n)
    if f.get('checked')!=k: raise K.Stop(f'Look before you say it is fixed: ./kit check {n} {f["id"]}')
    f['status']='fixed';f['fixed']=k;f['names']=changed(K,n,k-1 if k-1>=f['build'] else f['build'],k);s['good']=k;put(K,n,s);op=opened(s);K.say(f'fault {f["id"]} closed.');K.say('Next: '+line(op[0]) if op else f'All closed. A fix can break something else, so look again: ./kit review {n}')
def leave(K,a):
    n,s,f=which(K,a,'./kit leave NAME NUMBER "why it cannot be fixed"');k=last(K,n);t=' '.join(a[2:]).strip();j=f.get('tries',0);nop=t.lower().startswith(('no part','pictures disagree'))
    if len(t)<15: raise K.Stop('Say why it cannot be fixed: ./kit leave NAME NUMBER "why"')
    if j<3 and not nop: raise K.Stop(f'You have checked only {j} tries on this. Try 3 different things first. Only if the kit has no part that could make it: ./kit leave {n} {f["id"]} "no part: what is missing". If two pictures show it differently and yours follows the front: "pictures disagree: what"')
    f['status']='left';f['why']=t;put(K,n,s);K.say(f'fault {f["id"]} is left as it is. It will be printed at the end. Put it in your report')
def clean(K,a):
    n=a[0];s=get(K,n);k=last(K,n);op=opened(s);settled(K,n,s)
    if op: raise K.Stop('These are still open: '+'; '.join(line(f) for f in op))
    if not s['reviews'] or s['reviews'][-1]!=k: raise K.Stop(f'Your last build has not been looked at. Run ./kit review {n}')
    if len(s['reviews'])<2 and not s['faults']: K.say('You found nothing at all in the first look. That is rare. Open the review pictures once more, and count the windows, beams, straps and buttons in both')
    s['clean']=k;put(K,n,s);K.say(f'build {k} is looked at and clean. '+(f'Now compare all your rounds: ./kit pick {n}' if len(cands(K,n,s))>1 else f'Now finish: ./kit final {n} and the six answers'))
def bestscore(K,n):
    s=get(K,n) if on(K,n) else {};return score(dict(K.builds(n))[s['best']]) if s.get('best') in dict(K.builds(n)) else None
def after_build(K,n):
    if not on(K,n): return
    op=opened(get(K,n))
    if op: K.say('FAULTS YOU SAW YOURSELF, still open. These matter more than the numbers:');[K.say('  '+line(f)+f'   -> when fixed: ./kit check {n} {f["id"]}') for f in op]
def gate(K,n,anyway):
    """stops final until the last build was looked at. Old projects without faults.json are let through"""
    if not on(K,n): return
    s=get(K,n);op=opened(s);k=last(K,n);settled(K,n,s);end=done(s)>=ROUNDS
    if s.get('best') and end and not same(K,n,s['best']): raise K.Stop(f'This is not your best round. Run ./kit undo {n}, then ./kit build {n}')
    c=cands(K,n,s);pk=s.get('picked')
    if s.get('stopped') and not same(K,n,s['best']): raise K.Stop(f'This is not your best round. Run ./kit undo {n}, then ./kit build {n}')
    if len(c)>1 and not(pk and pk[1]==mixed(n,c) and same(K,n,pk[0])): raise K.Stop(f'Compare your rounds once more before you finish. The last one is not always the best: ./kit pick {n}')
    if pk: end=True
    if not anyway:
        if op and not end: raise K.Stop('You wrote down faults that are still open. Fix them, or ./kit leave them with a reason: '+'; '.join(line(f) for f in op))
        if s['clean']!=k and not end: raise K.Stop(f'Look at your last build with your own eyes first: ./kit review {n}')
    L=[f for f in s['faults'] if f['status']!='fixed']
    K.say(f'{done(s)} rounds, {sum(f["status"]=="fixed" for f in s["faults"])} faults fixed')
    if L: K.say('NOT FIXED. Put these in your report:');[K.say('  '+line(f)+('  because: '+f['why'] if f.get('why') else '')) for f in L]
def best(K,n,default):
    """undo goes to the last build where a fault was seen to be fixed, if there is one"""
    if not on(K,n): return default
    s=get(K,n);g=s.get('best') if done(s)>=ROUNDS or s.get('good',0)<s.get('best',0) else s.get('good');return next((f for k,f in K.builds(n) if k==g),default)
def gone(K,n,a,b):
    B=dict(K.builds(n))
    try: P=[[q.get('name') for q in json.load(open(B[i])).get('parts',[])] for i in(a,b)]
    except Exception: return []
    return [q for q in P[0] if q not in P[1]]
def judge(K,a):
    """hand the looking to fresh helpers: pages and a TASK.txt for each"""
    import judges as J
    n=a[0];k=last(K,n);s=get(K,n)
    if k not in s['reviews']: raise K.Stop(f'First ./kit review {n}')
    if s.get('stopped'): raise K.Stop(f'The helpers saw no clear gain any more. Finish with ./kit final {n}')
    if s.get('pending'): D=J.prepare_blind(K,n,s['best'],k);s['asked']=['pick',s['best'],k]
    else:
        if opened(s): raise K.Stop('There are open faults. Fix those first: '+'; '.join(line(f) for f in opened(s)))
        if done(s)>=ROUNDS: raise K.Stop(f'That was the last round. Finish with ./kit final {n}')
        D=J.prepare_check(K,n,k)+(J.prepare_map(K,n) if J.want_map(n) else []);s['asked']=['look',k]
    put(K,n,s);J.say(K,D,f'./kit judged {n}');K.say('Do not look at their pages and do not tell them what you think or what you changed.')
def judged(K,a):
    """read what the helpers wrote and act on it"""
    import judges as J
    n=a[0];k=last(K,n);s=get(K,n);q=s.get('asked')
    if not q or q[-1]!=k: raise K.Stop(f'The helpers have not been asked about this build. Run ./kit judge {n}')
    if q[0]=='pick':
        g=q[1];W=[]
        for i,t in enumerate(J.answers(K,n,['pick-1','pick-2'])):
            w=str(t.get('winner','')).strip().upper();W.append('same' if w not in('A','B') else ('new' if (w=='B')!=(i==1) else 'old'))
        v,why,stop=J.decide(K,n,W,g,k);s['asked']=None;s.setdefault('picks',[]).append([g,k,W,v]);put(K,n,s);K.say(f'The helpers said: {W[0]}, {W[1]}. {why}.')
        if v=='better':
            better(K,[n]);lost=gone(K,n,g,k)
            if lost: K.say('Parts that were in the round before and are not there now: '+', '.join(lost)+'. If the picture shows them, bring them back')
            if done(get(K,n))<ROUNDS: K.say(f'Next: ./kit judge {n}   (they look for what is still wrong)')
        else: worse(K,[n,'the helpers picked the round before: '+why])
        s=get(K,n)
        if stop or done(s)>=ROUNDS: s['stopped']=stop;s['picked']=[s['best'],mixed(n,cands(K,n,s))];put(K,n,s);K.say(f'STOP HERE. Another round costs more than it gains. Run ./kit undo {n}, ./kit build {n}, then ./kit final {n}. Put open faults in your report')
        return
    if J.want_map(n): J.read_map(K,n);K.say('The picture map is made. The kit now checks by itself what lies over what')
    V=K.views(n);old=[f['text'] for f in s['faults'] if f['status']=='left'];M=[m for m in J.merge(K,n,J.answers(K,n,['look-1','look-2'])) if m['what'] not in old]
    fc=[(V[0] if not t.startswith('back') else 'back' if 'back' in V else V[0],t) for t in J.group(J.PG.facts(K,n,k)) if t not in old];see=lambda q:[(m['view'] if m['view'] in V else V[0],m['what']) for m in q]
    c=4 if J.PG.KIND=='person' else 2;L=fc[:c]+see(m for m in M if len(m['by'])>1)+see(m for m in M if len(m['by'])==1 and m['big'])+fc[c:];s['asked']=None
    for v,t in L[:5]: s['faults'].append(dict(id=len(s['faults'])+1,view=v,text=t,status='open',build=k))
    if not L: s['clean']=k
    put(K,n,s)
    if not L: K.say(f'The helpers found nothing a player would notice. Finish: ./kit final {n} and your answers');return
    K.say('WHAT IS WRONG, worst first. The kit found some of these itself, the rest is what the helpers saw:');[K.say('  '+line(f)) for f in opened(s)]
    if len(L)>5: K.say(f'  {len(L)-5} more were seen and wait for the next round')
    K.say(f'Look at each one yourself first. If a helper is plainly wrong, or two pictures disagree: ./kit leave {n} NUMBER "pictures disagree: ..."')
    K.say(f'Fix number {opened(s)[0]["id"]} first, then ./kit build {n}, then ./kit check {n} {opened(s)[0]["id"]}. When all are done: ./kit review {n}, then ./kit judge {n}')
CMDS=dict(judge=judge,judged=judged,review=review,better=better,worse=worse,putback=putback,fault=fault,check=check,fixed=fixed,leave=leave,clean=clean,refault=refault,pick=pick)
