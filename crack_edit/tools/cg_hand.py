# CG-4d 石の指の間で結晶が砕ける。 -- 960x540 spp frames out threads
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"
import sys; sys.path.insert(0,ROOT+"tools")
from blc import *
import numpy as np, bmesh
W,H,SPP,FR,OUT,TH,_=args()
s=reset(W,H,SPP,TH); env("small_cathedral",.5,1.2); view(exp=.35); cy=s.cycles; cy.max_bounces=9; cy.transmission_bounces=9; cy.glossy_bounces=4; cy.diffuse_bounces=2; cy.caustics_reflective=False; cy.adaptive_threshold=.05; cy.sample_clamp_indirect=12
s.render.use_motion_blur=True; s.render.motion_blur_shutter=.45
z=np.load(SC+"cg/transi.npz"); V=z["V"]; V=np.stack([V[:,0],-V[:,2],V[:,1]],1); F=z["F"]; hz=np.load(SC+"cg/heart.npz")
fc=V[F].mean(1); keep=fc[:,2]>.45; keep[hz["faces"]]=False
F2=F[keep]; u,inv=np.unique(F2,return_inverse=True); o=mesh("arm",V[u],inv.reshape(-1,3),stone_mat(),True)
hc=Vector(hz["c"].tolist())+Vector((0,0,-.004))
cs=np.load(SC+"cg/cr_heart.npy",allow_pickle=True); cm=crystal_mat(); rng=np.random.default_rng(3); imp_=np.array([-.016,-.034,-.005]); T0=5; NF=48
for i,c in enumerate(cs):
    ob=mesh(f"c{i}",c["v"],c["f"],cm); d=c["c"]-imp_*.35; L=np.linalg.norm(d)+1e-6; sz=c["vol"]**(1/3)
    v=d/L*rng.uniform(.25,.75)*(.35/(sz+.18))+rng.normal(0,.06,3); v[1]-=.24*rng.uniform(.3,1.4); v[2]+=.10; w=rng.normal(0,5,3)*(.3/(sz+.15))
    for f in range(0,NF+1):
        t=max(0,f-T0)/30; k=3.6; q=(1-math.exp(-k*t*2.2))/k; jit=.0006 if T0-3<=f<T0 else 0
        p=c["c"]+v*q+np.array([0,0,-.5*.35*t*t])+rng.normal(0,1,3)*jit; ob.location=hc+Vector(p.tolist()); ob.rotation_euler=(w*q).tolist(); ob.keyframe_insert("location",frame=f); ob.keyframe_insert("rotation_euler",frame=f)
dust=mat("dust",Base_Color=(1,1,.97),Roughness=.25,Specular_IOR_Level=1.0)
for i in range(190):
    q=rng.normal(size=(7,3)); q=q/np.linalg.norm(q,axis=1)[:,None]*rng.uniform(.0005,.0019); me=bpy.data.meshes.new(f"d{i}"); bm=bmesh.new(); [bm.verts.new(x) for x in q.tolist()]; bmesh.ops.convex_hull(bm,input=bm.verts); bm.to_mesh(me); bm.free(); me.materials.append(dust)
    ob=bpy.data.objects.new(f"d{i}",me); bpy.context.collection.objects.link(ob); c=cs[rng.integers(len(cs))]; p0=c["c"]*rng.uniform(.6,1.05); d=p0-imp_*.35; v=d/np.linalg.norm(d)*rng.uniform(.4,2.1)+rng.normal(0,.25,3); v[1]-=.3; w=rng.normal(0,12,3)
    for f in range(0,NF+1):
        t=max(0,f-T0)/30; q=(1-math.exp(-9*t))/4.4
        ob.location=hc+Vector((p0*(1 if f>=T0 else .2)+v*q+np.array([0,0,-.5*.4*t*t])).tolist()); ob.rotation_euler=(w*q).tolist(); ob.scale=(1,1,1) if f>=T0 else (.01,)*3
        ob.keyframe_insert("location",frame=f); ob.keyframe_insert("rotation_euler",frame=f); ob.keyframe_insert("scale",frame=f)
area((hc[0]+.10,hc[1]+.55,hc[2]+.30),hc,.12,34,(1,.97,.9)); area((hc[0]-.5,hc[1]+.12,hc[2]-.12),hc,.08,12,(1,.03,.012)); area((hc[0]+.45,hc[1]-.2,hc[2]-.35),hc,.16,2.4,(.35,1,.25)); area((hc[0]-.22,hc[1]-.5,hc[2]+.42),hc,.035,5.5,(1,.98,.95))
c=cam((hc[0]-.07,hc[1]-.66,hc[2]-.05),(hc[0]+.004,hc[1],hc[2]+.004),lens=76,dof=.63,fst=3.6)
shoot(s,FR,OUT,lambda f:setattr(c,"location",Vector((hc[0]-.07+.0022*f,hc[1]-.66+.0018*f,hc[2]-.05+.0004*f))))
