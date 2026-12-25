# 墓碑像の3Dスキャンを読み、大きさを2にそろえて置く
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"
import numpy as np, time
C=ROOT
V=[];F=[]
t=time.time()
for l in open(C+"scans/m/transi.obj"):
    if l[:2]=="v ": V.append(l.split()[1:4])
    elif l[:2]=="f ": F.append([int(a.split("/")[0])-1 for a in l.split()[1:]])
V=np.array(V,np.float64); n=max(len(f) for f in F); print(len(V),len(F),n,time.time()-t)
F=np.array([f[:3] for f in F]+[[f[0],f[2],f[3]] for f in F if len(f)==4])
lo,hi=V.min(0),V.max(0); k=2.0/(hi-lo).max(); V=(V-(lo+hi)/2)*k; print(V.min(0),V.max(0))
np.savez(C+"cg/transi.npz",V=V.astype(np.float32),F=F.astype(np.int32))
