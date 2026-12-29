# Rebuilds everything from data\site.json. Usage: .\build.ps1 [-Blender path] [-Mode day|night|both|reel|walk|export] [-Samples 96]
param([string]$Blender = $env:BLENDER_EXE, [string]$Mode = 'both', [int]$Samples = 96)
$ErrorActionPreference = 'Stop'; Set-Location $PSScriptRoot
if (-not $Blender) { $Blender = (Get-Command blender -ErrorAction SilentlyContinue).Source }
if (-not $Blender) { $Blender = Get-ChildItem 'C:\Program Files\Blender Foundation\*\blender.exe' -ErrorAction SilentlyContinue | Sort-Object FullName | Select-Object -Last 1 -ExpandProperty FullName }
if (-not $Blender) { throw 'Blender not found. Install 4.5 LTS or pass -Blender "path\blender.exe".' }
$py = '.venv\Scripts\python.exe'
if (-not (Test-Path $py)) { python -m venv .venv; & $py -m pip install -r requirements.txt }
foreach ($s in 'make_layout', 'test_layout', 'make_walk') { & $py "tools\$s.py"; if ($LASTEXITCODE) { throw "$s failed" } }
& $Blender -b --factory-startup -P tools\blender_real.py -- $Mode all $Samples
