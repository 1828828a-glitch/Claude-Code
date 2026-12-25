# CG-9 血管が浮き上がる腕。脈で膨らみ、震える。汗の粒つき
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"
import sys; sys.path.insert(0,ROOT+"tools")
from blc import *
import numpy as np
W,H,SPP,FR,OUT,TH,_=args(); rng=np.random.default_rng(31)
s=reset(W,H,SPP,TH); env("skylit_garage",.12,.5,sat=.3); view('AgX - High Contrast',.0); cy=s.cycles; cy.max_bounces=6; cy.sample_clamp_indirect=6
nu,nv=900,640; u=np.linspace(0,1,nu); v=np.arange(nv)/nv*2*np.pi; U,V_=np.meshgrid(u,v,indexing="ij")
rw=np.interp(U,[0,.18,.45,.75,.92,1],[.50,.56,.47,.33,.30,.33]); rt=np.interp(U,[0,.2,.5,.8,1],[.43,.44,.34,.215,.205])
D=np.zeros((nu,nv),np.float32)
def ang(a,b): d=a-b; return (d+np.pi)%(2*np.pi)-np.pi
for c0,c1,w,h,a0,a1 in ((1.9,1.72,.10,.035,.45,1.0),(1.35,1.45,.085,.030,.5,1.0),(2.4,2.05,.10,.022,.4,1.),(1.0,1.2,.08,.018,.55,1.)): c=c0+(c1-c0)*u; D+=h*np.exp(-(ang(V_,c[:,None])/w)**2)*np.clip((U-a0)/.2,0,1)*np.clip((1.12-U)/.15,0,1)
for c0,w,h,uc,uw in ((1.0,.7,.06,.2,.22),(2.3,.6,.05,.25,.2),(1.6,.35,-.03,.15,.2)): D+=h*np.exp(-(ang(V_,c0)/w)**2-((U-uc)/uw)**2)
vein=np.zeros((nu,nv),np.float32)
def branch(uu,vv,d,w,n,g):
    pts=[]
    for k in range(n):
        d+=rng.normal(0,.13); d*=.93; uu+=.0068*math.cos(d); vv+=.0068*math.sin(d)*3.0; pts.append((uu,vv,w)); w*=.9975
        if uu>1.02 or uu<-.02: break
        if g<4 and rng.random()<.016: branch(uu,vv,d+rng.choice([-1,1])*rng.uniform(.45,1.0),w*.74,int(n*.55),g+1)
    P.append(pts)
P=[]
for vv,w in ((1.15,1.15),(1.85,1.3),(2.6,.9),(.55,.7)): branch(-.01,vv,rng.normal(0,.15),w,170,0)
for pts in P:
    pts=np.array(pts); 
    if len(pts)<2: continue
    k_=np.linspace(0,len(pts)-1,len(pts)*7); pts=np.stack([np.interp(k_,np.arange(len(pts)),pts[:,q_]) for q_ in range(3)],1)
    for (a,b,w) in pts:
        i0=int(round(a*(nu-1))); j0=int(round(b/(2*np.pi)*nv)); r=14; ii=np.arange(max(0,i0-r),min(nu,i0+r+1)); jj=np.arange(j0-20,j0+21); 
        if len(ii)==0: continue
        x=(ii/(nu-1)-a)*2.9; y=(jj/nv*2*np.pi-b)*.38; k=np.exp(-(x[:,None]**2+y[None]**2)/(.0165*w)**2)*w; J=jj%nv; vein[np.ix_(ii,J)]=np.maximum(vein[np.ix_(ii,J)],k)
from math import pi
vein=np.pad(vein,((0,0),(8,8)),mode='wrap')
for _ in range(6): vein[1:-1,1:-1]=(vein[1:-1,1:-1]*4+vein[:-2,1:-1]+vein[2:,1:-1]+vein[1:-1,:-2]+vein[1:-1,2:])/8
vein=vein[:,8:-8]
def geo(f):
    pulse=.5+.5*math.sin(f/30*2*math.pi*2.6)**8; r=1; cx=np.cos(V_); sz=np.sin(V_); dd=D+vein**1.15*(.021+.011*pulse); X=(U-.5)*2.9; Y=cx*(rw+dd); Z=sz*(rt+dd); return np.stack([X,Y,Z],-1)
G=geo(0); i,j=np.meshgrid(np.arange(nu-1),np.arange(nv),indexing="ij"); a=i*nv+j; b=i*nv+(j+1)%nv; F=np.stack([a,b,b+nv,a+nv],-1).reshape(-1,4)[:, ::-1]
m=bpy.data.materials.new("skin"); m.use_nodes=True; t=m.node_tree; b_=t.nodes["Principled BSDF"]; N=t.nodes.new; L=t.links.new
at=N("ShaderNodeAttribute"); at.attribute_name="vein"; mx=N("ShaderNodeMixRGB"); mx.inputs[1].default_value=(.56,.36,.27,1); mx.inputs[2].default_value=(.20,.17,.30,1); mt=N("ShaderNodeMath"); mt.operation='MULTIPLY'; mt.inputs[1].default_value=.75; L(at.outputs["Fac"],mt.inputs[0]); L(mt.outputs[0],mx.inputs[0]); tc=N("ShaderNodeTexCoord"); n1=N("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value=5; n1.inputs["Detail"].default_value=8; L(tc.outputs["Object"],n1.inputs["Vector"]); r1=N("ShaderNodeValToRGB"); r1.color_ramp.elements[0].position=.35; r1.color_ramp.elements[0].color=(.55,.25,.22,1); r1.color_ramp.elements[1].position=.6; mu=N("ShaderNodeMixRGB"); mu.blend_type='MULTIPLY'; mu.inputs[0].default_value=.7; L(n1.outputs[0],r1.inputs[0]); L(mx.outputs[0],mu.inputs[1]); L(r1.outputs[0],mu.inputs[2]); L(mu.outputs[0],b_.inputs["Base Color"])
vo=N("ShaderNodeTexVoronoi"); vo.feature='DISTANCE_TO_EDGE'; vo.inputs["Scale"].default_value=55; mp=N("ShaderNodeMapping"); mp.inputs["Scale"].default_value=(.55,1,1); L(tc.outputs["Object"],mp.inputs[0]); nw=N("ShaderNodeTexNoise"); nw.inputs["Scale"].default_value=9; av=N("ShaderNodeVectorMath"); av.operation='MULTIPLY_ADD'; av.inputs[1].default_value=(.05,.05,.05); L(tc.outputs["Object"],nw.inputs["Vector"]); L(nw.outputs["Color"],av.inputs[0]); L(mp.outputs[0],av.inputs[2]); L(av.outputs[0],vo.inputs["Vector"]); bp=N("ShaderNodeBump"); bp.inputs["Strength"].default_value=.55; bp.inputs["Distance"].default_value=.006; L(vo.outputs["Distance"],bp.inputs["Height"]); n3=N("ShaderNodeTexNoise"); n3.inputs["Scale"].default_value=150; L(tc.outputs["Object"],n3.inputs["Vector"]); b2=N("ShaderNodeBump"); b2.inputs["Strength"].default_value=.3; b2.inputs["Distance"].default_value=.004; L(n3.outputs[0],b2.inputs["Height"]); L(bp.outputs[0],b2.inputs["Normal"]); L(b2.outputs[0],b_.inputs["Normal"])
b_.inputs["Roughness"].default_value=.38; b_.inputs["Subsurface Weight"].default_value=.35; b_.inputs["Subsurface Radius"].default_value=(.10,.035,.02); b_.inputs["Subsurface Scale"].default_value=.35; b_.inputs["Coat Weight"].default_value=.55; b_.inputs["Coat Roughness"].default_value=.16
o=mesh("arm",G.reshape(-1,3),F,m,True); A=o.data.attributes.new("vein",'FLOAT','POINT'); A.data.foreach_set("value",np.clip(vein,0,1).ravel())
w=mat("sw",Base_Color=(1,1,1),Roughness=.02,Transmission_Weight=1.0,IOR=1.33); bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=10,radius=1); q=bpy.context.object; q.data.materials.append(w); [setattr(p,"use_smooth",True) for p in q.data.polygons]; q.hide_render=True; DR=[]
for k in range(150):
    iu,iv_=rng.integers(20,nu-20),int((rng.normal(1.7,.7)%(2*np.pi))/(2*np.pi)*nv)%nv; p=G[iu,iv_]; du=G[iu+3,iv_]-G[iu-3,iv_]; dv=G[iu,(iv_+3)%nv]-G[iu,(iv_-3)%nv]; n=np.cross(du,dv); n/=np.linalg.norm(n); n=n if n@(p*[0,1,1])>0 else -n; r_=rng.lognormal(-4.35,.4); e=bpy.data.objects.new("d",q.data); bpy.context.collection.objects.link(e); e.location=p.tolist(); e.scale=(r_,r_,r_*.55); e.rotation_euler=Vector(n.tolist()).to_track_quat('Z','Y').to_euler(); e.parent=o; e.visible_shadow=False
area((-1.2,1.7,1.9),(0,0,.2),.45,105,(1,.97,.92)); area((1.6,1.6,.35),(0,0,.1),.4,60,(1,.03,.012)); area((.2,-1.7,1.9),(0,0,.2),.35,7,(.5,1,.42)); area((-2.2,-.6,.6),(0,0,.1),.4,14,(.4,.18,1))
c=cam((.1,-1.35,2.35),(.12,.02,.15),lens=58,dof=2.55,fst=2.0)
def cb(f):
    o.data.vertices.foreach_set("co",geo(f).astype(np.float32).ravel()); o.data.update(); a=1.0; o.rotation_euler=(.030*math.sin(f*2.1)+.02*math.sin(f*3.7),.012*math.sin(f*2.9+1),.016*math.sin(f*2.5+2)); o.location=(.012*math.sin(f*3.3),.016*math.sin(f*2.7+.5),.014*math.sin(f*3.9+1)); c.location=(.1-.012*f,-1.35,2.35-.01*f)
shoot(s,FR,OUT,cb)
