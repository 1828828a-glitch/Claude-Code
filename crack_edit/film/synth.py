"""音の部品。全部ここで計算して作る（録音はモレスキの声だけ）。"""
import numpy as np, numba as nb
from scipy.signal import butter, sosfilt, fftconvolve
SR=48000
def tt(d): return np.arange(int(d*SR))/SR
def bp(x,lo,hi,o=2): return sosfilt(butter(o,[lo,min(hi,SR*.49)],"band",fs=SR,output="sos"),x,axis=0)
def lp(x,f,o=2): return sosfilt(butter(o,f,"low",fs=SR,output="sos"),x,axis=0)
def hp(x,f,o=2): return sosfilt(butter(o,f,"high",fs=SR,output="sos"),x,axis=0)
def norm(x,p=1.): return x*(p/(np.abs(x).max()+1e-9))
def sat(x,d): return np.tanh(x*d)/np.tanh(d)
def fade(x,a=.002,b=.004):
    n=len(x); a,b=max(1,int(a*SR)),max(1,int(b*SR)); e=np.ones(n); e[:a]=np.linspace(0,1,a); e[-b:]*=np.linspace(1,0,b); return x*(e if x.ndim==1 else e[:,None])
def st(x,pan=0.): a=(pan+1)*np.pi/4; return np.stack([x*np.cos(a),x*np.sin(a)],1)*1.2
def kick(r,drive=3.,tail=.17,f0=60.,mid=.0):
    t=tt(.42); f=f0+310*np.exp(-t/.010)+95*np.exp(-t/.045); x=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t/tail); x=sat(x+.12,drive)-np.tanh(.12*drive)/np.tanh(drive); x+=hp(r.normal(size=len(t)),2500)*np.exp(-t/.0022)*.35
    if mid: x+=mid*sat(bp(x,220,900)*4,2.5)
    return fade(hp(x,28),.0004,.05)
def snare(r,bright=1.):
    t=tt(.26); n=r.normal(size=len(t)); x=bp(n,900,9000)*np.exp(-t/.055)*.9+hp(n,5000)*np.exp(-t/.02)*.6*bright; x+=np.sin(2*np.pi*(190+120*np.exp(-t/.012))*t)*np.exp(-t/.05)*.9
    for d in (.0,.009,.019): k=int(d*SR); x[k:]+=bp(r.normal(size=len(t)-k),1200,4200)*np.exp(-t[:len(t)-k]/.012)*.55
    return fade(sat(x,1.9),.0003,.03)
def hat(r,d=.03): t=tt(.16); return fade(hp(r.normal(size=len(t)),7600,4)*np.exp(-t/d),.0003,.02)
def modal(r,f,q,dur,ng=0.): 
    t=tt(dur); x=np.zeros(len(t)); 
    for a,b in zip(f,q): x+=np.sin(2*np.pi*a*t+r.uniform(0,6.28))*np.exp(-t/b)*r.uniform(.3,1)*(200/a)**.25
    if ng: x+=bp(r.normal(size=len(t)),300,9000)*np.exp(-t/.02)*ng
    return x
def slam(r,big=1.):
    f=np.sort(r.uniform(70,900,16)*np.array([1]*16)); f=np.r_[f,r.uniform(900,5200,18)]; q=np.r_[r.uniform(.25,1.3,16),r.uniform(.04,.4,18)]; m=norm(modal(r,f,q,2.2,.8)); t=tt(2.2); s=np.sin(2*np.pi*np.cumsum(34+90*np.exp(-t/.05))/SR)*np.exp(-t/.5); n=lp(r.normal(size=len(t)),700)*np.exp(-t/.16)*1.4; a=sat(m*.8+s*1.1*big+n*.5,2.6)
    b=sat(np.roll(m,int(.007*SR))*.8+s*1.1*big+lp(r.normal(size=len(t)),700)*np.exp(-t/.16)*.7,2.6); return fade(np.stack([a,b],1),.0005,.3)
def glass(r,n=170,spread=.5,dur=1.6):
    L=int(dur*SR); o=np.zeros((L,2)); x=np.zeros(L)
    t=tt(.02); 
    for k in range(5): p=int(abs(r.normal(0,.006))*SR); x[p:p+len(t)]+=hp(r.normal(size=len(t)),1800)*np.exp(-t/.003)*r.uniform(.6,1.4)
    o+=x[:,None]
    for k in range(n):
        p=int(min(dur-.3,r.exponential(spread*.4))*SR); f=r.uniform(1900,11500); d=r.uniform(.012,.13)*(5000/f)**.6; m=int(min(.3,d*6)*SR); u=np.arange(m)/SR; g=(np.sin(2*np.pi*f*u)+.6*np.sin(2*np.pi*f*r.uniform(1.4,2.3)*u))*np.exp(-u/d)*r.uniform(.05,.5)*np.exp(-p/SR/spread); a=r.uniform(0,1.57); o[p:p+m,0]+=g*np.cos(a); o[p:p+m,1]+=g*np.sin(a)
    return fade(sat(o*.9,1.3),.0002,.2)
def crackle(r,n=9,spread=.12,dur=.5):
    L=int(dur*SR); o=np.zeros((L,2))
    for k in range(n): p=int(r.uniform(0,spread)**1.0*SR); m=int(.05*SR); u=np.arange(m)/SR; g=bp(r.normal(size=m),r.uniform(500,1500),r.uniform(3000,9000))*np.exp(-u/r.uniform(.0008,.005))*r.uniform(.4,1.4)+np.sin(2*np.pi*r.uniform(140,420)*u)*np.exp(-u/.012)*.5; a=r.uniform(.2,1.37); o[p:p+m,0]+=g*np.cos(a); o[p:p+m,1]+=g*np.sin(a)
    return o
def brown(r,n): x=np.cumsum(r.normal(size=n)); x=hp(x,22); return x/(x.std()+1e-9)
def rocket(r,d):
    n=int(round(d*SR)); o=[]
    for c in (0,1):
        x=brown(r,n)*.5+bp(r.normal(size=n),60,900)*.9; e=np.zeros(n+4800)
        for p in r.integers(0,n,int(d*85)): m=r.integers(300,2400); e[p:p+m]+=np.exp(-np.arange(m)/(m*.25))*r.uniform(.3,2.2)*1.0
        o.append(sat(x*(.55+e[:n]*.9),1.5))
    return np.stack(o,1)
@nb.njit(parallel=True,fastmath=True)
def _add(f0,amp,phs,n,blk,form,vib,vibr,pan,out):          # 声：倍音加算。form[ブロック, 帯域(60Hz刻み)]
    V=len(f0); nbk=form.shape[0]; T=nb.get_num_threads(); tmp=np.zeros((V,n,2),np.float32)
    for v in nb.prange(V):
        ph=0.; a=np.cos((pan[v]+1)*np.pi/4); b=np.sin((pan[v]+1)*np.pi/4); K=int(min(60,9000/f0[v]))
        for i in range(n):
            t=i/48000.; f=f0[v]*(1+vib[v]*np.sin(2*np.pi*vibr[v]*t+phs[v,0])*min(1.,t*1.4)); ph+=2*np.pi*f/48000.; bi=min(nbk-1,i//blk); s=0.
            for k in range(1,K+1):
                fk=f*k/60.; q=int(fk); 
                if q>=form.shape[1]-1: break
                w=fk-q; g=form[bi,q]*(1-w)+form[bi,q+1]*w
                if g>1e-4: s+=g*np.sin(ph*k+phs[v,k%phs.shape[1]])/k**.35
            tmp[v,i,0]=s*a*amp[v]; tmp[v,i,1]=s*b*amp[v]
    for i in nb.prange(n):
        x=0.;y=0.
        for v in range(V): x+=tmp[v,i,0]; y+=tmp[v,i,1]
        out[i,0]=x; out[i,1]=y
VOW={"a":((730,90,1),(1090,110,.55),(2440,170,.32),(3400,250,.2)),"o":((450,80,1),(800,90,.45),(2600,170,.12),(3300,250,.08)),"i":((290,60,1),(2250,130,.45),(3000,170,.35),(3700,250,.2)),"u":((320,60,1),(700,80,.25),(2300,170,.05),(3200,250,.03)),"e":((530,80,1),(1840,120,.5),(2480,170,.35),(3500,250,.2))}
def choir(r,freqs,dur,vow="uoa",bright=(0.,1.),spread=3,det=.0045):
    n=int(dur*SR); blk=960; B=n//blk+1; f=np.arange(160)*60.; F=np.zeros((B,160))
    for b in range(B):
        x=b/max(1,B-1)*(len(vow)-1); i=min(int(x),len(vow)-2) if len(vow)>1 else 0; w=x-i; e=np.zeros(160)
        for vv,ww in (((vow[i],1-w),(vow[i+1],w)) if len(vow)>1 else ((vow[0],1.),)):
            for c,bw,g in VOW[vv]: e+=ww*g/(1+((f-c)/(bw*1.6))**2)
        br=bright[0]+(bright[1]-bright[0])*b/max(1,B-1); F[b]=e+br*.16*np.exp(-f/5200)+.03*np.exp(-f/900)
    f0=[];am=[];pn=[]
    for q in freqs:
        for s in range(spread): f0.append(q*(1+r.normal(0,det))); am.append((240/q)**.35/spread); pn.append(r.uniform(-.95,.95))
    V=len(f0); o=np.zeros((n,2)); _add(np.array(f0),np.array(am),r.uniform(0,6.28,(V,61)),n,blk,F,np.abs(r.normal(.0045,.0015,V)),r.uniform(4.6,6.3,V),np.array(pn),o); return o/np.sqrt(len(freqs))/3
def hum(r,n,buzz=.25):          # 蛍光灯：60Hzの倍音列そのもの
    t=np.arange(n)/SR; x=sum(a*np.sin(2*np.pi*60*k*t+p) for k,a,p in ((1,.55,0),(2,1.,.4),(3,.22,1.1),(4,.42,2.),(5,.12,.3),(6,.26,.9),(8,.15,.2),(10,.10,1.7),(12,.07,2.2),(14,.05,.1),(20,.03,.5))); z=hp(r.normal(size=n),3000)*(np.abs(np.sin(2*np.pi*60*t))**6)*buzz; return x*.5+z
def ir(r,d=6.5,dark=3200,pre=.012,er=1.):
    n=int(d*SR); t=np.arange(n)/SR; o=[]
    for c in (0,1):
        x=np.zeros(n); w=r.normal(size=n)
        for lo,hi,k in ((40,250,1.15),(250,1000,1.),(1000,dark,.72),(dark,9000,.34)): x+=bp(w,lo,hi)*np.exp(-t*6.9/(d*k))
        for k in range(14): p=int(r.uniform(.006,.09)*SR); x[p]+=er*r.choice([-1,1])*r.uniform(2,6)*np.exp(-p/SR*14)
        q=int(pre*SR); x=np.r_[np.zeros(q),x[:-q]]; o.append(x)
    h=np.stack(o,1); return h/np.sqrt((h**2).sum(0).mean())
def rev(x,h): return np.stack([fftconvolve(x[:,c],h[:,c])[:len(x)] for c in (0,1)],1)
def paul(x,k,win=.35,r=None):     # 位相をばらして引き伸ばす
    n=int(win*SR)//2*2; w=np.sin(np.pi*(np.arange(n)+.5)/n); H=n//2; m=int(len(x)*k)//H; o=np.zeros((m+2)*H); 
    for i in range(m): p=int(i*H/k); s=x[p:p+n]; s=np.pad(s,(0,n-len(s))); S=np.abs(np.fft.rfft(s*w)); o[i*H:i*H+n]+=np.fft.irfft(S*np.exp(1j*r.uniform(0,2*np.pi,len(S))),n)*w
    return o
@nb.njit(fastmath=True)
def limit(x,thr,att,rel,look):
    n=len(x); g=np.ones(n); cur=1.; o=np.empty_like(x)
    pk=np.empty(n)
    for i in range(n): pk[i]=max(abs(x[i,0]),abs(x[i,1]))
    # 先読み最大
    dq=np.empty(n,np.int64); h=0; tl=0
    for i in range(n+look):
        if i<n:
            while tl>h and pk[dq[tl-1]]<=pk[i]: tl-=1
            dq[tl]=i; tl+=1
        j=i-look
        if j>=0:
            while dq[h]<j: h+=1
            m=pk[dq[h]]; t=thr/m if m>thr else 1.; c=att if t<cur else rel; cur=t+(cur-t)*c; o[j,0]=x[j,0]*cur; o[j,1]=x[j,1]*cur
    return o
def crush(x,bits=5,ds=6): y=np.repeat(x[::ds],ds,0)[:len(x)]; q=2**bits; return np.round(y*q)/q
def speed(x,curve):               # 可変速の再生。curveは1標本ごとの速さ
    p=np.cumsum(curve); p=np.clip(p,0,len(x)-2); i=p.astype(int); w=(p-i)[:,None]; return x[i]*(1-w)+x[i+1]*w
