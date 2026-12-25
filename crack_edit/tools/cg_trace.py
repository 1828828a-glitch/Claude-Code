# CG-9 像が立っていた跡。床の埃に台座の形が抜け、結晶のくずが残る。 -- WxH spp 0 out threads
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"
import sys; sys.path.insert(0,ROOT+"tools")
from blc import *
import numpy as np, bmesh
from mathutils.geometry import convex_hull_2d
W,H,SPP,FR,OUT,TH,_=args()
s=reset(W,H,SPP,TH); env("bank_vault",.10,0.); view('AgX - Medium High Contrast',exp=.1); cy=s.cycles; cy.max_bounces=8; cy.transmission_bounces=8; cy.sample_clamp_indirect=8; cy.adaptive_threshold=.02
z=np.load(SC+"cg/transi.npz"); V=z["V"]; B=V[V[:,1]<V[:,1].min()+.05]; P=np.stack([B[:,0],-B[:,2]],1); hu=P[convex_hull_2d([Vector(p) for p in P.tolist()])]; ce=(hu.min(0)+hu.max(0))/2
r=np.random.default_rng(9)
def fb(n,sc,oc,sd):
    """滑らかな雑音（周波数領域で作る）"""
    q=np.random.default_rng(sd); f=np.fft.fftfreq(n)*n; k=np.hypot(*np.meshgrid(f,f)); a=np.fft.fft2(q.normal(size=(n,n)))*np.where(k<sc,0 if sc>1 else 1,1)/np.maximum(k,1)**oc; o=np.real(np.fft.ifft2(a)); return (o-o.mean())/o.std()
n=1350; L=2.0; xs=np.linspace(-L/2,L/2,n); X,Y=np.meshgrid(xs+ce[0],xs*1.25+ce[1]+.12)
# 台座の外形までの符号つき距離
d=np.full((n,n),1e9); ins=np.zeros((n,n),bool); m=len(hu)
for i in range(m):
    a,b=hu[i],hu[(i+1)%m]; e=b-a; w=np.stack([X-a[0],Y-a[1]],-1); t=np.clip((w@e)/(e@e),0,1); d=np.minimum(d,np.hypot(w[...,0]-t*e[0],w[...,1]-t*e[1])); c=((a[1]>Y)!=(b[1]>Y))&(X<(b[0]-a[0])*(Y-a[1])/(b[1]-a[1]+1e-12)+a[0]); ins^=c
sd=np.where(ins,-d,d); n1,n2,n3=fb(n,1,1.7,1),fb(n,12,1.1,2),fb(n,60,.6,3)
sd=sd+.0011*n2+.00028*n3; q=np.clip(sd/.0045,0,1); q=q*q*(3-2*q); rim=np.exp(-((sd-.0075)/.0058)**2)*(sd>0)*np.clip(.75+.42*fb(n,5,1.3,7)+.25*n2,0,2)
sw=np.exp(-((np.sin(X*7+n1*.9)+n2*.2)/.5)**2)*.25                            # 引きずった筋
dust=np.clip(q*(.60+.15*n1+.09*n2+.045*n3-sw*.9)+.42*rim+.05*np.clip(n2,0,3),0,1.); h=q*(.0010+.00025*n2+.00006*n3)+rim*.0021
v=np.stack([X,Y,h-1],-1).reshape(-1,3); I=np.arange(n*n).reshape(n,n); f=np.stack([I[:-1,:-1],I[:-1,1:],I[1:,1:],I[1:,:-1]],-1).reshape(-1,4)
me=bpy.data.meshes.new("fl"); me.vertices.add(len(v)); me.vertices.foreach_set("co",v.ravel()); me.loops.add(f.size); me.loops.foreach_set("vertex_index",f.ravel()); me.polygons.add(len(f)); me.polygons.foreach_set("loop_start",np.arange(0,f.size,4)); me.polygons.foreach_set("loop_total",np.full(len(f),4)); me.polygons.foreach_set("use_smooth",np.ones(len(f),bool)); me.update(calc_edges=True)
at=me.attributes.new("dust",'FLOAT','POINT'); at.data.foreach_set("value",dust.astype(np.float32).ravel()); ob=bpy.data.objects.new("fl",me); bpy.context.collection.objects.link(ob)
M=bpy.data.materials.new("fl"); M.use_nodes=True; T=M.node_tree; b=T.nodes["Principled BSDF"]; N=T.nodes.new; K=T.links.new
g=N("ShaderNodeNewGeometry"); mp=N("ShaderNodeMapping"); mp.inputs["Scale"].default_value=(.62,.62,1); K(g.outputs["Position"],mp.inputs[0]); im=N("ShaderNodeTexImage"); im.image=bpy.data.images.load(SC+"tex/cracked_concrete_02_Diffuse.jpg"); K(mp.outputs[0],im.inputs[0]); di=N("ShaderNodeTexImage"); di.image=bpy.data.images.load(SC+"tex/cracked_concrete_02_Displacement.jpg"); di.image.colorspace_settings.name="Non-Color"; K(mp.outputs[0],di.inputs[0])
A=N("ShaderNodeAttribute"); A.attribute_name="dust"; hs=N("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value=.35; hs.inputs["Value"].default_value=.42; K(im.outputs[0],hs.inputs["Color"])
mx=N("ShaderNodeMixRGB"); K(A.outputs["Fac"],mx.inputs[0]); K(hs.outputs[0],mx.inputs[1]); mx.inputs[2].default_value=(.40,.40,.385,1); K(mx.outputs[0],b.inputs["Base Color"]); b.inputs["Roughness"].default_value=.78
nz=N("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value=1700; nz.inputs["Detail"].default_value=5; K(g.outputs["Position"],nz.inputs["Vector"]); b1=N("ShaderNodeBump"); b1.inputs["Strength"].default_value=.5; b1.inputs["Distance"].default_value=.010; K(di.outputs[0],b1.inputs["Height"]); b2=N("ShaderNodeBump"); b2.inputs["Strength"].default_value=.35; b2.inputs["Distance"].default_value=.0004; K(nz.outputs[0],b2.inputs["Height"]); K(b1.outputs[0],b2.inputs["Normal"]); K(b2.outputs[0],b.inputs["Normal"]); me.materials.append(M)
# 結晶のくず
cs=np.load(SC+"cg/cr_heart.npy",allow_pickle=True); cm=crystal_mat(r=.04,scale=420,bump=.2); cd=mat("cd",Base_Color=(1,1,.98),Roughness=.3,Specular_IOR_Level=1.)
def hat(x,y): i=int(np.clip((y-ce[1]-.12)/(L*1.25)+.5,0,1)*(n-1)); j=int(np.clip((x-ce[0])/L+.5,0,1)*(n-1)); return h[i,j]-1
for i in range(74):
    c=cs[r.integers(len(cs))]; k=float(np.clip(r.lognormal(-1.75,.62),.05,.62)); a=r.uniform(0,2*np.pi); q_=r.gamma(1.7,.055); x,y=ce[0]+.02+q_*math.cos(a),ce[1]-.02+q_*.8*math.sin(a); R_=Euler(tuple(r.uniform(0,6.3,3))).to_matrix(); vv=np.array(c["v"])*k@np.array(R_).T; vv[:,2]-=np.quantile(vv[:,2],.10); o=mesh(f"c{i}",vv,c["f"],cm); o.location=(x,y,hat(x,y))
for i in range(520):
    t=r.normal(size=(7,3)); t=t/np.linalg.norm(t,axis=1)[:,None]*r.lognormal(-6.55,.45); a=r.uniform(0,2*np.pi); q_=r.gamma(1.5,.085); x,y=ce[0]+.02+q_*math.cos(a),ce[1]-.02+q_*.85*math.sin(a); m2=bpy.data.meshes.new(f"d{i}"); bm=bmesh.new(); [bm.verts.new(u) for u in t.tolist()]; bmesh.ops.convex_hull(bm,input=bm.verts); bm.to_mesh(m2); bm.free(); m2.materials.append(cd); o=bpy.data.objects.new(f"d{i}",m2); bpy.context.collection.objects.link(o); o.location=(x,y,hat(x,y)+.0006)
tg=(ce[0],ce[1],-1); area((ce[0]-1.5,ce[1]+1.5,-.55),tg,.35,58,(1,1,1)); area((ce[0]+1.6,ce[1]+.5,-.72),tg,.18,13,(1,1,1)); area((ce[0]-.2,ce[1]+.4,.9),tg,1.6,5,(1,1,1))
cam((ce[0]+.03,ce[1]-1.05,-.40),(ce[0],ce[1]-.012,-1),lens=46,dof=1.2,fst=5.6)
shoot(s,FR,OUT)
