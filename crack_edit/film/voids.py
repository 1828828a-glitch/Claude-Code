"""空虚の3区間と警告カード"""
import master as M
from edl import *
def K(f): return M.KOF[f]
def plate(k,z=1.,fx=.5,fy=.5): return fl(place(empty() if k==30 else st(k),fx,fy,z=z))
RIPB=dict(rim=.5,glow=.55)
def hold(n,k=14.):
    """粒子の更新がだんだん間遠になり、最後は止まる。空虚では粒子まで静止する"""
    t_=0
    while True:
        s_=max(1,int(t_/k))
        if t_+s_>n: return t_
        t_+=s_
# ───── VOID I
V1=veins(411,.66,.02,ang=112,ln=1500,n=1,br=.26,wd=4.2,jit=.24)
def void1(f):
    n=f-624; k=K(f)-K(624); j=f-SH[K(f)][0]
    if k==0: im=plate(0,1.0+.00025*j); 
    elif k==1: im=plate(3,1.55+.0007*j,.62,.30)
    elif k==2: im=plate(4,1.12+.0006*j,.60,.40)
    else: im=plate(2,1.04+.0008*j,.52,.55)
    im=M.ash(lc(im,.7))*(.55+.45*flick(f)); im=M.recede(im,n)
    im=M.after(im,611,n)
    w=1+.5*ss(60,144,n)+2.2*ss(118,140,n); im=M.haircrack(im,f,0,V1,.12+.98*ss(8,120,n),w*.62,light=.55+.45*ss(0,100,n))
    if n>=131: q=(n-131)/12; im=rip(im,M.hitloop(0,f)*1.2,mixf(2,260,q**2.2),411,82,.02,.5,.6,.5,.05)
    e=M.fadein(f,634,646,676,683)
    if e>0: im=tx("but the LORD was not in the wind",font="fell",px=43,X=.5,Y=.885,k=e*.92,**M.TXV)(im,Cx(K(f),f))
    return im
# ───── VOID II：監視
def osd(im,cam,f,extra=""):
    ff=(f*7)%30; s=4+f//30; T=[(cam,.032,.045,"lt"),(f"1887-07-0{1+(f//9)%9}  03:33:{33+s%27:02d}:{ff:02d}",.968,.045,"rt"),("REC",.052,.945,"lb"),(extra,.968,.945,"rb")]; c=Cx(K(f),f)
    for t_,X,Y,an in T:
        if t_: im=tx(t_,font="vt",px=50,X=X,Y=Y,anc=an,mode="set",col=(.86,.93,.86),k=.9)(im,c)
    if (f//15)%2: x_,y_=grid(); d=np.hypot(x_-.038*W,y_-.928*H); im=im+np.clip(9*S-d,0,1)[...,None]*np.array([.1,.1,1.],F)
    return im
def box(im,x0,y0,x1,y1,lab,col=(.35,.95,.40),k=1.,f=0):
    m=np.zeros((H,W),np.uint8); a_,b_,c_,d_=[int(round(v)) for v in (x0*W,y0*H,x1*W,y1*H)]; L=int(min(c_-a_,d_-b_)*.22); th=max(1,int(round(3.2*S)))
    for (px,py),(sx,sy) in (((a_,b_),(1,1)),((c_,b_),(-1,1)),((a_,d_),(1,-1)),((c_,d_),(-1,-1))): cv2.line(m,(px,py),(px+sx*L,py),255,th,cv2.LINE_AA); cv2.line(m,(px,py),(px,py+sy*L),255,th,cv2.LINE_AA)
    cv2.rectangle(m,(a_,b_),(c_,d_),90,max(1,int(1.2*S)),cv2.LINE_AA); q=m[...,None].astype(F)/255*k; im=im*(1-q)+q*np.array(col[::-1],F)
    return tx(lab,font="vt",px=46,X=x0,Y=y0-.012,anc="lb",mode="set",col=col,k=k)(im,Cx(K(f),f))
def cctv(im,f,k=1.): im=fish(im,.30*k); return grade(im,"CCTV",.86,.92,.94,.4,.45,.0)
S2=[("h","birbeck_street_underpass",20,-4,92,6.0,"CAM 04"),("h","metro_vijzelgracht",20,-6,95,.8,"CAM 11"),("h","parking_garage",60,-6,96,5.8,"CAM 07"),("d",),("e",),("h","hospital_room",270,-8,98,1.4,"CAM 02"),("s",),("b",)]
V2=veins(523,.20,1.02,ang=-62,ln=1600,n=1,br=.30,wd=4.6,jit=.26)
def mo2(f):
    """1186から1211は、倒壊の動きだけが部屋を引きずった絵（tools/mosh.py）を使う"""
    p_=C+f"cache/mosh/v2_{f}.png"; i=cv2.imread(p_) if 1186<=f<1212 else None; return None if i is None else fl(cv2.resize(i,(W,H),interpolation=cv2.INTER_LINEAR if RES>.4 else cv2.INTER_AREA))
def breath(f): return .5-.5*math.cos(2*math.pi*(f-1140)/24)
def void2(f):
    n=f-1056; k=K(f)-K(1056); f0,L=SH[K(f)]; j=f-f0; hj=j//5; r=rng(k,hj,55); u=hj*5/L; c=Cx(K(f),f); s_=S2[k]
    kn=max([math.exp(-(f-q)/2.2) for q in KNOCK if f>=q] or [0.])
    B=BOX.setdefault(f,[]); B.clear()
    if s_[0]=="h":
        led("h:"+s_[1],c); im=mo2(f); im=fl(cv2.resize(pcut(s_[1],s_[2],s_[3],s_[4],0.,s_[5]),(W,H))) if im is None else im; im=cctv(im,f); cx={0:.40+.16*u,1:.62-.10*u,2:.34+.30*u,5:.56-.05*u}[k]+r.normal()*.006; hh={0:.16+.30*u,1:.20+.22*u,2:.18+.46*u,5:.42+.12*u}[k]; cy={0:.56+.08*u,1:.60,2:.58+.05*u,5:.56}[k]+r.normal()*.006; ww=hh*.24
        im=osd(im,s_[6],f,f"PERSONS 01"); B.append((cx-ww/2*1.05,cy-hh/2,cx+ww/2*1.05,cy+hh/2,f"PERSON 0.{99-int(r.integers(0,3))}"))
    elif s_[0]=="d": im=fl(place(still(779),.5+.004*kn*r.normal(),.52,z=1.22+.035*kn)); led(779,c); im=bulge(im,.05*breath(f)+.10*kn,.5,.52,.62); im=cctv(im,f,.6); im=osd(im,"CAM 09",f,"MOTION"); B.append((.33,.12,.67,.93,"PERSON 0.99"))
    elif s_[0]=="e": im=para(777,.5,.5,1.1,.04+.0012*j+.02*kn); led(777,c); im=bulge(im,.11*breath(f),.40,.5,.55); im=bulge(im,-.09*breath(f-9),.72,.5,.42); im=cctv(im,f,.8); im=osd(im,"CAM 09",f,"PERSONS 04"); [0]; B.append((.44+.004*r.normal(),.40,.50,.62,"PERSON 0.99")); B.append((.51,.42+.004*r.normal(),.555,.60,"PERSON 0.98")); B.append((.20,.28,.31,.80,"PERSON 0.97")); B.append((.70,.26,.83,.86,"PERSON 0.99"))
    elif s_[0]=="s": im=np.repeat(np.clip(.42+.30*grain(f//2,1)+.12*grain(f,2),0,1)[...,None],3,2); im=grade(im,"CCTV",.9,1.,.8,.4); m_=mo2(f); im=im*mixf(.10,.42,u)+cctv(eye(0,0,z=1.25,mode="ec")(c) if m_ is None else m_,f)*mixf(.95,.62,u); im=osd(im,"CAM --",f,"SIGNAL LOST")
    else: im=plate(5,1.02+.0003*j); led("cg:st5",c); im=cctv(im,f,.55); q=ss(0,30,j); im=osd(im,"CAM 01",f,"PERSONS 01"); e_=mixf(.10,.62,q**1.6); B.append((.5-.62*e_+.004*r.normal(),.56-.86*e_,.5+.62*e_,.56+.80*e_,"PERSON 0.99"))
    im=im*(.6+.4*flick(f)); im=vhs(im,f,.55+1.3*kn+(1.2 if j<3 else 0)); 
    if kn>.2: im=shake(im,f,16*kn)
    im=M.after(im,1043,n,30.,.5); im=im*(1-math.exp(-n/7.)*.55)
    w=.6+.5*ss(70,150,n)+2.*ss(166,184,n); im=M.haircrack(im,f,1,V2,.05+1.0*ss(40,172,n),w*.62,light=.5+.5*ss(60,160,n))
    if n>=178: q=(n-178)/13; im=rip(im,M.hitloop(1,f)*1.2,mixf(2,300,q**2.2),523,118,-.02,-.4,.6,.5,.055)
    e=M.fadein(f,1068,1076,1112,1116)
    if e>0: im=tx("BUT THE LORD WAS NOT IN THE EARTHQUAKE",font="vt",px=58,X=.5,Y=.86,mode="set",col=(.9,.96,.9),track=.05,k=e)(im,c)
    return im
# ───── VOID III
V3=veins(617,.985,.30,ang=196,ln=1300,n=1,br=.22,wd=3.6,jit=.22)
def lights(f): return 1.-.30*(f>=LIGHTS[0])-.34*(f>=LIGHTS[1])-.36*(f>=LIGHTS[2])
def vanish(f,a,b,t,*p):
    """灯りが一度落ちるあいだに像だけが消える。壁には、見ていた形の残像がしばらく暗く残る"""
    if f<t: return plate(a,*p)
    im=plate(b,*p); m=np.clip(np.abs(plate(a,*p)-im).max(-1)*3.2-.12,0,1); return im*(1-.42*math.exp(-(f-t)/7.5)*blur(m,2.5))[...,None]
def void3(f):
    n=f-1488; k=K(f)-K(1488); f0,L=SH[K(f)]; j=f-f0; c=Cx(K(f),f)
    if k==7: return np.zeros((H,W,3),F) if f<1919 else grade(g("big",12,0,z=1.0)(c),"BLOOD",.1,1.5,2.0,1.)
    if k==0: im=plate(30,1.0+.00018*j); led("cg:st30",c)
    elif k==1: im=vanish(f,4,33,1612,1.6+.0006*j,.58,.26); led("cg:st4",c)
    elif k==2: im=vanish(f,3,32,1671,1.25+.0016*j,.66,.29); led("cg:st3",c)
    elif k==3: im=fl(place(cg("trace",0),.503,.505,z=1.06+.0004*j)); led("cg:trace",c)
    elif k==4: im=plate(31,1.02+.0003*j); led("cg:st31",c)
    elif k==5: im=eye(44,0,z=1.35+.001*j,mode="ec")(c)*.9
    else: im=plate(30,1.0+.00018*j); led("cg:st30",c)
    li=lights(f)*(.82+.18*flick(f)); dk=.10 if f in(1609,1611,1670) else 1.                    # 灯りが落ちる3コマ。点いたときには、もう無い
    im=M.ash(lc(im,1.5 if k in(0,6) else 1. if k in(1,2) else .5),con=1.12 if k in(0,3,6) else 1. if k in(1,2) else .82,sat=.22)*(.12+.88*li)*dk; 
    d,_=polar(); im=im*(1-np.clip((d-.30)*(1.5*(1-li)),0,.94))[...,None]; im=M.recede(im,n,1.); im=M.after(im,1483,n,34.,.7)
    g_=ss(6,60,n)*(1-ss(150,300,n)); 
    if g_>0: im=M.haircrack(im,f,2,V3,.02+.62*g_,.42,light=.75*g_)
    if n<42: im=im+math.exp(-n/8.)*np.array([.75,.86,.95],F)*.85
    e=M.fadein(f,1518,1534,1572,1583)
    if e>0: im=tx("but the LORD was not in the fire",font="fell",px=43,X=.5,Y=.885,k=e*.92,**M.TXV)(im,c)
    e=M.fadein(f,1866,1874,1880,1890)
    if e>0: im=tx("and after the fire",font="fell",px=43,X=.5,Y=.885,k=e*.62,**M.TXV)(im,c)
    return im
# ───── 警告
WV=veins(313,.618,.355,ang=24,ln=900,n=3,br=.4,wd=3.2,jit=.35)
@lru(1)
def _card():
    n=cv2.resize(fbm(77,6,6),(W,H)); im=np.empty((H,W,3),F); im[:]=np.array([.066,.072,.074],F); im+=n[...,None]*.007; c=Cx(0,0); T=dict(mode="set",col=(.86,.85,.80))
    im=tx("There shall no man see me, and live.",font="fell",px=84,X=.5,Y=.365,**T)(im,c); im=tx("EXODUS XXXIII. 20",font="fell",px=30,X=.5,Y=.452,track=.22,mode="set",col=(.62,.61,.57))(im,c)
    im=tx("激しい光の点滅が続きます。光に敏感な方は見ないでください。",font="dot",px=38,X=.5,Y=.645,mode="set",col=(.95,.30,.22))(im,c); im=tx("WARNING: THIS FILM CONTAINS INTENSE STROBING LIGHT.",font="vt",px=44,X=.5,Y=.715,mode="set",col=(.80,.79,.75),track=.03)(im,c); return im
def warnframe(f):
    im=_card()*(ss(3,16,f))*(1-.35*(rng(f,3).random()<.06)); m=crackmask(WV,ss(56,95,f)*.9,.7)
    if m.max()>0: im=refr(im,m,8.); im=im+m[...,None]*np.array([.80,.94,1.],F)*(.5+.7*ss(60,95,f)); im=bloom(im,.7,.8,18)
    im=scratches(im,f,.35) if rng(f,2).random()<.5 else im
    return finish(im,f,k1=.05,k2=.045,kc=.01,vig=.55)
VFN=dict(VOID1=void1,VOID2=void2,VOID3=void3)
def _vf(im,f): 
    n=section(f)[2]; g_=n+hold(f-n); im=scratches(im,g_,.35) if rng(g_,2).random()<.45 else im
    return finish(im,g_,k1=.036,k2=.044,kc=.008,vig=.30,con=1.05,sat=.9,crush=44)
BOX={}
def _v2(im,f):
    o_=finish(im,f,k1=.045,k2=.040,kc=.012,vig=.30,con=1.,sat=.9,crush=40)
    for x0,y0,x1,y1,lab in BOX.pop(f,[]): o_=tag(o_,x0,y0,x1,y1,lab)
    return o_
def tag(o_,x0,y0,x1,y1,lab,col=(64,255,92)):
    """検出枠。テープの乱れの外側に、機械の確信だけがくっきり乗る"""
    a_,b_,c_,d_=[int(round(v)) for v in (x0*W,y0*H,x1*W,y1*H)]; L=int(min(c_-a_,d_-b_)*.24); th=max(1,int(round(4.6*S))); o_=o_.copy()
    for (px,py),(sx,sy) in (((a_,b_),(1,1)),((c_,b_),(-1,1)),((a_,d_),(1,-1)),((c_,d_),(-1,-1))): cv2.line(o_,(px,py),(px+sx*L,py),col,th,cv2.LINE_AA); cv2.line(o_,(px,py),(px,py+sy*L),col,th,cv2.LINE_AA)
    cv2.rectangle(o_,(a_,b_),(c_,d_),tuple(int(v*.7) for v in col),max(1,int(1.4*S)),cv2.LINE_AA); g_=glyph(lab,"vt",46); ys,xs=np.where(g_>40); g_=g_[ys.min():ys.max()+1,xs.min():xs.max()+1]; h_,w_=g_.shape; pd=int(8*S); X0=max(0,a_-th//2); Y1=max(h_+2*pd,b_-th//2); Y0=Y1-h_-2*pd; X1=min(W,X0+w_+2*pd); o_[Y0:Y1,X0:X1]=col
    xe=min(W,X0+pd+w_); q=g_[:,:xe-X0-pd].astype(F)[...,None]/255; r_=o_[Y0+pd:Y0+pd+h_,X0+pd:xe]; o_[Y0+pd:Y0+pd+h_,X0+pd:xe]=(r_*(1-q)+q*np.array([6,20,8],F)).astype(np.uint8); return o_
def _v3(im,f):
    if f>=1918: return finish(bloom(im,.5,1.6,30),f,k1=.03) if f==1919 else np.zeros((H,W,3),np.uint8)
    li=lights(f); g_=1488+hold(f-1488); im=scratches(im,g_,.3) if rng(g_,2).random()<.35 else im
    return finish(im,g_,k1=.038*(.5+.5*li),k2=.046*(.5+.5*li),kc=.008,vig=.35,con=1.,sat=.85,crush=36)
VFIN=dict(VOID1=_vf,VOID2=_v2,VOID3=_v3)
