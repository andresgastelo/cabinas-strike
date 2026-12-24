cd "/e/Cabinas Strike - San Miguel/anchors/open_plaza"
"/e/Trabajo actual/Blender/blender.exe" --background --factory-startup --python-exit-code 1 --python "E:/Cabinas Strike - San Miguel/anchors/open_plaza/build_open_plaza.py" -- "E:/Cabinas Strike - San Miguel" ${1:-24} ${2:-photo,eye,atrium,aerial} > log/blender.log 2>&1
echo rc $?; grep -E "EXPORTED|TOTEM|RENDERED|Error|Traceback|line [0-9]+" log/blender.log | head -20
