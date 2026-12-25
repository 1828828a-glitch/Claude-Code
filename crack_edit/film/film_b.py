"""曲Bの仕上げ。58秒、160BPM。画面そのものが天秤になる。2つの皿（2つの目）と、それをつなぐひび"""
from edl_b import *
from skimage.morphology import skeletonize
G.RAWD=C+f"out/raw_b_{RES:g}/"; os.makedirs(G.RAWD,exist_ok=True); G.SHOT=shot
SD={n:(a_,b_) for n,a_,b_ in SEC}
G.HITS=[(*SD["NUM"],0),(*SD["TEK"],1),(*SD["PER"],2)]; G.ROOMF=[SD["WALL"][0],SD["WAIT"][0],SD["VERD"][0]]
DX=.47                                                                                                  # 皿の中心までの距離（画面の高さ比）
# ───────── 静かな部屋の天秤
def cold(a_,con=1.06,gain=.98,k=.62,sat=.55): return grade(a_,"ASH",k,con,gain,sat,.45,.0)
@lru(6)
def wide(k=8,d="sw"): return cold(lc(fl(place(cg(d,k),z=1.0)),.5),1.12,1.02,.55,.6)
def wideA(ang,d="sw"):
    """任意の角度の天秤。0.5度ごとに描いた列の、隣り合う2枚を混ぜる"""
    c_=8 if d=="sw" else 4; q=max(0.,min(2.*c_,c_+ang/.5)); i=int(math.floor(q)); u=q-i; A_=fl(place(cg(d,i),z=1.)); 
    return A_ if u<.02 else A_*(1-u)+fl(place(cg(d,min(i+1,2*c_)),z=1.))*u
def room(i): return wide(8)
G.ROOM=room
@lru(64)
def pan(side,q):
    """穴の中に見える皿。qは穴の半径を量子化したもの"""
    r=q/200; i=cg("sx","L11_2" if side<0 else "R11_1"); h_,w_=i.shape[:2]; k=(5.6 if side<0 else 3.5)*r*H/w_; im=place(i,.52,.49 if side<0 else .47,.5,.5,k=k,bd="e"); return cold(fl(im),1.2,1.12,.30,.85)
# ───────── 穴と竿
def rad(f):
    n,p_,a_,b_=section(f); i=hitno(f)
    if i is None: return 0.
    base=[.045,.085,.125][i]*math.exp(math.log([1.75,1.42,1.40][i])*p_); r=base*(1+.16*KE[f]+.10*SL[f])
    if i==0: r*=ss(a_-1,a_+7,f)
    return r
SWB=SD["PER"][1]-20                                                                                     # 2つの皿が中央へ寄り、画面を呑み始めるコマ
def geo(f):
    """左右の皿の中心（画面比）と半径"""
    th=math.radians(TH[f]); d=DX; r=rad(f)
    if f>=SWB: q=clamp((f-SWB)/19); d=DX*(1-q**1.6); r=r+(1.16-r)*q**2.9; th*=1-q
    x_,y_=d*H*math.cos(th)/W,d*math.sin(th); return (.5-x_,.5-y_),(.5+x_,.5+y_),r
_bl=crackline(1605,n=300,amp=.030)
def beamsegs(f,g_=1.,brk=0.):
    """竿。左の皿から右の皿へ、画面の外まで走る水平のひび"""
    th=math.radians(TH[f]) if f<SWB else math.radians(TH[f])*(1-clamp((f-SWB)/19)); c_,s_=math.cos(th),math.sin(th); out=[]
    for sg in (-1,1):
        n=46; u=np.linspace(0,1,n)**1.05*1130; y=_bl[(150+sg*np.linspace(0,149,n)).astype(int)]*1080*(.4+.9*np.minimum(u/500,1)); u2=u+brk*18; p_=np.stack([960+sg*u2*c_-y*s_,540+sg*u2*s_+y*c_],1).astype(F); out.append((p_,6.2,np.linspace(0,1,n).astype(F)))
    return out
BR_=[veins(1701+j,.5+x_,.5,ang=a_,ln=430,n=1,br=.42,wd=3.4,jit=.34) for j,(x_,a_) in enumerate(((-.16,62),(.11,-70),(-.30,-118),(.27,104),(.02,-96),(-.05,88),(.38,-52),(-.41,128)))]
def rotsegs(S_,f):
    th=math.radians(TH[f]); c_,s_=math.cos(th),math.sin(th); return [(((p_-[960,540])@np.array([[c_,s_],[-s_,c_]])+[960,540]).astype(F),w,t_) for p_,w,t_ in S_]
def scales(im,f,num=None):
    """画面に天秤をかける"""
    i=hitno(f); a_,b_,_=G.HITS[i]; p_=(f-a_)/(b_-a_); L_,R_,r=geo(f); tot=(i+p_)/3; segs=beamsegs(f,brk=.4*KE[f])
    for j,B_ in enumerate(BR_[:3+int(6*tot)]): segs=segs+rotsegs(B_,f)
    m=crackmask(segs,.25+.9*min(1,tot*1.6+.12*(j%3)),.62+.75*tot+.35*KE[f],taper=.35); rm=wide(8); im=refr(im,m,11.); u=(max(1,int(2.4*S)),max(1,int(1.7*S))); dk=np.clip(np.roll(m,u,(0,1))-m,0,1); im=im*(1-.8*dk)[...,None]; im=im*(1-m)[...,None]+(rm*1.25+.08)*m[...,None]
    q=max(4,int(round(r*200)))
    for sg,(X,Y) in ((-1,L_),(1,R_)):
        P_=pan(sg,min(q,80)) if r<.4 else pan(sg,80); M=np.float32([[1,0,(X-.5)*W],[0,1,(Y-.5)*H]]); im=disc(im,cv2.warpAffine(P_,M,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE),r if r<.4 else min(r,.4),X,Y,rim=1.1)
    if f>=SWB:
        q_=ss(.35,1.,(f-SWB)/19); im=disc(im,wide(8),1.2*q_**2.4,.5,.5,rim=1.)
    return im
# ───────── 数えた印。独房の壁の刻み目が、数と一緒に増えていく
def tally(n,seed=5,cols=10,x0=40,y0=54,dy=846,cw=184,hh=128,wd=5.):
    m=np.zeros((H,W),np.uint8)
    for k in range(n):
        g_,j=divmod(k,5); r=rng(seed,k); X=x0+(g_%cols)*cw; Y=y0+(g_//cols)*dy
        A_,B_=((X+14+j*31+r.normal()*2.5,Y+r.normal()*7),(X+14+j*31+r.normal()*5,Y+hh+r.normal()*8)) if j<4 else ((X-8+r.normal()*4,Y+hh*.80+r.normal()*8),(X+128+r.normal()*5,Y+hh*.18+r.normal()*8))
        n_=7; u=np.linspace(0,1,n_); p_=np.stack([A_[0]+(B_[0]-A_[0])*u+r.normal(0,1.6,n_),A_[1]+(B_[1]-A_[1])*u],1); cv2.polylines(m,[np.round(p_*S*16).astype(np.int32)],False,255,max(1,int(round(wd*S))),cv2.LINE_AA,4); cv2.polylines(m,[np.round((p_+r.normal(0,2.4,(n_,2)))*S*16).astype(np.int32)],False,170,max(1,int(round(1.6*S))),cv2.LINE_AA,4)
    return m.astype(F)/255
@lru(8)
def tallyc(n): return tally(n)
def counter(im,f,c):
    n=cnt(c.k); m=tallyc(n); n0=cnt(c.k-1) if c.k>K1 else 0; im=im*(1-np.roll(m,(max(1,int(3*S)),max(1,int(3*S))),(0,1))*.6)[...,None]; im=diffm(im,m*.95)
    if n>n0 and c.i<2: im=im+blur(m-tallyc(n0),7)[...,None]*np.array([.4,.6,1.6],F)*1.4
    return im
def digits(im,f,c):
    """いま数え終わった数。数が増えるほど大きくなる"""
    n=cnt(c.k); px=(215+2.0*n)*(1.+.05*KE[f]); t_=bold(tmask(str(n),"cinz",px,.5,.5,0,"c",TH[f],1.,1.10),4.*S); im=im*(1-np.clip(blur(t_,26)*2.1,0,1)*.80)[...,None]; return im*(1-t_[...,None])+t_[...,None]*np.array([.93,.98,1.],F)*1.12
def bold(m,k):
    """細い字を太らせる"""
    q=max(1,int(round(k))); return cv2.dilate(m,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(q*2+1,q*2+1))) if q>0 else m
LAB=[(16,"1",":","100"),(18,"5 GRAMS","=","500 GRAMS"),(20,"5 YEARS","=","5 YEARS")]
def labels(im,f,c):
    b=c.b; q=[x_ for x_ in LAB if x_[0]<=b][-1]; L_,R_,r=geo(f); hot=1.+.5*SL[f]
    for t_,(X,Y),px in ((q[1],L_,190 if len(q[1])<6 else 104),(q[3],R_,190 if len(q[3])<6 else 104)):
        Yt=Y+r+.060+.055*(px/170); m=bold(tmask(t_,"cinz",px*(1+.10*KE[f]),X,Yt,.02,"c",0,1.,1.08),2.2*S); im=im*(1-np.clip(blur(m,16)*2.4,0,1)*.72)[...,None]; im=im*(1-m[...,None])+m[...,None]*np.array([.95,.99,1.],F)*hot
    m=bold(tmask(q[2],"cinz",250,.5,.5,0,"c",0,1.,1.),3.*S); im=im*(1-np.clip(blur(m,16)*2.,0,1)*.6)[...,None]; return im*(1-m[...,None])+m[...,None]*np.array([.95,.99,1.],F)*hot
WORDS={}
def _w(b,q,n,w,**k): WORDS[barf(b,q)]=(n,tx(w,**k))
_w(8,0,11,"NUMBERED",font="gp",fit=.96,sy=1.5,mode="diff",Y=.5); _w(16,0,11,"WEIGHED",font="gp",fit=.96,sy=1.5,mode="diff"); _w(28,0,6,"DIVIDED",font="gp",fit=.96,sy=1.5,mode="diff")
def slide(im,f,k=1.):
    """左右の半分が、皿と同じだけ上下にずれる"""
    d=DX*H*math.sin(math.radians(TH[f]))*k; h_=W//2; o_=np.empty_like(im)
    for x0,x1,dy in ((0,h_,-d),(h_,W,d)): o_[:,x0:x1]=cv2.warpAffine(im[:,x0:x1],np.float32([[1,0,0],[0,1,dy]]),(x1-x0,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101)
    w_=max(2,int((5+5*KE[f])*S)); o_[:,h_-w_//2:h_+w_//2+1]=np.array([.03,.02,.10],F); return o_
GE={barf(8):dict(prev=barf(8)-1,seed=201,cx=.5,cy=.5,sp=23,spread=820,rate=1.55,dur=9),barf(9,7):dict(rate=2.7,dur=6,seed=202,cx=.3,cy=.5,sp=15),barf(10,7):dict(rate=2.7,dur=6,seed=203,cx=.7,cy=.5,sp=17),barf(12,7):dict(rate=2.7,dur=6,seed=204,cx=.5,cy=.45,sp=15),barf(13,7):dict(rate=2.7,dur=6,seed=211,cx=.6,cy=.55,sp=17),barf(14,7):dict(rate=2.7,dur=6,seed=212,cx=.4,cy=.45,sp=19),
 barf(16):dict(rate=1.9,dur=9,seed=205,cx=.5,cy=.5,sp=21),barf(18):dict(rate=2.5,dur=7,seed=206,cx=.26,cy=.5,sp=15),barf(20):dict(rate=2.3,dur=8,seed=207,cx=.74,cy=.5,sp=17),barf(22,4):dict(rate=2.6,dur=7,seed=208,cx=.5,cy=.5,sp=15),barf(28):dict(prev=barf(27,14)-1,rate=1.9,dur=6,seed=209,cx=.5,cy=.5,sp=21)}
G.BURNS=[(barf(9)+3,barf(9,8),18,.45),(barf(16)+3,barf(16,4),18,.42),(barf(28)+2,barf(28,2),14,.4)]
# ───────── 割れた画面。拍ごとに倍に増え、音の抜けるあいだに離れていく
NXY=[(2,1),(2,1),(2,2),(2,2),(4,2),(4,2),(4,4),(4,4),(8,4),(8,4),(8,8),(8,8),(16,8),(16,8),(16,16),(32,18)]; GW={2:170,4:120,8:74,16:52,32:34,64:25,128:14,256:9,576:5}
def split(srcs,nx,ny,g_,rt,seed,room_,fade=0.):
    """像を nx×ny に切り、g_（1080p換算の画素）だけ引き離す。断片ごとに別の時刻の絵が入る"""
    n=nx*ny; w,h_=W/nx,H/ny; r=rng(seed,nx,ny); ii,jj=[q.ravel().astype(float) for q in np.meshgrid(np.arange(nx),np.arange(ny))]; ox,oy=(ii+.5)*w,(jj+.5)*h_; e=g_*S; cx=ox+(ii-(nx-1)/2)*e+r.normal(0,.10,n)*e; cy=oy+(jj-(ny-1)/2)*e+r.normal(0,.10,n)*e; th=np.radians(r.normal(0,1,n)*rt); co,si=np.cos(th),np.sin(th); sid=(np.arange(n)+r.integers(0,8))%len(srcs) if n<=4 else r.integers(0,len(srcs),n)
    idx=np.zeros((H,W),np.int32); q=np.array([[-.5,-.5],[.5,-.5],[.5,.5],[-.5,.5]])*[w,h_]
    for m in r.permutation(n): p_=np.stack([q[:,0]*co[m]-q[:,1]*si[m]+cx[m],q[:,0]*si[m]+q[:,1]*co[m]+cy[m]],1); cv2.fillConvexPoly(idx,np.round(p_*16).astype(np.int32),int(m)+1,cv2.LINE_8,4)
    mk=(idx>0).astype(F); k=np.maximum(idx-1,0); x_,y_=grid(); T_=lambda v:v.astype(F)[k]; dx,dy=x_-T_(cx),y_-T_(cy); c_,s_=T_(co),T_(si); mx=(c_*dx+s_*dy+T_(ox)).astype(F); my=(-s_*dx+c_*dy+T_(oy)).astype(F); sk=sid[k]; o_=None
    for j,I in enumerate(srcs):
        R_=cv2.remap(I.astype(F,copy=False),mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101); o_=R_ if o_ is None else np.where((sk==j)[...,None],R_,o_)
    al=cv2.blur(mk,(3,3)); u=max(1,int(2.5*S)); ed=np.clip(al-np.roll(al,(u,u),(0,1)),0,1); o_=o_+(ed*.55)[...,None]*np.array([.8,.95,1.],F)
    if fade: o_=o_*(1-fade)+grade(o_,"ASH",.8,1.02,.62,.35,.4,0.)*fade
    sh_=blur(np.roll(mk,(int(9*S),int(5*S)),(0,1)),max(1.,14*S)); return o_*al[...,None]+room_*(1-.62*sh_)[...,None]*(1-al)[...,None]
def beatno(f):
    """分けられる区間の、何拍めか"""
    q=(f/30-SONG.T0)/SONG.s16-28*16; return max(0,min(15,int(math.floor(q/4+.02))))
def sources(f,n):
    """今のカットと、直前のカットたち。断片の数だけ、画面の中に別の時刻が増えていく"""
    k0=KOF[f]; return [raw(f) if m==0 else raw(SH[k0-m][0]) for m in range(min({2:2,4:4}.get(n,6),k0-KOF[SD["PER"][0]]+1))]
# ───────── 音が抜けるあいだ
def gaplen(g_):
    q=g_
    while GAP[q]==g_: q+=1
    return q-g_
TK=dict(cols=5,x0=88,y0=52,dy=257,cw=364,hh=176,wd=9.)
def tallyw(n,**k):
    """壁いっぱいの刻み目"""
    m=np.zeros((H,W),np.uint8); o=TK
    for k_ in range(k.get("a",0),n):
        g_,j=divmod(k_,5); r=rng(15,k_); X=o["x0"]+(g_%5)*o["cw"]; Y=o["y0"]+(g_//5)*o["dy"]; hh=o["hh"]
        A_,B_=((X+20+j*56+r.normal()*6,Y+r.normal()*12),(X+20+j*56+r.normal()*11,Y+hh+r.normal()*14)) if j<4 else ((X-14+r.normal()*8,Y+hh*.80+r.normal()*14),(X+228+r.normal()*9,Y+hh*.18+r.normal()*14))
        u=np.linspace(0,1,12); w_=np.sin(np.pi*u)**.5; p_=np.stack([A_[0]+(B_[0]-A_[0])*u+r.normal(0,1.7,12),A_[1]+(B_[1]-A_[1])*u],1)
        for d_,a_,q in ((1.,255,0.),(.45,200,3.4),(.25,150,-5.5)): cv2.polylines(m,[np.round((p_+[q,0]+r.normal(0,1.1,(12,2)))*S*16).astype(np.int32)],False,a_,max(1,int(round(o["wd"]*d_*S))),cv2.LINE_AA,4)
    return m.astype(F)/255
WG=[g_ for g_ in sorted({int(q) for q in GAP if q>=0 and SD["NUM"][0]<=q<SD["NUM"][1]}) if gaplen(g_)>4]
def wallgap(f):
    """数えた数だけ、独房の壁に刻み目が増えている"""
    g_=int(GAP[f]); n=cnt(KOF[g_-1]); i=WG.index(g_); n0=cnt(KOF[WG[i-1]-1]) if i else 0; j=f-g_; im=wallim(0)*1.05; m=tallyw(n); nw=tallyw(n,a=n0); u=max(1,int(3*S)); e=blur(m,1.6*S)
    sh_=np.clip(np.roll(e,(-u,-u),(0,1))-e,0,1); hi=np.clip(np.roll(e,(u,u),(0,1))-e,0,1); im=refr(im,m,5.); im=im*(1-.86*m)[...,None]*(1-.35*sh_)[...,None]+hi[...,None]*.42; h_=math.exp(-j/6.)
    im=im+nw[...,None]*np.array([.25,.5,1.2],F)*(1.5*h_+.10)+blur(nw,16)[...,None]*np.array([.06,.13,.42],F)*(1.6*h_); im=im*(1+.9*math.exp(-j/1.6)); return after(im,g_-1,j+1,7.,.45)
TG={(19,4):"L",(19,8):"R",(23,2):"N",(23,6):"L",(23,10):"R"}; TGF={barf(*k):v for k,v in TG.items()}
TG2={16:"N",17:"L",18:"R",19:"N",20:"L",21:"R",22:"N"}                                                # すきまの途中のスネアで、もう一段寄る
def tekgap(f):
    """量りのほんとうの姿。画面が黙るたびに、独房の中の天秤が見える"""
    g_=int(GAP[f]); j=f-g_; c=Cx(KOF[f],f); w_=TGF.get(g_,"W"); sn=[q for q in range(g_+1,f+1) if q in SONG.snf]
    if sn: w_=TG2.get(c.b,"N"); j=f-sn[0]
    if w_=="L": led("cg:sx",c); im=fl(place(cg("sx","L11_2"),.52,.49,z=1.10+.004*j))
    elif w_=="R": led("cg:sx",c); im=fl(place(cg("sx","R11_1"),.5,.5,z=1.04+.004*j))
    elif w_=="N": led("cg:sp",c); im=fl(place(cg("sp",int(round(8+max(-8,min(8,TH[f]*.8))))),z=1.04))
    else: led("cg:sw",c); im=wideA(max(-4.,min(4.,TH[f]*.42))); im=cv2.warpAffine(im,aff(W,H,.5,.40,W/2,H*.45,1.34),(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    im=cold(lc(im,.6),1.12,1.06,.50,.65); d,_=polar(); im=im*(1-np.clip((d-.44)*.9,0,.8))[...,None]*(1+(.8 if not sn else 1.3)*math.exp(-j/1.5)); return after(im,g_-1,f-g_+1,7.,.55)
def gapbase(f):
    i=hitno(f); g_=int(GAP[f])
    if i==0: return wallgap(f) if g_ in WG else np.zeros((H,W,3),F)
    if i==1: return tekgap(f)
    n_=gaplen(g_); q=(f-g_+1)/n_; j=beatno(f); nx,ny=NXY[j]; n=nx*ny; sr=sources(g_-1,n)
    if j==0: w_=WORDS[barf(28)][1]; c=Cx(KOF[g_-1],g_-1); sr=[w_(x_,c) for x_ in sr]
    return split(sr,nx,ny,8+GW[n]*(1-(1-q)**2.2),.6+(3.4 if n<20 else 6.)*q,300+j,wide(8)*1.05,.85*q)
def gapframe(f,save=True):
    i=hitno(f); g_=int(GAP[f]); im=gapbase(f)
    if save: rawsave(im,f)
    if i==0 and g_ not in WG:                                                                       # 一瞬の抜けでは、2つの目だけが闇に残る
        im=scales(im,f); return finish(im,g_,k1=.05,k2=.045,kc=.008,vig=.1,con=1.05,sat=1.)
    if i!=1: im=scales(im,f)
    return finish(im,g_,k1=.032,k2=.042,kc=.006,vig=.30,con=1.04,sat=.92,crush=44)
def prev_im(f): 
    if hitno(f) is not None: return gapbase(f) if GAP[f]>=0 else raw(f)
    n=section(f)[0]; return writ(f) if n=="WALL" else wait(f)[0]
def hitframe(f,save=True):
    if GAP[f]>=0: return gapframe(f,save)
    k=KOF[f]; s_=shot(k); c=Cx(k,f); im=raw(f); i=hitno(f); w_=[v_ for t0,v_ in WORDS.items() if t0<=f<t0+v_[0]]
    if i<2 and c.L<=2:
        q=f-1
        if hitno(q)==i and GAP[q]<0: pv=raw(q); pv=cv2.warpAffine(pv,aff(W,H,.5,.5,W/2,H/2,1.03),(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); im=np.maximum(im,pv*(.34 if i==0 else .24))
    if i==2:
        j=beatno(f); nx,ny=NXY[j]; n=nx*ny; sr=sources(f,n); g_=(6 if j<12 else 3)+GW[n]*(.10+.16*KE[f])
        if j==0: sr=[w_[0][1](x_,c) for x_ in sr] if w_ else sr
        im=split(sr,nx,ny,g_,.5,300+j,wide(8)*1.05)
    for g0,kw in GE.items():
        if g0<=f<g0+kw['dur']: kw=dict(kw); kw.pop('dur'); rt=kw.pop('rate',1.15); im=shatter(prev_im(kw.pop("prev",g0-1)),im,(f-g0)/30*rt+.035,**kw,push=.8,spin=3.,delay=.13,glint=2.2,shadow=.7)
    if i<2 and not any(g0-1<=f<g0+kw['dur'] for g0,kw in GE.items()) and c.L>1 and GAP[c.f0-1]<0 and rng(c.k,87).random()<[.14,.12][i]: im=moshin(im,f,c)
    im=burnin(im,f)
    if save: rawsave(im,f)
    im,r=kickshake(im,f,1.,rot=TH[f] if i==0 else 0.)
    if f in SONG.snf and r.random()<.42 and not w_: im=grade(inv(im),str(r.choice(['ACID','VIO','HOT'])),.86,1.15,1.05)
    if w_ and i<2: im=w_[0][1](im,c)
    im=damage(im,f,c,[.20,.18,.14][i]*(.3 if w_ else 1.))
    if i==1: im=slide(im,f)
    if i==2 and f<SWB: im=cv2.warpAffine(im,aff(W,H,.5,.5,W/2,H/2,1.02,TH[f]*.5),(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101)
    hot=c.b in(15,23,31); im=bloom(np.maximum(im,0)**(1.10 if hot else 1.),.68 if hot else .72,1.0 if hot else .85,24,(.40,.62,1.))
    if r.random()<.5: im=scratches(im,f,.55)
    wt=ss(.80,1.,c.p) if i==2 else 0.
    if wt: im=im*(1+.4*wt)+.08*wt
    if i==0 and not w_: im=counter(im,f,c)
    im=scales(im,f)
    if i==0 and not w_: im=digits(im,f,c)
    if i==1 and not w_: im=labels(im,f,c)
    return finish(im,f,k1=.044,k2=.032,kc=.012,vig=.10,con=1.06,sat=1.05)
# ───────── ひびで書かれる文字
def _trace(sk):
    """1画素幅の線を、端点と分かれ目で切って折れ線にする"""
    ys,xs=np.where(sk); S_=set(zip(xs.tolist(),ys.tolist())); nb=lambda p_:[(p_[0]+dx,p_[1]+dy) for dx in(-1,0,1) for dy in(-1,0,1) if (dx or dy) and (p_[0]+dx,p_[1]+dy) in S_]; deg={p_:len(nb(p_)) for p_ in S_}; nodes=[p_ for p_ in S_ if deg[p_]!=2]; seen=set(); out=[]
    def walk(a,b):
        L_=[a,b]; seen.add((a,b)); seen.add((b,a))
        while deg[L_[-1]]==2:
            q=[n for n in nb(L_[-1]) if n!=L_[-2] and (L_[-1],n) not in seen]
            if not q: break
            seen.add((L_[-1],q[0])); seen.add((q[0],L_[-1])); L_.append(q[0])
        return L_
    for a in nodes:
        for b in nb(a):
            if (a,b) not in seen: out.append(walk(a,b))
    used={p_ for L_ in out for p_ in L_}
    for a in S_:
        if a not in used and deg[a]==2:
            L_=walk(a,nb(a)[0]); used|=set(L_); out.append(L_)
    return [L_ for L_ in out if len(L_)>5]
@lru(8)
def carve(word,px,X,Y,font="cinz",seed=1):
    """文字の骨格をひびにする。左から右へ伸び、画の端から細いひびがこぼれる"""
    f_=ImageFont.truetype([q for q in sorted(glob.glob(C+"fonts/*")) if os.path.basename(q).startswith(FONT[font])][0],px); im=Image.new("L",(1920,1080),0); d=ImageDraw.Draw(im); w_=f_.getlength(word); bb=f_.getbbox(word); d.text((X*1920-w_/2,Y*1080-(bb[1]+bb[3])/2),word,font=f_,fill=255); A_=np.asarray(im)>110; dt=cv2.distanceTransform(A_.astype(np.uint8),cv2.DIST_L2,5); r=rng(seed,ord(word[0]),len(word)); segs=[]; x0,x1=X*1920-w_/2,X*1920+w_/2
    for L_ in _trace(skeletonize(A_)):
        p_=np.array(L_[::9]+([L_[-1]] if (len(L_)-1)%9 else []),float); wd=np.array([dt[int(y),int(x)] for x,y in p_]); j=np.clip(np.arange(len(p_)),0,1)[:,None]; p_=p_+r.normal(0,2.3,p_.shape)*np.where((np.arange(len(p_))>0)&(np.arange(len(p_))<len(p_)-1),1,.2)[:,None]
        t0=.74*(p_[:,0].min()-x0)/(x1-x0); tt=t0+np.linspace(0,.15,len(p_))
        for a in range(0,len(p_)-1,3): q=slice(a,min(a+4,len(p_))); segs.append((p_[q].astype(F),float(max(3.2,wd[q].mean()*1.45)),tt[q].astype(F)))
        for e,ang in ((p_[0],p_[0]-p_[min(2,len(p_)-1)]),(p_[-1],p_[-1]-p_[max(-3,-len(p_))])):
            if r.random()<.34: a_=math.degrees(math.atan2(ang[1],ang[0]))+r.normal()*22; segs+=[(q_,w*.9,t_*.5+min(.98,t0+.18)) for q_,w,t_ in veins(int(r.integers(1,99999)),e[0]/1920,e[1]/1080,ang=a_,ln=r.uniform(70,260),n=1,br=.35,wd=3.2,jit=.36)]
    return segs
MW=[("MENE",268,.255,.335,barf(6,0)),("MENE",268,.745,.335,barf(6,6)),("TEKEL",200,.205,.660,barf(6,12)),("UPHARSIN",200,.690,.660,barf(7,0))]
CAP=[("In the same hour came forth",.845,(2,2),(5,6)),("fingers of a man's hand, and wrote",.905,(2,8),(5,6)),("upon the plaister of the wall",.905,(6,2),(7,14))]
@lru(2)
def wallim(k): return ash(lc(plate(33,1.04,.5,.5),1.1),con=1.08,gain=1.02)
def writ(f,pure=False):
    """壁に刻まれる言葉。低い一撃のたびに一語。文字の溝の奥では、もう数えることが始まっている"""
    b=bar(f); n=f-barf(7,9); im=wallim(0).copy(); im=im*(.62+.38*flick(f)); q=rawload(SD["NUM"][0]+20+int((f*3)%300)); B_=np.zeros((H,W,3),F)+(1.15 if pure else .8) if q is None or pure else q; tr=ss(0,20,n) if n>0 else 0.
    m=np.zeros((H,W),F)
    for j,(w_,px,X,Y,f0) in enumerate(MW):
        if f>=f0 or pure: g_=1. if pure else 1-math.exp(-(f-f0+1)/4.2); m=np.maximum(m,crackmask(carve(w_,px,X,Y,seed=11+j),g_*1.12,1.+.35*KE[f]+.8*tr,taper=.12))
    e=blur(m,2.2); u=max(1,int(3*S)); sh_=np.clip(np.roll(e,(u,u),(0,1))-e,0,1); hi=np.clip(np.roll(e,(-u,-u),(0,1))-e,0,1); im=im*(1-.7*sh_)[...,None]+hi[...,None]*.35; im=refr(im,m,10.); li=.55+.9*SL[f]+1.3*tr
    im=im*(1-m)[...,None]+(B_*1.15+np.array([.35,.55,.85],F)*li*.75)*m[...,None]; im=im+(blur(m,12)*.55+blur(m,60)*.9)[...,None]*np.array([.10,.20,.72],F)*li
    zf=[(barf(7,2),barf(7,4),(.255,.335),2.1),(barf(7,4),barf(7,6),(.745,.335),2.1),(barf(7,6),barf(7,8),(.205,.66),2.6),(barf(7,9),barf(7,10),(.69,.66),1.7),(barf(7,10),barf(7,12),(.155,.335),4.6),(barf(7,12),barf(7,14),(.93,.66),4.2)]
    for a_,b_,(X,Y),z_ in zf:
        if a_<=f<b_ and not pure: im=cv2.warpAffine(im,aff(W,H,X,Y,W/2,H/2,z_),(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101)
    if tr>0: im=shake(im,f,16*tr**2); im=zoomblur(im,.05*tr**2); im=im*(1+.9*tr**3)
    return im
def wallframe(f):
    k=KOF[f]; c=Cx(k,f); s_=P[c.f0]; p_=(f-SD["WALL"][0])/(SD["WALL"][1]-SD["WALL"][0])
    if GAP[f]>=0: return finish(np.zeros((H,W,3),F),int(GAP[f]),k1=.05,k2=.045,kc=.01,vig=.5)          # 山の直前、1つぶんの闇
    if s_ is None: im=writ(f); im=kickshake(im,f,.8)[0]
    else:
        im=np.clip(s_.draw(c),0,4)
        if c.b==2:                                                                                    # 灯りが落ちた一瞬だけ、壁に手がある
            im=ash(lc(plate(4 if f>=barf(2,11) and flick2(f)>.5 else 33,1.02+.0008*c.i),.8)); im=im*(.10 if barf(2,11)-3<=f<barf(2,11) else 1.)
        im=im*(.40+.60*flick(f)); im=kickshake(im,f,.5)[0]; m=crackmask(veins(1811,.52,.47,n=5,ln=900,wd=3.6,br=.34,jit=.3),.05+.75*p_*1.5,.4+.8*p_); im=refr(im,m,9.); im=im*(1-m*.9)[...,None]+m[...,None]*np.array([.45,.62,.95],F)*(.7+p_)
    im=bloom(im,.62,.5,30,(.5,.65,1.))
    for t_,Y,a0,b0 in CAP:
        a_,b_=barf(*a0),barf(*b0); e=ss(a_-1,a_+4,f)*(1-ss(b_-5,b_,f))
        if e>0: im=cap(im,t_,Y if s_ is not None else .945,e,c)
    im=scratches(im,f,.4) if rng(f,2).random()<.35 else im
    return finish(im,f,k1=.050,k2=.040,kc=.010,vig=.62-.3*p_,con=1.05,sat=.95)
def flick2(f): return 1.
# ───────── 題名と警告
@lru(1)
def _card():
    n=cv2.resize(fbm(78,6,6),(W,H)); im=np.empty((H,W,3),F); im[:]=np.array([.060,.062,.070],F); im+=n[...,None]*.007; c=Cx(0,0)
    im=tx("A MAD JUSTICE",font="gp",fit=.66,Y=.33,mode="set",col=(.92,.90,.84),track=.05,sy=1.12)(im,c)
    im=tx("激しい光の点滅が続きます。光に敏感な方は見ないでください。",font="dot",px=38,X=.5,Y=.675,mode="set",col=(.95,.30,.22))(im,c); return tx("WARNING: THIS FILM CONTAINS INTENSE STROBING LIGHT.",font="vt",px=44,X=.5,Y=.745,mode="set",col=(.80,.79,.75),track=.03)(im,c)
def cardframe(f):
    im=_card()*ss(-3,5,f); g_=ss(6,80,f); y0=520; m=np.zeros((H,W),F)
    if g_>0:
        segs=[(np.stack([960+sg*np.linspace(0,620,60)*g_,y0+_bl[(150+sg*np.linspace(0,149*g_,60)).astype(int)]*560],1).astype(F),4.6,np.linspace(0,1,60).astype(F)) for sg in(-1,1)]; m=crackmask(segs,1.05,.8,taper=.45); im=refr(im,m,8.); im=im+m[...,None]*np.array([.82,.94,1.],F)*(.6+.8*g_)
        r=.030*ss(40,84,f)
        for sg in(-1,1): im=disc(im,pan(sg,8),r,.5+sg*620*g_/1920,y0/1080+_bl[int(150+sg*149*g_)]*560/1080,rim=.8,sh=.4) if r>.004 else im
        im=bloom(im,.7,.8,18)
    im=shake(im,f,1.5+3.5*ss(40,90,f)); return finish(scratches(im,f,.35) if rng(f,2).random()<.5 else im,f,k1=.05,k2=.045,kc=.01,vig=.55)
# ───────── 溜め：1つは100と釣り合う。法律がそう決めた
@lru(64)
def xmask(d,k):
    """皿の上の結晶だけの型。空の皿との差と、真鍮より色が薄いことから取り出す"""
    rd=lambda a,b:cv2.resize(cg(a,b)[...,:3],(960,540),interpolation=cv2.INTER_AREA).astype(F)/255; sat=lambda a:(a.max(-1)-a.min(-1))/(a.max(-1)+.03); g_=lambda a,s_:cv2.GaussianBlur(a,(0,0),s_); A_,B_=rd(d,k),rd("sx","L01_0"); df=g_(np.abs(A_-B_).max(-1),1.2); ds=g_(sat(B_)-sat(A_),1.5)
    m=(((ds>.16)&(df>.05))|((g_(sat(B_),2.)<.30)&(df>.07))).astype(np.uint8); m=cv2.morphologyEx(cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((5,5),np.uint8)),cv2.MORPH_CLOSE,np.ones((13,13),np.uint8)); n,lab,st_,_=cv2.connectedComponentsWithStats(m)
    if n<2: return np.zeros((540,960),F)
    c_,_=cv2.findContours((lab==1+int(np.argmax(st_[1:,4]))).astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); h_=cv2.convexHull(max(c_,key=cv2.contourArea)); m=np.zeros((540,960),np.uint8); cv2.fillConvexPoly(m,h_,255,cv2.LINE_AA)
    if d=="sd" and 32<=k<=41: m=np.maximum(m,np.roll(m,5,0))
    return cv2.GaussianBlur(m,(0,0),1.1).astype(F)/255
def inside(im,f,i,d,k,k_=1.,**pl):
    """静まった部屋で、結晶の中だけがまだ燃えている。面の明るさで屈折させる"""
    m0=xmask(d,k); m=place((m0*255).astype(np.uint8)[...,None].repeat(3,2),**pl)[...,0].astype(F)/255
    if m.max()<=0: return im
    ys,xs=np.where(m>.3); cx_,cy_=xs.mean(),ys.mean(); w_=max(8.,(xs.max()-xs.min())); l=lum(im); lb=blur(l,3.*S); gx,gy=cv2.Sobel(lb,cv2.CV_32F,1,0,ksize=3),cv2.Sobel(lb,cv2.CV_32F,0,1,ksize=3); x_,y_=grid(); z_=W/w_*.62; q=hitloop(i,f,3); mx=((x_-cx_)*z_+W/2+gx*2600*S+(lb-.4)*300*S).astype(F); my=((y_-cy_)*z_+H/2+gy*2600*S).astype(F); B_=cv2.remap(q,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101)
    k2=np.clip((l-np.percentile(l[m>.5],4))/(np.percentile(l[m>.5],96)-np.percentile(l[m>.5],4)+1e-3),0,1); a_=m*k_; o_=im*(1-.80*a_)[...,None]+B_*(a_*(.35+1.05*k2))[...,None]; return o_+blur(a_*lum(B_),26.)[...,None]*np.array([.10,.17,.40],F)*.9
HC=[(np.stack([960+sg*np.linspace(0,1,60)*1120,400+_bl[(150+sg*np.linspace(0,149,60)).astype(int)]*900],1).astype(F),3.4,np.linspace(0,1,60).astype(F)) for sg in (-1,1)]+veins(1911,.30,.37,ang=-64,ln=520,n=1,br=.42,wd=2.4,jit=.34)+veins(1912,.66,.37,ang=58,ln=640,n=1,br=.42,wd=2.4,jit=.34)+veins(1913,.83,.37,ang=-110,ln=420,n=1,br=.4,wd=2.,jit=.34)
def swing(f,f0,A_,w=.62,z=.085): t_=max(0.,(f-f0)/30); return A_*math.exp(-t_*z*2*math.pi*w*1.9)*math.sin(2*math.pi*w*t_)
WX=dict(mode="set",font="fell",col=(.95,.96,.92),track=.04,sh=.8)
def wait(f):
    a_,b_=SD["WAIT"]; k=KOF[f]-KOF[a_]; j=f-SH[KOF[f]][0]; c=Cx(KOF[f],f); T_=[]; xt=None; beat=max([math.exp(-(f-barf(24,q))/5.) for q in(4,8,12) if f>=barf(24,q)]+[0.])
    if k==0: led("cg:sw",c); im=fl(place(cg("sx","W01_0"),.5,.5,z=1.0+.0006*j)); li=.42+.5*beat+.18*ss(20,45,j)
    elif k==1: led("cg:sd",c); im=fl(place(cg("sd",min(44,j)),.52,.5,z=1.0)); li=.95; xt=("sd",min(44,j),dict(fx=.52,fy=.5,z=1.0))
    elif k==2: led("cg:sw",c); im=wideA(-swing(f,barf(26),1.9)); im=cv2.warpAffine(im,aff(W,H,.5,.40,W/2,H*.44,1.22),(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); li=.95; T_=[("5 g of crack",.222,.80,78),("500 g of powder",.778,.80,78)]
    elif k==3: led("cg:sp",c); im=fl(place(cg("sp",int(round(8+swing(f,barf(27),1.6,1.1)/.25))),z=1.02)); li=1.; T_=[("the same sentence",.5,.88,78)]
    elif k==4: led("cg:sw",c); im=wideA(0.); im=cv2.warpAffine(im,aff(W,H,.5,.40,W/2,H*.44,1.22),(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); li=.95; T_=[("five years",.222,.80,78),("five years",.778,.80,78)]
    else: im=np.zeros((H,W,3),F); li=0.
    im=cold(lc(im,.6),1.12,1.05,.50,.65)*li; im=im*(.75+.25*flick(f)); d,_=polar(); im=im*(1-np.clip((d-.46)*.9,0,.8))[...,None]; im=im+math.exp(-(f-a_)/5.)*np.array([.55,.62,.70],F)*(k==0); im=after(im,SD["TEK"][1]-6,f-a_,26.,.6)
    if xt: im=inside(im,f,1,xt[0],xt[1],1.,**xt[2])
    if k in(0,2,4): im=haircrack(im,f,hitloop(1,f),HC,.12+.95*ss(0,110,f-a_)*(1. if k else .6),.50+.16*KE[f],light=1.05)
    if k in(2,3,4): T_.append(("Anti-Drug Abuse Act of 1986",.5,.075,46))
    return im,T_,c
def waitframe(f):
    im,T_,c=wait(f); im=recede(im,f-SD["WAIT"][0]); im=kickshake(im,f,.45)[0] if f>=barf(26) else im
    for t_,X,Y,px in T_: im=tx(t_,px=px,X=X,Y=Y,**WX)(im,c)
    g_=SD["WAIT"][0]+hold(f-SD["WAIT"][0]); return finish(im,g_,k1=.036,k2=.044,kc=.008,vig=.30,con=1.05,sat=.95,crush=44)
# ───────── 判決：両方の皿から物が消えて、天秤はまだ釣り合っている
DG=26; DCW,DCH=71.,73.
@lru(1)
def daylines():
    """1826の刻み目。5年分。どこまで寄っても線として描ける形で持つ"""
    L_=[]
    for k in range(1826):
        g_,j=divmod(k,5); r=rng(77,k); X=38+(g_%DG)*DCW+r.normal()*1.2; Y=26+(g_//DG)*DCH+r.normal()*1.2; hh=46
        a_=(X+6+j*11.5+r.normal()*1.2,Y+r.normal()*3,X+6+j*11.5+r.normal()*2.2,Y+hh+r.normal()*3.5) if j<4 else (X-2,Y+hh*.80+r.normal()*3,X+49,Y+hh*.2+r.normal()*3); L_.append((*a_,r.uniform(1.9,3.3),r.uniform(150,250)))
    return np.array(L_)
def days(z,x0,y0):
    """(x0,y0) を中心に z 倍で見た壁"""
    m=np.zeros((H,W),np.uint8); L_=daylines(); q=(L_[:,:4]-np.array([x0,y0,x0,y0]))*z*S+np.array([W/2,H/2,W/2,H/2]); ok=(np.maximum(q[:,0],q[:,2])>-9)&(np.minimum(q[:,0],q[:,2])<W+9)&(np.maximum(q[:,1],q[:,3])>-9)&(np.minimum(q[:,1],q[:,3])<H+9)
    for (x1,y1,x2,y2),w_,v_ in zip(q[ok],L_[ok,4],L_[ok,5]): cv2.line(m,(int(x1*16),int(y1*16)),(int(x2*16),int(y2*16)),int(v_),max(1,int(round(w_*z*S))),cv2.LINE_AA,4)
    return m.astype(F)/255
def verd(f):
    a_,b_=SD["VERD"]; n=f-a_; k=KOF[f]-KOF[a_]; f0=SH[KOF[f]][0]; j=f-f0; c=Cx(KOF[f],f); T_=[]; xt=None
    if k==5: led("cg:st33",c); return writ(barf(7,1)+1,True),T_,c                                             # 最後の1コマだけ、壁の文字がまた見える
    if k==0: led("cg:sw",c); ph=2*math.pi*.52*n/30; im=wideA(4.*float(np.clip(AV[f]*2.4,0,1))**.7*math.sin(ph)); im=cold(lc(im,.6),1.12,1.05,.50,.65); T_=[("Thou art weighed in the balances,",.5,.915,66,fadein(f,a_+16,a_+30,a_+82,a_+90))]
    elif k in(1,2):                                                                                   # 灯りが一度落ちるあいだに、皿の上の物が消える
        t_=f0+17; led("cg:sx",c); on=f<t_; nm=("L11_2","L01_0") if k==1 else ("R11_1","R10_0"); pl=dict(fx=.52,fy=.5,z=1.03+.0005*j) if k==1 else dict(fx=.5,fy=.5,z=1.03+.0005*j); im=fl(place(cg("sx",nm[0 if on else 1]),**pl)); im=cold(lc(im,.5),1.1,1.02,.52,.6)*(.08 if f in(t_-3,t_-1) else 1.); xt=("sx","L11_2",pl) if k==1 and on and f not in(t_-3,t_-1) else None
        if k==2: T_=[("and art found wanting.",.5,.915,66,fadein(f,t_+2,t_+10,a_+199,a_+204))]
    elif k==3: led("cg:sw0",c); im=cold(lc(fl(place(cg("sw0",4),z=1.02+.0003*j)),.6),1.12,1.05,.50,.6); T_=[("and art found wanting.",.5,.915,66,fadein(f,a_,a_+1,a_+190,a_+203))]
    else:                                                                                            # 一本の刻み目から引いていくと、壁は5年分で埋まっている
        led("cg:st33",c); q=ss(0,66,j)**1.15; z=math.exp(math.log(13.)*(1-q)); x0,y0=86+(960-86)*q,50+(540-50)*q; m=days(z,x0,y0); im=fl(place(st(33),.5,.5,z=1.04*z**.42)); im=ash(lc(im,1.1),con=1.08,gain=1.02); s_=max(1,int(2.2*S*z**.5)); e=blur(m,1.2*S*z**.4); hi=np.clip(np.roll(e,(s_,s_),(0,1))-e,0,1)
        im=im*(1-.93*m)[...,None]+hi[...,None]*.42; x_,y_=grid(); u=ss(-4,6,j)*(1-ss(74,96,j)); L_=np.exp(-(((x_/W-.44)/.50)**2+((y_/H-.45)/.60)**2)); im=im*(.10+1.25*L_*u)[...,None]*u; T_=[("1,826 days",.5,.915,72,fadein(f,b_-46,b_-36,b_-22,b_-10))]
    li=float(np.clip(.55+AV[f]*2.,.55,1.)) if k<4 else 1.; im=im*li*(.85+.15*flick(f)); d,_=polar(); im=im*(1-np.clip((d-.42)*.85,0,.8))[...,None]
    if xt: im=inside(im,f,2,xt[0],xt[1],1.,**xt[2])
    g_=float(np.clip(AV[f]*3.,0,1))
    if k in(0,3) and g_>.02: im=haircrack(im,f,hitloop(2,f),HC,.06+1.05*g_**.6,.50+.22*g_,light=.55+.65*g_)       # 残響の音量だけ、ひびが開いている
    if n<40: im=im+math.exp(-n/7.)*np.array([.75,.86,.95],F)*.9
    return after(im,SD["PER"][1]-9,n,30.,.6),T_,c
def verdframe(f):
    im,T_,c=verd(f); a_=SD["VERD"][0]
    if f==N-1: return finish(bloom(im,.62,.7,26,(.5,.65,1.)),f,k1=.03)
    for t_,X,Y,px,e in T_:
        if e>0: im=tx(t_,px=px,X=X,Y=Y,k=e,**{**WX,"track":.06})(im,c)
    im=recede(im,f-a_); g_=a_+hold(f-a_); return finish(im,g_,k1=.036,k2=.044,kc=.008,vig=.32,con=1.03,sat=.95,crush=42)
def frame(f):
    n=section(f)[0]
    return {"CARD":cardframe,"WALL":wallframe,"WAIT":waitframe,"VERD":verdframe}.get(n,hitframe)(f)
G.DRAW=frame
