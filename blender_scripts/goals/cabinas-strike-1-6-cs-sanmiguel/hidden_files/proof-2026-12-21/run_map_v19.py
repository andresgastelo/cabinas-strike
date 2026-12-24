import subprocess
MAP=r'C:\Users\andre\cabinas-strike-publish\cs_sanmiguel\assets_src\maps\cs_sanmiguel_blender_v1_2026-12-21'
log=open(MAP+r'\map_v19_log.txt','w')
p=subprocess.Popen([r'C:\Program Files\Blender Foundation\Blender 4.5\blender.exe','--background','--python',MAP+r'\build_map_slice_v19.py'],stdout=log,stderr=subprocess.STDOUT)
print('MAP_V14_BG_PID',p.pid)
