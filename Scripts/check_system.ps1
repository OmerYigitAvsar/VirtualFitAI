param([string]$OutputPath)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/project_python.ps1"
if (!$OutputPath) { $OutputPath = Join-Path $VirtualFitRoot 'Documentation/SYSTEM_CHECK_LATEST.md' }
$win = Get-ItemProperty 'HKLM:/SOFTWARE/Microsoft/Windows NT/CurrentVersion'
$cpu = Get-ItemPropertyValue 'HKLM:/HARDWARE/DESCRIPTION/System/CentralProcessor/0' ProcessorNameString
$driverKey = 'HKLM:/SYSTEM/CurrentControlSet/Control/Class/{4d36e968-e325-11ce-bfc1-08002be10318}'
$video = Get-ChildItem $driverKey -ErrorAction SilentlyContinue | Where-Object PSChildName -Match '^\d{4}$' | ForEach-Object {
    $name = Get-ItemPropertyValue $_.PSPath DriverDesc -ErrorAction SilentlyContinue
    $driver = Get-ItemPropertyValue $_.PSPath DriverVersion -ErrorAction SilentlyContinue
    $memory = Get-ItemPropertyValue $_.PSPath 'HardwareInformation.qwMemorySize' -ErrorAction SilentlyContinue
    if ($name) { "- $name · driver $driver · $([math]::Round($memory / 1GB, 2)) GiB" }
}
$lines = @('# VirtualFit AI sistem denetimi', '', "- Windows $($win.EditionID) $($win.DisplayVersion), $($win.CurrentBuild).$($win.UBR)", "- Islemci $cpu")
$driveName = [System.IO.Path]::GetPathRoot($VirtualFitRoot).Substring(0, 1)
$disk = Get-PSDrive -Name $driveName
$lines += "- Proje surucusunde bos alan $([math]::Round($disk.Free / 1GB, 2)) GiB"
$lines += $video
$lines += "- $(& git --version 2>&1)"
$physical = Get-CimInstance Win32_ComputerSystem -ErrorAction SilentlyContinue
if ($physical) { $lines += "- Toplam RAM $([math]::Round($physical.TotalPhysicalMemory / 1GB, 2)) GiB" }
$version = (Get-Content "$VirtualFitRoot/MobileApp/ProjectSettings/ProjectVersion.txt" -TotalCount 1).Split(':')[1].Trim()
$editor = "$env:ProgramFiles/Unity/Hub/Editor/$version/Editor"
if ($env:VIRTUALFIT_UNITY) { $editor = Split-Path $env:VIRTUALFIT_UNITY }
$android = "$editor/Data/PlaybackEngines/AndroidPlayer"
$lines += "- Unity $version $(Test-Path "$editor/Unity.exe")"
$lines += "- Unity Hub $(Test-Path "$env:ProgramFiles/Unity Hub/Unity Hub.exe")"
$lines += "- Android Build Support $(Test-Path "$android/modules.asset")"
if (Test-Path "$android/SDK/platforms") { $lines += '- Android SDK ' + ((Get-ChildItem "$android/SDK/platforms" -Name) -join ', ') }
if (Test-Path "$android/NDK/source.properties") { $lines += '- Android NDK ' + ((Select-String 'Pkg.Revision' "$android/NDK/source.properties").Line) }
if (Test-Path "$android/OpenJDK/bin/java.exe") { $lines += '- OpenJDK ' + ((& "$android/OpenJDK/bin/java.exe" -version 2>&1 | Select-Object -First 1).ToString()) }
if (Test-Path "$android/SDK/platform-tools/adb.exe") { $lines += '- ' + (& "$android/SDK/platform-tools/adb.exe" version | Select-Object -First 2) -join ' ' }
$lines += '', '## Python ve PyTorch', '', '```text'
$candidates = @($VirtualFitPython, (Join-Path $VirtualFitRoot '.venv-rocm/Scripts/python.exe'))
$candidates += @(Get-ChildItem "$env:LOCALAPPDATA/Python" -Directory -Filter 'pythoncore-*' -ErrorAction SilentlyContinue | ForEach-Object { Join-Path $_.FullName 'python.exe' })
$candidates += @(Get-Command python.exe -All -ErrorAction SilentlyContinue | Where-Object Source -NotLike '*WindowsApps*' | Select-Object -ExpandProperty Source)
foreach ($candidate in ($candidates | Select-Object -Unique)) {
    if (!(Test-Path -LiteralPath $candidate)) { continue }
    $lines += (& $candidate --version 2>&1 | Out-String).Trim()
    $lines += (& $candidate -c 'import pip; print("pip", pip.__version__); import torch, torchvision; print("torch", torch.__version__, "torchvision", torchvision.__version__, "CUDA", torch.version.cuda, "HIP", torch.version.hip, "GPU", torch.cuda.is_available())' 2>&1 | Out-String).Trim()
}
$lines += '```', '', '## WSL ve Ubuntu', '', '```text'
$env:WSL_UTF8 = '1'
$lines += ((& wsl.exe --list --verbose 2>&1 | Out-String) -replace '\x00','').Trim()
$lines += '```'
$lines | Set-Content -LiteralPath $OutputPath -Encoding utf8
Get-Item -LiteralPath $OutputPath
