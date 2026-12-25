# CG-1c 結晶が溶けて消える：SDFをモーフして1コマずつ面にする
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"
import numpy as np
from skimage.measure import marching_cubes
from scipy.ndimage import gaussian_filter
C=ROOT+"cg/"
rng=np.random.default_rng(9); n=26; i=np.arange(n)+.5; ph=np.arccos(1-2*i/n); th=np.pi*(1+5**.5)*i; N=np.stack([np.cos(th)*np.sin(ph),np.sin(th)*np.sin(ph),np.cos(ph)],1)+rng.normal(0,.25,(n,3)); N/=np.linalg.norm(N,axis=1)[:,None]; D=.78*rng.uniform(.78,1.15,n)
M=2; S=[(np.array([-.35,.1,0]),1.0,0),(np.array([.62,-.22,-.2]),.62,1)]
gx=np.linspace(-1.9,1.9,150); gz=np.linspace(-1.02,1.1,86); X,Y,Z=np.meshgrid(gx,gx,gz,indexing="ij"); P=np.stack([X,Y,Z],-1).astype(np.float32)
def smin(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1); return b*(1-h)+a*h-k*h*(1-h)
bub=[(rng.uniform(-1,1,2),rng.uniform(.05,.16),rng.uniform(0,1)) for _ in range(26)]
for f in range(30):
    t=f/29; e=t**1.15; F=None
    for c,sc,ro in S:
        a=ro*1.7; R=np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]]); s=sc*(1-.93*e**1.1); cc=c*np.array([1,1,0])+np.array([0,0,-1+.70*s*(1-.55*e)]); q=((P-cc)@R)/np.array([1+e*.55,1+e*.55,1-.35*e]); rd=.02+.55*e; d=(q@N.T.astype(np.float32)-(D*s*(1-rd*.8)).astype(np.float32)); pos=np.sqrt((np.clip(d,0,None)**2).sum(-1))*0; g=d.max(-1); k=.02+.35*e; g=k*np.log(np.exp(np.clip(d/k,-30,30)).sum(-1))-k*.6; g=g-rd*s*.5
        F=g if F is None else smin(F,g,.05+.3*e)
    r=1.55*np.clip(e*1.5,0,1)**.6; wob=1+.10*np.sin(np.arctan2(Y,X)*3+1)+.07*np.sin(np.arctan2(Y,X)*5+2*t); hgt=.13*np.clip(e*2,0,1); pd=np.sqrt((np.hypot(X,Y)/(r*wob+1e-3))**2+((Z+1.0)/(hgt+1e-3))**2)-1; pd=pd*min(hgt+.02,.13); 
    if e>.04: F=smin(F,pd,.03+.22*e)
    for (bx,by),br,ph_ in bub:
        a=(t*2.2+ph_)%1; 
        if e>.25: b=np.sqrt((X-bx*r*.8)**2+(Y-by*r*.8)**2+(Z+1.0-hgt*.6-.02)**2)-br*a*min(1,(e-.25)*3); F=smin(F,b,.04)
    F=np.maximum(F,-(Z+.99)); F=gaussian_filter(F,.6)
    v,fc,_,_=marching_cubes(np.pad(F,1,constant_values=1.),0); v=(v-1)*np.array([gx[1]-gx[0],gx[1]-gx[0],gz[1]-gz[0]])+np.array([gx[0],gx[0],gz[0]]); np.savez(C+f"cm/{f:03d}.npz",v=v.astype(np.float32),f=fc[:,::-1].astype(np.int32))
print("ok",len(v))
