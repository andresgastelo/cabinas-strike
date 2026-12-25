[CmdletBinding()]
param([switch]$Install, [switch]$Report, [switch]$Disable)
$ErrorActionPreference = 'Stop'
$name = 'CabinasStrike-Production-v1'
if ($Disable) { Disable-ScheduledTask -TaskName $name; return }
$ErrorActionPreference = 'Stop'
if ($env:COMPUTERNAME -ne 'EL-ROBLE') { throw 'Wrong host' }
$disk = Get-Partition -DriveLetter V | Get-Disk
$physical = @(Get-PhysicalDisk | Where-Object {
    $_.DeviceId -eq $disk.Number -and $_.MediaType -eq 'HDD' -and
    $_.SerialNumber -and $_.SerialNumber.Trim() -eq $disk.SerialNumber.Trim()
})
if ($physical.Count -ne 1 -or $disk.Size -lt 7900000000000 -or $disk.Size -gt 8100000000000) { throw 'Verify V HDD' }
$dev = 'V:\Cabinas Strike\development'
$homeDir = "$dev\automation\ProductionV1"
$out = "$dev\reports\production-v1"
$inbox = "$dev\production-inbox"
if ($PSScriptRoot -ne $homeDir) { throw "Expected $homeDir" }
foreach ($path in @('V:\Cabinas Strike',$dev,"$dev\automation",$homeDir,"$dev\reports",$out,$inbox)) {
    if (!(Test-Path -LiteralPath $path)) {
        if (!$Install -or $path -notin @($out,$inbox)) { throw "Missing $path" }
        New-Item -ItemType Directory -Path $path | Out-Null
    }
    if ((Get-Item -LiteralPath $path -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) {
        throw "Unexpected link $path"
    }
}
$expected = @{
    'production.py' = 'c413540ca004abe1bc43a4f6dc7c20d6f5718073bec5dac4ee6111f4c9342901'
    'audit80.py' = 'a3e3d1bcfbc3f2f2a48c956f8480b577790d54a096208c4bb09ccbf2dd4a9bc3'
    'classify81.py' = '5e7623509268bd075228aa3844b907f83147aa47f5a02d52ca0209ebbe717c3f'
}
foreach ($file in $expected.Keys) {
    if ((Get-FileHash -LiteralPath "$homeDir\$file").Hash -ne $expected[$file]) {
        throw "Review file version or CRLF conversion for $file"
    }
}
$env:TEMP = $env:TMP = $out
$python = (Get-Command python.exe -CommandType Application | Select-Object -First 1).Source
if ($Install) {
    if (Get-ScheduledTask | Where-Object TaskName -eq $name) { throw 'Already registered' }
    & $python -I -B -S -c 'import sys;sys.exit(sys.version_info < (3,11))'
    if ($LASTEXITCODE -ne 0) { throw 'Python 3.11+ required' }
    $arguments = '-NoProfile -NonInteractive -File "' + $PSCommandPath + '"'
    if ($Report) { $arguments += ' -Report' }
    $action = New-ScheduledTaskAction -Execute "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe" -Argument $arguments -WorkingDirectory $homeDir
    $trigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 5)
    $settings = New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Hours 4)
    $identity = [Security.Principal.WindowsIdentity]::GetCurrent().Name
    $principal = New-ScheduledTaskPrincipal -UserId $identity -LogonType Interactive -RunLevel Limited
    Register-ScheduledTask -TaskName $name -Action $action -Trigger $trigger -Principal $principal -Settings $settings
    Start-ScheduledTask -TaskName $name
    return
}
$options = @()
if ($Report) { $options += '--report' }
& $python -I -S -B "$homeDir\production.py" @options
if ($LASTEXITCODE -ne 0) { throw "Production worker failed ($LASTEXITCODE)" }
