# CG-7 半導体のダイで組んだ大聖堂の身廊を突っ走る（12コマで1ベイ進む＝ループ）
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"
import sys; sys.path.insert(0,ROOT+"tools")
from blc import *
import numpy as np, json
W,H,SPP,FR,OUT,TH,_=args(); T=[SC+q for q in json.load(open(SC+"cg/oph_tex.json"))["die"]]
s=reset(W,H,SPP,TH); bg((.01,.004,.004),1); view(exp=.2); cy=s.cycles; cy.max_bounces=4; cy.sample_clamp_indirect=5; s.render.use_motion_blur=True; s.render.motion_blur_shutter=.55
def tm(fn,em=0,met=.9,ro=.3,tint=(1,1,1),g=1.0,sc=1.0):
    m=bpy.data.materials.new("t"); m.use_nodes=True; t=m.node_tree; b=t.nodes["Principled BSDF"]; i=t.nodes.new("ShaderNodeTexImage"); i.image=bpy.data.images.load(fn,check_existing=True); uv=t.nodes.new("ShaderNodeUVMap"); mp=t.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value=(sc,sc,1); t.links.new(uv.outputs[0],mp.inputs[0]); t.links.new(mp.outputs[0],i.inputs[0]); mu=t.nodes.new("ShaderNodeMixRGB"); mu.blend_type='MULTIPLY'; mu.inputs[0].default_value=1; mu.inputs[2].default_value=(*tint,1); t.links.new(i.outputs[0],mu.inputs[1]); t.links.new(mu.outputs[0],b.inputs["Base Color"]); b.inputs["Metallic"].default_value=met; b.inputs["Roughness"].default_value=ro
    if em: gm=t.nodes.new("ShaderNodeGamma"); gm.inputs[1].default_value=g; t.links.new(mu.outputs[0],gm.inputs[0]); t.links.new(gm.outputs[0],b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value=em
    return m
def quads(name,q,uvs,m):
    v=[p for a in q for p in a]; f=[tuple(range(4*i,4*i+4)) for i in range(len(q))]; o=mesh(name,v,f,m); l=o.data.uv_layers.new(name="u").data
    for i,u in enumerate(uvs):
        for k in range(4): l[4*i+k].uv=u[k]
    return o
a,h0,L=1.55,2.7,2.0; NB=26; R=2*a*.98
def prof(n=22):   # 尖頭アーチ右半分（x>=0）下から頂点へ
    cx=a-R; th=math.acos((0-cx)/R); return [(cx+R*math.cos(th*i/n),h0+R*math.sin(th*i/n)) for i in range(n+1)]
P=prof(); full=P+[(-x,z) for x,z in P[::-1][1:]]
q=[];u=[]
for b in range(-1,NB):
    for i in range(len(full)-1): (x0,z0),(x1,z1)=full[i],full[i+1]; q.append(((x0,b*L,z0),(x0,(b+1)*L,z0),(x1,(b+1)*L,z1),(x1,b*L,z1))); k=len(full)-1; u.append(((0,i/k*2),(1,i/k*2),(1,(i+1)/k*2),(0,(i+1)/k*2)))
quads("vault",q,u,tm(T[3],.10,.9,.32,(.8,.45,.35),1.6))
q=[];u=[];qw=[[] for _ in range(4)];uw=[[] for _ in range(4)]
for b in range(-1,NB):
    for sd in (-1,1):
        x=sd*a; y0,y1=b*L,(b+1)*L; q.append(((x,y0,0),(x,y1,0),(x,y1,h0),(x,y0,h0))); u.append(((0,0),(1,0),(1,1.35),(0,1.35)))
        k=(b*2+(sd>0))%4; xx=sd*(a-.03); w0,w1=y0+.42,y1-.42; qw[k].append(((xx,w0,.75),(xx,w1,.75),(xx,w1,2.35),(xx,w0,2.35))); uw[k].append(((0,0),(.72,0),(.72,1),(0,1)))
        ym=(w0+w1)/2; qw[k].append(((xx,w0,2.35),(xx,w1,2.35),(xx,ym+.02,3.0),(xx,ym-.02,3.0))); uw[k].append(((0,1),(.72,1),(.37,1.4),(.35,1.4)))
quads("wall",q,u,tm(T[2],.05,.9,.35,(.55,.35,.32),1.5))
for k in range(4): quads(f"win{k}",qw[k],uw[k],tm(T[(0,1,4,6)[k]],7.5,0,.4,((1,.9,.8),(1,.85,.6),(1,.6,.65),(.75,1,.35))[k],2.0))
quads("floor",[((-a,-L,0),(a,-L,0),(a,NB*L,0),(-a,NB*L,0))],[((0,0),(1.5,0),(1.5,NB*L/2),(0,NB*L/2))],tm(T[5],0,.85,.13,(.5,.42,.4)))
rib=mat("rib",Base_Color=(.7,.62,.55),Metallic=1.0,Roughness=.22)
v=[];f=[]
def tube(pts,r,n=6):
    b0=len(v); P_=[Vector(p) for p in pts]
    for i,p in enumerate(P_):
        t=(P_[min(i+1,len(P_)-1)]-P_[max(i-1,0)]).normalized(); s_=t.cross(Vector((0,1,0) if abs(t.y)<.8 else (0,0,1))).normalized(); c_=t.cross(s_)
        for j in range(n): a_=2*math.pi*j/n; v.append(tuple(p+(s_*math.cos(a_)+c_*math.sin(a_))*r))
    for i in range(len(P_)-1):
        for j in range(n): f.append((b0+i*n+j,b0+i*n+(j+1)%n,b0+(i+1)*n+(j+1)%n,b0+(i+1)*n+j))
def on(t,y): i=t*(len(full)-1); k=min(int(i),len(full)-2); w=i-k; return ((full[k][0]*(1-w)+full[k+1][0]*w)*.985,y,(full[k][1]*(1-w)+full[k+1][1]*w)-.03)
for b in range(-1,NB+1):
    y=b*L; tube([on(i/28,y) for i in range(29)],.07)
    if b<NB: tube([on(i/24,y+L*i/24) for i in range(25)],.036); tube([on(1-i/24,y+L*i/24) for i in range(25)],.036)
    for sd in (-1,1):
        for dx,dy,r in ((0,0,.10),(.09,.09,.055),(.09,-.09,.055),(.02,.14,.04),(.02,-.14,.04)): tube([(sd*(a-.06-dx),y+dy,z) for z in (0,.01,1,2,h0+.05)],r,8)
o=mesh("ribs",v,f,rib,True)
e=mesh("end",[[-a,NB*L-.5,0],[a,NB*L-.5,0],[a,NB*L-.5,5.6],[-a,NB*L-.5,5.6]],[[0,1,2,3]],emis((1,.95,.86),30))
for k in range(8): area((0,1.0+k*6.0,4.6),(0,1+k*6.0,0),.5,60 if k%2 else 45,(1,.93,.84) if k%2 else (1,.05,.02))
c=cam((0,-.5,1.35),(0,30,2.3),lens=19)
for f in range(-1,26): t=f/12; c.location=(.18*math.sin(t*math.pi),-.6+t*L,1.35+.10*math.cos(t*math.pi)); c.rotation_euler=(math.radians(93.5),math.radians(7)*math.sin(t*math.pi),0); c.keyframe_insert("location",frame=f); c.keyframe_insert("rotation_euler",frame=f)
for fc in getattr(c.animation_data.action,"fcurves",[]) if hasattr(c.animation_data.action,"fcurves") else []: [setattr(k,"interpolation","LINEAR") for k in fc.keyframe_points]
shoot(s,FR,OUT)
