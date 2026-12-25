[CmdletBinding()]
param([switch]$Copy)
$ErrorActionPreference = 'Stop'
try {
    if ($env:COMPUTERNAME -ne 'EL-ROBLE') { throw 'Wrong host' }
    $disk = Get-Partition -DriveLetter V | Get-Disk
    $physical = @(Get-PhysicalDisk | Where-Object {
        $_.DeviceId -eq $disk.Number -and $_.MediaType -eq 'HDD' -and
        $_.SerialNumber -and $_.SerialNumber.Trim() -eq $disk.SerialNumber.Trim()
    })
    if ($physical.Count -ne 1 -or $disk.Size -lt 7900000000000 -or
        $disk.Size -gt 8100000000000 -or (Get-Volume -DriveLetter V).FileSystem -ne 'NTFS') {
        throw 'Cannot confirm V as the 8 TB NTFS HDD'
    }
    $python = (Get-Command python.exe -CommandType Application | Select-Object -First 1).Source
    $options = @()
    if ($Copy) { $options += '--copy' }
    & $python -I -B "$PSScriptRoot\stage.py" @options
    if ($LASTEXITCODE) { throw "Staging failed ($LASTEXITCODE)" }
} catch { Write-Error $_; exit 1 }
