"""2曲版の仕上げの共通部分。空虚の道具、残像、監視カメラ、裂け目。譜面は環境変数 SCORE で選ぶ"""
import json,os
from base import *
class G: HITS=[]; ROOMF=[]; RAWD=""; SHOT=None; BURNS=[]; ROOM=None; HOLE=None; DRAW=None
KOF={f:k for k,(f0,L) in enumerate(SH) for f in range(f0,f0+L)}
FO={int(k):v for k,v in json.load(open(C+"film/focus.json")).items()}
def A(n,z=1.3,vz=.03,bd="r",dx=0.,dy=0.,**k):
    """自動で決めた切り抜き位置に置く"""
    q=min(FO[n],key=lambda x:abs(float(x)-z)); fx,fy=FO[n][q]; return a(n,fx+dx,fy+dy,z=z,vz=vz,bd=bd,**k)
def raw_reset(): _raw.clear()
_raw={}
def raw(f):
    """仕上げ前の1コマ（高揚の区間）"""
    if f in _raw: return _raw[f]
    k=KOF[f]; im=np.clip(G.SHOT(k).draw(Cx(k,f)),0,4)
    if len(_raw)>6: _raw.pop(next(iter(_raw)))
    _raw[f]=im; return im
def hitno(f):
    for a_,b_,i in G.HITS:
        if a_<=f<b_: return i
    return None
def u8(a_): return (np.clip(a_,0,1)*255).astype(np.uint8)
def rawp(f): return G.RAWD+f"{f:04d}.jpg"
def rawsave(im,f): q=cv2.resize(np.clip(im,0,1),(960,540),interpolation=cv2.INTER_AREA if RES>.55 else cv2.INTER_LINEAR); t_=rawp(f)[:-4]+f".{os.getpid()}.tmp.jpg"; cv2.imwrite(t_,(q*255).astype(np.uint8),[1,90]); os.replace(t_,rawp(f))
def rawload(f):
    """仕上げ前のコマを読む。まだ無いか古ければ、その場で描く。どの範囲をどの順で描いても、同じ絵になる"""
    if G.DRAW and not fresh(rawp(f)): G.DRAW(f)
    q=cv2.imread(rawp(f)); return None if q is None else fl(cv2.resize(q,(W,H),interpolation=cv2.INTER_LINEAR))
def moshin(im,f,c):
    """Iフレームの欠けた切り替わり。前のショットの升目が居残り、新しい映像の動きに引きずられる"""
    if c.f0<1 or hitno(c.f0-1)!=hitno(f): return im
    p0=u8(raw(c.f0-1)); m=Mosh(p0,B=24,gain=2.4); m.step(p0)
    for q in range(c.f0,f+1): o_=m.step(u8(raw(q)))
    r=rng(c.k,88); n_=cv2.GaussianBlur(r.normal(0,1,(45,80)).astype(F),(0,0),2.2); th=np.quantile(n_,1-[.66,.50,.36,.25,.17,.11][min(c.i,5)]); k_=cv2.resize((n_>th).astype(np.uint8),(W,H),interpolation=cv2.INTER_NEAREST)[...,None]
    return np.where(k_>0,fl(o_),im)
def burnin(im,f):
    """目を焼いた光の跡。次の映像に暗く居座る"""
    for s_,t0,n,k in G.BURNS:
        if t0<=f<t0+n: l=blur(np.clip(lum(raw(s_)),0,1),9.); m=np.clip((l-.60)/.40,0,1)**1.5*k*math.exp(-(f-t0)/(n*.42)); im=im*(1-m)[...,None]+m[...,None]*np.array([.10,.17,.03],F)
    return im
# ───────── 空虚
@lru(1)
def _pool(): x_,y_=grid(); return (.40+.86*np.exp(-(((x_/W-.46)/.40)**2+((y_/H-.40)/.46)**2))).astype(F)[...,None]
def ash(a_,con=.98,gain=.92,lift=.012,sat=.30): return grade(a_*_pool(),"ASH",.80,con,gain,sat,.50,lift)
@lru(10)
def _vz(i,z):
    q=G.ROOM(i); w_,h_=max(2,round(W*z)),max(2,round(H*z)); r=cv2.resize(q,(w_,h_),interpolation=cv2.INTER_AREA); x_,y_=(W-w_)//2,(H-h_)//2; return cv2.copyMakeBorder(r,y_,H-h_-y_,x_,W-w_-x_,cv2.BORDER_REPLICATE)
def voidstill(i,z=1.): return G.ROOM(i) if z>=.999 else _vz(i,round(z,4))
def hitloop(i,f,sp=3,k=1.):
    a_,b_,_=[h_ for h_ in G.HITS if h_[2]==i][0]; n=b_-a_-14; q=rawload(a_+int(((f-G.ROOMF[i])*sp)%n)); return np.zeros((H,W,3),F)+.8 if q is None else q
TXV=dict(mode="set",col=(.95,.96,.92),track=.10,sh=.6)
CAPT=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'cap.json'))).get(os.environ.get('SCORE','')[-1:],{})   # 字幕を墨で刷るカットは true、白は false。コマごとに裏返らせない
def spot(c):
    """カットの置き場所。4-1 なら、4小節の1番目のカット"""
    b=bar(c.f0); return f"{b}-{1+sum(bar(f)==b for f,_ in SH[:c.k])}"
def cap(im,t_,Y,e,c,X=.062,px=56,track=.09):
    """左下の字幕。背景が明るいショットでは墨、暗いショットでは白で刷る"""
    m=tmask(t_,"felli",px,X,Y,track,"lb"); h_=np.clip(blur(m,13)*2.4,0,1); l=float((lum(np.clip(im,0,1))*h_).sum()/(h_.sum()+1e-6)); m=m*e; h_=h_*e
    if os.environ.get('CAPLOG'): open(os.environ['CAPLOG'],'a').write(f'{spot(c)} {c.f} {l:.3f}\n')
    if CAPT.get(spot(c),l>.66): im=im*(1-.55*h_)[...,None]+np.array([.86,.92,.95],F)*(.55*h_)[...,None]; return im*(1-m[...,None])+m[...,None]*np.array([.07,.05,.06],F)
    im=im*(1-.85*h_)[...,None]; return im*(1-m[...,None])+m[...,None]*np.array([.85,.91,.93],F)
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
def haircrack(im,f,B_,segs,g_,k_,light=1.):
    """髪の毛ほどのひび。奥に B_ が流れ続けている"""
    m=crackmask(segs,g_,k_)
    if m.max()<=0: return im
    im=refr(im,m,7.); im=im*(1-m)[...,None]+(B_*1.25+.05)*m[...,None]*light; return im+blur(m,16)[...,None]*np.array([.12,.16,.42],F)*light*.9
def plate(k,z=1.,fx=.5,fy=.5): return fl(place(empty() if k==30 else st(k),fx,fy,z=z))
def hold(n,k=14.):
    """粒子の更新がだんだん間遠になり、最後は止まる。空虚では粒子まで静止する"""
    t_=0
    while True:
        s_=max(1,int(t_/k))
        if t_+s_>n: return t_
        t_+=s_
def vanish(f,a,b,t,*p):
    """灯りが一度落ちるあいだに像だけが消える。壁には、見ていた形の残像がしばらく暗く残る"""
    if f<t: return plate(a,*p)
    im=plate(b,*p); m=np.clip(np.abs(plate(a,*p)-im).max(-1)*3.2-.12,0,1); return im*(1-.42*math.exp(-(f-t)/7.5)*blur(m,2.5))[...,None]
# ───────── 監視
def cctv(im,f,k=1.): im=fish(im,.30*k); return grade(im,"CCTV",.86,.92,.94,.4,.45,.0)
def osd(im,cam,f,extra="",c=None):
    ff=(f*7)%30; c=c or Cx(KOF[f],f); T=[(cam,.032,.045,"lt"),(f"1887-07-0{1+(f//9)%9}  03:33:{33+f//30%27:02d}:{ff:02d}",.968,.045,"rt"),("REC",.052,.945,"lb"),(extra,.968,.945,"rb")]
    for t_,X,Y,an in T:
        if t_: im=tx(t_,font="vt",px=50,X=X,Y=Y,anc=an,mode="set",col=(.86,.93,.86),k=.9)(im,c)
    if (f//15)%2: x_,y_=grid(); d=np.hypot(x_-.038*W,y_-.928*H); im=im+np.clip(9*S-d,0,1)[...,None]*np.array([.1,.1,1.],F)
    return im
def tag(o_,x0,y0,x1,y1,lab,col=(64,255,92)):
    """検出枠。テープの乱れの外側に、機械の確信だけがくっきり乗る"""
    a_,b_,c_,d_=[int(round(v)) for v in (x0*W,y0*H,x1*W,y1*H)]; L=int(min(c_-a_,d_-b_)*.24); th=max(1,int(round(4.6*S))); o_=o_.copy()
    for (px,py),(sx,sy) in (((a_,b_),(1,1)),((c_,b_),(-1,1)),((a_,d_),(1,-1)),((c_,d_),(-1,-1))): cv2.line(o_,(px,py),(px+sx*L,py),col,th,cv2.LINE_AA); cv2.line(o_,(px,py),(px,py+sy*L),col,th,cv2.LINE_AA)
    cv2.rectangle(o_,(a_,b_),(c_,d_),tuple(int(v*.7) for v in col),max(1,int(1.4*S)),cv2.LINE_AA); g_=glyph(lab,"vt",46); ys,xs=np.where(g_>40); g_=g_[ys.min():ys.max()+1,xs.min():xs.max()+1]; h_,w_=g_.shape; pd=int(8*S); X0=min(max(0,a_-th//2),max(0,W-w_-2*pd)); Y1=min(H,max(h_+2*pd,b_-th//2)); Y0=Y1-h_-2*pd; X1=min(W,X0+w_+2*pd); o_[Y0:Y1,X0:X1]=col
    xe=min(W,X0+pd+w_); q=g_[:,:xe-X0-pd].astype(F)[...,None]/255; r_=o_[Y0+pd:Y0+pd+h_,X0+pd:xe]; o_[Y0+pd:Y0+pd+h_,X0+pd:xe]=(r_*(1-q)+q*np.array([6,20,8],F)).astype(np.uint8); return o_
# ───────── 高揚の壊れ方
def damage(im,f,c,dens,amp=1.):
    r=rng(f,82); u=r.random()
    if u<dens*.42: return fbk(.10+.32*r.random()*amp,int(r.integers(2,7)),.12+.12*r.random(),int(r.choice([40,60,80,120])))(im,c)
    if u<dens*.72: return tear(im,f,(.5+.9*r.random())*amp,int(r.integers(5,20)))
    if u<dens*.86: return im*.35+jpg(im,int(r.integers(3,9)),.3,f,int(r.integers(1,4)))*.65
    if u<dens: return psort(im,.30,.92,500*r.random()+120,r.random()<.5,r.random()<.5,f)
    return im
def kickshake(im,f,k=1.,rot=0.):
    r=rng(f,81); e=(.9*KE[f]+2.4*SL[f])*k; X_,Y_=r.normal(0,1,2)*(3+17*e*.55)*S; zz=1.012+(.020*KE[f]+.045*SL[f])*k
    im=cv2.warpAffine(im,aff(W,H,.5,.5,W/2+X_,H/2+Y_,zz,r.normal()*.35*e+rot),(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101)
    return (rgb(im,.004+.010*e,dx=r.normal()*6*e) if e>.35 else im),r
def disc(im,room,r,X=.5,Y=.5,rim=1.,sh=.93):
    """円い穴を開けて room を見せる。縁に色のずれた光、外側に影"""
    if r<=0: return im
    x_,y_=grid(); d=np.hypot((x_-X*W)/H,(y_-Y*H)/H); e=1.3/H; m=np.clip((r-d)/e+.5,0,1); k=max(r*.42,.012); sh_=1-sh*np.exp(-np.maximum(d-r,0)/k)*(d>r*.98); rc=np.exp(-((d-r)/(.0022+.012*r))**2)*.55*min(1.,r*14)*rim
    im=im*sh_[...,None]; im=im*(1-m)[...,None]+room*m[...,None]; q=max(1,int(2*S)); im[...,2]+=rc*.9; im[...,1]+=np.roll(rc,q,1)*.35; im[...,0]+=np.roll(rc,-q,1)*.55; return im
def shake8(o_,f): return o_
