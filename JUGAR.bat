@echo off
rem cs_sanmiguel - needs Godot 4.3+ in PATH or Godot.exe next to this file
if exist Godot.exe (Godot.exe --path . & exit /b)
where godot >nul 2>nul && (godot --path . & exit /b)
echo Install Godot 4.3+ free from https://godotengine.org/download
echo Then open Godot, Import project.godot, press F5. Or put Godot.exe in this folder and run JUGAR.bat again.
pause
