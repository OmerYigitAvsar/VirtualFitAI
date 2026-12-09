param([string]$HostAddress = '127.0.0.1', [int]$Port = 8000, [switch]$FullQuality, [switch]$CpuBfloat16, [switch]$PhoneDemo, [switch]$Rocm, [switch]$AutoRocm)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/project_python.ps1"
if ($PhoneDemo) {
    $HostAddress = Read-Host 'Bilgisayarin yerel IPv4 adresi'
    if ([string]::IsNullOrWhiteSpace($HostAddress)) { throw 'Yerel IPv4 adresi gereklidir.' }
}
$rocmPython = Join-Path $VirtualFitRoot '.venv-rocm/Scripts/python.exe'
if ($AutoRocm -and !$Rocm -and (Test-Path -LiteralPath $rocmPython)) {
    Push-Location $VirtualFitRoot
    try {
        $env:VIRTUALFIT_DEVICE = 'rocm'
        & $rocmPython -m Scripts.test_gpu
        $Rocm = $LASTEXITCODE -eq 0
        if (!$Rocm) { Write-Host 'AMD GPU testi basarisiz. CPU kullaniliyor.' }
    } finally { Pop-Location }
}
$env:VIRTUALFIT_DEVICE = if ($Rocm) { 'rocm' } else { 'cpu' }
if ($Rocm) { $VirtualFitPython = $rocmPython }
$env:VIRTUALFIT_CPU_COMPACT = if ($FullQuality) { '0' } else { '1' }
$env:VIRTUALFIT_GPU_COMPACT = if ($FullQuality) { '0' } else { '1' }
$env:VIRTUALFIT_CPU_BF16 = if ($CpuBfloat16) { '1' } else { '0' }
$env:VIRTUALFIT_STEPS = if ($FullQuality) { '20' } else { '10' }
Invoke-VirtualFitPython -m Backend.server --host $HostAddress --port $Port
