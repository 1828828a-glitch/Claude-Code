# 静止画の下ごしらえ：縮小版、推定した奥行き、切り抜き
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"
import sys,os,json,cv2,numpy as np,onnxruntime as ort
C=ROOT; sys.path.insert(0,C+"tools"); from pick import I,nums
D=nums(["365,810,1367,1031,1036,1157,1158,1283,1290,977,929,999,1107,1223,540,1379,1180,1393,1394,1362,958,955,951,1395,1396,1398,1407,1404,1439,274,275,276,312,335,336,349,350,351,276,277,299,300,308-311,336-343,364,368,766,775-779,629-631,639,265,266,583,585,586,383,626,635,641,642,389-393,399,400,385,608,541,540,433,498,442,492,501,314,315,504-506,535,542,544,465,447,468,823,543,545,279,69,329,361,636,628,633,637,634,638,425-427,149,148,145,414-416,611,47,45,36,37,44,46,53,619,623,32,33,612,613,61,63,73,82,86,488,523,296,59,487,821,452,75,62,78-81,83,84,74,439,513,514,520,679-684,686,692,693,705,715,56,570,574,871,873,883,893,163,165,166,175,888,806,529,355,356,354,357,327,707,743,273,302,623,479,519,744,745,732,733,19,3,378,376,375,380,396,407,374,0,18,687,801"])
M=nums(["921,938,990,963,1000,1032,1095,1084,1089,1090,1166,922,944,955,951,1048,1049,1051,1177,1260,1261,1262,1265,1266,1136,1071,1081,1171,1325,928,932,934,1231,1230,1052,1057,1190,1076,1292,1255,1205,964,988,976,1377,85,95,106,121,127,59,132,455,515,517,529,606,78-81,83,84,74,439,513,514,520,59,61,63,73,82,86,488,523,296,487,62,287,295,714,720,730,821,452,75,512,816,65,437,483,486,516,532,533,479,2,10-14,23,609,610,746-748,397,398,46,619,44,658,181,182,185,863,864,868,870,872,874,886,887,890,893-895,904-907,909,910,912,0,281,282,36,48,51,38,623,494,370,304,433,355,116,99,92"])
def small(n,m): i=cv2.imread(I[n]); k=min(1,m/max(i.shape[:2])); return cv2.resize(i,None,fx=k,fy=k,interpolation=cv2.INTER_AREA) if k<1 else i
o=ort.SessionOptions(); o.intra_op_num_threads=2; o.inter_op_num_threads=1; w=sys.argv[1]
if w=="d":
    s=ort.InferenceSession(C+"models/depth.onnx",o,providers=["CPUExecutionProvider"])
    for n in dict.fromkeys(D):
        f=C+f"cache/d/{n}.png"
        if os.path.exists(f) or n not in I: continue
        i=small(n,900); h,wd=i.shape[:2]; k=518/min(h,wd); k=min(k,900/max(h,wd)); a=max(14,round(h*k/14)*14); b=max(14,round(wd*k/14)*14); x=cv2.cvtColor(cv2.resize(i,(b,a),interpolation=cv2.INTER_AREA),4).astype(np.float32)/255; x=(x-[.485,.456,.406])/[.229,.224,.225]
        y=s.run(None,{"pixel_values":x.transpose(2,0,1)[None].astype(np.float32)})[0][0]; lo,hi=np.percentile(y,[.5,99.5]); y=np.clip((y-lo)/(hi-lo+1e-6),0,1); cv2.imwrite(f,(y*65535).astype(np.uint16)); print(n,flush=True)
elif w=="m":
    s=ort.InferenceSession(C+"models/isnet.onnx",o,providers=["CPUExecutionProvider"])
    for n in dict.fromkeys(M):
        f=C+f"cache/m/{n}.png"
        if os.path.exists(f) or n not in I: continue
        i=small(n,1600); x=cv2.cvtColor(cv2.resize(i,(1024,1024),interpolation=cv2.INTER_AREA),4).astype(np.float32)/255-.5
        y=s.run(None,{"input_image":x.transpose(2,0,1)[None]})[0][0,0]; y=(y-y.min())/(y.max()-y.min()+1e-6); cv2.imwrite(f,(cv2.resize(y,(i.shape[1],i.shape[0]))*255).astype(np.uint8)); print(n,flush=True)
else:
    from concurrent.futures import ThreadPoolExecutor
    cv2.setNumThreads(1); B=set(json.load(open(C+"film/block.json")))
    def go(n):
        f=C+f"cache/i/{n}.jpg"
        if not os.path.exists(f) and n not in B: cv2.imwrite(f,small(n,2600),[1,94])
    with ThreadPoolExecutor(3) as e: list(e.map(go,sorted(I)))
    print("ok")
