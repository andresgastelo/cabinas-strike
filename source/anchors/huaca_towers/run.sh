H="E:/Cabinas Strike - San Miguel"
tasklist 2>/dev/null | grep -i '^blender' && echo "another Blender is running"
"/e/Trabajo actual/Blender/blender.exe" --background --factory-startup --python-exit-code 1 --python "$H/anchors/huaca_towers/build_huaca_towers.py" -- "$H" ${1:-32} "$2" > "$H/anchors/huaca_towers/log/build.log" 2>&1
echo rc $?; grep -E "BAYS|LOBB|SLOTS|BLANK|TRIS|PORTAL|EXPORTED|RENDERED|Error|Traceback|line [0-9]+|clear" "$H/anchors/huaca_towers/log/build.log" | head -25
