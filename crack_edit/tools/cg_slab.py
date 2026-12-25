# CG-B2 石像の頭が輪切りになって離れていく。切り口は白熱した結晶。 -- WxH spp frames out threads
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"
import sys; sys.path.insert(0,ROOT+"tools")
from blc import *
import numpy as np, bmesh
W,H,SPP,FR,OUT,TH,_=args(); s=reset(W,H,SPP,TH); env("burnt_warehouse",.12,.4,sat=.2); view(exp=.15); cy=s.cycles; cy.max_bounces=5; cy.sample_clamp_indirect=8
z=np.load(SC+"cg/sh_john.npz"); V,F=z["V"],z["F"]; st=stone_mat(base=(.62,.6,.56),scale=90,lo=.42,hi=.52,bump=.4)
m=bpy.data.materials.new("hot"); m.use_nodes=True; t=m.node_tree; b=t.nodes["Principled BSDF"]; N=t.nodes.new; tc=N("ShaderNodeTexCoord"); vo=N("ShaderNodeTexVoronoi"); vo.feature='DISTANCE_TO_EDGE'; vo.inputs["Scale"].default_value=5.5; t.links.new(tc.outputs["Object"],vo.inputs["Vector"]); n=N("ShaderNodeTexNoise"); n.inputs["Scale"].default_value=3.2; n.inputs["Detail"].default_value=9; t.links.new(tc.outputs["Object"],n.inputs["Vector"])
r=N("ShaderNodeValToRGB"); e=r.color_ramp.elements; e[0].position=.36; e[0].color=(.55,.012,.004,1); e[1].position=.62; e[1].color=(1,.94,.82,1); k=e.new(.48); k.color=(1,.20,.03,1); t.links.new(n.outputs[0],r.inputs[0]); c2=N("ShaderNodeValToRGB"); c2.color_ramp.elements[0].position=.0; c2.color_ramp.elements[1].position=.06; c2.color_ramp.elements[0].color=(.02,.0,.0,1); t.links.new(vo.outputs[0],c2.inputs[0]); mx=N("ShaderNodeMixRGB"); mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=1; t.links.new(r.outputs[0],mx.inputs[1]); t.links.new(c2.outputs[0],mx.inputs[2]); t.links.new(mx.outputs[0],b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value=2.6; b.inputs["Base Color"].default_value=(.05,.01,.01,1); b.inputs["Roughness"].default_value=.3
K=9; x0,x1=V[:,0].min(),V[:,0].max(); X=np.linspace(x0,x1,K+1); X[0]-=.1; X[-1]+=.1; base=bmesh.new(); me=bpy.data.meshes.new("b"); me.from_pydata(V.tolist(),[],F.tolist()); base.from_mesh(me); S=[]
for i in range(K):
    bm=base.copy()
    for p,n_ in ((X[i],(-1,0,0)),(X[i+1],(1,0,0))):
        g=bm.verts[:]+bm.edges[:]+bm.faces[:]; q=bmesh.ops.bisect_plane(bm,geom=g,plane_co=(p,0,0),plane_no=n_,clear_outer=True); ed=[x for x in q["geom_cut"] if isinstance(x,bmesh.types.BMEdge)]
        if ed:
            r_=bmesh.ops.triangle_fill(bm,edges=ed,use_beauty=True,use_dissolve=False)
            for x in r_["geom"]:
                if isinstance(x,bmesh.types.BMFace): x.material_index=1
    d=bpy.data.meshes.new(f"s{i}"); bm.to_mesh(d); bm.free(); d.materials.append(st); d.materials.append(m)
    for p in d.polygons: p.use_smooth=p.material_index==0
    o=bpy.data.objects.new(f"s{i}",d); bpy.context.collection.objects.link(o); S.append(o)
rg=np.random.default_rng(5); sg=np.array([(-1)**i for i in range(K)]); am=rg.uniform(.6,1.25,K)
def upd(f):
    g=f/30; 
    for i,o in enumerate(S): u=(i-(K-1)/2); o.location=(u*.30*g**1.1,sg[i]*am[i]*.10*g,sg[i]*am[i]*.42*g**1.25); o.rotation_euler=(sg[i]*.10*g*am[i],0,sg[i]*.16*g)
area((-2.6,-1.8,2.4),(0,0,.2),.9,120,(.92,.95,1)); area((2.6,1.4,.6),(0,0,.2),.5,130,(1,.03,.012)); area((-.5,2.6,1.6),(0,0,.4),.5,80,(1,.96,.9)); area((1.4,-1.6,-2.2),(0,0,0),.6,14,(.35,1,.25))
c=cam((-1.05,-4.3,.10),(.02,0,-.06),lens=45); shoot(s,FR,OUT,upd)
