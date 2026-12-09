param([switch]$Cpu, [switch]$Wsl)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/project_python.ps1"
if ($Cpu -and $Wsl) { throw 'Cpu ve Wsl birlikte kullanilamaz.' }
if ($Wsl) {
    Push-Location $VirtualFitRoot
    try { & wsl.exe -d Ubuntu-24.04 -- bash Scripts/run_wsl.sh -m Scripts.test_gpu; if ($LASTEXITCODE -ne 0) { throw 'WSL GPU testi basarisiz.' } }
    finally { Pop-Location }
} elseif ($Cpu) { Invoke-VirtualFitPython -m Scripts.test_gpu --cpu }
else {
    $VirtualFitPython = Join-Path $VirtualFitRoot '.venv-rocm/Scripts/python.exe'
    Invoke-VirtualFitPython -m Scripts.test_gpu
}
