# Run as the signed-in user after local review. No elevation or policy changes.
$ErrorActionPreference = 'Stop'
if ($env:COMPUTERNAME -ne 'EL-ROBLE') { throw 'Wrong host' }
$disk = Get-Partition -DriveLetter V | Get-Disk
$physical = @(Get-PhysicalDisk | Where-Object {
    $_.DeviceId -eq $disk.Number -and $_.MediaType -eq 'HDD' -and
    $_.SerialNumber -and $_.SerialNumber.Trim() -eq $disk.SerialNumber.Trim()
})
if ($physical.Count -ne 1 -or $disk.Size -lt 7900000000000 -or $disk.Size -gt 8100000000000) { throw 'Verify V HDD' }
$dev = 'V:\Cabinas Strike\development'
$out = "$dev\reports\autonomous80"
$repo = "$dev\backups\preserve-2026-12-25\cs_sanmiguel"
$name = 'CabinasStrike-Audit80'
if (Get-ScheduledTask | Where-Object TaskName -eq $name) { throw 'Already registered. Inspect existing task.' }
foreach ($path in @('V:\Cabinas Strike',$dev,"$dev\reports","$dev\coordination",$PSScriptRoot)) {
    if ((Get-Item -LiteralPath $path -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw "Unexpected link $path" }
}
if ($PSScriptRoot -ne "$dev\automation\Audit80") { throw 'Use development\automation\Audit80' }
$worker = "$PSScriptRoot\audit80.py"
$hash = 'a3e3d1bcfbc3f2f2a48c956f8480b577790d54a096208c4bb09ccbf2dd4a9bc3'
if ((Get-FileHash -LiteralPath $worker).Hash -ne $hash) { throw 'Worker differs from reviewed bytes' }
$allow = Get-Content "$dev\coordination\allowlist.txt" -Raw
if (($allow -split '\s+') -notcontains '0f8c701f97add7efd3531c4aefd9b46880705e01e39a1cf616a4ae6c9e4f8b29') { throw 'Task 80 must already be locally approved' }
if (!(Test-Path "$repo\.git" -PathType Container)) { throw 'Missing preserved Git directory' }
$python = (Get-Command python.exe -CommandType Application | Select-Object -First 1).Source
& $python -I -B -c 'import sys;sys.exit(sys.version_info < (3,11))'
if ($LASTEXITCODE -ne 0) { throw 'Requires Python 3.11+' }
if (!(Test-Path $out)) { New-Item -ItemType Directory -Path $out | Out-Null }
if ((Get-Item $out).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Unexpected output link' }
$action = New-ScheduledTaskAction -Execute $python -Argument ('-I -B "' + $worker + '"') -WorkingDirectory $out
$trigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 5)
$settings = New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 20)
$user = [Security.Principal.WindowsIdentity]::GetCurrent().Name
$principal = New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName $name -Action $action -Trigger $trigger -Principal $principal -Settings $settings
Start-ScheduledTask -TaskName $name
