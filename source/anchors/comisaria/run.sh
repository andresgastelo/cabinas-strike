cd "/e/Cabinas Strike - San Miguel/anchors/comisaria"
"/e/Trabajo actual/Blender/blender.exe" --background --factory-startup --python-exit-code 1 --python "E:/Cabinas Strike - San Miguel/anchors/comisaria/build_comisaria.py" -- "E:/Cabinas Strike - San Miguel" 48 ${1:-front,eye} > build.log 2>&1
grep -E -A4 "EXPORTED|RENDERED|Error|Traceback" build.log | grep -v "^Fra" | head -30
