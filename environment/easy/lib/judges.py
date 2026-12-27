# other eyes than the builder's. The same file is used by the building kit and the people kit.
# The kit writes a folder for each helper: pictures and a TASK.txt with the real file names. A helper sees ONE question and nothing else. The kit reads the answers.
# From the kit's own pages.py: check(K,n,k,out) -> [files]   blind(K,n,a,b,out,swap) -> [files]   rowviews(K,n) -> [view of each row]   facts(K,n,k) -> [(key, text)]   KIND
import os,json,shutil,hashlib,re
import pages as PG
HERE=os.path.dirname(os.path.abspath(__file__));EASY=os.path.dirname(HERE)
def ask(K,n): return K.folder(n)+'/ask'
def rel(p): return os.path.relpath(p,os.path.dirname(EASY))
def names(F):
    F=[os.path.basename(f) for f in F];return F[0] if len(F)==1 else ', '.join(F[:-1])+' and '+F[-1]
def folder(K,n,tag,task,make):
    d=f'{ask(K,n)}/{tag}';shutil.rmtree(d,ignore_errors=True);os.makedirs(d);F=make(d);open(d+'/TASK.txt','w').write(open(f'{HERE}/{task}').read().replace('{FILES}',names(F)));return d
def say(K,D,then):
    K.say(f'START {len(D)} HELPERS, each a new one, all at the same time. The cheapest model is good enough. Give each one exactly this line and nothing else:')
    for d in D: K.say(f'  Read {os.path.abspath(d)}/TASK.txt and do exactly what it says, in that folder only.')
    K.say(f'When all have answered: {then}')
def answers(K,n,tags):
    o=[]
    for t in tags:
        p=f'{ask(K,n)}/{t}/answers.json'
        if not os.path.exists(p): raise K.Stop(f'The helper for {rel(ask(K,n))}/{t} has not written answers.json yet. Wait for it, or start a new helper with: Read {ask(K,n)}/{t}/TASK.txt and do exactly what it says, in that folder only.')
        try: a=json.load(open(p))
        except ValueError as e: raise K.Stop(f'{rel(p)} is not valid JSON ({e}). Start a new helper for that folder')
        o.append(a[0] if isinstance(a,list) and a else a)
    return o
def prepare_check(K,n,k): return [folder(K,n,f'look-{i}','task-check.txt',lambda d:PG.check(K,n,k,d)) for i in(1,2)]
def prepare_blind(K,n,a,b): return [folder(K,n,f'pick-{i}',PG.TASK_PICK,lambda d,i=i:PG.blind(K,n,a,b,d,i==2)) for i in(1,2)]
WORD=lambda t:{w[:5] for w in re.findall(r'[a-z]{4,}',t.lower())}-{'the','pictu','model','missi','shows','where','which','there','brown','small','front','upper','lower','right','side'}
def merge(K,n,A):
    """faults that both helpers named first, then those only one of them named"""
    V=PG.rowviews(K,n);L=[[dict(view=V[max(0,min(len(V),int(f.get('row') or 1))-1)],what=str(f.get('what','')),big=f.get('size')=='big') for f in a.get('faults',[]) if f.get('what')] for a in A];o=[]
    def like(a,b): x,y=WORD(a['what']),WORD(b['what']);return len(x&y)>=2 or bool(x&y) and a['view']==b['view']
    for i,F in enumerate(L):
        for f in F:
            g=next((q for q in o if like(q,f)),None)
            if g: g['by'].add(i);g['n']+=1;g['big']|=f['big'];g['views'].add(f['view'])
            else: o.append(dict(f,by={i},n=1,views={f['view']}))
    return sorted(o,key=lambda q:(-len(q['by']),-q['big'],-q['n']))
def worst(K,n,a,b):
    """what the kit itself sees wrong: only in a, only in b"""
    A,B=dict(PG.facts(K,n,a)),dict(PG.facts(K,n,b));return [t for q,t in A.items() if q not in B],[t for q,t in B.items() if q not in A]
def decide(K,n,W,old,new):
    """W: what each of the two picks named, 'old', 'new' or 'same'. Gives the answer, why, and whether to stop"""
    lost,came=worst(K,n,old,new);d=len(came)-len(lost)
    if PG.KIND=='person' and abs(d)>=2: # on people the small helpers miss what lies over what, and the kit does not
        return ('better' if d<0 else 'worse'),f'the kit itself sees {"less" if d<0 else "more"} lying where the picture shows something else ({len(lost)} squares gone, {len(came)} new)',False
    if W==['new','new']: return 'better','both helpers picked the new one without knowing which it was',False
    if W==['old','old']: return 'worse','both helpers picked the old one without knowing which it was',False
    return 'worse','the two helpers did not both pick the new one, so there is no clear gain',True
def group(L):
    """the kit's own findings, one line for each kind"""
    g={}
    for _,t in L: a,_,b=t.partition(' (square ');g.setdefault(a,[]).append(b.rstrip(')'))
    return [a+(f' (squares {", ".join(b)} on the chest grid)' if b[0] else '') for a,b in g.items()]
def want_map(n): return PG.KIND=='person' and not PG.mapped(n)
def prepare_map(K,n): return [folder(K,n,f'map-{i}','task-map.txt',lambda d:PG.grid(n,d)) for i in(1,2)]
def read_map(K,n):
    A=answers(K,n,['map-1','map-2']);o={}
    for v in('front','back'):
        o[v]={}
        for q in [c+str(r) for r in range(1,6) for c in 'ABCDEF']: o[v][q]=list(dict.fromkeys(str(w).lower() for a in A for w in a.get(v,{}).get(q,[])))
        if sum(not w for w in o[v].values())>3: raise K.Stop(f'The picture map is not complete ({v}). Start new helpers for map-1 and map-2')
        o[v]={q:w for q,w in o[v].items() if w}
    json.dump(o,open(K.folder(n)+'/map.json','w'))
