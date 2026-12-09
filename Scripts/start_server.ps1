param([string]$HostAddress = '127.0.0.1', [int]$Port = 8000, [switch]$FullQuality, [switch]$CpuBfloat16, [switch]$PhoneDemo, [switch]$Rocm)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/project_python.ps1"
if ($PhoneDemo) {
    $HostAddress = Read-Host 'Bilgisayarin yerel IPv4 adresi'
    if ([string]::IsNullOrWhiteSpace($HostAddress)) { throw 'Yerel IPv4 adresi gereklidir.' }
}
$env:VIRTUALFIT_DEVICE = if ($Rocm) { 'rocm' } else { 'cpu' }
if ($Rocm) { $VirtualFitPython = Join-Path $VirtualFitRoot '.venv-rocm/Scripts/python.exe' }
$env:VIRTUALFIT_CPU_COMPACT = if ($FullQuality) { '0' } else { '1' }
$env:VIRTUALFIT_CPU_BF16 = if ($CpuBfloat16) { '1' } else { '0' }
$env:VIRTUALFIT_STEPS = if ($FullQuality -or $Rocm) { '20' } else { '10' }
Invoke-VirtualFitPython -m Backend.server --host $HostAddress --port $Port
