$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$asset = Join-Path $root 'MobileApp/Assets/StreamingAssets/pose_landmarker_lite.task'
$sha = '59929E1D1EE95287735DDD833B19CF4AC46D29BC7AFDDBBF6753C459690D574A'
if (Test-Path -LiteralPath $asset) {
    if ((Get-FileHash -LiteralPath $asset).Hash -ne $sha) { throw 'MediaPipe modeli SHA-256 denetimini gecemedi.' }
    Get-Item -LiteralPath $asset
    return
}
$staged = "$asset.part"
try {
    & curl.exe --fail --location --silent --show-error --retry 2 --output $staged 'https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task'
    if ($LASTEXITCODE -ne 0) { throw 'Resmi MediaPipe modeli indirilemedi.' }
    if ((Get-FileHash -LiteralPath $staged).Hash -ne $sha) { throw 'MediaPipe modeli SHA-256 denetimini gecemedi.' }
    Move-Item -LiteralPath $staged -Destination $asset
} finally {
    if (Test-Path -LiteralPath $staged) { Remove-Item -LiteralPath $staged }
}
Get-Item -LiteralPath $asset
