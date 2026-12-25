"""曲Aの仕上げ。93秒、135BPM。風、地震、火、そして静寂"""
from edl_a import *
import mcore as M
G.RAWD=C+f"out/raw_a_{RES:g}/"; os.makedirs(G.RAWD,exist_ok=True); G.SHOT=shot
SD={n:(a_,b_) for n,a_,b_ in SEC}; SW=barf(43,8)                                                    # 最後の「呑み込み」が始まるコマ
G.HITS=[(*SD["HIT1"],0),(*SD["HIT2"],1),(SD["HIT3"][0],SD["HIT3"][1]-3,2)]; G.ROOMF=[SD["VOID1"][0],SD["SEE"][0],SD["VOID3"][0]]
ROOMS=("PRO","HIT1","HIT2","HIT3")
@lru(3)
def room(i): return ash(lc(fl(place(empty() if i==2 else st(0),z=1.)),.7))
G.ROOM=room
# 近づいてくる像。音が抜けるたびに一歩。最後の一歩は VOID2
GS=sorted({int(v) for v in GAP[:N] if v>=0})
NEAR={g_:round(26*(i/(len(GS)-1))**.92) for i,g_ in enumerate(GS)}
SAY="AND AFTER THE WIND AN EARTHQUAKE BUT THE LORD WAS NOT IN THE EARTHQUAKE".lower().replace("lord","LORD").split()
_gl={g_:int(sum(1 for v in GAP[:N] if v==g_)) for g_ in GS}
def words():
    """無音のあいだだけ、一語ずつ文が進む。文が終わると、終わりの4語だけがもう一度くり返される"""
    k=len(GS); return {g_:(SAY+SAY[-4:])[max(0,i-(k-18))] if i>=k-18 else None for i,g_ in enumerate(GS)}
WORD=words()
@lru(4)
def nearstill(k): return ash(lc(near(k)(Cx(0,0)),.55),con=1.06,gain=.96)
@lru(2)
def nearvz(k,z):
    q=nearstill(k); w_,h_=max(2,round(W*z)),max(2,round(H*z)); r=cv2.resize(q,(w_,h_),interpolation=cv2.INTER_AREA); x_,y_=(W-w_)//2,(H-h_)//2; return cv2.copyMakeBorder(r,y_,H-h_-y_,x_,W-w_-x_,cv2.BORDER_REPLICATE)
def nk(f):
    """いま像がどこまで来ているか"""
    k=0
    for g_ in GS:
        if g_<=f: k=NEAR[g_]
    return k
def hroom(i,z,f):
    if i!=1: return voidstill(i,z)
    k=nk(f); return nearstill(k) if z>=.999 else nearvz(k,round(z,3))
def holer(f):
    """瞳孔の半径（画面の高さ比）。小節ごとに散大し、最後に画面を呑む"""
    i=hitno(f)
    if i is None: return 0.
    a_,b_,_=G.HITS[i]; p_=(f-a_)/(b_-a_); nb_=(b_-a_)/53.333; st_=math.floor(p_*nb_)/nb_; r=[.016,.020,.028][i]*math.exp(math.log([9.,7.5,6.6][i])*(.6*st_+.4*p_))*(1+.17*KE[f]); n=[13,12,b_-SW][i]
    q=clamp((f-(b_-n))/(n-1)); return r+(1.12-r)*q**(2.6 if i<2 else 3.) if q>0 else r
def hole(im,f):
    i=hitno(f); r=holer(f)
    return im if r<=0 else disc(im,hroom(i,min(1.,max(2.3*r,.02)) if r<.44 else 1.,f),r)
CN=[veins(701,.5,.5,n=7,ln=1500,wd=5.,br=.30),veins(733,.5,.5,n=8,ln=1600,wd=6.,br=.34),veins(761,.5,.5,n=9,ln=1700,wd=6.5,br=.36)]
def netcrack(im,f):
    """画面そのもののひび。瞳孔から外へ伸び、中には静かな部屋が見える"""
    i=hitno(f); a_,b_,_=G.HITS[i]; p_=(f-a_)/(b_-a_); m=crackmask(CN[i],.10+.95*p_**.8,.42+.65*p_); rm=hroom(i,1.,f); im=refr(im,m,9.); u=(max(1,int(2.2*S)),max(1,int(1.6*S)))
    dk=np.clip(np.roll(m,u,(0,1))-m,0,1); im=im*(1-.75*dk)[...,None]; return im*(1-m)[...,None]+(rm*1.06+.06)*m[...,None]
GE={barf(12):dict(prev=barf(11,14)-1,seed=101,cx=.45,cy=.36,sp=17,rate=2.3,dur=9),barf(14):dict(rate=2.,dur=13,seed=102,cx=.5,cy=.42,sp=13),barf(16,8):dict(rate=2.2,dur=11,seed=103,cx=.52,cy=.5,sp=19),barf(18):dict(rate=2.6,dur=8,seed=104,cx=.4,cy=.55,sp=17),
 barf(28):dict(seed=105,cx=.5,cy=.5,sp=21,spread=760,rate=1.7,dur=8),barf(30):dict(rate=2.2,dur=8,seed=106,cx=.36,cy=.55,sp=13),barf(32,3):dict(rate=2.6,dur=7,seed=107,cx=.62,cy=.4,sp=17),barf(34,3):dict(rate=2.6,dur=8,seed=108,cx=.47,cy=.45,sp=15),
 barf(36):dict(seed=109,cx=.505,cy=.36,sp=25,spread=880,rate=1.25,dur=15),barf(38):dict(rate=2.3,dur=10,seed=110,cx=.5,cy=.5,sp=15),barf(40):dict(rate=1.7,dur=15,seed=111,cx=.44,cy=.55,sp=15),barf(41):dict(rate=2.5,dur=8,seed=112,cx=.55,cy=.45,sp=17)}
G.BURNS=[(barf(12)+10,barf(12)+18,22,.5),(barf(16,8)+3,barf(16,12)+4,18,.45),(barf(37,6)+1,barf(37,9),18,.42),(barf(40)+8,barf(40,4),16,.42)]
EXF={36:(1.30,.72,.85),37:(1.24,.72,.85),38:(1.22,.72,.8),39:(1.16,.70,.85),40:(1.12,.68,.9),41:(1.10,.68,.95),42:(1.05,.67,1.0),43:(1.,.66,1.05)}
HOT_=set(range(18,19))|{42,43}
def prev_im(f):
    """ガラスとして割れる、直前の1コマ"""
    n=section(f)[0]
    return raw(f) if hitno(f) is not None or n=="PRO" else nearstill(27) if n=="VOID2" else np.clip(see(f)[0],0,1.4) if n=="SEE" else np.zeros((H,W,3),F)
def hitframe(f,save=True):
    k=KOF[f]; s_=shot(k); c=Cx(k,f); im=raw(f); i=hitno(f)
    if c.b in(17,18,42,43) or c.L==1:
        q=f-1
        if q in KOF and hitno(q)==i and P[SH[KOF[q]][0]] is not None: pv=raw(q); pv=cv2.warpAffine(pv,aff(W,H,.5,.5,W/2,H/2,1.03),(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); im=np.maximum(im,pv*.42)
    for g0,kw in GE.items():
        if g0<=f<g0+kw['dur']: kw=dict(kw); kw.pop('dur'); rt=kw.pop('rate',1.15); im=shatter(prev_im(kw.pop("prev",g0-1)),im,(f-g0)/30*rt+.035,**kw,push=.8,spin=3.,delay=.13,glint=3.,shadow=.7)
    for t0,(w_,n_,q_) in TOP.items():
        if t0<=f<t0+n_: im=q_(im,c)
    txt=any(getattr(x_,'txt',0) for x_ in s_.fx) or any(t0<=f<t0+v_[1] for t0,v_ in TOP.items())
    if i is not None:
        if not any(g0-1<=f<g0+kw['dur'] for g0,kw in GE.items()) and c.L>1 and rng(c.k,87).random()<[.14,.22,.15][i] and not txt: im=moshin(im,f,c)
        im=burnin(im,f)
    if save: rawsave(im,f)
    if i is None: return prof(im,f,c)
    im,r=kickshake(im,f)
    if f in SONG.snf and c.b>13 and not txt and r.random()<.5: im=grade(inv(im),str(r.choice(['ACID','VIO','HOT'])),.86,1.15,1.05)
    ph=c.p; im=damage(im,f,c,[.20,.32,.30][i]*(.4 if txt else 1.))
    ex,bt,bk_=EXF.get(c.b,(1.,[.70,.74,.60][i],[.95,.8,1.25][i])); im=bloom(np.maximum(im,0)**ex if ex!=1. else im,bt,bk_,24,(.40,.62,1.)); wt=ss(.82,1.,ph) if i in(0,2) else 0.
    if wt: im=im*(1+.45*wt)+.10*wt
    if r.random()<.5: im=scratches(im,f,.55)
    if SW+5<=f<SW+20: im=np.clip(im,0,1)*1.45; m_=oword("HOLE",500.,r=round(holer(f),4)); im=im*(1-m_[...,None])+m_[...,None]*np.array([.03,.02,.16],F)
    im=netcrack(im,f); im=hole(im,f)
    return finish(im,f,k1=.042+.008*i,k2=.032,kc=.012,vig=.10,con=1.05,sat=[1.05,1.08,1.05][i])
# ───────── 音が抜けるあいだ：部屋が画面を占め、瞳孔の中に高揚が凍りつく
def gapframe(f):
    g_=int(GAP[f]); k=NEAR[g_]; im=nearstill(k).copy(); r=holer(g_-1); fz_=raw(g_-1) if hitno(g_-1)==1 else raw(barf(28)); R_=max(.055,r*.9)
    q=cv2.resize(np.clip(fz_,0,1.3),(max(2,int(W*R_*2.1)),max(2,int(H*R_*2.1))),interpolation=cv2.INTER_AREA); hh,ww=q.shape[:2]; Y_,X_=(H-hh)//2,(W-ww)//2; I=np.zeros((H,W,3),F); y0,x0=max(0,Y_),max(0,X_); I[y0:Y_+hh,x0:X_+ww]=q[y0-Y_:y0-Y_+H,x0-X_:x0-X_+W]
    a_,b_,_=G.HITS[1]; p_=(g_-a_)/(b_-a_); m=crackmask(CN[1],.10+.95*p_**.8,(.42+.65*p_)*.8); im=im*(1-.35*blur(m,9))[...,None]; im=im*(1-m)[...,None]+np.clip(fz_,0,1.2)*m[...,None]
    im=disc(im,I*1.05,R_,rim=.6,sh=.55); d,_=polar(); im=im*(1-np.clip((d-.40)*.9,0,.75))[...,None]
    w_=WORD.get(g_)
    if w_: im=tx(w_,font="fell",px=62,X=.5,Y=.875,**TXV)(im,Cx(KOF[f],f))
    return finish(im,g_,k1=.030,k2=.040,kc=.006,vig=.30,con=1.02,sat=.85,crush=40)                      # 粒子も凍り始めのまま動かない
# ───────── 序
VP=veins(911,.47,.40,n=6,ln=1250,wd=3.6,br=.36,jit=.3)
PT=[("And he said, Go forth,",.845,2,3,3,14),("and stand upon the mount",.905,2,8,3,14),("And, behold,",.845,4,2,5,14),("the LORD passed by,",.905,4,8,5,14),("and a great and strong wind",.845,7,0,8,14),("rent the mountains,",.905,7,8,8,14)]
def notes(f):
    """アルペジオの16分音符ごとに、ひびが1節ずつ伸びる。伸びた瞬間だけ速い"""
    q=(f/30-SONG.T0)/SONG.s16-32; n=math.floor(q); return max(0.,(n+min(1.,(q-n)*2.4))/160)
def prof(im,f,c):
    if P[c.f0].b is black: return np.zeros((H,W,3),np.uint8)
    p_=(f-SD["PRO"][0])/(SD["PRO"][1]-SD["PRO"][0]); im=im*(.34+.66*flick(f)); im=kickshake(im,f,.35+.5*p_)[0]; g_=.04+.86*notes(f)**1.25; m=crackmask(VP,g_,.38+.75*p_)
    if p_>.30:                                                                                       # ひびの奥で、これから来る嵐がもう始まっている
        q=rawload(G.HITS[0][0]+16+int((f*2)%330)); B_=np.zeros((H,W,3),F)+.75 if q is None else q; im=refr(im,m,10.+8*p_); im=im*(1-m)[...,None]+(B_*1.25+.10)*m[...,None]; im=im+blur(m,15)[...,None]*np.array([.12,.17,.45],F)*(.25+.8*p_)
    else: im=refr(im,m,9.); im=im*(1-m*.85)[...,None]+m[...,None]*np.array([.40,.44,.46],F)*.85
    im=bloom(im,.62,.42+.3*p_,30,(.6,.7,1.)); im=im*(1+.9*SL[f]*(c.b<11)); im=scratches(im,f,.4) if rng(f,2).random()<.35 else im
    if c.b>=11: im=damage(im,f,c,.22)
    for t_,Y,a0,a1,b0,b1 in PT:
        a_,b_=barf(a0,a1),barf(b0,b1); e=ss(a_-1,a_+4,f)*(1-ss(b_-5,b_,f))
        if e>0 and spot(c)!="4-1": im=cap(im,t_,Y,e,c)                        # 4小節の1番目は論文の紙面。活字とぶつかるので刷らない
    return finish(im,f,k1=.050,k2=.040,kc=.010,vig=.72-.35*p_,con=1.05,sat=.9+.1*p_)
# ───────── 警告のカード
WV=veins(313,.618,.355,ang=24,ln=900,n=3,br=.4,wd=3.2,jit=.35)
@lru(1)
def _card():
    n=cv2.resize(fbm(77,6,6),(W,H)); im=np.empty((H,W,3),F); im[:]=np.array([.066,.072,.074],F); im+=n[...,None]*.007; c=Cx(0,0); T=dict(mode="set",col=(.86,.85,.80))
    im=tx("There shall no man see me, and live.",font="fell",px=84,X=.5,Y=.365,**T)(im,c); im=tx("EXODUS XXXIII. 20",font="fell",px=30,X=.5,Y=.452,track=.22,mode="set",col=(.62,.61,.57))(im,c)
    im=tx("激しい光の点滅が続きます。光に敏感な方は見ないでください。",font="dot",px=38,X=.5,Y=.645,mode="set",col=(.95,.30,.22))(im,c); im=tx("WARNING: THIS FILM CONTAINS INTENSE STROBING LIGHT.",font="vt",px=44,X=.5,Y=.715,mode="set",col=(.80,.79,.75),track=.03)(im,c); return im
def cardframe(f):
    a_,b_=SD["CARD"]; n=f-a_; im=_card()*(1+2.2*math.exp(-n/2.6)); m=crackmask(WV,ss(48,b_-a_,n)*.95,.7)
    if m.max()>0: im=refr(im,m,8.); im=im+m[...,None]*np.array([.80,.94,1.],F)*(.5+.7*ss(60,b_-a_,n))
    if n<26: im=bloom(im,.6,.9,20)
    return finish(scratches(im,f,.35) if rng(f,2).random()<.5 else im,f,k1=.05,k2=.045,kc=.01,vig=.55)
# ───────── 空虚1
V1=veins(411,.66,.02,ang=112,ln=1500,n=1,br=.26,wd=4.2,jit=.24)
def void1(f):
    a_,b_=SD["VOID1"]; n=f-a_; j=f-SH[KOF[f]][0]; k=KOF[f]-KOF[a_]; im=[plate(0,1.0+.0003*j),plate(3,1.55+.0010*j,.62,.30),plate(2,1.04+.0008*j,.52,.55)][k]
    im=ash(lc(im,.7))*(.6+.4*flick(f)); im=recede(im,n); im=after(im,G.HITS[0][1]-12,n); im=haircrack(im,f,hitloop(0,f),V1,.12+.98*ss(4,44,n),.62*(1+.6*ss(20,b_-a_,n)),light=.55+.45*ss(0,40,n))
    e=fadein(f,a_+9,a_+15,b_-7,b_-2)
    if e>0: im=tx("but the LORD was not in the wind",font="fell",px=48,X=.5,Y=.885,k=e*.95,**TXV)(im,Cx(KOF[f],f))
    return finish(im,a_+hold(n),k1=.036,k2=.044,kc=.008,vig=.30,con=1.05,sat=.9,crush=44)
# ───────── 監視：灰色の場所が、キックのたびに1本の裂け目で蹴り開けられる
H_=lambda n,y,p_,fov,ex,cam,**k:("h",n,y,p_,fov,ex,cam,k)
T_=lambda k,cam,z=1.05:("t",k,z,cam)
I_=lambda n,cam,z=1.2:("i",n,z,cam)
SEEB=[H_("birbeck_street_underpass",20,-4,92,6.0,"CAM 04"),T_(10,"CAM 04"), H_("metro_vijzelgracht",20,-6,95,.8,"CAM 11"),H_("parking_garage",60,-6,96,5.8,"CAM 07"), T_(12,"CAM 07"),I_(779,"CAM 09"),H_("hospital_room",270,-8,98,1.4,"CAM 02"), H_("subway_entrance",200,-5,92,1.5,"CAM 14"),T_(22,"CAM 14"),I_(777,"CAM 09",1.1),
 H_("concrete_tunnel",110,-3,88,2.6,"CAM 21"),T_(16,"CAM 02"),H_("cinema_hall",110,-5,94,7.5,"CAM 17"),I_(827,"CAM 09"), H_("debris_basement_corridor",120,-4,90,2.1,"CAM 05"),T_(8,"CAM 05"),H_("cobblestone_street_night",20,-4,92,5.0,"CAM 19"),I_(1394,"CAM 30"),T_(14,"CAM 19"),
 H_("bank_vault",82,-8,96,7.0,"CAM 01"),I_(775,"CAM 09"),T_(20,"CAM 23"),H_("abandoned_tiled_room",200,-6,96,4.,"CAM 08"),T_(26,"CAM 08"),I_(1393,"CAM 30"),H_("burnt_warehouse",110,-5,96,3.2,"CAM 06"),
 T_(19,"CAM 06"),I_(828,"CAM 09"),T_(11,"CAM 11"),H_("skylit_garage",0,-5,94,3.4,"CAM 12"),T_(13,"CAM 12"),T_(24,"CAM 03"),T_(5,"CAM 01",1.02),T_(6,"CAM 01",1.1)]
K0=KOF[SD["SEE"][0]]; assert len(SEEB)==KOF[SD["SEE"][1]]-K0,(len(SEEB),KOF[SD["SEE"][1]]-K0)
# 裂け目の中身。キック1つにつき1つ
RC=[s(g("nave",0,.5,z=1.1),"hc"),Q(866,"bl",1.4),s(p(541,.0,.02,fx=.5,fy=.4),"raw"),s(v("MSFC_NG",122.,1.,z=1.2),"hot"), s(o(563,R=.5),"raw"),s(g("oph",0,1.,z=1.1),"hc"),Q(891,"a5",1.4),s(v("ivy_2532",.5,1.,z=1.25),"b5"), Q(504,"raw",1.6),s(o(481,R=.6),"raw"),s(v("teapot_1174",3.,1.,z=1.2),"hot"),Q(884,"vi",1.4),
 s(v("KSC_ART_II",60.,1.,z=1.8,fx=.46,fy=.36),"hot"),Q(498,"raw",1.4),s(o(549,R=.5),"raw"),s(g("nave",8,.6,z=1.1),"b5"), s(a(442,fx=.45,fy=.35,z=1.35),"raw"),Q(910,"v5",1.4),s(v("GSFC_20160426",30.,2.,z=1.25,fx=.6),"raw"),s(g("oph",24,1.,z=1.2),"hot"), s(p(343,.0,.03,fx=.45,fy=.55),"hot"),Q(865,"ac",1.4),s(o(861,R=.6),"raw"),s(v("moon_1098",.7,1.6,z=1.28),"b5"),
 Q(501,"raw",1.5),s(v("Webb",26.,1.,z=1.2),"b5"),s(o(565,R=.5),"raw"),s(v("ivy_2455",.6,1.,z=1.2),"hot"), Q(506,"raw",1.3),s(g("crack",12,1.,z=1.3,fx=.54,fy=.6),"m1"),s(g("nave",14,.8,z=1.1),"hot"),s(v("Subscale",41.,1.,z=1.2),"hot"),s(a(544,fx=.5,fy=.135,z=1.5,vz=.003),"raw"),Q(871,"b5",1.4),s(o(841,R=.6),"raw"),Q(438,"raw",1.3),s(g("oph",44,1.,z=1.2),"hot")]
KK=[(b_,q_) for b_ in range(20,28) for q_ in ((0,2,7,10) if b_<27 else (0,2,3,5,7,10,11))]; KK=[(barf(b_,q_),b_,q_) for b_,q_ in KK]
AN=[82,-64,28,101,-18,74,-82,46]
def see(f):
    """戻り値は、絵と、検出枠"""
    k=KOF[f]-K0; f0,L=SH[KOF[f]]; j=f-f0; c=Cx(KOF[f],f); b_=SEEB[k]; u=j/L; n=f-SD["SEE"][0]; p_=n/(SD["SEE"][1]-SD["SEE"][0]); r=rng(k,j//5,55); u5=(j//5)*5/L; box=[]
    if b_[0]=="h":
        _,n_,yw,pt,fov,ex,cam,_=b_; led("h:"+n_,c); im=fl(cv2.resize(pcut(n_,yw,pt,fov,0.,ex),(W,H))); im=cctv(im,f); hh=.20+.34*u5; cx_=.36+.28*rng(k,3).random()+.10*(u5-.5)+r.normal()*.006; cy_=.58+r.normal()*.006; box.append((cx_-hh*.13,cy_-hh/2,cx_+hh*.13,cy_+hh/2,f"PERSON 0.{99-int(r.integers(0,3))}")); ex_="PERSONS 01"
    elif b_[0]=="t":
        _,sk,z_,cam=b_; led(f"cg:st{sk}",c); im=cctv(plate(sk,z_+.0006*j),f,.55); ex_="PERSONS 01"; bx={5:(.44,.15,.58,.93),6:(.33,.08,.66,.99),8:(.42,.14,.60,.90)}.get(sk,(.36,.14,.62,.99)); box.append(tuple(q+.003*r.normal() for q in bx)+(f"PERSON 0.{int(r.integers(41,99))}",))
    else:
        _,ni,z_,cam=b_; led(ni,c); q=FO[ni]["1.3"]; im=fl(place(still(ni),q[0],q[1],z=z_*(1+.0008*j))); im=bulge(im,.05+.06*KE[f],.5,.5,.6); im=cctv(im,f,.6); ex_="PERSONS 01"; x_,y_=.34+.3*rng(k,4).random(),.5; box.append((x_-.07,y_-.22+.004*r.normal(),x_+.07,y_+.26,f"PERSON 0.{int(r.integers(90,99))}"))
    im=osd(im,cam,f,"LORD NOT FOUND" if (f//8)%2 else ex_,c); im=im*(.62+.38*flick(f)); im=vhs(im,f,.5+(1.4 if j<3 else 0)+1.6*KE[f]); im=shake(im,f,13*KE[f]*(.4+p_)) if KE[f]>.25 else im
    im=after(im,G.HITS[0][1]-12,n+54,40.,.35)
    # 裂け目
    past=[(i,q) for i,q in enumerate(KK) if q[0]<=f]; ii,(fk,kb,kq)=past[-1]; w_=0
    def one(im,ii,fk,kb,amp,ds):
        t_=f-fk; bi=kb-20; A_=(50+34*bi**1.75)*amp; d=A_*(1-math.exp(-(t_+1)/1.1))*math.exp(-t_/(5.+1.3*bi))+2.+1.1*bi*amp; sh_=RC[ii%len(RC)]; cc=Cx(KOF[f],f); cc.i=t_; cc.L=max(14,cc.L); cc.v=clamp((t_+.5)/14); cc.R=.42+.012*t_; B_=np.clip(sh_.draw(cc),0,2.)
        return rip(im,B_*1.08,d,600+ii*7+ds,AN[(ii+ds)%8]+6*math.sin(ii*2.1),.10*math.sin(ii*1.7+ds),.35*math.sin(ii),.6,.6,.05+.006*bi)
    if kb>=24 and len(past)>1: q=past[-2]; im=one(im,q[0],q[1][0],q[1][1],.55,3)
    im=one(im,ii,fk,kb,1. if kq!=2 else .7,0)
    if n<34: im=im+.0
    z0=SD["SEE"][1]-8
    if f>=z0: q=(f-z0+1)/8; im=rip(im,np.clip(s(city(5,1.4,v("teapot_1174",2.8,1.2,z=1.35),"bl"),"id").draw(c),0,2)*1.05,mixf(6,2500,q**2.1),977,86,.0,.2,.7,.7,.07)
    return im,box
def seeframe(f):
    im,box=see(f); p_=(f-SD["SEE"][0])/(SD["SEE"][1]-SD["SEE"][0]); im=bloom(im,.72,.5+.5*p_,22,(.5,.7,1.))
    if p_>.55: im=damage(im,f,Cx(KOF[f],f),.10+.2*(p_-.55))
    c=Cx(KOF[f],f); e=fadein(f,barf(21,4),barf(21,6),barf(23,14),barf(24,0))
    if e>0: im=tx("WHAT DOEST THOU HERE",font="vt",px=66,X=.5,Y=.86,mode="set",col=(.9,.96,.9),track=.05,k=e*(1. if (f//2)%9 else .35),sh=.5)(im,c)
    o_=finish(im,f,k1=.045,k2=.040,kc=.012,vig=.28-.18*p_,con=1.,sat=.9+.12*p_,crush=40 if p_<.5 else 0)
    if f<SD["SEE"][1]-7 and rng(f,64).random()>.06:
        for q in box: o_=tag(o_,*q)
    return o_
# ───────── 空虚2：無音。像はもう目の前にいる
def void2(f):
    a_,_=SD["VOID2"]; n=f-a_; im=nearstill(27); im=place8(im,1.0+.004*n) ; return finish(im,a_,k1=.030,k2=.040,kc=.006,vig=.34,con=1.02,sat=.85,crush=40)
def place8(im,z): return cv2.warpAffine(im,aff(W,H,.5,.40,W/2,H*.40,z),(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
# ───────── 空虚3：灯りが落ちていく。85.8秒からは音も無い
V3=veins(617,.985,.30,ang=196,ln=1300,n=1,br=.22,wd=3.6,jit=.22)
def lights(f): return 1.-.30*(f>=LIGHTS[0])-.34*(f>=LIGHTS[1])-.36*(f>=LIGHTS[2])
def void3(f):
    a_,b_=SD["VOID3"]; n=f-a_; k=KOF[f]-KOF[a_]; j=max(0,min(f,LIGHTS[0])-SH[KOF[f]][0]); c=Cx(KOF[f],f)   # 音が完全に消えたら、画面も完全に止まる
    if k==6: return np.zeros((H,W,3),F)
    if k==7: return grade(g("big",12,0,z=1.0)(c),"BLOOD",.1,1.5,2.0,1.)
    v1,v2=a_+96+27,a_+144+38
    if k==0: im=plate(30,1.0+.00018*j); led("cg:st30",c)
    elif k==1: im=vanish(f,4,33,v1,1.6+.0006*j,.58,.26); led("cg:st4",c)
    elif k==2: im=vanish(f,3,32,v2,1.25+.0016*j,.66,.29); led("cg:st3",c)
    elif k==3: im=fl(place(cg("trace",0),.503,.505,z=1.06+.0004*j)); led("cg:trace",c)
    elif k==4: im=eye(44,0,z=1.35+.001*j,mode="ec")(c)*.9
    else: im=plate(30,1.0+.00018*j); led("cg:st30",c)
    li=lights(f)*(.82+.18*(flick(f) if n<213 else 1.)); dk=.10 if f in(v1-3,v1-1,v2-1) else 1.
    im=ash(lc(im,1.5 if k in(0,5) else 1. if k in(1,2) else .5),con=1.12 if k in(0,3,5) else 1. if k in(1,2) else .82,sat=.22)*(.12+.88*li)*dk; d,_=polar(); im=im*(1-np.clip((d-.30)*(1.5*(1-li)),0,.94))[...,None]; im=recede(im,n,1.); im=after(im,G.HITS[2][1]-5,n,34.,.7)
    # 残響の音量だけ、最後のひびが光る。音が消えると、ひびも消える
    g_=float(np.clip(AV[f]*3.2,0,1))*ss(4,30,n)
    if g_>.02: im=haircrack(im,f,hitloop(2,f),V3,.02+.62*g_**.6,.42,light=.35+.5*g_)
    if n<42: im=im+math.exp(-n/8.)*np.array([.75,.86,.95],F)*.85
    for t_,q in (("but the LORD was not in the fire",(a_+34,a_+50,a_+92,a_+103,.92)),("and after the fire",(LIGHTS[0]-34,LIGHTS[0]-22,LIGHTS[0]-6,LIGHTS[0],.8))):
        e=fadein(f,*q[:4])
        if e>0: im=tx(t_,font="fell",px=43,X=.5,Y=.885,k=e*q[4],**TXV)(im,c)
    return im
def v3fin(im,f):
    if f>=N-2: return finish(bloom(im,.5,1.6,30),f,k1=.03) if f==N-1 else np.zeros((H,W,3),np.uint8)
    li=lights(f); g_=SD["VOID3"][0]+hold(f-SD["VOID3"][0]); g_=min(g_,LIGHTS[0]) ; im=scratches(im,g_,.3) if rng(g_,2).random()<.35 and f<LIGHTS[0] else im
    return finish(im,g_,k1=.038*(.5+.5*li),k2=.046*(.5+.5*li),kc=.008,vig=.35,con=1.,sat=.85,crush=36)
def frame(f):
    n=section(f)[0]
    if n=="DARK": return np.zeros((H,W,3),np.uint8)
    if n=="CARD": return cardframe(f)
    if n=="VOID1": return void1(f)
    if n=="SEE": return seeframe(f)
    if n=="VOID2": return void2(f)
    if n=="VOID3": return v3fin(void3(f),f)
    if n=="HIT3" and f>=SD["HIT3"][1]-3: return np.zeros((H,W,3),np.uint8)
    if n=="HIT2" and GAP[f]>=0:
        rawsave(raw(int(GAP[f])-1) if hitno(int(GAP[f])-1)==1 else raw(barf(28)),f); return gapframe(f)
    return hitframe(f)
G.DRAW=frame
HITSEC=("HIT1","HIT2","HIT3"); FIRST_=("HIT1","HIT2","HIT3")
if __name__=="__main__": print("gaps",len(GS),[(g_,_gl[g_],NEAR[g_],WORD.get(g_)) for g_ in GS])
