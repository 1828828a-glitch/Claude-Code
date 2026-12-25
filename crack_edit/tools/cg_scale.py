# CG-B1 天秤。左の皿に結晶ひとつ、右の皿に白い粉の山。 -- WxH spp frames out threads preset load step mid
#   preset: K=黒地の合成用 W=部屋の全景 L=左の皿 R=右の皿 P=針の接写   load: 11=両方 00=空 10=左だけ 01=右だけ
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"
import sys; sys.path.insert(0,ROOT+"tools")
from blc import *
import numpy as np, bmesh
W,H,SPP,FR,OUT,TH,x=args(); pre,load,step,mid=x[0],x[1],float(x[2]),float(x[3])
s=reset(W,H,SPP,TH); room=pre in "WLRPD"
if room: env("bank_vault",1.4,2*math.pi*(-.25-150/360),1.4); view('AgX - Base Contrast'); s.render.film_transparent=False
else: env("burnt_warehouse",.55,.6); view(exp=.25); s.render.film_transparent=True
cy=s.cycles; cy.max_bounces=8; cy.transmission_bounces=8; cy.glossy_bounces=5; cy.caustics_reflective=False; cy.sample_clamp_indirect=10; cy.adaptive_threshold=.04
def brass(base=(.80,.55,.21),r=.24,k=1.):
    m=bpy.data.materials.new("brass"); m.use_nodes=True; t=m.node_tree; b=t.nodes["Principled BSDF"]; b.inputs["Metallic"].default_value=1.; N=t.nodes.new; L=t.links.new
    tc=N("ShaderNodeTexCoord"); n=N("ShaderNodeTexNoise"); n.inputs["Scale"].default_value=9; n.inputs["Detail"].default_value=10; n.inputs["Roughness"].default_value=.68; L(tc.outputs["Object"],n.inputs["Vector"])
    cr=N("ShaderNodeValToRGB"); e=cr.color_ramp.elements; e[0].position=.36; e[0].color=(base[0]*.16,base[1]*.13,base[2]*.12,1); e[1].position=.58; e[1].color=(*base,1); L(n.outputs[0],cr.inputs[0]); L(cr.outputs[0],b.inputs["Base Color"])
    rr=N("ShaderNodeMapRange"); rr.inputs["From Min"].default_value=.35; rr.inputs["From Max"].default_value=.65; rr.inputs["To Min"].default_value=.62; rr.inputs["To Max"].default_value=r; L(n.outputs[0],rr.inputs[0]); L(rr.outputs[0],b.inputs["Roughness"])
    n2=N("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value=120; n2.inputs["Detail"].default_value=5; L(tc.outputs["Object"],n2.inputs["Vector"]); bp=N("ShaderNodeBump"); bp.inputs["Strength"].default_value=.12*k; bp.inputs["Distance"].default_value=.002; L(n2.outputs[0],bp.inputs["Height"]); L(bp.outputs[0],b.inputs["Normal"]); return m
BR=brass(); BD=brass((.50,.34,.15),.34); MB=stone_mat(base=(.62,.60,.56),scale=60,lo=.40,hi=.56,bump=.12,rough=.3); IR=mat("iron",Base_Color=(.035,.034,.034),Metallic=.9,Roughness=.42)
def lathe(prof,m,n=64,name="l"):
    P=np.array(prof,float); a=np.linspace(0,2*np.pi,n,endpoint=False); V=np.concatenate([np.stack([np.cos(t)*P[:,0],np.sin(t)*P[:,0],P[:,1]],1) for t in a]); k=len(P); F=[[i*k+j,((i+1)%n)*k+j,((i+1)%n)*k+j+1,i*k+j+1] for i in range(n) for j in range(k-1)]; return mesh(name,V,F,m,True)
def bar(p,q,w,d,m,name="b"):
    p,q=np.array(p,float),np.array(q,float); u=q-p; L=np.linalg.norm(u); u/=L; v=np.array([0,1.,0]); n=np.cross(u,v); V=[]
    for t in (p,q):
        for a,b in ((-1,-1),(1,-1),(1,1),(-1,1)): V.append(t+n*w/2*a+v*d/2*b)
    o=mesh(name,np.array(V),[[0,1,2,3],[7,6,5,4],[0,4,5,1],[1,5,6,2],[2,6,7,3],[3,7,4,0]],m); b=o.modifiers.new("b",'BEVEL'); b.width=min(w,d)*.22; b.segments=2; return o
Z0=-1.; PV=.60                                                                                     # 床と支点の高さ
mesh("base",np.array([[a,b,c] for c in (Z0,Z0+.075) for a,b in ((-.30,-.21),(.30,-.21),(.30,.21),(-.30,.21))]),[[3,2,1,0],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]],MB).modifiers.new("b",'BEVEL').width=.008
lathe([(0,Z0+.075),(.15,Z0+.075),(.15,Z0+.10),(.125,Z0+.115),(.12,Z0+.15),(.085,Z0+.17),(.075,Z0+.20),(.052,Z0+.23),(.044,Z0+.30),(.056,Z0+.33),(.044,Z0+.36),(.036,Z0+.60),(.034,Z0+1.12),(.046,Z0+1.15),(.034,Z0+1.18),(.03,Z0+1.40),(.05,Z0+1.43),(.05,Z0+1.46),(.028,Z0+1.49),(.024,PV-.02),(0,PV-.02)],BR)
beam=bpy.data.objects.new("beam",None); bpy.context.collection.objects.link(beam); beam.location=(0,0,PV); A=.66
BM=[bar((-A,0,0),(A,0,0),.016,.020,BR),bar((-A+.02,0,.004),(0,0,.085),.013,.016,BR),bar((A-.02,0,.004),(0,0,.085),.013,.016,BR)]+[bar((sg*k,0,0),(sg*k,0,.085*(1-k/A)),.008,.012,BR) for sg in (-1,1) for k in (.10,.20,.30,.40,.50)]+[bar((sg*k,0,0),(sg*(k+.10),0,.085*(1-(k+.10)/A)),.006,.010,BR) for sg in (-1,1) for k in (.0,.10,.20,.30,.40)]
nd=bar((0,-.045,0),(0,-.045,-.86),.0055,.003,IR); BM+=[nd,lathe([(0,-.03),(.030,-.03),(.036,-.012),(.036,.012),(.030,.03),(0,.03)],BR),lathe([(0,.085),(.018,.085),(.026,.105),(.010,.135),(.018,.155),(.012,.18),(0,.205)],BR,32)]
BM[-2].rotation_euler=(math.pi/2,0,0)
for q in BM: q.parent=beam
# 目盛り板
arc=np.linspace(-math.radians(13),math.radians(13),40); r1,r2=.835,.915; V=np.array([[math.sin(t)*r,-.036,PV-math.cos(t)*r] for t in arc for r in (r1,r2)]); o=mesh("arc",V,[[2*i,2*i+1,2*i+3,2*i+2] for i in range(39)],mat("ivory",Base_Color=(.62,.58,.47),Roughness=.55)); so=o.modifiers.new("s",'SOLIDIFY'); so.thickness=.008
for i in range(-24,25):
    t=math.radians(i*.5); L=.034 if i%10==0 else .024 if i%2==0 else .014; bar((math.sin(t)*(r1+.004),-.0385,PV-math.cos(t)*(r1+.004)),(math.sin(t)*(r1+.004+L),-.0385,PV-math.cos(t)*(r1+.004+L)),.0022 if i%10==0 else .0013,.0012,IR)
# 皿
ico=None
def ball(r,m):
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=1,radius=r); me=bpy.data.meshes.new("ball"); bm.to_mesh(me); bm.free(); me.materials.append(m); [setattr(p,"use_smooth",True) for p in me.polygons]; return me
BL=ball(.0048,BR); CL=.80; RP=.285
def pan(sg):
    e=bpy.data.objects.new("pan",None); bpy.context.collection.objects.link(e)
    d=lathe([(0,-.050),(.10,-.046),(.19,-.030),(.25,-.010),(RP,.010),(RP+.006,.012),(RP+.006,.016),(RP,.016),(.248,-.004),(.188,-.024),(.10,-.040),(0,-.044)],BD,96); d.parent=e; d.location=(0,0,-CL)
    ring_=lathe([(.026,-.004),(.030,0),(.026,.004),(.022,0),(.026,-.004)],BR,32); ring_.rotation_euler=(math.pi/2,0,0); ring_.parent=e; ring_.location=(0,0,-.03)
    for k in range(3):
        t=2*math.pi*k/3+(.52 if sg<0 else -.52)+math.pi/6; p=np.array([0,0,-.055]); q=np.array([math.cos(t)*RP,math.sin(t)*RP,-CL+.014]); n=int(np.linalg.norm(q-p)/.0092)
        for i in range(n+1): b=bpy.data.objects.new("k",BL); bpy.context.collection.objects.link(b); b.location=(p+(q-p)*i/n).tolist(); b.parent=e
    return e
PN={-1:pan(-1),1:pan(1)}
if load[0]=="1":
    cs=np.load(SC+"cg/cr_small1.npy",allow_pickle=True); cm=crystal_mat(r=.04,scale=60,bump=.2,tint=(.99,.975,.90)); al=np.concatenate([c["v"]+c["c"] for c in cs]); lo,hi=al.min(0),al.max(0); k=.115/(hi-lo).max(); g_=bpy.data.objects.new("cr",None); bpy.context.collection.objects.link(g_); g_.parent=PN[-1]; g_.location=(0,0,-CL-.040-lo[2]*k); g_.scale=(k,)*3; g_.rotation_euler=(0,0,.7)
    for i,c in enumerate(cs): ob=mesh(f"c{i}",c["v"],c["f"],cm); ob.location=c["c"].tolist(); ob.parent=g_
if load[1]=="1":
    n=260; r=np.random.default_rng(4); u=np.linspace(-1,1,n); X,Y=np.meshgrid(u,u); R=np.hypot(X,Y); a=np.arctan2(Y,X); q=sum(np.sin(a*k+r.uniform(0,6.3))*r.normal()*.035 for k in range(2,9)); h=np.clip(1-R*(1+q),0,1); h=np.where(h>0,h**1.02,0)*.165; z=np.zeros_like(h)
    for sc,am in ((3,.012),(8,.007),(20,.0035),(55,.0018),(120,.0010)):
        g=r.normal(size=(sc+3,sc+3)); import numpy as _n; ix=np.linspace(0,sc,n); i0=ix.astype(int); f_=ix-i0; f_=f_*f_*(3-2*f_); G=g[i0][:,i0]*(1-f_)[:,None]*(1-f_)[None]+g[i0+1][:,i0]*f_[:,None]*(1-f_)[None]+g[i0][:,i0+1]*(1-f_)[:,None]*f_[None]+g[i0+1][:,i0+1]*f_[:,None]*f_[None]; z+=G*am
    dz=np.interp(R*.205,[0,.10,.188,.248],[-.044,-.040,-.024,-.004]); Z=dz+np.where(h>0,h+z*.8*np.clip(h*22,0,1),-.004); V=np.stack([X*.205,Y*.205,Z],-1).reshape(-1,3); I=np.arange(n*n).reshape(n,n); F=np.stack([I[:-1,:-1],I[:-1,1:],I[1:,1:],I[1:,:-1]],-1).reshape(-1,4); ok=(h.reshape(-1)[F]>0).any(1); pm=mat("powder",Base_Color=(.93,.93,.91),Roughness=.95,Subsurface_Weight=.35,Subsurface_Scale=.01); o=mesh("heap",V,F[ok],pm,True); o.parent=PN[1]; o.location=(0,0,-CL)
    dm=ball(1.,pm)
    for i in range(420):
        t=r.uniform(0,6.283); rr=.06+abs(r.normal(0,.085)); 
        if rr>.262: continue
        b=bpy.data.objects.new("d",dm); bpy.context.collection.objects.link(b); hh=max(0,1-rr/.205)*.165; zz=float(np.interp(rr,[0,.10,.188,.248,.285],[-.044,-.040,-.024,-.004,.010])); b.location=(math.cos(t)*rr,math.sin(t)*rr,-CL+zz+hh*.96); q_=abs(r.normal(0,.0022))+.0009; b.scale=(q_,q_*r.uniform(.6,1.2),q_*r.uniform(.5,1)); b.parent=PN[1]
def upd(f):
    th=math.radians((f-mid)*step); beam.rotation_euler=(0,-th,0)                                       # 正の角度で右の皿が上がる
    for sg in (-1,1): PN[sg].location=(sg*A*math.cos(th),0,PV+sg*A*math.sin(th)); PN[sg].rotation_euler=(0,-th*.10*sg,0)
fl=mesh("floor",[[-9,-9,Z0],[9,-9,Z0],[9,9,Z0],[-9,9,Z0]],[[0,1,2,3]],mat("fl",Base_Color=(.3,.3,.3),Roughness=.8)); fl.is_shadow_catcher=True
if pre=="K": fl.hide_render=True; area((-2.4,-2.2,2.4),(0,0,0),.5,85,(1,.97,.92)); area((2.6,1.6,.5),(0,0,0),.6,120,(1,.03,.012)); area((-2.2,2.0,-.2),(0,0,-.1),.5,40,(.35,1,.22)); area((.4,2.8,2.0),(0,0,.1),.7,90,(1,.95,.86)); cam((0,-4.3,.10),(0,0,.02),lens=52)
else:
    area((-.6,-1.2,2.6),(0,0,-.2),.7,34,(.93,.97,1)); area((.0,.9,1.9),(0,0,0),.5,14,(1,.98,.95))
    P={"W":((0,-3.7,.62),(0,0,-.10),30,None,2),"L":((-A-.30,-1.02,.20),(-A-.015,0,-.200),58,1.10,2.2),"D":((-A-.30,-1.02,.20),(-A-.015,0,-.200),58,1.10,2.2),"R":((A+.28,-1.02,.24),(A,0,-.20),54,1.12,2.2),"P":((.05,-.62,-.12),(0,-.04,-.262),66,.60,2.8)}[pre]; cam(P[0],P[1],lens=P[2],dof=P[3],fst=P[4])
if pre=="D":                                                                                          # 結晶がゆっくり落ちて皿に着く（0→44）
    z1=g_.location[2]; s.render.use_motion_blur=False
    def upd(f): t=f/44; g_.location=(0,0,z1+.47*(1-t)); g_.rotation_euler=(1.9*(1-t),1.2*(1-t),.7+2.2*(1-t)); PN[-1].location=(-A,0,PV); PN[1].location=(A,0,PV)
shoot(s,FR,OUT,upd)
