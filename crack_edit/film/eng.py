"""合成エンジン。numpy / OpenCV / numba だけで描く。どのコマも番号から一意に決まる。"""
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"
import os, json, math, functools, glob, numpy as np, cv2, numba as nb
from PIL import Image, ImageDraw, ImageFont
cv2.setNumThreads(1); cv2.setRNGSeed(7)
C=ROOT
RES=float(os.environ.get("RES","1")); W=round(1920*RES/2)*2; H=round(1080*RES/2)*2; S=W/1920
F=np.float32; lru=functools.lru_cache; JIT=nb.njit(cache=True,fastmath=True,nogil=True)
def rng(*k): return np.random.default_rng([int(abs(hash(str(x)))%2**31) if isinstance(x,str) and 0 else (sum(ord(c)*(i*131+7) for i,c in enumerate(x))%2**31 if isinstance(x,str) else int(x)&0x7fffffff) for x in k])
def clamp(x,a=0.,b=1.): return a if x<a else b if x>b else x
def ss(a,b,x): t=clamp((x-a)/(b-a)) if b!=a else float(x>=a); return t*t*(3-2*t)
def mixf(a,b,t): return a+(b-a)*t
# ───────── 素材
def _shr(i):
    if RES<.7: k=max(RES*1.35,.3); i=cv2.resize(i,None,fx=k,fy=k,interpolation=cv2.INTER_AREA)
    return i
@lru(26)
def still(n): i=cv2.imread(C+f"cache/i/{n}.jpg"); assert i is not None,f"{n}番の写真が手元に無い。python3 tools/fetch.py stills {n} と python3 tools/prep.py i を順に走らせる"; return _shr(i)
@lru(10)
def orig(n):
    i=cv2.imread(C+"raw/"+next(m["file"] for f in ("stills","stills_more") for m in json.load(open(C+f"data/{f}.json")) if m["n"]==n)); return _shr(i)
@lru(26)
def matte(n): s=still(n); m=cv2.imread(C+f"cache/m/{n}.png",0); assert m is not None,f"{n}番の切り抜きが無い。tools/prep.py の M に番号が無ければ書き足し、python3 tools/prep.py m を走らせる"; return cv2.resize(m,(s.shape[1],s.shape[0]),interpolation=cv2.INTER_LINEAR)
@lru(12)
def depth(n): d=cv2.imread(C+f"cache/d/{n}.png",-1); assert d is not None,f"{n}番の奥行きが無い。tools/prep.py の D に番号が無ければ書き足し、python3 tools/prep.py d を走らせる"; d=d.astype(F)/65535; return cv2.GaussianBlur(cv2.dilate(d,np.ones((5,5),np.uint8)),(0,0),2.2)
@lru(90)
def mip(kind,n,l):
    i={"s":still,"o":orig,"m":matte}[kind](n) if kind in "som" else _any(kind,n)
    for _ in range(l): i=cv2.resize(i,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA)
    return i
@lru(60)
def cg(d,k,alpha=False):
    p=C+f"cg/f/{d}/{k:03d}.png" if isinstance(k,int) else C+f"cg/f/{d}/{k}.png"
    i=cv2.imread(p,-1 if alpha else 1)
    if i is None: raise FileNotFoundError(p)
    if RES<.4: i=cv2.resize(i,None,fx=.6,fy=.6,interpolation=cv2.INTER_AREA)
    return i
def cgn(d): return sorted(int(os.path.basename(p)[:-4]) for p in glob.glob(C+f"cg/f/{d}/[0-9]*.png"))
@lru(20)
def st(k): p=sorted(glob.glob(C+f"cg/f/st/{k:02d}_*.png")); i=cv2.imread(p[0]); return _shr(i) if i.shape[1]>1300 else i
@lru(8)
def tex(name,gray=False): p=[q for q in sorted(glob.glob(C+f"tex/{name}*")) ][0]; i=cv2.imread(p,0 if gray else 1); k=2400/max(i.shape[:2])*max(RES,.4); return cv2.resize(i,None,fx=k,fy=k,interpolation=cv2.INTER_AREA) if k<1 else i
@lru(4)
def hdri(n):
    E=cv2.imread(C+f"hdri/{n}.hdr",cv2.IMREAD_ANYDEPTH|cv2.IMREAD_COLOR); return E if RES>.7 else cv2.resize(E,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA)
_vm={}
def vid(name,t0,k,n,speed=1.0):
    """動画の一区間。30fpsで抜いて置いておき、k番目を返す"""
    key=f"{name}_{t0:.2f}_{n}_{speed:.2f}".replace("/","_"); d=C+"cache/v/"+key; k=int(clamp(k,0,n-1))
    if (key,k) in _vm: return _vm[key,k]
    p=f"{d}/{k:04d}.jpg"
    if not os.path.exists(p): vget(name,t0,n,speed)
    i=cv2.imread(p)
    if i is None: q=sorted(glob.glob(d+"/*.jpg")); i=cv2.imread(q[min(k,len(q)-1)])
    if len(_vm)>90: _vm.pop(next(iter(_vm)))
    _vm[key,k]=i; return i
def vpath(name):
    p=C+f"vid/ia/{name}.mp4"
    if os.path.exists(p): return p
    q=sorted(glob.glob(C+f"vid/nasa/{name}*.mp4")); assert q,f"映像 {name} が手元に無い。python3 tools/fetch.py clips か python3 tools/fetch.py nasa を走らせる"; return q[0]
def vget(name,t0,n,speed=1.0):
    import subprocess
    key=f"{name}_{t0:.2f}_{n}_{speed:.2f}".replace("/","_"); d=C+"cache/v/"+key
    if os.path.isdir(d) and os.listdir(d): return
    tmp=f"{d}.tmp{os.getpid()}"; os.makedirs(tmp,exist_ok=True); r=subprocess.run(["ffmpeg","-v","error","-y","-ss",f"{t0:.3f}","-i",vpath(name),"-t",f"{n/30*speed+.4:.3f}","-vf",f"setpts=(PTS-STARTPTS)/{speed},fps=30,scale='min(1920,iw)':-2","-frames:v",str(n),"-start_number","0","-q:v","2",tmp+"/%04d.jpg"],capture_output=True,text=True)
    if not os.listdir(tmp): raise RuntimeError((name,t0,r.stderr[-300:]))
    try: os.rename(tmp,d)
    except OSError:
        for q in os.listdir(tmp): os.remove(tmp+"/"+q)
        os.rmdir(tmp)
# ───────── 置く
def aff(w,h,fx,fy,X,Y,k,rot=0.,flip=False):
    c,s=math.cos(math.radians(rot))*k,math.sin(math.radians(rot))*k; a,b=(-c,-s) if flip else (c,s); px,py=fx*w,fy*h
    return np.array([[a,-s,X-a*px+s*py],[b,c,Y-b*px-c*py]],np.float64)
BD={"e":cv2.BORDER_REPLICATE,"r":cv2.BORDER_REFLECT_101,"0":cv2.BORDER_CONSTANT,"w":cv2.BORDER_WRAP}
def warp(i,M,bd="r",val=0,interp=None):
    return cv2.warpAffine(i,M,(W,H),flags=interp or cv2.INTER_LINEAR,borderMode=BD[bd],borderValue=(val,)*4)
def lvl(k): return int(clamp(math.floor(math.log2(1/max(k,1e-6))+.35),0,5))
def fl(i): return i.astype(F)*(1/255.)
def place(i,fx=.5,fy=.5,X=.5,Y=.5,z=1.,rot=0.,flip=False,bd="r",fit="cover",k=None):
    """i(uint8)を画面に置く。zは画面を覆う倍率に対する比"""
    h,w=i.shape[:2]
    if k is None: k=(max if fit=="cover" else min)(W/w,H/h)*z
    l=lvl(k)
    for _ in range(l): i=cv2.resize(i,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA)
    h2,w2=i.shape[:2]; k*=w/w2
    return warp(i,aff(w2,h2,fx,fy,X*W,Y*H,k,rot,flip),bd)
def ring(i,c,X=.5,Y=.5,R=.3,rot=0.,bd="e",flip=False):
    """画像の中の円 c=(cx,cy,r/幅) を、画面の (X,Y) に半径 R*H で重ねる"""
    h,w=i.shape[:2]; return place(i,c[0],c[1],X,Y,rot=rot,bd=bd,k=R*H/(c[2]*w),flip=flip)
@JIT
def _para(im,d,cx,cy,k,tz,tx,ty,W,H,fx,fy):
    h,w,_=im.shape; dh,dw=d.shape; o=np.empty((H,W,3),np.float32); sx,sy=(dw-1)/(w-1),(dh-1)/(h-1)
    for y in range(H):
        for x in range(W):
            u0,v0=(x-cx)/k,(y-cy)/k; q=.5
            for _ in range(5):
                m=1-tz*q; u=fx+u0*m-tx*q; v=fy+v0*m-ty*q; a=min(max(u*sx,0.),dw-1.001); b=min(max(v*sy,0.),dh-1.001); i,j=int(a),int(b); a-=i; b-=j
                q=(d[j,i]*(1-a)+d[j,i+1]*a)*(1-b)+(d[j+1,i]*(1-a)+d[j+1,i+1]*a)*b
            u=abs(u); v=abs(v); 
            if u>w-1: u=2*(w-1)-u
            if v>h-1: v=2*(h-1)-v
            u=min(max(u,0.),w-1.001); v=min(max(v,0.),h-1.001); i,j=int(u),int(v); a=u-i; b=v-j
            for c in range(3): o[y,x,c]=((im[j,i,c]*(1-a)+im[j,i+1,c]*a)*(1-b)+(im[j+1,i,c]*(1-a)+im[j+1,i+1,c]*a)*b)*(1/255.)
    return o
def para(n,fx=.5,fy=.5,z=1.,tz=0.,tx=0.,ty=0.,X=.5,Y=.5):
    """推定した奥行きで写真の中へ進む。tz=前進、tx,ty=横移動（画像幅比）"""
    i=still(n); h,w=i.shape[:2]; k=max(W/w,H/h)*z; l=lvl(k); i=mip("s",n,l); h2,w2=i.shape[:2]; k*=w/w2
    return _para(i,depth(n),X*W,Y*H,k,tz,tx*w2,ty*w2,W,H,fx*w2,fy*h2)
# ───────── 重ねる
def lum(a): return a[...,0]*.114+a[...,1]*.587+a[...,2]*.299
def screen(a,b,k=1.): b=b*k if k!=1 else b; return a+b-a*np.minimum(b,1)
def add(a,b,k=1.): return a+b*k
def mult(a,b,k=1.): return a*(1-k+k*b)
def diff(a,b,k=1.): return a*(1-k)+np.abs(a-b)*k
def light(a,b,k=1.): return a*(1-k)+np.maximum(a,b)*k
def dark(a,b,k=1.): return a*(1-k)+np.minimum(a,b)*k
def hard(a,b,k=1.): r=np.where(b<.5,2*a*b,1-2*(1-a)*(1-b)); return a*(1-k)+r*k
def dodge(a,b,k=1.): return a*(1-k)+np.minimum(a/np.maximum(1-b,.06),4)*k
def sub(a,b,k=1.): return np.maximum(a-b*k,0)
def norm(a,b,k=1.): return a*(1-k)+b*k
def over(a,b,m,k=1.): m=(m*k)[...,None] if m.ndim==2 else m*k; return a*(1-m)+b*m
MODE=dict(screen=screen,add=add,mult=mult,diff=diff,light=light,dark=dark,hard=hard,dodge=dodge,sub=sub,norm=norm)
# ───────── 色
def _pal(st): p=np.array([s[0] for s in st]); c=np.array([s[1] for s in st],float)/255; x=np.linspace(0,1,257); return np.stack([np.interp(x,p,c[:,2]),np.interp(x,p,c[:,1]),np.interp(x,p,c[:,0])],1).astype(F)
PAL={k:_pal(v) for k,v in dict(
 BLOOD=[(0,(5,0,3)),(.2,(66,0,6)),(.44,(196,6,8)),(.6,(255,52,14)),(.76,(255,168,64)),(.9,(255,242,206)),(1,(255,255,255))],
 RED=[(0,(8,0,2)),(.35,(150,0,6)),(.62,(255,14,10)),(.86,(255,120,96)),(1,(255,246,240))],
 HOT=[(0,(60,0,0)),(.22,(200,18,6)),(.42,(255,140,60)),(.6,(255,236,196)),(.74,(255,255,250)),(1,(255,255,255))],
 ACID=[(0,(7,0,14)),(.24,(44,0,78)),(.46,(34,84,44)),(.68,(126,190,34)),(.87,(226,255,140)),(1,(255,255,250))],
 VIO=[(0,(4,0,12)),(.28,(52,0,96)),(.52,(126,8,124)),(.7,(236,16,58)),(.87,(255,176,156)),(1,(255,255,255))],
 SICK=[(0,(2,8,4)),(.3,(10,52,26)),(.55,(70,140,44)),(.78,(190,226,90)),(1,(250,255,224))],
 BONE=[(0,(40,42,41)),(.5,(98,100,96)),(1,(176,178,171))],
 ASH=[(0,(24,25,26)),(.5,(86,87,86)),(1,(196,197,193))],
 CCTV=[(0,(12,18,14)),(.5,(72,96,78)),(1,(196,222,198))],
 INK=[(0,(0,0,0)),(1,(255,255,255))]).items()}
@JIT
def _grade(im,lut,amt,con,piv,gain,sat,lift):
    h,w,_=im.shape; o=np.empty((h,w,3),np.float32); n=lut.shape[0]-1
    for y in range(h):
        for x in range(w):
            b,g,r=im[y,x,0],im[y,x,1],im[y,x,2]; l=.114*b+.587*g+.299*r; L=((l-piv)*con+piv)*gain+lift; t=min(max(L,0.),1.); p=t*n; i=min(int(p),n-1); q=p-i; ov=max(L-1.,0.)
            for c in range(3):
                v=((im[y,x,c]-piv)*con+piv)*gain+lift; v=L+(v-L)*sat; a=lut[i,c]+(lut[i+1,c]-lut[i,c])*q+ov*.7; o[y,x,c]=max(v*(1-amt)+a*amt,0.)
    return o
def grade(im,pal="BLOOD",amt=1.,con=1.,gain=1.,sat=1.,piv=.42,lift=0.): return _grade(im,PAL[pal],amt,con,piv,gain,sat,lift)
def inv(a): return 1-np.minimum(a,1)
def levels(a,lo,hi,g=1.): x=np.clip((a-lo)/(hi-lo),0,1); return x if g==1 else x**g
# ───────── 光
def blur(a,s): 
    s*=S
    if s<.4: return a
    if s>6: k=4 if s<28 else 8 if s<70 else 16; q=cv2.resize(a,(max(2,W//k),max(2,H//k)),interpolation=cv2.INTER_AREA); return cv2.resize(cv2.GaussianBlur(q,(0,0),s/k),(a.shape[1],a.shape[0]),interpolation=cv2.INTER_LINEAR)
    return cv2.GaussianBlur(a,(0,0),s)
def bloom(a,th=.7,k=.8,s=26,tint=(.55,.75,1.),wide=.5):
    q=cv2.resize(a,(W//4,H//4),interpolation=cv2.INTER_AREA); q=np.maximum(q-th,0); g=cv2.GaussianBlur(q,(0,0),max(.5,s*S/4)); r=cv2.resize(q,(W//16,H//16),interpolation=cv2.INTER_AREA); r=cv2.GaussianBlur(r,(0,0),max(.6,s*4.5*S/16))
    g=g+cv2.resize(r,(W//4,H//4),interpolation=cv2.INTER_LINEAR)*wide; return a+cv2.resize(g,(W,H),interpolation=cv2.INTER_LINEAR)*np.array(tint,F)*k
def zoomblur(a,amt,X=.5,Y=.5,n=3,rot=0.):
    for i in range(n): k=1+amt/2**i; a=(a+cv2.warpAffine(a,aff(W,H,X,Y,X*W,Y*H,k,rot/2**i),(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE))*.5
    return a
def streak(a,th=.75,k=.7,ln=.35,ang=0.,tint=(1.,.8,.7)):
    q=cv2.resize(a,(W//4,H//4),interpolation=cv2.INTER_AREA); q=np.maximum(q-th,0); d=ln*W/4
    c,s=math.cos(math.radians(ang)),math.sin(math.radians(ang))
    for i in range(6): t=d/2**(i+1); q=(q+cv2.warpAffine(q,np.float32([[1,0,c*t],[0,1,s*t]]),(W//4,H//4))+cv2.warpAffine(q,np.float32([[1,0,-c*t],[0,1,-s*t]]),(W//4,H//4)))*(.42 if i else .5)
    return a+cv2.resize(q,(W,H),interpolation=cv2.INTER_LINEAR)*np.array(tint,F)*k
def rgb(a,amt,X=.5,Y=.5,dx=0.,dy=0.):
    """中心から外へ色をずらす"""
    o=a.copy()
    for c,q in ((0,1),(2,-1)): o[...,c]=cv2.warpAffine(a[...,c],aff(W,H,X,Y,X*W+dx*q*S,Y*H+dy*q*S,1+amt*q),(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    return o
# ───────── 雑音
@lru(1)
def plates():
    r=np.random.default_rng(3); P=[]
    for q in (1,1,1.7,1.7,2.6,2.6): h,w=int(1300*RES/q)+8,int(2200*RES/q)+8; n=r.normal(0,1,(h,w)).astype(F); n=cv2.resize(n,(int(2200*RES)+4,int(1300*RES)+4),interpolation=cv2.INTER_CUBIC); P.append(n/n.std())
    return P
def grain(f,k=0,j=0): p=plates()[(k*2+(f+j)%2)%6]; r=rng(f,k,j,91); y,x=r.integers(0,p.shape[0]-H),r.integers(0,p.shape[1]-W); g=p[y:y+H,x:x+W]; return g[::-1] if r.random()<.5 else g
def fbm(seed,sc=5,oct=5,w=None,h=None,t=0.,rough=.55):
    w=w or W//2; h=h or H//2; o=np.zeros((h,w),F); a=1.
    for i in range(oct):
        r=rng(seed,i,17); n=sc*2**i; gw,gh=int(n*16/9)+3,n+3; q=r.normal(0,1,(gh,gw)).astype(F)
        if t: q2=rng(seed,i,18).normal(0,1,(gh,gw)).astype(F); q=q*math.cos(t*(1+.3*i))+q2*math.sin(t*(1+.3*i))
        o+=cv2.resize(q,(w,h),interpolation=cv2.INTER_CUBIC)*a; a*=rough
    return o/(o.std()+1e-6)
# ───────── ガラス割れ
@lru(40)
def glass(seed,cx=.5,cy=.5,sp=15,r0=46,g=1.62):
    """衝突点から放射と同心に割れた破片（1920x1080の座標）"""
    r=rng(seed,5); c=np.array([cx*1920,cy*1080]); a0=np.sort((np.arange(sp)+r.uniform(-.36,.36,sp))/sp*2*np.pi); n=1
    R=[r0]; 
    while R[-1]<2500: R.append(R[-1]*g*r.uniform(.86,1.14))
    n=len(R); ang=a0[:,None]+np.cumsum(r.normal(0,.055,(sp,n)),1)*np.linspace(1,.45,n); rad=np.array(R)[None]*np.exp(r.normal(0,.15,(sp,n)))
    P=c+np.stack([np.cos(ang)*rad,np.sin(ang)*rad],-1); mid=(P[:,:-1]+P[:,1:])/2+r.normal(0,1,(sp,n-1,2))*(rad[:,1:]-rad[:,:-1])[...,None]*.055; out=[]
    for i in range(sp):
        j=(i+1)%sp; out.append(np.array([c,P[i,0],P[j,0]])); k=0
        while k<n-1:
            m=k+(2 if r.random()<.3 and k<n-2 else 1); A=[P[i,k]]+[x for q in range(k,m) for x in (mid[i,q],P[i,q+1])]; B=[P[j,k]]+[x for q in range(k,m) for x in (mid[j,q],P[j,q+1])]
            if r.random()<.42: out.append(np.array(A+[B[-1]])); out.append(np.array([A[0]]+B[::-1][::-1][::1])[[0]+list(range(len(B),0,-1))])
            else: out.append(np.array(A+B[::-1]))
            k=m
    return out,c
def _rod(ax,th): 
    x,y,z=ax; c,s=math.cos(th),math.sin(th); t=1-c; return np.array([[t*x*x+c,t*x*y-s*z,t*x*z+s*y],[t*x*y+s*z,t*y*y+c,t*y*z-s*x],[t*x*z-s*y,t*y*z+s*x,t*z*z+c]])
def shatter(A,B,t,seed=0,cx=.5,cy=.5,sp=15,spread=520,spin=2.2,grav=260,push=.55,delay=.22,edge=1.,glint=2.2,shadow=.55,hole=0.,g=1.62,r0=46):
    """A（手前の現実）をガラスとして割り、奥のBを見せる。tは秒"""
    Q,c=glass(seed,cx,cy,sp,r0,g); r=rng(seed,6); out=B.copy(); items=[]
    for p in Q:
        m=p.mean(0); d=m-c; L=np.hypot(*d)+1e-6; u=[r.random() for _ in range(9)]; tt=max(0.,t-L/1000*delay*(.7+.6*u[0]))
        if hole and L<hole*1080 and u[8]<.85: tt=tt+.6*(1-L/(hole*1080))
        ax=np.array([u[1]-.5,u[2]-.5,(u[3]-.5)*.5]); ax/=np.linalg.norm(ax)+1e-9; v=(.35+1.1*u[4])*spread*(1.15-min(L/1500,.8)); q=m+d/L*v*tt*(1-.18*tt)+np.array([(u[5]-.5)*90*tt,grav*tt*tt]); s=1+push*(u[6]**2*2.2)*tt; items.append((s,p,m,q,_rod(ax,(u[7]*2-1)*spin*tt),tt,u))
    items.sort(key=lambda x:x[0]); Fz=1500.; sh=None
    if shadow and t>0:
        sh=np.zeros((H//4,W//4),np.uint8)
        for s,p,m,q,R,tt,u in items: cv2.fillPoly(sh,[np.round(((p-m)*s@R[:2,:2].T+q+[16+40*tt,26+60*tt])*S/4).astype(np.int32)],255)
        k=cv2.GaussianBlur(sh,(0,0),max(.6,(4+16*t)*S)).astype(F)/255; out*=1-shadow*cv2.resize(k,(W,H),interpolation=cv2.INTER_LINEAR)[...,None]
    for s,p,m,q,R,tt,u in items:
        w3=(p-m)@R[:,:2].T; den=1-w3[:,2]/Fz
        if (den<.15).any(): continue
        pr=((w3[:,:2]*s)/den[:,None]+q)*S; x0,y0=np.floor(pr.min(0)-3).astype(int); x1,y1=np.ceil(pr.max(0)+4).astype(int); x0,y0,x1,y1=max(x0,0),max(y0,0),min(x1,W),min(y1,H)
        if x1-x0<2 or y1-y0<2: continue
        h=np.array([[s*R[0,0]-q[0]*R[2,0]/Fz,s*R[0,1]-q[0]*R[2,1]/Fz,q[0]],[s*R[1,0]-q[1]*R[2,0]/Fz,s*R[1,1]-q[1]*R[2,1]/Fz,q[1]],[-R[2,0]/Fz,-R[2,1]/Fz,1]])@np.array([[1,0,-m[0]],[0,1,-m[1]],[0,0,1.]])
        G=np.array([[S,0,-x0],[0,S,-y0],[0,0,1.]])@h@np.array([[1/S,0,0],[0,1/S,0],[0,0,1.]])
        wv=cv2.warpPerspective(A,G,(x1-x0,y1-y0),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101); pi=np.round((pr-[x0,y0])*16).astype(np.int32)
        mk=np.zeros((y1-y0,x1-x0),np.uint8); cv2.fillPoly(mk,[pi],255,cv2.LINE_AA,4); em=np.zeros_like(mk); cv2.polylines(em,[pi],True,255,max(1,round((1.2+1.6*u[0])*S*1.2)),cv2.LINE_AA,4)
        n=R[:,2]; df=.62+.5*max(0.,n[0]*-.35+n[1]*-.45+n[2]*.82); sp_=max(0.,n[0]*(.9*u[1]-.45)+n[1]*(.9*u[2]-.45)+n[2]*.8)**22 if tt>0 else 0.
        z=mk[...,None].astype(F)*(1/255.); o=out[y0:y1,x0:x1]; e=em[...,None].astype(F)*(1/255.)
        col=np.array([.92,1.,.86] if u[3]<.6 else [.55,.6,1.],F)*edge*(.18+.55*min(tt*6,1)*u[4]+.9*(u[5]>.9))
        o*=1-z; o+=z*(wv*df+glint*sp_*(.12+.88*(u[6]>.72))); o+=e*col
    return out
# ───────── 裂け目
@JIT
def _rip(A,B,tab,ang,off,D0,D1,W,H,rim,glow,S):
    o=np.empty((H,W,3),np.float32); n=tab.shape[0]; c,s=np.cos(ang),np.sin(ang); L=np.hypot(W,H)
    for y in range(H):
        for x in range(W):
            dx,dy=x-W*.5,y-H*.5; u=dx*c+dy*s; v=-dx*s+dy*c-off; p=(u/L+.5)*(n-1); i=min(max(int(p),0),n-2); q=p-i; e=(tab[i]*(1-q)+tab[i+1]*q)*L; D=max(D0+D1*u/L,0.)*.5; w=v-e; a=abs(w)-D
            if a<0:
                g=np.exp(a/(14*S+.4*D+1e-3)); f=1-.72*g
                for k in range(3): o[y,x,k]=B[y,x,k]*f
            else:
                sg=1. if w>0 else -1.; X=x+s*D*sg; Y=y-c*D*sg; X=min(max(X,0.),W-1.001); Y=min(max(Y,0.),H-1.001); i,j=int(X),int(Y); fx,fy=X-i,Y-j; r=np.exp(-a/(1.6*S+.4))*rim*min(D/(2*S)+.35,1.); dk=1-.55*np.exp(-a/(9*S+.5))*min(D/(3*S),1.); gl=np.exp(-a/(60*S+D*.8))*glow
                bi,bj=min(max(int(x-s*-sg*(a+D*.4)),0),W-1),min(max(int(y+c*-sg*(a+D*.4)),0),H-1)
                for k in range(3): o[y,x,k]=((A[j,i,k]*(1-fx)+A[j,i+1,k]*fx)*(1-fy)+(A[j+1,i,k]*(1-fx)+A[j+1,i+1,k]*fx)*fy)*dk+r+gl*B[bj,bi,k]
    return o
@lru(80)
def crackline(seed,n=420,amp=.05,sharp=1.):
    r=rng(seed,8); o=np.zeros(n+1)
    for k,a in ((5,1.),(11,.55),(27,.34),(70,.17),(160,.075)): kx=np.sort(np.r_[0,r.random(k-1),1]); o+=np.interp(np.linspace(0,1,n+1),kx,r.normal(0,1,k+1))*a
    return ((o-o.mean())*amp*.62).astype(F)
def rip(A,B,d,seed=1,ang=80.,off=0.,taper=0.,rim=.5,glow=.3,amp=.045):
    """画面を1本の亀裂で割り、d（1080基準px）だけ離して奥のBを出す"""
    return _rip(A,B,crackline(seed,amp=amp),math.radians(ang),off*H,d*S,taper*d*S*2,W,H,rim,glow,S)
@lru(40)
def veins(seed,x0=.5,y0=.5,ang=None,ln=1500,n=5,br=.34,wd=5.,jit=.32):
    """枝分かれするひびの線。[(点列, 太さ, 生まれる割合, 終わる割合)]"""
    r=rng(seed,9); out=[]; a0=r.uniform(0,2*np.pi) if ang is None else math.radians(ang)
    def go(p,a,L,w,t0,dep):
        pts=[p]; t=[t0]; l=0.; q=np.array(p,float)
        while l<L:
            s=r.uniform(16,74)*(.55 if dep else 1); a+=r.normal(0,jit); a=a*.86+a_ref[0]*.14 if dep==0 else a; q=q+[math.cos(a)*s,math.sin(a)*s]; l+=s; pts.append(tuple(q)); t.append(t0+l/ln*.9)
            if dep<4 and r.random()<br*(.8 if dep==0 else .6): go(tuple(q),a+r.choice([-1,1])*r.uniform(.45,1.25),L*r.uniform(.16,.5),w*.55,t[-1],dep+1)
        out.append((np.array(pts,F),w,np.array(t,F)))
    for k in range(n): a_ref=[a0+k*2*np.pi/n+r.normal(0,.22)]; go((x0*1920,y0*1080),a_ref[0],ln*r.uniform(.55,1.1),wd*r.uniform(.6,1.2),0.,0)
    return out
def crackmask(segs,g=1.,k=1.,taper=.75):
    """gまで伸びたひびのマスク（0..1）"""
    m=np.zeros((H,W),np.uint8)
    for p,w,t in segs:
        n=int(np.searchsorted(t,g))
        if n<1: continue
        q=p[:n+1].copy()
        if n<len(p): u=clamp((g-t[n-1])/(t[n]-t[n-1]+1e-6)); q[-1]=p[n-1]+(p[n]-p[n-1])*u
        ps=np.round(q*S*16).astype(np.int32); L=len(ps)
        for a in range(L-1): th=w*k*S*(1-taper*(a/max(len(p)-1,1))); cv2.line(m,tuple(int(z) for z in ps[a]),tuple(int(z) for z in ps[a+1]),int(255*min(1,max(th,.35))),max(1,int(round(th))),cv2.LINE_AA,4)
    return m.astype(F)*(1/255.)
def refr(a,m,k=14.):
    """マスクの勾配で像を曲げる（ガラスの縁の屈折）"""
    b=blur(m,3.); gx=cv2.Sobel(b,cv2.CV_32F,1,0); gy=cv2.Sobel(b,cv2.CV_32F,0,1); x,y=grid(); return cv2.remap(a,x+gx*k*S,y+gy*k*S,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
@lru(1)
def grid(): x,y=np.meshgrid(np.arange(W,dtype=F),np.arange(H,dtype=F)); return x,y
@lru(1)
def polar(): x,y=grid(); return np.hypot((x-W/2)/H,(y-H/2)/H),np.arctan2(y-H/2,x-W/2)
# ───────── 壊す
@JIT
def _psort(a,lo,hi,mx,rev,seed):
    h,w,_=a.shape; o=a.copy(); np.random.seed(seed); key=np.empty(w,np.float32)
    for y in range(h):
        x=0
        while x<w:
            l=.114*a[y,x,0]+.587*a[y,x,1]+.299*a[y,x,2]
            if lo<l<hi:
                e=x; lim=int(mx*(.25+np.random.random()))
                while e<w and e-x<lim:
                    l=.114*a[y,e,0]+.587*a[y,e,1]+.299*a[y,e,2]
                    if not(lo<l<hi): break
                    key[e]=l; e+=1
                if e-x>3:
                    ix=np.argsort(key[x:e])
                    for k in range(e-x):
                        j=x+(ix[k] if not rev else ix[e-x-1-k])
                        for c in range(3): o[y,x+k,c]=a[y,j,c]
                x=max(e,x+1)
            else: x+=1
    return o
def psort(a,lo=.25,hi=.9,mx=600,vert=False,rev=False,seed=1):
    if vert: return _psort(np.ascontiguousarray(a.transpose(1,0,2)),lo,hi,mx*S,rev,seed).transpose(1,0,2).copy()
    return _psort(a,lo,hi,mx*S,rev,seed)
@JIT
def _blk(st,fx,fy,B):
    h,w,_=st.shape; o=np.empty_like(st); bh,bw=fx.shape
    for y in range(h):
        j=min(y//B,bh-1)
        for x in range(w):
            i=min(x//B,bw-1); X=min(max(int(x-fx[j,i]),0),w-1); Y=min(max(int(y-fy[j,i]),0),h-1); o[y,x,0]=st[Y,X,0]; o[y,x,1]=st[Y,X,1]; o[y,x,2]=st[Y,X,2]
    return o
class Mosh:
    """Iフレームを抜いた動画の挙動。前の絵を、次の映像の動きベクトルだけで押し流す"""
    def __init__(s,start,B=16,gain=1.,leak=0.): s.st=cv2.resize(start,(960,540),interpolation=cv2.INTER_AREA); s.p=None; s.B=B; s.g=gain; s.k=leak; s.D=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST)
    def step(s,cur):
        q=cv2.resize(cur,(480,270),interpolation=cv2.INTER_AREA); g=cv2.cvtColor(q,6)
        if s.p is not None:
            fl_=s.D.calc(s.p,g,None); b=s.B//2; bw,bh=480//b,int(math.ceil(270/b)); v=cv2.resize(fl_,(bw,bh),interpolation=cv2.INTER_AREA)*2*s.g; v=np.round(v*2)/2; s.st=_blk(s.st,v[...,0],v[...,1],s.B)
            if s.k: c=cv2.resize(cur,(960,540),interpolation=cv2.INTER_AREA); e=np.hypot(v[...,0],v[...,1]); m=(e>np.quantile(e,1-s.k)).astype(np.uint8); m=cv2.resize(m,(960,540),interpolation=cv2.INTER_NEAREST)[...,None]; s.st=s.st*(1-m)+c*m; s.st=s.st.astype(np.uint8)
        s.p=g; return cv2.resize(s.st,(W,H),interpolation=cv2.INTER_LINEAR if RES>.4 else cv2.INTER_AREA)
def jpg(a,q=6,sc=.33,seed=None,nb_=0):
    """低い画質のJPEGに通す。nb_>0なら符号のバイトを壊す"""
    i=cv2.resize(np.clip(a*255,0,255).astype(np.uint8),(max(16,int(1920*sc*min(1,RES*1.6))//16*16),max(16,int(1080*sc*min(1,RES*1.6))//16*16)),interpolation=cv2.INTER_AREA); ok,b=cv2.imencode(".jpg",i,[1,int(q)]); d=b
    if nb_:
        r=rng(seed or 0,31); s=int(np.where((b[:-1]==0xFF)&(b[1:]==0xDA))[0][0])+14 if b.ndim==1 else 700
        for tr in range(5):
            c=b.copy().ravel()
            for _ in range(nb_): p=r.integers(s+20,len(c)-20); c[p]=r.integers(0,254)
            e=cv2.imdecode(c,1)
            if e is not None and e.shape==i.shape: i=e; break
        else: i=cv2.imdecode(b,1)
    else: i=cv2.imdecode(b,1)
    return fl(cv2.resize(i,(W,H),interpolation=cv2.INTER_NEAREST))
def blocks(a,b,p,seed,B=48):
    """升目ごとにaとbを差し替える"""
    r=rng(seed,33); bw,bh=int(1920/B)+1,int(1080/B)+1; m=(r.random((bh,bw))<p).astype(np.uint8); m=cv2.resize(m,(int(bw*B*S),int(bh*B*S)),interpolation=cv2.INTER_NEAREST)[:H,:W]
    if m.shape!=(H,W): m=cv2.resize(m,(W,H),interpolation=cv2.INTER_NEAREST)
    return np.where(m[...,None]>0,b,a)
def tear(a,seed,k=1.,n=14):
    """横ずれ。走査線の束ごとに位置を失う"""
    r=rng(seed,34); y=np.sort(r.integers(0,H,n)); off=np.zeros(H,F); 
    for s,e in zip(np.r_[0,y],np.r_[y,H]): 
        if r.random()<.55: off[s:e]=r.normal(0,1)*150*k*S*(r.random()<.5)+r.normal(0,1)*18*k*S
    x,yy=grid(); return cv2.remap(a,x+off[:,None],yy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
BAY=np.array([[0,32,8,40,2,34,10,42],[48,16,56,24,50,18,58,26],[12,44,4,36,14,46,6,38],[60,28,52,20,62,30,54,22],[3,35,11,43,1,33,9,41],[51,19,59,27,49,17,57,25],[15,47,7,39,13,45,5,37],[63,31,55,23,61,29,53,21]],F)/64
def dither(a,px=3,lv=2,mono=True):
    q=max(1,round(px*S)); s=cv2.resize(a,(W//q,H//q),interpolation=cv2.INTER_AREA); t=np.tile(BAY,(s.shape[0]//8+1,s.shape[1]//8+1))[:s.shape[0],:s.shape[1]]
    if mono: l=lum(s)[...,None]; o=np.floor(np.clip(l,0,1)*(lv-1)+t[...,None]*.999)/(lv-1); o=np.repeat(o,3,2)
    else: o=np.floor(np.clip(s,0,1)*(lv-1)+t[...,None]*.999)/(lv-1)
    return cv2.resize(o.astype(F),(W,H),interpolation=cv2.INTER_NEAREST)
def xerox(a,f,th=.5,k=5.,dirt=.35): l=lum(a); l=l-blur(l,26)*.55+.22; n=grain(f,2)*.09+cv2.resize(fbm(f//2,9,3),(W,H))*.05*dirt; x=np.clip((l-th*.62+n)*k+.5,0,1); return np.repeat(x[...,None],3,2)
def edges(a,k=3.,s=1.2): g=blur(lum(a),s); e=np.hypot(cv2.Sobel(g,cv2.CV_32F,1,0),cv2.Sobel(g,cv2.CV_32F,0,1))*k; return e
def halftone(a,px=9,ang=22.,k=6.):
    x,y=grid(); c,s=math.cos(math.radians(ang)),math.sin(math.radians(ang)); p=max(3.,px*S); u=(x*c+y*s)/p; v=(-x*s+y*c)/p; d=(np.cos(u*2*np.pi)+np.cos(v*2*np.pi))*.25+.5; o=np.clip((blur(a,px*.4)-d[...,None])*k+.5,0,1); return o
def burn(a,g,seed=0,X=.5,Y=.5,hot=1.):
    """フィルムが焼け落ちる。gは0..1"""
    n=cv2.resize(fbm(seed,4,6),(W,H)); x,y=grid(); d=np.hypot((x-X*W)/H,(y-Y*H)/H); v=d+n*.085-g*1.35; e=np.exp(-np.maximum(v,0)*13.); hole=np.clip(-v*26,0,1); br=e*(1-hole)
    o=a*(1-np.clip(e*1.5,0,1))[...,None]+(br[...,None]**np.array([5.,2.2,.85],F))*np.array([.35,.75,1.35],F)*hot; return o+(hole*(1.25*hot))[...,None]*np.array([.86,.96,1.],F)
def scratches(a,f,k=1.):
    r=rng(f//2,41); m=np.zeros((H,W),np.uint8)
    for _ in range(r.integers(0,4)): x=int(r.random()*W); cv2.line(m,(x,0),(int(x+r.normal(0,6)*S),H),int(r.uniform(60,220)),max(1,int(1.4*S)),cv2.LINE_AA)
    r=rng(f,42)
    for _ in range(r.integers(6,26)): x,y=int(r.random()*W),int(r.random()*H); q=max(1,int(r.exponential(3.2)*S)); cv2.ellipse(m,(x,y),(q,max(1,int(q*r.uniform(.3,1)))),r.uniform(0,180),0,360,int(r.uniform(120,255)),-1,cv2.LINE_AA)
    if r.random()<.35: p=(np.cumsum(r.normal(0,1,(26,2)),0)*9+[r.random()*1920,r.random()*1080])*S; cv2.polylines(m,[p.astype(np.int32)],False,190,max(1,int(1.6*S)),cv2.LINE_AA)
    z=m.astype(F)[...,None]/255*k; return a*(1-z)+z*(.96 if rng(f//2,43).random()<.6 else .02)
def melt(a,t,seed=0,k=1.,frq=9):
    """縦に垂れる。列ごとに落ちる速さが違う"""
    n=cv2.resize(fbm(seed,frq,4,w=W//4,h=H//4),(W,H)); r=rng(seed,51); c=np.interp(np.arange(W),np.linspace(0,W,64),np.abs(r.normal(0,1,64))).astype(F); x,y=grid(); d=(np.maximum(n,-.6)+.9)*(.25+c[None])*t*k*H*.16; return cv2.remap(a,x+n*t*k*10*S,y-d,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
def fish(a,k=.35): r,_=polar(); x,y=grid(); q=1+k*(r*r)-k*.28; return cv2.remap(a,(x-W/2)*q+W/2,(y-H/2)*q+H/2,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
def bulge(a,k,X=.5,Y=.5,R=.4): x,y=grid(); dx,dy=(x-X*W)/H,(y-Y*H)/H; r=np.hypot(dx,dy)/R; q=1-k*np.exp(-r*r*2.2); return cv2.remap(a,dx*q*H+X*W,dy*q*H+Y*H,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101)
def vhs(a,f,k=1.):
    r=rng(f,61); x,y=grid(); l=np.cumsum(r.normal(0,1,H)); l-=l.mean(); j=np.convolve(l,np.hanning(15)/7.,'same').astype(F)*.5*k*S+r.normal(0,.7,H).astype(F)*k*S; hb=int(H*.955); j[hb:]+=np.linspace(0,150*k*S,H-hb)*r.uniform(.4,1.2); Y=a
    o=cv2.remap(a,x+j[:,None],y,cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP); yv=lum(o)[...,None]; c=o-yv; q=cv2.resize(c,(W//10,H//2),interpolation=cv2.INTER_AREA); c=cv2.resize(q,(W,H),interpolation=cv2.INTER_LINEAR); c=cv2.warpAffine(c,np.float32([[1,0,7*S],[0,1,3*S]]),(W,H),borderMode=cv2.BORDER_REPLICATE); o=yv+c
    m=np.zeros((H,W),np.uint8)
    for _ in range(r.poisson(3.5*k)): yy=int(r.random()*H); xx=int(r.random()*W); cv2.line(m,(xx,yy),(xx+int(r.exponential(220)*S),yy),int(r.uniform(130,255)),max(1,int(2*S)))
    o=o+m[...,None].astype(F)/255*.8; o[hb:]+=np.repeat(r.normal(0,.22,(H-hb,W//3+1)).astype(F),3,1)[:,:W,None]*k; return np.maximum(o,0)
def scan(a,k=.25,per=3): p=max(2,round(per*S)); s=np.ones((H,1,1),F); s[::p]=1-k; return a*s if RES>.45 else a*(1-k/p)
def shake(a,f,k,rot=.6):
    r=rng(f,71); dx,dy=r.normal(0,1,2)*k*S; return cv2.warpAffine(a,aff(W,H,.5,.5,W/2+dx,H/2+dy,1+abs(k)*.0012,r.normal(0,1)*rot*k/40),(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101)
# ───────── 文字
FONT={"fell":"IMFeENrm28P","felli":"IMFeENit28P","fellsc":"IMFeENsc28P","pica":"IMFePIrm28P","gp":"IMFeGPrm28P","gpi":"IMFeGPit28P","gpsc":"IMFeGPsc28P","ufc":"UnifrakturCook-Bold","ufm":"UnifrakturMaguntia-Book","pir":"PirataOne","gren":"GrenzeGotisch","rock":"NewRocker","j24":"Jacquard24","j12":"Jacquard12","jbas":"JacquardaBastarda9","tex":"Texturina","vt":"VT323","stm":"ShareTechMono","sm":"SpaceMono-Regular","smb":"SpaceMono-Bold","anton":"Anton","ab":"ArchivoBlack","glitch":"RubikGlitch","silk":"Silkscreen","dot":"DotGothic16","heb":"NotoSerifHebrew","cinz":"Cinzel","med":"MedievalSharp","alm":"Almendra-Bold"}
@lru(60)
def fnt(k,px): p=[q for q in sorted(glob.glob(C+"fonts/*")) if os.path.basename(q).startswith(FONT[k])]; assert p,k; return ImageFont.truetype(p[0],px)
@lru(260)
def glyph(t,font="fell",px=80,track=0.):
    """文字のアルファ（uint8）。pxは1080基準"""
    f=fnt(font,max(6,int(round(px*S)))); tr=track*px*S; L=t.split("\n"); a,d=f.getmetrics(); lh=int((a+d)*.98); ws=[]
    for s in L: ws.append(sum(f.getlength(c)+tr for c in s)-tr if track else f.getlength(s))
    w=int(max(ws)+px*S*.6)+2; h=lh*len(L)+int(px*S*.3); im=Image.new("L",(w,h),0); g=ImageDraw.Draw(im)
    for i,s in enumerate(L):
        x=(w-ws[i])/2; y=i*lh+px*S*.1
        if track:
            for c in s: g.text((x,y),c,font=f,fill=255); x+=f.getlength(c)+tr
        else: g.text((x,y),s,font=f,fill=255)
    return np.array(im)
def tmask(t,font="fell",px=80,X=.5,Y=.5,track=0.,anc="c",rot=0.,sx=1.,sy=1.):
    g=glyph(t,font,px,track); ys,xs=np.where(g>40); x0,x1,y0,y1=xs.min(),xs.max()+1,ys.min(),ys.max()+1; g=g[y0:y1,x0:x1]; h,w=g.shape; ax={"c":.5,"l":0.,"r":1.}[anc[0]]; ay={"c":.5,"t":0.,"b":1.}[anc[1] if len(anc)>1 else "c"]
    c,s=math.cos(math.radians(rot)),math.sin(math.radians(rot)); M=np.array([[c*sx,-s*sy,X*W-c*sx*ax*w+s*sy*ay*h],[s*sx,c*sy,Y*H-s*sx*ax*w-c*sy*ay*h]]); return cv2.warpAffine(g,M,(W,H),flags=cv2.INTER_LINEAR).astype(F)*(1/255.)
def fitpx(t,font,frac=.92,track=0.): g=glyph(t,font,200,track); xs=np.where(g.max(0)>40)[0]; return 200*frac*W/(xs[-1]-xs[0]+1)
# ───────── 仕上げ
@JIT
def _fin(a,g1,g2,k1,k2,kc,vig,sat,con,piv,lift,gain,seed,crush):
    H,W,_=a.shape; o=np.empty((H,W,3),np.uint8); s=np.uint32(seed*2654435761+12345)
    for y in range(H):
        vy=(y/H-.5)*1.05
        for x in range(W):
            vx=(x/W-.5)*1.05; v=1-vig*min((vx*vx+vy*vy)*2.,1.)
            b,g,r=a[y,x,0],a[y,x,1],a[y,x,2]; l=.114*b+.587*g+.299*r; t=min(max(l,0.),1.); n=(g1[y,x]*k1+g2[y,x]*k2)*(.35+1.7*t*(1-t)+.3*(1-t))
            s=np.uint32(s*np.uint32(1664525)+np.uint32(1013904223)); u=((s>>np.uint32(8))&np.uint32(0xffff))/65535.-.5
            for c in range(3):
                q=a[y,x,c]; q=l+(q-l)*sat; q=((q-piv)*con+piv)*gain*v+lift+n+kc*(g1[y,W-1-x] if c==0 else (g2[H-1-y,x] if c==2 else 0.))
                if q>.82: q=.82+.18*(1-np.exp(-(q-.82)/.18))
                if crush>0: q=np.floor(q*crush+.5+u*.8)/crush
                q=q*255+u; o[y,x,c]=0 if q<0 else (255 if q>255 else int(q))
    return o
def finish(a,f,k1=.05,k2=.035,kc=.012,vig=.25,sat=1.,con=1.,piv=.4,lift=0.,gain=1.,crush=0): return _fin(a.astype(F),grain(f,0),grain(f,2,3),k1,k2,kc,vig,sat,con,piv,lift,gain,f+1,crush)
