# CG-8 夜の都市が、道に沿って白熱したヒビで裂ける
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"
import sys; sys.path.insert(0,ROOT+"tools")
from blc import *
import numpy as np
W,H,SPP,FR,OUT,TH,_=args(); rng=np.random.default_rng(12)
s=reset(W,H,SPP,TH); bg((.012,.006,.012),1); view(exp=.25); cy=s.cycles; cy.max_bounces=4; cy.sample_clamp_indirect=5; s.render.use_motion_blur=True; s.render.motion_blur_shutter=.45
ys=np.linspace(-6,60,400); path=sum(np.sin(ys*f+p)*A for f,p,A in ((.13,.4,2.0),(.31,1.9,.9),(.83,.2,.42),(2.1,3.,.16)))+np.interp(ys,np.linspace(-6,60,120),rng.normal(0,.22,120))
px=lambda y:np.interp(y,ys,path)
def gap(t,y): return np.clip(t*1.9-(y+6)*.016,0,1)**.7*(2.7+.8*np.sin(y*.4)+.35*np.sin(y*1.7+1))
# 建物
B_=[]
for bx in range(-13,13):
    for by in range(-3,28):
        cx,cy_=bx*2.0+1,by*2.0; d=math.hypot(cx*.6,(cy_-26)*.5); base=.6+3.6*math.exp(-(d/8)**2)
        for k in range(rng.integers(3,8)):
            w,l=rng.uniform(.18,.62,2); x=cx+rng.uniform(-.72,.72)*(1-w*.5); y=cy_+rng.uniform(-.72,.72)*(1-l*.5); h=base*rng.lognormal(-.1,.55); B_.append((x,y,w,l,h))
            if h>2.2 and rng.random()<.6: B_.append((x,y,w*.55,l*.55,h*1.28))
B_=np.array(B_); side=np.sign(B_[:,0]-px(B_[:,1])); dist=np.abs(B_[:,0]-px(B_[:,1])); N=len(B_); print("bld",N)
cube=np.array([[-.5,-.5,0],[.5,-.5,0],[.5,.5,0],[-.5,.5,0],[-.5,-.5,1],[.5,-.5,1],[.5,.5,1],[-.5,.5,1]]); cf=np.array([[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7],[4,5,6,7]])
F=(cf[None]+8*np.arange(N)[:,None,None]).reshape(-1,4)
m=bpy.data.materials.new("bld"); m.use_nodes=True; t=m.node_tree; b=t.nodes["Principled BSDF"]; Nn=t.nodes.new; L=t.links.new
uv=Nn("ShaderNodeUVMap"); vo=Nn("ShaderNodeTexWhiteNoise"); vo.noise_dimensions='2D'; fl=Nn("ShaderNodeVectorMath"); fl.operation='FLOOR'; L(uv.outputs[0],fl.inputs[0]); L(fl.outputs[0],vo.inputs[0]); fr=Nn("ShaderNodeVectorMath"); fr.operation='FRACTION'; L(uv.outputs[0],fr.inputs[0]); sx=Nn("ShaderNodeSeparateXYZ"); L(fr.outputs[0],sx.inputs[0])
def cmp_(sock,lo): n=Nn("ShaderNodeMath"); n.operation='GREATER_THAN'; n.inputs[1].default_value=lo; L(sock,n.inputs[0]); return n.outputs[0]
def mul(p,q): n=Nn("ShaderNodeMath"); n.operation='MULTIPLY'; L(p,n.inputs[0]); L(q,n.inputs[1]); return n.outputs[0]
win=mul(mul(cmp_(sx.outputs[0],.3),cmp_(sx.outputs[1],.38)),cmp_(vo.outputs["Value"],.72)); cr=Nn("ShaderNodeValToRGB"); e=cr.color_ramp.elements; e[0].color=(1,.42,.10,1); e[1].color=(1,.9,.72,1); k=cr.color_ramp.elements.new(.80); k.color=(1,.75,.4,1); k=cr.color_ramp.elements.new(.86); k.color=(.5,1,.45,1); k=cr.color_ramp.elements.new(.9); k.color=(1,.08,.03,1); L(vo.outputs["Color"],cr.inputs[0]); L(cr.outputs[0],b.inputs["Emission Color"]); em=Nn("ShaderNodeMath"); em.operation='MULTIPLY'; em.inputs[1].default_value=2.2; L(win,em.inputs[0]); L(em.outputs[0],b.inputs["Emission Strength"]); b.inputs["Base Color"].default_value=(.10,.085,.085,1); b.inputs["Roughness"].default_value=.35
def bverts(tm):
    g=gap(tm,B_[:,1]); near=np.exp(-dist/.8)*np.clip(tm*1.6-.25,0,1); V=np.repeat(cube[None],N,0)*np.stack([B_[:,2],B_[:,3],B_[:,4]],1)[:,None]
    a_=near*side*-1*rng2*.95; c,s_=np.cos(a_),np.sin(a_); x=V[...,0]*c[:,None]+V[...,2]*s_[:,None]; z=-V[...,0]*s_[:,None]+V[...,2]*c[:,None]; V[...,0]=x+(B_[:,0]+side*g*.5)[:,None]; V[...,1]+=B_[:,1][:,None]; V[...,2]=z-(near*g*.9*rng2)[:,None]+(np.exp(-dist/3.5)*g*.35)[:,None]; return V.reshape(-1,3)
rng2=rng.uniform(.3,1.2,N); o=mesh("city",bverts(0.),F,m); ul=o.data.uv_layers.new(name="u").data
UV=np.zeros((N,5,4,2)); hh=B_[:,4]*11; ww=np.stack([B_[:,2],B_[:,3],B_[:,2],B_[:,3]],1)*13; off=rng.integers(0,900,(N,5,1,1))
for k in range(4): UV[:,k,1,0]=ww[:,k]; UV[:,k,2,0]=ww[:,k]; UV[:,k,2,1]=hh; UV[:,k,3,1]=hh
UV=UV+off; UV[:,4]=.1; ul.foreach_set("uv",UV.reshape(-1).astype(np.float32))
# 地面：左右の板。縁は道筋に沿う。厚みの断面は赤熱
gm=bpy.data.materials.new("gr"); gm.use_nodes=True; t=gm.node_tree; b=t.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value=(.05,.045,.045,1); b.inputs["Roughness"].default_value=.3
tc=t.nodes.new("ShaderNodeTexCoord"); br=t.nodes.new("ShaderNodeTexBrick"); br.offset=0; br.squash=1; br.inputs["Scale"].default_value=.5; br.inputs["Mortar Size"].default_value=.03; br.inputs["Brick Width"].default_value=1; br.inputs["Row Height"].default_value=1; br.inputs["Color1"].default_value=(0,0,0,1); br.inputs["Color2"].default_value=(0,0,0,1); br.inputs["Mortar"].default_value=(1,.36,.08,1); t.links.new(tc.outputs["Object"],br.inputs["Vector"]); nq=t.nodes.new("ShaderNodeTexNoise"); nq.inputs["Scale"].default_value=7; nq.inputs["Detail"].default_value=3; t.links.new(tc.outputs["Object"],nq.inputs["Vector"]); gq=t.nodes.new("ShaderNodeMath"); gq.operation="POWER"; gq.inputs[1].default_value=9; t.links.new(nq.outputs[0],gq.inputs[0]); gm2=t.nodes.new("ShaderNodeMath"); gm2.operation="MULTIPLY"; gm2.inputs[1].default_value=260; t.links.new(gq.outputs[0],gm2.inputs[0]); t.links.new(br.outputs[0],b.inputs["Emission Color"]); t.links.new(gm2.outputs[0],b.inputs["Emission Strength"])
hot=bpy.data.materials.new("hot"); hot.use_nodes=True; t=hot.node_tree; b=t.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value=(0,0,0,1); g=t.nodes.new("ShaderNodeNewGeometry"); sx=t.nodes.new("ShaderNodeSeparateXYZ"); t.links.new(g.outputs["Position"],sx.inputs[0]); mr=t.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value=-3; mr.inputs["From Max"].default_value=0; t.links.new(sx.outputs[2],mr.inputs[0]); r=t.nodes.new("ShaderNodeValToRGB"); e=r.color_ramp.elements; e[0].color=(1,.9,.75,1); e[1].color=(.25,.004,.002,1); k=r.color_ramp.elements.new(.45); k.color=(1,.25,.03,1); nz=t.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value=2.2; nz.inputs["Detail"].default_value=8; ad=t.nodes.new("ShaderNodeMath"); ad.operation='ADD'; t.links.new(mr.outputs[0],ad.inputs[0]); mm=t.nodes.new("ShaderNodeMath"); mm.operation='MULTIPLY_ADD'; mm.inputs[1].default_value=1.0; mm.inputs[2].default_value=-.5; t.links.new(nz.outputs[0],mm.inputs[0]); t.links.new(mm.outputs[0],ad.inputs[1]); t.links.new(ad.outputs[0],r.inputs[0]); t.links.new(r.outputs[0],b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value=5
n=len(ys); pls=[]
def gverts(sd,tm): g=gap(tm,ys); e_=path+sd*g*.5; lift=g*.35; return np.concatenate([np.stack([e_,ys,lift],1),np.stack([np.full(n,sd*60.),ys,0*ys],1),np.stack([e_-sd*.1*0,ys,lift-3.2],1)])
for sd in (-1,1):
    f=[(i,i+1,n+i+1,n+i) for i in range(n-1)]; f2=[(i,i+1,2*n+i+1,2*n+i) for i in range(n-1)]; g_=mesh("g",gverts(sd,0.),f+f2,gm); g_.data.materials.append(hot); [setattr(p,"material_index",1 if i>=len(f) else 0) for i,p in enumerate(g_.data.polygons)]; pls.append((g_,sd))
s.render.film_transparent=True
for k in range(9): L_=area((px(-4+k*4.),-4+k*4.,-3.0),(px(-4+k*4.),-4+k*4.,5),1.6,420,(1,.62,.32)); L_.visible_camera=False
area((-14,-10,22),(0,20,0),8,1500,(.35,.25,.9)); area((16,40,14),(0,20,0),6,1400,(1,.05,.03))
c=cam((0,-9,9),(0,14,0),lens=27)
def cb(f):
    t=f/30; o.data.vertices.foreach_set("co",bverts(t).astype(np.float32).ravel()); o.data.update()
    for g_,sd in pls: g_.data.vertices.foreach_set("co",gverts(sd,t).astype(np.float32).ravel()); g_.data.update()
    sh=.05*min(1,t*3); c.location=Vector((1.0+math.sin(f*7.1)*sh,-6+t*4,17-t*2.0+math.cos(f*5.3)*sh)); c.rotation_euler=((Vector((px(9.)*.6,9.5+t*2,0))-c.location).to_track_quat('-Z','Y').to_matrix()@Matrix.Rotation(.13*math.sin(t*1.7),3,'Z')).to_euler()
shoot(s,FR,OUT,cb)
