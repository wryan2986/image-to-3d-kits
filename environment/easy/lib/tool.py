# the commands behind ./kit . Everything is printed for a reader who cannot see the code.
import sys,os,json,math,subprocess,shutil,glob,time
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE);EASY=os.path.dirname(HERE);ENV=os.path.dirname(EASY)
import bpy,numpy as np
import parts as PT
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A=sys.argv[sys.argv.index('--')+1:]
def say(*a): print('>>',*a,flush=True)
class Stop(Exception): pass
FONT=next((q for q in('/System/Library/Fonts/Menlo.ttc','C:/Windows/Fonts/consola.ttf','/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf') if os.path.exists(q)),'Courier')
AX=dict(front=('x','z'),side=('y','z'),back=('x','z'),top=('x','y'),left=('y','z'));VIEWS=['front','side','back','top']
def load(p):
    i=bpy.data.images.load(os.path.abspath(p),check_existing=False);w,h=i.size
    if not w: raise Stop(f'{p} is not a picture I can open')
    a=np.empty(w*h*4,np.float32);i.pixels.foreach_get(a);bpy.data.images.remove(i);return a.reshape(h,w,4)[::-1].copy()
def save(a,p):
    h,w=a.shape[:2];b=np.ones((h,w,4),np.float32);b[...,:a.shape[2]]=np.clip(a,0,1);i=bpy.data.images.new('o',w,h,alpha=True);i.pixels.foreach_set(b[::-1].ravel());i.filepath_raw=os.path.abspath(p);i.file_format='PNG';i.save();bpy.data.images.remove(i)
def sample(a,x,y):
    h,w=a.shape[:2];x=np.clip(x,0,w-1.001);y=np.clip(y,0,h-1.001);i,j=x.astype(int),y.astype(int);f,g=(x-i)[...,None],(y-j)[...,None];return a[j,i]*(1-f)*(1-g)+a[j,i+1]*f*(1-g)+a[j+1,i]*(1-f)*g+a[j+1,i+1]*f*g
def blur(a,s):
    if s<=0: return a
    r=int(3*s)+1;k=np.exp(-.5*(np.arange(-r,r+1)/s)**2);k/=k.sum();a=a.astype(np.float32)
    for ax in(0,1): b=np.pad(a,[(r,r) if q==ax else (0,0) for q in range(a.ndim)],'edge');a=sum(k[i]*np.take(b,np.arange(a.shape[ax])+i,ax) for i in range(2*r+1))
    return a
def label(M,least=1):
    """connected areas of a yes/no grid, biggest first"""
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
def figure(im):
    """which pixels belong to the object: not the plain background, including background seen through gaps"""
    if im[...,3].min()<.5: return im[...,3]>.5
    c=im[...,:3];e=np.concatenate([c[:6].reshape(-1,3),c[-6:].reshape(-1,3),c[:,:6].reshape(-1,3),c[:,-6:].reshape(-1,3)]);bg=np.median(e,0);tol=max(.045,float(np.quantile(np.abs(e-bg).max(1),.95))*1.6);tol=min(tol,.09)
    near=np.abs(blur(c,.7)-bg).max(2)<tol;h,w=near.shape;k=max(1,round(max(h,w)/800));S=near[::k,::k];big=np.zeros_like(S)
    for q in label(S,40):
        y,x=q[:,0],q[:,1];edge=y.min()==0 or x.min()==0 or y.max()==S.shape[0]-1 or x.max()==S.shape[1]-1
        if edge or len(q)>90: big[y,x]=True
    big=np.repeat(np.repeat(big,k,0),k,1)[:h,:w];big=np.pad(big,((0,h-big.shape[0]),(0,w-big.shape[1])),'edge');return ~(big&near)
def folder(n): return f'{EASY}/work/{n}'
def info(n):
    p=folder(n)+'/info.json'
    if not os.path.exists(p): raise Stop(f'There is no building called "{n}" yet. Start with: ./kit new {n} path/to/{n}-sheet.png\n   Buildings started so far: '+(', '.join(sorted(os.path.basename(os.path.dirname(q)) for q in glob.glob(EASY+"/work/*/info.json"))) or 'none'))
    return dict(json.load(open(p)),name=n)
def ext(I,v):
    """(low,high) of the across and up axes as drawn, left to right, bottom to top"""
    w,d,h=I['width']/2,I['depth']/2,I['height'];return dict(front=((-w,w),(0,h)),side=((-d,d),(0,h)),back=((w,-w),(0,h)),left=((d,-d),(0,h)),top=((-w,w),(-d,d)))[v]
def grid(I,n,v,a,b,step,name,big=1100):
    """a picture of part of a view with the building's own numbers along the edges"""
    im=load(f'{folder(n)}/{v}.png');h,w=im.shape[:2];(a0,a1),(b0,b1)=ext(I,v);s=big/max(abs(a[1]-a[0]),b[1]-b[0]);s=min(s,900.);W,H=int(abs(a[1]-a[0])*s),int((b[1]-b[0])*s);X,Y=np.meshgrid(np.linspace(a[0],a[1],W),np.linspace(b[1],b[0],H));px=(X-a0)/(a1-a0)*(w-1);py=(b1-Y)/(b1-b0)*(h-1);ok=(px>=0)&(px<=w-1)&(py>=0)&(py<=h-1);R=np.where(ok[...,None],sample(im[...,:3],px,py),.93)
    ml,mb=64,34;T=np.ones((H+mb,W+ml,3),np.float32);T[:H,ml:]=R;lab=[]
    def lines(lo,hi,up):
        lo,hi=min(lo,hi),max(lo,hi)
        for k in range(math.ceil(lo/step-1e-6),math.floor(hi/step+1e-6)+1):
            q=k*step;main=k%5==0;zero=k==0;c=np.array([1,0,0] if zero else [1,1,1] if main else [1,1,1]);al=.85 if zero else .75 if main else .28
            if up: i=int(round((b[1]-q)/(b[1]-b[0])*(H-1)));T[i:i+(2 if zero else 1),ml:ml+W]=T[i:i+(2 if zero else 1),ml:ml+W]*(1-al)+c*al
            else: i=ml+int(round((q-a[0])/(a[1]-a[0])*(W-1)));T[:H,i:i+(2 if zero else 1)]=T[:H,i:i+(2 if zero else 1)]*(1-al)+c*al
            if main or step*s>=58: lab.append((6,i+5,f'{q:.2f}' if step<.1 else f'{q:.1f}') if up else (i-14,H+20,f'{q:.2f}' if step<.1 else f'{q:.1f}'))
    lines(a[0],a[1],False);lines(b[0],b[1],True);p=f'{folder(n)}/{name}.png';save(T,p);cmd=['magick',p,'-font',FONT,'-pointsize','15','-fill','black']
    for x,y,t in lab: cmd+=['-annotate',f'+{max(0,x)}+{max(14,y)}',t]
    cmd+=['-fill','#c00000','-pointsize','15','-annotate',f'+2+{H+20}',f'{AX[v][1]}^ {AX[v][0]}>'];subprocess.run(cmd+[p],check=True);return p
def grids(I,n):
    for v in I['views']:
        a,b=ext(I,v);e=.08*max(abs(a[1]-a[0]),b[1]-b[0]);g=1 if a[1]>a[0] else -1;grid(I,n,v,(a[0]-g*e,a[1]+g*e),(b[0]-e,b[1]+e),.1,'grid-'+v)
def crop(im,M,box):
    y0,y1,x0,x1=box;c=im[y0:y1,x0:x1].copy();m=M[y0:y1,x0:x1];c[~m]=(1,1,1,0);c[m,3]=1;return c
def begin(n,V,k,force):
    d=folder(n)
    if os.path.exists(d+'/parts.json') and not force: raise Stop(f'"{n}" already exists, with a parts.json in it. To replace the pictures but keep parts.json, add --again')
    os.makedirs(d+'/history',exist_ok=True)
    for v,c in V.items(): save(c,f'{d}/{v}.png')
    H=V['front'].shape[0]/k;W=V['front'].shape[1]/k;w=[]
    D=W;weak=[]
    if 'side' in V:
        q=V['front'].shape[0]/V['side'].shape[0];ds=V['side'].shape[1]*q/k;D=ds
        if abs(q-1)>.06: w.append(f'the side view is drawn at a different size from the front ({(1/q-1)*100:+.0f}%). I corrected for it')
        if 'top' in V:
            t=V['top'];dt=t.shape[0]*V['front'].shape[1]/t.shape[1]/k
            if abs(dt/ds-1)<.10: D=(ds+dt)/2
            else: weak=['top'];w.append(f'the side view says the building is {ds:.2f} deep but the top view says {dt:.2f}, because the top view is drawn a little tilted. Take every y number from the SIDE view, and only x numbers from the top view. The top view counts for less in the score')
        if 'back' in V:
            b=V['back'];r=b.shape[1]/b.shape[0]*V['front'].shape[0]/V['front'].shape[1]
            if abs(r-1)>.07: w.append(f'the back view is {(r-1)*100:+.0f}% wider than the front view. Trust the front')
    r=lambda q:round(float(q),2);I=dict(name=n,width=r(W),depth=r(D),height=r(H),views=list(V),flipped=[],weak=weak);json.dump(I,open(d+'/info.json','w'))
    if not os.path.exists(d+'/parts.json'): open(d+'/parts.json','w').write(START%(r(-W*.4),r(W*.4),r(-D*.4),r(D*.4),r(H*.5)))
    grids(I,n);say(f'{n}: {I["width"]} wide (x {-W/2:.2f} to {W/2:.2f}), {I["depth"]} deep (y {-D/2:.2f} front to {D/2:.2f} back), {I["height"]} tall (z 0 to {H:.2f})')
    for q in w: say('NOTE:',q)
    return I
def new(a):
    force='--again' in a;obj=pcs=None
    for o in('--objects','--pieces'):
        if o in a:
            i=a.index(o)
            if i+1>=len(a): raise Stop(f'{o} needs names after it, with commas between them and no spaces, like: '+('oak_1,oak_2,oak_3,pine_1,pine_2,bush_1' if o=='--objects' else 'wall,corner,gate'))
            q=[s for s in a[i+1].split(',') if s];a=a[:i]+a[i+2:]
            if o=='--objects': obj=q
            else: pcs=q
    a=[q for q in a if q!='--again']
    if len(a)!=2: raise Stop('Use it like this: ./kit new cottage ../sheets/cottage-sheet.png')
    n,p=a
    if not os.path.exists(p): raise Stop(f'There is no file {p}')
    q=f'{EASY}/work/in-{os.getpid()}.png';subprocess.run(['magick',p,'-strip','-colorspace','sRGB','-depth','8','PNG32:'+q],check=True);im=load(q);os.remove(q);h,w=im.shape[:2];M=figure(im);k=w/15.36;cols,rws=(3,2) if obj else (2,2)
    say(f'sheet is {w} x {h}')
    def cuts(q,m):# emptiest line near each expected divider
        L=len(q);o=[0]
        for i in range(1,m): c=L*i/m;lo,hi=int(c-L/m*.28),int(c+L/m*.28);s=q[lo:hi];e=np.where(s==s.min())[0];g=np.split(e,np.where(np.diff(e)>1)[0]+1);g=max(g,key=len);o.append(lo+int(g.mean()));(s.min()>0.004*L) and say('NOTE: two views touch or overlap in this sheet, so the cut may be wrong. Look at the grid pictures. If a view is cut off, ask the user for a new sheet')
        return o+[L]
    ys=cuts(M.sum(1),rws);V=[]
    for r in range(rws):
        xs=cuts(M[ys[r]:ys[r+1]].sum(0),cols)
        for c in range(cols):
            m=np.zeros_like(M);m[ys[r]:ys[r+1],xs[c]:xs[c+1]]=M[ys[r]:ys[r+1],xs[c]:xs[c+1]];st=2;S=m[::st,::st];L=label(S,6)
            if not L or len(L[0])<200: raise Stop(f'I found nothing in the {"top" if r==0 else "bottom"} row, picture {c+1}. The sheet needs {cols*rws} pictures. Ask the user for a new one')
            keep=[q for q in L if len(q)>max(12,len(L[0])*.0015)];q=np.concatenate(keep);y0,y1,x0,x1=q[:,0].min()*st,min(h,q[:,0].max()*st+st),q[:,1].min()*st,min(w,q[:,1].max()*st+st)
            if y0<3 or x0<3 or y1>h-3 or x1>w-3: say('NOTE: a view touches the edge of the sheet, so it may be cut off')
            V.append(crop(im,m,(y0,y1,x0,x1)))
    if pcs:
        P=[{} for _ in pcs]
        for v,c in zip(VIEWS,V):
            e=c[...,3].max(0)>.5;g=np.where(~e)[0];g=np.split(g,np.where(np.diff(g)>1)[0]+1) if len(g) else [];g=sorted(sorted(g,key=len)[::-1][:len(pcs)-1],key=lambda q:q[0])
            if len(g)<len(pcs)-1: raise Stop(f'the {v} view does not show {len(pcs)} separate pieces')
            x=[0]+[int(q.mean()) for q in g]+[c.shape[1]]
            for j in range(len(pcs)): s=c[:,x[j]:x[j+1]];y_,x_=np.where(s[...,3]>.5);P[j][v]=s[y_.min():y_.max()+1,x_.min():x_.max()+1]
        for q,p_ in zip(pcs,P): begin(q,p_,k,force)
        say('Pieces started: '+', '.join(pcs)+'. Each is its own small job with four views')
    elif obj:
        if len(obj)!=6: raise Stop('--objects needs exactly six names with commas between them, in reading order')
        for q,v in zip(obj,V): begin(q,dict(front=v),k,force)
        say('Six objects started. Each has only a front view: make each about as deep as it is wide.')
    else:
        begin(n,dict(zip(VIEWS,V)),k,force);say('NEXT: look at',f'work/{n}/grid-front.png, grid-side.png, grid-back.png and grid-top.png');say('CHECK: in grid-side.png the front of the building must be on the LEFT. If it is on the right, run: ./kit flip',n,'side');say('CHECK: in grid-top.png the front must be at the BOTTOM. If it is at the top, run: ./kit flip',n,'top')
def flipv(a):
    if len(a)!=2 or a[1] not in('side','top','back','left'): raise Stop('Use it like this: ./kit flip cottage side   (side, back or top)')
    n,v=a;I=info(n);im=load(f'{folder(n)}/{v}.png');save(im[::-1,::-1] if v=='top' else im[:,::-1],f'{folder(n)}/{v}.png');grids(I,n);say(f'{v} view turned round. Look at work/{n}/grid-{v}.png again')
def zoom(a):
    try: n,v=a[0],a[1];q=[float(k) for k in a[2:6]];a0,a1,b0,b1=q
    except Exception: raise Stop('Use it like this: ./kit zoom cottage front -1 0.5 0 1.5   (left, right, bottom, top, in the numbers on the grid)')
    I=info(n)
    if v not in I['views']: raise Stop(f'the view must be one of {", ".join(I["views"])}')
    a0,a1,b0,b1=min(a0,a1),max(a0,a1),min(b0,b1),max(b0,b1)
    if a1-a0<.1 or b1-b0<.1: raise Stop('That area is too small')
    A_=(a1,a0) if v in('back','left') else (a0,a1);s=max(a1-a0,b1-b0);grid(I,n,v,A_,(b0,b1),.02 if s<.7 else .05 if s<2.2 else .1,'zoom',1000);say(f'look at work/{n}/zoom.png')
def extra(a):
    """a second sheet: left side, front-left corner, back-right corner"""
    if len(a)!=2 or not os.path.exists(a[1]): raise Stop('Use it like this: ./kit extra cottage ../sheets/cottage-sheet2.png')
    n,p=a;I=info(n);q=f'{EASY}/work/in-{os.getpid()}.png';subprocess.run(['magick',p,'-strip','-colorspace','sRGB','-depth','8','PNG32:'+q],check=True);im=load(q);os.remove(q);M=figure(im);h,w=M.shape;L=label(M[::2,::2],6);keep=[c for c in L if len(c)>max(12,len(L[0])*.0015)];m=np.zeros_like(M);c=np.concatenate(keep)*2
    for i in(0,1):
        for j in(0,1): m[np.minimum(c[:,0]+i,h-1),np.minimum(c[:,1]+j,w-1)]=True
    m&=M;o=m.any(0);e=np.where(~o)[0];g=[q for q in np.split(e,np.where(np.diff(e)>1)[0]+1) if len(q)>w*.008 and q[0]>0 and q[-1]<w-1];g=sorted(sorted(g,key=len)[::-1][:2],key=lambda q:q[0])
    if len(g)!=2: raise Stop('The sheet must show three separate views side by side with empty space between them: left side, front-left corner, back-right corner. Ask the user for a new one')
    x=[0]+[int(q.mean()) for q in g]+[w];C=[]
    for j in range(3): s_=np.zeros_like(m);s_[:,x[j]:x[j+1]]=m[:,x[j]:x[j+1]];y_,x_=np.where(s_);C.append(crop(im,s_,(y_.min(),y_.max()+1,x_.min(),x_.max()+1)))
    d=folder(n)
    for v,c in zip(('left','corner_front','corner_back'),C): save(c,f'{d}/{v}.png')
    f=C[0].shape[1]/C[0].shape[0]*I['height']/I['depth'];I['views']=[v for v in('front','side','back','left','top') if v in [*I['views'],'left']];I['corners']=['corner_front','corner_back'];J={k:v for k,v in I.items() if k!='name'};json.dump(J,open(d+'/info.json','w'));grids(I,n);say(f'left side and two corner views added to {n}')
    if abs(f-1)>.08: say(f'NOTE: the left side is drawn {(f-1)*100:+.0f}% wider than the right side. Trust the right side for sizes')
    say(f'NEXT: look at work/{n}/grid-left.png, corner_front.png and corner_back.png');say('CHECK: in grid-left.png the front of the building must be on the RIGHT. If it is on the left, run: ./kit flip',n,'left')
def colour(a):
    try: n,v=a[0],a[1];q=[float(k) for k in a[2:6]];x0,x1,z0,z1=q
    except Exception: raise Stop('Use it like this: ./kit colour cottage front -1 0.5 0 1.5   (left, right, bottom, top of a spot that shows only that one thing)')
    I=info(n)
    if v not in I['views']: raise Stop(f'the view must be one of {", ".join(I["views"])}')
    im=load(f'{folder(n)}/{v}.png');h,w=im.shape[:2];(a0,a1),(b0,b1)=ext(I,v);i=sorted(int(np.clip((q-a0)/(a1-a0)*(w-1),0,w-1)) for q in(x0,x1));j=sorted(int(np.clip((b1-q)/(b1-b0)*(h-1),0,h-1)) for q in(z0,z1));c=im[j[0]:j[1]+1,i[0]:i[1]+1].reshape(-1,4);c=c[c[:,3]>.5,:3]
    if len(c)<20: raise Stop('There is nothing of the building in that spot. Check the numbers on the grid')
    l=c@np.array([.3,.59,.11]);o=c[np.argsort(l)];k=len(o);H=['#%02X%02X%02X'%tuple(int(round(float(z)*255)) for z in np.clip(np.median(o[int(k*p0):max(int(k*p0)+1,int(k*p1))],0),0,1)) for p0,p1 in((.30,.45),(.45,.60),(.60,.75),(.75,.90))]
    say(f'colours there ({cname(np.median(c,0))}): '+' '.join(H));say(f'closest ready materials: {mlike(np.median(c,0))}');like=nearest(np.median(c,0));say('If none of those looks right, make your own. Put this in parts.json above "seen", choose the name, and set "like" to the ready material with the same SURFACE (stone, rock, plaster, wood, blue for tiles, thatch, gold, iron, bluecloth). I only guessed it from the colour:');say(f'  "materials": {{"my_name": {{"like": "{like}", "colours": {json.dumps(H)}}}}},')
def srgb(c): c=np.clip(c,0,1);return np.where(c<=.0031308,c*12.92,1.055*c**(1/2.4)-.055)
def lab(c):
    c=np.clip(c,0,1);l=np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4);x=l@np.array([[.4124,.2126,.0193],[.3576,.7152,.1192],[.1805,.0722,.9505]])/np.array([.9505,1,1.089]);f=np.where(x>.008856,np.cbrt(np.maximum(x,1e-9)),7.787*x+16/116);return np.stack([116*f[...,1]-16,500*(f[...,0]-f[...,1]),200*(f[...,1]-f[...,2])],-1)
NAMES={'cream':(.85,.76,.58),'light brown':(.68,.49,.29),'brown':(.48,.28,.14),'red-brown':(.64,.29,.16),'grey':(.55,.54,.52),'dark grey':(.32,.32,.33),'nearly black':(.12,.10,.09),'blue':(.22,.32,.52),'dark blue':(.10,.16,.38),'grey-blue':(.32,.39,.48),'gold':(.84,.62,.22),'green':(.40,.48,.20),'bright green':(.30,.85,.50),'purple':(.50,.38,.80),'white':(.95,.94,.92),'orange':(.93,.60,.20),'red':(.70,.14,.10),'pink':(.92,.62,.70),'magenta':(.80,.20,.60),'yellow':(.96,.84,.25),'light blue':(.55,.75,.92),'teal':(.20,.60,.58),'light green':(.65,.85,.55),'dark green':(.15,.28,.14)}
_nk=list(NAMES);_nv=lab(np.array(list(NAMES.values())))
def cname(c): return _nk[int(np.argmin(np.linalg.norm(_nv-lab(np.asarray(c)),axis=1)))]
def read(n):
    p=folder(n)+'/parts.json'
    try: return json.load(open(p))
    except json.JSONDecodeError as e:
        L=open(p).read().split('\n');raise Stop(f'parts.json is not valid. Line {e.lineno}: {e.msg}\n   {L[e.lineno-1].strip()[:140] if e.lineno<=len(L) else ""}\n   Usual causes: a missing comma between lines, a comma after the last line, or a missing bracket')
def assemble(js):
    L,err=PT.expand(js);D,e2=PT.build(L) if L else ({},[]);return D,err+[q for q in e2 if q not in err]
def flat(D):
    """all faces as one mesh for measuring: verts, faces, owner of each face, colour of each face"""
    V=[];F=[];O=[];C=[];k=0;names=list(D)
    for i,n in enumerate(names):
        for P in D[n]:
            for key,m in P.M.items():
                if not m.V: continue
                v=np.concatenate(m.V);c=np.concatenate(m.C);V.append(v);F+=[tuple(int(q)+k for q in f) for f in m.F];C+=[c[f[0]] for f in m.F];O+=[i]*len(m.F);k+=len(v)
    return np.concatenate(V),F,np.array(O),np.array(C),names
TILT=(0,5,10,15)
def tilt(I,V,B,v):
    """painters look down on a building a little, so far things sit higher in the picture. Finds how much, by the outline alone"""
    (a0,a1),(b0,b1)=ext(I,v);im=load(f'{folder(I["name"])}/{v}.png');h_,w_=im.shape[:2];al=blur(im[...,3:4],max(1.,h_/160));sz=max(abs(a1-a0),b1-b0);st=sz/64;lo,hi=V.min(0),V.max(0);i='xy'.index(AX[v][0]);best=(0,-1.)
    for e in TILT:
        d,u,o,s0=aim(V,v,e);t=V@u-s0;xs=np.arange(max(min(a0,a1,lo[i]),min(a0,a1)-sz*.3)-.05,min(max(a0,a1,hi[i]),max(a0,a1)+sz*.3)+.05,st);zs=np.arange(-.05,max(b1,t.max())+.05,st);M=np.array([[B.ray_cast(tuple(o+u*(z+s0)+np.eye(3)[i]*x),d)[0] is not None for x in xs] for z in zs]);X,Z=np.meshgrid(xs,zs);px,py=(X-a0)/(a1-a0)*(w_-1),(b1-Z)/(b1-b0)*(h_-1);ok=(px>=0)&(px<=w_-1)&(py>=0)&(py<=h_-1);P=np.where(ok,sample(al,px,py)[...,0],0)>.5;q=(P&M).sum()/max(1,(P|M).sum())
        if q>best[1]+(.008 if best[1]>=0 else 0): best=(e,q)
    return best[0]
def aim(V,v,e):
    """direction of the look, the up of the picture, a far start, and where the ground of the model sits"""
    g=np.array(dict(front=(0,1.,0),back=(0,-1.,0),side=(-1.,0,0),left=(1.,0,0))[v]);r=math.radians(e);u=np.array([0,0,math.cos(r)])+g*math.sin(r);dd=g*math.cos(r)-np.array([0,0,math.sin(r)]);return Vector(dd),u,-60*dd,float((V@u).min()) if e else 0.
def look(I,D,only=None,fine=230):
    V,F,O,C,names=flat(D);B=BVHTree.FromPolygons(V.tolist(),F);lo,hi=V.min(0),V.max(0);C=srgb(C);R={}
    sz=max(I['width'],I['depth'],I['height']);st=sz/fine
    for v in only or I['views']:
        (a0,a1),(b0,b1)=ext(I,v);i,j='xyz'.index(AX[v][0]),'xyz'.index(AX[v][1]);A0,A1=min(a0,a1,lo[i])-.12,max(a0,a1,hi[i])+.12;B0,B1=min(b0,lo[j])-.12,max(b1,hi[j])+.12;A0,A1=max(A0,min(a0,a1)-sz*.4),min(A1,max(a0,a1)+sz*.4);B0,B1=max(B0,b0-sz*.4),min(B1,b1+sz*.4)
        xs=np.arange(A0,A1,st);xs=xs[::-1] if v in('back','left') else xs;zs=np.arange(B0,B1,st)[::-1];own=np.full((len(zs),len(xs)),-1,int);img=np.ones((len(zs),len(xs),3),np.float32);dr=dict(front=(0,1,0),back=(0,-1,0),side=(-1,0,0),left=(1,0,0),top=(0,0,-1))[v];d=Vector(dr);far=[-60*q for q in dr];e=tilt(I,V,B,v) if v!='top' else 0;up=None
        if e: d,up,far,s0=aim(V,v,e);h1=float((V@up).max())-s0;zs=np.arange(-.12,max(B1-.12,min(h1,b1+sz*.4))+.12,st)[::-1];own=np.full((len(zs),len(xs)),-1,int);img=np.ones((len(zs),len(xs),3),np.float32)
        ld=np.array(dict(front=(-.5,-.6,.62),back=(.5,.6,.62),side=(.6,-.5,.62),left=(-.6,-.5,.62),top=(-.4,-.3,.86))[v])
        for r,z in enumerate(zs):
            for c,x in enumerate(xs):
                
                if up is None: p=list(far);p[i]=x;p[j]=z
                else: p=far+up*(z+s0);p[i]=x
                h=B.ray_cast(p,d)
                if h[0] is not None: nn=h[1];s=abs(nn.x*ld[0]+nn.y*ld[1]+nn.z*ld[2]);own[r,c]=O[h[2]];img[r,c]=C[h[2]]*(.62+.45*s)
        im=load(f'{folder(I["name"])}/{v}.png');h_,w_=im.shape[:2];X,Z=np.meshgrid(xs,zs);px=(X-a0)/(a1-a0)*(w_-1);py=(b1-Z)/(b1-b0)*(h_-1);ok=(px>=0)&(px<=w_-1)&(py>=0)&(py<=h_-1);k=max(.01,st*(w_-1)/abs(a1-a0)/2.2);al=blur(im[...,3:4],k);pm=blur(im[...,:3]*im[...,3:4],k)/np.maximum(al,1e-3);S=np.where(ok[...,None],sample(pm,px,py),1.);m=np.where(ok,sample(al,px,py)[...,0],0)>.5
        R[v]=dict(xs=xs,zs=zs,own=own,img=img,pic=np.where(m[...,None],S,1.),mask=m,step=st,tilt=e)
    return R,names,(lo,hi)
def rng(v): return f'{min(v):.2f} to {max(v):.2f}'
def erode(M): return M&np.roll(M,1,0)&np.roll(M,-1,0)&np.roll(M,1,1)&np.roll(M,-1,1)
TOL=float(os.environ.get('TOL','22'))
def mlike(c):
    v=lab(np.asarray(c));q=[]
    for k,(s,C) in PT.PAL.items():
        if 'glow' in k or k in('dark','glass'): continue
        l=lab(srgb(np.mean([np.array(x[:3],float) for x in C],0)));q.append((np.linalg.norm((l-v)*np.array([.6,1.25,1.25])),{'red':'red roof tiles','blue':'blue roof tiles','slate':'slate roof tiles (dull grey-blue)'}.get(k,k)))
    return ', '.join(k for _,k in sorted(q)[:3])
def nearest(c):
    v=lab(np.asarray(c));return min((k for k,(s,C) in PT.BASE.items() if 'glow' not in k and k not in('dark','glass','fire','water')),key=lambda k:np.linalg.norm((lab(srgb(np.mean([np.array(x[:3],float) for x in PT.BASE[k][1]],0)))-v)*np.array([.6,1.25,1.25])))
def closeness(r):
    """how near the colours are, 0 to 1. Soft: small shifts of a stone or a beam cost little, a wrong wall costs a lot. Overall brightness does not count"""
    b=(r['mask']&(r['own']>=0)).astype(np.float32)
    if not b.any(): return 0.
    d=(lab(r['pic'])-lab(r['img'])).astype(np.float32);d[...,0]-=(d[...,0]*b).sum()/b.sum();D=blur(d*b[...,None],2.)/np.maximum(blur(b,2.),.05)[...,None]*np.array([.5,1,1]);return float((np.exp(-(D**2).sum(-1)/625)*b).sum()/b.sum())
def judge(I,R,names,bb):
    """scores and a to-do list in words"""
    S={};todo=[];lo,hi=np.array(bb[0]),np.array(bb[1]);f=R.get('front') or next(iter(R.values()))
    if f.get('tilt') and (f['own']>=0).any(): t=float(f['zs'][np.where((f['own']>=0).any(1))[0][0]]);hi[2]=min((t,hi[2]),key=lambda q:abs(q-I['height'])) # seen a little from above, tall is not exact
    for t,m,a,b in(('wide (x)',I['width'],lo[0],hi[0]),('deep (y)',I['depth'],lo[1],hi[1]),('tall (z)',I['height'],0,hi[2])):
        if t.startswith('deep') and 'side' not in I['views']: continue
        if abs((b-a)-m)>.05*max(m,1.): todo.append((9e3+abs(b-a-m),f'SIZE: the whole model is {b-a:.2f} {t} ({a:.2f} to {b:.2f}) but the picture is {m:.2f}'+('' if t.startswith('tall') else f' ({-m/2:.2f} to {m/2:.2f})')))
    for v,r in R.items():
        P,M=r['mask'],r['own']>=0;n1,n2=blur(P.astype(np.float32),1.5),blur(M.astype(np.float32),1.5);i=np.minimum(n1,n2).sum()/max(1e-6,np.maximum(n1,n2).sum());ar=r['step']**2;ax=AX[v];W=dict(front='FRONT',side='RIGHT SIDE',back='BACK',top='TOP',left='LEFT SIDE')[v]
        def where(q): return f"{ax[0]} {rng(r['xs'][q[:,1]])}, {ax[1]} {rng(r['zs'][q[:,0]])}"
        for q in label(erode(erode(P&~M)),4)[:5]:
            if len(q)*ar<.012*I['height']*I['width']/6: continue
            c=r['pic'][q[:,0],q[:,1]].mean(0);nb=set()
            for y,x in q[::max(1,len(q)//60)]:
                w=r['own'][max(0,y-9):y+10,max(0,x-9):x+10];nb|=set(w[w>=0].tolist())
            nb=[names[k] for k in list(nb)[:3]];todo.append((len(q)*ar*100,f'MISSING in {W}: the picture has something {cname(c)} at {where(q)}, but your model has nothing there.'+(f' Next to it: {", ".join(nb)}' if nb else '')))
        for q in label(erode(erode(M&~P)),4)[:5]:
            if len(q)*ar<.012*I['height']*I['width']/6: continue
            o=r['own'][q[:,0],q[:,1]];u,c=np.unique(o,return_counts=True);todo.append((len(q)*ar*100,f'TOO MUCH in {W}: "{names[u[np.argmax(c)]]}" covers {where(q)}, but the picture is empty there'))
        # colours, in blocks
        k=max(3,int(round(.16/r['step'])));H,Wd=[q//k*k for q in P.shape];both=(P&M)[:H,:Wd].reshape(H//k,k,Wd//k,k).mean((1,3))>.75;bl=lambda a:a[:H,:Wd].reshape(H//k,k,Wd//k,k,3).mean((1,3));p,m=bl(r['pic']),bl(r['img']);p0=p;li=lambda c:np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
        if both.any(): lum=lambda c:np.maximum(li(c)@np.array([.3,.59,.11]),.004);g=np.exp(np.median(np.log(lum(m[both])))-np.median(np.log(lum(p[both]))));p=srgb(li(p)*np.clip(g,.4,3.))
        g=0;lp,lm=lab(p),lab(m)
        w=np.array([.5,1.1,1.1]);e=np.linalg.norm((lp-lm-np.array([g*.7,0,0]))*w,axis=2);bad=both&(e>TOL)
        df=np.where(both[...,None],lp-lm,0.);n_=both.astype(float)
        def bx(a):
            o=np.zeros_like(a);A=np.pad(a,((2,2),(2,2))+((0,0),)*(a.ndim-2))
            for i_ in range(5):
                for j_ in range(5): o+=A[i_:i_+a.shape[0],j_:j_+a.shape[1]]
            return o
        rg=np.linalg.norm(bx(df)/np.maximum(bx(n_),1)[...,None]*np.array([.8,1.1,1.1]),axis=2);cell=np.linalg.norm(df*np.array([.8,1.1,1.1]),axis=2);most=bx((both&(cell>float(os.environ.get('CT','11')))).astype(float))/np.maximum(bx(n_),1);big_=both&(bx(n_)>14)&(rg>float(os.environ.get('RT','12')))&(most>float(os.environ.get('MF','.7')));bad|=big_;cs=1-bad.sum()/max(1,both.sum())
        for q in label(bad,2)[:4]:
            cp,cm=p[q[:,0],q[:,1]].mean(0),m[q[:,0],q[:,1]].mean(0);a,b=cname(cp),cname(cm)
            if a==b: continue
            X=r['xs'][np.clip(np.r_[q[:,1]*k,q[:,1]*k+k-1],0,len(r['xs'])-1)];Z=r['zs'][np.clip(np.r_[q[:,0]*k,q[:,0]*k+k-1],0,len(r['zs'])-1)];o=np.concatenate([r['own'][y*k:y*k+k,x*k:x*k+k].ravel() for y,x in q]);o=o[o>=0];u,c=np.unique(o,return_counts=True);todo.append((len(q)*(k*r['step'])**2*45*float(np.clip(np.linalg.norm((lp[q[:,0],q[:,1]].mean(0)-lm[q[:,0],q[:,1]].mean(0))*w)/22,.5,3)),f'COLOUR in {W}: at {ax[0]} {rng(X)}, {ax[1]} {rng(Z)} the picture is {a} but your model is {b} (that is "{names[u[np.argmax(c)]]}"). Something is missing in front of it, or its material is wrong. Materials of that colour: {mlike(cp)}'))
        S[v]=(float(i),closeness(r))
    return S,[t for _,t in sorted(todo,key=lambda q:-q[0])]
def picture(I,R,n):
    d=folder(n);W=330
    def up(a,s): h,w=a.shape[:2];X,Y=np.meshgrid(np.linspace(0,w-1,int(w*s)),np.linspace(0,h-1,int(h*s)));return sample(a,X,Y)
    cols=[];sc=min(2.2,900/(sum(r['mask'].shape[1] for r in R.values())/1.0)*2) if len(R)>1 else 2.6
    for v,r in R.items():
        P,M=r['mask'],r['own']>=0;g=np.ones((*P.shape,3),np.float32);g[P&M]=.80;g[P&~M]=(.90,.10,.10);g[M&~P]=(.10,.30,.95);im=[r['pic'].copy(),r['img'].copy(),g]
        for a in im:# whole-number lines
            for x in range(math.ceil(min(r['xs'])),math.floor(max(r['xs']))+1): k=int(np.argmin(abs(r['xs']-x)));a[:,k]=a[:,k]*.72
            for z in range(math.ceil(min(r['zs'])),math.floor(max(r['zs']))+1): k=int(np.argmin(abs(r['zs']-z)));a[k]=a[k]*.72
        cols.append([up(a,sc) for a in im])
    for nm,ix in(('compare',(0,1)),('difference',(2,))):
        rw=[]
        for i in ix: H=max(c[i].shape[0] for c in cols);rw.append(np.concatenate([np.pad(c[i],((H-c[i].shape[0]+24,0),(8,8),(0,0)),constant_values=1) for c in cols],1))
        save(np.concatenate(rw,0),f'{d}/{nm}.png');cmd=['magick',f'{d}/{nm}.png','-font',FONT,'-pointsize','16','-fill','black'];x=10;y=16
        for t,i in zip(('PICTURE','YOUR MODEL') if nm=='compare' else ('DIFFERENCE',),ix):
            x=10
            for v,c in zip(R,cols): cmd+=['-annotate',f'+{x}+{y}',f'{t if v=="front" or nm=="compare" else ""} {dict(front="front",side="right side",back="back",top="top",left="left side")[v]}'];x+=c[i].shape[1]+16
            y+=rw[0].shape[0]
        subprocess.run(cmd+[f'{d}/{nm}.png'],check=True)
def seen(js,D,D_views):
    o=[];opn=[];s=js.get('seen')
    if not isinstance(s,list) or not s: return ['LIST: "seen" is empty. List every thing you can see in the pictures, with how many there are']
    cp={k:len(v) for k,v in D.items()}
    MANY={p.get('name'):p.get('type') in('stakes','gate','railing','hip_roof','logs','rocks','battlements','round_battlements','arches','round_arches','ladder') for p in js.get('parts',[]) if isinstance(p,dict)} # one part that makes many things
    for q in s:
        if not isinstance(q,dict) or 'thing' not in q or 'count' not in q or not isinstance(q.get('parts'),list): o.append(f'LIST: each line of "seen" must look like {{"thing": "front windows", "count": 2, "parts": ["window_left", "window_right"]}}. This one does not: {json.dumps(q)[:90]}');continue
        if 'CHANGE ME' in q['thing']: o.append('LIST: replace the "CHANGE ME" line in "seen" with what you really see');continue
        if not isinstance(q['count'],int) or isinstance(q['count'],bool): opn.append(q['thing']);continue
        if q['count']==0: continue
        no=[p for p in q['parts'] if p not in cp]
        if no: o.append(f'LIST: "{q["thing"]}" names parts that do not exist: {", ".join(map(str,no))}')
        elif not q['parts']: o.append(f'LIST: "{q["thing"]}" has not been built yet: its "parts" list is empty')
        elif ('triangle' in q['thing'].lower() or 'gable' in q['thing'].lower()) and not any(p.get('name') in q['parts'] and (p.get('type') in('gable_roof','cross_roof') or p.get('porch_x')) for p in js.get('parts',[]) if isinstance(p,dict)):
            o.append(f'LIST: you saw a triangle ("{q["thing"]}"), but none of {", ".join(map(str,q["parts"]))} makes one. A hip_roof has no triangle by itself. If the triangle is small and over the door, add "porch_x": [left edge, right edge] and "porch_z": [bottom, point] to the main roof, read off the front picture')
        elif sum(cp[p] for p in q['parts'])<q['count'] and not any(MANY.get(p) for p in q['parts']): o.append(f'LIST: you saw {q["count"]} x "{q["thing"]}" but built only {sum(cp[p] for p in q["parts"])}')
    if opn: o.insert(0,'LIST: not answered yet (look at all four pictures, put a number, 0 if there is none): '+', '.join(opn))
    if len(D_views)>1 and len(s)<len(ASK)-3: o.append('LIST: lines were deleted from "seen". Keep them all and use "count": 0')
    if len(s)<(5 if len(D_views)>1 else 2): o.append(f'LIST: "seen" has only {len(s)} lines. Look again at all the pictures: doors, windows, banners, trim, chimneys, flags, steps, beams, crates')
    return o
def pokes(js):
    """walls and beams that come out through the slope of a house roof"""
    o=[];Q=[p for p in js.get('parts',[]) if isinstance(p,dict)];num=lambda v:isinstance(v,list) and len(v)==2 and all(isinstance(k,(int,float)) for k in v)
    for g in Q:
        if g.get('type')!='gable_roof' or not(num(g.get('x')) and num(g.get('y')) and num(g.get('z'))): continue
        i=0 if g.get('ridge')=='y' else 1;b0,b1=sorted(g['xy'[i]]);e,r=g['z'];m=(b0+b1)/2;at=lambda v:e+(r-e)*max(0,1-abs(v-m)/((b1-b0)/2))
        for w in Q:
            if w.get('type')=='walls' and num(w.get('x')) and num(w.get('y')) and num(w.get('z')):
                a=w['xy'[i]];l=w['yx'[i]];L=g['yx'[i]];top=min(at(a[0]),at(a[1]))
                if not(l[0]<L[1] and l[1]>L[0] and w['z'][0]<e+.3*(r-e) and a[0]>b0-.05 and a[1]<b1+.05 and w['z'][1]<r): continue
                if w['z'][1]>top+.04: o.append(f'ROOF: "{w["name"]}" comes out through the slope of "{g["name"]}". At the edge of the wall the roof is only {top:.2f} high: make the top of the wall {top-.03:.2f} (the triangle above it is made by the roof), or raise the roof')
                for q in Q:
                    if q.get('type')=='face_beam' and q.get('on')==w['name'] and num(q.get('from')) and num(q.get('to')):
                        side=q.get('face') in(('left','right') if i==0 else ('front','back'));h=max(q['from'][1],q['to'][1])
                        lim=top if side else min(at(q[k][0]) for k in('from','to') if q[k][1]>e) if h>e else 9e9
                        if h+(.4*q.get('size',.1) if isinstance(q.get('size',.1),(int,float)) else 0)>lim+.05: o.append(f'ROOF: the beam "{q["name"]}" comes out through "{g["name"]}": its upper end must stay below {lim-.05:.2f}')
    return o[:5]
NEED=dict(shape=.90,view=.84,colour=.75,vcol=.62)
QUEST=['Is every door, window, banner and beam in the picture also in your model, on the right side of the building?','Is each roof the same KIND of roof as in the picture (triangles on the same sides, ridge running the same way)?','Is every wall and roof made of the same material as in the picture (cream plaster is plaster, tiles are tiles)? Go wall by wall: the middle of a wall and its corner stones are often different','Does everything touch something? Nothing floats, nothing hangs on a roof that belongs on a wall?','Does the back look finished, with everything from the back picture?','If you put the two pictures side by side, would a child say it is the same building?']
ASK=['base or footing','walls','corner stones or corner posts','timber beams on the walls','doors','windows and slits','roofs, count each one','triangles (gables) on the front, sides and back','trim on the roof edges','chimneys','spikes on the roof','flags','banners','floors, balconies and railings','brackets','battlements','steps','lamps','loose things on the ground']
START='{\n  "seen": [\n'+',\n'.join('    {"thing": "%s", "count": "?", "parts": []}'%q for q in ASK)+'\n  ],\n  "parts": [\n    {"name": "body", "type": "walls", "x": [%s, %s], "y": [%s, %s], "z": [0, %s], "material": "stone"}\n  ]\n}\n'
def buildc(a):
    if len(a)!=1: raise Stop('Use it like this: ./kit build cottage')
    n=a[0];I=info(n);js=read(n);t=time.time();D,err=assemble(js)
    if not D: raise Stop('Nothing could be built:\n   '+'\n   '.join(err[:12]))
    R,names,bb=look(I,D);S,todo=judge(I,R,names,bb);ls=seen(js,D,S)+pokes(js);picture(I,R,n);wk=I.get('weak',[]);G_=[v for v in S if v not in wk];sh=float(np.mean([S[v][0] for v in G_]));cs=float(np.mean([S[v][1] for v in G_]));lim=lambda v,k:NEED[k]-(.2 if v in wk else 0);sc=round(100*(.6*sh+.4*cs)-2*len(err)-.5*len(ls),1)
    h=sorted(glob.glob(folder(n)+'/history/*.json'));hs=[float(os.path.basename(q).split('_')[1][:-5]) for q in h];best=RV.bestscore(K,n) or (max(hs) if hs else None);k=len(h)+1;os.makedirs(folder(n)+'/history',exist_ok=True);shutil.copy(folder(n)+'/parts.json',f'{folder(n)}/history/{k:03d}_{sc}.json')
    RV.after_build(K,n);say(f'BUILD {k} of {n}: score {sc} out of 100'+('' if best is None else f' (your best {"round" if RV.bestscore(K,n) else "so far"} {best}, last time {hs[-1]})'));say('  outline match: '+', '.join(f'{v} {S[v][0]*100:.0f}%' for v in S)+f'   colour match: {cs*100:.0f}%')
    if best is not None and sc<best-.3: say(f'  This is WORSE than your best ({best}). Undo what you just changed, or run: ./kit undo {n}')
    if err: say(f'BROKEN PARTS ({len(err)}). Fix these first:');[say('  -',q) for q in err[:12]]
    if ls: say('YOUR LIST:');[say('  -',q) for q in ls[:10]]
    if todo: say('BIGGEST DIFFERENCES, worst first:');[say(f'  {i+1}.',q) for i,q in enumerate(todo[:8])]
    ok=not err and not ls and sh>=NEED['shape'] and all(S[v][0]>=lim(v,'view') for v in S) and cs>=NEED['colour'] and all(S[v][1]>=lim(v,'vcol') for v in S);say(f'pictures to look at: work/{n}/compare.png, and work/{n}/difference.png (red = missing from your model, blue = your model sticks out)')
    if ok: say(f'THE NUMBERS ARE GOOD. Numbers cannot see everything. Now look with your own eyes: ./kit review {n}');say('When a review finds nothing more, answer these with yes or no:');[say(f'  {i+1}. {q}') for i,q in enumerate(QUEST)];say(f'All yes: ./kit final {n} yes yes yes yes yes yes     Any no: fix it first and build again. A good number with a wrong roof or wrong material is NOT finished')
    else:
        w=[]
        if err: w.append('fix the broken parts')
        if ls: w.append('finish your list')
        if sh<NEED['shape']: w.append(f'outline match must average {NEED["shape"]*100:.0f}% (now {sh*100:.0f}%)')
        for v in S:
            if S[v][0]<lim(v,'view'): w.append(f'{v} outline must be {lim(v,"view")*100:.0f}% (now {S[v][0]*100:.0f}%)')
        if cs<NEED['colour']: w.append(f'colour match must be {NEED["colour"]*100:.0f}% (now {cs*100:.0f}%)')
        for v in S:
            if S[v][1]<lim(v,'vcol'): w.append(f'{v} colour must be {lim(v,"vcol")*100:.0f}% (now {S[v][1]*100:.0f}%)')
        say('NOT DONE YET: '+'; '.join(w))
    json.dump(dict(score=sc,passed=ok,build=k,seen=todo),open(folder(n)+'/last.json','w'))
class K: pass
_AS={}
def _asm(f):
    if f not in _AS: _AS[f]=assemble(json.load(open(f)))[0]
    return _AS[f]
def _builds(n): return [(int(os.path.basename(q).split('_')[0]),q) for q in sorted(glob.glob(folder(n)+'/history/*.json'))]
def corner(D,I,v,out,fine=430):
    """the model from the same corner as the second sheet shows, drawn without perspective"""
    V,F,O,C,_=flat(D);B=BVHTree.FromPolygons(V.tolist(),F);C=srgb(C);az={'corner_front':math.radians(-45),'corner_back':math.radians(135)}[v];el=math.radians(22);q=np.array([math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el),math.sin(el)]);r=np.array([math.cos(az),math.sin(az),0]);u=np.cross(q,r);X,Y=V@r,V@u;st=max(np.ptp(X),np.ptp(Y))/fine;xs=np.arange(X.min()-.05,X.max()+.05,st);ys=np.arange(Y.min()-.05,Y.max()+.05,st)[::-1];im=np.ones((len(ys),len(xs),3),np.float32);ld=q*.6+np.array([0,0,.5])-r*.35;ld/=np.linalg.norm(ld);d=Vector(-q)
    for j,y in enumerate(ys):
        b=u*y+q*60
        for i,x in enumerate(xs):
            h=B.ray_cast(tuple(b+r*x),d)
            if h[0] is not None: im[j,i]=C[h[2]]*(.55+.5*abs(h[1].x*ld[0]+h[1].y*ld[1]+h[1].z*ld[2]))
    save(im,out)
def _shoot(n,k,v,out):
    """one view, large. k None: the picture. k a number: that build"""
    I=info(n)
    if v in I.get('corners',[]):
        if k is None: a=load(f'{folder(n)}/{v}.png');save(a[...,:3]*a[...,3:]+1-a[...,3:],out)
        else: corner(_asm(dict(_builds(n))[k]),I,v,out)
        return
    f=dict(_builds(n))[k] if k else _builds(n)[-1][1];D=_asm(f);R,_,_=look(I,D,[v],520);save(R[v]['img' if k else 'pic'],out)
K.load=load;K.say,K.Stop,K.folder,K.builds,K.shoot,K.FONT=say,Stop,folder,_builds,_shoot,FONT;K.views=lambda n:info(n)['views']+info(n).get('corners',[]);K.source=lambda n:folder(n)+'/parts.json'
import review as RV,pages
pages.T=sys.modules[__name__]
def undo(a):
    n=a[0];info(n);h=glob.glob(folder(n)+'/history/*.json')
    if not h: raise Stop('Nothing to go back to yet')
    b=max(h,key=lambda q:(float(os.path.basename(q).split('_')[1][:-5]),q));b=RV.best(K,n,b);shutil.copy(b,folder(n)+'/parts.json');say(f'parts.json is back to '+('the best build you chose with your own eyes (not always the highest score)' if RV.on(K,n) else 'your build with the highest score')+f', number {int(os.path.basename(b)[:3])}, score {os.path.basename(b).split("_")[1][:-5]}')
def piece(a):
    """quick finish for a thing that will stand in a scene: no jury, two pictures"""
    n=a[0];h=glob.glob(folder(n)+'/history/*.json');l=folder(n)+'/last.json';l=json.load(open(l)) if os.path.exists(l) else {}
    if not l.get('passed') and len(h)<4: raise Stop(f'You have done {len(h)} builds and it has not passed yet. Work through the list from ./kit build {n} first (at least 4 builds)')
    final([n,'--anyway','--quick'])
def final(a):
    quick='--quick' in a
    if '--anyway' not in a:
        y=[q.lower() for q in a[1:] if q.lower() in('yes','no')]
        if len(y)!=len(QUEST): raise Stop('Look at compare.png and answer these six questions, in order:\n   '+'\n   '.join(f'{i+1}. {q}' for i,q in enumerate(QUEST))+f'\n   Then run: ./kit final {a[0]} yes yes yes yes yes yes   (put no where the honest answer is no)')
        if 'no' in y: raise Stop('Not finished. Fix this and build again: '+' / '.join(QUEST[i] for i,q in enumerate(y) if q=='no'))
    n=a[0];I=info(n);js=read(n);D,err=assemble(js);l=folder(n)+'/last.json';l=json.load(open(l)) if os.path.exists(l) else {}
    if err: raise Stop('Some parts are broken. Run ./kit build '+n+' and fix them first')
    if not l.get('passed') and '--anyway' not in a: raise Stop(f'{n} has not passed yet. Run ./kit build {n} and work through the list. If you have done 15 builds and the score has stopped rising, run: ./kit final {n} --anyway')
    if not l.get('passed') and not quick:
        h=[float(os.path.basename(q).split('_')[1][:-5]) for q in sorted(glob.glob(folder(n)+'/history/*.json'))];k=len(h);since=k-1-int(np.argmax(h)) if h else 0
        if '--force' not in a and k<14 and not(k>=9 and since>=5): raise Stop(f'You have done {k} builds. --anyway only works after 14 builds, or after 9 if the last 5 did not help. Keep going: the list from ./kit build tells you what to fix')
    if not quick: RV.gate(K,n,'--anyway' in a)
    G={}
    for ps in D.values():
        for P in ps:
            for k,m in P.M.items():
                g=G.setdefault(k,PT.kit.Mesh(k,PT.MATS[k],k in PT.SMOOTH))
                for v,c in zip(m.V,m.C): g.V.append(v);g.C.append(c)
                g.F+=[tuple(int(i)+g.k for i in f) for f in m.F];g.k+=m.k
    import bmesh
    for m in G.values():
        o=m.make()
        if o is None or m.n in('Cloth','Leaf'): continue
        b=bmesh.new();b.from_mesh(o.data);bmesh.ops.recalc_face_normals(b,faces=b.faces);b.to_mesh(o.data);b.free()
    import scene;W,Dp,H=I['width'],I['depth'],I['height'];ds=2.05*max(H,math.hypot(W,Dp)*.92);opt=lambda k,d:type(d)(a[a.index(k)+1]) if k in a else d;say('rendering. This takes a few minutes');scene.run(['match','hero','right','back','game','blend'] if not quick else ['hero','back','blend'],opt if 'spp' in a else (lambda k,d:(16 if quick else 40) if k=='spp' else .6 if quick and k=='size' else d),ENV+'/',n,(0,0,H*.47),ds)
    if quick: subprocess.run(['magick',f'{ENV}/out/{n}/hero.png',f'{ENV}/out/{n}/back.png','+append','-quality','88',f'{ENV}/out/{n}/{n}-final.jpg'],check=True);say(f'faces: {sum(len(m.F) for m in G.values()):,}');say(f'DONE. Look at environment/out/{n}/{n}-final.jpg');return
    o=f'{ENV}/out/{n}';ref=f'{ENV}/refs/{n}.png';T=[ref] if os.path.exists(ref) else [];T+=[f'{o}/{k}.png' for k in('match','hero','right','back','game')];lb=(['painting'] if len(T)==6 else [])+['same angle','front left','front right','back','in the game']
    cmd=['magick','montage','-font',FONT,'-pointsize','18'];[cmd.extend(['-label',b,t]) for b,t in zip(lb,T)];subprocess.run(cmd+['-tile','3x','-geometry','620x560+6+6',f'{o}/{n}-final.jpg'],check=True);say(f'faces: {sum(len(m.F) for m in G.values()):,}');say(f'DONE. Show the user: environment/out/{n}/{n}-final.jpg');say(f'the 3D file is environment/out/{n}/{n}.blend')
def partc(a):
    if not a: raise Stop('Use it like this: ./kit part stakes gate fire')
    import difflib
    for k in a:
        if k in PT.CAT: say(PT.doc1(k))
        else: say(f'There is no part "{k}". Closest: '+', '.join(difflib.get_close_matches(k,PT.CAT,3,.3)))
def partsdoc(a):
    h=open(HERE+'/parts-head.md').read();c=[]
    for k,(s,q) in PT.PAL.items(): r=srgb(np.array(q).mean(0));c.append(f'`{k}`')
    open(EASY+'/PARTS.md','w').write(h.replace('{{MATERIALS}}',', '.join(c))+'\n'+PT.doc());say('PARTS.md written')
def fakesheet(a):
    """practice sheet photographed from an existing 3D model (testing only): fakesheet model.glb out.png [turn degrees] [tilt degrees]"""
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=a[0]);S=bpy.context.scene;ob=[o for o in S.objects if o.type=='MESH'];r=math.radians(float(a[2]) if len(a)>2 else 0);P=np.concatenate([np.array([o.matrix_world@v.co for v in o.data.vertices]) for o in ob]);e=math.radians(float(a[3]) if len(a)>3 else 0);R=np.array([[math.cos(r),-math.sin(r),0],[math.sin(r),math.cos(r),0],[0,0,1]])@np.array([[1,0,0],[0,math.cos(e),-math.sin(e)],[0,math.sin(e),math.cos(e)]]);P=P@R.T;lo,hi=P.min(0),P.max(0);c=(lo+hi)/2;s=max(hi-lo);from mathutils import Matrix
    for o in ob: o.matrix_world=Matrix.Translation(-Vector(c))@Matrix.Rotation(r,4,'Z')@Matrix.Rotation(e,4,'X')@o.matrix_world
    S.render.engine='CYCLES';S.cycles.samples=12;S.cycles.use_denoising=True;S.view_settings.view_transform='Standard';w=bpy.data.worlds.new('w');S.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(1,1,1,1);w.node_tree.nodes['Background'].inputs[1].default_value=1.;S.render.film_transparent=True;cm=bpy.data.cameras.new('c');cm.type='ORTHO';cm.ortho_scale=s*1.12;co=bpy.data.objects.new('c',cm);S.collection.objects.link(co);S.camera=co;S.render.resolution_x=768;S.render.resolution_y=512;cm.sensor_fit='VERTICAL';q=[]
    for i,(d,up) in enumerate((((0,-1,0),'Y'),((1,0,0),'Y'),((0,1,0),'Y'),((0,0,1),'Y'))):
        co.location=Vector(d)*s*3;co.rotation_euler=Vector(d).to_track_quat('Z','Y').to_euler() if i<3 else (0,0,0);S.render.filepath=f'{a[1]}.{i}.png';bpy.ops.render.render(write_still=True);q.append(S.render.filepath)
    subprocess.run(['magick','montage',*q,'-tile','2x2','-geometry','+0+0','-background','#d9d9d9',a[1]],check=True);[os.remove(k) for k in q];say('sheet written',a[1])
CMD=dict(part=partc,new=new,flip=flipv,zoom=zoom,extra=extra,colour=colour,build=buildc,undo=undo,final=final,piece=piece,partsdoc=partsdoc,fakesheet=fakesheet);CMD.update({k:(lambda a,g=g:g(K,a)) for k,g in RV.CMDS.items()})
if __name__=='__main__':
    try:
        if not A or A[0] not in CMD: raise Stop('Commands: ./kit new | extra | flip | zoom | colour | part | build | review | judge | judged | fault | refault | check | fixed | leave | clean | pick | undo | final   (see INSTRUCTIONS.md)')
        if A[0] in('build','final','piece','partsdoc','review','check','pick','judge','judged'): bpy.ops.wm.read_factory_settings(use_empty=True)
        if A[0] in('build','undo','final','piece',*RV.CMDS) and len(A)<2: raise Stop(f'Say which building: ./kit {A[0]} cottage')
        CMD[A[0]](A[1:])
    except Stop as e: say('STOP:',e)
    except Exception:
        import traceback;traceback.print_exc();say('STOP: the tool itself failed. Do not edit the tool. Tell the user this message:',str(sys.exc_info()[1])[:200])
