cd "/e/Cabinas Strike - San Miguel/anchors/plaza_west"
"/e/Trabajo actual/Blender/blender.exe" --background --factory-startup --python-exit-code 1 --python "E:/Cabinas Strike - San Miguel/anchors/plaza_west/build_plaza_west.py" -- "E:/Cabinas Strike - San Miguel" ${1:-24} ${2:-ripley,park,eye,aerial,north,garden,west,cine} > log/blender.log 2>&1
echo rc $?; grep -E "SITECHECK|EXPORTED|MATERIALS|RENDERED|Error|Traceback|line [0-9]+" log/blender.log | head -30
