# which hero wears what
import importlib
POSE={};THICK=dict(maud=.012,kestrel=.012,ysolde=.012);BRAID=None;TOP={}
for _h in('maud','kestrel','ashka','ysolde','aldric','harrow','gideon','ansel'):
    try: POSE[_h]=importlib.import_module('wear_'+_h).POSE
    except ModuleNotFoundError: pass
import people
for _h in people.P:
    try: POSE[_h]=people.wear(_h).POSE;THICK[_h]=.012
    except Exception as e: print('PERSON',_h,'outfit not ready:',repr(e)[:200])
def build(G):
    import dress;D=dress.Dress(G);importlib.import_module('wear_'+G['h']).build(D,G);print('PARTS',len(D.parts));return D.parts
for _h in people.P: # fur or a thick collar on the back pushes hanging braids out
    try:
        _b={q.get('name') for q in people.P[_h].get('parts',[]) if q.get('covers_shoulder') and (q.get('back') or q.get('front'))};TOP[_h]=.014 if _b and any(q.get('type')=='fur' and q.get('on') in _b for q in people.P[_h]['parts']) else .008 if _b else 0.
        _n={q.get('name'):q for q in people.P[_h].get('parts',[])};_u=lambda q:_n.get(q.get('on')) # fur on shoulder armour stands higher still
        for q in _n.values():
            if q.get('type')=='fur' and TOP[_h]:
                r=_u(q);k=0.
                while r is not None and r.get('type')=='panel': k+=float(r.get('raise') or .006)+.003;r=_u(r)
                if k and r is not None and r.get('zone')=='arms': TOP[_h]=max(TOP[_h],.014+k+.4*float(q.get('length') or .045))
    except Exception: pass
