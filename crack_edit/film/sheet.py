"""続いたコマの一覧を1枚にまとめる。 sheet.py フォルダ 開始 終了 出力.jpg [列数] [間引き]"""
import sys,cv2,numpy as np
d,a,b,o=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]; c=int(sys.argv[5]) if len(sys.argv)>5 else 8; st=int(sys.argv[6]) if len(sys.argv)>6 else 1; w=int(1920/c); r=[]
for f in range(a,b+1,st):
    i=cv2.imread(f"{d}/{f:04d}.jpg"); i=cv2.imread(f"{d}/{f:04d}.png") if i is None else i; i=np.zeros((270,480,3),np.uint8) if i is None else i; i=cv2.resize(i,(w,w*9//16),interpolation=cv2.INTER_AREA); cv2.putText(i,str(f),(3,12),0,.4,(0,0,0),3,cv2.LINE_AA); cv2.putText(i,str(f),(3,12),0,.4,(0,255,255),1,cv2.LINE_AA); r.append(i)
while len(r)%c: r.append(np.zeros_like(r[0]))
cv2.imwrite(o,np.vstack([np.hstack(r[i:i+c]) for i in range(0,len(r),c)]),[1,88])
