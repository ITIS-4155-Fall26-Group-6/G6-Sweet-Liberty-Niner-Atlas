[CmdletBinding()]
param(
    [switch]$RemoveData
)

$ErrorActionPreference = "Stop"

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$runtimeRoot = Join-Path $repoRoot ".test-tmp\email-notifications"
$frontendPidPath = Join-Path $runtimeRoot "frontend.pid"
$mailboxPidPath = Join-Path $runtimeRoot "mailbox.pid"

function Stop-OwnedProcess {
    param([string]$PidPath, [string]$CommandPattern, [string]$Description)
    if (-not (Test-Path -LiteralPath $PidPath)) {
        return
    }
    $ownedPid = [int](Get-Content -LiteralPath $PidPath -Raw)
    $ownedProcess = Get-CimInstance Win32_Process -Filter "ProcessId=$ownedPid" -ErrorAction SilentlyContinue
    if ($ownedProcess -and $ownedProcess.Name -match "python" -and $ownedProcess.CommandLine -match $CommandPattern) {
        Stop-Process -Id $ownedPid
        Write-Host "Stopped the $Description process."
    }
    Remove-Item -LiteralPath $PidPath -Force
}

Stop-OwnedProcess -PidPath $frontendPidPath -CommandPattern "http\.server\s+5500" -Description "email-test frontend"
Stop-OwnedProcess -PidPath $mailboxPidPath -CommandPattern "local_mailbox\.py" -Description "local mailbox"

if ($RemoveData -and (Test-Path -LiteralPath $runtimeRoot)) {
    $resolvedRuntimeRoot = (Resolve-Path $runtimeRoot).Path
    $expectedRuntimeRoot = Join-Path $repoRoot ".test-tmp\email-notifications"
    if ($resolvedRuntimeRoot -ne $expectedRuntimeRoot) {
        throw "Refusing to remove an unexpected runtime directory: $resolvedRuntimeRoot"
    }
    Remove-Item -LiteralPath $resolvedRuntimeRoot -Recurse -Force
    Write-Host "Removed captured messages and email-test runtime files."
}

Write-Host "Local email test mode is stopped."
