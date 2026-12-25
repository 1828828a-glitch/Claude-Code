# 番号で選んだ画像の一覧。 pick.py out.jpg cols cellw nums...   (a-b 範囲可)
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"
import sys,json,cv2,numpy as np
from concurrent.futures import ThreadPoolExecutor
C=ROOT
I={m["n"]:C+"raw/"+m["file"] for f in ("stills","stills_more") for m in json.load(open(C+f"data/{f}.json")) if os.path.exists(C+"raw/"+m["file"])}      # 手元にある写真だけ
def nums(a):
    o=[]
    for x in a:
        for y in x.split(","):
            if "-" in y: p,q=y.split("-"); o+=list(range(int(p),int(q)+1))
            elif y: o.append(int(y))
    return o
def cell(n,w,h):
    i=cv2.imread(I[n],cv2.IMREAD_REDUCED_COLOR_4); 
    if i is None: i=cv2.imread(I[n])
    k=min(w/i.shape[1],h/i.shape[0]); i=cv2.resize(i,(int(i.shape[1]*k),int(i.shape[0]*k)),interpolation=cv2.INTER_AREA); o=np.zeros((h,w,3),np.uint8); y,x=(h-i.shape[0])//2,(w-i.shape[1])//2; o[y:y+i.shape[0],x:x+i.shape[1]]=i; cv2.putText(o,str(n),(2,12),0,.44,(0,0,0),3,cv2.LINE_AA); cv2.putText(o,str(n),(2,12),0,.44,(0,255,255),1,cv2.LINE_AA); return o
if __name__=="__main__":
    out,c,w=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); h=int(w*.8); N=nums(sys.argv[4:])
    with ThreadPoolExecutor(3) as ex: r=list(ex.map(lambda n:cell(n,w,h),N))
    while len(r)%c: r.append(np.zeros((h,w,3),np.uint8))
    cv2.imwrite(C+"sheets/"+out,np.vstack([np.hstack(r[i:i+c]) for i in range(0,len(r),c)]),[1,86]); print(len(N))
