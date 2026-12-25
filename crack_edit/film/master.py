"""1コマを仕上げるまで。高揚（HIT）と空虚（VOID）は互いの中に入れ子になっている"""
from edl import *
import edl
RAWD=C+f"out/raw_s_{RES:g}/"; os.makedirs(RAWD,exist_ok=True)
KOF={}
for k,(f0,L) in enumerate(SH):
    for f in range(f0,f0+L): KOF[f]=k
_raw={}
def raw(f):
    """仕上げ前の1コマ（高揚の区間だけ）"""
    if f in _raw: return _raw[f]
    k=KOF[f]; s_=shot(k); c=Cx(k,f); im=np.clip(s_.draw(c),0,4)
    if len(_raw)>5: _raw.pop(next(iter(_raw)))
    _raw[f]=im; return im
HITS=[(240,624,0),(768,1056,1),(1248,1485,2)]; ROOMF=[624,1056,1488]
def rawsave(im,f): q=cv2.resize(np.clip(im,0,1),(960,540),interpolation=cv2.INTER_AREA if RES>.55 else cv2.INTER_LINEAR); t_=RAWD+f"{f:04d}.{os.getpid()}.tmp.jpg"; cv2.imwrite(t_,(q*255).astype(np.uint8),[1,90]); os.replace(t_,RAWD+f"{f:04d}.jpg")
def rawload(f):
    """仕上げ前のコマを読む。まだ無いか古ければ、その場で描く。どの範囲をどの順で描いても、同じ絵になる"""
    p_=RAWD+f"{f:04d}.jpg"
    if hitno(f) is not None and not fresh(p_): hitframe(f)
    q=cv2.imread(p_); return None if q is None else fl(cv2.resize(q,(W,H),interpolation=cv2.INTER_LINEAR))
def hitno(f): 
    for a_,b_,i in HITS:
        if a_<=f<b_: return i
    return None
GE={240:dict(prev=235,seed=101,cx=.45,cy=.36,sp=17,rate=2.4,dur=8),420:dict(prev=411,rate=2.0,dur=14,seed=102,cx=.5,cy=.42,sp=13),564:dict(rate=2.5,dur=9,seed=103,cx=.52,cy=.5,sp=19),768:dict(seed=104,cx=.5,cy=.5,sp=21,spread=760),840:dict(rate=1.9,seed=105,cx=.36,cy=.55,sp=13),912:dict(rate=2.6,dur=9,seed=106,cx=.5,cy=.5,sp=17),936:dict(rate=2.3,dur=11,seed=107,cx=.62,cy=.4,sp=15),960:dict(rate=1.8,seed=108,cx=.47,cy=.45,sp=15),1248:dict(seed=109,cx=.5,cy=.5,sp=23,spread=820),1380:dict(rate=1.8,seed=110,cx=.44,cy=.55,sp=15)}
GD=15
def holer(f):
    """瞳孔の半径（画面の高さ比）。小節ごとに散大し、最後に画面を呑む"""
    i=hitno(f)
    if i is None: return 0.
    a_,b_,_=HITS[i]; p_=(f-a_)/(b_-a_); st_=math.floor(p_*(b_-a_)/48)/((b_-a_)/48); base=[.016,.022,.030][i]*math.exp(math.log([9.,7.,6.][i])*(.6*st_+.4*p_)); r=base*(1+.16*KE[f])
    n=[13,13,20][i]; q=clamp((f-(b_-n))/(n-1)); return r+(1.12-r)*q**2.6 if q>0 else r
def hole(im,f):
    i=hitno(f); r=holer(f)
    if r<=0: return im
    room=voidstill(i,z=min(1.,max(2.3*r,.02)) if r<.44 else 1.); d,_=polar(); e=1.3/H
    m=np.clip((r-d)/e+.5,0,1); k=max(r*.42,.012); sh_=1-.93*np.exp(-np.maximum(d-r,0)/k)*(d>r*.98); rimc=np.exp(-((d-r)/(.0022+.012*r))**2)*.55*min(1.,r*14)
    im=im*sh_[...,None]; im=im*(1-m)[...,None]+room*m[...,None]
    im[...,2]+=rimc*.9; im[...,1]+=np.roll(rimc,max(1,int(2*S)),1)*.35; im[...,0]+=np.roll(rimc,-max(1,int(2*S)),1)*.55; return im
CN=[veins(701,.5,.5,n=7,ln=1500,wd=5.,br=.30),veins(733,.5,.5,n=8,ln=1600,wd=6.,br=.34),veins(761,.5,.5,n=9,ln=1700,wd=6.5,br=.36)]
def netcrack(im,f):
    """画面そのもののひび。瞳孔から外へ伸び、中には静かな部屋が見える"""
    i=hitno(f); a_,b_,_=HITS[i]; p_=(f-a_)/(b_-a_); g_=.10+.95*p_**.8; m=crackmask(CN[i],g_,.42+.65*p_); room=voidstill(i,z=1.); im=refr(im,m,9.)
    dk=np.clip(np.roll(m,(max(1,int(2.2*S)),max(1,int(1.6*S))),(0,1))-m,0,1); im=im*(1-.75*dk)[...,None]; return im*(1-m)[...,None]+(room*1.06+.06)*m[...,None]
def u8(a_): return (np.clip(a_,0,1)*255).astype(np.uint8)
def moshin(im,f,c):
    """Iフレームの欠けた切り替わり。前のショットの升目が居残り、新しい映像の動きに引きずられる"""
    if c.f0<1 or hitno(c.f0-1)!=hitno(f): return im
    p0=u8(raw(c.f0-1)); m=Mosh(p0,B=24,gain=2.4); m.step(p0)
    for q in range(c.f0,f+1): o_=m.step(u8(raw(q)))
    r=rng(c.k,88); bw,bh=80,45; n_=cv2.GaussianBlur(r.normal(0,1,(bh,bw)).astype(F),(0,0),2.2); th=np.quantile(n_,1-[.66,.50,.36,.25,.17,.11][min(c.i,5)]); k_=cv2.resize((n_>th).astype(np.uint8),(W,H),interpolation=cv2.INTER_NEAREST)[...,None]
    return np.where(k_>0,fl(o_),im)
BURNS=[(250,258,22,.55),(870,874,18,.5),(1268,1272,16,.42)]
def burnin(im,f):
    """目を焼いた光の跡。次の映像に暗く居座る"""
    for s_,t0,n,k in BURNS:
        if t0<=f<t0+n: l=blur(np.clip(lum(raw(s_)),0,1),9.); m=np.clip((l-.60)/.40,0,1)**1.5*k*math.exp(-(f-t0)/(n*.42)); im=im*(1-m)[...,None]+m[...,None]*np.array([.10,.17,.03],F)
    return im
EXF={26:(1.30,.72,.85),27:(1.24,.72,.85),28:(1.22,.72,.8),29:(1.10,.68,.95),30:(1.,.66,1.05)}   # 火の区間の中間調の締め、にじみのしきい値、にじみの量
def hitframe(f,save=True):
    k=KOF[f]; s_=shot(k); c=Cx(k,f); im=raw(f)
    if c.b in(10,27,29,30) or c.L==1:
        q=f-1
        if q in KOF and shot(KOF[q]) and hitno(q)==hitno(f): pv=raw(q); pv=cv2.warpAffine(pv,aff(W,H,.5,.5,W/2,H/2,1.03),(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); im=np.maximum(im,pv*.42)
    for g0,kw in GE.items():
        if g0<=f<g0+kw.get('dur',GD): kw=dict(kw); kw.pop('dur',0); rt=kw.pop('rate',1.15); pr=kw.pop("prev",g0-1); A_=raw(pr) if hitno(pr) is not None or section(pr)[0]=="PRO" else voidframe(pr,False); im=shatter(A_,im,(f-g0)/30*rt+.035,**kw,push=.8,spin=3.,delay=.13,glint=3.,shadow=.7)
    for t0,(w_,n_,q_) in TOP.items():
        if t0<=f<t0+n_: im=q_(im,c)
    if hitno(f) is not None:
        if not any(g0-1<=f<g0+kw.get('dur',GD) for g0,kw in GE.items()) and c.L>1 and rng(c.k,87).random()<[.12,.25,.16][hitno(f)] and c.b not in(7,12,19,20,28,30) and not any(getattr(x_,'txt',0) for x_ in s_.fx): im=moshin(im,f,c)
        im=burnin(im,f)
    if save: rawsave(im,f)
    i=hitno(f)
    if i is None: return prof(im,f,c)
    r=rng(f,81); e=.9*KE[f]+2.4*SL[f]; X_,Y_=r.normal(0,1,2)*(3+17*e*.55)*S; zz=1.012+.020*KE[f]+.045*SL[f]
    im=cv2.warpAffine(im,aff(W,H,.5,.5,W/2+X_,H/2+Y_,zz,r.normal()*.35*e),(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101)
    if c.b>=7 and any(f==b_*48+p_ for b_ in(c.b,) for p_ in SNARE.get(b_,[])) and r.random()<.62: im=grade(inv(im),str(r.choice(['ACID','VIO','HOT'])),.86,1.15,1.05)
    if e>.35: im=rgb(im,.004+.010*e,dx=r.normal()*6*e)
    ph=c.p; u=r.random(); dens=[.20,.30,.30][i]
    if u<dens*.42: im=fbk(.10+.32*r.random(),int(r.integers(2,7)),.12+.12*r.random(),int(r.choice([40,60,80,120])))(im,c)
    elif u<dens*.72: im=tear(im,f,.5+.9*r.random(),int(r.integers(5,20)))
    elif u<dens*.86: im=im*.35+jpg(im,int(r.integers(3,9)),.3,f,int(r.integers(1,4)))*.65
    elif u<dens: im=psort(im,.30,.92,500*r.random()+120,r.random()<.5,r.random()<.5,f)
    ex,bt,bk=EXF.get(c.b,(1.,[.70,.74,.60][i],[.95,.8,1.25][i])); im=bloom(np.maximum(im,0)**ex if ex!=1. else im,bt,bk,24,(.40,.62,1.)); wt=ss(.80,1.,ph) if i in(0,2) else 0.
    if wt: im=im*(1+.45*wt)+.10*wt
    if r.random()<.5: im=scratches(im,f,.55)
    if 1464<=f<1480: im=np.clip(im,0,1)*1.45; m_=oword("HOLE",545.,r=round(holer(f),4)); im=im*(1-m_[...,None])+m_[...,None]*np.array([.03,.02,.16],F)
    im=netcrack(im,f); im=hole(im,f)
    return finish(im,f,k1=.042+.008*i,k2=.032,kc=.012,vig=.10,con=1.05,sat=[1.05,1.08,1.05][i])
PT=[("And, behold,",.062,.845,99,153),("the LORD passed by,",.062,.905,112,153),("and a great and strong wind",.062,.845,168,216),("rent the mountains,",.062,.905,181,216)]
def prof(im,f,c):
    if c.k==FIRST[2]+14: return np.zeros((H,W,3),np.uint8)
    im=im*(.34+.66*flick(f)); 
    if f>=230: m=crackmask(veins(909,.45,.36,n=9,ln=1500,wd=4.5),(f-229)/6*1.05); im=refr(im,m,18.); im=im+m[...,None]*np.array([.86,.95,1.],F)*1.2; im=bloom(im,.7,.9,20)
    im=bloom(im,.62,.42,30,(.6,.7,1.)); im=scratches(im,f,.4) if rng(f,2).random()<.35 else im
    for t_,X,Y,a_,b_ in PT:
        e=ss(a_-1,a_+4,f)*(1-ss(b_-4,b_,f))
        if e>0: im=tx(t_,font="felli",px=56,X=X,Y=Y,anc="lb",mode="set",col=(.93,.91,.85),track=.09,k=e,sh=.85)(im,c)
    return finish(im,f,k1=.050,k2=.040,kc=.010,vig=.72,con=1.05,sat=.9)
# ───────── 空虚
CR=lambda pal,**k:(lambda a_:grade(a_,pal,.86,**k))
@lru(1)
def _pool(): x_,y_=grid(); return (.40+.86*np.exp(-(((x_/W-.46)/.40)**2+((y_/H-.40)/.46)**2))).astype(F)[...,None]
def ash(a_,con=.98,gain=.92,lift=.012,sat=.30): return grade(a_*_pool(),"ASH",.80,con,gain,sat,.50,lift)
@lru(3)
def _full(i):
    """それぞれの空虚の、最初の1枚。高揚のあいだ瞳孔の中に見えている部屋"""
    if i==1: return grade(cctv(fl(cv2.resize(pcut("birbeck_street_underpass",20,-4,92,0.,6.0),(W,H))),0),"ASH",.35,1.,1.05,.8)
    return ash(lc(fl(place(empty() if i==2 else st(0),z=1.)),.7))
@lru(10)
def _vz(i,z):
    q=_full(i); w_,h_=max(2,round(W*z)),max(2,round(H*z)); r=cv2.resize(q,(w_,h_),interpolation=cv2.INTER_AREA); x_,y_=(W-w_)//2,(H-h_)//2; return cv2.copyMakeBorder(r,y_,H-h_-y_,x_,W-w_-x_,cv2.BORDER_REPLICATE)
def voidstill(i,z=1.): return _full(i) if z>=.999 else _vz(i,round(z,4))
def hitloop(i,f,sp=3):
    a_,b_,_=HITS[i]; n=b_-a_-14; q=rawload(a_+int(((f-ROOMF[i])*sp)%n)); return np.zeros((H,W,3),F)+.8 if q is None else q
TXV=dict(mode="set",col=(.95,.96,.92),track=.10,sh=.6)
def fadein(f,a_,b_,o0,o1): return ss(a_,b_,f)*(1-ss(o0,o1,f))
def recede(im,n,k=1.):
    """音と光が遠のく。直後は視野の端から暗く溶け、少しずつ静止に慣れていく"""
    e=math.exp(-n/9.)*k; d,_=polar()
    if e>.03: im=im*(1-e*.5)+blur(im,26*e)*e*.5; im=cv2.warpAffine(im,aff(W,H,.5,.5,W/2,H/2,1+.05*e),(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    return im*(1-np.clip((d-.42)*(.55+.6*e),0,.8))[...,None]
def after(im,src,n,tau=26.,k=.55):
    """網膜の残像。最後に見た光が、暗い穴になって残る"""
    e=k*math.exp(-n/tau)
    if e<.02: return im
    q=rawload(src)
    if q is None: return im
    l=blur(lum(np.minimum(q,1)),7); l=np.clip((l-.45)*1.9,0,1)[...,None]; return im*(1-l*e)+l*e*np.array([.16,.26,.13],F)
def haircrack(im,f,i,segs,g_,k_,seedo=0,light=1.):
    m=crackmask(segs,g_,k_); 
    if m.max()<=0: return im
    B_=hitloop(i,f); im=refr(im,m,7.); im=im*(1-m)[...,None]+(B_*1.25+.05)*m[...,None]*light; return im+blur(m,16)[...,None]*np.array([.12,.16,.42],F)*light*.9
from voids import *
def voidframe(f,fin=True):
    n,_,a_,_=section(f); im=VFN[n](f); return im if not fin else VFIN[n](im,f)
def frame(f):
    n=section(f)[0]
    if n in("PRO","HIT1","HIT2","HIT3"):
        if f>=1485 and n=="HIT3": return np.zeros((H,W,3),np.uint8)
        return hitframe(f)
    if n=="WARN": return warnframe(f)
    return voidframe(f)
