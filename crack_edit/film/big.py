"""選んだコマを大きめに並べる。 big.py フォルダ 出力.jpg 列数 番号,番号…   out の中のフォルダを読み、sheets に置く"""
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"
import cv2,numpy as np,sys
C=ROOT; d,o,c=sys.argv[1],sys.argv[2],int(sys.argv[3]); r=[]
for k in sys.argv[4].split(","):
    i=cv2.imread(C+f"out/{d}/{int(k):04d}.png"); i=cv2.imread(C+f"out/{d}/{int(k):04d}.jpg") if i is None else i; w=1920//c; i=cv2.resize(i,(w,w*9//16),interpolation=cv2.INTER_AREA); cv2.putText(i,k,(8,24),0,.7,(0,255,255),2); r.append(i)
while len(r)%c: r.append(np.zeros_like(r[0]))
cv2.imwrite(C+"sheets/"+o,np.vstack([np.hstack(r[k:k+c]) for k in range(0,len(r),c)]),[1,88])
