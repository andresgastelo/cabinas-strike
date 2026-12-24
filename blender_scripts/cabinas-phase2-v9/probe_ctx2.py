import bpy
with open(r"C:\Users\andre\Downloads\cabinas-phase2\probe_ctx2.txt","w") as f:
    f.write("bg=%s win=%s area=%s\n"%(bpy.app.background,bpy.context.window,bpy.context.area))
    f.write("has_sel=%s vl=%s scene=%s\n"%(hasattr(bpy.context,"selected_objects"),bpy.context.view_layer,bpy.context.scene))
    bpy.ops.wm.open_mainfile(filepath=r"C:\Users\andre\Downloads\cabinas-phase2\out-v8\chola.blend")
    f.write("after open has_sel=%s vl=%s sel=%s\n"%(hasattr(bpy.context,"selected_objects"),bpy.context.view_layer,getattr(bpy.context,"selected_objects",None)))
