import bpy, os, math, sys
ROOT=os.path.expanduser('~/workspace/.cabinas_chars_build/out')
NEW=os.path.expanduser('~/workspace/assets_src')
NAMES=['cholo','chola','chino','negro','pituco','charapa','pnp_male','pnp_female','civilian_female','vendor_male','gordon','gman','papa_leon','alan_garcia','keiko']
BASE={'gordon':'pituco','gman':'pituco','papa_leon':'charapa','alan_garcia':'pituco','keiko':'civilian_female'}
only=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else NAMES
for name in only:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    base=BASE.get(name,name)
    bpy.ops.import_scene.fbx(filepath=os.path.join(ROOT,'characters',f'SK_{base}.fbx'))
    texdir=os.path.join(ROOT,'repaint_tex_'+name)
    # remove tint multiply nodes, point images at repainted files
    for mat in bpy.data.materials:
        if not mat.use_nodes: continue
        nt=mat.node_tree
        for n in list(nt.nodes):
            if n.type=='MIX_RGB':
                # reconnect first input source to outputs
                src=None
                if n.inputs[1].is_linked: src=n.inputs[1].links[0].from_socket
                for out in n.outputs:
                    for link in list(out.links):
                        if src: nt.links.new(src,link.to_socket)
                nt.nodes.remove(n)
    # rebuild principled wiring (FBX import + tint removal mangles it)
    for mat in bpy.data.materials:
        if not mat.use_nodes: continue
        nt=mat.node_tree
        bsdf=[n for n in nt.nodes if n.type=='BSDF_PRINCIPLED']
        tex=[n for n in nt.nodes if n.type=='TEX_IMAGE' and n.image and 'normal' not in n.image.filepath.lower()]
        if bsdf and tex:
            b=bsdf[0]
            for inp in ('Base Color','Alpha'):
                for link in list(b.inputs[inp].links): nt.links.remove(link)
            nt.links.new(tex[0].outputs['Color'],b.inputs['Base Color'])
            if any(k in mat.name for k in ('eyebrow','low-poly','short','long','braid','afro','ponytail','bob')):
                nt.links.new(tex[0].outputs['Alpha'],b.inputs['Alpha'])
            else:
                b.inputs['Alpha'].default_value=1.0
    cache={}
    for mat in bpy.data.materials:
        if not mat.use_nodes: continue
        for n in mat.node_tree.nodes:
            if n.type=='TEX_IMAGE' and n.image:
                fn=os.path.basename(n.image.filepath)
                cand=os.path.join(texdir,fn)
                if os.path.exists(cand):
                    if fn not in cache:
                        ni=bpy.data.images.load(cand); ni.pack(); cache[fn]=ni
                    n.image=cache[fn]
                else:
                    print('NO_TEX',name,fn)
    # height
    zs=[]
    for o in bpy.data.objects:
        if o.type=='MESH':
            zs += [(o.matrix_world @ __import__('mathutils').Vector(c)).z for c in o.bound_box]
    height=max(zs)-min(zs) if zs else 1.7
    print('HEIGHT',name,height)
    sc=bpy.context.scene
    sc.render.engine='CYCLES'; sc.cycles.samples=12; sc.cycles.device='CPU'; sc.cycles.use_denoising=False
    sc.render.resolution_x=512; sc.render.resolution_y=512
    sc.view_settings.view_transform='Standard'
    world=bpy.data.worlds.new('W'); sc.world=world; world.use_nodes=True
    world.node_tree.nodes['Background'].inputs[0].default_value=(0.16,0.20,0.26,1)
    world.node_tree.nodes['Background'].inputs[1].default_value=1.1
    bpy.ops.mesh.primitive_plane_add(size=6,location=(0,0,0))
    ground=bpy.context.active_object; ground.is_shadow_catcher=True
    cam=bpy.data.cameras.new('cam'); cam.lens=50
    co=bpy.data.objects.new('cam',cam); sc.collection.objects.link(co)
    # FBX import: character faces -Y? try front at -Y like original; check both via name in log
    co.location=(0,-3.15,height*0.52); co.rotation_euler=(math.radians(90),0,0)
    sc.camera=co
    for loc,energy,rot in [((2.2,-3,3.2),3.2,(math.radians(55),0,math.radians(35))),((-2.5,-2,2),1.2,(math.radians(65),0,math.radians(-40)))]:
        sun=bpy.data.lights.new('S','SUN'); sun.energy=energy
        so=bpy.data.objects.new('S',sun); sc.collection.objects.link(so); so.location=loc; so.rotation_euler=rot
    os.makedirs(f'{NEW}/previews/characters',exist_ok=True)
    sc.render.filepath=f'{NEW}/previews/characters/{name}.png'
    bpy.ops.render.render(write_still=True)
    for o in list(bpy.data.objects):
        if o.type in ('CAMERA','LIGHT') or o==ground: bpy.data.objects.remove(o,do_unlink=True)
    for o in bpy.data.objects: o.select_set(True)
    os.makedirs(f'{NEW}/models/characters',exist_ok=True)
    fbx=f'{NEW}/models/characters/SK_{name}.fbx'
    bpy.ops.export_scene.fbx(filepath=fbx,use_selection=True,apply_unit_scale=True,apply_scale_options='FBX_SCALE_ALL',axis_forward='-Z',axis_up='Y',bake_anim=True,bake_anim_use_all_actions=True,bake_anim_use_nla_strips=False,add_leaf_bones=False,path_mode='COPY',embed_textures=True,mesh_smooth_type='FACE',use_mesh_modifiers=True)
    print('DONE_CHAR',name,os.path.getsize(fbx))
print('ALL_DONE')
