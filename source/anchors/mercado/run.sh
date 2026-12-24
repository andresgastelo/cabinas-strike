cd "/e/Cabinas Strike - San Miguel/anchors/mercado"
"/e/Trabajo actual/Blender/blender.exe" --background --factory-startup --python-exit-code 1 --python "E:/Cabinas Strike - San Miguel/anchors/mercado/build_mercado.py" -- "E:/Cabinas Strike - San Miguel" 48 front,eye,right > log 2>&1
echo rc $?; grep -E "EXPORTED|RENDERED|Error|Traceback|line [0-9]+" log | head -20
