param([switch]$RealApi, [string]$Address = 'http://127.0.0.1:8000', [string]$Code)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/project_python.ps1"
Invoke-VirtualFitPython -m pytest -q Backend/tests
if ($RealApi) {
    if ($Code) { Invoke-VirtualFitPython -m Scripts.test_api_live --address $Address --code $Code }
    else { Invoke-VirtualFitPython -m Scripts.test_api_live --address $Address }
}
