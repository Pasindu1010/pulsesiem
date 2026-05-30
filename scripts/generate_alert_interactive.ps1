param(
    [string]$ApiBaseUrl = "http://127.0.0.1:5000",
    [string]$LogPath = "",
    [switch]$NoIngest
)

$ErrorActionPreference = "Stop"

if ([string]::IsNullOrWhiteSpace($LogPath)) {
    $defaultFromScript = Join-Path $PSScriptRoot "..\data\sample_logs.txt"
    $LogPath = [System.IO.Path]::GetFullPath($defaultFromScript)
}

function New-SyslogTs {
    return (Get-Date).ToString("MMM dd HH:mm:ss", [System.Globalization.CultureInfo]::InvariantCulture)
}

function Append-LogLine {
    param([string]$Line)
    Add-Content -Path $LogPath -Value $Line
    Write-Host "[APPEND] $Line" -ForegroundColor Cyan
}

function Get-LatestAlertId {
    try {
        $rows = Invoke-RestMethod -Uri "$ApiBaseUrl/api/alerts?limit=1"
        if ($rows -and $rows.Count -gt 0) {
            return [int]$rows[0].id
        }
    }
    catch {
        Write-Host "[WARN] Could not fetch current alert ID: $($_.Exception.Message)" -ForegroundColor Yellow
    }
    return 0
}

function Run-IngestIfNeeded {
    if ($NoIngest) {
        return
    }
    try {
        $res = Invoke-RestMethod -Uri "$ApiBaseUrl/api/ingest" -Method Post
        Write-Host "[INGEST] logs=$($res.logs_parsed) alerts=$($res.alerts_found)" -ForegroundColor DarkCyan
    }
    catch {
        Write-Host "[WARN] Ingest call failed: $($_.Exception.Message)" -ForegroundColor Yellow
    }
}

function Test-ExpectedRule {
    param(
        [int]$BeforeId,
        [string]$ExpectedRule
    )

    try {
        $rows = Invoke-RestMethod -Uri "$ApiBaseUrl/api/alerts?limit=200"
        $newRows = @($rows | Where-Object { [int]$_.id -gt $BeforeId })

        if ($newRows.Count -eq 0) {
            Write-Host "[FAIL] No new alerts found after generation." -ForegroundColor Red
            return
        }

        $hit = $newRows | Where-Object { $_.rule_name -eq $ExpectedRule }
        if ($hit) {
            $top = $hit | Select-Object -First 1
            Write-Host "[PASS] Rule fired: $($top.rule_name) | severity=$($top.severity) | user=$($top.user) | ip=$($top.ip_address)" -ForegroundColor Green
        }
        else {
            $seen = ($newRows | Select-Object -ExpandProperty rule_name -Unique) -join ", "
            Write-Host "[FAIL] Expected '$ExpectedRule' not found. New rules seen: $seen" -ForegroundColor Red
        }
    }
    catch {
        Write-Host "[FAIL] Alert verification failed: $($_.Exception.Message)" -ForegroundColor Red
    }
}

if (-not (Test-Path $LogPath)) {
    Write-Host "[ERROR] Log file not found: $LogPath" -ForegroundColor Red
    Write-Host "Run script from project root or pass -LogPath." -ForegroundColor Yellow
    exit 1
}

Write-Host "Interactive Alert Generator" -ForegroundColor Magenta
Write-Host "API: $ApiBaseUrl" -ForegroundColor DarkGray
Write-Host "Log: $LogPath" -ForegroundColor DarkGray
if ($NoIngest) {
    Write-Host "Mode: Append only (monitor must be enabled in app)" -ForegroundColor Yellow
}
else {
    Write-Host "Mode: Append + /api/ingest after each action" -ForegroundColor Green
}
Write-Host ""

$bfIp = "44.44.44.44"
$bfUser = "admin"
$bfCount = 0

while ($true) {
    Write-Host "----------------------------------------"
    Write-Host "Choose one alert to generate:" -ForegroundColor White
    Write-Host "1) SSH failed login" -ForegroundColor Gray
    Write-Host "2) Invalid user login" -ForegroundColor Gray
    Write-Host "3) External successful login" -ForegroundColor Gray
    Write-Host "4) Sensitive file access (sudo /etc/shadow)" -ForegroundColor Gray
    Write-Host "5) After-hours login" -ForegroundColor Gray
    Write-Host "6) Brute-force step (adds 1 fail for same IP, need 5)" -ForegroundColor Gray
    Write-Host "7) Root login success" -ForegroundColor Gray
    Write-Host "8) Exit" -ForegroundColor Gray

    $choice = Read-Host "Enter option number"
    if ([string]::IsNullOrWhiteSpace($choice)) {
        Write-Host "No option entered. Choose 1-8." -ForegroundColor Yellow
        continue
    }

    if ($choice -eq "8") {
        Write-Host "Exiting." -ForegroundColor Magenta
        break
    }

    $beforeId = Get-LatestAlertId
    $pidBase = Get-Random -Minimum 1000 -Maximum 9999
    $expectedRule = ""

    switch ($choice) {
        "1" {
            $line = "$(New-SyslogTs) server01 sshd[$pidBase]: Failed password for root from 8.8.8.8 port 22"
            Append-LogLine -Line $line
            $expectedRule = "SSH_FAILED_LOGIN"
        }
        "2" {
            $line = "$(New-SyslogTs) server01 sshd[$pidBase]: Failed password for invalid user oracle from 5.5.5.5 port 22"
            Append-LogLine -Line $line
            $expectedRule = "INVALID_USER_LOGIN"
        }
        "3" {
            $line = "$(New-SyslogTs) server01 sshd[$pidBase]: Accepted password for alice from 203.0.113.10 port 22"
            Append-LogLine -Line $line
            $expectedRule = "LOGIN_FROM_EXTERNAL_IP"
        }
        "4" {
            $line = "$(New-SyslogTs) server01 sudo[$pidBase]: john : TTY=pts/1 ; PWD=/etc ; USER=root ; COMMAND=/bin/cat /etc/shadow"
            Append-LogLine -Line $line
            $expectedRule = "SENSITIVE_FILE_ACCESS"
        }
        "5" {
            $d = Get-Date
            $ts = $d.ToString("MMM dd", [System.Globalization.CultureInfo]::InvariantCulture) + " 23:30:00"
            $line = "$ts server01 sshd[$pidBase]: Accepted password for dev from 192.168.1.20 port 22"
            Append-LogLine -Line $line
            $expectedRule = "AFTER_HOURS_LOGIN"
        }
        "6" {
            $bfCount++
            $line = "$(New-SyslogTs) server01 sshd[$pidBase]: Failed password for $bfUser from $bfIp port 22"
            Append-LogLine -Line $line
            if ($bfCount -ge 5) {
                $expectedRule = "BRUTE_FORCE_DETECTED"
                Write-Host "[INFO] Brute-force threshold reached (5/5)." -ForegroundColor DarkYellow
                $bfCount = 0
            }
            else {
                $expectedRule = "SSH_FAILED_LOGIN"
                Write-Host "[INFO] Brute-force progress: $bfCount/5" -ForegroundColor DarkYellow
            }
        }
        "7" {
            $line = "$(New-SyslogTs) server01 sshd[$pidBase]: Accepted password for root from 198.51.100.77 port 22"
            Append-LogLine -Line $line
            $expectedRule = "ROOT_LOGIN_SUCCESS"
        }
        default {
            Write-Host "Invalid option. Try again." -ForegroundColor Yellow
            continue
        }
    }

    if ([string]::IsNullOrWhiteSpace($expectedRule)) {
        Write-Host "[WARN] No expected rule set; skipping verification." -ForegroundColor Yellow
        continue
    }

    Run-IngestIfNeeded
    Start-Sleep -Milliseconds 400
    Test-ExpectedRule -BeforeId $beforeId -ExpectedRule $expectedRule
    Write-Host ""
}
