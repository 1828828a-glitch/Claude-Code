# CG-5 石像の頭：crack=割れて内側から発光 / melt=溶け落ちる
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"
import sys; sys.path.insert(0,ROOT+"tools")
from blc import *
import numpy as np
W,H,SPP,FR,OUT,TH,x=args(); mode=x[0]
s=reset(W,H,SPP,TH); env("burnt_warehouse",.10,.4,sat=.2); view(exp=.1); cy=s.cycles; cy.max_bounces=5; cy.sample_clamp_indirect=8
z=np.load(SC+"cg/sh_john.npz"); V,F,lab,S=z["V"],z["F"],z["lab"],z["s"]; rng=np.random.default_rng(2)
if mode=="crack":
    s.render.use_motion_blur=True; s.render.motion_blur_shutter=.5
    st=stone_mat(base=(.62,.6,.56),scale=90,lo=.42,hi=.52,bump=.4); T0=9; NF=44; imp_=np.array([.05,-.8,-.05]); C0=np.array([0,.25,.05])
    ins=stone_mat(base=(.4,.36,.32),scale=60,lo=.3,hi=.6)
    for i in range(len(S)):
        f=F[lab==i]
        if len(f)<5: continue
        u,inv=np.unique(f,return_inverse=True); c=V[u].mean(0); o=mesh(f"s{i}",V[u]-c,inv.reshape(-1,3),st,True); o.data.materials.append(ins)
        so=o.modifiers.new("s",'SOLIDIFY'); so.thickness=.06; so.offset=-1; so.material_offset=1; so.material_offset_rim=1
        d=c-C0; L=np.linalg.norm(d); near=math.exp(-np.linalg.norm(c-imp_)/.55); v=d/L*(.25+2.6*near)*rng.uniform(.6,1.4)+rng.normal(0,.14,3); v[1]-=1.9*near; w=rng.normal(0,1,3)*(.5+4*near); dl=1.8*(1-near)*3
        for fr in range(NF+1):
            t=max(0,fr-T0-dl)/30; q=(1-math.exp(-5*t))/5*1.5+t*.12; h=.010*min(1,max(0,(fr-2)/6)); p=c+d/L*h+v*q+np.array([0,0,-.5*.8*t*t]); o.location=p.tolist(); o.rotation_euler=(w*q).tolist(); o.keyframe_insert("location",frame=fr); o.keyframe_insert("rotation_euler",frame=fr)
    m=bpy.data.materials.new("hot"); m.use_nodes=True; t=m.node_tree; b=t.nodes["Principled BSDF"]; n=t.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value=4; n.inputs["Detail"].default_value=8; tc=t.nodes.new("ShaderNodeTexCoord"); t.links.new(tc.outputs["Object"],n.inputs["Vector"]); r=t.nodes.new("ShaderNodeValToRGB"); e=r.color_ramp.elements; e[0].position=.36; e[0].color=(.8,.03,.004,1); e[1].position=.6; e[1].color=(1,.93,.78,1); k=r.color_ramp.elements.new(.47); k.color=(1,.33,.04,1); t.links.new(n.outputs[0],r.inputs[0]); t.links.new(r.outputs[0],b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value=0; b.inputs["Base Color"].default_value=(0,0,0,1)
    for fr,kv in ((0,0),(3,1.6),(9,4),(14,7),(40,5)): b.inputs["Emission Strength"].default_value=kv; b.inputs["Emission Strength"].keyframe_insert("default_value",frame=fr)
    step=3; hv=(V-C0)*.90+C0; core=mesh("core",hv,F,m,True)
    K=area((-2.6,-1.6,2.4),(0,0,.2),.9,130,(.92,.95,1)); area((2.6,1.4,.6),(0,0,.2),.5,130,(1,.03,.012)); area((-.5,2.6,1.6),(0,0,.4),.5,90,(1,.96,.9)); area((1.4,-1.4,-2.2),(0,0,0),.6,16,(.35,1,.25))
    c=cam((-.35,-4.0,.16),(0,0,.13),lens=56); shoot(s,FR,OUT,lambda f:setattr(c,"location",Vector((-.38+.012*f,-4.05+.011*f,.16))))
else:
    m=bpy.data.materials.new("wax"); m.use_nodes=True; b=m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value=(.78,.72,.64,1); b.inputs["Subsurface Weight"].default_value=.55; b.inputs["Subsurface Radius"].default_value=(.16,.05,.025); b.inputs["Subsurface Scale"].default_value=.5; b.inputs["Roughness"].default_value=.24; b.inputs["Coat Weight"].default_value=.6; b.inputs["Coat Roughness"].default_value=.08
    o=mesh("h",V,F,m,True); 
    def N3(p,sc,seed):
        r=np.random.default_rng(seed); q=np.zeros(len(p))
        for k in range(4): d=r.normal(size=(3,3))*[[1,1,.25]]; q+=np.sin(p@d.T*sc*1.9**k+r.uniform(0,6.28,3)).prod(1)*.55**k
        return q
    a=np.clip(N3(V,1.5,1)*.6+.5,0,1); a2=np.clip(N3(V,3.4,7)*.6+.5,0,1); top=(V[:,2]+1)/2; front=np.clip(-V[:,1]*1.2+.5,0,1)
    def upd(f):
        t=max(0,f-3)/30; g=(t*1.12)**1.6; W0=V.copy(); dr=(.30+np.clip(a*1.0+.45*a2-.42,0,2))*(.25+top**1.6)*(.45+.8*front); fall=g*dr*1.5; W0[:,2]-=fall
        sag=g*.55*np.clip(top-.12,0,1); W0[:,2]-=sag; sq=1+.34*np.clip(g,0,1.4)*np.exp(-((W0[:,2]+.55)/.5)**2); W0[:,0]*=sq; W0[:,1]*=sq; W0[:,0]+=.05*g*np.sin(V[:,2]*4+a*3); W0[:,1]-=.12*g*front*a2; fl=-1.0; k=W0[:,2]<fl; W0[k,2]=fl-(fl-W0[k,2])*.03; ov=np.clip(fl+.12-W0[:,2],0,1); W0[:,0]*=1+ov*2.2; W0[:,1]*=1+ov*2.2
        o.data.vertices.foreach_set("co",W0.astype(np.float32).ravel()); o.data.update()
    area((-2.4,-2.0,2.2),(0,0,.1),.35,190,(1,.98,.94)); area((2.6,.9,.9),(0,0,.2),.4,190,(1,.025,.01)); area((.2,2.8,1.8),(0,0,.3),.6,260,(1,.95,.85)); area((1.2,-1.6,-1.6),(0,0,0),.6,20,(.35,1,.22))
    c=cam((.25,-3.9,.14),(0,0,.08),lens=57); shoot(s,FR,OUT,upd)
