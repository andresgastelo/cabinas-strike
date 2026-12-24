import bpy, importlib, os, math
bpy.ops.wm.read_factory_settings(use_empty=True)
mod="bl_ext.user_default.mpfb"
bpy.ops.preferences.addon_enable(module=mod)
HS=importlib.import_module(mod+".services.humanservice").HumanService
TS=importlib.import_module(mod+".services.targetservice").TargetService
macro=TS.get_default_macro_info_dict()
macro.update({"gender":1.0,"age":0.35,"muscle":0.55,"weight":0.45,"height":0.5})
macro["race"]={"asian":0.6,"caucasian":0.2,"african":0.2}
body=HS.create_human(macro_detail_dict=macro)
print("BODY",body.name,body.dimensions[:],len(body.data.vertices),len(body.data.polygons))
rig=HS.add_builtin_rig(body,"game_engine")
print("RIG",rig.name,[b.name for b in rig.data.bones])
base=os.path.join(os.getcwd(),"assets")
skin=os.path.join(base,"skins/young_asian_male/young_asian_male.mhmat")
HS.set_character_skin(skin,body,skin_type="GAMEENGINE")
for rel,typ in [("eyes/low-poly/low-poly.mhclo","Bodyparts"),("hair/short01/short01.mhclo","Clothes"),("clothes/male_casualsuit01/male_casualsuit01.mhclo","Clothes"),("clothes/shoes03/shoes03.mhclo","Clothes")]:
    p=os.path.join(base,rel)
    print("ASSET",rel,os.path.exists(p))
    try:
        o=HS.add_mhclo_asset(p,body,asset_type=typ,subdiv_levels=0,material_type="GAMEENGINE")
        print(" ->",o.name,len(o.data.vertices))
    except Exception as e:
        print(" FAIL",repr(e))
print("OBJECTS",[(o.name,o.type) for o in bpy.data.objects])
# camera front (-Y looking +Y) and side
sc=bpy.context.scene
sc.render.engine='CYCLES'
sc.render.resolution_x=512; sc.render.resolution_y=512
sc.render.film_transparent=False
sc.cycles.samples=16
sc.cycles.device='CPU'
world=bpy.data.worlds.new("W"); sc.world=world; world.use_nodes=True
world.node_tree.nodes["Background"].inputs[0].default_value=(0.25,0.28,0.32,1)
world.node_tree.nodes["Background"].inputs[1].default_value=1.0
def shot(name,loc,rot):
    cam=bpy.data.cameras.new(name); cam.lens=50
    co=bpy.data.objects.new(name,cam); sc.collection.objects.link(co)
    co.location=loc; co.rotation_euler=rot; sc.camera=co
    sun=bpy.data.lights.new("S",'SUN'); sun.energy=3
    so=bpy.data.objects.new("S",sun); sc.collection.objects.link(so)
    so.location=(2,-3,4); so.rotation_euler=(math.radians(50),0,math.radians(30))
    sc.render.filepath=os.path.join(os.getcwd(),name+".png")
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(co); bpy.data.objects.remove(so)
shot("test_front",(0,-3.4,1.0),(math.radians(90),0,0))
shot("test_side",(3.4,0,1.0),(math.radians(90),0,math.radians(90)))
print("DONE")
