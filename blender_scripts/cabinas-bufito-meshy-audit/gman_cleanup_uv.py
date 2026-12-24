import bpy, os, json, math
SRC=r"C:\AI\meshy_audit\extracted\Meshy_AI_assets_20261223_172731\Meshy_AI_The_Azure_Eyed_Envoy_20261223_generate_c850b5ff\Meshy_AI_The_Azure_Eyed_Envoy_20261223_generate.glb"
OUT=r"C:\AI\meshy_audit\gman_uv_test"; os.makedirs(OUT,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
objs=[o for o in bpy.context.scene.objects if o.type=='MESH']
print("MESHES",len(objs))
bpy.ops.object.select_all(action='DESELECT')
for o in objs: o.select_set(True)
bpy.context.view_layer.objects.active=objs[0]
if len(objs)>1: bpy.ops.object.join()
o=bpy.context.view_layer.objects.active; o.name="GMan_keeper"
before=len(o.data.polygons)
# cleanup
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=0.0001)
bpy.ops.mesh.delete_loose(use_verts=True,use_edges=True,use_faces=False)
bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.object.mode_set(mode='OBJECT')
# normalize height 1.78, feet z=0, center x/y
import mathutils
corners=[o.matrix_world @ mathutils.Vector(c) for c in o.bound_box]
mn=[min(c[i] for c in corners) for i in range(3)]; mx=[max(c[i] for c in corners) for i in range(3)]
h=mx[2]-mn[2]; s=1.78/h if h else 1
o.scale=(o.scale[0]*s,o.scale[1]*s,o.scale[2]*s)
bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
corners=[o.matrix_world @ mathutils.Vector(c) for c in o.bound_box]
mn=[min(c[i] for c in corners) for i in range(3)]; mx=[max(c[i] for c in corners) for i in range(3)]
o.location.x-=(mn[0]+mx[0])/2; o.location.y-=(mn[1]+mx[1])/2; o.location.z-=mn[2]
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
# UV smart project
if not o.data.uv_layers: o.data.uv_layers.new(name="UVMap")
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=1.15192, island_margin=0.003, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
bpy.ops.object.mode_set(mode='OBJECT')
uv=o.data.uv_layers.active.data
us=[d.uv.x for d in uv]; vs=[d.uv.y for d in uv]
stats={"before_polys":before,"after_polys":len(o.data.polygons),"verts":len(o.data.vertices),"uv_loops":len(uv),"u_min":min(us),"u_max":max(us),"v_min":min(vs),"v_max":max(vs),"height_m":1.78}
# checker material
mat=bpy.data.materials.new("UV_Checker"); mat.use_nodes=True
nt=mat.node_tree; bsdf=nt.nodes["Principled BSDF"]
tex=nt.nodes.new("ShaderNodeTexChecker"); tex.inputs["Scale"].default_value=24
tex.inputs["Color1"].default_value=(0.05,0.35,0.55,1); tex.inputs["Color2"].default_value=(0.85,0.85,0.8,1)
tc=nt.nodes.new("ShaderNodeTexCoord")
nt.links.new(tc.outputs["UV"],tex.inputs["Vector"]); nt.links.new(tex.outputs["Color"],bsdf.inputs["Base Color"])
o.data.materials.clear(); o.data.materials.append(mat)
# ground, lights, camera
bpy.ops.mesh.primitive_plane_add(size=4,location=(0,0,0))
g=bpy.context.view_layer.objects.active
gm=bpy.data.materials.new("Ground"); gm.use_nodes=True; gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(0.18,0.18,0.18,1); g.data.materials.append(gm)
for loc,energy in [((2,-3,3),800),((-2,-2,2),400)]:
    bpy.ops.object.light_add(type='AREA',location=loc); l=bpy.context.view_layer.objects.active; l.data.energy=energy; l.rotation_euler=(math.radians(60),0,math.radians(30))
sc=bpy.context.scene; sc.render.engine='BLENDER_WORKBENCH'; sc.display.shading.light='STUDIO'; sc.display.shading.color_type='TEXTURE'
sc.render.resolution_x=800; sc.render.resolution_y=1000; sc.view_settings.view_transform='AgX'
bpy.ops.object.camera_add(); cam=bpy.context.view_layer.objects.active; sc.camera=cam; cam.data.lens=50
def shot(name,loc):
    cam.location=loc
    d=mathutils.Vector((0,0,0.9))-cam.location; cam.rotation_euler=d.to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=os.path.join(OUT,name); bpy.ops.render.render(write_still=True)
shot("gman_uv_front.png",(0,-3.4,1.0)); shot("gman_uv_34.png",(2.2,-2.6,1.2)); shot("gman_uv_back.png",(0,3.4,1.0))
# export without ground: select only gman
bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,"gman_keeper_uv.glb"),export_format='GLB',use_selection=True,export_apply=True)
open(os.path.join(OUT,"stats.json"),"w").write(json.dumps(stats,indent=2))
print("GMAN_UV_DONE",stats)
