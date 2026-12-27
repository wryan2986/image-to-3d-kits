# people made with the easy kit: everything about them is in people/<name>/person.json, no code
import json,os,sys,types
import numpy as np
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));P={}
LOOKS=('aldric','gideon','harrow','ansel','maud','kestrel','ashka','ysolde')
def path(h): return f'{ROOT}/people/{h}/person.json'
def load():
    d=f'{ROOT}/people'
    for h in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if h in LOOKS or not os.path.exists(path(h)): continue
        try: P[h]=json.load(open(path(h)))
        except Exception as e: P[h]={'_bad':str(e)}
load()
def like(h): return P[h].get('look','gideon' if P[h].get('sex')=='man' else 'maud') if h in P else h
def man(h): return P[h].get('sex')=='man'
def men(): return tuple(h for h in P if man(h))
def women(): return tuple(h for h in P if not man(h))
def lids(E,HE,q,sex):
    """full lid curves from four points, using the shape of the hand-measured heroes' eyes"""
    N=21;u=np.linspace(0,1,N);S={'u':[],'l':[]}
    for h in HE:
        for s in 'lr':
            for k in 'ul':
                c=np.array(E[h][s+k]);y=np.interp(c[0,0]+u*(c[-1,0]-c[0,0]),c[:,0],c[:,1]);y=y if s=='r' else y[::-1];w=(c[-1,0]-c[0,0]);t=y-(y[0]+(y[-1]-y[0])*u);S[k].append(t/w)
    Su,Sl=[np.mean(S[k],0) for k in 'ul'];out={}
    for s,n in(('l','left'),('r','right')):
        a,b,t,m=[np.array(q[n][k],float) for k in('inner','outer','top','bottom')];ch=a[1]+(b[1]-a[1])*u;x=a[0]+(b[0]-a[0])*u
        def fit(S_,aim,f):
            lo,hi=0.,900.
            for _ in range(40):
                mid=(lo+hi)/2;v=f(ch+S_*mid);
                if (v>aim)==(f is np.min): lo=mid
                else: hi=mid
            return ch+S_*mid
        yu=fit(Su,min(t[1],min(a[1],b[1])-1),np.min);yl=fit(Sl,max(m[1],max(a[1],b[1])+.5),np.max);yl=np.maximum(yl,yu);z=lambda y:[(float(p),float(r)) for p,r in(zip(x,y) if s=='r' else zip(x[::-1],y[::-1]))]
        out[s+'u']=z(yu);out[s+'l']=z(yl);out[s+'i']=tuple(float(v) for v in q[n]['iris'])
    return out
def eyes(E,NECK,BEARD):
    MEN=LOOKS[:4]
    base={h:E[h] for h in LOOKS if h in E}
    for h,d in P.items():
        try:
            q=d['eyes'];E[h]=lids(base,[k for k in base if (k in MEN)==man(h) and k!='ysolde'],q,d['sex']);ipd=abs(q['right']['iris'][0]-q['left']['iris'][0]);nk=d.get('neck');NECK[h]=(abs(nk[1]-nk[0])/2 if nk else ipd*(1.05 if man(h) else .73))
            b={'none':0,'short':14,'full':25}.get(d.get('beard','none'),0)
            if b: BEARD[h]=b*ipd/333
        except KeyError: pass
HAIR=dict( # dark, mid, light (linear)
 ginger=((.045,.0045,.0010),(.27,.030,.0040),(.60,.105,.016)),brown=((.010,.0038,.0016),(.058,.021,.007),(.20,.080,.028)),dark_brown=((.0075,.0035,.0020),(.036,.0155,.0085),(.115,.052,.029)),black=((.004,.0028,.0024),(.012,.008,.0065),(.045,.032,.027)),
 dark_red=((.0055,.0022,.0016),(.022,.0065,.0040),(.066,.021,.012)),blonde=((.110,.029,.0050),(.56,.148,.026),(.92,.385,.095)),grey=((.017,.0105,.007),(.125,.088,.062),(.52,.43,.345)),light_brown=((.020,.008,.003),(.13,.050,.017),(.36,.155,.055)))
def hexhair(v):
    """dark, mid and light strands from one colour read off the picture"""
    from garments import hexed
    x=hexed(v)
    if not x: return None
    m=x[0];t=max(m);k=1+.68*min(1,max(0,(t-.12)/.25));m=tuple(t*(v/t)**k for v in m) # light passing through many fair strands loses red first and turns them green: start redder
    g=sum(m)/3;return tuple(v**1.12*.20 for v in m),m,tuple(min(.95,(v*.85+g*.15)*2.6+.01) for v in m)
def hair(COL):
    for h,d in P.items(): COL[h]=HAIR.get(d.get('hair_colour')) or hexhair(d.get('hair_colour')) or COL[like(h)]
def wear(h):
    """the outfit module hero.py asks for"""
    n='wear_'+h
    if n in sys.modules: return sys.modules[n]
    import garments;m=types.ModuleType(n);garments.module(m,h,P[h]);sys.modules[n]=m;return m
