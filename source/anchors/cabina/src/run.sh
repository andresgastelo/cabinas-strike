#!/bin/bash
# bash run.sh build | check [views]
B="/e/Trabajo actual/Blender/blender.exe"; R="E:/Cabinas Strike - San Miguel"; H="$R/anchors/cabina/src"
if [ "$1" = build ]; then timeout 100 "$B" --background --factory-startup --python-exit-code 1 --python "$H/build_cabina.py" -- "$R" 1 x 2>&1 | grep -E "PART|SAVED|Error|line [0-9]|Traceback" | tail -30
else timeout 110 "$B" --background --factory-startup --python-exit-code 1 --python "$H/check_cabina.py" -- "$R/anchors/cabina" "$2" 2>&1 | grep -vE "^$|INFO|^Blender|glTF|Fra:|Saved|Time:" | tail -${3:-95}; fi
