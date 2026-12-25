"""実測。カット数、素材数、30秒ごとの密度、音の立ち上がりとカットのずれ"""
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"
import json,sys,numpy as np,soundfile as sf
sys.path.insert(0,ROOT+"film")
from score import *
C=ROOT; U=json.load(open(C+sys.argv[1]+"/used.json")); SH=shots()
kind=lambda k:"写真・絵画" if k.isdigit() else {"v":"記録映像","cg":"3DCG","h":"全天球写真","t":"質感写真"}[k.split(":")[0]]
cnt={}
for k in U: cnt[kind(k)]=cnt.get(kind(k),0)+1
print("shots",len(SH),"mean",round(64/len(SH),4),"unique assets",len(U),cnt)
for n,a,b in SEC:
    q=[l for f,l in SH if a*48<=f<b*48]; A={k for k,v in U.items() if any(a*48<=SH[s][0]<b*48 for s in v)}; print(f"{n:6s} shots {len(q):3d} mean {np.mean(q)/30:.3f}s cuts/s {len(q)/((b-a)*1.6):5.2f} assets {len(A)}")
best=[]
for t0 in range(0,34*30+1,15):
    s=[i for i,(f,l) in enumerate(SH) if f<t0+900 and f+l>t0]; S_=set(s); A={k for k,v in U.items() if S_&set(v)}; best.append((len(A),len(s),t0/30))
print("30s window: assets max",max(best),"min",min(best)); print([(t,a,s) for a,s,t in best[::6]])
sec=np.array([sum(1 for f,l in SH if x*30<=f<x*30+30) for x in range(64)]); print("cuts per second",sec.tolist(),"peak",sec.max())
one=sum(1 for f,l in SH if l==1); print("1-frame shots",one,"≤5f",sum(1 for f,l in SH if l<=5),"5-14f",sum(1 for f,l in SH if 5<=l<=14))
x,sr=sf.read(C+"audio/mix.wav"); m=x.mean(1); h=sr//1000
hp=np.diff(m,prepend=0); e=np.sqrt(np.convolve(hp**2,np.ones(h*2)/(h*2),"same"))[::h]; le=np.log(e+1e-6); nov=np.maximum(le-np.r_[np.full(6,le[0]),le[:-6]],0)
cuts=[f for f,l in SH if section(f)[0].startswith("HIT")]; ev=sorted(set([b*48+p for d in (KICK,SNARE) for b,q in d.items() for p in q]+SLAM+GLASS)); off=[]
for f in ev:
    c=int(f*1000/30); a,b=max(0,c-25),min(len(nov),c+26); w=nov[a:b]
    if w.max()>.25: off.append(a+int(w.argmax())-c)
off=np.array(off); print("events",len(ev),"detected",len(off),"offset ms median",np.median(off),"p90 |off|",np.quantile(np.abs(off),.9)); cs={f for f,_ in SH}; print("drum hits that land on a cut",round(np.mean([f in cs for f in ev if section(f)[0].startswith('HIT')]),3))
