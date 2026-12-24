import subprocess
BASE=r'C:\Users\andre\cabinas-strike-publish\cs_sanmiguel\assets_src\maps\cs_sanmiguel_blender_v1_2026-12-21'
log=open(BASE+r'\map_v5_log.txt','w')
p=subprocess.Popen([r'C:\Program Files\Blender Foundation\Blender 4.5\blender.exe','--background','--python',BASE+r'\build_map_slice_v5.py'],stdout=log,stderr=subprocess.STDOUT)
print('MAP_V5_BG_PID',p.pid)
