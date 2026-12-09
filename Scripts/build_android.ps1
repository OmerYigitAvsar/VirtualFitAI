$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$project = Join-Path $root 'MobileApp'
$version = (Get-Content "$project/ProjectSettings/ProjectVersion.txt" -TotalCount 1).Split(':')[1].Trim()
$unity = if ($env:VIRTUALFIT_UNITY) { $env:VIRTUALFIT_UNITY } else { "$env:ProgramFiles/Unity/Hub/Editor/$version/Editor/Unity.exe" }
if (!(Test-Path -LiteralPath $unity)) { throw "Unity $version bulunamadi. VIRTUALFIT_UNITY ile Editor yolunu belirtin." }
$builds = Join-Path $root 'Builds'
New-Item -ItemType Directory -Path $builds -Force | Out-Null
$log = Join-Path $builds 'android-build.log'
$proc = Start-Process -FilePath $unity -ArgumentList "-batchmode -nographics -quit -buildTarget Android -projectPath `"$project`" -executeMethod VirtualFit.Editor.VirtualFitBuild.BuildAndroid -logFile `"$log`"" -WindowStyle Hidden -PassThru -Wait
if ($proc.ExitCode -ne 0 -or !(Test-Path "$builds/VirtualFitAI.apk")) { throw "Android derleme basarisiz. Gunluk: $log" }
Get-Item "$builds/VirtualFitAI.apk"
