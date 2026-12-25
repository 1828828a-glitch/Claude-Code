# 石像の頭をVoronoiで割った破片に分ける（縁はノイズでギザギザにする）
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"
import numpy as np, trimesh, sys
from scipy.spatial import cKDTree
C=ROOT
def noise(p,s,seed):
    r=np.random.default_rng(seed); o=np.zeros((len(p),3))
    for k in range(5):
        for j in range(3):
            d=r.normal(size=(3,3)); a=r.uniform(0,6.28,3); o[:,j]+=np.sin(p@d.T*s*2**k+a).prod(1)*.5**k
    return o
def go(src,out,n,rot,seed,size=2.0,imp=None):
    m=trimesh.load(C+"scans/m/"+src,process=True,force="mesh"); m.merge_vertices(merge_norm=True,merge_tex=True); V=np.asarray(m.vertices); F=np.asarray(m.faces)
    V=V@np.array(rot,float).T; lo,hi=V.min(0),V.max(0); V=(V-(lo+hi)/2)*size/(hi-lo).max()
    fc=V[F].mean(1); r=np.random.default_rng(seed); w=np.ones(len(fc))
    if imp is not None: w=np.exp(-np.linalg.norm(fc-np.array(imp),axis=1)/.35)+.05
    s=fc[r.choice(len(fc),n,replace=False,p=w/w.sum())]; lab=cKDTree(s).query(fc+noise(fc,5,seed)*.035)[1]
    np.savez(C+"cg/"+out,V=V.astype(np.float32),F=F.astype(np.int32),lab=lab.astype(np.int32),s=s.astype(np.float32)); print(out,len(V),len(F),n,V.min(0),V.max(0))
if __name__=="__main__":
    go("john.obj","sh_john.npz",170,[[-1.0, 0.0, 0.0], [0.0, 0.883, -0.469], [0.0, -0.469, -0.883]],4,2.0,(.05,-.8,-.05))
