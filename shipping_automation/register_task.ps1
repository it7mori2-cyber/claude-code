<#
.SYNOPSIS
  出荷情報アップロード処理をWindowsタスクスケジューラに登録する(平日11:50/16:20)。

.PARAMETER PythonExe
  実行するpython.exeのフルパス。PATHが通っていない実行環境(SYSTEM等)でも
  確実に見つかるようフルパス指定を推奨。

.PARAMETER RunWhenLoggedOff
  ユーザーがログオンしていなくても実行させたい場合に指定する。
  指定するとWindowsアカウントのパスワード入力を求められるが、
  そのパスワードはタスク登録時にWindowsへ渡すだけでスクリプトやファイルには保存されない。

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File register_task.ps1 -PythonExe "C:\Python312\python.exe" -RunWhenLoggedOff
#>
param(
    [string]$PythonExe = "python.exe",
    [switch]$RunWhenLoggedOff
)

$ErrorActionPreference = "Stop"

$scriptDir = $PSScriptRoot
$scriptPath = Join-Path $scriptDir "main.py"
$taskName = "ECJOY_出荷情報アップロード"

$action = New-ScheduledTaskAction -Execute $PythonExe -Argument "`"$scriptPath`"" -WorkingDirectory $scriptDir
$trigger1 = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday,Tuesday,Wednesday,Thursday,Friday -At 11:50AM
$trigger2 = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday,Tuesday,Wednesday,Thursday,Friday -At 4:20PM
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -DontStopOnIdleEnd -ExecutionTimeLimit (New-TimeSpan -Minutes 30)

if ($RunWhenLoggedOff) {
    $cred = Get-Credential -Message "タスク実行用のWindowsアカウント情報を入力してください(このパスワードは保存されず、タスク登録時にのみ使用されます)"
    Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger1, $trigger2 -Settings $settings `
        -User $cred.UserName -Password $cred.GetNetworkCredential().Password -RunLevel Highest -Force | Out-Null
} else {
    Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger1, $trigger2 -Settings $settings -RunLevel Highest -Force | Out-Null
}

Write-Host "タスク '$taskName' を登録しました(平日 11:50 / 16:20)。"
Write-Host "タスクスケジューラのGUIからも内容を確認・編集できます。"
