$VirtualFitRoot = Split-Path -Parent $PSScriptRoot
$VirtualFitPython = Join-Path $VirtualFitRoot '.venv/Scripts/python.exe'

function Invoke-VirtualFitPython {
    if (!(Test-Path -LiteralPath $VirtualFitPython)) { throw 'Proje Python ortami yok. Scripts/setup_backend.ps1 dosyasini calistirin.' }
    $env:PYTHONUTF8 = '1'
    Push-Location $VirtualFitRoot
    try {
        & $VirtualFitPython @args
        if ($LASTEXITCODE -ne 0) { throw "Python islemi basarisiz (kod $LASTEXITCODE)." }
    } finally { Pop-Location }
}
