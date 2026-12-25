"""皮膚の起伏を作って cg/skin_h.npz に置く。cg_skin.py が読む"""
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"
import numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter
rng=np.random.default_rng(3); n=1100; g=np.linspace(-2,2,n); X,Y=np.meshgrid(g,g,indexing="ij"); wx=gaussian_filter(rng.normal(size=(n,n)),40); wx/=wx.std(); wy=gaussian_filter(rng.normal(size=(n,n)),40); wy/=wy.std(); P=np.stack([(X+wx*.05)*.72,(Y+wy*.05)],-1).reshape(-1,2)
def f(k): s=rng.uniform(-2.3,2.3,(k,2)); d,_=cKDTree(s).query(P,k=2); return (d[:,1]-d[:,0]).reshape(n,n)
a=f(900); b=f(5200); a=np.clip(a/.10,0,1)**.55; b=np.clip(b/.045,0,1)**.6; h=a*.050+b*.017; big=gaussian_filter(rng.normal(size=(n,n)),130); h+=big/big.std()*.05
s=rng.uniform(-2,2,(260,2)); d,_=cKDTree(s).query(np.stack([X,Y],-1).reshape(-1,2)); h-=np.exp(-(d.reshape(n,n)/.022)**2)*.05
np.savez(ROOT+"cg/skin_h.npz",h=gaussian_filter(h,.8).astype(np.float32),s=s); print("skin ok")
