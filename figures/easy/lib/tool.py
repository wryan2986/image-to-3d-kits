# the commands behind ./kit for soft figures. It stands on the building kit's tool (pictures, grids, scores, the look-and-fix loop)
import sys,os,json,math,glob,shutil,subprocess,time
HERE=os.path.dirname(os.path.abspath(__file__));EASY=os.path.dirname(HERE);ROOT=os.path.dirname(os.path.dirname(EASY));sys.path[:0]=[HERE,ROOT+'/environment/easy/lib']
import importlib.util
import bpy,numpy as np
_s=importlib.util.spec_from_file_location('base',ROOT+'/environment/easy/lib/tool.py');T=importlib.util.module_from_spec(_s);sys.modules['base']=T;_s.loader.exec_module(T)
import parts as PT,soft as SF,align as AL,seg as SG
from parts import Bad
from mathutils import Vector
from mathutils.bvhtree import BVHTree
say,Stop=T.say,T.Stop;A=T.A;T.EASY=EASY;T.ENV=os.path.dirname(EASY);T.TILT=(0,)
folder=lambda n:f'{EASY}/work/{n}';SETS=('body','head','dressed');HT=2.
def info(n):
    p=folder(n)+'/figure.json'
    if not os.path.exists(p): raise Stop(f'There is no figure called "{n}" yet. Start with: ./kit new {n} ../../picturekit/subjects/{n}')
    return json.load(open(p))
def sub(n,s): I=info(n);q=I['sets'].get(s);return dict(name=f'{n}/{s}',set=s,views=list(q),box=q,width=1,depth=1,height=max(b[3]-b[2] for b in q.values()),weak=[]) if q else None
T.ext=lambda I,v:(tuple(I['box'][v][:2]),tuple(I['box'][v][2:]))
# ---------------------------------------------------------------- pictures
def cutout(p,n):
    im=T.load(p);M=T.figure(im);k=max(2,max(im.shape)//700);S=M[::k,::k];L=T.label(S,4);keep=np.zeros(S.shape,bool)
    for q in L:
        if len(q)>.004*len(L[0]): keep[q[:,0],q[:,1]]=True
    K=keep.copy()
    for a in(0,1): K|=np.roll(keep,1,a)|np.roll(keep,-1,a)
    V=AL.views(im,M&np.repeat(np.repeat(K,k,0),k,1)[:M.shape[0],:M.shape[1]],n)
    if V is None: raise Stop(f'{os.path.basename(p)} does not show {n} separate views')
    return V
def face(src,dst,v,scales,rows=(.09,.21),row=None):
    f=src[v][0];h=f.shape[0];c=np.where(f[int(h*rows[0]):int(h*rows[1]),:,3].any(0))[0];x0,x1=c.min(),c.max();b=(int(h*rows[0]),int(h*rows[1]),int(x0+(x1-x0)*.08),int(x0+(x1-x0)*.92));r=AL.find(f,b,dst[v][0],scales,row=row);return r,b
def full(M):
    """the biggest boxes that are all thing and no background"""
    H,W=M.shape;I=np.pad(M.astype(float).cumsum(0).cumsum(1),((1,0),(1,0)));o=[]
    for h in np.linspace(.2,.9,8):
        for w in np.linspace(.12,.9,14):
            a,b=int(H*h),int(W*w);y,x=np.meshgrid(np.linspace(0,H-a,14).astype(int),np.linspace(0,W-b,20).astype(int),indexing='ij');c=(I[y+a,x+b]-I[y,x+b]-I[y+a,x]+I[y,x])/(a*b);j=np.unravel_index(c.argmax(),c.shape)
            if c[j]>.97: o.append((a*b,(int(y[j]),int(y[j])+a,int(x[j]),int(x[j])+b)))
    o=[q for _,q in sorted(o)[::-1]];p=[]
    for q in o:
        if all(abs(q[0]-k[0])+abs(q[1]-k[1])>H*.15 or abs(q[2]-k[2])+abs(q[3]-k[3])>W*.15 for k in p): p.append(q)
    return p[:3] or [(int(H*.2),int(H*.8),int(W*.2),int(W*.8))]
def stretch(n,V,box):
    """the bare body is often drawn with a bigger head than the dressed figure. Below the neck it is then made larger, so both agree"""
    if 'dressed' not in box: return 1.
    S=V['body'][1][0][...,3]>.5;h=len(S);w=S.sum(1).astype(float);lo,hi=int(h*.2),int(h*.6);r=lo+int(np.argmin(T.blur(w[lo:hi,None],3)[:,0]));zn=HT*(1-r/h);g=box['dressed']['front'][2]+.03*HT;f=(zn-g)/zn
    if abs(f-1)<.04 or not .7<f<1.5: return 1.
    e=.06;z=np.linspace(0,HT,1200);sc=1+(f-1)*np.clip((zn+e-z)/(2*e),0,1);nz=np.r_[0,np.cumsum((sc[1:]+sc[:-1])/2*np.diff(z))];nz+=HT-nz[-1]
    for i,v in enumerate(('front','side','back')):
        im=V['body'][i][0];b=box['body'][v];H,W=im.shape[:2];u=HT/H;m=max(1.,f);a0,a1=b[0]*m,b[1]*m;NH,NW=int((nz[-1]-nz[0])/u),int(abs(a1-a0)/u);Z=np.linspace(nz[-1],nz[0],NH);z0=np.interp(Z,nz,z);k=np.interp(z0,z,sc);X=np.linspace(a0,a1,NW)[None]/k[:,None];px=(X-b[0])/(b[1]-b[0])*(W-1);py=np.tile(((HT-z0)/HT*(H-1))[:,None],(1,NW));ok=(px>=0)&(px<=W-1);pm=im.copy();pm[...,:3]*=pm[...,3:4];q=np.where(ok[...,None],T.sample(pm,px,py),0);al=np.maximum(q[...,3:4],1e-3);o=np.concatenate([np.where(q[...,3:4]>.02,q[...,:3]/al,1),(q[...,3:4]>.5).astype(np.float32)],2).astype(np.float32)
        V['body'][i]=(o,)+tuple(V['body'][i][1:]);box['body'][v]=[a0,a1,nz[0],nz[-1]]
    return f
def beside(V,box,z0,z1,w):
    """where a piece sits front to back: the middle of the dressed side view at that height, if it is about as deep"""
    m=V['dressed'][1][0][...,3]>.5;q=box['dressed']['side'];r=[int(np.clip((q[3]-z)/(q[3]-q[2])*len(m),0,len(m)-1)) for z in(z1,z0)];c=np.where(m[r[0]:r[1]+1].any(0))[0]
    if not len(c): return 0.
    a,b=[q[0]+t/m.shape[1]*(q[1]-q[0]) for t in(c.min(),c.max()+1)];return (a+b)/2 if .7<(b-a)/w<1.45 else 0.
def new(a):
    if len(a)<2: raise Stop('Use it like this: ./kit new wick ../../picturekit/subjects/wick')
    n,src=a[:2];pj=src+'/plan.json'
    if not os.path.exists(pj): raise Stop(f'{src} has no plan.json. The picture kit makes it')
    if os.path.exists(folder(n)+'/parts.json') and '--again' not in a: raise Stop(f'"{n}" exists already. To read the pictures again and keep parts.json, add --again')
    P=json.load(open(pj));pic=lambda k:f'{src}/pictures/{k}.png';V={k:cutout(pic(k),3) for k in('body','head','dressed','hair') if os.path.exists(pic(k))};pieces=[]
    if 'body' not in V: raise Stop('body.png is missing. The figure is measured from it')
    for q in P.get('pieces',[]):
        k=q['file'];vs=q.get('views',['front','back'])
        if os.path.exists(pic(k)): V[k]=cutout(pic(k),len(vs));pieces.append((k,vs))
    u=HT/V['body'][0][0].shape[0];box={};B=V['body'];NM=('front','side','back');sh=lambda s,i:V[s][i][0].shape
    def put(s,v,x0,z1,w,h,k): box.setdefault(s,{})[v]=[x0,x0+w*k,z1-h*k,z1]
    h,w=sh('body',0)[:2];put('body','front',-w*u/2,HT,w,h,u);m=B[1][0][...,3]>.5;h1,w1=m.shape;u1=HT/h1;r=[np.where(m[int(h1*t)])[0] for t in(.5,.55,.6)];c=np.mean([(q.min()+q.max())/2 for q in r]);put('body','side',-c*u1,HT,w1,h1,u1);put('body','back',0,HT,*sh('body',2)[1::-1],HT/sh('body',2)[0]);q=box['body'];wb=q['back'][1]-q['back'][0];q['back'][:2]=[wb/2,-wb/2];fits={}
    def place(s,r,b,r1,b1,src_='body'):
        k0=box[src_];fx,fz=k0['front'][0],k0['front'][3];us=(k0['front'][1]-fx)/sh(src_,0)[1];k=us/r[1];x0=fx+b[2]*us-r[3]*k;z1=fz-b[0]*us+r[2]*k;put(s,'front',x0,z1,*sh(s,0)[1::-1],k)
        us=(k0['side'][1]-k0['side'][0])/sh(src_,1)[1];y0=k0['side'][0]+b1[2]*us-r1[3]*k;zz=k0['side'][3]-b1[0]*us+r1[2]*k;put(s,'side',y0,zz,*sh(s,1)[1::-1],k)
        f=box[s]['front'];hb,wb=sh(s,2)[:2];o=V[s];dz=(o[2][2]-o[0][2])*k;cx=(f[0]+f[1])/2;box[s]['back']=[cx+wb*k/2,cx-wb*k/2,z1-dz-hb*k,z1-dz]
    G=np.geomspace
    for s,lo,hi in(('dressed',.6,2.2),('head',1.1,8.)):
        if s not in V: continue
        r,b=face(B,V[s],0,G(lo,hi,22 if hi<2 else 34));dt=V[s][1][2]-V[s][0][2];r1,b1=face(B,V[s],1,G(r[1]*.97,r[1]*1.03,5),row=lambda q:r[2]-dt);place(s,r,b,r1,b1);fits[s]=min(r[0],r1[0])
        if s=='dressed': # clothes and hair hide the trunk, so the middle of the head decides front and back
            def mid(k):
                m=V[k][1][0][...,3]>.5;q=box[k]['side'];c=np.where(m[:int(len(m)*.3)].any(0))[0];return q[0]+(c.min()+c.max()+1)/2/m.shape[1]*(q[1]-q[0])
            d=mid('body')-mid(s);q=box[s]['side'];q[0]+=d;q[1]+=d
    st=1.
    if 'hair' in V: # drawn in the same place as on the head picture
        for i,v in enumerate(NM):
            f=box['head'][v];k=(f[1]-f[0])/sh('head',i)[1];z=f[3]-(V['hair'][i][2]-V['head'][i][2])*abs(k);x=f[0]+(V['hair'][i][1]-V['head'][i][1])*k;H,W=sh('hair',i)[:2];box.setdefault('hair',{})[v]=[x,x+W*k,z-H*abs(k),z]
    held=[w for w in P.get('not_worn',[])];hand={}
    for k_,vs in pieces:
        pq=next(q for q in P['pieces'] if q['file']==k_);big=bool(pq.get('big'))
        if k_ in held:
            f=V[k_][0][0];k=float(pq.get('tall',.55))/f.shape[0];g_=1 if pq.get('hand')=='left' else -1;bm=B[0][0][...,3]>.5;far=np.where(bm[:,int(bm.shape[1]*.03):int(bm.shape[1]*.1)].any(1))[0];hz=HT*(1-far.mean()/len(bm));hx=g_*(box['body']['front'][1]-.13);hand[k_]=(hx,hz,k*f.shape[0])
            for i,v in enumerate(vs): H,W=sh(k_,i)[:2];g=1 if v!='back' else -1;box.setdefault(k_,{})[{'left side':'side'}.get(v,v)]=[-W*k/2*g,W*k/2*g,0,H*k]
            continue
        kd=(box['dressed']['front'][1]-box['dressed']['front'][0])/sh('dressed',0)[1];f=V[k_][0][0];H,W=f.shape[:2];D=V['dressed'][0][0];best=(-1,)
        for bb in full(f[...,3]>.5):
            for rr in(AL.find(f,bb,D,[s for s in G(.12,1.3,30) if H*s>D.shape[0]*(.35 if big else .12)],big=.06),):
                if rr[0]>best[0]: best=(*rr,bb)
        fits[k_]=best[0];s_=best[1];bb=best[4];k=kd*s_;dx=box['dressed']['front'];x0=dx[0]+best[3]*kd-bb[2]*k;c0=x0+W*k/2;x0-=c0 if abs(c0)<.13 and not pq.get('views') else 0;z1=dx[3]-best[2]*kd+bb[0]*k
        for i,v in enumerate(vs):
            v={'left side':'side'}.get(v,v);H,W=sh(k_,i)[:2];cx=x0+sh(k_,0)[1]*k/2;box.setdefault(k_,{})[v]=[x0,x0+W*k,z1-H*k,z1] if v=='front' else [cx+W*k/2,cx-W*k/2,z1-H*k,z1] if v=='back' else [-W*k/2+(c1_:=beside(V,box,z1-H*k,z1,W*k)),W*k/2+c1_,z1-H*k,z1]
    st=stretch(n,V,box);gr=min(q[2] for s_ in('body','dressed') if s_ in box for q in box[s_].values())
    for s_,q_ in box.items():
        if s_ not in held: [b.__setitem__(slice(2,4),[b[2]-gr,b[3]-gr]) for b in q_.values()]
    fit=byc(V,box,[k for k,_ in pieces if k not in held],P,B)
    for k_,(hx,hz,H) in hand.items(): # it hangs from the hand
        q=box['body']['front'];m=V['body'][0][0][...,3]>.5;h_,w_=m.shape;r=np.where(m[:,int(w_*.04):int(w_*.12)].any(1))[0];hz=q[3]-r.mean()/h_*(q[3]-q[2])
        for b in box[k_].values(): w=(b[1]-b[0])/2;hx=math.copysign(q[1]-.13,hx);b[:]=[hx-w,hx+w,hz-H,hz]
    for s in V:
        os.makedirs(f'{folder(n)}/{s}',exist_ok=True)
        for v,c_ in zip([{'left side':'side'}.get(v,v) for v in dict(pieces).get(s,NM)],V[s]): T.save(c_[0],f'{folder(n)}/{s}/{v}.png')
    box={s:{v:[round(float(z),4) for z in b] for v,b in q.items()} for s,q in box.items()};json.dump(dict(name=n,who=P.get('who',''),sets=box,fits={k:round(v,2) for k,v in fits.items()},pieces=[k for k,_ in pieces],fit=fit),open(folder(n)+'/figure.json','w'),indent=1)
    os.makedirs(folder(n)+'/history',exist_ok=True)
    for s in box: grids(n,s)
    if not os.path.exists(folder(n)+'/parts.json'): open(folder(n)+'/parts.json','w').write(START)
    js=read(n);mt=js.setdefault('materials',{});CL=[]
    for s in V:
        if s in('dressed','head'): continue
        for i,(sh_,c) in enumerate(SG.groups(V[s][0][0])[:4]):
            if sh_<.05: continue
            nm=f'{s} {i+1}';H3=SG.three(c);CL.append((nm,sh_,np.median(c,0)));mt.setdefault(nm,dict(like='felt',colours=H3))
    txt=json.dumps(js['materials']);body=json.dumps({k:v for k,v in js.items() if k!='materials'});open(folder(n)+'/parts.json','w').write(neat(js))
    say(f'{n}: '+(f'{box["dressed"]["front"][3]:.2f} tall when dressed' if 'dressed' in box else '2.00 tall')+'. All pictures use the same numbers');st!=1 and say(f'  the bare body was drawn with a {("bigger" if st>1 else "smaller")} head than the dressed figure. I made it {(st-1)*100:+.0f}% below the neck, so that both agree');[say(f'  {k}: lined up with the body, fit {v*100:.0f}%'+('' if v>(.42 if k in SETS else .52) else '  <- LOOK: is it in the right place? If not: ./kit place')) for k,v in fits.items() if k in SETS];[say(f'  {k}: '+(f'found in the dressed picture, x {box[k]["front"][0]:.2f} to {box[k]["front"][1]:.2f}, z {box[k]["front"][2]:.2f} to {box[k]["front"][3]:.2f}'+(f', leans {fit[k]["tilt"]} degrees' if fit[k].get('tilt') else '') if k in fit else f'hangs from the hand in T pose, x {box[k]["front"][0]:.2f} to {box[k]["front"][1]:.2f}, z {box[k]["front"][2]:.2f} to {box[k]["front"][3]:.2f}' if k in held else 'NOT found by its colour. Set it with ./kit place')) for k,_ in pieces];say('  colours read from the pictures, ready in "materials" (set "like" to the right surface): '+', '.join(f'{a} ({T.cname(c)}, {b*100:.0f}%)' for a,b,c in CL));say(f'NEXT: look at '+', '.join(f'work/{n}/grid-{s}-{v}.png' for s in box if s in SETS for v in('front','side')))
def neat(js):
    """parts.json with one part, one material and one seen line in each line"""
    J=json.dumps;o=['{'];ks=list(js)
    for i,k in enumerate(ks):
        v=js[k];e=',' if i<len(ks)-1 else ''
        if isinstance(v,list) and v: o+=[f' {J(k)}: [',',\n'.join('  '+J(q) for q in v),' ]'+e]
        elif isinstance(v,dict) and v: o+=[f' {J(k)}: {{',',\n'.join(f'  {J(a)}: {J(b)}' for a,b in v.items()),' }'+e]
        else: o.append(f' {J(k)}: {J(v)}'+e)
    return '\n'.join(o)+'\n}\n'
def byc(V,box,names,P,B):
    """put each piece where its colours are in the dressed picture"""
    if 'dressed' not in V or not names: return {}
    src={'body':[V['body'][0][0]]};out={}
    if 'hair' in V: src['hair']=[V['hair'][0][0]]
    for k in names: src[k]=[V[k][0][0]]
    MF,MS=[SG.split(src,V['dressed'][i][0]) for i in(0,1)];bf,bs=box['dressed']['front'],box['dressed']['side']
    def lumps(M,least=.08):
        L=T.label(M,40);o=[]
        for q in L:
            if len(q)>least*len(L[0]): m=np.zeros(M.shape,bool);m[q[:,0],q[:,1]]=True;o.append(m)
        return o
    for k in names:
        pq=next(q for q in P['pieces'] if q['file']==k);F=lumps(MF[k]);S=lumps(MS[k])
        if not F or MF[k].sum()<.004*(V['dressed'][0][0][...,3]>.5).sum(): continue
        im=V[k][0][0][...,3]>.5;h,w=im.shape;pair=len(F)>1 and pq.get('views') and F[1].sum()>.6*F[0].sum();b=SG.box(F[0] if pair and SG.box(F[0],bf)[0]+SG.box(F[0],bf)[1]>0 else F[1] if pair else np.any(F,0),bf);wd=b[1]-b[0];q={}
        if pq.get('big'): # drawn with its sleeves held out: the hem gives the size, the lowest line the place
            t=np.where(MF[k].sum(1)>.2*MF[k].sum(1).max())[0];g=lambda M,z,H_:np.quantile([np.ptp(np.where(l)[0]) for l in M[int(z-H_*.16):z+1] if l.any()],.9);u=(bf[1]-bf[0])/MF[k].shape[1];s=g(MF[k],t.max(),np.ptp(t))*u/g(im,h-1,h);H=h*s;b=[-w*s/2,w*s/2,b[2],b[2]+H]
        H=b[3]-b[2];wd=b[1]-b[0];cx=(b[0]+b[1])/2;sb=SG.box(np.any(S,0),bs) if S else None
        for v,o in box[k].items():
            if v=='front': o[:]=b
            elif v=='back': o[:]=[cx+wd/2,cx-wd/2,b[2],b[3]]
            elif sb: o[:]=[sb[0],sb[1],b[2],b[3]]
        out[k]={}
        if pq.get('round') and S and not pq.get('big'):
            g=SG.lean(im,wd,np.any(S,0),bs)
            if g['fit']>.6: # its own size stays: width from the front view, height in step
                out[k]=dict(tilt=g['tilt'],y=round(g['y'],3),fit=round(g['fit'],2));H=wd*h/w;[o.__setitem__(slice(2,4),[g['z']-H/2,g['z']+H/2]) for o in box[k].values()]
    return out
def grids(n,s):
    I=sub(n,s)
    for v in I['views']: a,b=T.ext(I,v);e=.05*max(abs(a[1]-a[0]),b[1]-b[0]);g=1 if a[1]>a[0] else -1;T.grid(I,I['name'],v,(a[0]-g*e,a[1]+g*e),(b[0]-e,b[1]+e),.05 if b[1]-b[0]<.9 else .1,'grid-'+v,1000);os.replace(f'{folder(n)}/{s}/grid-{v}.png',f'{folder(n)}/grid-{s}-{v}.png')
def placec(a):
    try: n,s=a[:2];l,r,b,t=map(float,a[2:6])
    except Exception: raise Stop('Use it like this: ./kit place wick coat -0.6 0.6 0.5 1.4   (left edge, right edge, bottom, top of the whole piece picture, in the numbers of the dressed grid)')
    I=info(n);q=I['sets'].get(s)
    if not q: raise Stop('Pictures: '+', '.join(I['sets']))
    f=q['front'];k=(r-l)/(f[1]-f[0]);H0=f[3]-f[2]
    for v,o in q.items(): h=(o[3]-o[2])*(t-b)/H0;w=(o[1]-o[0])*(k if v!='side' else (t-b)/H0);c=(l+r)/2 if v!='side' else (o[0]+o[1])/2;o[:]=[c-w/2,c+w/2,t-h,t]
    if 'side' in q and 'dressed' in I['sets'] and s not in(*SETS,'hair'):
        V={'dressed':[0,(T.load(f'{folder(n)}/dressed/side.png'),)]};o=q['side'];c=beside(V,I['sets'],o[2],o[3],o[1]-o[0]);w=o[1]-o[0];o[:2]=[c-w/2,c+w/2]
    json.dump(I,open(folder(n)+'/figure.json','w'),indent=1);grids(n,s);say(f'{s} moved. Look at work/{n}/grid-{s}-front.png')
def split(q):
    s,_,v=q.partition('-');return s,v or 'front'
def zoom(a):
    try: n,w=a[:2];x0,x1,z0,z1=map(float,a[2:6]);s,v=split(w);I=sub(n,s);assert I and v in I['views']
    except Stop: raise
    except Exception: raise Stop('Use it like this: ./kit zoom wick body-front -0.3 0.3 1.4 2.0   (picture-view, left, right, bottom, top). Pictures: '+(', '.join(info(a[0])['sets']) if a else 'body, head, dressed'))
    x0,x1=min(x0,x1),max(x0,x1);A_=(x1,x0) if v=='back' else (x0,x1);sz=max(x1-x0,z1-z0);T.grid(I,I['name'],v,A_,(z0,z1),.02 if sz<.7 else .05,'zoom',1000);os.replace(f'{folder(n)}/{s}/zoom.png',f'{folder(n)}/zoom.png');say(f'look at work/{n}/zoom.png')
def colour(a):
    try: n,w=a[:2];s,v=split(w);I=sub(n,s);x0,x1,z0,z1=map(float,a[2:6]);assert I and v in I['views']
    except Stop: raise
    except Exception: raise Stop('Use it like this: ./kit colour wick coat-front -0.1 0.1 0.7 0.9   (a spot that shows only that one thing)')
    im=T.load(f'{folder(n)}/{s}/{v}.png');h,w_=im.shape[:2];(a0,a1),(b0,b1)=T.ext(I,v);i=sorted(int(np.clip((q-a0)/(a1-a0)*(w_-1),0,w_-1)) for q in(x0,x1));j=sorted(int(np.clip((b1-q)/(b1-b0)*(h-1),0,h-1)) for q in(z0,z1));c=im[j[0]:j[1]+1,i[0]:i[1]+1].reshape(-1,4);c=c[c[:,3]>.5,:3]
    if len(c)<20: raise Stop('Nothing of the figure is in that spot')
    g_=[q for q in SG.groups(np.concatenate([c,np.ones((len(c),1))],1)[None].astype(np.float32),5) if q[0]>.12] if len(c)>400 else []
    if len(g_)>1:
        say('MORE THAN ONE COLOUR in that spot. For one material take one of these, or choose a smaller spot:')
        for a_,b_ in g_: say(f'  {T.cname(np.median(b_,0))} ({a_*100:.0f}%): {json.dumps(SG.three(b_))}')
        return
    c=c[np.argsort(c@np.array([.3,.59,.11]))];k=len(c);H=['#%02X%02X%02X'%tuple(int(round(float(z)*255)) for z in np.clip(np.median(c[int(k*p):max(int(k*p)+1,int(k*q))],0),0,1)) for p,q in((.4,.55),(.55,.7),(.7,.85))];say(f'colours there ({T.cname(np.median(c,0))}): {" ".join(H)}');say(f'  "my_name": {{"like": "felt", "colours": {json.dumps(H)}}}     (set "like" to the surface: felt, yarn, wool, oilcloth, rubber, leather, plastic, wooden, gold, iron, skin, thread)')
# ---------------------------------------------------------------- reading parts.json
PT.COMMON=PT.COMMON+('layer','hides','flipped');_chk=PT.chk
def chk(k,t,v):
    bad=lambda s:(_ for _ in()).throw(Bad(f'"{k}" must be {s}, but it is {v!r}'));isn=PT.isn;L=lambda n,q:isinstance(q,list) and len(q)==n and all(isn(z) for z in q)
    if t=='ranges': (isinstance(v,list) and all(L(2,q) and q[0]<q[1] for q in v)) or bad('a list of heights like [[0.9, 1.2]]')
    elif t=='boxes': (isinstance(v,list) and all(L(4,q) for q in v)) or bad('a list of boxes [[left, right, bottom, top]]')
    elif t=='radii': isn(v) or (isinstance(v,list) and v and all(isn(q) for q in v)) or bad('a number, or a list of numbers along the points')
    elif t=='size3': isn(v) or L(3,v) or bad('a number or [wide, deep, tall]')
    elif t=='rings': (isinstance(v,list) and all(L(5,q) for q in v)) or bad('a list of [height, left, right, front, back]')
    elif t=='p23': L(2,v) or L(3,v) or bad('[x, z] with "on", or [x, y, z]')
    elif t=='word': isinstance(v,str) or bad('the name of a picture')
    elif t=='names': isinstance(v,str) or (isinstance(v,list) and v and all(isinstance(q,str) for q in v)) or bad('the name of a part, or a list of names')
    elif t=='stripes':
        (isinstance(v,dict) and isinstance(v.get('colours'),list) and v['colours'] and isinstance(v.get('count'),int) and v['count']>0) or bad('{"colours": ["redwool", "yarn"], "count": 12}')
        for c in v['colours']: c in PT.PAL or bad('made of materials that exist. "'+str(c)+'" does not')
    else: _chk(k,t,v)
PT.EXTRA.update(ranges='list of heights `[[low, high], ...]`',boxes='list of `[left, right, bottom, top]`',radii='number, or a list of numbers along the points',size3='number or `[wide, deep, tall]`',rings='list of `[height, left, right, front, back]`',p23='`[x, z]` with `on`, or `[x, y, z]`',word='name of a picture',names='name of a part, or a list of names',stripes='`{"colours": ["my red", "my cream"], "count": 12}` (count: all stripes together)')
PT.chk=chk;_flip,_shift=PT.flip,PT.shift
for c in PT.CAT.values():
    if c['on']=='needed': c['req']['onto']='names'
    elif c['on']=='maybe': c['opt']['onto']=('names',None)
def flip(d,ax):
    k=('from','to','at','points','x','y') if 0 else ();e={q:d[q] for q in('at',) if q in d and PT.isn(d[q])};o={q:v for q,v in d.items() if q not in e};s=d.get('seen_from');side=s in('left','right','side') and d['type']!='shape'
    if ax=='x' and 'skip_front' in PT.CAT[d['type']]['opt'] and not d.get('rings'):
        r=dict(d,flipped=not d.get('flipped'))
        if r.get('move'): r['move']=[-r['move'][0],*r['move'][1:]]
        return r
    if side: r=dict(o,seen_from=dict(left='right',right='left',side='left')[s]) if ax=='x' else dict(o)
    else: r=_flip(o,ax)
    i='xy'.index(ax);g=lambda p,j=i:[-q if n==j else q for n,q in enumerate(p)]
    for q in('rim',):
        if r.get(q): r[q]=[g(p) for p in r[q]]
    for q in('bottom','move'):
        if r.get(q): r[q]=g(r[q])
    if i==0 and not side:
        if r.get('line'): r['line']=[g(p,0) for p in r['line']]
        if r.get('fall'): r['fall']=g(r['fall'],0)
        if r.get('fall_end'): r['fall_end']=g(r['fall_end'],0)
        if r.get('not_at'): r['not_at']=[[-b,-a,c,e_] for a,b,c,e_ in r['not_at']]
    r.update(e);return r
def shift(d,s):
    if PT.CAT[d['type']]['on'] is None: return _shift(d,s)
    d=json.loads(json.dumps(d));a=s[1] if d.get('seen_from') in('left','right','side') else s[0]
    for k in('at','points','line'):
        v=d.get(k)
        if v is None: continue
        if PT.isn(v): d[k]=v+s[2]
        elif PT.isn(v[0]): d[k]=[v[0]+a,v[1]+s[2]] if len(v)==2 else [v[0]+s[0],v[1]+s[1],v[2]+s[2]]
        elif len(v[0])==2: d[k]=[[p[0]+a,p[1]+s[2]] for p in v]
        else: d[k]=[[p[0]+s[0],p[1]+s[1],p[2]+s[2]] for p in v]
    if d.get('around') is not None: d['around']+=s[2]
    return d
PT.flip,PT.shift=flip,shift
LAY=dict(boot='clothes',yarn='hair',lock='hair',beard='hair',eye='head',mouth='head',limb='body',hand='body',garment='clothes',bag='clothes',band='clothes',button='clothes');LAYERS=('head','body','hair','clothes','held')
def read(n):
    p=folder(n)+'/parts.json'
    try: return json.load(open(p))
    except json.JSONDecodeError as e: L=open(p).read().split('\n');raise Stop(f'parts.json is not valid. Line {e.lineno}: {e.msg}\n   {L[e.lineno-1].strip()[:140] if e.lineno<=len(L) else ""}')
def pictures(n):
    I=info(n);SF.PIC.clear();SF.FIT.clear();SF.FIT.update({k:dict(v,z=sum(I['sets'][k]['front'][2:])/2) for k,v in I.get('fit',{}).items()})
    for s,q in I['sets'].items():
        SF.PIC[s]={}
        for v,b in q.items():
            if v in('front','side','back'): SF.PIC[s][v]=dict(M=T.load(f'{folder(n)}/{s}/{v}.png')[...,3]>.5,a0=b[0],a1=b[1],b0=b[2],b1=b[3])
def assemble(js):
    js=json.loads(json.dumps(js));names={}
    for p in js.get('parts',[]) if isinstance(js.get('parts'),list) else []:
        if not isinstance(p,dict): continue
        if 'on' in p: o=p.pop('on');p['onto']=o if isinstance(o,list) else [o]
        if p.get('name'): names[p['name']]=p
    L,err=PT.expand(js);err=[e.replace('"onto"','"on"') for e in err]
    if not PT.MATS: PT.materials()
    SF.FUZZY=float(js.get('fuzz',1)) if PT.isn(js.get('fuzz',1)) else 1.
    PT.kit.rng=np.random.default_rng(7);done={}
    def lay(p,k=0):
        if p.get('type') in('seam','patch') and len(p.get('onto') or [])>1 and not p.get('layer'): return 'clothes' if any(lay(names[o],k+1)=='clothes' for o in p['onto'] if o in names and k<6) else 'body'
        if p.get('layer') in LAYERS: return p['layer']
        if p.get('type') in LAY and p['type'] not in('band','button'): return LAY[p['type']]
        for o in p.get('onto') or []:
            if o in names and k<6 and p['type'] in('patch','seam','button','blob'): return lay(names[o],k+1)
        return LAY.get(p.get('type'),'body')
    for p in names.values():
        if p.get('layer') and p['layer'] not in LAYERS: err.append(f"part '{p['name']}': \"layer\" must be one of {', '.join(LAYERS)}")
    for ph in range(6):
        for ii,d in enumerate(L):
            c=PT.CAT[d['type']]
            if c['phase']!=ph: continue
            P=PT.Part(d['name']);P.kind=d['type'];P.layer=lay(names[d['name']]);P.onto=d.get('onto') or [];P.hides=names[d['name']].get('hides') or []
            try:
                if c['on'] is None: c['fn'](P,d)
                else:
                    on=[]
                    for o in d.get('onto') or []:
                        if o not in names: raise Bad(f'"on" says "{o}", but no part has that name')
                        if o not in done: raise Bad(f'"{o}" was not built, so nothing can be put on it. It must also come before this part in the list')
                        q=done[o];same=[i for i,e in enumerate(L) if e['name']==d['name']];on+=[q[same.index(ii)]] if len(q)>1 and len(q)==len(same) else q
                    c['fn'](P,d,on)
                done.setdefault(d['name'],[]).append(P)
            except Bad as e: err.append(f"part '{d['name']}' ({d['type']}): {e}")
            except Exception as e:
                if os.environ.get('DEBUG'): import traceback;traceback.print_exc()
                err.append(f"part '{d['name']}' ({d['type']}): could not be built ({type(e).__name__}: {e}). Check its numbers")
    hold(done)
    bad_={e.split("'")[1] for e in err if '\'' in e};err=[e for e in err if not (' was not built, so nothing' in e and e.split('"')[1] in bad_)]+([f'(more parts wait for these: they are on '+', '.join(sorted({e.split('"')[1] for e in err if ' was not built, so nothing' in e}))+')'] if any(' was not built, so nothing' in e for e in err) else [])
    A_=[(n,P,np.concatenate([b[0] for b in P.B])) for n,L_ in done.items() for P in L_ if P.B];HT=max([a[2][:,2].max() for a in A_] or [1])
    for n,P,V in A_: # nothing may hang in the air
        if P.layer=='held': continue
        q=V[np.linspace(0,len(V)-1,min(len(V),260)).astype(int)];d=9.
        for m_,Q,W in A_:
            if Q is P or (m_==n and P.kind!='limb') or d<.012*HT: continue
            if (W.min(0)-.03*HT>V.max(0)).any() or (W.max(0)+.03*HT<V.min(0)).any(): continue
            for b in Q.B:
                T_=BVHTree.FromPolygons(b[0].tolist(),b[1])
                for v in q[::4]:
                    h=T_.find_nearest(Vector(v.tolist()),.03*HT)
                    if h[0] is not None: d=min(d,h[3])
        if d>=.03*HT and len(A_)>1: err.append(f"part '{n}' hangs in the air: it touches nothing. Move it, or take it out")
    return done,list(dict.fromkeys(err))
def hold(D):
    """a thing that hangs from a hand (a lantern, a bucket): its highest point goes into the palm, unless the hand already touches it"""
    for g in(-1,1):
        H=[P for L in D.values() for P in L if P.layer=='held' and P.B and np.concatenate([b[0] for b in P.B])[:,0].mean()*g>0]+[P for L in D.values() for P in L if P.layer=='held' and not P.B and P.M and np.concatenate([v for m in P.M.values() for v in m.V])[:,0].mean()*g>0];h=[P for L in D.values() for P in L if P.kind=='hand' and P.mid[0]*g>0]
        if not H or not h: continue
        V=np.concatenate([v for P in H for m in P.M.values() for v in m.V]);lo,hi=V.min(0),V.max(0);c=h[0].mid
        if ((c>lo-.06)&(c<hi+.06)).all(): continue
        d=np.array([c[0]-(lo[0]+hi[0])/2,c[1]-(lo[1]+hi[1])/2,c[2]-h[0].pr*.9-hi[2]])
        for P in H:
            P.B=[(b[0]+d,b[1]) for b in P.B]
            for m in P.M.values(): m.V=[np.asarray(v)+d for v in m.V]
# ---------------------------------------------------------------- posing
def arms(js):
    a=js.get('arm')
    if a: return np.array(a['shoulder'],float),np.array(a['hand'],float)
    for p in js.get('parts',[]):
        if p.get('type')=='limb' and 'arm' in str(p.get('name','')).lower() and p.get('points'): return np.array(p['points'][0],float),np.array(p['points'][-1],float)
    return None
def bend(V,S,W,down,fwd,elbow,r):
    """turns everything along one arm. V points, S shoulder, W wrist (right side, x positive)"""
    ax=W-S;L=np.linalg.norm(ax);ax/=L;q=V-S;s=q@ax;dist=np.linalg.norm(q-s[:,None]*ax,axis=1);near=np.clip((3.2*r-dist)/(1.2*r),0,1);w=np.clip((s+r*.9)/(r*2.),0,1);w=w*w*(3-2*w)*near;far=s>r*1.6;w=np.where(far&(dist<4*r),1.,w)
    def rot(X,o,a,b,k):
        A_=a*k;Y=X-o;c,s_=np.cos(A_),np.sin(A_);Y=np.stack([Y[:,0]*c+Y[:,2]*s_,Y[:,1],-Y[:,0]*s_+Y[:,2]*c],1);B_=b*k;c,s_=np.cos(B_),np.sin(B_);Y=np.stack([Y[:,0],Y[:,1]*c+Y[:,2]*s_,-Y[:,1]*s_+Y[:,2]*c],1);return Y+o
    X=V
    if elbow: e=S+ax*L*.55;k=np.clip((s-L*.55+r)/(2*r),0,1)*near;a=elbow*k;Y=X-e;c,s_=np.cos(a),np.sin(a);X=np.stack([Y[:,0]*c-0*Y[:,1],Y[:,1]*1-Y[:,0]*s_,Y[:,2]],1)+e
    return rot(X,S,down,fwd,w)
def pose(D,js,down,fwd=0.,elbow=(0,0)):
    """D with the arms turned down by so many degrees; one number, or [left, right] as seen from the front"""
    a=arms(js)
    if a is None: return D
    import copy;S,W=a;S,W=S*[np.sign(S[0]) or 1,1,1],W*[np.sign(W[0]) or 1,1,1];dn=down if isinstance(down,(list,tuple)) else (down,down);r=.075
    for p in D.get(next((k for k in D if 'arm' in k.lower()),''),[]): r=float(np.ptp(np.concatenate([b[0] for b in p.B])[:,1])/2)
    O={}
    def isarm(n,k=0):
        P=D[n][0]
        if P.kind in('limb','hand'):
            V=np.concatenate([b[0] for b in P.B]);q=V*[np.sign(V[:,0].mean()) or 1,1,1]-S;x=(W-S)/np.linalg.norm(W-S);s_=q@x;return np.median(np.linalg.norm(q-s_[:,None]*x,axis=1))<3*r and s_.max()>.2*np.linalg.norm(W-S)
        if P.kind in('blob','soft','sphere','block','turned') and P.B and not P.onto:
            V=np.concatenate([b[0] for b in P.B]);q=(V.min(0)+V.max(0))/2;q=q*[np.sign(q[0]) or 1,1,1]-S;x=(W-S)/np.linalg.norm(W-S);return q@x>.6*np.linalg.norm(W-S) and np.linalg.norm(q-(q@x)*x)<3*r
        return P.kind in('blob','seam','patch','button','band','lock') and k<5 and any(o in D and isarm(o,k+1) for o in P.onto)
    def go(V):
        V=np.asarray(V,float).copy()
        for i,g in((0,-1),(1,1)):
            k=V[:,0]*g>max(0.,S[0]-3*r)
            if k.any(): q=V[k]*[g,1,1];q=bend(q,S,W,math.radians(dn[i]),math.radians(fwd),math.radians(elbow[i]),r);V[k]=q*[g,1,1]
        return V
    AR={n for n in D if D[n] and isarm(n)}
    for n,L in D.items():
        O[n]=[]
        for P in L:
            Q=copy.copy(P)
            if n in AR:
                Q.M={}
                for k,m in P.M.items(): m2=copy.copy(m);m2.V=[go(v) for v in m.V];Q.M[k]=m2
                Q.B=[(go(b[0]),b[1]) for b in P.B]
            if P.layer=='held':
                V=np.concatenate([np.concatenate(m.V) for m in P.M.values()]);g=np.sign(V[:,0].mean()) or 1;h=next((np.array(q.mid,float) for L_ in D.values() for q in L_ if q.kind=='hand' and q.mid[0]*g>0),(W+(W-S)*.12)*[g,1,1]);dv=go(h[None])[0]-h;Q.M={}
                for k,m in P.M.items(): m2=copy.copy(m);m2.V=[v+dv for v in m.V];Q.M[k]=m2
                Q.B=[(b[0]+dv,b[1]) for b in P.B]
            O[n].append(Q)
    return O
def autopose(D,js):
    """how far the arms hang in the dressed picture"""
    a=arms(js);q=SF.PIC.get('dressed',{}).get('front')
    if a is None or q is None: return 0
    M=q['M'];h,w=M.shape;best=(-9,0);nm=[k for k in D if any(p.kind in('limb','hand') for p in D[k]) and ('arm' in k.lower() or 'hand' in k.lower())];E={k:D[k] for k in nm};xs=np.where(M.any(0))[0]
    for d in range(0,86,5):
        X=pose(E,js,d);V=np.concatenate([np.concatenate(m.V) for L in X.values() for P in L for m in P.M.values()]);i=((V[:,0]-q['a0'])/(q['a1']-q['a0'])*w).astype(int);j=((q['b1']-V[:,2])/(q['b1']-q['b0'])*h).astype(int);ok=(i>=0)&(i<w)&(j>=0)&(j<h);f=np.zeros(len(V));f[ok]=M[j[ok],i[ok]];z=f.mean()-1.2*abs(V[:,0].max()-max(q['a0'],q['a1']))
        if z>best[0]: best=(z,d)
    return best[1]
def shorten(D):
    """a leg ends inside its boot"""
    import copy;B=[(o,P) for L in D.values() for P in L if P.layer=='clothes' and P.kind in('soft','boot') for o in P.onto if o in D and D[o][0].kind=='limb']
    for o,P in B:
        PV=np.concatenate([b[0] for b in P.B]);z=PV[:,2];up=z.max()-.06;L=[];dv=getattr(P,'leg',None)
        for Q in D[o]:
            QV=np.concatenate([b[0] for b in Q.B]);V=QV[:,2]
            if V.max()<up or QV[:,0].mean()*PV[:,0].mean()<0: L.append(Q);continue
            Q=copy.copy(Q);Q.M={k:copy.copy(m) for k,m in Q.M.items()}
            for m in Q.M.values(): m.V=[np.c_[v[:,:2]+(dv if dv is not None else 0),np.maximum(v[:,2],up)] for v in m.V]
            L.append(Q)
        D[o]=L
    return D
def tuck(D):
    """hair under a hat stays under it"""
    import copy;H=[P for L in D.values() for P in L if P.layer=='clothes' and P.kind in('soft','boot')]
    if not H: return D
    def own(P):
        if P.layer!='hair': return P
        Q=copy.copy(P);Q.M={k:copy.copy(m) for k,m in P.M.items()}
        for m in Q.M.values(): m.V=[np.array(v) for v in m.V]
        return Q
    D={n:[own(P) for P in L] for n,L in D.items()}
    for h in H:
        V=np.concatenate([b[0] for b in h.B]);t=BVHTree.FromPolygons(h.B[0][0].tolist(),h.B[0][1]);c=V.mean(0);lo,hi=V.min(0),V.max(0)
        for L in D.values():
            for P in L:
                if P.layer!='hair': continue
                for m in P.M.values():
                    for v in m.V:
                        hit=0;k=np.where(((v>lo-.10)&(v<hi+.10)).all(1))[0]
                        for i in k:
                            q=t.find_nearest(Vector(v[i]))
                            if q[0] is None: continue
                            p,n=np.array(q[0][:]),np.array(q[1][:]);n=n if n@(p-c)>0 else -n;s=(v[i]-p)@n
                            if s>-.012 and q[3]<.10 and abs(n[2])<.93 and p[2]>lo[2]+.01*0: v[i]=p-n*.02;hit+=1;last=p-n*.04
                        if hit>.3*len(v): v[:]=last # mostly under the hat: all of it goes there
    return D
def select(D,s): return {n:[P for P in L if P.layer in dict(body=('head','body'),head=('head','hair'),dressed=LAYERS)[s]] for n,L in D.items() if any(P.layer in dict(body=('head','body'),head=('head','hair'),dressed=LAYERS)[s] for P in L)}
def staged(n,js,D):
    """what each picture set should be compared with"""
    I=info(n);o={}
    for s in SETS:
        if s not in I['sets']: continue
        if s=='dressed' and not any(P.layer=='clothes' for L in D.values() for P in L): continue
        if s=='head' and not any(P.layer=='hair' for L in D.values() for P in L): continue
        X=select(D,s)
        if s=='dressed': X={k:[P for P in L if P.layer!='held'] for k,L in X.items()};X={k:L for k,L in X.items() if L} # the dressed picture shows empty hands
        if s=='dressed': a=js.get('arms_down');a=autopose(D,js) if a is None else a;X=tuck(shorten(pose(X,js,a)));o['down']=a
        if s=='dressed': hd={h for L in X.values() for P in L for h in P.hides};X={k:L for k,L in X.items() if k not in hd}
        if X: o[s]=X
    return o
# ---------------------------------------------------------------- build
ASK=['head','trunk','arms','hands and fingers','legs','feet','nose','eyes','eyelids','mouth','ears, horns or tail','eyebrows','hair on the head','beard','moustache','hat','coat, shirt or dress','sleeves','hood or collar','buttons','pockets','scarf, belt or straps','shoes or boots','soles of the shoes','stitches (seams)','things it holds']
START='{\n "materials": {},\n "seen": [\n'+',\n'.join('  {"thing": "%s", "count": "?", "parts": []}'%q for q in ASK)+'\n ],\n "parts": [\n  {"name": "head", "type": "soft", "layer": "head", "z": [1.3, 2.0], "material": "felt"}\n ]\n}\n'
T.ASK=ASK
WORD=dict(body='BARE BODY',head='HEAD WITH HAIR',dressed='DRESSED')
def headbox(n):
    """the head picture is often placed a little too small or too big. Finds its eyes, nose and mouth again in the dressed picture, and puts it at that size and place, for the judging only"""
    I=info(n);q=I['sets'];f=f'{folder(n)}/headbox.json'
    if not('head' in q and 'dressed' in q): return None
    key=[q['head'],q['dressed']]
    if os.path.exists(f) and (o:=json.load(open(f)))['of']==key: return o['box']
    a,d=T.load(f'{folder(n)}/head/front.png'),T.load(f'{folder(n)}/dressed/front.png');H,W=a.shape[:2];h=q['head']['front'];e=q['dressed']['front'];k0=(h[3]-h[2])/H;k1=(e[3]-e[2])/d.shape[0];best=(-1,)
    for b in((.32,.62,.25,.75),(.36,.70,.22,.78),(.30,.55,.28,.72)):
        b=(int(H*b[0]),int(H*b[1]),int(W*b[2]),int(W*b[3]));r=AL.find(a,b,d,[k0/k1*t for t in np.linspace(.75,1.4,27)],small=420)
        if r[0]>best[0]: best=(*r,b)
    o=q['head']
    if best[0]>.45:
        k=best[1]*k1/k0;c=e[0]+(best[3]+(best[4][3]-best[4][2])*best[1]/2)*k1;z=e[3]-(best[2]+(best[4][1]-best[4][0])*best[1]/2)*k1;c0=h[0]+(best[4][2]+best[4][3])/2*k0;z0=h[3]-(best[4][0]+best[4][1])/2*k0;o={}
        for v,g in q['head'].items():
            if v=='side': u=(g[0]+g[1])/2;w=(g[1]-g[0])/2*k;m=T.load(f'{folder(n)}/dressed/side.png')[...,3]>.5;s=q['dressed']['side'];row=m[:int(len(m)*.3)].any(0);xs=np.where(row)[0];u=s[0]+(xs.min())/m.shape[1]*(s[1]-s[0])+w;o[v]=[u-w,u+w,z+(g[2]-z0)*k,z+(g[3]-z0)*k] # the tip of the nose is the same in both
            else: o[v]=[c+(x-c0)*k for x in g[:2]]+[z+(x-z0)*k for x in g[2:]]
        o={v:[round(float(x),4) for x in g] for v,g in o.items()}
    json.dump(dict(of=key,box=o,fit=round(best[0],2),size=round(best[1]*k1/k0,3)),open(f,'w'));return o
def necks(I):
    """the height of the neck in the bare picture"""
    m=T.load(f'{folder(I["name"])}/front.png')[...,3]>.5;h=len(m);w=m.sum(1).astype(float);lo,hi=int(h*.2),int(h*.6);r=lo+int(np.argmin(T.blur(w[lo:hi,None],3)[:,0]));q=I['box']['front'];return q[3]-r/h*(q[3]-q[2])
def agreed(n,R):
    """where the head picture and the dressed picture have another outline (wider hair, for example) the dressed one wins, so the head picture is not asked there"""
    q=info(n)['sets']['dressed']
    for v,r in R.items():
        if v not in q: continue
        m=T.load(f'{folder(n)}/dressed/{v}.png')[...,3]>.5;h,w=m.shape;a0,a1,b0,b1=q[v];x=np.round((r['xs']-a0)/(a1-a0)*(w-1)).astype(int);y=np.round((b1-r['zs'])/(b1-b0)*(h-1)).astype(int);X,Y=np.meshgrid(x,y);ok=(X>=0)&(X<w)&(Y>=0)&(Y<h);d=np.zeros(X.shape,bool);d[ok]=m[Y[ok],X[ok]];no=d!=r['mask'];r['own'][no]=-1;r['mask'][no]=False;r['img'][no]=1;r['pic'][no]=1
def soften(R):
    """colours are compared over patches about as big as a stripe, not point by point"""
    o={}
    for v,r in R.items():
        r=dict(r);s=max(2.,.07/r['step'])
        for k,m in(('pic',r['mask']),('img',r['own']>=0)): a=m[...,None].astype(np.float32);b=T.blur(a,s);r[k]=np.where(a>0,T.blur(r[k].astype(np.float32)*a,s)/np.maximum(b,.02),1.)
        o[v]=r
    return o
def measure(n,js,fine=170):
    pictures(n);D,err=assemble(js)
    if not D: raise Stop('Nothing could be built:\n   '+'\n   '.join(err[:12]))
    G=staged(n,js,D);S={};todo=[];R_={}
    for s in SETS:
        if s not in G: continue
        I=sub(n,s)
        if s=='head' and (hb:=headbox(n)): I['box']=hb
        R,names,bb=T.look(I,G[s],None,fine)
        if s=='body' and 'head' in G and 'dressed' in G: # the bare head is drawn at another size and without a lean: the head and the dressed picture judge it
            zn=necks(I)
            for r in R.values(): up=r['zs']>zn;r['own'][up]=-1;r['mask'][up]=False;r['img'][up]=1;r['pic'][up]=1
        if s=='head' and 'dressed' in G: agreed(n,R)
        q,td=T.judge(I,soften(R),names,bb);T.picture(I,R,f'{n}/{s}');R_[s]=R
        for v,k in q.items(): S[f'{s}-{v}']=k
        todo+=[(i,f'[{WORD[s]}] '+t.replace('RIGHT SIDE','SIDE').replace('y ','y ')) for i,t in enumerate(td) if not t.startswith('SIZE')]
    return D,G,err,S,[t for _,t in sorted(todo,key=lambda q:q[0])]
def buildc(a):
    if len(a)!=1: raise Stop('Use it like this: ./kit build wick')
    n=a[0];js=read(n);os.makedirs(folder(n)+'/history',exist_ok=True);t=time.time();D,G,err,S,todo=measure(n,js);ls=[q for q in T.seen(js,D,S)];all_=[f'{s}-{v}' for s in SETS if s in info(n)['sets'] and (s!='head' or 'hair' in info(n)['sets']) for v in sub(n,s)['views']];sh=float(np.mean([S[k][0] if k in S else 0 for k in dict.fromkeys([*all_,*S])]));cs=float(np.mean([S[k][1] if k in S else 0 for k in dict.fromkeys([*all_,*S])]));sc=round(100*(.6*sh+.4*cs)-2*len(err)-.5*len(ls),1);h=sorted(glob.glob(folder(n)+'/history/*.json'));k=len(h)+1;hs=[float(os.path.basename(q).split('_')[1][:-5]) for q in h];best=RV.bestscore(K,n) or (max(hs) if hs else None);shutil.copy(folder(n)+'/parts.json',f'{folder(n)}/history/{k:03d}_{sc}.json');RV.after_build(K,n)
    say(f'BUILD {k} of {n}: score {sc} out of 100'+('' if best is None else f' (best so far {best})'));[say(f'  {WORD[s].lower()}: '+', '.join(f'{v.split("-")[1]} outline {S[v][0]*100:.0f}% colour {S[v][1]*100:.0f}%' for v in S if v.startswith(s))) for s in SETS if any(v.startswith(s) for v in S)]
    if 'down' in G: say(f'  arms are turned down {G["down"]} degrees for the dressed picture (set "arms_down" yourself if that is wrong)')
    if err: say(f'BROKEN PARTS ({len(err)}). Fix these first:');[say('  -',q) for q in err[:12]]
    if ls: say('YOUR LIST:');[say('  -',q) for q in ls[:10]]
    if todo: say('BIGGEST DIFFERENCES, worst first:');[say(f'  {i+1}.',q) for i,q in enumerate(todo[:9])]
    shots(n,js,D,0,f'{folder(n)}/now.jpg');say(f'LOOK at work/{n}/now.jpg (top row: the picture. Bottom row: yours)');json.dump(dict(score=sc,build=k,passed=not err and not ls and sh>.88,seen=todo),open(folder(n)+'/last.json','w'))
# ---------------------------------------------------------------- pictures of the model
def objects(D,to=None):
    import kit;G={}
    for L in D.values():
        for P in L:
            for k,m in P.M.items():
                g=G.setdefault(k,kit.Mesh(k,PT.MATS[k],k in PT.SMOOTH))
                for v,c in zip(m.V,m.C): g.V.append(v);g.C.append(c)
                g.F+=[tuple(int(i)+g.k for i in f) for f in m.F];g.k+=m.k
    o=[]
    import bmesh
    for m in G.values():
        q=m.make()
        if q is None: continue
        b=bmesh.new();b.from_mesh(q.data);bmesh.ops.recalc_face_normals(b,faces=b.faces);b.to_mesh(q.data);b.free();q.data.shade_smooth() if m.n in PT.SMOOTH else None;o.append(q)
        if m.n in SF.FUZZ and SF.FUZZY>0: h=SF.fuzz(q.data,m.n,SF.FUZZY);o+=[h] if h else []
    return o
def studio(spp=24):
    S=bpy.context.scene;S.render.engine='CYCLES';p=bpy.context.preferences.addons['cycles'].preferences
    try: p.compute_device_type='METAL';p.get_devices();[setattr(d,'use',d.type!='CPU') for d in p.devices];S.cycles.device='GPU'
    except Exception: pass
    S.cycles.samples=spp;S.cycles.use_denoising=True;S.view_settings.view_transform='Standard';S.view_settings.look='None';w=bpy.data.worlds.new('w');S.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.92,.92,.96,1);w.node_tree.nodes['Background'].inputs[1].default_value=.62
    for l,e,s in(((-2.6,-4.,4.4),215,2.2),((3.6,-2.6,2.4),90,2.6),((0,4.4,3.6),130,2.4)): q=bpy.data.lights.new('l','AREA');q.energy=e;q.size=s;o=bpy.data.objects.new('l',q);o.location=l;o.rotation_euler=(Vector((0,0,1))-Vector(l)).to_track_quat('-Z','Y').to_euler();o['studio']=1;S.collection.objects.link(o);o.parent=rig()
def rig():
    o=bpy.data.objects.get('rig')
    if o is None: o=bpy.data.objects.new('rig',None);bpy.context.scene.collection.objects.link(o)
    return o
def photo(out,az,c,size,px,el=0.,asp=1.):
    """one picture without perspective, from az degrees (0 front, 90 the figure's own left)"""
    S=bpy.context.scene;cm=bpy.data.cameras.get('c') or bpy.data.cameras.new('c');cm.type='ORTHO';cm.ortho_scale=max(size,size*asp);o=bpy.data.objects.get('c')
    if o is None: o=bpy.data.objects.new('c',cm);S.collection.objects.link(o)
    a,e=math.radians(az),math.radians(el);d=Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)));o.location=Vector(c)+d*12;o.rotation_euler=d.to_track_quat('Z','Y').to_euler();S.camera=o;rig().rotation_euler=(0,0,a);S.render.resolution_x=int(px*asp);S.render.resolution_y=px;S.render.film_transparent=False;S.render.image_settings.file_format='PNG';S.render.filepath=out;bpy.ops.render.render(write_still=True)
AZ=dict(front=0,side=90,back=180)
def clear():
    for o in list(bpy.data.objects):
        if o.type=='MESH': bpy.data.objects.remove(o)
def shots(n,js,D,_,out_,px=430,sets=None,spp=16):
    if not bpy.data.objects.get('rig'): studio(spp)
    G=staged(n,js,D);rows=[];tag=os.path.basename(out_)[:-4]
    for s in sets or ['dressed' if 'dressed' in G else 'head' if 'head' in G else 'body']:
        if s not in G: continue
        clear();objects(G[s]);I=sub(n,s);tp=[];bt=[]
        for v in('front','side','back'):
            if v not in I['views']: continue
            (a0,a1),(b0,b1)=T.ext(I,v);H=(b1-b0)*1.08;W=abs(a1-a0)*1.08;asp=W/H;cx,cz=(a0+a1)/2,(b0+b1)/2;c=(cx,0,cz) if v!='side' else (0,cx,cz);p=f'{folder(n)}/{s}/{tag}-render-{v}.png';photo(p,AZ[v],c,H,px,0,asp);t=f'{folder(n)}/{s}/{tag}-ref-{v}.png';subprocess.run(['magick',f'{folder(n)}/{s}/{v}.png','-background','#dcdce0','-flatten','-resize',f'x{int(px/1.08)}','-gravity','center','-extent',f'{int(px*asp)}x{px}',t],check=True);tp.append(t);bt.append(p)
        r=f'{folder(n)}/{s}/{tag}-both.png';subprocess.run(['magick','(',*tp,'+append',')','(',*bt,'+append',')','-append',r],check=True);rows.append(r)
    subprocess.run(['magick',*rows,'+append','-quality','90',out_],check=True)
def shotsc(a): n=a[0];js=read(n);pictures(n);D,e=assemble(js);[say('  -',q) for q in e];o=f'look-{a[1].replace(",","-")}.jpg' if len(a)>1 else 'now.jpg';shots(n,js,D,0,f'{folder(n)}/{o}',int(a[2]) if len(a)>2 else 430,a[1].split(',') if len(a)>1 else None);say(f'look at work/{n}/{o}')
POSES=dict(normal=(58,0,(0,0)),t=(0,0,(0,0)),a=(40,0,(0,0)))
def whole(n):
    js=read(n);pictures(n);D,err=assemble(js)
    if err: raise Stop('Some parts are broken. Run ./kit build first:\n   '+'\n   '.join(err[:8]))
    hd={h for L in D.values() for P in L for h in P.hides};return js,{k:L for k,L in D.items() if k not in hd}
def posesc(a):
    """one picture with the three poses"""
    n=a[0];js,D=whole(n);studio(24);o=[];V=np.concatenate([b[0] for L in D.values() for P in L for b in P.B]);zc=(V[:,2].min()+V[:,2].max())/2;H=np.ptp(V[:,2])*1.1
    for k,az in(('normal',-28),('t',0),('a',0),('a',150)):
        clear();objects(tuck(shorten(pose(D,js,*POSES[k]))));p=f'{folder(n)}/pose-{k}{az}.png';asp=1.08 if k=='t' else .78;photo(p,az,(0,0,zc),H,900,6,asp);o.append(p)
    subprocess.run(['magick',*o,'+append','-quality','90',f'{folder(n)}/poses.jpg'],check=True);say(f'look at work/{n}/poses.jpg')
def showc(a):
    """files for the page where the figure can be turned with the mouse"""
    n=a[0];js,D=whole(n);out=f'{EASY}/viewer/data/{n}';os.makedirs(out,exist_ok=True);S=bpy.context.scene;S.render.engine='CYCLES';p=bpy.context.preferences.addons['cycles'].preferences;p.compute_device_type='METAL';p.get_devices();[setattr(d,'use',d.type!='CPU') for d in p.devices];S.cycles.device='GPU';S.cycles.samples=32;w=bpy.data.worlds.new('w');S.world=w;w.light_settings.distance=.28;info={}
    for k in a[1:] or POSES:
        clear();info[k]={}
        O=objects(tuck(shorten(pose(D,js,*POSES[k]))))
        for o in O:
            me=o.data;ao=me.color_attributes.new('AO','BYTE_COLOR','POINT');me.color_attributes.active_color=ao
        bpy.ops.object.select_all(action='DESELECT');[o.select_set(True) for o in O];bpy.context.view_layer.objects.active=O[0];bpy.ops.object.bake(type='AO',target='VERTEX_COLORS')
        for o in O:
            me=o.data;N=len(me.vertices);g=lambda q,t,m,A: (q.foreach_get(t,A),A.reshape(N,m))[1];P=g(me.vertices,'co',3,np.empty(N*3,np.float32));nn=g(me.vertex_normals,'vector',3,np.empty(N*3,np.float32));c=me.color_attributes['Col'];C=g(c.data,'color',4,np.empty(N*4,np.float32)) if c.domain=='POINT' else None
            if C is None: L=np.empty(len(me.loops),np.int32);me.loops.foreach_get('vertex_index',L);q=np.empty(len(L)*4,np.float32);c.data.foreach_get('color',q);C=np.zeros((N,4),np.float32);C[L]=q.reshape(-1,4)
            Q=g(me.color_attributes['AO'].data,'color',4,np.empty(N*4,np.float32))[:,:1];me.calc_loop_triangles();T3=np.empty(len(me.loop_triangles)*3,np.int32);me.loop_triangles.foreach_get('vertices',T3);b=np.zeros(N,dtype=[('p','<f4',3),('n','i1',4),('c','u1',4)]);b['p']=P;b['n'][:,:3]=np.round(nn*127);sr=np.where(C[:,:3]<=.0031308,C[:,:3]*12.92,1.055*np.clip(C[:,:3],0,None)**(1/2.4)-.055);b['c'][:,:3]=np.clip(sr*255,0,255);b['c'][:,3]=np.clip(Q[:,0]**.8*255,0,255);m=me.materials[0].name;b.tofile(f'{out}/{k}-{m}.v');T3.astype('<u4').tofile(f'{out}/{k}-{m}.i');info[k][m]=N
    json.dump(dict(name=js.get('title') or n.capitalize(),poses=info),open(out+'/info.json','w'));say(f'{n} is in the viewer: '+', '.join(f'{k} {sum(v.values())//1000}k points' for k,v in info.items()));say('open http://localhost:8124/?'+n+'   (start it once with: python3 -m http.server 8124 --bind 127.0.0.1 --directory viewer)')
class K: pass
_A={}
_C={}
def _shoot(n,k,v,out):
    """each picture is made once and copied after that"""
    if (n,k,v) in _C: shutil.copy(_C[n,k,v],out);return
    _shoot1(n,k,v,out)
    if out.endswith('.png'): c=f'{folder(n)}/shot-{os.getpid()}-{len(_C)}.png';shutil.copy(out,c);_C[n,k,v]=c
import atexit;atexit.register(lambda:[os.path.exists(q) and os.remove(q) for q in _C.values()])
def _shoot1(n,k,v,out):
    s,w=split(v);I=sub(n,s)
    if k is None: subprocess.run(['magick',f'{folder(n)}/{s}/{w}.png','-background','#dcdce0','-flatten','-resize','x700',out],check=True);return
    f=dict(K.builds(n))[k];
    if f not in _A: js=json.load(open(f));pictures(n);_A[f]=staged(n,js,assemble(js)[0])
    if s not in _A[f]: raise Stop(f'build {k} has no {s} yet')
    if not bpy.data.objects.get('rig'): studio(20)
    clear();objects(_A[f][s]);(a0,a1),(b0,b1)=T.ext(I,w);cx,cz=(a0+a1)/2,(b0+b1)/2;photo(out,AZ[w],(cx,0,cz) if w!='side' else (0,cx,cz),b1-b0,700,0,abs(a1-a0)/(b1-b0))
def _views(n): return [f'{s}-{v}' for s in SETS if s in info(n)['sets'] for v in('front','side','back')]
K.load=T.load;K.say,K.Stop,K.folder,K.FONT=say,Stop,folder,T.FONT;K.builds=lambda n:[(int(os.path.basename(q).split('_')[0]),q) for q in sorted(glob.glob(folder(n)+'/history/*.json'))];K.shoot=_shoot;K.views=_views;K.source=lambda n:folder(n)+'/parts.json'
_s=importlib.util.spec_from_file_location('pages',HERE+'/pages.py');PG=importlib.util.module_from_spec(_s);sys.modules['pages']=PG;_s.loader.exec_module(PG);sys.modules.pop('judges',None);PG.K,PG.T=K,T
def _broken(n,k): pictures(n);js=json.load(open(dict(K.builds(n))[k]));return list(assemble(js)[1])
K.broken=_broken
import review as RV
def undo(a):
    n=a[0];h=glob.glob(folder(n)+'/history/*.json')
    if not h: raise Stop('Nothing to go back to yet')
    b=max(h,key=lambda q:(float(os.path.basename(q).split('_')[1][:-5]),q));b=RV.best(K,n,b);shutil.copy(b,folder(n)+'/parts.json');say(f'parts.json is back to build {int(os.path.basename(b)[:3])}, score {os.path.basename(b).split("_")[1][:-5]}')
def partc(a):
    say_=lambda t:[say(q) for q in t.split('\n')]
    if not a: say_(PT.doc().split('## Parts fixed')[0]);return
    import difflib
    for k in a: say_(PT.doc1(k).replace('onto names','on (name of the part it is fixed to, or a list of names)') if k in PT.CAT else f'There is no part "{k}". Closest: '+', '.join(difflib.get_close_matches(k,PT.CAT,3,.3)))
def finalc(a):
    """the last step: the best build, the pose picture and the page to turn it"""
    n=a[0];h=K.builds(n)
    if not h: raise Stop('Build it first')
    s=RV.get(K,n);b=dict(h).get(s.get('best'))
    if '--anyway' not in a and b and open(b).read()!=open(folder(n)+'/parts.json').read() and json.load(open(b))!=read(n): raise Stop(f'parts.json is not your best round. Run ./kit undo {n}, then ./kit final {n} again. If you compared both with the picture and this one really looks better, ./kit final {n} --anyway')
    if '--anyway' not in a and not s['reviews']: raise Stop(f'Nobody has looked at it yet. First ./kit review {n}, then ./kit judge {n}')
    out=os.path.dirname(EASY)+f'/out/{n}';os.makedirs(out,exist_ok=True);posesc([n]);showc([n]);shutil.copy(f'{folder(n)}/poses.jpg',out);shutil.copy(folder(n)+'/parts.json',out);shutil.copy(folder(n)+'/now.jpg',out+'/beside-the-picture.jpg');say(f'DONE. Pictures are in ../out/{n}: poses.jpg and beside-the-picture.jpg')
def partsdoc(a):
    c=[k for k in PT.PAL if k in SF.PAL] if hasattr(SF,'PAL') else list(PT.PAL);say_=PT.doc().split('## Parts fixed')[0];open(EASY+'/PARTS.md','w').write(open(HERE+'/parts-head.md').read()+'\n'+say_);say('PARTS.md written')
CMD=dict(final=finalc,partsdoc=partsdoc,new=new,place=placec,zoom=zoom,colour=colour,part=partc,build=buildc,shots=shotsc,poses=posesc,show=showc,undo=undo);CMD.update({k:(lambda a,g=g:g(K,a)) for k,g in RV.CMDS.items()})
if __name__=='__main__':
    try:
        if not A or A[0] not in CMD: raise Stop('Commands: ./kit new | place | zoom | colour | part | build | shots | poses | show | undo | final | '+' | '.join(RV.CMDS)+'   (see INSTRUCTIONS.md)')
        if A[0] in('build','shots','poses','show','final','review','check','pick','judge','judged'): bpy.ops.wm.read_factory_settings(use_empty=True)
        if A[0] in('build','undo','shots','poses','show','final',*RV.CMDS) and len(A)<2: raise Stop(f'Say which figure: ./kit {A[0]} wick')
        CMD[A[0]](A[1:])
    except Stop as e: say('STOP:',e)
    except Exception:
        import traceback;traceback.print_exc();say('STOP: the tool itself failed. Do not edit the tool. Tell the user this message:',str(sys.exc_info()[1])[:200])
