$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/project_python.ps1"
Invoke-VirtualFitPython -m AI.download_models
