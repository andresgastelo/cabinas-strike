import bpy, importlib, os, math, json, sys
from mathutils import Matrix, Vector

ROOT=os.getcwd()
OUT=os.path.join(ROOT,"out"); CH=os.path.join(OUT,"characters"); PV=os.path.join(OUT,"previews","characters")
os.makedirs(CH,exist_ok=True); os.makedirs(PV,exist_ok=True)
MOD="bl_ext.user_default.mpfb"
bpy.ops.preferences.addon_enable(module=MOD)
HS=importlib.import_module(MOD+".services.humanservice").HumanService
TS=importlib.import_module(MOD+".services.targetservice").TargetService

# name, gender(1=male), age, muscle, weight, height_m, race(asian,cauc,african), skin, hair, outfit, shoes, hat, outfit_tint
ROSTER=[
 ("cholo",1.0,0.42,0.58,0.5,1.68,(0.62,0.18,0.20),"young_asian_male","short02","male_casualsuit03","shoes02","fedora01",(0.85,0.35,0.25)),
 ("chola",0.0,0.42,0.45,0.55,1.58,(0.62,0.18,0.20),"young_asian_female","braid01","female_casualsuit01","shoes01","fedora01",(0.95,0.35,0.65)),
 ("chino",1.0,0.40,0.45,0.42,1.70,(0.92,0.04,0.04),"young_asian_male","short03","male_casualsuit02","shoes04",None,(0.45,0.75,0.85)),
 ("negro",1.0,0.40,0.72,0.55,1.80,(0.05,0.05,0.90),"young_african_male","afro01","male_casualsuit04","shoes05",None,(0.95,0.80,0.30)),
 ("pituco",1.0,0.42,0.45,0.45,1.78,(0.05,0.90,0.05),"young_caucasian_male","short01","male_elegantsuit01","shoes03",None,(0.75,0.80,0.95)),
 ("charapa",0.15,0.38,0.42,0.48,1.72,(0.55,0.25,0.20),"young_asian_female","long01","female_elegantsuit01","shoes06",None,(0.25,0.90,0.75)),
 ("pnp_male",1.0,0.45,0.65,0.55,1.76,(0.55,0.25,0.20),"middleage_asian_male","short04","male_worksuit01","shoes02","toigo_maga_hat",(0.22,0.45,0.28)),
 ("pnp_female",0.0,0.40,0.55,0.45,1.66,(0.55,0.25,0.20),"young_asian_female","ponytail01","female_sportsuit01","shoes02","toigo_maga_hat",(0.22,0.45,0.28)),
 ("civilian_female",0.0,0.40,0.42,0.48,1.64,(0.30,0.55,0.15),"young_caucasian_female","bob01","female_casualsuit02","shoes01",None,(0.90,0.65,0.45)),
 ("vendor_male",1.0,0.52,0.50,0.68,1.66,(0.55,0.25,0.20),"middleage_asian_male","short02","male_casualsuit05","shoes04","jujube_newsboy_cap",(0.95,0.60,0.25)),
]

def find_asset(name):
    for base in ["assets","assets_extra_hats01","assets_extra_shirts01","assets_extra_pants01"]:
        for root,dirs,files in os.walk(os.path.join(ROOT,base)):
            if name+".mhclo" in files:
                return os.path.join(root,name+".mhclo")
    return None

def tint(obj,rgb):
    if rgb is None: return
    for slot in obj.material_slots:
        m=slot.material
        if not m or not m.use_nodes: continue
        for n in m.node_tree.nodes:
            if n.type=='BSDF_PRINCIPLED':
                inp=n.inputs["Base Color"]
                if inp.is_linked:
                    link=inp.links[0]; src=link.from_socket
                    mix=m.node_tree.nodes.new("ShaderNodeMixRGB")
                    mix.blend_type='MULTIPLY'; mix.inputs[0].default_value=1.0
                    mix.inputs[2].default_value=(rgb[0],rgb[1],rgb[2],1)
                    m.node_tree.links.new(src,mix.inputs[1])
                    m.node_tree.links.new(mix.outputs[0],inp)
                else:
                    inp.default_value=(rgb[0],rgb[1],rgb[2],1)

def clean_mesh(obj,ratio,rig=None):
    bpy.context.view_layer.objects.active=obj
    obj.select_set(True)
    had_armature=any(m.type=='ARMATURE' for m in obj.modifiers)
    for mod in list(obj.modifiers):
        if mod.type=='ARMATURE': obj.modifiers.remove(mod)
    # bake shape keys (macro morphs)
    if obj.data.shape_keys:
        try: bpy.ops.object.shape_key_remove(all=True,apply_mix=True)
        except Exception as e: print("shapekey",obj.name,e)
    # remove helper verts not in 'body' group (basemesh only)
    if "body" in obj.vertex_groups:
        import bmesh
        gi=obj.vertex_groups["body"].index
        bm=bmesh.new(); bm.from_mesh(obj.data)
        dl=bm.verts.layers.deform.active
        kill=[v for v in bm.verts if v[dl].get(gi,0)<=0.5]
        if kill and len(kill)<len(bm.verts)*0.6:
            bmesh.ops.delete(bm,geom=kill,context='VERTS')
            bm.to_mesh(obj.data)
        bm.free()
    # apply non-armature modifiers
    for mod in list(obj.modifiers):
        if mod.type=='ARMATURE': continue
        try: bpy.ops.object.modifier_apply(modifier=mod.name)
        except Exception as e: print("modapply",obj.name,mod.name,e); obj.modifiers.remove(mod)
    if ratio<1.0:
        d=obj.modifiers.new("PS2Decimate",'DECIMATE'); d.ratio=ratio; d.use_collapse_triangulate=True
        try: bpy.ops.object.modifier_apply(modifier=d.name)
        except Exception as e: print("decimate",obj.name,e)
    if had_armature and rig is not None:
        am=obj.modifiers.new("Armature",'ARMATURE'); am.object=rig
    obj.select_set(False)

def pose(rig,spec,loc=(0,0,0)):
    for pb in rig.pose.bones:
        pb.rotation_mode='QUATERNION'
        pb.rotation_quaternion=(1,0,0,0); pb.location=(0,0,0)
    for bone,(axis,deg) in spec.items():
        if bone not in rig.pose.bones: continue
        pb=rig.pose.bones[bone]
        ml=rig.data.bones[bone].matrix_local
        rot=Matrix.Rotation(math.radians(deg),4,axis)
        pb.rotation_quaternion=(ml.inverted().to_3x3() @ rot.to_3x3() @ ml.to_3x3()).to_quaternion()
        pb.location=(0,0,0)
    if "pelvis" in rig.pose.bones:
        rig.pose.bones["pelvis"].location=loc

def key(rig,frame):
    for pb in rig.pose.bones:
        pb.keyframe_insert("rotation_quaternion",frame=frame)
    rig.pose.bones["pelvis"].keyframe_insert("location",frame=frame)

def make_actions(rig):
    if not rig.animation_data: rig.animation_data_create()
    def act(name,frames):
        a=bpy.data.actions.new(name); a.use_fake_user=True
        rig.animation_data.action=a
        for f,spec,loc in frames:
            pose(rig,spec,loc); key(rig,f)
        return a
    arms_down={"upperarm_l":('Y',18),"upperarm_r":('Y',-18)}
    act("idle",[(1,dict(arms_down), (0,0,0)),
                (24,{**arms_down,"spine_02":('X',-2),"head":('Z',3)},(0,0,0.008)),
                (48,dict(arms_down),(0,0,0))])
    for name,amp,lean,step in [("walk",26,-4,0.02),("run",48,-14,0.05)]:
        frames=[]
        for i,f in enumerate([1,7,13,19,25]):
            s=math.sin(i*math.pi/2); c=math.cos(i*math.pi/2)
            spec={"thigh_l":('X',-amp*s),"thigh_r":('X',amp*s),
                  "calf_l":('X',max(0,amp*0.9*c)),"calf_r":('X',max(0,-amp*0.9*c)),
                  "upperarm_l":('X',amp*0.7*s),"upperarm_r":('X',-amp*0.7*s),
                  "lowerarm_l":('X',-18),"lowerarm_r":('X',-18),
                  "spine_01":('X',lean),"pelvis":('Z',6*s)}
            frames.append((f,spec,(0,0,step*abs(c))))
        act(name,frames)
    act("shooter",[(1,{"upperarm_l":('X',-72),"upperarm_r":('X',-72),
                        "lowerarm_l":('X',-28),"lowerarm_r":('X',-12),
                        "spine_02":('Z',-8),"head":('Z',6),
                        "thigh_l":('X',-10),"thigh_r":('X',8)},(0,0,-0.02)),
                   (12,{"upperarm_l":('X',-76),"upperarm_r":('X',-76),
                        "lowerarm_l":('X',-30),"lowerarm_r":('X',-14),
                        "spine_02":('Z',-8),"head":('Z',6),
                        "thigh_l":('X',-10),"thigh_r":('X',8)},(0,0,-0.025))])
    act("punch",[(1,{**arms_down,"spine_02":('Z',12)},(0,0,0)),
                 (6,{"upperarm_r":('X',-85),"lowerarm_r":('X',-5),
                     "upperarm_l":('Y',18),"spine_02":('Z',-22)},(0,-0.03,0)),
                 (14,dict(arms_down),(0,0,0))])
    act("death",[(1,dict(arms_down),(0,0,0)),
                 (12,{"spine_01":('X',35),"upperarm_l":('Y',45),"upperarm_r":('Y',-45),
                      "thigh_l":('X',-25),"calf_l":('X',40)},(0,0.05,-0.25)),
                 (24,{"spine_01":('X',78),"neck_01":('X',25),
                      "upperarm_l":('Y',70),"upperarm_r":('Y',-70),
                      "thigh_l":('X',-35),"calf_l":('X',55),
                      "thigh_r":('X',15),"calf_r":('X',30)},(0,0.10,-0.62)),
                 (36,{"spine_01":('X',78),"neck_01":('X',25),
                      "upperarm_l":('Y',70),"upperarm_r":('Y',-70),
                      "thigh_l":('X',-35),"calf_l":('X',55),
                      "thigh_r":('X',15),"calf_r":('X',30)},(0,0.10,-0.62))])
    rig.animation_data.action=bpy.data.actions.get("idle")
    pose(rig,arms_down)

manifest=[]
only=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
for (name,gender,age,muscle,weight,height_m,race,skin,hair,outfit,shoes,hat,tint_rgb) in ROSTER:
    if only and name not in only: continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.preferences.addon_enable(module=MOD)
    macro=TS.get_default_macro_info_dict()
    macro.update({"gender":gender,"age":age,"muscle":muscle,"weight":weight,"height":0.55,
                  "cupsize":0.45,"firmness":0.55})
    macro["race"]={"asian":race[0],"caucasian":race[1],"african":race[2]}
    body=HS.create_human(macro_detail_dict=macro)
    body.name="SK_"+name+"_body"
    rig=HS.add_builtin_rig(body,"game_engine")
    rig.name="SK_"+name
    skin_path=os.path.join(ROOT,"assets","skins",skin,skin+".mhmat")
    HS.set_character_skin(skin_path,body,skin_type="GAMEENGINE")
    used=[skin]
    parts=[(body,0.30)]
    for asset,typ,ratio,tnt in [("low-poly","Bodyparts",1.0,None),
                                ("eyebrow003","Bodyparts",1.0,None),
                                (hair,"Clothes",0.55,None),
                                (outfit,"Clothes",0.45,tint_rgb),
                                (shoes,"Clothes",0.5,None),
                                (hat,"Clothes",0.7,tint_rgb)]:
        if not asset: continue
        p=find_asset(asset)
        if not p: print("MISSING",asset); continue
        try:
            o=HS.add_mhclo_asset(p,body,asset_type=typ,subdiv_levels=0,material_type="GAMEENGINE")
            o.name="SK_"+name+"_"+asset
            tint(o,tnt); parts.append((o,ratio)); used.append(asset)
        except Exception as e:
            print("ASSETFAIL",name,asset,repr(e))
    # scale to target height via armature (meshes parented under it / body)
    bpy.context.view_layer.update()
    zs=[(o.matrix_world @ Vector(c)).z for o,_ in parts for c in o.bound_box]
    cur=max(zs)-min(zs); k=height_m/cur if cur>0 else 1.0
    print("SCALECHK",name,"cur",cur,"k",k,"parents",[(o.name,o.parent.name if o.parent else None,tuple(o.scale)) for o,_ in parts])
    rig.scale=(k,k,k)
    for o,_ in parts:
        if o.parent is None: o.scale=(k,k,k)
    bpy.context.view_layer.update()
    for o,ratio in parts: clean_mesh(o,ratio,rig)
    make_actions(rig)
    tris=sum(len(o.data.polygons) for o,_ in parts)
    texdir=os.path.join(OUT,"tex_"+name); os.makedirs(texdir,exist_ok=True)
    for img in bpy.data.images:
        if max(img.size)>512:
            sc_=512/max(img.size); img.scale(max(1,int(img.size[0]*sc_)),max(1,int(img.size[1]*sc_)))
        try:
            img.filepath_raw=os.path.join(texdir,os.path.splitext(img.name)[0]+".png")
            img.file_format='PNG'; img.save(); img.pack()
        except Exception as e: print("texsave",img.name,e)
    # portrait
    sc=bpy.context.scene
    sc.render.engine='CYCLES'; sc.cycles.samples=12; sc.cycles.device='CPU'
    sc.cycles.use_denoising=True
    sc.render.resolution_x=512; sc.render.resolution_y=512
    sc.view_settings.view_transform='Standard'
    world=bpy.data.worlds.new("W"); sc.world=world; world.use_nodes=True
    world.node_tree.nodes["Background"].inputs[0].default_value=(0.16,0.20,0.26,1)
    world.node_tree.nodes["Background"].inputs[1].default_value=1.1
    # ground shadow catcher
    bpy.ops.mesh.primitive_plane_add(size=6,location=(0,0,0))
    ground=bpy.context.active_object; ground.is_shadow_catcher=True
    cam=bpy.data.cameras.new("cam"); cam.lens=50
    co=bpy.data.objects.new("cam",cam); sc.collection.objects.link(co)
    co.location=(0,-3.15,height_m*0.52); co.rotation_euler=(math.radians(90),0,0)
    sc.camera=co
    for loc,energy,rot in [((2.2,-3,3.2),3.2,(math.radians(55),0,math.radians(35))),
                           ((-2.5,-2,2),1.2,(math.radians(65),0,math.radians(-40)))]:
        sun=bpy.data.lights.new("S",'SUN'); sun.energy=energy
        so=bpy.data.objects.new("S",sun); sc.collection.objects.link(so)
        so.location=loc; so.rotation_euler=rot
    sc.render.filepath=os.path.join(PV,name+".png")
    bpy.ops.render.render(write_still=True)
    # remove render helpers, reset pose for export
    for o in list(bpy.data.objects):
        if o.type in ('CAMERA','LIGHT') or o==ground:
            bpy.data.objects.remove(o,do_unlink=True)
    pose(rig,{})
    for o in bpy.data.objects: o.select_set(True)
    bpy.context.view_layer.objects.active=rig
    fbx=os.path.join(CH,"SK_"+name+".fbx")
    bpy.ops.export_scene.fbx(filepath=fbx,use_selection=True,apply_unit_scale=True,
        apply_scale_options='FBX_SCALE_ALL',axis_forward='-Z',axis_up='Y',
        bake_anim=True,bake_anim_use_all_actions=True,bake_anim_use_nla_strips=False,
        add_leaf_bones=False,path_mode='COPY',embed_textures=True,
        mesh_smooth_type='FACE',use_mesh_modifiers=True)
    manifest.append({"name":name,"fbx":os.path.basename(fbx),"portrait":name+".png",
                     "height_m":height_m,"polygons":tris,"assets":used,
                     "bones":[b.name for b in rig.data.bones],
                     "actions":[a.name for a in bpy.data.actions]})
    print("CHAR_DONE",name,"polys",tris,"fbx",os.path.getsize(fbx))
    for a in list(bpy.data.actions): bpy.data.actions.remove(a)

with open(os.path.join(OUT,"manifest.json"),"w") as f: json.dump(manifest,f,indent=2)
print("ALL_DONE",len(manifest))
