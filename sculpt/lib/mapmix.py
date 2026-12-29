"""mapmix.py OLD.png NEW.png OUT.png PROMPT.txt PARTS.txt SECTION item,item : the old map, with the new one only where both of them show one of the named items"""
import bpy,numpy as np,sys,re
o,n,out,pr,pa,k,its=sys.argv[sys.argv.index('--')+1:]
names=[l.split('|')[0].strip() for l in open(pa).read().split('\n---')[int(k)-1].split('\n') if l.count('|')>2];col=[re.findall(r'#([0-9A-Fa-f]{6})\s*$',l.strip()) for l in open(pr) if l.startswith('- ')];col=[c[0] for c in col if c]
bad=[i for i in its.split(',') if i not in names]
if bad or len(col)<len(names): print('>> STOP: not in the list of this map: '+', '.join(bad) if bad else '>> STOP: the colours could not be read');sys.exit()
def rd(p):
    i=bpy.data.images.load(p,check_existing=False);i.colorspace_settings.name='Non-Color';w,h=i.size;a=np.empty(w*h*4,np.float32);i.pixels.foreach_get(a);return a.reshape(h,w,4),i
a,i=rd(o);b,_=rd(n)
if a.shape!=b.shape: print('>> STOP: the two drawings differ in size');sys.exit()
C=np.array([[int(c[j:j+2],16)/255 for j in(0,2,4)] for c in col[:len(names)]]+[[1,1,1]]);cl=lambda x:np.concatenate([((r[:,None,:3]-C[None])**2).sum(-1).argmin(1)[None] for r in x]);S=[names.index(q) for q in its.split(',')]
la,lb=cl(a),cl(b);m=np.isin(la,S)&np.isin(lb,S)&(la!=lb);a[m]=b[m];i.pixels.foreach_set(a.ravel());i.filepath_raw=out;i.file_format='PNG';i.save();print(f'>> {m.sum()} dots changed, all inside {its}')
