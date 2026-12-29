"""Draws the grain pictures of wood, cork, tin and paper by calculation (surfaces/NAME.png). Only needed once:  BLENDER-PYTHON lib/grains.py"""
import os,sys,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import pics as P
N=1024;R=np.random.default_rng(7)
def cloud(sx,sy,seed=0):
    """soft random spots about sx wide and sy high, without a seam at the rims; -1 to 1"""
    n=np.random.default_rng(seed).normal(size=(N,N));f=np.fft.fftfreq(N)[:,None],np.fft.rfftfreq(N)[None];g=np.fft.irfft2(np.fft.rfft2(n)*np.exp(-2*np.pi**2*((f[0]*sy)**2+(f[1]*sx)**2)),(N,N));return g/g.std()
def step(x,a,b): t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def out(n,c): c=np.clip(c,0,1);P.save(f'{P.HERE}/surfaces/{n}.png',np.dstack([c,np.ones((N,N))]).astype(np.float32))
def mix(a,b,t): return np.array(a)*(1-t[...,None])+np.array(b)*t[...,None]
def wood():
    x=np.arange(N)[None]/N*2*np.pi;w=cloud(90,420,1)*1.1;rings=.5+.5*np.sin(x*17+w*2.2+cloud(30,300,2)*.5);pores=step(cloud(1.6,26,3),1.35,2.3);c=mix([.80,.60,.38],[.60,.39,.20],.62*rings**2+.18*step(cloud(3,120,4),-.5,2.));c=c*(1-.45*pores[...,None])*(1+.05*cloud(60,60,5)[...,None]);out('wood',c)
def cork():
    c=mix([.82,.62,.40],[.70,.48,.28],step(cloud(9,7,1),-.8,1.2));c=c*(1+.07*cloud(3,3,2)[...,None]);d=step(cloud(7,5,3),1.45,1.9)+.6*step(cloud(3,3,4),2.1,2.6);l=step(cloud(6,6,5),1.7,2.4);out('cork',mix([0,0,0],[1,1,1],np.ones((N,N)))*(c*(1-.62*np.clip(d,0,1))[...,None]*(1+.18*l)[...,None]))
def tin():
    c=mix([.62,.60,.57],[.50,.48,.45],step(cloud(40,40,1),-1.2,1.4));c=c*(1+.05*cloud(2,2,2)[...,None])*(1+.05*cloud(1,40,3)[...,None]);m=step(cloud(70,70,4)*.6+cloud(6,6,5)*.8,1.25,1.9);s=step(cloud(2.5,2.5,6),2.5,3.);r=np.clip(m*.75+s*.8,0,1);out('tin',c*(1-r[...,None])+np.array([.50,.31,.17])*(1+.12*cloud(4,4,7)[...,None])*r[...,None])
def paper():
    c=np.ones((N,N,3))*.86*(1+.022*cloud(2.,2.,1)+.02*cloud(14,14,2)+.018*cloud(1.2,18,3)+.018*cloud(18,1.2,4))[...,None];out('paper',c)
if __name__=='__main__': wood();cork();tin();paper()
