"""Blender で描くスクリプトの共通部分。画面の設定、光、カメラ、材質、引数の読み取り"""
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+"/"
import bpy, math, sys, os
from mathutils import Vector, Matrix, Euler
SC=ROOT
def reset(w=960,h=540,spp=48,threads=0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene; s.render.engine='CYCLES'; c=s.cycles; c.device='CPU'
    c.samples=spp; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.use_adaptive_sampling=True; c.adaptive_threshold=0.03
    s.render.resolution_x=w; s.render.resolution_y=h; s.render.resolution_percentage=100
    s.render.image_settings.file_format='PNG'; s.render.image_settings.color_mode='RGBA'; s.render.film_transparent=False
    s.view_settings.view_transform='AgX'; s.view_settings.look='None'
    if threads: s.render.threads_mode='FIXED'; s.render.threads=threads
    s.render.use_persistent_data=True
    wd=bpy.data.worlds.new("w"); s.world=wd; wd.use_nodes=True
    return s
def bg(col=(0,0,0),k=0):
    n=bpy.context.scene.world.node_tree.nodes.get("Background"); n.inputs[0].default_value=(*col,1); n.inputs[1].default_value=k
def imp(name,size=2.0,rot=(0,0,0)):
    p=SC+"scans/m/"+name
    if p.endswith(".obj"): bpy.ops.wm.obj_import(filepath=p)
    else: bpy.ops.wm.stl_import(filepath=p)
    o=bpy.context.selected_objects[0]; me=o.data
    me.transform(Matrix(o.matrix_world)); o.matrix_world=Matrix.Identity(4)
    me.transform(Euler(rot).to_matrix().to_4x4())
    xs=[v.co for v in me.vertices]; lo=Vector((min(v[i] for v in xs) for i in range(3))); hi=Vector((max(v[i] for v in xs) for i in range(3)))
    k=size/max(hi-lo); me.transform(Matrix.Scale(k,4)@Matrix.Translation(-(lo+hi)/2)); me.update()
    for p_ in me.polygons: p_.use_smooth=True
    return o
def cam(loc,look=(0,0,0),lens=50,dof=None,fst=2.0,roll=0):
    d=bpy.data.cameras.new("c"); o=bpy.data.objects.new("c",d); bpy.context.collection.objects.link(o); d.lens=lens
    o.location=loc; q=(Vector(look)-Vector(loc)).to_track_quat('-Z','Y'); o.rotation_euler=(q.to_matrix()@Matrix.Rotation(roll,3,'Z')).to_euler()
    if dof: d.dof.use_dof=True; d.dof.focus_distance=dof; d.dof.aperture_fstop=fst
    bpy.context.scene.camera=o; return o
def area(loc,look,size,power,col=(1,1,1),sy=None):
    d=bpy.data.lights.new("a",'AREA'); d.energy=power; d.color=col; d.size=size
    if sy: d.shape='RECTANGLE'; d.size_y=sy
    o=bpy.data.objects.new("a",d); bpy.context.collection.objects.link(o); o.location=loc
    o.rotation_euler=(Vector(look)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return o
def mat(name,**k):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes["Principled BSDF"]
    for a,v in k.items():
        a=a.replace("_"," "); b.inputs[a].default_value=v if not isinstance(v,tuple) or len(v)!=3 else ((*v,1) if b.inputs[a].type=='RGBA' else v)
    return m
def render(fn):
    s=bpy.context.scene; s.render.filepath=fn; bpy.ops.render.render(write_still=True)
def env(hdr,k=1.0,rot=0.0,camk=0.0,camcol=(0,0,0),sat=1.0):
    """HDRIを反射と屈折だけに使う。カメラから直接見える背景は camk 倍（0なら黒）"""
    w=bpy.context.scene.world; t=w.node_tree; t.nodes.clear(); N=t.nodes.new; L=t.links.new
    tc=N("ShaderNodeTexCoord"); mp=N("ShaderNodeMapping"); mp.inputs["Rotation"].default_value=(0,0,rot); L(tc.outputs["Generated"],mp.inputs["Vector"])
    e=N("ShaderNodeTexEnvironment"); e.image=bpy.data.images.load(SC+"hdri/"+hdr+".hdr"); L(mp.outputs[0],e.inputs["Vector"])
    hs=N("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value=sat; L(e.outputs[0],hs.inputs["Color"])
    b1=N("ShaderNodeBackground"); b1.inputs[1].default_value=k; L(hs.outputs[0],b1.inputs[0]); b2=N("ShaderNodeBackground"); b2.inputs[1].default_value=camk if camk else 1.0
    if camk: L(hs.outputs[0],b2.inputs[0])
    else: b2.inputs[0].default_value=(*camcol,1)
    lp=N("ShaderNodeLightPath"); mx=N("ShaderNodeMixShader"); L(lp.outputs["Is Camera Ray"],mx.inputs[0]); L(b1.outputs[0],mx.inputs[1]); L(b2.outputs[0],mx.inputs[2]); o=N("ShaderNodeOutputWorld"); L(mx.outputs[0],o.inputs[0])
def view(look='AgX - High Contrast',exp=0.0):
    v=bpy.context.scene.view_settings; v.look=look; v.exposure=exp
def stone_mat(base=(.52,.49,.44),dark=(.05,.04,.035),lo=.44,hi=.54,bump=.35,scale=420,rough=.52):
    m=bpy.data.materials.new("stone"); m.use_nodes=True; t=m.node_tree; b=t.nodes["Principled BSDF"]; N=t.nodes.new; L=t.links.new
    g=N("ShaderNodeNewGeometry"); cr=N("ShaderNodeValToRGB"); cr.color_ramp.elements[0].position=lo; cr.color_ramp.elements[1].position=hi; cr.color_ramp.elements[0].color=(*dark,1); cr.color_ramp.elements[1].color=(*base,1); L(g.outputs["Pointiness"],cr.inputs[0])
    tc=N("ShaderNodeTexCoord"); n1=N("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value=scale*.09; n1.inputs["Detail"].default_value=9; L(tc.outputs["Object"],n1.inputs["Vector"])
    r2=N("ShaderNodeValToRGB"); r2.color_ramp.elements[0].position=.3; r2.color_ramp.elements[1].position=.62; r2.color_ramp.elements[0].color=(.35,.33,.3,1); L(n1.outputs[0],r2.inputs[0])
    mx=N("ShaderNodeMixRGB"); mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=1; L(cr.outputs[0],mx.inputs[1]); L(r2.outputs[0],mx.inputs[2]); L(mx.outputs[0],b.inputs["Base Color"])
    n2=N("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value=scale; n2.inputs["Detail"].default_value=6; L(tc.outputs["Object"],n2.inputs["Vector"]); bp=N("ShaderNodeBump"); bp.inputs["Strength"].default_value=bump; bp.inputs["Distance"].default_value=.5/scale; L(n2.outputs[0],bp.inputs["Height"]); L(bp.outputs[0],b.inputs["Normal"]); b.inputs["Roughness"].default_value=rough
    return m
def crystal_mat(tint=(.98,.97,.9),r=.05,scale=160,ior=1.62,bump=.25):
    m=bpy.data.materials.new("cry"); m.use_nodes=True; t=m.node_tree; b=t.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value=(*tint,1); b.inputs["Transmission Weight"].default_value=.95; b.inputs["Roughness"].default_value=r; b.inputs["IOR"].default_value=ior
    n=t.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value=scale; n.inputs["Detail"].default_value=4; tc=t.nodes.new("ShaderNodeTexCoord"); t.links.new(tc.outputs["Object"],n.inputs["Vector"]); bp=t.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value=bump; bp.inputs["Distance"].default_value=.16/scale; t.links.new(n.outputs[0],bp.inputs["Height"]); t.links.new(bp.outputs[0],b.inputs["Normal"])
    return m
def emis(col,k):
    m=bpy.data.materials.new("em"); m.use_nodes=True; b=m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value=(0,0,0,1); b.inputs["Emission Color"].default_value=(*col,1); b.inputs["Emission Strength"].default_value=k; return m
def mesh(name,v,f,m=None,smooth=False):
    me=bpy.data.meshes.new(name); me.from_pydata(v.tolist() if hasattr(v,"tolist") else v,[],f.tolist() if hasattr(f,"tolist") else f)
    if smooth: me.polygons.foreach_set("use_smooth",[True]*len(me.polygons))
    me.update(); o=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(o)
    if m: me.materials.append(m)
    return o
def args():
    a=sys.argv[sys.argv.index("--")+1:]; w,h=[int(x) for x in a[0].split("x")]; fr=[]
    for p in a[2].split(","):
        if ":" in p: x=[int(y) for y in p.split(":")]; fr+=list(range(x[0],x[1],x[2] if len(x)>2 else 1))
        else: fr.append(int(p))
    o=a[3] if os.path.isabs(a[3]) else SC+a[3]; os.makedirs(os.path.dirname(o),exist_ok=True)      # 出力は crack_edit からの相対で書ける
    return w,h,int(a[1]),fr,o,(int(a[4]) if len(a)>4 else 0),a[5:]
def shoot(s,fr,out,cb=None):
    import time
    for f in fr:
        fn=out%f
        if os.path.exists(fn) and os.path.getsize(fn)>1000: continue
        t=time.time(); s.frame_set(f)
        if cb: cb(f)
        render(fn); print(f"FRAME {fn.split('/')[-1]} {time.time()-t:.1f}s",flush=True)
