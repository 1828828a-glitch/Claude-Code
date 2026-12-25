"""曲Aの編集表。crack_MV.mp3。小節の文字譜（score_a.PAT）に、素材を順に割り当てる"""
import os; os.environ.setdefault("SCORE","score_a")
from mcore import *
_src=open(C+"film/edl.py").read(); _src=_src[_src.index("s=Shot; E={}"):_src.index("for b in E:\n    n=len")]
TOP={}; exec(compile(_src,"edl.py","exec"),globals()); B0=E; TOP={}                                  # 自作曲版の小節ごとの素材（B0）を部品として使う
P={}
def bk(b,*items):
    """小節 b のマスに素材を入れる。1マス1ショット、連打のマスにはリスト"""
    cs=[c for c in CELLS if c[0]==b]; assert len(cs)==len(items),(b,"マス",len(cs),"素材",len(items)); 
    for (_,t_,fs),it in zip(cs,items):
        L_=it if isinstance(it,list) else [it]; assert len(L_)>=len(fs) or t_=="x",(b,t_,len(fs),len(L_))
        for f,q in zip(fs,L_): P[f]=q
Q=lambda n,lk="hc",z=1.3,vz=.03,ov=(),fx=(),**k:s(A(n,z,vz,**k),lk,ov,fx)
O_=lambda n,lk,R=.44:s(o(n,R=R),lk)
# 人が入らないように寄せたもの。作業員の横に上がる炎と、写真2枚。寄り方を変えたら目で確かめる
FLAME=lambda sp=1.:v("hands2_311",.5,sp,z=2.1,fx=.76,fy=.55)
CROP={18:lambda l:s(a(18,fx=.26,fy=.76,z=2.,vz=.05),l),401:lambda l:s(a(401,fx=.66,fy=.42,z=1.9,vz=.05),l)}
def qs(ns,lks,z=1.3,vz=.04): return [Q(n,lks[i%len(lks)],z if not isinstance(z,(list,tuple)) else z[i%len(z)],vz) for i,n in enumerate(ns)]
def hs_(n,yaw,lk="dk",ex=1.,p_=-3,fov=80,vz=.003,fx=()): return s(h(n,yaw,p_,fov,0.,ex,z=1.02,vz=vz),lk,(),fx)
def beat(k=.055,R_=.5): return lambda q,c:bulge(q,-k*KE[c.f]*1.6-k*.7*SL[c.f],.5,.5,R_)
def near(k,z=1.,vz=0.,fx=.5,fy=.5): 
    def q(c): led("cg:near",c); return fl(place(cg("near",int(k)),fx,fy,z=z*(1+vz)**c.i))
    return q
# ───────── 序（2〜11小節）
e2=B0[2]
bk(2,s(t(8,z=1.02,vz=.0012),"dk"))
bk(3,s(g("hand",0,.22,z=1.32,vz=.003,fy=.47),"dkr",fx=beat(.03)),s(eye(0,.0,z=1.06,mode="ec"),"dk"))
bk(4,s(a(201,fx=.5,fy=.09,z=1.75,vz=.004,big=True),"xk",fx=beat(.05)),s(g("big",0,1.,z=1.08,vz=.004),"dkr",fx=beat(.05)))
bk(5,s(g("arm",0,.55,z=1.06,vz=.004,jit=.25),"dkr",fx=beat(.07)),s(g("skin",0,.55,z=1.1,vz=.004),"dkr",fx=beat(.07)))
bk(6,s(t(15,z=1.04,vz=.003),"dk",fx=beat(.04)),s(o(486,R=lambda c:.20+.010*c.i,spin=0),"dkr"),s(v("SoFIE_GEL",5.,1.,z=1.12,vz=.02,fy=.48),"v5"))
bk(7,s(eye(3,.8,R=lambda c:.16+.016*c.i),"dkr"),s(o(437,R=lambda c:.24+.016*c.i,spin=0),"b5",fx=beat(.05)),s(g("hand",4,.5,z=2.1,fx=.43,fy=.33),"b5"),s(g("big",19,.4,z=1.7),"bc",fx=beat(.05)))
bk(8,hs_("debris_basement_corridor",120,"dk",2.1,vz=.012,fx=[beat(.08)]),Q(1325,"dkr",1.15,.006),s(g("hand",7,.4,z=1.7,fx=.45,fy=.38),"dkr",fx=beat(.06)),s(t(16,z=1.05,vz=.006),"dk"),s(eye(6,1.,R=lambda c:.22+.02*c.i),"b5"),s(v("KSC_ART_II",50.,1.,z=1.9,fx=.465,fy=.42),"dkr"))
bk(9,s(g("arm",5,1.,z=1.15,jit=.4),"dkr",fx=beat(.08)),s(o(481,R=lambda c:.26+.02*c.i),"dkr"),s(t(22,z=1.08,vz=.008),"dk"),s(v("hands3_295",.3,1.5),"b5",fx=beat(.06)),s(a(117,fx=.27,fy=.5,z=1.7,vz=.02),"ln"),s(g("skin",7,1.,z=1.1,vz=.012),"b5"),
 s(eye(12,1.2,R=lambda c:.26+.025*c.i),"b5"),s(t(12,z=1.1,vz=.01),"dkr"),Q(1324,"xk",1.2),s(v("Artemis_I_L",58.,1.,z=1.7,fx=.49,fy=.55),"b5"))
bk(10,s(v("KSC_ART_II",57.,1.5,z=1.8,fx=.465,fy=.38),"b5",fx=[beat(.09),fr(.006)]),s(g("hand",9,.8,z=1.35),"b5",fx=beat(.07)),s(a(668,z=1.5,vz=.05),"hc"),s(eye(16,1.5,R=lambda c:.30+.03*c.i),"ey"),s(t(19,z=1.1,vz=.012),"dkr"),
 s(g("big",19,1.,z=1.2,vz=.02),"bc",fx=fr(.008)),s(a(675,z=1.4,vz=.05),"xk"),s(v("moon_1000",.5,2.,z=1.2),"b5",fx=beat(.09)),s(g("arm",9,1.2,z=1.12,jit=.7),"cg"),s(a(399,fx=.60,fy=.45,z=1.2,vz=.02),"b5"),s(v("teapot_1277",.5,2.,z=1.2),"xk"))
bk(11,s(v("moon_1000",3.,1.8,z=1.25),"b5",fx=[ffl(1.,1.),fr(.01),fsk(10)]),s(eye(20,2.,R=lambda c:.30+.03*c.i),"ey"),s(g("hand",12,1.,z=1.3),"cg"),s(o(563,R=lambda c:.36+.03*c.i),"raw"),s(g("big",20,1.,z=1.25,vz=.03),"bc",fx=fr(.01)),
 s(v("MSFC_NG",121.,1.,z=1.25),"hot",fx=fsk(12)),s(a(670,z=1.4,vz=.05),"hc"),s(t(14,z=1.15,vz=.02),"b5"),s(o(281,R=lambda c:.4+.03*c.i),"b5"),s(v("ivy_2571",.4,1.5,z=1.3),"xr"),
 [s(eye(28,1.,R=.5),"eh"),s(a(97,fy=.27,z=1.5),"xw"),s(g("arm",12,1.,z=1.3,jit=1.),"nac"),s(o(486,R=.55),"neg"),s(a(671,z=1.4),"xw"),s(g("hand",13,1.,z=1.5),"nvi"),s(black,"id",nohole=True),s(black,"id",nohole=True)])
# ───────── HIT1：風（12〜18小節）
q5=B0[5]; bk(12,*q5[:10])
q6=B0[6]; bk(13,q6[0],q6[1],q6[2],q6[3],q6[4],q6[5],q6[6],q6[8],q6[9],[q6[10],q6[7],q6[11],q6[12],s(o(1427,R=.42),"xr"),q6[13],q6[14],q6[15]])
q7=B0[7]; _rk=lambda n,l,i:Q(n,l,1.5+.06*i,.05,rot=-14+9*i%31)
bk(14,q7[0],q7[1],q7[2],q7[9],q7[10],q7[11],q7[12],q7[13],q7[14],[_rk(n,l,i) for i,(n,l) in enumerate(zip((193,181,177,199,665,202,179,194,663,201,197,667,195),("hc","neg","bl","hot","nac","hc","xr","b5","nvi","hot","neg","hc","wl")))])
q8=B0[8]; bk(15,q8[0],q8[2],q8[3],q8[4],q8[6],q8[7:9]+q8[9:15],q8[1],q8[15],q8[16],q8[17])
q9=B0[9]; bk(16,q9[0],q9[1],q9[2],[q9[3],q9[5],q9[6],q9[8]],q9[7],q9[10],q9[11],[q9[12],q9[13],q9[4],q9[14],Q(1084,"neg",1.2),q9[9],q9[15]])
q10=B0[10]; bk(17,*q10[:8],q10[8:24])
q11,q12=B0[11],B0[12]; bk(18,q11[:16],q11[16:26]+q12[:10],q12[-1])
# 風の区間は自作曲版と重ならないように、空と風洞と落下の素材へ差し替える（ショット番号で指定）
WIND={76:Q(398,"hot",1.2),78:O_(409,"hx"),80:O_(1408,"b5"),81:Q(217,"nac",1.2),82:Q(847,"raw",1.2),83:Q(1432,"xk",1.2),85:Q(1404,"b5",1.3),86:Q(859,"raw",1.2),98:Q(211,"xr",1.2),100:Q(1429,"neg",1.3),102:Q(572,"hot",1.3),104:Q(1430,"b5",1.3),106:Q(212,"nac",1.2),108:Q(1437,"hx",1.3),
 110:Q(400,"b5",1.15),115:Q(1407,"nac",1.2),122:O_(410,"neg"),123:Q(204,"hot",1.2),129:Q(59,"neg",1.3),130:Q(83,"hot",1.2),132:Q(581,"red",1.2),133:Q(232,"xk",1.2),136:Q(233,"nvi",1.2),138:Q(860,"raw",1.2),142:Q(75,"xr",1.3),143:O_(412,"neg"),
 174:O_(410,"hx"),176:Q(1428,"hot",1.2),182:Q(241,"nac",1.2),184:Q(212,"red",1.4),186:Q(1405,"xk",1.2),188:Q(405,"hot",1.2),190:Q(1435,"raw",1.4),192:Q(580,"neg",1.3),194:Q(853,"raw",1.2),196:Q(1439,"hc",1.2),198:Q(568,"xa",1.2),201:Q(566,"raw",1.1),203:Q(407,"b5",1.2)}
WIND.update({84:O_(1427,"b5"),99:Q(177,"nac",1.4)})
for k_,q_ in WIND.items(): assert SH[k_][0] in P; P[SH[k_][0]]=q_
# ───────── VOID1（19小節）と監視（20〜27小節）は空虚として描く。ここには番号だけを置く
for b_ in range(19,28):
    for c_ in CELLS:
        if c_[0]==b_: P[c_[2][0]]=None
# ───────── HIT2：地震（28〜35小節）
def up(k,lk): return s(t(k,z=1.14,vz=.01,fx=.562,fy=.195),lk)
UPS=[up(k,l) for k,l in zip((10,11,12,13,14,16,17,18,19,20,21,22,23,24,25,26),("b5","raw","a5","v5","raw","nac","red","v5","hot","a5","nvi","raw","vi","bl","ac","b5"))]
q16,q17,q18,q19,q20,q21=[B0[i] for i in range(16,22)]
MV=lambda *r:s(v(*r),"hc")
bk(28,q16[0],q16[1],UPS[0:4],q16[3],s(x("cracked_concrete_D",z=1.3),"ln",("screen",FLAME(),"hot",.7)),q16[6])
bk(29,[q16[8],q16[9],q16[10],q16[11]],q17[0],q18[0],[Q(686,"nac"),Q(683,"hc")],UPS[4:8],q17[2],q17[1],q16[7],q17[5],q18[2])
bk(30,[q17[4],q17[6],q17[7],Q(243,"a5")],q17[3],s(city(2,1.6,v("ivy_2455",.6,1.2,z=1.2),"hot"),"id",fx=[fr(.008)]),UPS[8:16],s(v("MSFC_BLDG_4200",113.,2.,z=1.25),"nac",fx=fr(.01)),q17[12],q21[2],q18[3])
bk(31,s(v("quake_181",1.2,2.,z=1.15),"neg",fx=fcr(31,6,15.,.4,1.,.5,.45)),[Q(893,"nac"),Q(906,"v5")],[q21[0],q21[1],q21[3],q21[4]],Q(1417,"xa",1.4),s(g("nave",4,1.),"hc"),q18[5],[q18[8],q18[9],q18[10],q18[11],q18[12],q18[13],q17[8],q17[9]],q18[4],[Q(692,"vi"),Q(679,"bl")],s(v("MSFC_Demolition",22.5,1.5,z=1.25),"a5",fx=[frp(g("oph",14,1.,z=1.2),"hc",20,260,seed=17,ang=74)]),q18[6],
 [q21[6],q21[7],q21[9],q21[10],q21[12],Q(414,"nac",1.25),Q(772,"si"),Q(785,"nac")],s(v("MSFC_2020",60.,3.,z=1.2),"a5",fx=fr(.01)),q21[5])
bk(32,[Q(1420,"ac",1.3),Q(1422,"xk",1.2),Q(1426,"nac",1.2),Q(1423,"xr",1.2)],q19[0],[Q(583,"nac",1.2),Q(585,"hc",1.2),Q(582,"vi",1.2),Q(586,"neg",1.2)],q19[7],q17[11],[q19[1],q19[2],q19[3],q19[5]],s(t(6,z=1.15,fx=.594,fy=.135,vz=.01),"red"),[UPS[1],UPS[9]],q17[14],[q17[13],q17[16],q17[18],q17[19]],
 s(city(16,1.8,o(861,R=.7),"raw"),"id",fx=fr(.012)),Q(790,"v5",1.25),[q21[14],q21[15],q21[16],q21[17]],q21[8])
bk(33,[q19[9],q19[10],q19[11],q19[12]],q19[7],s(g("oph",22,1.,z=1.3),"b5"),[Q(1395,"xa"),Q(1396,"nac"),s(a(1398,fx=.38,fy=.43,z=1.7),"si"),Q(416,"nac")],s(g("oph",26,1.,z=1.5),"hc"),[q19[4],q19[6]],s(a(658,z=1.35,vz=.05),"h5"),[q19[13],q21[18],q21[19],q21[20],q21[21],q21[22],q21[23],q21[2]],s(o(549,R=.45),"hc"),q18[7],s(g("oph",32,1.,z=1.2),"nvi"))
bk(34,[UPS[2],q20[16],UPS[11],q20[18],UPS[13],q20[19],UPS[6],UPS[14]],[Q(766,"nac"),Q(684,"xa"),Q(687,"hc"),Q(421,"vi")],[Q(424,"a5"),Q(419,"neg")],[Q(778,"nac"),Q(887,"v5"),Q(776,"xa"),Q(870,"ac"),Q(775,"hc"),Q(909,"vi"),Q(311,"nac"),Q(872,"b5")],q21[11],s(v("quake_88",1.5,2.,z=1.3),"xa",fx=fsk(24)),[UPS[0],UPS[5],UPS[7],UPS[10]],
 s(p(340,.05,.08,fx=.5,fy=.5),"nvi"),[Q(631,"nac"),Q(633,"hc")],[Q(299,"neg"),Q(308,"nac"),Q(310,"lg"),Q(336,"hc")],[Q(1418,"xk",1.3),Q(1419,"nac",1.3)])
bk(35,q21[24],[Q(414,"xa"),Q(427,"nac")],[UPS[3],Q(745,"nac"),UPS[12],Q(744,"xr"),UPS[15],Q(361,"lg"),UPS[8]],s(city(28,1.2,v("teapot_1174",2.8,1.4,z=1.3),"bl"),"id",fx=[fr(.012),lambda q,c:tear(q,c.f,.5)]),s(eye(30,1.,R=.42),"a5"),
 [s(eye(34+j,1.,R=.44+.028*j),("ac","nac","v5","xa","hx")[j%5]) if j%2==0 else (UPS+q21)[(j*5)%16+(0 if j%3 else 16)] for j in range(17)],s(eye(44,1.,R=.95),"hx"),None)
# ───────── HIT3：火（36〜43小節）
q26,q27,q28,q29,q30=[B0[i] for i in range(26,31)]
bk(36,*q26[:2],s(FLAME(1.5),"hot"),*q26[3:7],q26[7],q26[8],q26[9],q26[10],q26[11])
FIRE=lambda n,l,**k:Q(n,l,1.3,.05,**k)
bk(37,q26[12],q26[13],q26[14],q26[15],q26[16],q26[17],[q26[18],s(v("moon_1078",1.,3.,z=1.2),"hot"),s(v("hands2_34",.5,3.,z=1.2),"hx"),s(v("house_309",3.5,3.,z=1.2),"bl")],s(v("moon_1019",1.6,2.,z=1.2),"hot"),s(v("green_817",4.,2.,z=1.15),"b5"),s(v("house_550",1.2,2.,z=1.3),"bl"),
 s(v("ivy_3413",3.,1.5,z=1.2),"hot"),s(v("GSFC_20150501",52.,3.,z=1.2),"raw"),s(v("snapper_408",1.8,1.,z=1.2),"b5"),[s(v("MSFC_NG",131.,1.,z=1.4),"neg"),s(v("GSFC_20170403",48.,3.,z=1.2),"raw"),s(v("2_minutes",15.,2.,z=1.2),"hot"),s(v("2_minutes",134.,2.,z=1.2),"hx")])
_h=lambda x_:s(x_.b,x_.lk,x_.ov,[holy("HOLY",500.)])
bk(38,_h(q27[0]),q27[1],_h(q27[9]),q27[2],_h(q27[18]),q27[4],[q27[3],q27[5],q27[6],q27[7],q27[8],q27[10],q27[11],q27[12],q27[13],q27[14],q27[15],q27[17],q27[20],q27[22]],_h(s(v("KSC_ART_II",62.,1.,z=1.8,fx=.46,fy=.38),"hot")),q27[16],_h(s(v("teapot_1739",2.,2.,z=1.2),"bl")),q27[19])
FLY=[(1,"b5"),(6,"neg"),(7,"hc"),(10,"xr"),(11,"nac"),(13,"b5"),(15,"hot"),(18,"neg"),(21,"xw"),(375,"b5"),(379,"hot"),(383,"xr"),(385,"neg"),(388,"b5"),(394,"hot"),(401,"wl")]
HOR=[(1098,"lw"),(1107,"neg"),(1109,"xr"),(1114,"bx"),(1117,"ln"),(1120,"hx"),(1126,"xw"),(1129,"bx")]
bk(39,[CROP[n](l) if n in CROP else Q(n,l,1.25,.05) for n,l in FLY],s(v("Subscale",44.,1.,z=1.3),"hot"),s(v("moon_1333",1.,2.,z=1.2),"hx"),s(v("ivy_2647",1.,2.,z=1.3),"xr"),s(g("oph",24,1.,z=1.2),"hot"),qs([n for n,_ in HOR],[l for _,l in HOR],1.35,.05))
bk(40,q28[0],q28[1],q28[2],q28[3],[q28[i] for i in (4,10,5,11,6,12,7,13,8,14,9,15,16,17)])
AST=[(550,"raw"),(554,"hot"),(557,"raw"),(560,"neg"),(567,"hot"),(571,"raw"),(844,"hot"),(852,"raw"),(858,"hx"),(1434,"raw"),(1436,"hot"),(1442,"hot"),(1448,"raw")]
bk(41,q28[18],q28[19],q28[20],q28[21],[s(o(4,R=.4),"hot"),s(o(172,R=.45),"b5"),s(o(5,R=.42),"neg"),s(o(173,R=.5),"hot"),Q(377,"hx"),Q(404,"wl"),Q(746,"hot"),Q(751,"hx")],s(poly([4,5,172,173,563,561,565,1427,266,187],5,3),"hot"),s(g("oph",36,1.,z=1.25),"hot"),q28[22],s(poly([1098,1107,1109,1114,1117,1120,1126,1129,320,322,348,360],6,4),"hx"),qs([n for n,_ in AST],[l for _,l in AST],1.3,.04))
bk(42,q29[:27],q29[27:36]+[Q(n,l,1.3) for n,l in ((1108,"hx"),(1121,"wl"),(1030,"hot"),(1141,"hx"),(323,"wl"),(328,"hot"),(1138,"wl"))])
bk(43,q30[:24]+[Q(1171,"wl",1.2),Q(1142,"wl",1.2),Q(1150,"wl",1.2)],q30[24])
for f_ in [f for f,_ in SH]:
    if f_>=barf(44) or f_<barf(2): P[f_]=None
miss=[f for f,_ in SH if f not in P]; assert not miss,("素材の無いカット",miss[:20])
odd=sorted(set(P)-{f for f,_ in SH}); assert not odd,("カットの頭でないコマ番号",odd[:20])
def shot(k): return P[SH[k][0]]
# 画面に重ねる文字。(開始, 長さ, 効果)
def word(b,q,n,w,**k): TOP[barf(b,q)]=(w,n,tx(w,**k))
for (b_,q_),w_,fit_ in zip([(33,2),(33,3),(33,4),(33,6),(33,8),(33,10)],("LO,","THIS","HATH","TOUCHED","THY","LIPS"),(.40,.8,.86,.9,.46,.8)): word(b_,q_,{"LIPS":7}.get(w_,3 if q_!=4 else 4),w_,font="gp",fit=fit_,sy=1.25,mode="diff")
if __name__=="__main__": SONG.report(); print("素材あり",sum(v is not None for v in P.values()),"/",len(P))
