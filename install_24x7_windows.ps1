# Cài đặt dịch vụ nền 24/7 trên Windows Task Scheduler cho APEX-50 (tự khởi chạy khi mở máy)
$TaskName = "APEX50_24x7_Daemon"
$WorkDir = "e:\antigravity earn money"
$PythonExe = (Get-Command python).Source

$Action = New-ScheduledTaskAction -Execute $PythonExe -Argument "daemon_24x7.py" -WorkingDirectory $WorkDir
$Trigger = New-ScheduledTaskTrigger -AtLogOn
$Settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -RestartCount 5 -RestartInterval (New-TimeSpan -Minutes 2) -ExecutionTimeLimit (New-TimeSpan -Days 365)

Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Settings $Settings -Force | Out-Null
Write-Host "Da dang ky thanh cong Windows Scheduled Task '$TaskName' (tu chay 24/7 khi mo may)." -ForegroundColor Green
Write-Host "De khoi chay ngay lap tuc: Start-ScheduledTask -TaskName '$TaskName'" -ForegroundColor Cyan
