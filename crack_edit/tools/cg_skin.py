# CG-10 汗と結晶が混ざった皮膚の大写し（かすめる角度）
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"
import sys; sys.path.insert(0,ROOT+"tools")
from blc import *
import numpy as np
W,H,SPP,FR,OUT,TH,_=args(); rng=np.random.default_rng(17)
s=reset(W,H,SPP,TH); env("skylit_garage",.25,1.8,sat=.4); view('AgX - High Contrast',.1); cy=s.cycles; cy.max_bounces=7; cy.transmission_bounces=7; cy.sample_clamp_indirect=8
z=np.load(SC+"cg/skin_h.npz"); Z,sz=z["h"],z["s"]; n=Z.shape[0]; g=np.linspace(-2,2,n); X,Y=np.meshgrid(g,g,indexing="ij"); V=np.stack([X,Y,Z],-1).reshape(-1,3); i,j=np.meshgrid(np.arange(n-1),np.arange(n-1),indexing="ij"); a=(i*n+j); F=np.stack([a,a+n,a+n+1,a+1],-1).reshape(-1,4)
m=bpy.data.materials.new("skin"); m.use_nodes=True; t=m.node_tree; b=t.nodes["Principled BSDF"]; N=t.nodes.new; L=t.links.new; tc=N("ShaderNodeTexCoord"); n1=N("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value=2.4; n1.inputs["Detail"].default_value=8; L(tc.outputs["Object"],n1.inputs["Vector"]); r=N("ShaderNodeValToRGB"); e=r.color_ramp.elements; e[0].position=.33; e[0].color=(.42,.13,.10,1); e[1].position=.62; e[1].color=(.66,.43,.33,1); L(n1.outputs[0],r.inputs[0]); L(r.outputs[0],b.inputs["Base Color"]); b.inputs["Roughness"].default_value=.33; b.inputs["Subsurface Weight"].default_value=.5; b.inputs["Subsurface Radius"].default_value=(.16,.05,.03); b.inputs["Subsurface Scale"].default_value=.4; b.inputs["Coat Weight"].default_value=.7; b.inputs["Coat Roughness"].default_value=.12; n3=N("ShaderNodeTexNoise"); n3.inputs["Scale"].default_value=90; L(tc.outputs["Object"],n3.inputs["Vector"]); b2=N("ShaderNodeBump"); b2.inputs["Strength"].default_value=.3; b2.inputs["Distance"].default_value=.006; L(n3.outputs[0],b2.inputs["Height"]); L(b2.outputs[0],b.inputs["Normal"])
mesh("skin",V,F,m,True)
w=mat("sw",Base_Color=(1,1,1),Roughness=.0,Transmission_Weight=1.0,IOR=1.33); bpy.ops.mesh.primitive_uv_sphere_add(segments=36,ring_count=20,radius=1); q=bpy.context.object; q.data.materials.append(w); [setattr(p,"use_smooth",True) for p in q.data.polygons]; q.hide_render=True
hz=lambda x,y:float(Z[int(np.clip((x+2)/4*(n-1),0,n-1)),int(np.clip((y+2)/4*(n-1),0,n-1))])
pl=[]
for k in range(900):
    r_=min(.17,rng.lognormal(-3.55,.62)); x,y=rng.uniform(-1.9,1.9,2)
    if any((x-a)**2+(y-b_)**2<(r_+c_)**2*.9 for a,b_,c_ in pl): continue
    pl.append((x,y,r_)); e=bpy.data.objects.new("d",q.data); bpy.context.collection.objects.link(e); e.location=(x,y,hz(x,y)+r_*.05); e.scale=(r_*rng.uniform(.9,1.15),r_,r_*rng.uniform(.5,.72))
cm=crystal_mat(r=.03,scale=26,bump=.2); C_=[np.load(SC+f"cg/cr_small{k}.npy",allow_pickle=True)[0] for k in (1,2,3)]; ms=[]
for c in C_: o=mesh("cs",c["v"],c["f"],cm); o.hide_render=True; ms.append(o.data)
for k in range(120):
    r_=min(.15,rng.lognormal(-3.55,.62)); x,y=rng.normal(.15,.75),rng.normal(.25,.7); e=bpy.data.objects.new("cr",ms[k%3]); bpy.context.collection.objects.link(e); e.location=(x,y,hz(np.clip(x,-2,2),np.clip(y,-2,2))+r_*.45); e.scale=(r_,)*3; e.rotation_euler=rng.uniform(0,6.28,3).tolist()
area((-1.6,3.2,1.3),(0,.2,0),.35,120,(1,.97,.9)); area((2.6,1.6,.7),(0,0,0),.3,80,(1,.03,.012)); area((-2.4,-.6,1.2),(0,0,0),.3,22,(.4,1,.32)); area((0,-1.5,3.0),(0,.3,0),.2,20,(1,1,1))
c=cam((0,-2.35,.62),(0,.2,.05),lens=60,dof=2.15,fst=1.2)
shoot(s,FR,OUT,lambda f:setattr(c,"location",Vector((-.25+.016*f,-2.35+.018*f,.62-.004*f))))
