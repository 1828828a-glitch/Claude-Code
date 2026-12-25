# 円の家系：中心と半径の候補を出して一覧に重ねる
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"
import sys,json,cv2,numpy as np
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,ROOT+"tools")
from pick import I,nums,C
def one(n):
    i=cv2.imread(I[n]); h,w=i.shape[:2]; k=560/max(h,w); s=cv2.resize(i,None,fx=k,fy=k,interpolation=cv2.INTER_AREA); g=cv2.medianBlur(cv2.cvtColor(s,6),5); H,W=g.shape; best=None
    c=cv2.HoughCircles(g,cv2.HOUGH_GRADIENT_ALT,1.5,30,param1=220,param2=.55,minRadius=int(min(H,W)*.07),maxRadius=int(min(H,W)*.62)); src="A"
    if c is None: c=cv2.HoughCircles(g,cv2.HOUGH_GRADIENT,1.4,40,param1=140,param2=46,minRadius=int(min(H,W)*.08),maxRadius=int(min(H,W)*.6)); src="G"
    if c is not None:
        c=c.reshape(-1,c.shape[-1]); d=np.hypot(c[:,0]-W/2,c[:,1]-H/2)/max(H,W); sc=c[:,2]/min(H,W)-d*1.6; b=c[sc.argmax()]; best=(b[0]/W,b[1]/H,b[2]/W)
    else: best=(.5,.5,.3); src="-"
    q=230/max(H,W); v=cv2.resize(s,None,fx=q,fy=q); o=np.zeros((230,230,3),np.uint8); oy,ox=(230-v.shape[0])//2,(230-v.shape[1])//2; o[oy:oy+v.shape[0],ox:ox+v.shape[1]]=v
    X,Y=int(ox+best[0]*v.shape[1]),int(oy+best[1]*v.shape[0]); cv2.circle(o,(X,Y),int(best[2]*v.shape[1]),(0,255,0),1,cv2.LINE_AA); cv2.circle(o,(X,Y),2,(0,0,255),-1); cv2.putText(o,f"{n}{src}",(2,12),0,.44,(0,0,0),3,cv2.LINE_AA); cv2.putText(o,f"{n}{src}",(2,12),0,.44,(0,255,255),1,cv2.LINE_AA)
    return n,best,o
if __name__=="__main__":
    N=nums(sys.argv[2:]); 
    with ProcessPoolExecutor(3) as ex: R=list(ex.map(one,N))
    P=json.load(open(C+"film/circ_auto.json")) if __import__("os").path.exists(C+"film/circ_auto.json") else {}
    P.update({str(n):[round(float(x),4) for x in b] for n,b,_ in R}); json.dump(P,open(C+"film/circ_auto.json","w")); t=[o for _,_,o in R]
    while len(t)%8: t.append(np.zeros((230,230,3),np.uint8))
    cv2.imwrite(C+"sheets/"+sys.argv[1],np.vstack([np.hstack(t[i:i+8]) for i in range(0,len(t),8)]),[1,86]); print(len(N))
