"""空虚IIの病室。倒壊する建物の、像ではなく動きだけが部屋を引きずる。最後は瞳孔の動きが部屋を押し広げる"""
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"
import sys; sys.path.insert(0,ROOT+"film")
import master as M, voids as V
from edl import *
room=lambda j:cv2.resize(pcut("hospital_room",270,-8,98,0.,1.4),(960,540),interpolation=cv2.INTER_AREA)
c=Cx(0,0); src=[]
def dem(i): return cv2.resize((np.clip(fl(vid("MSFC_Demolition",62.2,i,24,2.0)),0,1)*255).astype(np.uint8),(960,540),interpolation=cv2.INTER_AREA)
def ey(i): im=fl(place(cgi("ec",int(min(44,i*3.6))),z=1.05*(1.055**i))); return cv2.resize((np.clip(im,0,1)*255).astype(np.uint8),(960,540),interpolation=cv2.INTER_AREA)
T0=1186
m=M.Mosh(room(0),B=20,gain=2.1); out={}
from eng import _blk
def push(cur,g): m.g=g; return cv2.resize(m.step(cur),(960,540))
# 1186から倒壊の動き、1200から瞳孔の動き
for f in range(T0,1200): out[f]=push(dem(f-T0),2.6+.32*(f-T0)); 
m.p=None; m.step(ey(0))
for f in range(1200,1212):
    i=f-1200; m.k=[0,0,0,0,.04,.08,.14,.22,.32,.45,.6,.8][i]; out[f]=push(ey(i+1),3.0)
for f,i in out.items(): cv2.imwrite(C+f"cache/mosh/v2_{f}.png",i)
r=[cv2.resize(out[f],(480,270)) for f in sorted(out)]
while len(r)%6: r.append(np.zeros_like(r[0]))
cv2.imwrite(C+"sheets/mosh2.jpg",np.vstack([np.hstack(r[k:k+6]) for k in range(0,len(r),6)]),[1,88])
