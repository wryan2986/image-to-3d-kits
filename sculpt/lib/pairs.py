"""which parts of two pictures are the same thing. Plain Python only: make.py uses it without numpy"""
def twins(O):
    """small loose things (studs, rings, buckles) that the side picture and the front or back picture both show: each side one that is the same thing as one in front. It is built once, where the front or back picture has it"""
    if '_twins' in O: return O['_twins']
    Q=O['parts'];o=set();used=set();c=[];sz=lambda p:max(p['u'][1]-p['u'][0],p['z'][1]-p['z'][0])
    for a,p in Q.items():
        if p['view']!='side' or sz(p)>.6 or O['items'].get(p['item'],{}).get('kind','').split()[:1] not in(['studs'],['plate'],['flat']): continue
        for b,q in Q.items():
            if q['view']=='side' or q['item']!=p['item'] or sz(q)>.6 or sum(q['u'])<=0: continue
            if (q['view']=='front')!=(sum(p['u'])<0): continue
            m=(min(p['z'][1],q['z'][1])-max(p['z'][0],q['z'][0]))/(max(p['z'][1],q['z'][1])-min(p['z'][0],q['z'][0]))
            if m>(.62 if sz(p)<.2 else .3): c.append((m,a,b))
    for m,a,b in sorted(c,reverse=True):
        if a in o or a in used or b in used: continue
        used|={a,b}
        if Q[b].get('rim',0)<.12: o.add(a) # else the front picture only sees its narrow side
    for it in O['items']: # long thin ones (whiskers): the same number on both pictures, so the same ones
        f=[a for a,p in Q.items() if p['item']==it and p['view']=='front' and sum(p['u'])>0];s_=[a for a,p in Q.items() if p['item']==it and p['view']=='side']
        if O['items'][it].get('kind','').split()[:1]==['studs'] and f and len(f)==len(s_) and min(sz(Q[a]) for a in f)>.2: o|=set(s_)
    O['_twins']=o;return o
