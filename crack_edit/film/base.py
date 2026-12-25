"""編集表のための語彙。素材を呼ぶ関数、見た目（LOOK）、効果（FX）、文字。どれも「そのショットの文脈 c」を受け取って絵を返す"""
from eng import *
import importlib
_S=importlib.import_module(os.environ.get("SCORE","score")); globals().update({k:v for k,v in vars(_S).items() if not k.startswith("_")})   # 譜面は曲ごとに差し替える
from eng import rng
CI={int(k):v for k,v in json.load(open(C+"film/circ.json")).items()}; BLOCK=set(json.load(open(C+"film/block.json")))
_NEW=max(os.path.getmtime(p_) for d_ in ("film/","mv/") for p_ in (C+d_+q_ for q_ in os.listdir(C+d_)) if p_.endswith((".py",".json")))
def fresh(p_): return os.path.exists(p_) and os.path.getmtime(p_)>=_NEW                                  # コードや編集表を直す前に描いた絵は、古いとみなす
try: TRIM=json.load(open(C+"film/trim.json"))
except Exception: TRIM={}
USED={}
def led(x,c): USED.setdefault(x,set()).add(c.k)
SH=shots()
def _env(ev,tau,ln=26):
    e=np.zeros(N+60)
    for h in ev:
        for j in range(ln): e[h+j]=max(e[h+j],math.exp(-j/tau))
    return e
if hasattr(_S,"KICK"):
    KE=_env([b*48+p for b,q in KICK.items() for p in q],2.4); SE=_env([b*48+p for b,q in SNARE.items() for p in q],2.); SL=_env(SLAM,4.5)
    def bar(f): return f//48
    def barf(b,q=0): return b*48+q*3
    def phase(f): return (f%12)/12
class Cx:
    """1コマ分の文脈"""
    def __init__(c,k,f): c.k=k; c.f=f; c.f0,c.L=SH[k]; c.i=f-c.f0; c.v=(c.i+.5)/c.L; c.b=bar(f); c.sec,c.p,c.a,c.z=section(f); c.q=f-barf(c.b); c.R=.17*(3.1**phase(f)); c.rot=((f-c.a)*.55)%360; c.r=rng(k,77); c.lv=RES
    def at(c,f): return Cx(c.k,f)
EXT={}  # クリップごとの必要コマ数（前処理で使う）
def trim(i,name):
    x0,y0,x1,y1,s=TRIM.get(name,(0,0,1,1,(4/3)/(i.shape[1]/i.shape[0]) if i.shape[1]/i.shape[0]<1.35 and i.shape[1]<500 else 1.)); h,w=i.shape[:2]; i=i[int(y0*h):int(y1*h),int(x0*w):int(x1*w)]
    return cv2.resize(i,(int(i.shape[1]*s),i.shape[0]),interpolation=cv2.INTER_LINEAR) if abs(s-1)>.02 else i
# ───────── 素材を呼ぶ
def _ck(n): assert n not in BLOCK,f"{n}番は権利を確かめられなかった画像なので使わない"; return n
def a(n,fx=.5,fy=.5,z=1.12,vz=.022,vx=0.,vy=0.,rot=0.,vr=0.,flip=False,bd="r",X=.5,Y=.5,fit="cover",big=False):
    _ck(n)
    def q(c): led(n,c); i=orig(n) if big else still(n); return fl(place(i,fx+vx*c.i,fy+vy*c.i,X,Y,z*(1+vz)**c.i,rot+vr*c.i,flip,bd,fit))
    return q
SPACE={549,553,558,561,563,565,566,838,839,841,850,846,573,481,856,862}
def o(n,R=None,rot=0.,bd=None,flip=False,spin=1.):
    _ck(n); bd=bd or ("0" if n in SPACE else "e")
    def q(c): led(n,c); return fl(ring(still(n),CI[n],R=(R(c) if callable(R) else R) or c.R,rot=rot+c.rot*spin,bd=bd,flip=flip))
    return q
def p(n,tz=.0,vt=.035,tx=0.,ty=0.,vx=0.,vy=0.,fx=.5,fy=.5,z=1.06):
    _ck(n)
    def q(c): led(n,c); return para(n,fx,fy,z,tz+vt*c.i,tx+vx*c.i,ty+vy*c.i)
    return q
def v(name,t0=0.,sp=1.,z=1.05,fx=.5,fy=.5,vz=.01,vx=0.,vy=0.,flip=False,rot=0.,X=.5,Y=.5,off=0,n=None):
    def q(c):
        m=n or c.L+off+1; EXT[name,round(t0,2),sp]=max(EXT.get((name,round(t0,2),sp),0),m); led("v:"+name,c); return fl(place(trim(vid(name,t0,c.i+off,m,sp),name),fx+vx*c.i,fy+vy*c.i,X,Y,z*(1+vz)**c.i,rot,flip))
    q.vid=(name,t0,sp,off,n); return q
def vo(name,t0,ci,sp=1.,R=None,spin=0.,off=0,n=None,bd="e"):
    def q(c): m=n or c.L+off+1; led("v:"+name,c); return fl(ring(trim(vid(name,t0,c.i+off,m,sp),name),ci,R=(R(c) if callable(R) else R) or c.R,rot=c.rot*spin,bd=bd))
    q.vid=(name,t0,sp,off,n); return q
_cg={}
def _cgl(d):
    if d not in _cg:
        if d in("er","ec"): _cg[d]=sorted(int(os.path.basename(x)[1:-4]) for x in glob.glob(C+f"cg/f/eye/{d[1]}*.png"))
        else: _cg[d]=cgn(d)
    return _cg[d]
CGLOG=os.environ.get("CGLOG")
def cgi(d,k,alpha=False):
    if CGLOG: open(CGLOG,"a").write(f"{d} {k}\n")
    L=_cgl(d)
    if not L: 
        i=np.zeros((540,960,4 if alpha else 3),np.uint8); i[...]=40; cv2.putText(i,f"{d} {k}",(260,300),0,3,(90,90,255)+((255,) if alpha else ()),6); i[...,3:]=255; return i
    k=min(L,key=lambda x:abs(x-k)); return cg("eye",f"{d[1]}{k:03d}",alpha) if d in("er","ec") else cg(d,k,alpha)
def g(d,i0=0,st_=1.,z=1.02,vz=.008,fx=.5,fy=.5,X=.5,Y=.5,rot=0.,vr=0.,flip=False,hold=1,jit=0.,loop=0):
    def q(c):
        led("cg:"+d,c); k=int(i0+(c.i//hold*hold)*st_); k=k%loop if loop else k; r=rng(c.f,5); return fl(place(cgi(d,k),fx,fy,X+jit*r.normal()/100,Y+jit*r.normal()/60,z*(1+vz)**c.i,rot+vr*c.i+jit*r.normal()*.5,flip))
    return q
EP=json.load(open(C+"cg/eye_p.json"))
def eye(i0=0,st_=1.,R=None,mode="er",z=None,rot=0.):
    """瞳孔のCG。Rを渡すと瞳孔の半径を画面の円に合わせる"""
    def q(c):
        led("cg:eye",c); k=int(clamp(i0+c.i*st_,0,47)); im=cgi(mode,k)
        if z is not None: return fl(place(im,z=z*(1+.01)**c.i,rot=rot))
        rp=float(EP.get(str(k),.5))*308/960; return fl(ring(im,(.5,.5,rp),R=(R(c) if callable(R) else R) or c.R,rot=rot,bd="r"))
    return q
def t(k,z=1.0,vz=.002,fx=.5,fy=.5,X=.5,Y=.5,flip=False):
    def q(c):
        led(f"cg:st{k}",c)
        try: i=st(k)
        except IndexError: i=cv2.addWeighted(st(1),.6,np.full_like(st(1),(k*37%255,k*91%255,k*53%255)),.4,0); cv2.putText(i,str(k),(500,600),0,9,(0,0,255),20)
        return fl(place(i,fx,fy,X,Y,z*(1+vz)**c.i,0,flip))
    return q
@lru(1)
def empty():
    """像が立っていた部屋から像だけが消えた1枚。床に、台座の輪郭どおりに埃の積もっていない跡が残る"""
    i=st(30).astype(F); h,w=i.shape[:2]; u=w/960; r=rng(30,4); P=np.array([[500.9,454.8],[498.5,442.1],[497.2,437.5],[490.4,437.],[436.7,437.4],[428.8,437.6],[427.,442.5],[426.7,446.4],[427.5,453.9],[428.6,457.6],[441.,462.7],[448.2,463.3],[462.7,463.4],[481.,462.4],[486.2,461.9]])*u
    m=np.zeros((h,w),np.uint8); cv2.fillPoly(m,[np.round(P*16).astype(np.int32)],255,cv2.LINE_AA,4); m=cv2.GaussianBlur(m,(0,0),max(.4,.45*u)).astype(F)/255; o_=cv2.GaussianBlur(m,(0,0),1.6*u); rim=np.clip(o_-m,0,1)
    n=cv2.resize(fbm(41,60,4,w=w//2,h=h//2),(w,h)); i=i*(1-.52*m)[...,None]+(rim*np.clip(.8+.5*n,0,2))[...,None]*np.array([84,88,90],F)
    for _ in range(70): x_,y_=int((464+r.normal(0,17))*u),int((450+r.normal(0,5))*u); i[y_:y_+max(1,int(.5*u)),x_:x_+max(1,int(r.uniform(.4,1.1)*u))]=r.uniform(120,235)
    return np.clip(i,0,255).astype(np.uint8)
def lc(im,k=1.2,s=46):
    """局所コントラスト。全体は沈んだまま、壁の傷だけを起こす"""
    return np.maximum(im+(im-blur(im,s))*k,0)
@lru(24)
def pcut(name,yaw,pitch,fov,roll,ex): return hcut(hdri(name),yaw,pitch,fov,int(W*1.12)//2*2,int(H*1.12)//2*2,roll,ex)
def hcut(E,yaw,pitch,fov,w,h,roll,ex):
    HH,WW=E.shape[:2]; f=.5*w/np.tan(np.radians(fov)/2); x,y=np.meshgrid((np.arange(w)+.5-w/2)/f,(np.arange(h)+.5-h/2)/f); d=np.stack([x,-y,np.ones_like(x)],-1); d/=np.linalg.norm(d,axis=-1,keepdims=True)
    for th,(i,j) in ((roll,(0,1)),(-pitch,(1,2))):
        c_,s_=np.cos(np.radians(th)),np.sin(np.radians(th)); e=d.copy(); e[...,i]=d[...,i]*c_-d[...,j]*s_; e[...,j]=d[...,i]*s_+d[...,j]*c_; d=e
    lon=np.arctan2(d[...,0],d[...,2])+np.radians(yaw); lat=np.arcsin(np.clip(d[...,1],-1,1)); i=cv2.remap(E,((lon/(2*np.pi)+.5)%1*WW-.5).astype(F),((.5-lat/np.pi)*HH-.5).astype(F),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
    x=np.maximum(i,0)*ex; x=x*(2.51*x+.03)/(x*(2.43*x+.59)+.14); return (np.clip(x,0,1)**(1/2.2)*255).astype(np.uint8)
def h(name,yaw,pitch=0.,fov=75.,roll=0.,ex=1.,z=1.,vz=.004,vx=0.):
    def q(c): led("h:"+name,c); return fl(place(pcut(name,yaw,pitch,fov,roll,ex),.5+vx*c.i,.5,z=z*(1+vz)**c.i))
    return q
def x(name,z=1.,vz=.02,fx=.5,fy=.5,rot=0.):
    def q(c): led("t:"+name,c); return fl(place(tex(name),fx,fy,z=z*(1+vz)**c.i,rot=rot))
    return q
def cut(n,X=.5,Y=.5,hh=.9,rot=0.,vz=.02,vr=0.,vx=0.,vy=0.,jit=0.,flip=False,fx=.5,fy=.5,rim=(.25,.12,1.),rk=.9):
    """切り抜き。縁に光を回す。戻り値は4チャンネル"""
    _ck(n)
    def q(c):
        led(n,c); i=still(n); m=matte(n); r=rng(c.f,6); hi,wi=i.shape[:2]; k=hh*H/hi*(1+vz)**c.i; l=lvl(k); i=mip("s",n,l); m=mip("m",n,l); h2,w2=i.shape[:2]; k*=hi/h2; M=aff(w2,h2,fx,fy,(X+vx*c.i+jit*r.normal()/90)*W,(Y+vy*c.i+jit*r.normal()/60)*H,k,rot+vr*c.i+jit*r.normal()*.8,flip)
        I=fl(warp(i,M,"e")); A=fl(warp(m,M,"0")); A=np.clip((A-.35)*2.6,0,1)
        if rk: E=np.clip(blur(A,7)*1.5,0,1)*(1-A*.86); I=I+(np.clip(blur(1-A,9)-.12,0,1)*rk*1.3)[...,None]*np.array(rim,F); return np.dstack([I,np.maximum(A,E*.0)])
        return np.dstack([I,A])
    return q
def cell(n,w,h_,z=1.,fx=.5,fy=.5):
    i=still(n); hi,wi=i.shape[:2]; k=max(w/wi,h_/hi)*z; l=lvl(k); i=mip("s",n,l); h2,w2=i.shape[:2]; k*=wi/w2; return cv2.warpAffine(i,aff(w2,h2,fx,fy,w/2,h_/2,k),(w,h_),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
def poly(ns,nx,ny,gap=5,swap=.4,cr=True):
    """祭壇画の多翼パネル。升目ごとに別の絵が入り、コマごとに一部が差し替わる"""
    [_ck(n) for n in ns]
    def q(c):
        o_=np.zeros((H,W,3),np.uint8); xs=np.linspace(0,W,nx+1).astype(int); ys=np.linspace(0,H,ny+1).astype(int); G=max(1,int(gap*S))
        for j in range(ny):
            for i in range(nx):
                s=j*nx+i; r=rng(c.k,s); sh_=int(r.random()*4+c.i*swap*(.5+r.random())); n=ns[(s+sh_*7)%len(ns)]; led(n,c); w,h_=xs[i+1]-xs[i]-G,ys[j+1]-ys[j]-G
                if n in CI: ci=CI[n]; I=still(n); hi,wi=I.shape[:2]; k=.34*h_/(ci[2]*wi)*(1+.03*c.i); l=lvl(k); I=mip("s",n,l); k*=wi/I.shape[1]; e=cv2.warpAffine(I,aff(I.shape[1],I.shape[0],ci[0],ci[1],w/2,h_/2,k),(w,h_),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
                else: e=cell(n,w,h_,1.08*(1+.03*c.i))
                o_[ys[j]+G//2:ys[j]+G//2+h_,xs[i]+G//2:xs[i]+G//2+w]=e
        return fl(o_)
    return q
def trip(l,m,r,w=(.27,.46,.27),gap=9):
    """三連祭壇画"""
    def q(c):
        o_=np.zeros((H,W,3),F); x0=0
        for b,k in zip((l,m,r),w): I=b(c); I=I[...,:3]; ww=int(k*W); g_=int(gap*S); s=(W-ww)//2; o_[g_:H-g_,x0+g_//2:x0+ww-g_//2]=I[g_:H-g_,s+g_//2:s+ww-g_//2]; x0+=ww
        return o_
    return q
def black(c): return np.zeros((H,W,3),F)
def const(col): 
    def q(c): o_=np.empty((H,W,3),F); o_[:]=col[::-1]; return o_
    return q
# ───────── 見た目
def _au(a_,hi=False): return inv(a_) if (float(lum(a_[::8,::8]).mean())>.46)!=hi else a_
def lines(a_,k=6.2,s=20): l=lum(a_); return np.clip((blur(l,s)-l-.022)*k,0,1.35)
def _col(m,c1,c2=(1.,1.,1.),p=2.2): m=m[...,None]; return (m*np.array(c1[::-1],F)*(1-m**p)+m**p*np.array(c2[::-1],F)*m)
DUO=[((.03,0,.02),(1.,.09,.05)),((.93,.02,.03),(1.,.98,.92)),((.05,0,.09),(.62,.95,.22)),((.30,0,.42),(1.,.92,.8)),((0,0,0),(1.,1.,.96)),((.55,0,.02),(1.,.62,.12))]
def duo(x_,j): p_,q_=DUO[j%len(DUO)]; return x_*np.array(q_[::-1],F)+(1-x_)*np.array(p_[::-1],F)
def _wl(a_):
    """白熱した地に、像が細い線の焼け跡として残る"""
    m=np.clip(lines(a_,8.5,16)+edges(a_,2.2)*.5,0,1)[...,None]; t_=(.80+.20*np.clip(lum(a_)*1.3,0,1))[...,None]; return (1-(1-t_)*np.array([1.,.62,.25],F))*(1-m)+m*np.array([.05,.04,.34],F)
LOOK=dict(
 id=lambda a,c:a, raw=lambda a,c:grade(a,"BLOOD",0.,1.28,1.12,1.32), n=lambda a,c:grade(a,"BLOOD",0.,1.12,1.02,1.), hc=lambda a,c:grade(a,"BLOOD",.14,1.38,1.36,1.42,.34), ey=lambda a,c:grade(a,"BLOOD",.16,1.28,.74,1.3,.42), eh=lambda a,c:grade(a,"HOT",.45,1.2,.86,1.2,.42), bl=lambda a,c:grade(a,"BLOOD",1.,1.38,1.16), b5=lambda a,c:grade(a,"BLOOD",.62,1.34,1.16,1.25), hot=lambda a,c:grade(a,"HOT",1.,1.25,1.02), h5=lambda a,c:grade(a,"HOT",.6,1.25,1.2,1.3),
 red=lambda a,c:grade(a,"RED",1.,1.35,1.12), ac=lambda a,c:grade(a,"ACID",1.,1.35,1.12), a5=lambda a,c:grade(a,"ACID",.6,1.3,1.12,1.3), vi=lambda a,c:grade(a,"VIO",1.,1.35,1.14), v5=lambda a,c:grade(a,"VIO",.6,1.3,1.14,1.3), si=lambda a,c:grade(a,"SICK",1.,1.35,1.1),
 neg=lambda a,c:grade(inv(a),"BLOOD",1.,1.3,1.06), nac=lambda a,c:grade(inv(a),"ACID",1.,1.3,1.02), nvi=lambda a,c:grade(inv(a),"VIO",1.,1.3,1.04), nh=lambda a,c:grade(inv(a),"HOT",1.,1.2,.96),
 ln=lambda a,c:_col(lines(a),(1.,.13,.05)), lw=lambda a,c:_col(lines(a),(1.,.8,.62)), lg=lambda a,c:_col(lines(a),(.42,.9,.16)), lv=lambda a,c:_col(lines(a),(.66,.1,1.)),
 xr=lambda a,c:duo(xerox(a,c.f),0), xw=lambda a,c:duo(xerox(a,c.f),1), xa=lambda a,c:duo(xerox(a,c.f),2), xk=lambda a,c:duo(xerox(a,c.f),4),
 di=lambda a,c:duo(dither(grade(a,"INK",1.,1.4,1.15),4),0), da=lambda a,c:duo(dither(grade(a,"INK",1.,1.4,1.15),5),2), dw=lambda a,c:duo(dither(grade(a,"INK",1.,1.5,1.1),4),1), dk4=lambda a,c:dither(grade(a,"BLOOD",.7,1.3,1.15,1.4),4,3,False), ht=lambda a,c:halftone(grade(a,"BLOOD",.7,1.3,1.1,1.4),13),
 cg=lambda a,c:grade(a,"BLOOD",.10,1.48,1.06,1.45,.47), m1=lambda a,c:grade(a,"BLOOD",.10,1.55,.80,1.35,.55), m2=lambda a,c:grade(a,"RED",.80,1.75,.70,1.35,.55), bc=lambda a,c:grade(a,"BLOOD",.16,1.75,1.16,1.6,.50), rd=lambda a,c:grade(a,"RED",1.,1.35,.66), wl=lambda a,c:_wl(a),
 hx=lambda a,c:grade(_au(a),"HOT",1.,1.5,.98), wx=lambda a,c:grade(_au(a,True),"HOT",1.,1.2,1.04), rx=lambda a,c:grade(_au(a),"RED",1.,1.45,1.1), bx=lambda a,c:grade(_au(a),"BLOOD",1.,1.5,1.12),
 gr=lambda a,c:grade(a,"ASH",1.,1.,1.), dk=lambda a,c:grade(a,"ASH",.7,1.45,.62,.8,.5), dkr=lambda a,c:grade(a,"BLOOD",.22,1.4,.95,.95,.4), ink=lambda a,c:grade(a,"INK",1.,1.4,1.1))
# ───────── 効果
def key(a_,b,k=1.): m=np.clip((lum(b)-.02)*13,0,1); m=blur(m,1.5); return over(a_,b,m,k)
def mat(a_,b,k=1.): return over(a_,b[...,:3],b[...,3],k)
MODE.update(key=key,mat=mat)
def cur(x_,c): return x_(c) if callable(x_) else x_
def fz(k=.12,rot=0.): return lambda a,c:zoomblur(a,cur(k,c),rot=rot)
def fr(k=.012,dx=0.,dy=0.): return lambda a,c:rgb(a,cur(k,c),dx=dx,dy=dy)
def fsk(k=14.): return lambda a,c:shake(a,c.f,cur(k,c))
def fps(lo=.2,hi=.95,mx=700,vert=False,rev=False,b=1.): return lambda a,c:psort(a,lo,hi,mx*(b if not callable(b) else b(c)),vert,rev,c.k)
def fj(q=5,sc=.3,nb_=0): return lambda a,c:jpg(a,q,sc,c.f,nb_)
def fbk(p_=.3,q=3,sc=.16,B_=60): return lambda a,c:blocks(a,jpg(a,q,sc,c.f,2),p_,c.f,B_)
def ftr(k=1.,n=14): return lambda a,c:tear(a,c.f,k,n)
def fml(t0=.1,t1=.8,k=1.,seed=3): return lambda a,c:melt(a,mixf(t0,t1,c.v),seed+c.k,k)
def fbn(g0=.0,g1=.6,X=.5,Y=.5,seed=1,hot=1.): return lambda a,c:burn(a,mixf(g0,g1,c.v),seed+c.k,X,Y,hot)
def fvh(k=1.): return lambda a,c:vhs(a,c.f,k)
def fsc(k=.8): return lambda a,c:scratches(a,c.f,k)
def ffl(k=1.,tau=1.1): return lambda a,c:a+k*math.exp(-c.i/tau)
def fgn(k0,k1): return lambda a,c:a*mixf(k0,k1,c.v)
def fbu(k=.4,R=.4,X=.5,Y=.5): return lambda a,c:bulge(a,cur(k,c),X,Y,R)
def fdt(j=0,px=4): return lambda a,c:duo(dither(a,px),j)
def fcr(seed=1,n=5,wd=7.,g0=.2,g1=.9,X=.5,Y=.5,col=(1.,.9,.75),glow=1.2,ln=1500,rf=16.,k=1.):
    """像の表面にひびを走らせ、奥から光を漏らす"""
    def q(a_,c): m=crackmask(veins(seed,X,Y,n=n,wd=wd,ln=ln),mixf(g0,g1,c.v)); a_=refr(a_,m,rf); co=np.array(col[::-1],F); return a_*(1-m*.9*k)[...,None]+(m*1.5*k)[...,None]*co+(blur(m,15)*glow*k)[...,None]*np.array([.10,.16,1.],F)
    return q
def frp(b,lk="raw",d0=4,d1=120,seed=1,ang=82.,off=0.,taper=.4,glow=.5,rim=.7,amp=.05,ease=1.):
    """画面が裂け、奥の現実 b が噴き出す"""
    def q(a_,c): B_=LOOK[lk](b(c),c); return rip(a_,B_,d0+(d1-d0)*c.v**ease,seed,ang,off,taper,rim,glow,amp)
    return q
def fgl(b,lk="raw",t0=0.,seed=1,cx=.5,cy=.5,sp=15,rate=1.,**kw):
    def q(a_,c): return shatter(a_,LOOK[lk](b(c),c),t0+c.i/30*rate,seed,cx,cy,sp,**kw)
    return q
def fmx(fn,k): return lambda a,c:a*(1-cur(k,c))+fn(a,c)*cur(k,c)
def fstr(k=.9,ang=0.,th=.7,ln=.4): return lambda a,c:streak(a,th,k,ln,ang)
def fsq(k): return lambda a,c:cv2.warpAffine(a,np.float32([[1,0,0],[0,cur(k,c),H*(1-cur(k,c))/2]]),(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101)
def fmir(c0=.5): return lambda a,c:np.concatenate([a[:,:W//2],a[:,:W//2][:,::-1]],1)
def fed(k=1.,col=(1.,.2,.1)): return lambda a,c:a+np.clip(edges(a,3.2),0,1.2)[...,None]*np.array(col[::-1],F)*k
# ───────── 文字
def tx(t_,font="gp",fit=None,px=120,X=.5,Y=.5,mode="diff",col=(1.,1.,1.),track=0.,rot=0.,sy=1.,sx=1.,anc="c",b=None,lk="raw",k=1.,jit=0.,f0=0,f1=999,gl=0.,sh=0.):
    def q(a_,c):
        if not f0<=c.i<f1: return a_
        P_=fitpx(t_,font,fit,track) if fit else px; r=rng(c.f,9); m=tmask(t_,font,P_,X+jit*r.normal()/200,Y+jit*r.normal()/120,track,anc,rot+jit*r.normal()*.4,sx,sy)*cur(k,c)
        if sh: a_=a_*(1-np.clip(blur(m,14)*2.6,0,1)*sh)[...,None]
        if mode=="diff": o_=a_*(1-m[...,None])+np.clip(1-a_*np.array([1.,1.,.75],F),0,1)*m[...,None]
        elif mode=="knock": B_=LOOK[lk](b(c),c); o_=over(a_,B_,m)
        elif mode=="add": o_=a_+m[...,None]*np.array(col[::-1],F)
        else: o_=a_*(1-m[...,None])+m[...,None]*np.array(col[::-1],F)
        if gl: o_=o_+blur(m,18)[...,None]*np.array(col[::-1],F)*gl
        return o_
    q.txt=True; return q
@lru(24)
def oword(word,em=600.,r=0.,sy=1.3,font="gp",gap=1.16):
    """O が必ず画面の中心、つまり瞳孔の穴に重なる組み方。r を渡すと O は刷らず、穴そのものを O にする"""
    f_=fnt(font,int(em*S)); im=Image.new("L",(W,H),0); d=ImageDraw.Draw(im); oi=word.index("O"); bb=f_.getbbox("O"); ox=W/2-(bb[0]+bb[2])/2; oy=H/2-(bb[1]+bb[3])/2; A=lambda ch:f_.getlength(ch)
    if not r: d.text((ox,oy),"O",font=f_,fill=255); xr=ox+A("O"); xl=ox
    else: q=f_.getbbox(word[oi+1]); xr=W/2+r*H*gap-q[0]; xl=W/2-r*H*gap+(A(word[oi-1])-f_.getbbox(word[oi-1])[2])
    for ch in word[oi+1:]: d.text((xr,oy),ch,font=f_,fill=255); xr+=A(ch)
    for ch in word[:oi][::-1]: xl-=A(ch); d.text((xl,oy),ch,font=f_,fill=255)
    return cv2.warpAffine(np.asarray(im),np.float32([[1,0,0],[0,sy,H/2*(1-sy)]]),(W,H),flags=cv2.INTER_LINEAR).astype(F)/255
def diffm(a_,m): return a_*(1-m[...,None])+np.clip(1-a_*np.array([1.,1.,.75],F),0,1)*m[...,None]
def holy(word="HOLY",em=545.,**k):
    def q(a_,c): return diffm(a_,oword(word,em,**k))
    q.txt=True; return q
# ───────── ショット
class Shot:
    __slots__=("b","lk","ov","fx","nohole","tag")
    def __init__(s,b,lk="raw",ov=(),fx=(),nohole=False,tag=""): s.b=b; s.lk=lk; s.ov=[ov] if ov and not isinstance(ov[0],tuple) else list(ov); s.fx=[fx] if callable(fx) else list(fx); s.nohole=nohole; s.tag=tag
    def draw(s,c):
        im=LOOK[s.lk](s.b(c)[...,:3],c)
        for o_ in s.ov:
            m,b_,lk,k=(*o_,1.)[:4]; B_=b_(c); al=B_[...,3] if B_.shape[2]==4 else None; Z=LOOK[lk](B_[...,:3],c)
            im=over(im,Z,al,cur(k,c)) if al is not None else MODE[m](im,Z,cur(k,c))
        for fx in s.fx: im=fx(im,c)
        return im.astype(F,copy=False)
