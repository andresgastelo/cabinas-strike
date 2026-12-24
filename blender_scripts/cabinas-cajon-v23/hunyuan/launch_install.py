import subprocess, sys, os
# run inside Blender: spawn detached installer with Blender's python, log to C:\AI
os.makedirs(r"C:\AI",exist_ok=True)
src=r"C:\Users\andre\Downloads\install_hy3d.py"
log=open(r"C:\AI\hy3d_install.log","a",encoding="utf-8")
p=subprocess.Popen([sys.executable,src],stdout=log,stderr=subprocess.STDOUT,creationflags=0x00000008)
print("HY3D installer detached pid",p.pid)
