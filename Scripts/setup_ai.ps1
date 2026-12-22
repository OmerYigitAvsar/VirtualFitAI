param([string]$Python)
$ErrorActionPreference = 'Stop'
& "$PSScriptRoot/setup_backend.ps1" -Python $Python
. "$PSScriptRoot/project_python.ps1"
Invoke-VirtualFitPython -m pip install --index-url https://download.pytorch.org/whl/cpu 'torch==2.9.1+cpu' 'torchvision==0.24.1+cpu'
Invoke-VirtualFitPython -m pip install --index-url https://pypi.org/simple -r AI/requirements.txt
Invoke-VirtualFitPython -m pip check
& "$PSScriptRoot/download_models.ps1"
& "$PSScriptRoot/setup_pose.ps1"
