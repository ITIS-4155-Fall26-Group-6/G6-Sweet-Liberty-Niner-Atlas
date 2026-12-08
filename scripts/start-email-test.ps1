[CmdletBinding()]
param(
    [switch]$Reset
)

$ErrorActionPreference = "Stop"

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$backendRoot = Join-Path $repoRoot "backend"
$runtimeRoot = Join-Path $repoRoot ".test-tmp\email-notifications"
$mailboxRoot = Join-Path $runtimeRoot "mailbox"
$mailboxPidPath = Join-Path $runtimeRoot "mailbox.pid"
$mailboxLogPath = Join-Path $runtimeRoot "mailbox.log"
$mailboxErrorPath = Join-Path $runtimeRoot "mailbox-error.log"
$mailboxScript = Join-Path $PSScriptRoot "local_mailbox.py"
$frontendPidPath = Join-Path $runtimeRoot "frontend.pid"

function Test-LocalPort {
    param([int]$Port)
    $client = [System.Net.Sockets.TcpClient]::new()
    try {
        $connection = $client.ConnectAsync("127.0.0.1", $Port)
        return $connection.Wait(250) -and $client.Connected
    }
    catch {
        return $false
    }
    finally {
        $client.Dispose()
    }
}

function Wait-ForHttp {
    param([string]$Uri, [string]$ServiceName)
    foreach ($attempt in 1..40) {
        try {
            $response = Invoke-WebRequest -UseBasicParsing -Uri $Uri -TimeoutSec 1
            if ($response.StatusCode -ge 200 -and $response.StatusCode -lt 500) {
                return
            }
        }
        catch {
            Start-Sleep -Milliseconds 250
        }
    }
    throw "$ServiceName did not become ready at $Uri."
}

function Stop-OwnedProcess {
    param([string]$PidPath, [string]$CommandPattern, [string]$Description)
    if (-not (Test-Path -LiteralPath $PidPath)) {
        return
    }
    $ownedPid = [int](Get-Content -LiteralPath $PidPath -Raw)
    $ownedProcess = Get-CimInstance Win32_Process -Filter "ProcessId=$ownedPid" -ErrorAction SilentlyContinue
    if ($ownedProcess -and $ownedProcess.Name -match "python" -and $ownedProcess.CommandLine -match $CommandPattern) {
        Stop-Process -Id $ownedPid
        Write-Host "Stopped the previous $Description process."
    }
    Remove-Item -LiteralPath $PidPath -Force
}

$pythonCommand = Get-Command python -ErrorAction SilentlyContinue
if (-not $pythonCommand) {
    throw "Python is required and must be available as 'python'."
}
$pythonPath = $pythonCommand.Source

if (Test-LocalPort -Port 8000) {
    throw "Port 8000 is already in use. Stop the existing backend before starting email test mode."
}

New-Item -ItemType Directory -Path $runtimeRoot -Force | Out-Null
$resolvedRuntimeRoot = (Resolve-Path $runtimeRoot).Path
$expectedRuntimeRoot = Join-Path $repoRoot ".test-tmp\email-notifications"
if ($resolvedRuntimeRoot -ne $expectedRuntimeRoot) {
    throw "Refusing to use an unexpected runtime directory: $resolvedRuntimeRoot"
}

if ($Reset) {
    Stop-OwnedProcess -PidPath $mailboxPidPath -CommandPattern "local_mailbox\.py" -Description "local mailbox"
    if (Test-Path -LiteralPath $mailboxRoot) {
        Remove-Item -LiteralPath $mailboxRoot -Recurse -Force
    }
}

$mailboxReady = $false
if ((Test-LocalPort -Port 8025) -and (Test-LocalPort -Port 1025)) {
    try {
        $mailboxInfo = Invoke-RestMethod -Uri "http://127.0.0.1:8025/api/messages" -TimeoutSec 2
        $mailboxReady = $mailboxInfo.service -eq "niner-atlas-local-mailbox"
    }
    catch {
        $mailboxReady = $false
    }
    if (-not $mailboxReady) {
        throw "Ports 8025 and 1025 are occupied by another service. Stop it before starting email test mode."
    }
}
elseif ((Test-LocalPort -Port 8025) -or (Test-LocalPort -Port 1025)) {
    throw "Only one local mailbox port is available. Free ports 8025 and 1025 before continuing."
}

if (-not $mailboxReady) {
    Write-Host "Starting the project local email inbox..."
    New-Item -ItemType Directory -Path $mailboxRoot -Force | Out-Null
    $mailboxArguments = "`"$mailboxScript`" --storage `"$mailboxRoot`""
    $mailbox = Start-Process `
        -FilePath $pythonPath `
        -ArgumentList $mailboxArguments `
        -WorkingDirectory $repoRoot `
        -WindowStyle Hidden `
        -RedirectStandardOutput $mailboxLogPath `
        -RedirectStandardError $mailboxErrorPath `
        -PassThru
    Set-Content -LiteralPath $mailboxPidPath -Value $mailbox.Id
    Wait-ForHttp -Uri "http://127.0.0.1:8025/api/messages" -ServiceName "Local email inbox"
}
else {
    Write-Host "Using the project local inbox already running on port 8025."
}

if (-not (Test-LocalPort -Port 5500)) {
    Write-Host "Starting the frontend on http://127.0.0.1:5500..."
    $frontend = Start-Process `
        -FilePath $pythonPath `
        -ArgumentList "-m http.server 5500 --bind 127.0.0.1 --directory `"$repoRoot`"" `
        -WorkingDirectory $repoRoot `
        -WindowStyle Hidden `
        -PassThru
    Set-Content -LiteralPath $frontendPidPath -Value $frontend.Id
    Wait-ForHttp -Uri "http://127.0.0.1:5500/profile.html" -ServiceName "Frontend"
}
else {
    Write-Host "Using the frontend already running on port 5500."
}

$env:NOTIFICATION_ENCRYPTION_KEY = "local-email-test-encryption-key-32-characters"
$env:APP_PUBLIC_URL = "http://127.0.0.1:5500"
$env:SMTP_HOST = "127.0.0.1"
$env:SMTP_PORT = "1025"
$env:SMTP_USERNAME = ""
$env:SMTP_PASSWORD = ""
$env:SMTP_FROM_EMAIL = "Niner Atlas <notifications@niner-atlas.local>"
$env:SMTP_STARTTLS = "false"
$env:NOTIFICATIONS_ENABLED = "true"

Push-Location $backendRoot
try {
    Write-Host "Checking the normal local database migration..."
    & $pythonPath -m alembic -c alembic.ini current --check-heads
    if ($LASTEXITCODE -ne 0) {
        throw "The normal local database is not at the current migration head. Apply migrations deliberately before using email test mode."
    }

    Write-Host ""
    Write-Host "Local email test mode is ready:" -ForegroundColor Green
    Write-Host "  Niner Atlas: http://127.0.0.1:5500/signup.html"
    Write-Host "  Local inbox: http://127.0.0.1:8025"
    Write-Host "  API documentation: http://127.0.0.1:8000/docs"
    Write-Host ""
    Write-Host "Create an account, verify its email in the local inbox, then use Send test on the Profile page."
    Write-Host "Press Ctrl+C to stop the API. Run .\scripts\stop-email-test.ps1 from the repository root afterward."
    Write-Host ""
    & $pythonPath -m uvicorn main:app --host 127.0.0.1 --port 8000
}
finally {
    Pop-Location
}
