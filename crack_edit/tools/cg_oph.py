# CG-6 熾天使：眼で覆われた車輪、タービン翼の六枚羽、芯は結晶。テクスチャはCC0のダイ写真
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"
import sys; sys.path.insert(0,ROOT+"tools")
from blc import *
import numpy as np, json
W,H,SPP,FR,OUT,TH,_=args()
s=reset(W,H,SPP,TH); env("small_cathedral",.35,.4); view(exp=.1); cy=s.cycles; cy.max_bounces=5; cy.sample_clamp_indirect=8; s.render.use_motion_blur=True; s.render.motion_blur_shutter=.5
T={k:[SC+q for q in v] for k,v in json.load(open(SC+"cg/oph_tex.json")).items()}
def texmat(fn,em=0,met=.95,ro=.28,sc=(1,1)):
    m=bpy.data.materials.new("t"); m.use_nodes=True; t=m.node_tree; b=t.nodes["Principled BSDF"]; i=t.nodes.new("ShaderNodeTexImage"); i.image=bpy.data.images.load(fn,check_existing=True); uv=t.nodes.new("ShaderNodeUVMap"); mp=t.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value=(*sc,1); t.links.new(uv.outputs[0],mp.inputs[0]); t.links.new(mp.outputs[0],i.inputs[0]); cv=t.nodes.new("ShaderNodeMixRGB"); cv.blend_type="MULTIPLY"; cv.inputs[0].default_value=1; cv.inputs[2].default_value=(.62,.5,.45,1); t.links.new(i.outputs[0],cv.inputs[1]); t.links.new(cv.outputs[0],b.inputs["Base Color"]); b.inputs["Metallic"].default_value=met; b.inputs["Roughness"].default_value=ro
    if em: gm=t.nodes.new("ShaderNodeGamma"); gm.inputs[1].default_value=2.6; t.links.new(i.outputs[0],gm.inputs[0]); t.links.new(gm.outputs[0],b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value=em
    return m
def ring(R,w,h,n=160,mi=None,mo=None):
    v=[];f=[];uv=[]
    for k in range(n):
        a=2*math.pi*k/n
        for (r,z) in ((R-w,-h),(R+w,-h),(R+w,h),(R-w,h)): v.append((r*math.cos(a),r*math.sin(a),z))
    for k in range(n):
        for j in range(4):
            a,b=k*4+j,k*4+(j+1)%4; c,d=((k+1)%n)*4+(j+1)%4,((k+1)%n)*4+j; f.append((a,b,c,d)); uv.append((k/n,j))
    o=mesh("ring",v,f); me=o.data; me.materials.append(mo); me.materials.append(mi); l=me.uv_layers.new(name="u").data
    rep=max(2,round(2*math.pi*R/(2*h)/1.0))
    for p,(u,j) in zip(me.polygons,uv):
        p.material_index=0 if j in(1,3) else 1
        for li,(du,dv) in zip(p.loop_indices,((0,0),(0,1),(1/n,1),(1/n,0))): l[li].uv=((u+du)*rep,dv)
    bv=o.modifiers.new("b",'BEVEL'); bv.width=.012; bv.segments=2; return o
eye_m=mat("ew",Base_Color=(.92,.86,.80),Roughness=.08,Coat_Weight=1.0)
def eyemat():
    m=bpy.data.materials.new("eye"); m.use_nodes=True; t=m.node_tree; b=t.nodes["Principled BSDF"]; tc=t.nodes.new("ShaderNodeTexCoord"); sx=t.nodes.new("ShaderNodeSeparateXYZ"); t.links.new(tc.outputs["Object"],sx.inputs[0]); r=t.nodes.new("ShaderNodeValToRGB"); e=r.color_ramp.elements; r.color_ramp.interpolation='LINEAR'; e[0].position=0; e[0].color=(.86,.8,.74,1); e[1].position=1; e[1].color=(.0,.0,.0,1)
    for p,c in ((.70,(.8,.66,.6,1)),(.74,(.02,.03,.02,1)),(.77,(.45,.9,.25,1)),(.88,(.75,.5,.05,1)),(.905,(0,0,0,1))): k=r.color_ramp.elements.new(p); k.color=c
    t.links.new(sx.outputs[2],r.inputs[0]); t.links.new(r.outputs[0],b.inputs["Base Color"]); b.inputs["Roughness"].default_value=.06; b.inputs["Coat Weight"].default_value=1; return m
EM=eyemat(); bpy.ops.mesh.primitive_uv_sphere_add(segments=28,ring_count=20,radius=1); base=bpy.context.object; base.data.materials.append(EM); [setattr(p,"use_smooth",True) for p in base.data.polygons]; base.hide_render=True
rng=np.random.default_rng(5); root=[]; EY=[]
spec=[(1.0,.075,.15,(0,0,0)),(1.34,.08,.17,(math.pi/2,0,0)),(1.70,.085,.19,(math.pi/2.6,.7,0)),(2.12,.09,.21,(.5,-.9,.3))]
for k,(R,w,h,rot) in enumerate(spec):
    o=ring(R,w,h,mi=texmat(T["die"][(1,0,2,3)[k]],.5,sc=(1,1)),mo=texmat(T["die"][(0,2,1,4)[k]],1.1,sc=(1,1))); o.rotation_mode='XYZ'; root.append((o,rot,(.9,-1.25,.8,-.6)[k],k)); ne=int(R*24)
    for j in range(ne):
        a=2*math.pi*(j+.5*(k%2))/ne; e=bpy.data.objects.new("e",base.data); bpy.context.collection.objects.link(e); e.parent=o; r_=.052+.050*rng.random()**2; e.scale=(r_,)*3; e.location=((R+w*.9)*math.cos(a),(R+w*.9)*math.sin(a),rng.uniform(-.8,.8)*h); e.rotation_euler=Vector((math.cos(a)+rng.normal(0,.12),math.sin(a)+rng.normal(0,.12),rng.normal(0,.12))).to_track_quat('Z','Y').to_euler(); EY.append(e)
# 羽：ねじれたタービンブレードを扇状に
fm=mat("blade",Base_Color=(.75,.72,.7),Metallic=1.0,Roughness=.2); fr_=mat("bladeR",Base_Color=(.65,.05,.03),Metallic=1.0,Roughness=.25)
def blade(L,w):
    v=[];f=[];n=14
    for i in range(n+1):
        t=i/n; c=w*(1-.55*t**2)*(math.sin(math.pi*min(1,t*1.02+.02))**.35); tw=1.0*t-.2; 
        for (x,y) in ((-c,0),(0,c*.18),(c,0),(0,-c*.05)): v.append((x*math.cos(tw)-y*math.sin(tw),x*math.sin(tw)+y*math.cos(tw)+.25*L*t*t*.4,L*t))
    for i in range(n):
        for j in range(4): a=i*4+j;b=i*4+(j+1)%4; f.append((a,b,b+4,a+4))
    return v,f
wings=[]
for wi,(ang,ln,cnt) in enumerate(((40,4.6,24),(4,4.2,22),(-36,3.7,19))):
    for sd in (-1,1):
        piv=bpy.data.objects.new("w",None); bpy.context.collection.objects.link(piv); piv.location=(0,.55+.12*wi,0); wings.append((piv,sd,ang,wi))
        for j in range(cnt):
            t=j/(cnt-1); v,f=blade(ln*(1-.52*t)*1.0,.17*(1-.3*t)); o=mesh("b",v,f,fm if (j+wi)%5 else fr_,True); o.parent=piv; o.rotation_euler=(0,sd*math.radians(90-t*46),0); o.location=(sd*(.35+t*.10),.03*j,-t*.16)
cs=np.load(SC+"cg/cr_heart.npy",allow_pickle=True); cm=crystal_mat(scale=6,r=.05); cor=bpy.data.objects.new("cor",None); bpy.context.collection.objects.link(cor)
for i,c in enumerate(cs): o=mesh(f"c{i}",c["v"]*9.5,c["f"],cm); o.location=(c["c"]*9.9).tolist(); o.parent=cor
g=mesh("core",np.array([[-1,0,0],[1,0,0],[0,-1,0],[0,1,0],[0,0,-1],[0,0,1]])*.17,[[0,2,5],[2,1,5],[1,3,5],[3,0,5],[2,0,4],[1,2,4],[3,1,4],[0,3,4]],emis((1,.92,.78),60))
d=bpy.data.lights.new("p",'POINT'); d.energy=900; d.color=(1,.86,.66); d.shadow_soft_size=.25; l=bpy.data.objects.new("p",d); bpy.context.collection.objects.link(l)
area((-5,-3,4),(0,0,0),2,900,(1,1,1)); area((5,3,-2),(0,0,0),2,1300,(1,.03,.012)); area((-3,4,-4),(0,0,0),2,420,(.35,.1,1)); area((3,-5,-4),(0,0,0),1.5,160,(.4,1,.3))
NF=72
for f in range(0,NF+1):
    t=f/30
    for o,rot,sp,k in root: o.rotation_euler=Euler((rot[0]+.35*math.sin(t*1.1+k),rot[1]+t*sp*.8,rot[2]+t*sp*1.6)); o.keyframe_insert("rotation_euler",frame=f)
    for p,sd,ang,wi in wings: b=math.sin(t*4.2-wi*.7); p.rotation_euler=(.12*b,-sd*math.radians(ang+15*b),sd*(.18+.2*b)); p.keyframe_insert("rotation_euler",frame=f)
    cor.rotation_euler=(t*.7,t*1.1,t*.4); cor.keyframe_insert("rotation_euler",frame=f)
c=cam((0,-9.2,-.6),(0,0,.05),lens=50)
for e in EY: k=e.constraints.new('TRACK_TO'); k.target=c; k.track_axis='TRACK_Z'; k.up_axis='UP_Y'
def cb(f):
    t=f/30; c.location=Vector((math.sin(t*.5)*1.6,-9.4+t*1.5,-1.1+t*.4)); c.rotation_euler=(Vector((0,0,.05))-c.location).to_track_quat('-Z','Y').to_euler()
shoot(s,FR,OUT,cb)
