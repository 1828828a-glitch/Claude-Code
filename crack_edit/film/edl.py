"""編集表。小節ごとに、どの素材を、どの見た目で、何と重ね、どう壊すか"""
from base import *
s=Shot; E={}
def seq(ns,lks,mk=a,**k): return [s(mk(n,**k),lks[i%len(lks)]) for i,n in enumerate(ns)]
def city(i0,st_=1.,behind=None,lk="raw",z=1.03):
    """夜の都市のCG。ひびの隙間は透明なので、奥に別の現実を流す"""
    def q(c):
        led("cg:city",c); i=place(cgi("city",int(i0+c.i*st_),True),z=z*(1+.006)**c.i,bd="0"); al=fl(i[...,3]); B_=LOOK[lk](behind(c),c); return B_*(1-al)[...,None]+fl(i[...,:3])*np.array([.9,1.,1.15],F)+blur(B_*(1-al)[...,None],34)*.9
    return q
# ───────── 序：主が通り過ぎる前
E[2]=[s(t(8,z=1.02,vz=.0016),"dk"),
 s(g("hand",0,.3,z=1.32,vz=.004,fy=.47),"dkr"),
 s(eye(0,.0,z=1.06,mode="ec"),"dk"),
 s(a(201,fx=.5,fy=.09,z=1.75,vz=.006,big=True),"xk"),
 s(g("big",0,1.5,z=1.08),"dkr"),
 s(g("arm",0,1.,z=1.06,jit=.25),"dkr"),
 s(g("skin",0,1.,z=1.1),"dkr"),
 s(t(15,z=1.04,vz=.004),"dk"),
 s(o(486,R=lambda c:.20+.012*c.i,spin=0),"dkr"),
 s(v("SoFIE_GEL",5.,1.,z=1.12,vz=.02,fy=.48),"v5"),
 s(eye(3,1.,R=lambda c:.16+.02*c.i),"dkr"),
 s(o(437,R=lambda c:.24+.02*c.i,spin=0),"b5"),
 s(g("hand",4,.5,z=2.1,fx=.43,fy=.33),"b5"),
 s(g("big",19,.4,z=1.7),"bc"),
 s(black,"id",nohole=True)]
# ───────── HIT1：風
E[5]=[s(v("teapot_1174",2.7,1.6,z=1.35,vz=.02),"rd",[("key",g("hand",2,1.,z=1.10,vz=.016,fy=.50),"cg")],[ffl(1.5,1.),fr(.009),fstr(.22,th=.86)]),
 s(g("big",21,1.,z=1.14,vz=.035),"bc",[("screen",v("hands3_295",.3,2.),"hot",.45)],[fr(.014),fz(.05)]),
 s(eye(2,2.,z=1.03),"ey",fx=[fr(.005)]),
 s(v("moon_1098",.7,1.6,z=1.28),"b5",fx=fr(.01)),
 s(vo("teapot_1791",0.,(.505,.5,.167)),"neg",[("screen",g("hand",14),"cg",.5)]),
 s(v("Artemis_I_L",60.,1.,z=1.7,fx=.49,fy=.55),"hot"),
 s(o(563),"raw",[("key",g("hand",9,1.,z=1.35),"cg")]),
 s(v("ivy_2571",.4,1.,z=1.25),"xr",fx=fsk(12)),
 s(g("arm",2,1.5,z=1.12,jit=.6),"cg",[("screen",v("MSFC_NG",121.,1.,z=1.2),"hot",.8)]),
 s(v("moon_1104",.6,1.6,z=1.2),"hot",fx=fr(.012)),
 s(g("big",32,1.,z=1.35),"bc",[("diff",o(281),"raw",.35)],fz(.05))]
RB=lambda bd="e",**k:k
E[6]=[s(eye(6,1.5,R=None),"ey"),s(o(486),"bl",("diff",o(563),"raw",.25)),s(o(563),"raw"),s(o(281),"b5"),
 s(vo("teapot_249",.3,(.55,1.03,.36),bd="r",R=lambda c:.62+.06*c.i),"hot"),s(o(19),"neg"),s(o(481),"raw",("screen",o(861),"raw",.5)),s(o(219),"a5"),
 s(o(408,R=lambda c:.46+.04*c.i,bd="0"),"neg",("screen",o(561),"raw",.7)),s(vo("house_471",.3,(.56,.41,.145)),"bl"),s(o(831,R=lambda c:.40+.03*c.i,bd="r",spin=0),"neg"),s(o(564),"raw"),
 s(o(265,bd="r",spin=.0,R=lambda c:.26+.02*c.i),"b5"),s(o(801,R=lambda c:.36+.03*c.i),"a5",("screen",o(839),"raw",.5)),s(o(861),"raw"),s(eye(22,1.5,R=None),"eh")]
BR=dict(font="gp",mode="set",col=(1.,.98,.95),gl=.5)
E[7]=[s(v("teapot_1431",1.7,1.,z=1.3),"b5",[("key",g("arm",0,1.,z=1.10,jit=.7),"cg")],fr(.006)),
 s(a(668,z=1.5,vz=.06),"hc",[("screen",a(117,fx=.27,fy=.5,z=2.0,vz=.03),"ln",.9)]),
 s(v("ivy_2532",.5,1.4,z=1.3),"neg",fx=fsk(16)),
 s(g("skin",0,1.6,z=1.06,vz=.03),"cg",fx=[fr(.01)]),
 s(a(208,fx=.55,fy=.55,z=1.25,vz=.05),"bl",("screen",a(97,fy=.27,z=1.5),"lw",.5)),
 s(v("AFRC_2026_14324",208.,1.,z=1.75,fx=.56,fy=.52),"xr"),
 s(a(670,z=1.4,vz=.05),"vi",[("mat",cut(81,X=.5,Y=.60,hh=1.25,jit=1.5,fy=.45),"hc")],fr(.01)),
 s(a(97,fy=.27,z=1.35,vz=.05),"ln",("screen",a(671,z=1.4,vz=.05),"hc",.8)),
 s(v("MSFC_NG",130.,1.,z=1.3),"hot",fx=fps(.2,.8,900)),
 s(a(102,fx=.68,fy=.62,z=1.7,vz=.02),"neg",[("screen",a(673,z=1.3,vz=.04),"raw",.8)],[tx("BRAKE",fit=.90,sy=1.35,**BR)]),
 s(a(114,fx=.30,fy=.55,z=1.6,vz=.03),"bl",("screen",a(672,z=1.3),"hc",.9),[tx("IN",font="felli",px=620,mode="diff")]),
 s(a(111,fx=.42,fy=.4,z=1.8,vz=.03),"lw",[("screen",v("moon_1098",2.2,1.5,z=1.3),"b5",.8)],[tx("PIECES",fit=.95,sy=1.5,mode="diff")]),
 s(a(123,fx=.5,fy=.45,z=1.5,vz=.03),"nvi",("screen",a(214,z=1.4),"hc",.9),[tx("THE",font="felli",px=560,mode="diff")]),
 s(a(120,fx=.7,fy=.4,z=1.6,vz=.03),"neg",("screen",v("hands3_295",2.,2.),"hot",.8),[tx("ROCKS",fit=.97,sy=1.45,mode="knock",b=g("big",28,1.,z=1.2),lk="hc")]),
 s(a(675,z=1.4,vz=.05),"hc",("screen",a(134,fy=.3,z=1.6),"ln",.9),[tx("ROCKS",fit=.97,sy=1.45,mode="set",col=(1.,.98,.95),gl=.6),frp(v("teapot_1174",3.2,1.,z=1.3),"hot",8,64,seed=7,ang=66,taper=.5,glow=.5),frp(v("teapot_1174",3.2,1.,z=1.3),"hot",4,40,seed=9,ang=112,off=.03,glow=.4)])]
AX=dict(vy=-.012,vz=.012)
RA=lambda k:v("teapot_1174",2.4,1.,z=1.25,vz=0.,off=2*k,n=16)
E[8]=[s(a(389,fx=.50,fy=.52,z=1.12,**AX),"b5"),s(a(440,fx=.505,fy=.40,z=1.2,**AX),"b5"),
 s(v("KSC_ART_II",59.,1.5,z=1.7,fx=.465,fy=.36),"b5"),s(a(399,fx=.60,fy=.45,z=1.2,**AX),"raw",[("mat",cut(816,X=.5,Y=.52,hh=1.35,vz=.03),"hc")]),
 s(v("Artemis_I_L",61.,1.5,z=1.8,fx=.49,fy=.55),"bl"),s(a(65,fx=.50,fy=.40,z=1.25,**AX),"neg"),
 s(a(476,fx=.50,fy=.33,z=1.05,**AX),"a5",("screen",a(391,fx=.5,fy=.5),"lw",.6)),s(a(609,fx=.52,fy=.42,z=1.2,**AX),"xr"),
 s(RA(0),"bl",[("mat",cut(439,X=.5,Y=.56,hh=1.15,vz=0),"hc")]),s(RA(1),"bl",[("mat",cut(46,X=.5,Y=.60,hh=1.75,vz=0,fx=.5,fy=.45),"neg")]),s(RA(2),"neg",[("mat",cut(513,X=.5,Y=.56,hh=1.15,vz=0),"hc")]),
 s(RA(3),"bl",[("mat",cut(514,X=.5,Y=.56,hh=1.15,vz=0),"red")]),s(RA(4),"hot",[("mat",cut(520,X=.5,Y=.56,hh=1.15,vz=0),"bl")]),s(a(304,fx=.5,fy=.40,z=1.0),"hx",("screen",RA(5),"rd",.35)),
 s(p(541,.0,.05,fx=.5,fy=.45,z=1.05),"raw"),s(g("nave",0,1.),"hc"),s(g("oph",30,1.,z=1.15),"hc"),s(a(498,fx=.5,fy=.42,z=1.15),"lw",("screen",g("nave",6),"hc",.6))]
HD=dict(vz=.03,bd="e")
E[9]=[s(g("crack",9,1.,z=1.30,vz=.02,fx=.54,fy=.60),"m1",fx=[ffl(.9,.8),fr(.01)]),s(g("crack",18,1.4,z=1.2,vz=.03),"m1",fx=[fstr(.3),fr(.012)]),
 s(a(61,fx=.52,fy=.47,z=.80,**HD),"n",fx=fcr(11,6,12.,.35,1.,.5,.42)),s(a(488,fx=.5,fy=.50,z=.86,**HD),"neg",fx=fr(.01)),
 s(a(73,fx=.5,fy=.42,z=.92,**HD),"n",fx=frp(v("MSFC_NG",122.,1.),"hot",16,140,seed=3,ang=84)),s(a(806,fx=.47,fy=.40,z=1.35,**HD),"b5",("screen",vo("teapot_1739",3.,(.46,.51,.2)),"bl",.6)),
 s(a(523,fx=.5,fy=.46,z=.95,**HD),"nac"),s(a(82,fx=.5,fy=.44,z=.88,**HD),"n",fx=[frp(a(865,z=1.6),"ac",20,170,seed=5,ang=70,taper=-.4),fr(.008)]),
 s(a(296,fx=.5,fy=.55,z=1.0,**HD),"xr"),s(a(63,fx=.5,fy=.42,z=.84,**HD),"red",fx=fml(.15,.9)),
 s(g("melt",4,2.,z=1.32,fy=.62),"m1"),s(a(116,fx=.5,fy=.45,z=1.0,**HD),"n"),s(g("melt",9,2.,z=1.3,fy=.60),"nvi"),s(a(99,fx=.5,fy=.30,z=1.25,**HD),"neg"),s(g("melt",13,2.,z=1.3,fy=.56),"m1"),s(o(355,R=.36),"neg")]
def tri_a(j): return [s(eye(8+j*3.,1.,R=lambda c:.20+.004*c.q),["ey","eh","ey","nvi"][j]),s(vo("teapot_1791",.0,(.505,.5,.167),off=6*j+2,n=26,bd="r",R=lambda c:.20+.004*c.q),["bl","ac","neg","hot"][j]),s(v("MSFC_NG",140.,1.,z=1.2+.05*j,off=6*j+4,n=28),["hot","bl","xr","hot"][j])]
def tri_b(j): return [s(g("big",22+j*6,1.,z=1.15+.12*j),"bc",fx=fr(.01)),s(v("GSFC_20160426",18.,2.,z=1.25,fy=.45,off=6*j+2,n=28),["ac","neg","red","hot"][j]),s(v("art002",24.,1.4,z=1.3+.1*j,fx=.45,off=6*j+4,n=30),["h5","xr","hot","bl"][j])]
E[10]=sum([tri_a(j) for j in range(4)]+[tri_b(j) for j in range(4)],[])
E[11]=[s(g("nave",0,1.),"hc"),s(g("nave",3,1.),"nac"),s(g("nave",6,1.),"hc"),s(g("nave",9,1.),"nvi"),
 s(o(481,R=.62),"raw"),s(a(506,fx=.5,fy=.25,z=1.3),"b5"),s(p(541,.1,.06,fx=.5,fy=.3),"neg"),s(a(504,fx=.72,fy=.45,z=1.7),"raw"),s(o(824,R=.55),"neg"),s(a(438,fx=.5,fy=.45,z=1.2),"lw",("screen",g("nave",12),"hc",.7)),
 s(v("MSFC_NG",150.,1.,z=1.35),"hot"),s(g("crack",13,1.,z=1.3,fx=.54,fy=.60),"m1"),s(v("moon_1104",2.4,1.6,z=1.3),"b5"),s(g("hand",18,1.,z=1.25,fy=.45),"b5",fx=fr(.012)),
 *[s(a(n,fx=x_,fy=y_,z=z_),l) for n,x_,y_,z_,l in ((433,.5,.35,1.3,"lw"),(442,.45,.35,1.35,"neg"),(492,.5,.3,1.3,"ln"),(494,.55,.35,1.35,"xr"),(498,.5,.4,1.5,"lw"),(501,.4,.55,1.6,"nac"),(536,.5,.35,1.4,"neg"),(623,.5,.3,1.4,"bl"),(370,.45,.3,1.7,"lw"),(823,.5,.35,1.4,"b5"),(500,.5,.35,1.4,"ln"),(802,.5,.25,1.6,"xr"))]]
RG=lambda c:.30*(3.0**(c.q/36))
E[12]=[s(o(n,R=RG),l) for n,l in ((558,"raw"),(486,"bl"),(861,"raw"),(282,"b5"),(839,"raw"),(549,"hc"))]+[s(eye(26,1.,R=RG),"h5")]+[s(o(n,R=RG),l) for n,l in ((565,"raw"),(462,"neg"),(19,"h5"),(841,"hot"))]+[s(eye(30,1.,R=RG),"hot")]+[s(o(n,R=RG),l) for n,l in ((563,"hot"),(483,"neg"),(553,"h5"),(516,"hot"),(564,"raw"),(281,"hot"),(355,"nh"),(850,"hot"),(318,"h5"),(561,"hot"),(824,"nh"),(856,"hot"))]+[s(eye(34,1.1,z=1.0),"hot",("add",o(563,R=lambda c:.5+.06*c.i),"hot",.5),[fz(.10),lambda q,c:q*(1+.10*c.i)+.035*c.i])]
# ───────── HIT2：地震
QK=dict(z=1.12,vz=.02)
E[16]=[s(city(5,1.4,v("teapot_1174",2.8,1.2,z=1.35),"bl"),"id",fx=[ffl(1.0,.9),fr(.006)]),s(v("quake_88",.6,2.,**QK),"si",fx=fcr(4,5,14.,.4,1.,.4,.6)),s(a(415,z=1.2),"xa",fx=fsk(22)),
 s(v("MSFC_Demolition",20.,1.3,z=1.2),"a5",fx=[frp(p(541,.1,.03),"raw",10,190,seed=12,ang=78)]),s(x("cracked_concrete_D",z=1.3),"ln",("screen",v("hands2_311",.5,1.),"hot",.7)),s(v("quake_181",.6,2.,**QK),"neg"),
 s(city(15,1.4,g("nave",0,1.),"hc"),"id",fx=fr(.006)),s(v("MSFC_BLDG_4200",112.,1.4,z=1.2),"v5",fx=[frp(a(570,z=1.2,vz=.03),"raw",14,210,seed=15,ang=100,off=.05,taper=-.4)]),
 s(a(891,z=1.3,vz=.05),"a5"),s(a(426,z=1.25,vz=.05),"nac"),s(a(884,z=1.35,vz=.05),"bl"),s(a(636,z=1.25,vz=.05),"vi",("screen",a(903,z=1.2),"raw",.5))]
E[17]=[s(a(31,z=1.15),"raw",fx=fcr(21,5,12.,.3,1.)),s(a(47,fy=.42,z=1.3),"hc",("diff",a(886,z=1.3),"raw",.4)),s(v("moon_804",.5,1.,z=1.2,fx=.4,fy=.55),"red",[("mat",cut(619,X=.5,Y=.62,hh=2.3,fy=.30),"neg")]),s(v("AFRC_2026_14324",209.,1.,z=1.9,fx=.56,fy=.52),"raw",fx=[frp(v("MSFC_NG",128.,1.),"hot",8,130,seed=31,ang=95),fmx(LOOK["dk4"],.75)]),
 s(a(611,fx=.45,z=1.2),"xr"),s(a(44,z=1.2,fy=.45),"dk4",fx=frp(v("ivy_2455",.6,1.),"hot",10,150,seed=32,ang=60)),s(v("KSC_20190913",22.,1.5,z=1.3),"nac"),s(a(40,fx=.5,fy=.35,z=1.25),"nvi"),
 *[s(a(n,fx=x_,fy=y_,z=z_,vz=.04),l,o_) for n,x_,y_,z_,l,o_ in ((36,.5,.45,1.5,"hc",()),(51,.5,.45,1.4,"hc",()),(613,.5,.4,1.3,"nac",()),(37,.55,.55,1.8,"hc",()),(614,.5,.5,1.2,"raw",()),(38,.5,.35,1.5,"hc",()),(615,.5,.4,1.4,"vi",()),(50,.5,.4,1.3,"hc",()),(39,.5,.5,1.3,"hc",()),(45,.6,.4,1.6,"nvi",()),(48,.5,.5,1.3,"hc",()),(49,.5,.5,1.4,"hc",()))]]
E[18]=[s(v("MSFC_2020",30.,3.,z=1.15),"a5",fx=[fcr(41,6,14.,.1,1.,.5,.5),fr(.008)]),s(a(269,z=1.3),"xa"),
 s(p(343,.0,.05,fx=.45,fy=.55,z=1.1),"nac",fx=[frp(g("nave",8,1.),"hc",0,230,seed=44,ang=86,ease=1.4)]),s(v("ivy_2455",2.95,1.,z=1.3),"red"),
 s(p(339,.0,.07,fx=.5,fy=.5),"nh"),s(p(277,.0,.07,fx=.6,fy=.5),"neg"),s(p(340,.0,.07,fx=.55,fy=.45),"nac"),s(p(311,.0,.07,fx=.5,fy=.6),"nvi"),
 *[s(a(n,z=1.35,vz=.06,rot=r_),l) for n,r_,l in ((865,0,"vi"),(904,-8,"ac"),(867,0,"b5"),(910,6,"v5"),(866,0,"bl"),(886,-20,"nac"))]]
TOP={19*48+3*j:(w,3,tx(w,font="gp",fit={"LO,":.40,"THY":.46}.get(w,.9),sy=1.25,mode="diff")) for j,w in enumerate(("LO,","THIS","HATH","TOUCHED","THY","LIPS"))}
E[19]=[s(g("oph",0,1.,z=1.04,vz=.012),"hc",fx=[ffl(1.2,1.),fr(.006)]),
 *[s(b,l) for b,l in ((a(658,z=1.3),"h5"),(o(549,R=.4),"hc"),(a(181,z=1.6),"neg"),(a(370,fx=.45,fy=.3,z=1.7),"neg"),(a(185,z=1.4),"ac"),(o(486,R=.45),"hot"))],
 s(g("oph",18,1.,z=1.15,vz=.02),"hc",fx=[lambda q,c:shatter(q,LOOK["b5"](a(910,z=1.7,vz=.03)(c),c),c.i/30*1.1,61,.5,.5,17,spread=620,glint=3.)]),
 *[s(b,l) for b,l in ((a(812,fy=.3,z=1.4),"ac"),(a(888,z=1.4),"raw"),(a(821,fy=.4,z=1.3),"neg"),(a(538,z=1.2),"red"),(a(273,z=1.3),"hc"),(o(281,R=.5),"nvi"))]]
UP=lambda k,z=1.14:t(k,z=z,vz=.012,fx=.562,fy=.195)
E[20]=[s(UP(k),l) for k,l in zip((10,11,12,13,14,16,17,18),("b5","raw","a5","v5","raw","nac","red","v5"))]+[s(UP(k),l) for k,l in zip((19,20,21,22,23,24,25,26),("hot","a5","nvi","raw","vi","bl","ac","b5"))]+[s(a(46,fx=.5,fy=.42,z=1.35),"nac"),s(t(6,z=1.15,fx=.594,fy=.135,vz=.01),"red"),s(t(15,z=1.02),"raw"),s(a(304,fx=.5,fy=.4,z=1.1),"nvi")]
E[21]=[s(b,l) for b,l in ((a(427,z=1.2,vz=.05),"nac"),(a(871,z=1.3,vz=.05),"v5"),(eye(20,1.,R=.42),"a5"),(a(637,z=1.2,vz=.05),"vi"),(a(883,z=1.4,vz=.05),"nac"),(eye(24,1.,R=.48),"v5"),(a(634,z=1.2,vz=.05),"nac"),(a(893,z=1.5,vz=.05),"a5"),(eye(28,1.,R=.54),"ac"),(a(638,z=1.1,vz=.05),"nvi"),(a(905,z=1.4,vz=.05),"hc"),(eye(32,1.,R=.6),"nac"))]+[s(b,l) for b,l in ((a(327,fy=.4,z=1.3),"nac"),(a(414,z=1.2),"xa"),(a(357,fy=.25,z=1.4),"hc"),(a(354,z=1.2),"nvi"),(a(499,z=1.2),"neg"),(a(94,z=1.2),"lg"),(a(101,fy=.2,z=1.8),"nac"),(a(302,fy=.4,z=1.4),"vi"),(a(56,z=1.2),"si"),(a(545,z=1.2),"red"),(a(346,z=1.2),"nac"),(a(361,z=1.4),"lw"))]+[s(city(26,.55,o(861,R=.7),"raw"),"id",fx=[lambda q,c:tear(q,c.f,.35*c.i),lambda q,c:grade(q,"SICK",.08*c.i,1.-.04*c.i,1.-.05*c.i,1.-.07*c.i)])]
# ───────── HIT3：火
E[26]=[s(v("teapot_1071",.6,1.5,z=1.3),"hot",[("key",g("melt",6,1.,z=1.3,fy=.60),"m1")],[ffl(1.6,1.),fr(.01)]),s(v("house_331",2.7,1.,z=1.25),"bl"),s(v("hands2_311",.5,1.5,z=1.2),"hot"),
 s(g("cmelt",3,1.5,z=1.15),"cg",("screen",v("hands3_295",1.,2.),"hot",.6)),s(v("ivy_2494",.5,1.3,z=1.2),"bl"),s(o(841),"raw",("key",g("hand",10,1.,z=1.3),"cg")),s(v("Subscale",40.,1.,z=1.3),"hot"),
 *sum([[s(g("cmelt",3+j*3,1.5,z=1.15+.06*j),"cg"),s(v("GSFC_20160426",30.,3.,z=1.3+.15*j,fx=.6,fy=.5,off=6*j+2,n=26),["raw","neg","hot","raw"][j]),s(g("melt",(3,7,10,13)[j],1.5,z=1.32,fy=.61),["m1","m2","neg","m1"][j])] for j in range(4)],[])]
HL=lambda f_,**k:holy("HOLY")
def hs(j):
    A_=[v("Subscale",41.,1.,z=1.25),v("teapot_1328",.5,1.,z=1.1,vz=.03),v("SoFIE_GEL",5.,1.5,z=1.15,vz=.04),v("Subscale",42.,1.,z=1.4),v("ivy_2455",.8,1.5,z=1.1,vz=.04),v("KSC_ART_II",61.,1.,z=1.7,fx=.45,fy=.4,vz=.04),v("teapot_1328",1.4,1.,z=1.3),v("moon_1294",.6,1.,z=1.1,vz=.04)][j]; lk=["hot","bl","hx","neg","hot","hot","hot","nh"][j]
    P_=[(314,.35,.45,1.5,"b5"),(315,.45,.4,1.4,"b5"),(279,.3,.5,1.5,"raw"),(535,.5,.5,1.2,"red"),(468,.5,.35,1.3,"b5"),(543,.5,.5,1.4,"red"),(505,.5,.45,1.4,"a5"),(501,.45,.5,1.5,"ln")][j]
    return [s(A_,lk,fx=[HL("gp")] if j in(0,3) else [HL("gp")] if j==6 else []),s([g("cmelt",3+j,1.5,z=1.1+.05*j),g("crack",8+2*j,1.,z=1.3,fx=.54,fy=.60)][j%2],"m1"),s(a(P_[0],fx=P_[1],fy=P_[2],z=P_[3],vz=.05),P_[4])]
E[27]=sum([hs(j) for j in range(8)],[])
E[28]=[s(trip(a(439,fy=.4,z=1.0),eye(30,1.,R=.34),v("KSC_ART_II",61.,1.,z=1.9,fx=.465,fy=.3)),"b5"),s(trip(a(65,fy=.4),g("crack",24,1.,z=1.2),a(816,fy=.45)),"hc"),s(trip(g("melt",6,1.,z=1.3,fy=.6),o(486,R=.33),g("cmelt",7,1.)),"b5"),s(trip(v("MSFC_NG",125.,1.),g("oph",40,1.,z=1.2),v("teapot_1174",3.5,1.,z=1.3)),"hot"),
 *[s(poly(ns,nx,ny),l) for ns,nx,ny,l in (([281,563,486,861,355,481,19,564],4,2,"b5"),([865,904,867,910,886,866,891,884,903,888,871,874],4,3,"raw"),([433,442,492,494,498,501,536,370,802,500,438,800],6,3,"hx"),([563,558,561,838,841,549,839,850,565,553,861,564,281,282],7,4,"hot"),([439,513,514,520,81,78,79,80],8,3,"red"),([281,282,355,356,486,483,462,437,516,481,824,831,318,801],8,6,"hx"))],
 *[s(a(n,fx=x_,fy=y_,z=z_),l) for n,x_,y_,z_,l in ((329,.5,.5,1.2,"bx"),(330,.5,.35,1.4,"hx"),(323,.5,.4,1.4,"bx"),(325,.5,.5,1.4,"red"),(353,.5,.5,1.2,"bx"),(369,.5,.3,1.5,"bx"),(328,.5,.5,1.2,"hx"),(366,.5,.4,1.4,"hx"),(807,.5,.4,1.3,"bx"),(528,.5,.35,1.4,"hx"),(544,.5,.35,1.3,"hx"),(525,.5,.4,1.3,"bx"))],
 s(g("oph",6,1.,z=1.3),"hot",fx=fbn(.0,.35,seed=3)),s(v("house_293",1.,1.5,z=1.2),"hot",fx=fbn(.1,.5,seed=4)),s(p(544,.0,.05,fy=.35),"h5",fx=fbn(.2,.7,seed=5)),s(g("crack",30,1.,z=1.3),"hot",fx=fbn(.1,.6,seed=6))]
F1=[(563,"o"),(748,"a"),(486,"o"),(397,"a"),(281,"o"),(692,"a"),(481,"o"),(433,"a"),(861,"o"),(609,"a"),(355,"o"),(693,"a"),(558,"o"),(498,"a"),(19,"o"),(380,"a"),(549,"o"),(488,"a"),(565,"o"),(376,"a"),(437,"o"),(304,"a"),(841,"o"),(396,"a")]
E[29]=[s(o(n,R=lambda c:.24*(2.6**(c.q/24))) if k_=="o" else a(n,z=1.3,fy=.42),["hx","hot","h5","bx","rx","bl"][i%6] if i<14 else ["wl","hot","wl","rx"][i%4]) for i,(n,k_) in enumerate(F1)]+[s(b,l,fx=[HL("gp")] if j in(3,9) else ()) for j,(b,l) in enumerate(((g("oph",44,1.,z=1.2),"hot"),(g("hand",8,1.,z=1.5),"hot"),(eye(38,1.,R=.6),"hot"),(v("teapot_763",.8,1.),"hot"),(g("big",25,1.,z=1.4),"hot"),(g("arm",6,1.,z=1.2,jit=.8),"hot"),(eye(41,1.,R=.7),"nh"),(v("art002",30.,1.5,z=1.4),"hot"),(g("crack",34,1.,z=1.3),"hot"),(v("ivy_3299",1.,1.),"hot"),(g("cmelt",9,1.,z=1.3),"hot"),(eye(44,1.,R=.8),"hot")))]
F2=[574,658,440,747,874,447,185,374,532,556,509,890,46,857,519,182,467,854,520,843,512,907,452,570]
E[30]=[s(a(n,z=1.2+.012*i,fy=.45),"rx" if i in(2,7,12) else "wl",fx=[lambda q,c,i=i:1-(1-np.minimum(q,1.))*(1.12-.030*i)]+([holy("HOLY")] if i in(8,9,16) else [])) for i,n in enumerate(F2)]+[s(g("hand",7,.55,z=1.3,vz=.012,fy=.45),"hot",("add",g("oph",50,.4,z=1.5),"hot",.4),[lambda q,c:np.minimum(q*1.2,1.)*(1-.030*c.i)+.045*c.i+.35]),s(black,"id",nohole=True)]
for b in E:
    n=len(CUTS[b]); assert len(E[b])==n,(b,len(E[b]),n)
FIRST={}
k=0
for b in sorted(CUTS): FIRST[b]=k; k+=len(CUTS[b])
def shot(k):
    b=max(q for q in FIRST if FIRST[q]<=k); return E[b][k-FIRST[b]] if b in E else None
