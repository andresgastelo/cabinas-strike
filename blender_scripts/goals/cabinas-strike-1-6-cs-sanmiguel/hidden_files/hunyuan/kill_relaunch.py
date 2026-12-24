import subprocess, sys, os, time
# kill slow pip/installer python processes (Blender itself is blender.exe, untouched)
subprocess.run(["taskkill","/F","/IM","python.exe"],capture_output=True)
time.sleep(2)
os.makedirs(r"C:\AI",exist_ok=True)
log=open(r"C:\AI\hy3d_install.log","a",encoding="utf-8")
log.write("RELAUNCH fast PyPI installer v2\n"); log.flush()
p=subprocess.Popen([sys.executable,r"C:\Users\andre\Downloads\install_hy3d.py"],stdout=log,stderr=subprocess.STDOUT,creationflags=0x00000008)
print("HY3D relaunch pid",p.pid)
