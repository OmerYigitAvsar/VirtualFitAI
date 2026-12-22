param([string]$HostAddress = '127.0.0.1', [int]$Port = 8000, [switch]$FullQuality, [switch]$PhoneDemo, [switch]$Rocm, [switch]$AutoRocm, [switch]$Tailscale)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/project_python.ps1"
if ($Tailscale -and ($PhoneDemo -or $PSBoundParameters.ContainsKey('HostAddress'))) { throw 'Tailscale modunda adres Tailscale uygulamasindan alinir.' }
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
if ($Rocm) {
    $VirtualFitPython = $rocmPython
    if ([string]::IsNullOrEmpty($env:TORCH_ROCM_AOTRITON_ENABLE_EXPERIMENTAL)) {
        $env:TORCH_ROCM_AOTRITON_ENABLE_EXPERIMENTAL = '1'
    }
}
$env:VIRTUALFIT_STEPS = if ($FullQuality) { '50' } else { '30' }
if ([string]::IsNullOrEmpty($env:VIRTUALFIT_RETRY_STEPS)) {
    $env:VIRTUALFIT_RETRY_STEPS = '30'
}
if ($Tailscale) { Invoke-VirtualFitPython -m Backend.server --tailscale --wait 60 --port $Port }
else { Invoke-VirtualFitPython -m Backend.server --host $HostAddress --port $Port }
