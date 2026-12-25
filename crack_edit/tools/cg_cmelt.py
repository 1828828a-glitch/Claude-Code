# CG-1c 結晶が下から焼かれて溶け、泡立ち、消える
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"
import sys; sys.path.insert(0,ROOT+"tools")
from blc import *
import numpy as np
W,H,SPP,FR,OUT,TH,_=args(); s=reset(W,H,SPP,TH); env("sepulchral_chapel_rotunda",.55,2.2); view('AgX - High Contrast',.25); cy=s.cycles; cy.max_bounces=9; cy.transmission_bounces=9; cy.sample_clamp_indirect=10
cm=crystal_mat(r=.035,scale=9,bump=.10,tint=(1,.96,.84)); fl=mat("fl",Base_Color=(.012,.010,.011),Roughness=.30,Specular_IOR_Level=.12); mesh("floor",[[-20,-20,-1.02],[20,-20,-1.02],[20,20,-1.02],[-20,20,-1.02]],[[0,1,2,3]],fl)
area((1.2,3.6,2.2),(0,0,-.5),.7,560,(1,.96,.9)); area((-3.4,.8,.1),(0,0,-.5),.4,300,(1,.05,.015)); area((3.2,-1.2,1.0),(0,0,-.6),.4,70,(.38,1,.28)); u=area((0,.2,-1.0),(0,.2,5),1.4,130,(1,.36,.06)); u.visible_camera=False
c=cam((0,-4.4,.35),(0,0,-.42),lens=60,dof=4.1,fst=1.8); cur=[None]
def cb(f):
    if cur[0]: d=cur[0].data; bpy.data.objects.remove(cur[0]); bpy.data.meshes.remove(d)
    z=np.load(SC+f"cg/cm/{f:03d}.npz"); cur[0]=mesh("m",z["v"],z["f"],cm,f>5); c.location=Vector((.3-.02*f,-4.4+.02*f,.35-.004*f))
shoot(s,FR,OUT,cb)
