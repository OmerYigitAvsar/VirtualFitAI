param([ValidateSet('Install', 'Remove', 'Start', 'Stop', 'Status')][string]$Action = 'Status', [int]$Port = 8000)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$name = 'VirtualFit AI Tailscale'
$runtime = Join-Path $root '.runtime'
$python = Join-Path $root '.venv-rocm/Scripts/python.exe'
$task = Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue

function Test-Supervisor {
    Push-Location $root
    try {
        & $python -c "from Backend.server import RUNTIME,acquire,release; p=RUNTIME/'autostart.lock'; h=acquire(p) if p.exists() else 0; free=h is not None; h and release(h,p); raise SystemExit(0 if free else 1)"
        return $LASTEXITCODE -eq 1
    } finally { Pop-Location }
}

function Stop-Supervisor {
    if (!(Test-Supervisor)) { Write-Host 'Otomatik sunucu calismiyor.'; return }
    New-Item -ItemType File -Path (Join-Path $runtime 'autostart.stop') -Force | Out-Null
    $taskPort = if ($task -and $task.Actions[0].Arguments -match '--port (\d+)') { $Matches[1] } else { $Port }
    Push-Location $root
    try { & $python -m Backend.server --stop --port $taskPort 2>$null | Out-Null } finally { Pop-Location }
    for ($i = 0; $i -lt 120; $i++) {
        if (!(Test-Supervisor)) { Write-Host 'Otomatik sunucu durduruldu.'; return }
        Start-Sleep -Seconds 1
    }
    throw 'Sunucu 2 dakikada kapanmadi. Suren model cagrisi bitince kapanir.'
}

switch ($Action) {
    'Install' {
        $pythonw = Join-Path $root '.venv-rocm/Scripts/pythonw.exe'
        if (!(Test-Path -LiteralPath $pythonw)) { throw 'ROCm ortami yok. Scripts/setup_rocm.ps1 dosyasini calistirin.' }
        $user = [Security.Principal.WindowsIdentity]::GetCurrent().Name
        $definition = @{
            TaskName    = $name
            Description = 'VirtualFit AI sunucusunu Windows oturumu acilinca Tailscale adresinde baslatir.'
            Action      = New-ScheduledTaskAction -Execute $pythonw -Argument "-m Backend.autostart --port $Port" -WorkingDirectory $root
            Trigger     = New-ScheduledTaskTrigger -AtLogOn -User $user
            Principal   = New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Limited
            Settings    = New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1)
        }
        Register-ScheduledTask @definition -Force | Out-Null
        Write-Host "Gorev hazir: $name (port $Port). Simdi baslatmak icin: Scripts/autostart.ps1 -Action Start"
    }
    'Start' {
        if (!$task) { throw 'Once -Action Install calistirin.' }
        Start-ScheduledTask -TaskName $name
        Write-Host "Baslatildi. Gunluk: $runtime\autostart.log"
    }
    'Stop' { Stop-Supervisor }
    'Remove' {
        Stop-Supervisor
        if ($task) { Unregister-ScheduledTask -TaskName $name -Confirm:$false; Write-Host 'Otomatik baslatma kapatildi.' }
        else { Write-Host 'Kayitli gorev yok.' }
    }
    'Status' {
        if ($task) { Write-Host "Gorev: $($task.State)" } else { Write-Host 'Gorev: kayitli degil' }
        Write-Host "Sunucu denetleyicisi: $(if (Test-Supervisor) { 'calisiyor' } else { 'kapali' })"
        $log = Join-Path $runtime 'autostart.log'
        if (Test-Path -LiteralPath $log) { Get-Content -LiteralPath $log -Tail 6 -Encoding UTF8 }
    }
}
exit 0
