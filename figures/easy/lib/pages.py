# soft figures: the pictures the helpers get. Picture and model are shot in the same frame, so the same place is at the same spot
import os,subprocess
import numpy as np
KIND='figure';TASK_PICK='../../../figures/easy/lib/task-pick.txt'
F='/System/Library/Fonts/Supplemental/Arial.ttf'
K=T=measure=None # set by tool.py
SAY=dict(body='bare\nbody',head='head and\nhair',dressed='dressed')
def mk(*a): subprocess.run(['magick',*map(str,a)],check=True)
def mapped(n): return True
def rows(R,labels,out,heads,cell,left=120):
    W,H=cell;t=[]
    for i,(q,l) in enumerate(zip(R,labels)):
        c=[]
        for p in q: c+=['(',p,'-background','#dcdce0','-alpha','remove','-filter','Catrom','-resize',f'{W-10}x{H-8}','-gravity','center','-extent',f'{W}x{H}','-bordercolor','#bbbbbb','-border','1',')']
        o=f'{out}.{i}.png';mk(*c,'+append','-gravity','west','-background','white','-splice',f'{left}x0','-font',F,'-pointsize','20','-annotate','+6+0',l,o);t.append(o)
    a=[]
    for i,h in enumerate(heads): a+=['-annotate',f'+{left+(W+2)*i+W//2-50}+6',h]
    mk(*t,'-append','-gravity','northwest','-background','white','-splice','0x34','-font',F,'-pointsize','24',*a,'-quality','90',out);[os.remove(p) for p in t];return out
def places(n):
    """(view, which half): the dressed figure in halves, the head whole. Without a dressed picture: the bare body in halves"""
    V=K.views(n);s={v.split('-')[0] for v in V};big='dressed' if 'dressed' in s else 'body'
    return [(v,h) for v in V if v.startswith(big) for h in(0,1)]+[(v,None) for v in V if v.startswith('head')]
def rowviews(K_,n): return [v for v,_ in places(n)]
def label(i,v,h): s,w=v.split('-');return f'{i}\n{SAY[s]}\n{w}'+('' if h is None else '\n'+('upper','lower')[h]+' half')
def shot(n,k,v,p): K.shoot(n,k,v,p);return p
def check(K_,n,k,d):
    rs=[];lb=[];tmp=set();P=places(n)
    for v in dict.fromkeys(v for v,_ in P): tmp|={shot(n,None,v,f'{d}/{v}-p.png'),shot(n,k,v,f'{d}/{v}-m.png')}
    for i,(v,h) in enumerate(P):
        q=[]
        for a in 'pm':
            p=f'{d}/{v}-{a}.png'
            if h is not None: o=f'{d}/{v}-{a}{h}.png';mk(p,'-gravity','north' if h==0 else 'south','-crop','100%x56%+0+0','+repage',o);tmp.add(o);p=o
            q.append(p)
        rs.append(q);lb.append(label(i+1,v,h))
    o=[rows(rs[i:i+3],lb[i:i+3],f'{d}/page-{i//3+1}.jpg',('PICTURE','MODEL'),(660,480)) for i in range(0,len(rs),3)];[os.remove(p) for p in tmp];return o
def blind(K_,n,a,b,d,swap):
    X,Y=(b,a) if swap else (a,b);V=list(dict.fromkeys(v for v,_ in places(n)));rs=[];tmp=[];C=[];e=230
    for v in V:
        q=[shot(n,k,v,f'{d}/{v}{i}.png') for i,k in enumerate((None,X,Y))];rs.append(q);tmp+=q;f=[T.load(p)[...,:3] for p in q];W=min(m.shape[1] for m in f);H=min(m.shape[0] for m in f)
        D=abs(f[1][:H,:W]-f[2][:H,:W]).max(2);D=np.where(D>.1,D,0)
        for _ in range(3):
            Q=np.pad(D.cumsum(0).cumsum(1),((1,0),(1,0)));y,x=np.mgrid[0:max(1,H-e):25,0:max(1,W-e):25];y1,x1=np.minimum(y+e,H),np.minimum(x+e,W);s=(Q[y1,x1]-Q[y,x1]-Q[y1,x]+Q[y,x])/e**2;i=np.unravel_index(s.argmax(),s.shape);yy,xx=int(y[i]),int(x[i]);C.append((float(s[i]),v,yy,xx,q));D[yy:yy+e,xx:xx+e]=0
    o=[rows(rs[i:i+3],[v.replace('-','\n') for v in V[i:i+3]],f'{d}/page-{i//3+1}.jpg',('PICTURE','A','B'),(480,480)) for i in range(0,len(rs),3)];cl=[];cb=[];cnt={}
    for s,v,y,x,q in sorted(C,key=lambda t:-t[0]):
        if s<.004 or cnt.get(v,0)>=2 or len(cl)>=6: continue
        cnt[v]=cnt.get(v,0)+1;r=[]
        for i,p in enumerate(q): c=f'{d}/z{len(cl)}{i}.png';mk(p,'-crop',f'{e}x{e}+{x}+{y}','+repage',c);r.append(c);tmp.append(c)
        cl.append(r);cb.append(f'place {len(cl)}\n'+v.replace('-','\n'))
    if cl: o.append(rows(cl,cb,f'{d}/places.jpg',('PICTURE','A','B'),(360,360)))
    [os.remove(p) for p in tmp];return o
def facts(K_,n,k): return [(q,q) for q in K.broken(n,k)]
