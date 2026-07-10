<#
Registers/updates a Windows Task Scheduler task that runs
Get-SharePointExcelTo1515.ps1 every weekday (Mon-Fri) at 10:10.

Run this once, interactively, as an administrator on the machine that has
access to both the internet (for SharePoint/Graph) and the
\\192.168.7.27\share1 network share.

The task must run as a user account that has write access to the UNC
destination share (the built-in SYSTEM account normally cannot reach network
shares), so you will be prompted for that account's credentials.
#>

[CmdletBinding()]
param(
    [string]$TaskName = 'RPA-UpdateGoods-1515',
    [string]$TaskUser = "$env:USERDOMAIN\$env:USERNAME",
    [string]$StartTime = '10:10'
)

$scriptPath = Join-Path $PSScriptRoot 'Get-SharePointExcelTo1515.ps1'
if (-not (Test-Path $scriptPath)) {
    throw "Could not find $scriptPath"
}

$action = New-ScheduledTaskAction -Execute 'powershell.exe' `
    -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$scriptPath`""

$trigger = New-ScheduledTaskTrigger -Weekly `
    -DaysOfWeek Monday, Tuesday, Wednesday, Thursday, Friday `
    -At $StartTime

$settings = New-ScheduledTaskSettingsSet `
    -StartWhenAvailable `
    -DontStopOnIdleEnd `
    -ExecutionTimeLimit (New-TimeSpan -Minutes 30)

$credential = Get-Credential -UserName $TaskUser -Message "Password for the account that will run '$TaskName' (needs access to the destination share)"

Register-ScheduledTask -TaskName $TaskName `
    -Action $action `
    -Trigger $trigger `
    -Settings $settings `
    -User $credential.UserName `
    -Password $credential.GetNetworkCredential().Password `
    -RunLevel Highest `
    -Force

Write-Host "Registered scheduled task '$TaskName' to run weekdays at $StartTime."
