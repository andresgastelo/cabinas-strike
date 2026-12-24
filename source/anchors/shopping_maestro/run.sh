cd "/e/Cabinas Strike - San Miguel/anchors/shopping_maestro"
"/e/Trabajo actual/Blender/blender.exe" --background --factory-startup --python-exit-code 1 --python "E:/Cabinas Strike - San Miguel/anchors/shopping_maestro/build_shopping_maestro.py" -- "E:/Cabinas Strike - San Miguel" 24 ${1:-shop,maestro,south,shopback,mback,close} > log/blender.log 2>&1
echo rc $?; grep -E "CHECK[A-Z]*|EXPORTED|RENDERED|Error|Traceback|line [0-9]+" log/blender.log | head -25
