$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$project = Join-Path $root 'MobileApp'
$version = (Get-Content "$project/ProjectSettings/ProjectVersion.txt" -TotalCount 1).Split(':')[1].Trim()
$unity = if ($env:VIRTUALFIT_UNITY) { $env:VIRTUALFIT_UNITY } else { "$env:ProgramFiles/Unity/Hub/Editor/$version/Editor/Unity.exe" }
if (!(Test-Path $unity)) { throw "Unity $version bulunamadi." }
$report = Join-Path $root 'TestResults/unity-playmode.xml'
$log = Join-Path $root 'TestResults/unity-playmode.log'
if (Test-Path -LiteralPath $report) { Move-Item -LiteralPath $report -Destination "$report.previous" -Force }
$args = "-batchmode -nographics -projectPath `"$project`" -runTests -testPlatform PlayMode -testFilter VirtualFit.Tests.NavigationTests -testResults `"$report`" -logFile `"$log`""
$proc = Start-Process -FilePath $unity -ArgumentList $args -WindowStyle Hidden -PassThru; $null = $proc.Handle; $proc.WaitForExit()
if ($proc.ExitCode -ne 0 -or !(Test-Path -LiteralPath $report)) { throw "Unity testleri basarisiz. Gunluk: $log" }
$result = ([xml](Get-Content -Raw -LiteralPath $report)).'test-run'
if ($result.result -ne 'Passed' -or [int]$result.passed -lt 2) { throw "Unity test raporu basarisiz: $report" }
Get-Item -LiteralPath $report
