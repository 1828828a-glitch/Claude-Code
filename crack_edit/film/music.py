"""譜面から64秒を鳴らす。主音は60Hz＝電灯線のハム。和音はその倍音列だけで組む。"""
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"
import sys, time, numpy as np, soundfile as sf
from synth import *; from score import *
C=ROOT; T0=time.time(); r=np.random.default_rng(1919)
TAIL=6*SR; LEN=N*SPF; B=lambda: np.zeros((LEN+TAIL,2)); F=lambda b,f=0: int((b*BAR+f)*SPF)
def put(bus,x,p,g=1.,pan=0.):
    if x.ndim==1: x=st(x,pan)
    p=int(p); 
    if p<0: x=x[-p:]; p=0
    n=min(len(x),len(bus)-p)
    if n>0: bus[p:p+n]+=x[:n]*g
def log(*a): print(*a,round(time.time()-T0,1),"s",flush=True)
drum,perc,grain,bass,arp,pad,fx,nz,void,vox=[B() for _ in range(10)]; HALL=ir(r,6.5); ROOM=ir(r,1.3,5200,.004,2.); FAR=ir(r,4.5,1500,.03,.4)
sec={n:(a,b) for n,a,b in SEC}
# --- 打楽器
K={"HIT1":[kick(r,2.6,.15) for _ in range(3)],"HIT2":[kick(r,6.,.20,mid=.35) for _ in range(3)],"HIT3":[kick(r,11.,.13,mid=.7) for _ in range(3)]}; S={"HIT1":[snare(r) for _ in range(3)],"HIT2":[sat(snare(r,1.4),3) for _ in range(3)],"HIT3":[sat(snare(r,1.6),5) for _ in range(3)]}; H=[hat(r) for _ in range(6)]; Ho=[hat(r,.075) for _ in range(3)]
def which(b): return next((n for n,a,c in SEC if a<=b<c),None)
sc=np.ones(LEN+TAIL)
for b,k in KICK.items():
    w=which(b)
    for i,f in enumerate(k):
        gap=min([q-f for q in k if q>f]+[48-f]); x=K[w][i%3]; m=int(min(len(x),(gap*SPF if gap<12 else 1e9))); x=fade(x[:m].copy(),.0003,.004); g=1. if gap>2 else .62; put(drum,x,F(b,f),g*(1. if w!="HIT3" else .85))
        d=np.arange(int(.32*SR))/SR; e=1-(.86 if gap>3 else .55)*np.exp(-(d/.085)**1.5); p=F(b,f); sc[p:p+len(e)]=np.minimum(sc[p:p+len(e)],e)
for b,k in SNARE.items():
    for i,f in enumerate(k): put(drum,S[which(b)][i%3],F(b,f),.62,r.uniform(-.15,.15))
for b in list(range(5,12))+[16,17,20,26,27,28,29]:
    w=which(b); step=2 if b in (10,17,20,27,29) else 3
    for f in range(0,48,step):
        if w=="HIT2" and r.random()<.25: continue
        put(perc,H[r.integers(6)],F(b,f),.17*r.uniform(.5,1.),r.uniform(-.7,.7))
    for f in (6,18,30,42): put(perc,Ho[r.integers(3)],F(b,f),.26,r.uniform(-.3,.3))
SL=[slam(r) for _ in range(5)]; GL=[glass(r,r.integers(130,260),r.uniform(.3,.7)) for _ in range(5)]
for i,f in enumerate(SLAM): put(fx,SL[i%5],f*SPF,.80 if f>=16*48 else .5)
for i,f in enumerate(GLASS): put(fx,GL[i%5],f*SPF,.62)
log("drums")
# --- カットごとの粒：映写機の爪のように全カットで必ず鳴る
def ping(f,d): t=tt(d*5); return (np.sin(2*np.pi*f*t)+.5*np.sin(2*np.pi*f*2.76*t))*np.exp(-t/d)
G=[]
for k in range(28):
    t=tt(.035); c=k%7
    x={0:lambda:hp(r.normal(size=len(t)),3000)*np.exp(-t/.0016),1:lambda:ping(60*r.choice([16,20,24,32,40]),.006)[:len(t)],2:lambda:bp(r.normal(size=len(t)),900,2600)*np.exp(-t/.004)*1.6,3:lambda:np.sign(np.sin(2*np.pi*60*r.choice([8,12,20,30])*t))*np.exp(-t/.007)*.5,4:lambda:hp(np.r_[1.,np.zeros(len(t)-1)]+r.normal(size=len(t))*np.exp(-t/.0008),1200)*1.5,5:lambda:bp(r.normal(size=len(t)),2500,7000)*np.exp(-((t-.006)/.004)**2),6:lambda:np.sin(2*np.pi*np.cumsum(3800*np.exp(-t/.006)+200)/SR)*np.exp(-t/.009)}[c](); G.append(fade(norm(np.asarray(x)[:len(t)]),.0002,.004))
for i,(f,L) in enumerate(shots()):
    s_=section(f)[0]; g={"PRO":.16,"HIT1":.22,"HIT2":.30,"HIT3":.24}.get(s_,0)
    if g: put(grain,G[(i*5+L)%28],f*SPF,g*(1. if L>1 else .7),.75*(-1)**i)
# --- 低音
def saws(f,n,cut=1400,det=.006):
    t=np.arange(n)/SR; o=np.zeros((n,2))
    for c,sg in ((0,-1),(1,1)):
        for dd in (0,det*sg): 
            for k in range(1,int(cut*2.2/f)): o[:,c]+=np.sin(2*np.pi*f*(1+dd)*k*t+k*.7)/k/(1+(k*f/cut)**4)
    return o*.42
def basson(b0,f,root,frames,g,drive,cut): x=saws(root,frames*SPF,cut); x=sat(x+np.sin(2*np.pi*root*np.arange(len(x))/SR)[:,None]*.8,drive); put(bass,fade(x,.003,.01),F(b0,f),g)
for b,root,cut in ((5,60,700),(6,60,900),(7,80,1000),(8,80,1300),(9,90,1500),(10,90,2000),(11,60,2600)): basson(b,0,root,48,.50,1.8,cut)
basson(12,0,60,36,.5,2.4,4200)
for b,root,cut in ((16,64,1500),(17,60,2300),(18,64,1200),(19,42.2,900),(20,64,2600),(21,60,3400)): basson(b,0,root,48 if b!=21 else 36,.52,4.5,cut)
for b in range(26,31): basson(b,0,(60,64,60,67.5,60)[b-26],48 if b<30 else 24,.42,9.,5200)
bass*=sc[:,None]; log("bass")
# --- アルペジオ：倍音列を駆け上がる。カットと同じ格子で刻む
def pluck(f,d,ix=2.4): t=tt(d); e=np.exp(-t/(d*.32)); return fade(np.sin(2*np.pi*f*t+ix*e*np.sin(2*np.pi*f*2*t)+.6*e*np.sin(2*np.pi*f*7*t))*e,.0008,.004)
SEQ=[8,12,15,10,16,12,20,15,24,16,18,12]
for b in range(5,13):
    f=0; j=0
    for L in CUTS[b]:
        for q in range(0,L,3 if L>=3 else L):
            if b==12 and f+q>=36: break
            h=SEQ[(j+b*5)%12]*(1 if b<11 else 1+((b-11)*48+f)/96*.0+0)*(2 if b in (10,12) and j%3==0 else 1); root={7:80,8:80,9:90,10:90}.get(b,60); x=pluck(root*h/ (1 if root==60 else 1.),.16 if L>=3 else .07,1.5+b*.18); put(arp,x,F(b,f+q),.17,.6*np.sin(j*1.9)); j+=1
        f+=L
for b in (16,17,18,20,21):
    f=0;j=0
    for L in CUTS[b]:
        if not (b==21 and f>=36): h=[17,16,25.6,11,17,32,23,16][(j*3+b)%8]; put(arp,crush(pluck(60*h*(1+.013*(j%3)),.12 if L>2 else .05,5.),4,5),F(b,f),.15,.8*(-1)**j); j+=1
        f+=L
for b in range(26,31):
    f=0;j=0
    for L in CUTS[b]:
        if b==30 and f>=24: break
        put(arp,crush(pluck(60*[32,45,34,51,36,64][j%6]*(1+j*.004),.05,7.),4,4),F(b,f),.15,.9*(-1)**j); j+=1; f+=L
arp+=rev(arp,ROOM)*.5; arp*=(.45+.55*sc)[:,None]; log("arp")
# --- 神の和音
def ch(b,fr,frames,freqs,g,**k): x=choir(r,freqs,frames/FPS+.25,**k); put(pad,fade(x,.03,.22),F(b,fr),g)
ch(5,0,96,[60*h for h in (2,3,4,5,6,8,10)],1.15,vow="oa",bright=(.1,.5)); ch(7,0,96,[80*h for h in (2,3,4,5,6,8,10)],1.15,vow="ao",bright=(.3,.7)); ch(9,0,96,[90*h for h in (2,3,4,5,6,8,9)],1.15,vow="oa",bright=(.5,1.)); ch(11,0,96,[60*h for h in (2,3,4,5,6,7,8,9,10,11,12,14,16)],1.7,vow="aei",bright=(.8,3.2))
log("choir1")
ch(16,0,96,[64*h**1.035 for h in (2,3,3.6,4,6,7.2)],1.2,vow="au",bright=(.6,1.2)); ch(18,0,48,[64*h**1.06 for h in (2,3,3.6,4,6)],1.2,vow="oa",bright=(.4,.9)); ch(19,0,48,[42.2*h for h in (2,3,4,5.6,8,11.3)],1.5,vow="uo",bright=(.1,.4)); ch(20,0,84,[60*h**1.08 for h in (2,3,3.6,4,5,6,7.2,9)],1.4,vow="eia",bright=(1.,2.6))
ch(26,0,120,[60*h*(1+r.normal(0,.012)) for h in (4,5,6,7,8,9,10,11,12,13,14)],1.6,vow="aea",bright=(1.,2.4),det=.012); ch(28,24,120,[60*h*(1+r.normal(0,.03)) for h in (4,6,7,8,9,11,12,13,15,17,19,21)],1.9,vow="aiei",bright=(2.,4.5),det=.02)
gate=np.ones(LEN+TAIL)                                                       # HIT IIは和音も割る
for b in (16,17,20,21):
    f=0
    for j,L in enumerate(CUTS[b]):
        if (j*7+b)%5<2: gate[F(b,f):F(b,f+L)]=.12
        f+=L
gate=np.convolve(gate,np.ones(240)/240,"same"); pad*=gate[:,None]; pad=pad*(.35+.65*sc)[:,None]; log("choir2")
# --- モレスキの声。高揚の底にも最初から埋まっている
v,vs=sf.read(C+"audio/src/AlessandroMoreschi_1.flac"); v=v.mean(1); from scipy.signal import resample_poly; v=resample_poly(v,160,147)
def rs(x,k): q=np.arange(0,len(x)-1,k); i=q.astype(int); w=q-i; return x[i]*(1-w)+x[i+1]*w
n1=norm(bp(rs(v[int(2.78*SR):int(3.55*SR)],540/529.),300,6000)); n2=norm(bp(rs(v[int(177.2*SR):int(179.6*SR)],480/462.5),300,6000))
P1=paul(n1,20,.30,r); P2=paul(n2,7,.30,r); P2b=paul(n2,7,.27,r); P1b=paul(n1,20,.28,r); m_=min(len(P1),len(P1b)); Q=np.stack([P1b[:m_],P1[:m_]],1)
put(pad,fade(norm(Q[:F(0,192)])*.55,1.2,1.),F(9)); put(pad,fade(norm(np.stack([x_[:min(len(P2),len(P2b))] for x_ in (P2,P2b)],1)[:F(0,240)])*.5,.4,.4),F(26)); put(pad,fade(norm(rs(P2,1.5))[:F(0,150)]*.35,.5,1.),F(13))
# --- 上昇、ロケット、警報、核
def riser(d,a=300,b=9000,p=2.): n=int(d*SR); t=np.linspace(0,1,n); x=r.normal(size=n); o=np.zeros(n); 
def sweep(d,a,b,q=.5,p=2.):
    n=int(round(d*SR)); o=np.zeros((n,2)); blk=1200
    for c in (0,1):
        x=r.normal(size=n+blk); y=np.zeros(n+blk); w=np.hanning(2*blk)
        for i in range(-1,n//blk+1):
            u=np.clip(i*blk/n,0,1); f=a*(b/a)**(u**p); s,e=max(0,i*blk),min(n+blk,(i+2)*blk); 
            if e-s<200: continue
            y[s:e]+=bp(x[s:e],f*(1-q*.6),min(20000,f*(1+q)),1)*w[s-i*blk:s-i*blk+e-s]
        o[:,c]=y[:n]*np.linspace(0,1,n)**1.6
    return norm(o)
put(nz,sweep(96/FPS,300,11000),F(11),.85); put(nz,fade(rocket(r,96/FPS),.01,.6)*np.linspace(1,.25,F(0,96))[:,None],F(5),.42); put(nz,fade(rocket(r,72/FPS),.01,.8),F(9),.30)
t=np.arange(F(0,84))/SR; g_=np.cumsum(60*2**(t/t[-1]*4.5))/SR; up=sum(np.sin(2*np.pi*g_*k*(1+.002*s))/k for k in range(1,9) for s in (-1,1)); put(nz,fade(up*np.linspace(0,1,len(t))**2*.10,.01,.01),F(11))
w=hp(r.normal(size=(F(0,12),2)),700)*.30; put(nz,fade(w*np.linspace(.5,1,len(w))[:,None],.02,.003),F(12,36)); put(nz,sweep(48/FPS,200,9000),F(20,36),.55)
put(nz,fade(rocket(r,60/FPS),.002,1.2),F(19),.8); put(nz,fade(rocket(r,144/FPS),.002,.02),F(26),.55); put(nz,fade(rocket(r,69/FPS),.3,.003)*np.linspace(.6,1.5,F(0,69))[:,None],F(29),.75)
t=np.arange(F(0,216))/SR; fs=330+300*np.sin(2*np.pi*t/1.6-1.57)*.5+150+t*22; ph=np.cumsum(fs)/SR; si=sat(sum(np.sin(2*np.pi*ph*k)/k for k in (1,2,3,5)),2.5); put(nz,rev(st(fade(si,.6,.01)),ROOM)*.12+st(fade(si,.6,.01),.2)*.055,F(26))
put(nz,sweep(69/FPS,400,13000,p=1.),F(29),1.0); w=hp(r.normal(size=(F(0,21),2)),500)*.42; put(nz,fade(w,.05,.002),F(30,24)); log("noise")
# --- 残響つきでまとめ、HIT IIの終わりはテープが止まる
music=drum*1.0+perc+bass*.44+arp*1.55+pad*1.05+nz*.62+fx*.85+grain*1.7
wet=rev(pad*.75+fx*.9+arp*.5+nz*.18+drum*.06,HALL); music_w=music+wet*.42
def tape(bus,a,b,p=1.6): n=b-a; c=np.linspace(1,0,n)**(1/p); x=speed(bus[a-0:b+0],c); bus[a:b]=x[:n]
tape(music_w,F(21,36),F(22)); seg=music_w[F(17):F(18)].copy(); half=np.stack([np.interp(np.arange(0,len(seg)//2,.5),np.arange(len(seg)),seg[:,c]) for c in (0,1)],1); put(music_w,lp(fade(half,.01,.05),2400)*.42,F(19)); s0=F(18,36); q=music_w[s0:s0+2*SPF].copy()
for k in range(6): u=rs(np.r_[q[:,0],q[:,0]],1+k*.13)[:2*SPF]; music_w[s0+k*2*SPF:s0+(k+1)*2*SPF]=fade(np.stack([u,u[::-1]*.3+u*.7],1),.0005,.0008)*1.05
# --- 境目：高揚は断ち切られる
m=np.ones(LEN+TAIL); rel=np.zeros(LEN+TAIL)
for a,b in ((F(5),F(13)),(F(16),F(22)),(F(26),F(30,45))): rel[a:b]=1
rel=np.convolve(rel,np.ones(48)/48,"same"); hit=music_w*rel[:,None]
# --- 空虚：同じ曲がずっと遠くで鳴っている
def ghost(a,b,k,cut,g,at,fo=1.): x=music_w[F(a):F(b)]; x=np.stack([np.interp(np.arange(0,len(x)-1,k),np.arange(len(x)),x[:,c]) for c in (0,1)],1); x=lp(x,cut,4); x=hp(x*.35+rev(np.r_[x,np.zeros((SR,2))],FAR)[:len(x)]*.9,48); x*=10**(g/20)/np.sqrt((x**2).mean()); put(void,fade(x,.35,fo),at)
ghost(9,12,1.,260,-33.5,F(13)); ghost(9,11,.5,300,-36.5,F(22)); ghost(26,28,.36,170,-42.,F(31),3.)
hm=np.stack([hum(r,LEN+TAIL),hum(r,LEN+TAIL)],1); e=np.zeros(N+1)
for f in range(N):
    n_,u,a,b=section(f); fl=flick(f)
    e[f]={"WARN":.030*min(1,(f-a)/60)*(1 if f>8 else 0),"PRO":(.055+.05*u)*fl if f<b-4 else 0,"VOID1":.060*fl,"VOID2":.075*fl,"HIT1":.02,"HIT2":.02,"HIT3":.02}.get(n_,0)
    if n_=="VOID3": k=sum(f>=x for x in LIGHTS); e[f]=(.062,.034,.016,0)[k]*fl*min(1,(f-a+4)/20)
ee=np.interp(np.arange(LEN+TAIL)/SPF,np.arange(N+1),e); ee=np.convolve(ee,np.ones(160)/160,"same"); void+=hm*ee[:,None]
def tin(a,b,f,g,d): t=np.arange(F(0,b-a))/SR; x=np.sin(2*np.pi*f*t)*np.exp(-t/d)*np.clip(t/.02,0,1); put(void,fade(np.stack([x,np.sin(2*np.pi*(f+3)*t)*np.exp(-t/d)*np.clip(t/.05,0,1)],1),.01,.3)*g,a*SPF)
tin(13*48,16*48,7200,.030,2.2); tin(22*48,26*48,5400,.026,2.6); tin(31*48,40*48,7200,.040,3.4); tin(31*48,40*48,3360,.015,2.)
def lub(g): t=tt(.32); a=np.sin(2*np.pi*(52+40*np.exp(-t/.02))*t)*np.exp(-t/.065); b=np.zeros(len(t)); k=int(.115*SR); b[k:]=(np.sin(2*np.pi*(64+45*np.exp(-t/.02))*t)*np.exp(-t/.045))[:-k]*.7; return fade((a+b)*g,.001,.05)
f=2*48; per=19.
while f<5*48-6: put(void,lub(.26),f*SPF); per=max(7.,per*.92); f+=per
for a,b,p0,k in ((13*48,16*48,8.,1.16),(22*48,26*48,12.,1.07),(31*48,31*48+200,9.,1.2)):
    f=a+3; p=p0; g=.17
    while f<b: put(void,lub(g),f*SPF); f+=p; p*=k; g*=.93
# 吸う息と吐く息
def breath(d,inh): n=int(d*SR); t=np.linspace(0,1,n); x=r.normal(size=n); y=bp(x,350,1500)*.6+bp(x,1700,4200)*.5+hp(x,6000)*.12; e=(t**1.8 if inh else np.exp(-t*3.2)*np.clip(t*30,0,1)); return norm(fade(y*e,.01,.004 if inh else .3))
put(void,st(breath(34/FPS,True),-.1),F(4,10),.20); put(void,st(breath(1.7,False),.1),F(13,5),.045); put(void,st(breath(2.2,False),-.1),F(31,8),.035)
X=[crackle(r,r.integers(3,14),r.uniform(.03,.2)) for _ in range(12)]
for i,(f,g) in enumerate([(2*48,.25),(2*48+42,.3),(3*48+12,.3),(3*48+36,.35),(4*48+6,.4),(13*48+60,.25),(14*48+30,.25),(15*48+6,.35),(15*48+24,.45),(15*48+34,.55),(15*48+40,.7),(15*48+45,.9),(25*48+12,.4),(25*48+26,.5),(25*48+36,.65),(25*48+42,.85),(25*48+45,1.),(31*48+144,.18)]): x=X[i%12]; put(void,x*.8+rev(np.r_[x,np.zeros((SR,2))],ROOM)[:len(x)]*.4,f*SPF,g*.42)
def thud(f0=95.): t=tt(.3); return np.sin(2*np.pi*np.cumsum(f0*(1+.6*np.exp(-t/.008)))/SR)*np.exp(-t/.05)+bp(r.normal(size=len(t)),200,1400)*np.exp(-t/.012)*.7
for f in KNOCK: x=st(thud(110),.55); x=np.r_[x,np.zeros((SR,2))]; put(void,x*.5+rev(x,ROOM)*1.0,f*SPF,.22)
for i,f in enumerate(LIGHTS): x=st(thud(70)*1.2+np.r_[np.zeros(1900),G[4]*1.3,np.zeros(20000)][:int(.3*SR)]+np.r_[np.zeros(5200),G[2]*.8,np.zeros(20000)][:int(.3*SR)],(-.4,.4,0)[i]); x=np.r_[x,np.zeros((4*SR,2))]; put(void,x*.7+rev(x,HALL)*.55,f*SPF,.20)
for k in range(5): f=22*48+k*36+8; t=tt(.07); put(void,st(fade(np.sign(np.sin(2*np.pi*960*t))*.5,.001,.005),-.6),f*SPF,.03)
# 囁き：言葉になる前の声
n=F(4); wh=np.zeros((n,2))
for c in (0,1):
    p=0
    while p<n-9000:
        d=int(r.uniform(.05,.17)*SR); a=r.uniform(.3,1.); f1,f2=r.uniform(300,850),r.uniform(1000,2700); x=r.normal(size=d+800); y=bp(x,f1*.8,f1*1.25)+bp(x,f2*.88,f2*1.14)*.8+(hp(x,5200)*.5 if r.random()<.35 else 0); wh[p:p+d,c]+=fade(y[:d],.012,.03)*a; p+=int(d*r.uniform(.75,1.15))+(int(r.uniform(.15,.5)*SR) if r.random()<.14 else 0)
put(void,fade(norm(wh)*np.interp(np.arange(n),[0,n*.25,n*.7,n],[0,.4,1,1])[:,None],.1,.02),F(22),.040)
# 遠い声：Incipit Lamentatio の結び（1904年）。終止音418Hzは60Hzの第7倍音とほぼ重なる
a,b=171.18,181.30; s=v[int(a*SR):int(b*SR)]; s=rs(s,420/417.6); s=norm(hp(s,190)); n=len(s); near=np.linspace(0,1,n)**1.5; far_=lp(s,1700,2); s2=st(far_*(1-near)+lp(s,5200,1)*near); s2=fade(s2,1.1,.5); s2*=10**(-31/20)/np.sqrt((s2**2).mean()); z=np.r_[s2,np.zeros((5*SR,2))]; wv=rev(z,HALL); nr=np.r_[near,np.ones(5*SR)]; put(vox,z*(.12+.88*nr)[:,None]+wv*(.95-.45*nr)[:,None],F(32,28))
log("void")
# 最後の1コマだけ結晶が鳴る
end=np.zeros((LEN+TAIL,2)); put(end,GL[1][:int(1.0*SPF)],LEN-SPF,.35); put(end,st(ping(60*40,.03)),LEN-SPF,.25)
vg=np.zeros(LEN+TAIL)
for n_,a,b in SEC: vg[F(a):F(b)]={"WARN":1,"PRO":1,"VOID1":1,"VOID2":1,"VOID3":1}.get(n_,.55)
vg[F(4,44):F(5)]=0; vg[F(30,45):F(31)]=0; vg[LEN-34*SPF:]=0                      # 直前の無音と、灯りが消えたあとの無音
vg=np.convolve(vg,np.ones(96)/96,"same")
hit=hit+hp(hit,2400,1)*.85+bp(hit,420,1900,1)*.55; hitL=limit(sat(hit*.78,1.15)*.80,.66,np.exp(-1/(.0015*SR)),np.exp(-1/(.055*SR)),96); hitL*=(1-.0*rel)[:,None]
mix=hitL*.93+(void*.56+vox*.50)*vg[:,None]+end; mix=hp(mix,24); mix=mix[:LEN]; mix=limit(mix,.60,np.exp(-1/(.0008*SR)),np.exp(-1/(.05*SR)),64); mix[LEN-int(.0006*SR):]*=np.linspace(1,0,int(.0006*SR))[:,None]
sf.write(C+"audio/mix.wav",mix,SR,subtype="PCM_24"); np.savez_compressed(C+"audio/stems_rms.npz",**{k:np.sqrt((v_[:LEN].reshape(N,SPF,2)**2).mean((1,2))) for k,v_ in dict(hit=hitL,void=void,vox=vox,mix=mix).items()}); log("done")
