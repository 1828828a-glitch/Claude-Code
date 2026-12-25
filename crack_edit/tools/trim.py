"""記録映画の黒い縁を測り、切り落とす枠を film/trim.json に置く"""
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"
import sys,subprocess,numpy as np,json,glob,os,cv2
from concurrent.futures import ThreadPoolExecutor
C=ROOT
def one(p):
    n=os.path.basename(p)[:-4]; w,h,d=[x for x in subprocess.run(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=width,height:format=duration","-of","csv=p=0",p],capture_output=True,text=True).stdout.replace("\n",",").split(",") if x][:3]; w,h,d=int(w),int(h),float(d); M=None
    for t in np.linspace(.08,.92,7)*d:
        r=subprocess.run(["ffmpeg","-v","error","-ss",f"{t:.2f}","-i",p,"-frames:v","1","-vf","scale=320:240","-f","rawvideo","-pix_fmt","gray","-"],capture_output=True).stdout
        if len(r)==76800: a=np.frombuffer(r,np.uint8).reshape(240,320).astype(float); M=a if M is None else np.maximum(M,a)
    if M is None: return n,[0,0,1,1,1]
    th=max(26,np.percentile(M,60)*.22); c=np.percentile(M,70,axis=0)>th; q=np.percentile(M,70,axis=1)>th
    def b(v): i=np.where(v)[0]; return (0,1) if len(i)<len(v)*.4 else (min(i[0]/len(v)+(.008 if i[0]>1 else 0),.24),max((i[-1]+1)/len(v)-(.008 if i[-1]<len(v)-2 else 0),.76))
    x0,x1=b(c); y0,y1=b(q); asp=(4/3)/(w/h) if w/h<1.6 and w<800 else 1.
    return n,[round(x0,4),round(y0,4),round(x1,4),round(y1,4),round(asp,4)]
P=sorted(glob.glob(C+"vid/ia/*.mp4"))
with ThreadPoolExecutor(4) as e: R=dict(e.map(one,P))
F=C+"film/trim.json"; T=json.load(open(F)) if os.path.exists(F) else {}; T.update(R); json.dump(T,open(F,"w")); print(len(R),"本を測って",len(T),"本ぶんを置いた")
