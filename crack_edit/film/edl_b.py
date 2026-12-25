"""曲Bの編集表。crack_MV_A_MAD_Justice.mp3。数えられ、量られ、分けられる"""
import os; os.environ.setdefault("SCORE","score_b")
from mcore import *
s=Shot; P={}
POOL={}
def flat(x_): return [z_ for y_ in x_ for z_ in flat(y_)] if isinstance(x_,list) else [x_]
def bk(b,*items):
    """壁の区間はマスごとに1枚。8小節からは小節ごとに素材をためておき、あとで曲のカットへ配る"""
    if b>=8: POOL[b]=flat(list(items)); return
    cs=[c for c in CELLS if c[0]==b]; assert len(cs)==len(items),(b,"マス",len(cs),"素材",len(items))
    for (_,t_,fs),it in zip(cs,items):
        L_=it if isinstance(it,list) else [it]; assert len(L_)>=len(fs),(b,t_,len(fs),len(L_))
        for f,q in zip(fs,L_): P[f]=q
Q=lambda n,lk="hc",z=1.25,vz=.03,ov=(),fx=(),**k:s(A(n,z,vz,**k),lk,ov,fx)
O=lambda n,lk="b5",R=None,spin=1.,ov=(),fx=(),**k:s(o(n,R=R,spin=spin,**k),lk,ov,fx)
qs=lambda ns,lks,z=1.25,vz=.05:[Q(n,lks[i%len(lks)],z,vz) for i,n in enumerate(ns)]
os_=lambda ns,lks,R=None:[O(n,lks[i%len(lks)],R) for i,n in enumerate(ns)]
KS=[k for k,(f,_) in enumerate(SH) if section(f)[0]=="NUM"]; K1=KS[0]; KN=len(KS)
def cnt(k):
    """そのショットで、いくつまで数え終わっているか。最後のショットでちょうど100"""
    i=k-K1; return max(0,min(100,i+1 if i<24 else 24+round((i-23)*76/(KN-24))))
@lru(420)
def thumb(n): i=cv2.imread(C+f"cache/th/{n}.jpg"); return i if RES>.7 else cv2.resize(i,None,fx=max(.3,RES),fy=max(.3,RES),interpolation=cv2.INTER_AREA)
def cellpic(m,big):
    if not big: return thumb(m)
    i=still(m); h,w=i.shape[:2]; fx,fy=FO.get(str(m),{"1.0":(.5,.5)})["1.0"]; ww=min(w,h*1.5); hh=ww/1.5; x=int(min(max(fx*w-ww/2,0),w-ww)); y=int(min(max(fy*h-hh/2,0),h-hh)); return i[y:y+int(hh),x:x+int(ww)]
GP=[921,933,944,1230,955,916,1068,1049,1031,1302,946,1231,913,1261,925,948,1070,1055,1304,1036,1237,914,949,1265,941,1074,1057,1326,951,1234,915,963,1112,952,1056,1326,964,1066,990,1305,953,942,1113,1260,929,956,943,1232,1376,1116,935,960,1058,988,1067,1177,954,937,994,1393,
 81,193,563,486,863,433,389,282,61,199,481,867,498,397,355,78,202,861,870,501,609,281,488,195,549,884,506,748,437,82,197,841,891,442,693,516,73,179,565,904,492,396,483,79,665,558,907,370,380,824,80,663,839,910,494,376,831,63,658,553,866,536,374,801,116,667,850,888,504,440,318,74,201,862,865,438,400]
def grid_n(n,off=0,sw=.25):
    """画面をちょうど n 枚に割る。数えた数だけ、別の絵が並ぶ"""
    def q(c):
        nn=n or max(1,cnt(c.k)); rows=max(1,round(math.sqrt(nn*.62))); per=[nn//rows+(1 if j<nn%rows else 0) for j in range(rows)]; o_=np.zeros((H,W,3),np.uint8); ys=np.linspace(0,H,rows+1).astype(int); G_=max(1,int((7 if nn<40 else 4)*S)); t_=0
        for j in range(rows):
            xs=np.linspace(0,W,per[j]+1).astype(int)
            for i in range(per[j]):
                r=rng(c.k,t_,7); m=GP[(c.k*13+off+t_*7+int(r.random()*3+c.i*sw))%len(GP)]; _ck(m); led(m,c); T=cellpic(m,nn<14); w,h_=int(xs[i+1]-xs[i]-G_),int(ys[j+1]-ys[j]-G_)
                if w>3 and h_>3:
                    hi,wi=T.shape[:2]; k=max(w/wi,h_/hi)*(1.04+.03*c.i); cw,ch=min(wi,w/k),min(hi,h_/k); x0,y0=int((wi-cw)/2),int((hi-ch)/2); o_[ys[j]+G_//2:ys[j]+G_//2+h_,xs[i]+G_//2:xs[i]+G_//2+w]=cv2.resize(T[y0:y0+max(2,int(ch)),x0:x0+max(2,int(cw))],(w,h_),interpolation=cv2.INTER_AREA if k<1 else cv2.INTER_LINEAR)
                t_+=1
        return fl(o_)
    return q
from base import _ck
GR=lambda lk="b5",off=0:s(grid_n(0,off),lk)
def pair(l,ll,r,lr):
    """天秤の左右。中央の柱で割り、それぞれの半分に1枚ずつ載せる"""
    def q(c):
        a_=LOOK[ll](l(c)[...,:3],c); b_=LOOK[lr](r(c)[...,:3],c); o_=np.empty((H,W,3),F); h_=W//2; x0=(W-h_)//2; o_[:,:h_]=a_[:,x0:x0+h_]; o_[:,h_:]=b_[:,x0:x0+W-h_]; return o_
    return q
def pr(l,ll,r,lr,ov=(),fx=()): return ("pr",(l,ll),(r,lr),[fx] if callable(fx) else list(fx))
from base import CI
def q_(n,z=1.35,vz=.04,**k): return o(n,R=.43) if n in CI and not k else A(n,z,vz,**k)
def dv(b,lk,nx,ny,**k):
    """分けられる素材。割り方は拍ごとに仕上げで決めるので、ここでは像だけを渡す"""
    sh=k.get("fx",()); return [s(b,lk,(),sh)]+([s(k["b2"],k.get("lk2","neg"))] if k.get("b2") else [])
slab=lambda k=0,st_=1.,z=1.05:g("slab",k,st_,z=z,vz=.01)
# ───────── 壁（2〜7小節）。前半はショット、6小節からは壁に文字が刻まれる
W4=dict(fx=.5,fy=.5)
bk(2,s(t(33,z=1.02,vz=.0008),"gr"))
bk(3,s(p(365,.02,.010,fx=.5,fy=.42,z=1.04),"dkr"),Q(1325,"xk",1.12,.005))
bk(4,s(t(4,z=1.05,vz=.003),"dk"),Q(1244,"dkr",1.5,.01),s(g("hand",3,.6,z=1.5,fx=.46,fy=.42),"b5"))
bk(5,O(922,"dkr",R=lambda c:.30+.012*c.i,spin=0),s(g("sk",3,1.6,z=1.0),"dkr"),Q(955,"dkr",1.2,.01),s(eye(4,2.,R=lambda c:.22+.02*c.i),"b5"),Q(1095,"b5",1.2,.02),Q(1283,"neg",1.5,.03))
for b_ in (6,7):
    for c_ in CELLS:
        if c_[0]==b_: P[c_[2][0]]=None
# ───────── MENE 数えられる（8〜15小節）
V=lambda n,t0,sp=1.,lk="hc",z=1.15,fx=(),ov=(),**k:s(v(n,t0,sp,z=z,**k),lk,ov,fx)
bk(8,Q(955,"hc",1.25,.02,fx=[ffl(1.4,1.2),fr(.01)]),O(1230,"b5",R=.40),O(1074,"neg",R=.42),V("detroit_361",.3,2.,"nac"),O(1231,"hot",R=.44),Q(944,"xk",1.2),O(1234,"raw",R=.44),GR("raw"))
bk(9,s(cut(921,X=.5,Y=.52,hh=1.02,vz=.012),"id") if 0 else s(v("ivy_2455",.6,1.3,z=1.2),"hot",[("mat",cut(921,X=.5,Y=.53,hh=1.0,vz=.012),"hc")],[ffl(1.2,1.)]),O(1066,"bl"),O(913,"raw",R=.42),[GR("hot",3),Q(946,"neg"),GR("raw",5),O(1070,"red")],V("hands3_99",1.8,1.5,"bl",fx=fr(.008)),[O(914,"raw",R=.42),GR("b5",9),O(915,"neg",R=.42),Q(948,"xw"),GR("nac",11),O(916,"hot",R=.42),Q(1302,"raw"),GR("raw",2)])
bk(10,s(eye(10,1.5,R=.34),"ey",("screen",o(1232,R=.34),"hot",.6)),Q(949,"bl"),GR("raw",4),O(1052,"xr",R=.42),Q(1304,"neg"),V("amer_290",.5,2.,"nac"),GR("hot",8),O(1055,"red",R=.42),
 [O(1068,"raw"),GR("raw",1),Q(951,"neg"),O(935,"ac",R=.42),GR("bl",6),Q(1112,"xw"),O(1233,"hot",R=.42),GR("vi",12),Q(952,"hx"),O(1057,"xk",R=.42),GR("raw",14)])
bk(11,s(v("teapot_249",.3,1.,z=1.15),"hot",[("diff",o(917,R=.45),"raw",.8)],fx=[fr(.01)]),V("hands_80",.4,2.,"xr"),O(1079,"b5",R=.42),GR("raw",15),Q(1113,"neg"),O(1082,"hot",R=.40),Q(1326,"raw",1.3),GR("b5",7),[O(937,"raw",R=.42),GR("neg",3),Q(953,"xw"),O(1237,"hot",R=.42),GR("raw",9),Q(1305,"red"),O(1056,"neg",R=.42),GR("hx",5)])
bk(12,s(g("crack",10,1.,z=1.3,fx=.54,fy=.60),"m1",fx=[ffl(1.,1.),fr(.01)]),V("hands_215",3.,1.,"bl",z=1.25),Q(929,"raw",1.6),[GR("raw",2),O(943,"neg",R=.42),GR("hot",10),Q(954,"xk")],V("detroit_274",.4,2.,"nvi"),GR("raw",6),
 [O(1067,"hot",R=.42),GR("raw",8),Q(1116,"neg"),GR("ac",3),O(1156,"raw",R=.42),GR("bl",12),Q(1339,"xr"),O(1026,"hot",R=.42),GR("raw",16),Q(956,"xw"),GR("neg",1)])
bk(13,V("Webb",40.,2.,"b5",z=1.2),GR("raw",4),Q(1393,"xa"),O(1072,"bl",R=.42),GR("hot",9),Q(960,"neg"),V("hands_271",.5,2.,"red"),GR("raw",13),O(942,"b5",R=.44),Q(1376,"raw",1.5),[GR("raw",5),O(1058,"neg",R=.42),GR("hx",2),Q(1349,"xr"),GR("raw",7),O(1073,"hot",R=.42),GR("nvi",11),Q(1277,"xw")])
bk(14,s(g("hand",16,1.2,z=1.2),"cg",("screen",grid_n(0,3),"raw",.5),[ffl(1.,1.),fr(.01)]),GR("raw",1),Q(1036,"neg",1.4),[GR("hot",6),O(1164,"raw",R=.42),GR("raw",10),Q(1231,"nac"),GR("bl",14),O(1229,"hot",R=.42),GR("raw",3),Q(1338,"xk")],V("green_1301",.5,2.,"b5",z=1.1),GR("raw",8),Q(1308,"hx",1.4),
 [GR("raw",i) if i%2==0 else x_ for i,x_ in enumerate((0,O(1054,"neg",R=.42),0,Q(950,"hot"),0,O(1065,"red",R=.42),0,Q(947,"wl"),0,O(923,"hot",R=.42),0))])
bk(15,GR("raw",17),GR("neg",2),GR("hot",5),GR("raw",9),[GR(l,i*3) for i,l in enumerate(("raw","nac","raw","hot","raw","nvi","raw","red"))],[GR(l,i*5+1) for i,l in enumerate(("raw","hot","raw","bl","hx","raw","wl","hot","hx","wl","hot"))])
# ───────── TEKEL 量られる（16〜23小節）。左に一粒、右に百
hv=lambda n,t0,sp=1.,z=1.35,**k:v(n,t0,sp,z=z,**k)
bk(16,pr(g("crack",6,.8,z=1.25,fx=.54,fy=.60),"m1",hv("KSC_ART_II",59.,1.2,z=1.9,fx=.465,fy=.38),"hot",fx=[ffl(1.3,1.1),fr(.008)]),pr(g("hand",6,1.,z=1.35),"cg",hv("hands2_345",.4,1.5),"nac"),pr(eye(6,2.,R=.30),"ey",hv("ivy_2532",.5,1.4),"neg"),pr(q_(195),"hc",q_(1404),"b5"),pr(o(1230,R=.34),"raw",hv("Subscale",41.),"hot"),
 pr(q_(81,1.1),"n",o(563,R=.4),"raw"),pr(q_(1325,1.3),"neg",q_(389,1.2),"b5"),pr(g("skin",2,1.5),"cg",hv("MSFC_BLDG_4200",112.,1.5),"a5"),pr(q_(1292,2.2),"raw",hv("green_1301",.8,1.,z=1.3),"b5"),pr(g("arm",3,1.5,jit=.6),"cg",hv("hands2_34",.5,1.5),"hx"))
bk(17,pr(q_(202),"nvi",hv("moon_1085",1.,2.),"bl"),pr(q_(1422,1.3),"xk",hv("GSFC_20160426",30.,2.),"raw"),pr(g("big",20,1.,z=1.3),"bc",q_(243),"nac"),pr(q_(1244,1.7),"red",hv("teapot_1174",3.,1.2),"hot"),pr(a(921,fx=.20,fy=.80,z=2.3,vz=.02),"hc",a(921,fx=.80,fy=.80,z=2.3,vz=.02),"neg"),pr(eye(14,2.,R=.36),"eh",q_(1405),"xk"),pr(q_(1324,1.3),"xw",q_(748),"red"),pr(g("hand",12,1.,z=1.6),"nac",hv("2_minutes",15.,2.),"hot"),
 [pr(q_(a_,1.5),x_,q_(b_,1.3),y_) for a_,x_,b_,y_ in ((193,"hc",396,"b5"),(1095,"neg",1408,"raw"),(181,"hot",242,"nac"),(1049,"xk",399,"red"),(1332,"hx",609,"bl"),(179,"raw",1439,"neg"),(1343,"nac",692,"hot"),(665,"xr",746,"hc"))])
bk(18,pr(g("melt",4,1.5,z=1.35,fy=.62),"m1",hv("KSC_ART_II",61.,1.2,z=1.8,fx=.46,fy=.36),"neg",fx=[ffl(1.1,1.),fr(.01)]),pr(q_(1231,1.2),"hot",q_(1031),"neg"),pr(o(1234,R=.36),"raw",hv("MSFC_NG",122.,1.),"hot"),pr(q_(990,1.6),"hc",q_(1377,1.6),"xr"),pr(g("sk",4,2.,z=1.3,fx=.28,fy=.5),"b5",g("sk",4,2.,z=1.3,fx=.72,fy=.5),"b5"),pr(eye(24,2.,R=.4),"ey",o(861,R=.42),"raw"),pr(q_(78,1.2),"nvi",hv("hands3_295",.5,2.),"hot"),
 pr(q_(197),"xw",q_(1410),"b5"),pr(g("crack",18,1.4,z=1.3),"m1",hv("ivy_3452",1.,1.5),"neg"),pr(q_(1334,1.6),"red",q_(607) if 607 in FO else q_(610),"hc"),pr(g("arm",9,1.5,jit=.7),"cg",hv("art002",24.,1.5,fx=.45),"h5"),[pr(q_(a_,1.4),x_,q_(b_,1.3),y_) for a_,x_,b_,y_ in ((1348,"neg",376,"hot"),(199,"hot",683,"xa"),(1235,"xr",393,"b5"),(667,"nac",1428,"hx"))])
bk(19,pr(g("hand",20,1.2,z=1.4),"cg",hv("snapper_408",1.6,1.),"b5",fx=fr(.01)),pr(q_(63,1.2),"red",hv("Artemis_I_L",61.,1.5,z=1.8,fx=.49,fy=.55),"hot"),pr(o(1066,R=.38),"b5",q_(1031),"nh"),pr(q_(1112,1.5),"xk",hv("moon_1117",1.,2.),"bl"),pr(q_(201),"nac",q_(690) if 690 in FO else q_(687),"red"),[pr(q_(a_,1.4),x_,q_(b_,1.3),y_) for a_,x_,b_,y_ in ((1230,"raw",391,"neg"),(82,"hc",1435,"raw"),(663,"hx",628,"bl"),(1344,"raw",863,"b5"),(1050,"xr",400,"hot"),(1177,"neg",243,"si"),(180,"hot",686,"nac"),(1190,"red",380,"b5"))],
 pr(g("melt",12,2.,z=1.35,fy=.58),"m2",hv("house_309",3.5,2.),"hot"),[pr(q_(a_,1.4),x_,q_(b_,1.3),y_) for a_,x_,b_,y_ in ((1261,"xk",397,"hot"),(913,"raw",1031,"neg"),(1342,"nvi",631,"hx"),(1084,"red",1395,"xa"),(194,"hot",747,"neg"),(1066,"b5",1418,"xk"))])
bk(20,pr(g("eye",0) if 0 else eye(18,1.2,R=.36),"ey",eye(30,1.2,R=.36),"eh",fx=[ffl(1.4,1.1),fr(.01)]),pr(q_(827,1.4),"nac",q_(828,1.4),"red"),pr(q_(830,1.4),"hc",q_(829,1.4),"neg"),pr(g("crack",24,1.3,z=1.3),"m1",g("cmelt",4,1.3,z=1.2),"cg"),pr(q_(766),"xa",q_(775),"nac"),[pr(q_(a_,1.4),x_,q_(b_,1.4),y_) for a_,x_,b_,y_ in ((1036,"hot",1307,"neg"),(1260,"xk",1262,"xw"),(1112,"red",1113,"hx"),(1024,"nac",1019,"raw"))],
 pr(q_(1031),"bx",q_(1194),"hot"),pr(q_(776),"vi",q_(778),"nac"),pr(o(1079,R=.36),"b5",o(1082,R=.36),"neg"),pr(q_(1393),"xr",hv("hands_181",.5,1.5),"red"),pr(o(1230,R=.38),"hot",o(1231,R=.38),"hot"))
bk(21,pr(q_(988,1.5),"hx",q_(994,1.5),"bx",fx=fr(.01)),pr(q_(1003,1.4),"neg",q_(1008,1.4),"red"),pr(g("big",30,1.,z=1.35),"bc",q_(867),"ac"),pr(o(1052,R=.4),"xr",o(1057,R=.4),"neg"),pr(q_(1377,1.8,dx=-.15),"hc",q_(1376,1.8,dx=.15),"raw"),pr(g("hand",26,1.2,z=1.4),"b5",hv("teapot_1328",.8,1.),"hot"),[pr(q_(a_,1.4),x_,q_(b_,1.4),y_) for a_,x_,b_,y_ in ((1277,"xw",1278,"xr"),(1343,"red",1345,"nac"),(963,"raw",964,"hx"),(1265,"nvi",1266,"hot"),(1327,"neg",1332,"red"),(200 if 200 in FO else 199,"hc",202,"neg"),(276,"nac",277,"hot"),(1006,"bx",1004,"wl"))],
 pr(eye(30,2.,R=.44),"nac",o(553,R=.44),"hot"),pr(q_(1296,1.4),"xa",q_(1362,1.4) if 0 else q_(1394,1.4),"red"),[pr(q_(a_,1.4),x_,q_(b_,1.4),y_) for a_,x_,b_,y_ in ((82,"hot",488,"hot"),(865,"ac",866,"vi"),(1048,"xk",1051,"red"),(498,"hx",501,"bx"),(1234,"hot",1237,"neg"),(312,"hot",335,"nac"))])
bk(22,[pr(q_(a_,1.4),x_,q_(b_,1.4),y_) for a_,x_,b_,y_ in ((1095,"hc",1190,"neg"),(299,"hot",300,"nac"),(1112,"xw",1116,"xr"),(1229,"raw",1233,"raw"))],pr(g("cmelt",8,1.5,z=1.2),"cg",hv("hands2_311",.5,1.5),"hot",fx=[ffl(1.,1.)]),pr(q_(990,1.8),"red",q_(976,2.0,dy=-.12) if 0 else q_(938,1.5),"hc"),[pr(q_(a_,1.4),x_,q_(b_,1.4),y_) for a_,x_,b_,y_ in ((308,"neg",311,"hot"),(870,"b5",871,"nac"),(1056,"hx",1058,"red"),(1347,"hot",1382,"neg"))],
 pr(o(1068,R=.42),"hot",o(1074,R=.42),"nvi"),pr(g("arm",12,1.,z=1.3,jit=.8),"nac",hv("hands3_99",1.2,1.5),"hx"),pr(q_(1031),"xw",hv("quake_181",.6,2.),"neg"),pr(eye(36,1.5,R=.5),"hot",eye(38,1.5,R=.5),"nh"),pr(g("oph",6,1.,z=1.3),"hc",g("nave",4,1.),"hc"),pr(q_(1283,1.6),"hx",q_(975,1.4),"bx"),[pr(q_(a_,1.4),x_,q_(b_,1.4),y_) for a_,x_,b_,y_ in ((335,"red",336,"hx"),(1103,"wl",1107,"hot"),(1026,"hot",1164,"neg"),(929,"hot",1166,"red"))])
_pp=lambda L_:[pr(q_(a_,1.4),x_,q_(b_,1.4),y_) for a_,x_,b_,y_ in L_]
bk(23,pr(g("crack",30,1.3,z=1.3),"m1",g("crack",12,1.3,z=1.3),"neg"),pr(hv("MSFC_NG",131.),"hot",hv("Subscale",44.),"hx"),pr(g("hand",30,1.,z=1.5),"hot",g("hand",32,1.,z=1.5,flip=True),"nac"),pr(o(1231,R=.46),"hot",o(563,R=.46),"hx"),
 _pp(((1230,"hot",1234,"hx"),(193,"wl",202,"hot"),(81,"hot",82,"nh"),(1031,"hx",1036,"wl"),(1261,"hot",1265,"wl"),(1112,"wl",1113,"hot"),(988,"hot",994,"wl"),(1325,"hx",1324,"hot"),(963,"hot",990,"hx"),(1343,"wl",1347,"hot"),(921,"hot",925,"hx"),(1377,"wl",1376,"hot"))),
 pr(g("melt",16,2.,z=1.35,fy=.56),"hot",g("cmelt",14,2.,z=1.2),"hot"),pr(hv("teapot_1174",3.4),"hot",hv("ivy_3413",4.),"hx"),pr(eye(40,1.5,R=.6),"hot",eye(42,1.5,R=.6),"nh"),pr(g("oph",40,1.,z=1.3),"hot",g("oph",46,1.,z=1.3,flip=True),"hot"),
 _pp(((1095,"wl",1190,"hot"),(1066,"hot",1068,"wl"),(1283,"wl",980,"hot"),(1006,"hot",1003,"wl"),(658,"wl",665,"hot"),(1048,"hot",1049,"wl"),(1036,"wl",1308,"hot"),(985,"hot",987,"wl"),(504,"wl",506,"hot"),(1232,"hot",1229,"wl"),(1277,"wl",1278,"wl"))))
# ───────── 溜め（24〜27小節）
for b_ in (24,25,26,27):
    for c_ in CELLS:
        if c_[0]==b_: P[c_[2][0]]=None
# ───────── PERES 分けられる（28〜31小節）
bk(28,dv(slab(0,1.6),"cg",2,1,g=10,grow=16,fx=[ffl(1.5,1.1),fr(.01)]),dv(slab(12,1.6,1.1),"bc",2,1,g=40,grow=14),dv(A(1343,2.4,.03),"hc",2,1,g=30,grow=20,seed=3),dv(v("MSFC_BLDG_4200",113.,2.,z=1.2),"nac",2,1,g=50,grow=18,seed=4),dv(A(1347,2.2,.04),"neg",2,1,g=40,grow=24,seed=5),dv(A(1292,1.9,.04),"raw",2,1,g=40,grow=20,seed=6),
 [dv(q_(n,1.4),l,2,1,g=50+6*i,seed=10+i,b2=q_(m,1.4),lk2=l2) for i,(n,l,m,l2) in enumerate(((810,"hot",1261,"xk"),(1344,"red",112,"neg"),(1049,"xk",488,"hc"),(1287,"raw",1288,"raw"),(441 if 441 in FO else 443,"hx",1262,"red"),(1348,"nac",1345,"neg"),(1003,"bx",1177,"xw"),(1382,"hot",110,"neg")))],
 dv(slab(20,1.6,1.15),"nac",2,2,g=30,grow=14),dv(v("MSFC_Demolition",22.5,1.5,z=1.2),"si",2,2,g=40,grow=14,seed=21),dv(g("big",24,1.,z=1.2),"bc",2,2,g=36,grow=16,seed=22,b2=g("melt",8,1.5,z=1.3,fy=.6),lk2="m1"),dv(A(810,1.3,.04),"hx",2,2,g=44,grow=14,seed=23))
bk(29,dv(slab(26,1.2,1.2),"hot",2,2,g=36,grow=16,fx=[ffl(1.2,1.)]),dv(q_(1396),"nac",2,2,g=44,seed=31,b2=q_(1395),lk2="xa"),dv(eye(24,2.,R=.5),"ey",2,2,g=44,seed=32),dv(q_(1398),"hc",2,2,g=50,seed=33),[dv(q_(n,1.4),l,4,2,g=20+3*i,seed=40+i,b2=q_(m,1.4),lk2=l2) for i,(n,l,m,l2) in enumerate(((1114,"hx",1117,"neg"),(82,"hot",1190,"nac"),(1343,"raw",1347,"red"),(1098,"xr",1109,"hx"),(1261,"hc",1265,"neg"),(1232,"hot",1229,"raw"),(975,"bx",977,"wl"),(488,"hc",61,"nvi")))],
 dv(v("quake_181",.8,2.,z=1.2),"neg",4,2,g=22,seed=51),dv(g("cmelt",10,1.5,z=1.2),"cg",4,2,g=24,seed=52,b2=g("crack",20,1.4,z=1.3),lk2="m1"),dv(v("ivy_2532",.6,1.5,z=1.25),"bl",4,2,g=26,seed=53),dv(slab(8,2.,1.1),"neg",4,2,g=28,seed=54),
 [dv(q_(n,1.4),l,4,4,g=10+i,seed=60+i,b2=q_(m,1.4),lk2=l2) for i,(n,l,m,l2) in enumerate(((1031,"hot",1194,"neg"),(1230,"raw",1234,"hot"),(504,"raw",506,"hx"),(1292,"raw",1288,"raw"),(1126,"wl",1129,"hot"),(867,"ac",865,"vi"),(1377,"hx",1376,"red"),(365,"hot",1367,"neg"),(81,"hc",79,"neg"),(1420,"xk",1417,"nac"),(1171,"hot",1142,"wl"),(1048,"xr",1051,"hot")))])
DN=((1107,"wl",1120,"hot"),(1344,"hot",1348,"neg"),(1258,"hx",1257,"wl"),(563,"raw",861,"hot"),(1036,"bx",1308,"wl"),(1095,"hot",1325,"neg"),(1003,"wl",1008,"hot"),(299,"nac",308,"hot"),(997,"wl",1000,"hot"),(884,"nvi",891,"ac"),(1410,"hot",1405,"xk"),(1231,"hot",1237,"wl"),(1287,"raw",1333,"hot"),(1112,"wl",1116,"hot"),(979,"hot",982,"wl"),(1261,"wl",1262,"hot"))
bk(30,[dv(q_(n,1.4),l,(4,8)[i%2],(4,4)[i%2],g=9,seed=80+i,b2=q_(m,1.4),lk2=l2) for i,(n,l,m,l2) in enumerate(DN)],[dv((q_(n,1.4) if i%3 else (eye(20+i,1.,R=.5+.02*i))),l,8,(4,6)[i%2],g=5,seed=100+i,b2=q_(m,1.4),lk2=l2) for i,(n,l,m,l2) in enumerate((DN+tuple((m,l2,n,l) for n,l,m,l2 in DN))[5:29])])
bk(31,[dv([q_(n,1.4),slab(j%31,1.,1.1),g("oph",30+j,1.,z=1.2),g("crack",4+j,1.,z=1.3)][j%4] if j%5 else grid_n(100,j),l if j<20 else ("hot","wl","hx","wl")[j%4],8+2*(j//12),6,g=3.5,seed=140+j,b2=q_(m,1.4),lk2=l2 if j<14 else "hot") for j,(n,l,m,l2) in enumerate(((DN+DN)*2)[3:37])],s(g("hand",7,.55,z=1.3,vz=.012,fy=.45),"hot",("add",g("slab",16,.4,z=1.3),"hot",.4),[lambda q,c:np.minimum(q*1.2,1.)*(1-.030*c.i)+.045*c.i+.35]))
# ───────── 配る
CB={b:[f for f in SONG.cut if bar(f)==b] for b in range(8,32)}; LEFT=[]
def deal(bs,filler):
    """小節ごとの素材をその小節のカットへ順に配り、足りなければ余りから、それも無ければ filler で埋める"""
    rest=[]; miss_=[]
    for b in bs:
        I=POOL[b]; fs=CB[b]
        for f,q in zip(fs,I): P[f]=q
        rest+=I[len(fs):]; miss_+=fs[len(I):]
    for j,f in enumerate(miss_): P[f]=rest.pop(0) if rest else filler(j,f)
    return len(miss_),len(rest)
_lk=("raw","hot","nac","neg","hx","wl","xr","bl")
print_=[("NUM",deal(range(8,16),lambda j,f:GR(_lk[j%8],j*7)))]
last_=POOL[31].pop(); print_.append(("PER",deal(range(28,32),lambda j,f:Q(DN[j%16][0],_lk[(j*3)%8],1.5,.05)))); P[CB[31][-1]]=last_
# 量られる。左と右は別々の時間を持つ
import copy
LE,RE=[],[]; NEWL,NEWR=set(),set(); _side="R"
def _tek():
    global _side
    for b in range(16,24):
        I=[q for q in POOL[b] if q[0]=="pr"]; il=ir=0
        for b_,ch,fs in SONG.cells:
            if b_!=b: continue
            for f in fs:
                if ch in "LRB": sd=ch
                else: sd="L" if _side=="R" else "R"
                _side="R" if sd in "RB" else "L"
                if sd in "LB": q=I[il%len(I)]; LE.append((f,q[1],q[3] if il==0 else [])); il+=1; NEWL.add(f)
                if sd in "RB": q=I[ir%len(I)]; RE.append((f,q[2],q[3] if ir==0 else [])); ir+=1; NEWR.add(f)
_tek(); TEKEND=barf(24)
def half(E,c,left):
    """片側だけの1コマ。いつ切り替わったかを、その側の時計で数える"""
    j=max(i for i,e in enumerate(E) if e[0]<=c.f); f0,(src,lk),fx=E[j]; L_=(E[j+1][0] if j+1<len(E) else TEKEND)-f0; c2=copy.copy(c); c2.f0=f0; c2.i=c.f-f0; c2.L=L_; c2.v=(c2.i+.5)/L_; c2.r=rng(f0,77 if left else 78); im=LOOK[lk](src(c2)[...,:3],c2)
    for q in fx: im=q(im,c2)
    h_=W//2; x0=(W-h_)//2; return im[:,x0:x0+(h_ if left else W-h_)]
def duo(c): return np.concatenate([half(LE,c,True),half(RE,c,False)],1).astype(F)
for b in range(16,24):
    for f in CB[b]: P[f]=s(duo,"id")
for f_,_ in SH:
    if f_<barf(2) or f_>=barf(32): P[f_]=None
miss=[f for f,_ in SH if f not in P]; assert not miss,("素材の無いカット",miss[:20])
odd=sorted(set(P)-{f for f,_ in SH}); assert not odd,("カットの頭でないコマ番号",odd[:20])
def shot(k): return P[SH[k][0]]
if __name__=="__main__": print("素材あり",sum(x_ is not None for x_ in P.values()),"/",len(P)," 左",len(LE),"右",len(RE),print_," 数え終わり",[(bar(SH[k][0]),cnt(k)) for k in KS if SH[k][0]==CB[bar(SH[k][0])][-1]])
