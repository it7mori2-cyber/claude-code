<#
Downloads the Excel file behind a SharePoint/OneDrive sharing link (via Microsoft Graph,
app-only client-credentials auth) and saves it to a network share with a fixed file name.

Intended to run unattended on weekdays at 10:10 via Windows Task Scheduler
(see Register-ScheduledTask.ps1 in this folder).

Prerequisites:
  - Azure AD app registration with Microsoft Graph APPLICATION permission
    Files.Read.All (or Sites.Read.All), admin consented.
  - A client secret for that app, stored in the environment variable named by
    ClientSecretEnvVarName in config.json (NOT committed to source control).
  - config.json in this folder (copy config.example.json and fill in real values).
  - The account running the scheduled task must have write access to
    DestinationDirectory (a UNC path), which usually means the task must run
    as a domain user with share access, not as SYSTEM.

See README.md for full setup steps.
#>

[CmdletBinding()]
param(
    [string]$ConfigPath = (Join-Path $PSScriptRoot 'config.json'),
    [int]$MaxRetries = 3,
    [int]$RetryDelaySeconds = 15
)

$ErrorActionPreference = 'Stop'

$logDir = Join-Path $PSScriptRoot 'logs'
if (-not (Test-Path $logDir)) { New-Item -ItemType Directory -Path $logDir | Out-Null }
$logFile = Join-Path $logDir ("{0:yyyy-MM-dd}.log" -f (Get-Date))

function Write-Log {
    param([string]$Message, [string]$Level = 'INFO')
    $line = "{0:yyyy-MM-dd HH:mm:ss} [{1}] {2}" -f (Get-Date), $Level, $Message
    Write-Host $line
    Add-Content -Path $logFile -Value $line
}

function Invoke-WithRetry {
    param([scriptblock]$Action, [string]$StepName)
    $attempt = 0
    while ($true) {
        $attempt++
        try {
            return & $Action
        } catch {
            Write-Log "$StepName failed on attempt $attempt/$MaxRetries : $($_.Exception.Message)" 'WARN'
            if ($attempt -ge $MaxRetries) {
                Write-Log "$StepName gave up after $attempt attempts" 'ERROR'
                throw
            }
            Start-Sleep -Seconds $RetryDelaySeconds
        }
    }
}

try {
    if (-not (Test-Path $ConfigPath)) {
        throw "Config file not found: $ConfigPath (copy config.example.json to config.json and fill in real values)"
    }
    $config = Get-Content -Path $ConfigPath -Raw | ConvertFrom-Json

    $clientSecret = [Environment]::GetEnvironmentVariable($config.ClientSecretEnvVarName)
    if ([string]::IsNullOrWhiteSpace($clientSecret)) {
        throw "Client secret environment variable '$($config.ClientSecretEnvVarName)' is not set"
    }

    Write-Log "Starting SharePoint Excel retrieval for '$($config.DestinationFileNameBase)'"

    # 1. Acquire an app-only Microsoft Graph access token (client credentials flow)
    $tokenUri = "https://login.microsoftonline.com/$($config.TenantId)/oauth2/v2.0/token"
    $tokenBody = @{
        client_id     = $config.ClientId
        client_secret = $clientSecret
        scope         = 'https://graph.microsoft.com/.default'
        grant_type    = 'client_credentials'
    }
    $tokenResponse = Invoke-WithRetry -StepName 'Token acquisition' -Action {
        Invoke-RestMethod -Method Post -Uri $tokenUri -Body $tokenBody -ContentType 'application/x-www-form-urlencoded'
    }
    $accessToken = $tokenResponse.access_token
    $authHeader = @{ Authorization = "Bearer $accessToken" }

    # 2. Resolve the sharing link to a Graph driveItem
    #    https://learn.microsoft.com/graph/api/shares-get
    $bytes = [System.Text.Encoding]::UTF8.GetBytes($config.ShareUrl)
    $base64 = [Convert]::ToBase64String($bytes)
    $encodedShareToken = 'u!' + $base64.TrimEnd('=').Replace('/', '_').Replace('+', '-')

    $driveItem = Invoke-WithRetry -StepName 'Resolve share link' -Action {
        Invoke-RestMethod -Method Get -Headers $authHeader `
            -Uri "https://graph.microsoft.com/v1.0/shares/$encodedShareToken/driveItem?`$select=name,file,size"
    }
    Write-Log "Resolved shared file: $($driveItem.name) ($($driveItem.size) bytes)"

    $sourceExtension = [System.IO.Path]::GetExtension($driveItem.name)
    if ([string]::IsNullOrWhiteSpace($sourceExtension)) { $sourceExtension = '.xlsx' }

    # 3. Download the file content
    $tempFile = Join-Path ([System.IO.Path]::GetTempPath()) ("1515_{0:yyyyMMddHHmmss}{1}" -f (Get-Date), $sourceExtension)
    Invoke-WithRetry -StepName 'Download content' -Action {
        Invoke-WebRequest -Method Get -Headers $authHeader `
            -Uri "https://graph.microsoft.com/v1.0/shares/$encodedShareToken/driveItem/content" `
            -OutFile $tempFile
    }

    # 4. Save to the destination share with the fixed file name
    if (-not (Test-Path $config.DestinationDirectory)) {
        throw "Destination directory not reachable: $($config.DestinationDirectory)"
    }
    $destinationPath = Join-Path $config.DestinationDirectory ($config.DestinationFileNameBase + $sourceExtension)
    Copy-Item -Path $tempFile -Destination $destinationPath -Force
    Remove-Item -Path $tempFile -Force -ErrorAction SilentlyContinue

    Write-Log "Saved file to $destinationPath"
    Write-Log 'Completed successfully'
} catch {
    Write-Log "FAILED: $($_.Exception.Message)" 'ERROR'
    throw
}
