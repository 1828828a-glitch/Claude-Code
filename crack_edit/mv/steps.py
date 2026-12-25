"""16分音符ごとの立ち上がりの強さを、低音、中音、高音に分けて文字の濃さで並べる"""
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"
import sys; sys.path.insert(0,ROOT+"mv"); from grid import *
def stepmat(k,T0,bpm):
    m,sr,_=load(k); s16=60/bpm/4; n=int((len(m)/sr-T0)/s16); out={}
    for nm,(lo,hi) in dict(lo=(35,120),mi=(180,900),no=(1500,6000),hi=(7000,15000)).items():
        x=band(m,sr,lo,hi); e=np.convolve(x**2,np.ones(240)/240,"same"); r=np.zeros(n)
        for i in range(n):
            t=T0+i*s16; a=e[int(max(0,t-.035)*sr):int(max(0.001,t-.004)*sr)]; b=e[int(max(0,t-.002)*sr):int((t+.040)*sr)]
            r[i]=np.sqrt(b.max())-np.sqrt(np.median(a) if len(a) else 0)
        out[nm]=np.maximum(r,0)/np.quantile(np.maximum(r,0),.985)
    return out,n,s16
if __name__=="__main__":
    for k,T0,bpm in SONGS:
        o,n,s=stepmat(k,T0,bpm); m,sr,_=load(k)
        for b in range(n//16):
            t=T0+b*16*s; seg=m[int(t*sr):int((t+16*s)*sr)]; r=20*np.log10(np.sqrt((seg**2).mean())+1e-9)
            f=lambda q:"".join(" .:-=+*#%@"[int(min(.999,v)*10)] for v in o[q][b*16:b*16+16])
            print(f"{k} bar{b:3d} {t:6.2f}s {r:6.1f}dB lo|{f('lo')}| mi|{f('mi')}| no|{f('no')}| hi|{f('hi')}|")
