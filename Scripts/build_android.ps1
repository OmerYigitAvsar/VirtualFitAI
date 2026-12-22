param([string]$OutputName = 'VirtualFitAI.apk')
$ErrorActionPreference = 'Stop'
if ($OutputName -cnotmatch '^[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*\.apk$') { throw 'APK dosya adi gecersiz.' }
& "$PSScriptRoot/setup_pose.ps1" | Out-Null
$root = Split-Path -Parent $PSScriptRoot
$project = Join-Path $root 'MobileApp'
$version = (Get-Content "$project/ProjectSettings/ProjectVersion.txt" -TotalCount 1).Split(':')[1].Trim()
$unity = if ($env:VIRTUALFIT_UNITY) { $env:VIRTUALFIT_UNITY } else { "$env:ProgramFiles/Unity/Hub/Editor/$version/Editor/Unity.exe" }
if (!(Test-Path -LiteralPath $unity)) { throw "Unity $version bulunamadi. VIRTUALFIT_UNITY ile Editor yolunu belirtin." }
$builds = Join-Path $root 'Builds'
New-Item -ItemType Directory -Path $builds -Force | Out-Null
$log = Join-Path $builds "android-$([IO.Path]::GetFileNameWithoutExtension($OutputName)).log"
$artifact = Join-Path $builds $OutputName
$env:VIRTUALFIT_ANDROID_OUTPUT = $artifact
try {
    $proc = Start-Process -FilePath $unity -ArgumentList "-batchmode -nographics -quit -buildTarget Android -projectPath `"$project`" -executeMethod VirtualFit.Editor.VirtualFitBuild.BuildAndroid -logFile `"$log`"" -WindowStyle Hidden -PassThru; $null = $proc.Handle; $proc.WaitForExit()
    if ($proc.ExitCode -ne 0 -or !(Test-Path -LiteralPath $artifact)) { throw "Android derleme basarisiz. Gunluk: $log" }
    Get-Item -LiteralPath $artifact
} finally { Remove-Item Env:VIRTUALFIT_ANDROID_OUTPUT -ErrorAction SilentlyContinue }
