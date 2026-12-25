# CG-1 結晶の大写し：回転して、内側から砕けてカメラへ飛ぶ
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"
import sys; sys.path.insert(0,ROOT+"tools")
from blc import *
import numpy as np
W,H,SPP,FR,OUT,TH,_=args()
s=reset(W,H,SPP,TH); env("sepulchral_chapel_rotunda",.75,.6); view(exp=.2); cy=s.cycles; cy.max_bounces=7; cy.transmission_bounces=7; cy.glossy_bounces=4; cy.caustics_reflective=False; cy.adaptive_threshold=.05; cy.sample_clamp_indirect=14
s.render.use_motion_blur=True; s.render.motion_blur_shutter=.5
cs=np.load(SC+"cg/cr_big.npy",allow_pickle=True); cm=crystal_mat(r=.03,scale=9,bump=.22,tint=(.99,.975,.90)); rng=np.random.default_rng(8); T0=20; NF=56; imp_=np.array([.1,-.6,.2])
for i,c in enumerate(cs):
    ob=mesh(f"c{i}",c["v"],c["f"],cm); d=c["c"]-imp_*.4; L=np.linalg.norm(d)+1e-6; sz=c["vol"]**(1/3); v=d/L*rng.uniform(5,13)*(.3/(sz+.14))+rng.normal(0,.8,3); v[1]-=3.4*rng.uniform(.2,1.5); w=rng.normal(0,6,3)*(.3/(sz+.15))
    for f in range(0,NF+1):
        t=max(0,f-T0)/30; k=4.2; q=(1-math.exp(-k*t*1.6))/k*.62+t*.05; a=.55+.018*min(f,T0)+.004*max(0,f-T0); R=Euler((.18,.12*math.sin(f*.05),a)).to_matrix(); p=R@Vector((c["c"]+(d/L*.012*max(0,min(f,T0)-T0+5)/5 if f>T0-5 else 0)).tolist())+R@Vector((v*q).tolist())
        ob.location=p; ob.rotation_euler=(R@Euler((w*q).tolist()).to_matrix()).to_euler(); ob.keyframe_insert("location",frame=f); ob.keyframe_insert("rotation_euler",frame=f)
area((1.5,4,3),(0,0,0),.9,1500,(1,.97,.92)); area((-4,1.2,-.6),(0,0,0),.5,520,(1,.03,.012)); area((3.8,-.6,-2.2),(0,0,0),.8,180,(.34,1,.22)); area((-.8,-3.2,3.2),(0,0,0),.12,170,(1,1,1)); area((3,2,.2),(0,0,0),.4,240,(.5,.12,1))
c=cam((0,-5.6,.25),(0,0,0),lens=60,dof=4.9,fst=1.6)
shoot(s,FR,OUT,lambda f:setattr(c,"location",Vector((.012*f-.3,-5.7+.014*f,.25))))
