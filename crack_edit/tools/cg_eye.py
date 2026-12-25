# CG-3 瞳孔の極端な大写し。散大していく。角膜に都市・天使・ダイが2コマごとに映り込む
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"
import sys; sys.path.insert(0,ROOT+"tools")
from blc import *
import numpy as np, json
W,H,SPP,FR,OUT,TH,x=args(); refl=x[0]=="refl"
s=reset(W,H,SPP,TH); env("skylit_garage",.55,1.0,sat=.4); view('AgX - High Contrast',-.25); cy=s.cycles; cy.max_bounces=8; cy.transmission_bounces=8; cy.sample_clamp_indirect=6
Hm=np.load(SC+"cg/iris_h.npy")[::4,::4]; nr,nt=Hm.shape; th=np.arange(nt)/nt*2*np.pi; rho=np.linspace(0,1,nr)
def pupil(f): t=max(0,min(1,(f-4)/40)); e=t*t*(3-2*t); return .24+.60*e+.012*math.sin(f*1.9)*(1-e)
def iv(f):
    p=pupil(f); r=p+(1-p)*rho[:,None]; z=(Hm-.6)*.045*(1-p)**.5-.10*(1-rho[:,None])**1.5*(1-p)-.05; wob=1+.012*np.sin(th*7+1)*(1-rho[:,None])+.008*np.sin(th*19)*(1-rho[:,None]); return np.stack([r*wob*np.cos(th),r*wob*np.sin(th),np.broadcast_to(z,Hm.shape)],-1).reshape(-1,3)
i,j=np.meshgrid(np.arange(nr-1),np.arange(nt),indexing="ij"); a=i*nt+j; b=i*nt+(j+1)%nt; F=np.stack([a,b,b+nt,a+nt],-1).reshape(-1,4)[:, ::-1]
def im(fn,rough,sss=0,bump=None):
    m=bpy.data.materials.new("i"); m.use_nodes=True; t=m.node_tree; b=t.nodes["Principled BSDF"]; ti=t.nodes.new("ShaderNodeTexImage"); ti.image=bpy.data.images.load(fn); uv=t.nodes.new("ShaderNodeUVMap"); t.links.new(uv.outputs[0],ti.inputs[0]); t.links.new(ti.outputs[0],b.inputs["Base Color"]); b.inputs["Roughness"].default_value=rough
    if sss: b.inputs["Subsurface Weight"].default_value=sss; b.inputs["Subsurface Radius"].default_value=(.12,.03,.02); b.inputs["Subsurface Scale"].default_value=.6
    return m
ir=mesh("iris",iv(0),F,im(SC+"cg/iris_c.png",.55),True); ul=ir.data.uv_layers.new(name="u").data; q=np.stack([np.stack([(j+dj)/nt,1-(i+di)/(nr-1)],-1) for di,dj in ((1,0),(1,1),(0,1),(0,0))],2).reshape(-1,2); ul.foreach_set("uv",q.astype(np.float32).ravel())
# 白目（虹彩の穴つき球）と、その奥の黒
n1,n2=90,256; R=2.05; a0=math.asin(1.0/R); al=np.linspace(a0*.985,1.35,n1); be=np.arange(n2)/n2*2*np.pi; A,B=np.meshgrid(al,be,indexing="ij"); lp=np.exp(-((A-a0)/.10)**2)*.05
V=np.stack([(R+lp)*np.sin(A)*np.cos(B),(R+lp)*np.sin(A)*np.sin(B),(R+lp)*np.cos(A)-R*math.cos(a0)],-1).reshape(-1,3); i,j=np.meshgrid(np.arange(n1-1),np.arange(n2),indexing="ij"); a=i*n2+j; b=i*n2+(j+1)%n2; F2=np.stack([a,a+n2,b+n2,b],-1).reshape(-1,4); sc=mesh("scl",V,F2,im(SC+"cg/sclera.png",.22,.35),True); ul=sc.data.uv_layers.new(name="u").data; uvv=np.stack([.5+V[:,0]*.245*1.02,.5+V[:,1]*.245*1.02],1); ul.foreach_set("uv",uvv[F2].astype(np.float32).ravel())
mesh("blk",[[-1.2,-1.2,-.5],[1.2,-1.2,-.5],[1.2,1.2,-.5],[-1.2,1.2,-.5]],[[0,1,2,3]],mat("k",Base_Color=(0,0,0),Roughness=1))
# 角膜
Rc=1.32; b0=math.asin(1.06/Rc); al=np.linspace(0,b0,60); A,B=np.meshgrid(al,be,indexing="ij"); V=np.stack([Rc*np.sin(A)*np.cos(B),Rc*np.sin(A)*np.sin(B),Rc*np.cos(A)-Rc*math.cos(b0)-.02],-1).reshape(-1,3); i,j=np.meshgrid(np.arange(59),np.arange(n2),indexing="ij"); a=i*n2+j; b=i*n2+(j+1)%n2; F3=np.stack([a,a+n2,b+n2,b],-1).reshape(-1,4)
g=bpy.data.materials.new("cor"); g.use_nodes=True; b_=g.node_tree.nodes["Principled BSDF"]; b_.inputs["Transmission Weight"].default_value=1; b_.inputs["Roughness"].default_value=0.0; b_.inputs["IOR"].default_value=1.336; b_.inputs["Base Color"].default_value=(1,1,1,1); co=mesh("cornea",V,F3,g,True); co.visible_shadow=False
area((-2.6,2.6,4.2),(0,0,0),.8,110,(1,.97,.92)); area((3.4,-.6,2.2),(0,0,0),.7,60,(1,.05,.02)); area((-1.5,-3.6,2.2),(0,0,0),.8,26,(.4,1,.35))
c=cam((0,0,9.0),(0,0,0),lens=104); c.rotation_euler=(0,0,0)
T=[SC+q for q in json.load(open(SC+"cg/eye_refl.json"))] if refl else []
pm=None
if refl:
    pm=bpy.data.materials.new("scr"); pm.use_nodes=True; t=pm.node_tree; t.nodes.clear(); ti=t.nodes.new("ShaderNodeTexImage"); IM=[bpy.data.images.load(f) for f in T]; ti.image=IM[0]; e=t.nodes.new("ShaderNodeEmission"); e.inputs[1].default_value=34; o=t.nodes.new("ShaderNodeOutputMaterial"); t.links.new(ti.outputs[0],e.inputs[0]); t.links.new(e.outputs[0],o.inputs[0]); uv=t.nodes.new("ShaderNodeUVMap"); t.links.new(uv.outputs[0],ti.inputs[0])
    pl=mesh("scr",[[-9.2,-5.6,9.6],[9.2,-5.6,9.6],[9.2,5.6,9.6],[-9.2,5.6,9.6]],[[0,3,2,1]],pm); u=pl.data.uv_layers.new(name="u").data
    for k,(a,b) in enumerate(((1,0),(1,1),(0,1),(0,0))): u[k].uv=(a,b)
    pl.visible_diffuse=False
json.dump({f:pupil(f) for f in range(60)},open(SC+"cg/eye_p.json","w"))
def cb(f):
    ir.data.vertices.foreach_set("co",iv(f).astype(np.float32).ravel()); ir.data.update()
    if refl: ti.image=IM[(f//2)%len(IM)]
    c.location=(.03*math.sin(f*2.3),.03*math.cos(f*3.1),9.0-.02*f)
shoot(s,FR,OUT,cb)
