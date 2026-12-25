# 墓碑像が掲げる心臓だけを、曲率の谷を境に切り出す
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sl
C=ROOT
z=np.load(C+"cg/transi.npz"); V=z["V"].astype(float); F=z["F"]; V=np.stack([V[:,0],-V[:,2],V[:,1]],1)
fc=V[F].mean(1); n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); n/=np.linalg.norm(n,axis=1)[:,None]+1e-12
H=np.where(fc[:,2]>0.80)[0]; ch=fc[H]; nh=n[H]
fi=np.full(len(F),-1); FH=F[H]
e=np.concatenate([FH[:,[0,1]],FH[:,[1,2]],FH[:,[2,0]]]); e.sort(1); own=np.tile(np.arange(len(H)),3)
o=np.lexsort((e[:,1],e[:,0])); e=e[o]; own=own[o]; s=(e[1:]==e[:-1]).all(1); a=own[:-1][s]; b=own[1:][s]
d=np.linalg.norm(ch[b]-ch[a],axis=1); ang=np.einsum('ij,ij->i',nh[a],ch[b]-ch[a])/d
c=np.array([.244,-.092,.952]); r=ch-c; rn=r/np.linalg.norm(r,axis=1)[:,None]; al=(rn*nh).sum(1); R=np.linalg.norm(r,axis=1)
hs=((ch[:,1]>-.082)&(ch[:,2]>.93)&(al>.9)&(R<.052))|(ch[:,2]>.985)|((ch[:,2]>.968)&(al>.95)&(R<.045))
hd=(ch[:,2]<.875)|(R>.062)&(ch[:,2]<.97)
print("seeds",hs.sum(),hd.sum())
w=np.exp(-60*np.clip(ang,0,None))+1e-5
N=len(H); W=sp.coo_matrix((np.r_[w,w],(np.r_[a,b],np.r_[b,a])),shape=(N,N)).tocsr(); L=sp.diags(np.asarray(W.sum(1)).ravel())-W
kn=hs|hd; un=~kn; x=np.where(hs,1.,0.)
x[un]=sl.spsolve((L[un][:,un]+1e-9*sp.eye(un.sum())).tocsc(),-(L[un][:,kn]@x[kn]))
lab=x>.5; print("heart faces",lab.sum()); hv=ch[lab]; print("heart bb",hv.min(0),hv.max(0))
np.savez(C+"cg/heart.npz",faces=H[lab],c=(hv.min(0)+hv.max(0))/2,lo=hv.min(0),hi=hv.max(0))
