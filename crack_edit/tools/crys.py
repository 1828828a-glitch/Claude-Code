# 結晶の塊をVoronoiで割り、破片ごとの凸多面体と飛び方を作る
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"
import numpy as np
from scipy.spatial import ConvexHull, HalfspaceIntersection
C=ROOT+"cg/"
def lump(rad,nf,seed,jit=.18):
    r=np.random.default_rng(seed); i=np.arange(nf)+.5; ph=np.arccos(1-2*i/nf); th=np.pi*(1+5**.5)*i
    p=np.stack([np.cos(th)*np.sin(ph),np.sin(th)*np.sin(ph),np.cos(ph)],1); p+=r.normal(0,.22,p.shape); p/=np.linalg.norm(p,axis=1)[:,None]
    d=1+r.uniform(-jit,jit,nf); return np.c_[p,-d],np.array(rad)   # 半空間 n.x<=d (単位球), 後で伸ばす
def cells(rad,nf,n,seed,impact=None,gap=.004,jit=.18):
    r=np.random.default_rng(seed); hs,rad=lump(rad,nf,seed,jit)
    q=r.normal(size=(20000,3)); q=q/np.linalg.norm(q,axis=1)[:,None]*r.uniform(0,1.25,(20000,1))**(1/2.2)
    q=q[(q@hs[:,:3].T+hs[:,3]<-.03).all(1)]
    if impact is not None:
        w=np.exp(-np.linalg.norm(q-np.array(impact),axis=1)/.38)+.06; q=q[r.choice(len(q),n,replace=False,p=w/w.sum())]
    else: q=q[:n]
    out=[]
    for i in range(len(q)):
        o=np.delete(q,i,0); d=o-q[i]; L=np.linalg.norm(d,axis=1); nn=d/L[:,None]; mid=(o+q[i])/2
        h=np.r_[hs+[[0,0,0,gap*.5]],np.c_[nn,-(nn*mid).sum(1)+gap]]
        if (h[:,:3]@q[i]+h[:,3]>=-1e-6).any(): continue
        try: v=HalfspaceIntersection(h,q[i]).intersections
        except Exception: continue
        v=np.unique(np.round(v,6),axis=0)
        if len(v)<4: continue
        try: ch=ConvexHull(v)
        except Exception: continue
        # 同一平面の三角形をまとめて多角形へ
        eq=np.round(ch.equations,4); faces=[]
        for u in np.unique(eq,axis=0):
            t=ch.simplices[(eq==u).all(1)]; ids=np.unique(t); c=v[ids].mean(0); a=np.cross(u[:3],[.3,.5,.8]); a/=np.linalg.norm(a); b=np.cross(u[:3],a)
            ang=np.arctan2((v[ids]-c)@b,(v[ids]-c)@a); faces.append(ids[np.argsort(ang)].tolist())
        c=v.mean(0); out.append(dict(c=c*rad,v=(v-c)*rad,f=faces,vol=ch.volume))
    return out
def save(name,cs):
    np.save(C+name+".npy",np.array(cs,dtype=object),allow_pickle=True); print(name,len(cs),"cells vol",sum(c["vol"] for c in cs))
if __name__=="__main__":
    save("cr_heart",cells((.047,.043,.054),22,74,5,impact=(-.35,-.8,-.1),gap=.006))
    save("cr_big",cells((1.25,1.0,1.05),26,210,11,impact=(.1,-.75,.25),gap=.0035,jit=.22))
    save("cr_small1",cells((1,.8,.75),14,1,21,gap=.001,jit=.25)); save("cr_small2",cells((1,.7,.9),12,1,22,gap=.001,jit=.28)); save("cr_small3",cells((1,.6,.6),16,1,23,gap=.001,jit=.25))
