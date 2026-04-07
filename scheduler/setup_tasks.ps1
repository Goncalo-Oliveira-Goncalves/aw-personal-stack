# AW Personal Stack — Windows Task Scheduler Setup
# Run as Administrator

param(
    [string]$ConfigPath = "$PSScriptRoot\..\config.json"
)

$config = Get-Content $ConfigPath | ConvertFrom-Json
$root = Split-Path $ConfigPath -Parent
$python = (Get-Command python -ErrorAction SilentlyContinue)?.Source
if (-not $python) { $python = "python" }

function Register-AWTask {
    param($Name, $Script, $Trigger, $Args = "")
    $action = New-ScheduledTaskAction -Execute $python -Argument "$Script $Args" -WorkingDirectory $root
    $settings = New-ScheduledTaskSettingsSet -ExecutionTimeLimit (New-TimeSpan -Hours 1) -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1)
    Register-ScheduledTask -TaskName $Name -Action $action -Trigger $Trigger -Settings $settings -RunLevel Highest -Force | Out-Null
    Write-Host "  [OK] $Name"
}

Write-Host ""
Write-Host "Registering AW Personal Stack tasks..."
Write-Host ""

# Health Bridge
if ($config.adb_device) {
    $healthTrigger = New-ScheduledTaskTrigger -RepetitionInterval (New-TimeSpan -Seconds $config.poll_interval) -Once -At (Get-Date)
    Register-AWTask -Name "AWHealthBridge" -Script "$root\health-bridge\watcher.py" -Trigger $healthTrigger
}

# Focus Blocker
if ($config.focus_blocker.enabled) {
    $fbTrigger = New-ScheduledTaskTrigger -AtLogOn
    Register-AWTask -Name "AWFocusBlocker" -Script "$root\focus-blocker\distraction_watcher.py" -Trigger $fbTrigger
}

# Journal sessions
if ($config.journal.enabled) {
    foreach ($session in $config.journal.sessions) {
        $timeStr = $config.journal.times.$session
        $hour, $min = $timeStr -split ":"
        $trigger = New-ScheduledTaskTrigger -Daily -At "$($hour):$($min)"
        Register-AWTask -Name "AWJournal_$session" -Script "$root\journal\aw_journal.py" -Trigger $trigger -Args "--session $session"
    }
}

Write-Host ""
Write-Host "Done. Tasks registered in Task Scheduler."
Write-Host "Open Task Scheduler to verify or adjust."
