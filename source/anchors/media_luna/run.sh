# usage: bash run.sh [views]   (views: entrance,plaza,south,top or none)
R="E:/Cabinas Strike - San Miguel"; A="$R/anchors/media_luna"; BL="/e/Trabajo actual/Blender/blender.exe"
python "$A/make_tex.py" || exit 1
"$BL" --background --factory-startup --python-exit-code 1 --python "$A/build_media_luna.py" -- "$R" 16 "none,${1:-}" > "$A/log/build.txt" 2>&1
echo rc $?; grep -E "QUAD|TRAPGAPS|COUNT|SHRUBS|EXPORTED|MATS_USED|RENDERED|Error|Traceback|line [0-9]+" "$A/log/build.txt" | head -20
