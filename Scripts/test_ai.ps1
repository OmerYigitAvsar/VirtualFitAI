param([ValidateSet('tops','bottoms','one-pieces')][string]$Category = 'tops', [switch]$FullQuality, [switch]$CpuBfloat16, [switch]$Rocm)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/project_python.ps1"
$env:VIRTUALFIT_DEVICE = if ($Rocm) { 'rocm' } else { 'cpu' }
if ($Rocm) { $VirtualFitPython = Join-Path $VirtualFitRoot '.venv-rocm/Scripts/python.exe' }
$env:VIRTUALFIT_CPU_COMPACT = if ($FullQuality) { '0' } else { '1' }
$env:VIRTUALFIT_GPU_COMPACT = if ($FullQuality) { '0' } else { '1' }
$env:VIRTUALFIT_CPU_BF16 = if ($CpuBfloat16) { '1' } else { '0' }
$env:VIRTUALFIT_STEPS = if ($FullQuality) { '20' } else { '10' }
$garment = switch ($Category) {
    'tops' { 'AI/fashn-vton-1.5/examples/data/garment.webp' }
    'bottoms' { 'MobileApp/Assets/Resources/Catalog/denim.jpg' }
    'one-pieces' { 'MobileApp/Assets/Resources/Catalog/dress.jpg' }
}
$photoType = if ($Category -eq 'tops') { 'model' } else { 'flat-lay' }
$suffix = if ($FullQuality) { 'full' } else { 'compact' }
$prefix = if ($Rocm) { 'rocm-' } else { '' }
Invoke-VirtualFitPython -m AI.benchmark --person AI/fashn-vton-1.5/examples/data/model.webp --garment $garment --category $Category --photo-type $photoType --name "$prefix$Category-$suffix"
