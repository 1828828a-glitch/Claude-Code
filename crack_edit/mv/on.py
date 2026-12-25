"""打音の立ち上がりを拾い、曲の速さと頭の位置を測る。grid.py の SONGS に書いた数字は、これを見て決めた"""
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"
import numpy as np,soundfile as sf
from scipy.signal import find_peaks
import sys; sys.path.insert(0,ROOT+"mv"); from grid import *
def onsets(m,sr,lo,hi,th,gap):
    x=band(m,sr,lo,hi); w=96; e=np.sqrt(np.convolve(x**2,np.ones(w)/w,"same"))[::48]; k=int(.012*1000); d=e[k:]-e[:-k]; d=np.r_[np.zeros(k),d]; d=np.maximum(d,0); p,_=find_peaks(d,height=th*np.quantile(d,.999),distance=int(gap*1000)); out=[]
    for q in p:                                                         # 立ち上がりの始点まで戻る
        s=q
        while s>0 and d[s-1]>.18*d[q] and q-s<40: s-=1
        out.append((s*48/sr,d[q]))
    return np.array(out)
for k,bpm,a,b in (("a",135.,21.6,34.3),("a",135.,64.3,78.8),("b",160.,24.,36.),("b",160.,42.,48.)):
    m,sr,B=load(k); o=onsets(m,sr,900,8000,.10,.05); o=o[(o[:,0]>a)&(o[:,0]<b)]; kk=onsets(m,sr,40,160,.12,.09); kk=kk[(kk[:,0]>a)&(kk[:,0]<b)]
    p=60/bpm
    for nm,z in (("kick",kk),("hf",o)):
        t=z[:,0]; best=None
        for q in np.arange(p*.985,p*1.015,.00002):
            r=np.exp(2j*np.pi*t*4/q)*z[:,1]; s=abs(r.sum())/z[:,1].sum()
            if best is None or s>best[0]: best=(s,q,(np.angle(r.sum())/(2*np.pi)%1)*q/4)
        print(k,a,b,nm,len(t),"BPM",round(60/best[1],3),"coh",round(best[0],3),"16th phase",round(best[2],4)); 
        if nm=="kick": print(np.round(t[:30],3).tolist())
