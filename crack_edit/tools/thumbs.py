"""升目用の小さな画像。自動で決めた切り抜き位置（focus.json）で16:9に切って cache/th に置く"""
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"
import cv2,json,os,glob
C=ROOT; FO=json.load(open(C+"film/focus.json")); os.makedirs(C+"cache/th",exist_ok=True)
for k,v in FO.items():
    o=C+f"cache/th/{k}.jpg"
    if os.path.exists(o) or not os.path.exists(C+f"cache/i/{k}.jpg"): continue
    i=cv2.imread(C+f"cache/i/{k}.jpg"); h,w=i.shape[:2]; fx,fy=v["1.0"]; ww=min(w,h*1.5); hh=ww/1.5; x=int(min(max(fx*w-ww/2,0),w-ww)); y=int(min(max(fy*h-hh/2,0),h-hh)); i=i[y:y+int(hh),x:x+int(ww)]; cv2.imwrite(o,cv2.resize(i,(480,320),interpolation=cv2.INTER_AREA),[1,90])
print(len(glob.glob(C+"cache/th/*.jpg")))
