"""3DCGに貼る図版を作る。羽と柱に貼る半導体の拡大写真（tex/die_*）と、瞳に映り込む絵（tex/er_*）"""
import os,json,cv2,numpy as np
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"; C=ROOT; I={m["n"]:C+"raw/"+m["file"] for m in json.load(open(C+"data/stills.json"))}; os.makedirs(C+"tex",exist_ok=True); os.makedirs(C+"cg",exist_ok=True)
D=[(866,.05,.05,.9,.9),(903,.02,.1,.6,.62),(884,.02,.05,.66,.9),(891,.1,.1,.8,.8),(867,.1,.05,.8,.66),(911,.1,.1,.8,.8),(865,.05,.05,.8,.8)]    # 番号と、切り取る枠の左、上、幅、高さ
die,er=[],[]
for n,x,y,w,h in D:
    i=cv2.imread(I[n]); H,W=i.shape[:2]; c=i[int(y*H):int((y+h)*H),int(x*W):int((x+w)*W)]; k=min(c.shape[:2]); o=c[:k,:k]; o=cv2.resize(o,(1400,1400),interpolation=cv2.INTER_AREA if k>1400 else cv2.INTER_LANCZOS4)
    g=o.astype(np.float32)/255; lo,hi=np.percentile(g,(1,99)); g=np.clip((g-lo)/(hi-lo),0,1); f=f"tex/die_{n}.jpg"; cv2.imwrite(C+f,(g*255).astype(np.uint8),[1,93]); die.append(f)
for n in (633,498,866,746,542,632,336,504,891,400,545,279,865,506):
    i=cv2.imread(I[n]); k=1400/max(i.shape[:2]); i=cv2.resize(i,None,fx=k,fy=k,interpolation=cv2.INTER_AREA); f=f"tex/er_{n}.jpg"; cv2.imwrite(C+f,i); er.append(f)
json.dump({"die":die},open(C+"cg/oph_tex.json","w")); json.dump(er,open(C+"cg/eye_refl.json","w")); print("die",len(die),"er",len(er))
