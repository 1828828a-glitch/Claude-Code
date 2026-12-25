# CG-4 墓碑像を場所ごとに同じ位置で立たせる。 -- WxH spp 0 out threads hdri yaw preset crystal(0/1) envk
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"
import sys; sys.path.insert(0,ROOT+"tools")
from blc import *
import numpy as np
W,H,SPP,FR,OUT,TH,x=args(); hd,yaw,pre,cr,ek=x[0],float(x[1]),x[2],int(x[3]),float(x[4]); plate=len(x)>5 and x[5]=="plate"
s=reset(W,H,SPP,TH); r=2*math.pi*(-.25-yaw/360); env(hd,ek,r,ek if plate else 0); view('AgX - Base Contrast'); cy=s.cycles; cy.max_bounces=8; cy.transmission_bounces=8; cy.sample_clamp_indirect=10; s.render.film_transparent=not plate
z=np.load(SC+"cg/transi.npz"); V=z["V"]; V=np.stack([V[:,0],-V[:,2],V[:,1]],1); F=z["F"]; hz=np.load(SC+"cg/heart.npz"); keep=np.ones(len(F),bool); keep[hz["faces"]]=False
F2=F[keep]; u,inv=np.unique(F2,return_inverse=True); st=stone_mat(scale=300,bump=.3); o=mesh("st",V[u],inv.reshape(-1,3),st,True)
import bmesh
bm=bmesh.new(); bm.from_mesh(o.data); be=[e for e in bm.edges if e.is_boundary]; bmesh.ops.holes_fill(bm,edges=be,sides=0); bm.to_mesh(o.data); bm.free(); [setattr(p,"use_smooth",True) for p in o.data.polygons]
hc=Vector(hz["c"].tolist())
if cr:
    cs=np.load(SC+"cg/cr_heart.npy",allow_pickle=True); cm=crystal_mat()
    for i,c in enumerate(cs): ob=mesh(f"c{i}",c["v"],c["f"],cm); ob.location=hc+Vector(c["c"].tolist())+Vector((0,0,-.004))
    e=mesh("core",np.array([[-1,0,0],[1,0,0],[0,-1,0],[0,1,0],[0,0,-1],[0,0,1]])*.016,[[0,2,5],[2,1,5],[1,3,5],[3,0,5],[2,0,4],[1,2,4],[3,1,4],[0,3,4]],emis((1,.93,.8),260)); e.location=hc
    d=bpy.data.lights.new("p",'POINT'); d.energy=9; d.color=(1,.9,.74); d.shadow_soft_size=.03; l=bpy.data.objects.new("p",d); bpy.context.collection.objects.link(l); l.location=hc+Vector((-.05,-.07,.02))
pl=mesh("floor",[[-9,-9,-1],[9,-9,-1],[9,9,-1],[-9,9,-1]],[[0,1,2,3]],mat("fl",Base_Color=(.3,.3,.3),Roughness=.8)); pl.is_shadow_catcher=True
# 近づいてくる像。カメラは引きの部屋（W）のまま動かず、像だけがコマごとに前へ出て、顔をこちらへ向けていく
NF=float(x[6]) if len(x)>6 else 27.
cam((0,-3.7,.62),(0,0,.02),lens=26)
def cb(f):
    u=f/NF; q=1-(1-u)**1.12; e=max(0.,(u-.45)/.55); y=-3.17*q
    o.matrix_world=Matrix.Translation((.03+.02*e,y,-.03*e))@Matrix.Rotation(math.radians(15*e),4,'X')@Matrix.Rotation(math.radians(-47*min(1,u*1.35)),4,'Z')
    for l in [z for z in bpy.data.objects if z.name=="fill"]: l.location=(-.9,y-.5,.9)
d=bpy.data.lights.new("fill",'AREA'); d.energy=5; d.size=.8; d.color=(.92,.96,1); fl=bpy.data.objects.new("fill",d); bpy.context.collection.objects.link(fl)
shoot(s,FR,OUT,cb)
