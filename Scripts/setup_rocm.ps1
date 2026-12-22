param([string]$Python)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/project_python.ps1"
if (!$Python) { $Python = Join-Path $VirtualFitRoot '.tools/Python312/python.exe' }
$VirtualFitPython = Join-Path $VirtualFitRoot '.venv-rocm/Scripts/python.exe'
if (!(Test-Path -LiteralPath $VirtualFitPython)) {
    if (!(Test-Path -LiteralPath $Python)) { throw 'Python 3.12 yolu icin -Python parametresini kullanin.' }
    & $Python -c 'import sys; assert sys.version_info[:2] == (3, 12)'
    if ($LASTEXITCODE -ne 0) { throw 'Python 3.12 gerekli.' }
    & $Python -m venv (Join-Path $VirtualFitRoot '.venv-rocm')
    if ($LASTEXITCODE -ne 0) { throw 'ROCm sanal ortami olusturulamadi.' }
}
Invoke-VirtualFitPython -m pip install --cache-dir .tools/pip-cache --index-url https://stable.repo.amd.com/rocm/whl-next/ 'torch[device-gfx1101]==2.15.0+rocm10.2.0' 'torchvision[device-gfx1101]==0.29.2+rocm10.2.0'
Invoke-VirtualFitPython -m pip install --cache-dir .tools/pip-cache --index-url https://pypi.org/simple -r Backend/requirements.txt -r AI/requirements.txt
Invoke-VirtualFitPython -m pip check
Invoke-VirtualFitPython -m Scripts.test_gpu
Invoke-VirtualFitPython -m AI.download_models
& "$PSScriptRoot/setup_pose.ps1"
