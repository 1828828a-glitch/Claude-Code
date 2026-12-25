# CG-4 墓碑像を場所ごとに同じ位置で立たせる。 -- WxH spp 0 out threads hdri yaw preset crystal(0/1) envk
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"
import sys; sys.path.insert(0,ROOT+"tools")
from blc import *
import numpy as np
W,H,SPP,FR,OUT,TH,x=args(); hd,yaw,pre,cr,ek=x[0],float(x[1]),x[2],int(x[3]),float(x[4]); gone=len(pre)>1; pre=pre[0]; plate=len(x)>5 and x[5]=="plate"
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
P={"W":((0,-3.7,.62),(0,0,.02),26),"M":((-.35,-1.75,.05),(.05,0,.5),30),"L":((.25,-1.5,-.75),(.03,0,.35),24),"C":((-.42,-.92,.62),(.05,-.02,.70),50),"S":((-.36,-.62,.55),(-.045,.05,.56),70),"E":((0,-3.7,.62),(0,0,.02),26),"H":((hc[0]-.02,hc[1]-.95,hc[2]-.1),(hc[0]-.05,0,hc[2]-.09),85)}[pre]
o.rotation_euler=(0,0,0)
if gone or pre=='E':
    for q in bpy.context.scene.objects:
        if q.type=='MESH': q.hide_render=True
cam(P[0],P[1],lens=P[2])
shoot(s,FR,OUT)
