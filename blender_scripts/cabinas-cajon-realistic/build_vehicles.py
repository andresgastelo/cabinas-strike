import bpy,os,math,glob
from mathutils import Vector
BASE=r"C:\AI\assets_realistic\vehicles"; OUT=r"C:\Users\andre\Downloads\cabinas-cajon-vehicles-v1"
os.makedirs(os.path.join(OUT,"proof"),exist_ok=True); os.makedirs(os.path.join(OUT,"export"),exist_ok=True)
lengths={"tuktuk_auto_rickshaw":2.6,"taxi_yellow":4.5,"sedan_red":4.5,"minivan":4.8,"bmw_black_sedan":4.7,"microbus_angkot":4.4,"moto":2.1,"bus_city":10.5,"toyota_silver_sedan":4.6}
for slug,L in lengths.items():
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
    bpy.ops.import_scene.gltf(filepath=os.path.join(BASE,slug+".glb"))
    objs=list(bpy.data.objects); pts=[]
    for o in objs:
        if o.type=='MESH': pts+=[o.matrix_world@Vector(c) for c in o.bound_box]
    mn=Vector((min(p[i] for p in pts) for i in range(3))); mx=Vector((max(p[i] for p in pts) for i in range(3)))
    s=L/max(mx[i]-mn[i] for i in range(3))
    for o in objs:
        if o.parent is None: o.scale*=s
    bpy.context.view_layer.update(); pts=[]
    for o in objs:
        if o.type=='MESH': pts+=[o.matrix_world@Vector(c) for c in o.bound_box]
    mn=Vector((min(p[i] for p in pts) for i in range(3))); mx=Vector((max(p[i] for p in pts) for i in range(3))); c=(mn+mx)/2
    for o in objs:
        if o.parent is None: o.location.x+=-c.x; o.location.y+=-c.y; o.location.z+=-mn.z
    bpy.ops.mesh.primitive_plane_add(size=30); g=bpy.context.object; m=bpy.data.materials.new("asphalt"); m.use_nodes=True; m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(0.1,0.105,0.11,1); g.data.materials.append(m)
    sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=48; sc.cycles.device='GPU'; sc.view_settings.view_transform='AgX'; sc.view_settings.exposure=0.7; sc.render.resolution_x=1280; sc.render.resolution_y=720
    w=bpy.data.worlds.new("w"); sc.world=w; w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(0.35,0.42,0.5,1); w.node_tree.nodes["Background"].inputs[1].default_value=0.7
    for loc,e in [((-L,-L,4),800),((L,-L,3),400)]:
        ld=bpy.data.lights.new("L",'AREA'); ld.energy=e; ld.size=5; lo=bpy.data.objects.new("L",ld); lo.location=loc; lo.rotation_euler=(math.radians(55),0,math.radians(-30)); bpy.context.collection.objects.link(lo)
    cam=bpy.data.cameras.new("c"); co=bpy.data.objects.new("c",cam); d=L*1.15; co.location=(d,-d,d*0.45); co.rotation_euler=(Vector((0,0,0.6))-co.location).to_track_quat('-Z','Y').to_euler(); bpy.context.collection.objects.link(co); sc.camera=co
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,"export",slug+".glb"),export_format='GLB')
    sc.render.filepath=os.path.join(OUT,"proof",slug+".png"); bpy.ops.render.render(write_still=True)
    print("VEHICLE",slug)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,"vehicles_v1.blend")); print("VEHICLES_DONE")
