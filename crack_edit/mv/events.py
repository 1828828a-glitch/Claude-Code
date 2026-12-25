"""曲から、コマごとの打音の強さと音量を取り出して譜面に渡す。拍の位置は16分音符の格子で探し、実際の立ち上がりに寄せる"""
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"
import sys,json; sys.path.insert(0,ROOT+"mv"); from grid import *; from steps import stepmat
FPS=30
def env(x,sr,ms=4): w=int(ms*sr/1000); return np.sqrt(np.convolve(x**2,np.ones(w)/w,"same"))
def refine(e,sr,t,w=.030):
    a,b=int(max(0,t-w)*sr),int((t+w)*sr); z=e[a:b]; 
    if len(z)<10: return t
    h=int(.004*sr); d=z[h:]-z[:-h]; i=int(d.argmax()); return (a+i+h/2)/sr
for k,T0,bpm in SONGS:
    o,n,s16=stepmat(k,T0,bpm); m,sr,_=load(k); N=int(np.ceil(len(m)/sr*FPS)); lo=env(band(m,sr,35,160),sr); mi=env(band(m,sr,180,1200),sr); no=env(band(m,sr,1500,9000),sr); K=[];S=[]
    for i in range(n):
        t=T0+i*s16; a,b,c,h=o["lo"][i],o["mi"][i],o["no"][i],o["hi"][i]; kk=max(a,.9*b if a>.12 else .5*b); sn=max(c,.6*h)
        if kk>.40: K.append((round(refine(mi if b>.5 else lo,sr,t),4),round(float(min(kk,1.2)),3),i))
        if sn>.45: S.append((round(refine(no,sr,t),4),round(float(min(sn,1.2)),3),i))
    r=lambda e:[float(e[int(f*sr/FPS):int((f+1)*sr/FPS)].mean()) if int(f*sr/FPS)<len(e) else 0. for f in range(N)]
    L=np.array(r(lo)); M=np.array(r(mi)); H=np.array(r(no)); A=np.array(r(env(m,sr,8))); nz=lambda v:np.round(np.minimum(v/np.quantile(v,.97),1.3),4).tolist()
    json.dump(dict(T0=T0,bpm=bpm,N=N,dur=len(m)/sr,K=K,S=S,L=nz(L),M=nz(M),H=nz(H),A=nz(A)),open(C+f"ev_{k}.json","w")); off=[(t-(T0+i*s16))*1000 for t,_,i in K+S]; print(k,"N",N,"dur",round(len(m)/sr,4),"kicks",len(K),"noise",len(S),"offset ms median",round(float(np.median(off)),1),"iqr",np.round(np.quantile(off,[.1,.25,.75,.9]),1))
