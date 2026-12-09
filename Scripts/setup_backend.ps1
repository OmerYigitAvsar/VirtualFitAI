param([string]$Python)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/project_python.ps1"
if (!(Test-Path $VirtualFitPython)) {
    if (!$Python) {
        $Python = Join-Path $VirtualFitRoot '.tools/Python312/python.exe'
        if (!(Test-Path $Python)) {
            $Python = & py -3.12 -c 'import sys; print(sys.executable)'
            if ($LASTEXITCODE -ne 0) { throw 'Python 3.12 bulunamadi. INSTALLATION.md dosyasina bakin.' }
        }
    }
    & $Python -c 'import sys; assert sys.version_info[:2] == (3, 12)'
    if ($LASTEXITCODE -ne 0) { throw 'Bu Windows kurulumu Python 3.12 gerektirir.' }
    & $Python -m venv (Join-Path $VirtualFitRoot '.venv')
    if ($LASTEXITCODE -ne 0) { throw 'Sanal ortam olusturulamadi.' }
}
Invoke-VirtualFitPython -m pip install --index-url https://pypi.org/simple -r Backend/requirements.txt
