"""曲の速さと拍の位相を、低音の立ち上がりから大まかに見積もる。帯域ごとの立ち上がりを取る関数は、on.py、steps.py、events.py も使う"""
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"
import numpy as np,soundfile as sf,sys
from scipy.signal import butter,sosfiltfilt
C=ROOT+"mv/"
SONGS=(("a",.4657,135.),("b",0.,160.))                 # 曲の記号、最初の小節が始まる秒数、速さ（BPM）。曲を替えたら直すのはここ
def band(m,sr,lo,hi): return sosfiltfilt(butter(4,[lo,hi],"bandpass",fs=sr,output="sos"),m)
def flux(x,sr,hop=48,w=240):
    e=np.convolve(x**2,np.ones(w)/w,"full")[:len(x)][::hop]; l=np.log10(e+1e-7); d=np.maximum(l[4:]-l[:-4],0); return np.r_[np.zeros(4),d],e
def load(k):
    x,sr=sf.read(C+k+".wav"); m=x.mean(1); B={n:flux(band(m,sr,a,b),sr) for n,(a,b) in dict(lo=(35,110),mi=(180,1200),no=(1500,6000),hi=(7000,15000)).items()}; return m,sr,B
if __name__=="__main__":
    for k,bpm,a,b in (("a",135.,21.5,78.),("b",160.,12.,48.)):
        m,sr,B=load(k); f,e=B["lo"]; t=np.arange(len(f))*48/sr; best=None
        for q in np.arange(bpm-1.2,bpm+1.2,.02):
            p=60/q; s=(t>a)&(t<b); ph=(t[s]%p)/p; z=(f[s]**2*np.exp(2j*np.pi*ph)).sum(); 
            if best is None or abs(z)>best[0]: best=(abs(z),q,(np.angle(z)/(2*np.pi)%1)*p)
        print(k,"BPM",round(best[1],3),"phase",round(best[2],4))
