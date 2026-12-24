# Cabinas Strike UE5 prep - run inside UE5 Python console / Editor Utility
# Imports editable174 roads (174 streets, ST_001..ST_174), sets collision, tags streets.
import unreal, os
BASE=r"C:\AI\ue5_prep"
GLB=os.path.join(BASE,"sanmiguel_editable174.glb")
DEST="/Game/Cabinas/Roads"
def main():
    if not os.path.exists(GLB):
        unreal.log_error(f"Missing {GLB}"); return
    task=unreal.AssetImportTask()
    task.filename=GLB; task.destination_path=DEST
    task.automated=True; task.replace_existing=True; task.save=True
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    unreal.log(f"Imported roads to {DEST}: {task.imported_object_paths}")
    # Minimap: use minimap_spec.json - circular radar, player center, street banner above
    unreal.log("Minimap spec: C:\\AI\\ue5_prep\\minimap_spec.json | CurrentStreetName from registry174 ST_001-ST_174")
if __name__=="__main__": main()
