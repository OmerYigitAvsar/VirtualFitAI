param([ValidateSet('tops','bottoms','one-pieces')][string]$Category = 'tops', [switch]$FullQuality, [switch]$CpuBfloat16, [switch]$Rocm)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/project_python.ps1"
$env:VIRTUALFIT_DEVICE = if ($Rocm) { 'rocm' } else { 'cpu' }
if ($Rocm) { $VirtualFitPython = Join-Path $VirtualFitRoot '.venv-rocm/Scripts/python.exe' }
if ($CpuBfloat16 -and !$Rocm) { $env:VIRTUALFIT_PRECISION = 'bfloat16' }
if ($Rocm -and [string]::IsNullOrEmpty($env:TORCH_ROCM_AOTRITON_ENABLE_EXPERIMENTAL)) {
    $env:TORCH_ROCM_AOTRITON_ENABLE_EXPERIMENTAL = '1'
}
$env:VIRTUALFIT_STEPS = if ($FullQuality) { '50' } else { '30' }
$garment = switch ($Category) {
    'tops' { 'AI/fashn-vton-1.5/examples/data/garment.webp' }
    'bottoms' { 'MobileApp/Assets/Resources/Catalog/denim.jpg' }
    'one-pieces' { 'MobileApp/Assets/Resources/Catalog/dress.jpg' }
}
$photoType = if ($Category -eq 'tops') { 'model' } else { 'flat-lay' }
$suffix = "$($env:VIRTUALFIT_STEPS)-steps"
$prefix = if ($Rocm) { 'rocm-' } else { '' }
Invoke-VirtualFitPython -m AI.benchmark --person AI/fashn-vton-1.5/examples/data/model.webp --garment $garment --category $Category --photo-type $photoType --name "$prefix$Category-$suffix"
