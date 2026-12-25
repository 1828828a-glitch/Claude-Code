# CG-3 瞳孔：虹彩の繊維の高さと色、血走った白目の血管を絵として作る
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"
import numpy as np, cv2
from scipy.ndimage import gaussian_filter, map_coordinates
C=ROOT+"cg/"
rng=np.random.default_rng(6); NT,NR=4096,1024
def fib(n,amp,seed,wig):
    r=np.random.default_rng(seed); o=np.zeros((NR,NT),np.float32); rho=np.linspace(0,1,NR)
    base=r.normal(size=NT).astype(np.float32); base=np.fft.irfft(np.fft.rfft(base)*np.exp(-((np.arange(NT//2+1)-n)/(n*.5))**2),NT); base/=base.std()
    dr=np.cumsum(gaussian_filter(r.normal(size=(NR,24)),(40,1),mode=("nearest","wrap"))*wig,0); th=np.arange(NT)
    for i in range(NR): sh=np.interp(th/NT*24,np.arange(25),np.r_[dr[i],dr[i,0]]); o[i]=np.interp((th+sh)%NT,th,base,period=NT)
    return o*amp
rho=np.linspace(0,1,NR)[:,None]
h=fib(70,1.,1,2.2)+fib(150,.8,2,1.6)+fib(330,.55,3,1.1); h=1-np.abs(h)/2.2       # 尾根
env=np.exp(-((rho-.62)/.42)**2); col=np.exp(-((rho-.27)/.055)**2)
cr=np.zeros((NR,NT),np.float32)                                              # 小窩（穴）
for _ in range(150):
    r0,t0=rng.uniform(.24,.8),rng.uniform(0,NT); a,b=rng.uniform(.02,.07),rng.uniform(14,60); y,x=np.ogrid[:NR,:NT]; dx=(x-t0+NT/2)%NT-NT/2; i0,i1=int(max(0,(r0-3*a)*NR)),int(min(NR,(r0+3*a)*NR)); cr[i0:i1]+=np.exp(-((np.arange(i0,i1)[:,None]/NR-r0)/a)**2-(dx/b)**2)*rng.uniform(.3,1)
H=h*(.4+.6*env)+col*.5-np.clip(cr,0,1.2)*.9; H=gaussian_filter(H,(1.5,.7),mode=("nearest","wrap"))
np.save(C+"iris_h.npy",H.astype(np.float32))
def mix(a,b,t): return a*(1-t)+b*t
t=np.clip((H-H.min())/(np.percentile(H,99)-H.min()),0,1)[...,None]
out=np.array([.10,.17,.13]); mid=np.array([.50,.66,.50]); amb=np.array([.86,.42,.08]); pale=np.array([.93,.97,.88])   # RGB
c=mix(out,mid,np.clip((1-rho)*1.5,0,1)[...,None]); c=mix(c,amb,(np.exp(-((rho-.17)/.17)**2)*.95)[...,None]); c=mix(c*.22,mix(c,pale,.32),t**1.25); c*=(1-.92*np.clip((rho-.86)/.14,0,1)**1.4)[...,None]; c*=(1-.65*np.exp(-(rho/.03)**2))[...,None]
bl=fib(38,1,9,3.); c=mix(c,np.array([.55,.02,.015]),(np.clip(bl-1.1,0,1)*np.clip(rho*1.6-.3,0,1)*.55)[...,None])
cv2.imwrite(C+"iris_c.png",(np.clip(c,0,1)**(1/2.2)*255).astype(np.uint8)[...,::-1])
# 白目：分岐する血管
S=2400; v=np.zeros((S,S),np.float32); cx=S/2
def grow(p,d,w,L,g=0):
    for _ in range(L):
        d+=rng.normal(0,.16); to=np.arctan2(cx-p[1],cx-p[0]); d+=.028*np.sin(to-d); q=p+np.array([np.cos(d),np.sin(d)])*7; cv2.line(v,(int(p[0]*8),int(p[1]*8)),(int(q[0]*8),int(q[1]*8)),float(min(1,.25+w*.22)),max(1,int(round(w))),cv2.LINE_AA,3); p=q; w*=.992
        if np.hypot(*(p-cx))<S*.245: return
        if g<5 and rng.random()<.045: grow(p.copy(),d+rng.choice([-1,1])*rng.uniform(.3,.9),w*.72,int(L*.6),g+1)
for k in range(46):
    a=2*np.pi*(k+rng.random())/46; p=np.array([cx+np.cos(a)*S*.5,cx+np.sin(a)*S*.5]); grow(p,a+np.pi+rng.normal(0,.3),rng.uniform(1.5,6.5),260)
v=np.clip(v+gaussian_filter(v,5)*1.3,0,1)[...,None]; n=gaussian_filter(rng.normal(size=(S,S)),60); n=(n/n.std())[...,None]
sc=np.array([.80,.72,.64])*(1+.05*n); yy,xx=np.mgrid[:S,:S]; rr=np.hypot(xx-cx,yy-cx)/S; sc=mix(sc,np.array([.80,.34,.28]),(np.clip((rr-.27)*2.2,0,.55))[...,None]); sc=mix(sc,np.array([.52,.02,.02]),v*.92)
cv2.imwrite(C+"sclera.png",(np.clip(sc,0,1)**(1/2.2)*255).astype(np.uint8)[...,::-1]); print("eye tex ok")
