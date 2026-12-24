import bpy,sys
for f in sys.argv[sys.argv.index('--')+1:]:
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f)
    M=[o for o in bpy.context.scene.objects if o.type=='MESH']; bpy.context.view_layer.update()
    P=[o.matrix_world@v.co for o in M for v in o.data.vertices]; lo=[round(min(p[i] for p in P),1) for i in range(3)]; hi=[round(max(p[i] for p in P),1) for i in range(3)]
    print('GLBCHECK',f.split('/')[-1],'meshes',len(M),'tris',sum(len(p.vertices)-2 for o in M for p in o.data.polygons),'images',len([i for i in bpy.data.images if i.size[0]]),'maxtex',max([max(i.size) for i in bpy.data.images if i.size[0]] or [0]),'min',lo,'max',hi)
