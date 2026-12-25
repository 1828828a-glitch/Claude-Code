"""写真1枚ごとに、16:9で切り取ったとき明るさと色の細かい変化がいちばん多く入る位置を求めて film/focus.json に書く。Q で呼んだ写真は、この位置に寄る。
載っていない番号だけを計算する。 all を付けると、手元にある写真を全部やり直す"""
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"
import sys,cv2,json,glob,os,numpy as np
C=ROOT; F=C+"film/focus.json"; O=json.load(open(F)) if os.path.exists(F) else {}
for p in glob.glob(C+"cache/i/*.jpg"):
    n=os.path.basename(p)[:-4]
    if n in O and "all" not in sys.argv: continue
    i=cv2.imread(p); h,w=i.shape[:2]; k=220/max(h,w); i=cv2.resize(i,(max(8,int(w*k)),max(8,int(h*k))),interpolation=cv2.INTER_AREA).astype(np.float32)/255; h,w=i.shape[:2]
    L=cv2.cvtColor(i,cv2.COLOR_BGR2LAB); e=np.zeros((h,w),np.float32)
    for c,g in ((0,.01),(1,.012),(2,.012)):
        q=L[...,c]; e+=g*np.abs(cv2.GaussianBlur(q,(0,0),1.)-cv2.GaussianBlur(q,(0,0),7.))
    e=np.sqrt(cv2.GaussianBlur(e*e,(0,0),2.)); b=max(2,int(.04*min(h,w))); e[:b]*=.15; e[-b:]*=.15; e[:,:b]*=.15; e[:,-b:]*=.15; m=cv2.imread(C+f"cache/m/{n}.png",0)
    if m is not None: e*=.35+cv2.resize(m,(w,h)).astype(np.float32)/255
    y,x=np.mgrid[0:h,0:w]; R={}
    for z in (1.0,1.3,1.7,2.2):
        s=max(16/w,9/h)*z; ww,hh=max(2,int(16/s)),max(2,int(9/s)); ww,hh=min(ww,w),min(hh,h); I=cv2.integral(e); best=(-1,.5,.5)
        g=np.exp(-((x-w/2)/(.62*w))**2-((y-h*.43)/(.60*h))**2)
        for y0 in range(0,h-hh+1,max(1,(h-hh)//24 or 1)):
            for x0 in range(0,w-ww+1,max(1,(w-ww)//24 or 1)):
                v=(I[y0+hh,x0+ww]-I[y0,x0+ww]-I[y0+hh,x0]+I[y0,x0])*g[min(h-1,y0+hh//2),min(w-1,x0+ww//2)]
                if v>best[0]: best=(v,(x0+ww/2)/w,(y0+hh/2)/h)
        R[str(z)]=[round(float(best[1]),3),round(float(best[2]),3)]
    O[n]=R
json.dump(O,open(F,"w")); print(len(O))
