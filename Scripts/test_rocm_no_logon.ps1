#Requires -RunAsAdministrator
# ROCm'in etkilesimsiz (oturum 0) bir gorevde calisip calismadigini olcer. Kalici ayar birakmaz.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$name = 'VirtualFit ROCm oturumsuz deneme'
$log = Join-Path $root 'TestResults/rocm-no-logon.log'
$python = Join-Path $root '.venv-rocm/Scripts/python.exe'
$user = [Security.Principal.WindowsIdentity]::GetCurrent().Name
$command = "/d /c set VIRTUALFIT_DEVICE=rocm&& set PYTHONUTF8=1&& `"`"$python`" -m Scripts.test_gpu > `"$log`" 2>&1`""
Register-ScheduledTask -TaskName $name -Force `
    -Action (New-ScheduledTaskAction -Execute 'cmd.exe' -Argument $command -WorkingDirectory $root) `
    -Principal (New-ScheduledTaskPrincipal -UserId $user -LogonType S4U -RunLevel Limited) | Out-Null
try {
    Start-ScheduledTask -TaskName $name
    $deadline = (Get-Date).AddMinutes(3)
    do { Start-Sleep -Seconds 2 } while ((Get-ScheduledTask -TaskName $name).State -eq 'Running' -and (Get-Date) -lt $deadline)
    $code = (Get-ScheduledTaskInfo -TaskName $name).LastTaskResult
    Get-Content -LiteralPath $log -Encoding UTF8
    if ($code -eq 0) { Write-Host 'ROCm etkilesimsiz oturumda calisti.' } else { Write-Host "ROCm etkilesimsiz oturumda calismadi (kod $code)." }
} finally { Unregister-ScheduledTask -TaskName $name -Confirm:$false }
