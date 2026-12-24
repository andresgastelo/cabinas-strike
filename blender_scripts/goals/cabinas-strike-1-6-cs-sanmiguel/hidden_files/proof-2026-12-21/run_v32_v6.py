import subprocess
MAP=r'C:\Users\andre\cabinas-strike-publish\cs_sanmiguel\assets_src\maps\cs_sanmiguel_blender_v1_2026-12-21'
log=open(MAP+r'\v32_v6_log.txt','w')
p=subprocess.Popen([r'C:\Program Files\Blender Foundation\Blender 4.5\blender.exe','--background','--python',MAP+r'\chain_v32_v6.py'],stdout=log,stderr=subprocess.STDOUT)
print('V32_V6_BG_PID',p.pid)
