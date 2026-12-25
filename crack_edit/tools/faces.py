"""写真に本物の人の顔が写っていないかを調べる。 python3 tools/faces.py [番号…]   番号を省くと data/stills.json の全部を調べる。使わなかった候補は番号で渡す。
検出器は彫刻や絵の顔にも反応する。出た番号は python3 tools/pick.py faces.jpg 6 320 18 47 のように渡すと sheets/faces.jpg に並ぶので、目で確かめる"""
import os,sys,json,cv2
from multiprocessing import Pool
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"; cv2.setNumThreads(1); D=None
def one(n):
    global D
    if D is None: D=cv2.FaceDetectorYN.create(ROOT+"models/yunet.onnx","",(320,320),.6,.3,200)
    i=cv2.imread(ROOT+f"cache/i/{n}.jpg"); best=0.; k=0
    if i is None: return n,None,0
    for m in (1280,560):
        s=m/max(i.shape[:2]); j=cv2.resize(i,None,fx=s,fy=s,interpolation=cv2.INTER_AREA if s<1 else cv2.INTER_LINEAR); D.setInputSize((j.shape[1],j.shape[0])); _,f=D.detect(j)
        if f is not None: best=max(best,float(f[:,14].max())); k=max(k,len(f))
    return n,best,k
if __name__=="__main__":
    N=[int(x) for x in sys.argv[1:]] or [m["n"] for m in json.load(open(ROOT+"data/stills.json"))]
    with Pool(3) as P: R=P.map(one,N,8)
    H=sorted((r for r in R if r[1]),key=lambda r:-r[1]); print("調べた",len(N),"枚  読めない",[n for n,b,_ in R if b is None],"  候補",len(H),"枚"); print(" ".join(f"{n}:{b:.2f}" for n,b,_ in H))
