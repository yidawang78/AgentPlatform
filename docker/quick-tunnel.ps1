param(
    [int]$Port = 3001,
    [string]$ContainerName = "agentplatform-public-tunnel",
    [string]$CloudflaredImage = "cloudflare/cloudflared:latest",
    [int]$WaitSeconds = 60,
    [int]$MaxTunnelAttempts = 1,
    [ValidateSet("quic", "http2", "auto")]
    [string]$Protocol = "quic",
    [Alias("RequirePublicCheck")]
    [switch]$VerifyPublicUrl,
    [Alias("NoVerifyApi")]
    [switch]$VerifyApi
)

$ErrorActionPreference = "Stop"

function Assert-LastExitCode {
    param([string]$Message)

    if ($LASTEXITCODE -ne 0) {
        throw $Message
    }
}

function Test-Url {
    param(
        [string]$Url,
        [int]$Attempts = 1,
        [int]$DelaySeconds = 3
    )

    for ($attempt = 1; $attempt -le $Attempts; $attempt++) {
        $curl = Get-Command curl.exe -ErrorAction SilentlyContinue
        if ($curl) {
            $statusText = & curl.exe -L -s -o NUL -w "%{http_code}" --max-time 20 $Url 2>$null
            if ($LASTEXITCODE -eq 0 -and $statusText -match "^\d{3}$") {
                return [int]$statusText
            }
        }
        else {
            try {
                $response = Invoke-WebRequest -UseBasicParsing -Uri $Url -TimeoutSec 20
                return [int]$response.StatusCode
            }
            catch {
                if ($attempt -eq $Attempts) {
                    Write-Warning "$Url check failed: $($_.Exception.Message)"
                }
            }
        }

        if ($attempt -lt $Attempts) {
            Start-Sleep -Seconds $DelaySeconds
        }
    }

    Write-Warning "$Url check failed."
    return $null
}

function Get-TunnelUrlFromLogs {
    param([string]$Name)

    $previousErrorActionPreference = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        $logs = (& docker logs $Name 2>&1 | ForEach-Object { $_.ToString() }) -join [Environment]::NewLine
    }
    finally {
        $ErrorActionPreference = $previousErrorActionPreference
    }

    if ($logs -match "https://[a-zA-Z0-9-]+\.trycloudflare\.com") {
        return $Matches[0]
    }

    return $null
}

function Remove-TunnelContainer {
    param([string]$Name)

    $existingTunnel = docker ps -a --format "{{.Names}}" | Where-Object { $_ -eq $Name }
    if ($existingTunnel) {
        Write-Host "Removing existing tunnel container: $Name"
        docker rm -f $Name | Out-Host
        Assert-LastExitCode "Failed to remove existing tunnel container: $Name"
    }
}

Write-Host "Checking Docker..."
docker version *> $null
Assert-LastExitCode "Docker is not available. Start Docker Desktop and try again."

$localUrl = "http://127.0.0.1:$Port"
Write-Host "Checking local service: $localUrl"
$localStatus = Test-Url $localUrl -Attempts 1
if (-not $localStatus -or $localStatus -lt 200 -or $localStatus -ge 400) {
    throw "Local service is not reachable on $localUrl. Start the project Docker containers first, or pass -Port <port>."
}

Write-Host "Ensuring cloudflared image exists: $CloudflaredImage"
docker image inspect $CloudflaredImage *> $null
if ($LASTEXITCODE -ne 0) {
    docker pull $CloudflaredImage
    Assert-LastExitCode "Failed to pull image: $CloudflaredImage"
}

$targetUrl = "http://host.docker.internal:$Port"
$publicUrl = $null
$publicStatus = $null

for ($tunnelAttempt = 1; $tunnelAttempt -le $MaxTunnelAttempts; $tunnelAttempt++) {
    Remove-TunnelContainer -Name $ContainerName

    Write-Host "Creating Cloudflare Quick Tunnel to $targetUrl (protocol: $Protocol, attempt $tunnelAttempt/$MaxTunnelAttempts)"
    if ($Protocol -ne "auto") {
        $containerId = docker run -d --name $ContainerName --restart unless-stopped $CloudflaredImage tunnel --no-autoupdate --protocol $Protocol --url $targetUrl
    } else {
        $containerId = docker run -d --name $ContainerName --restart unless-stopped $CloudflaredImage tunnel --no-autoupdate --url $targetUrl
    }
    Assert-LastExitCode "Failed to create tunnel container."
    Write-Host "Tunnel container started: $containerId"

    $deadline = (Get-Date).AddSeconds($WaitSeconds)
    $publicUrl = $null
    while ((Get-Date) -lt $deadline) {
        $publicUrl = Get-TunnelUrlFromLogs -Name $ContainerName
        if ($publicUrl) {
            break
        }

        Start-Sleep -Seconds 2
    }

    if (-not $publicUrl) {
        Write-Warning "Timed out waiting for Cloudflare Quick Tunnel URL."
        if ($tunnelAttempt -eq $MaxTunnelAttempts) {
            Write-Host "Recent tunnel logs:"
            docker logs $ContainerName --tail 120
            throw "Timed out waiting for Cloudflare Quick Tunnel URL."
        }

        continue
    }

    Write-Host "Checking public URL: $publicUrl"
    $publicStatus = Test-Url $publicUrl -Attempts 4 -DelaySeconds 3
    if ($publicStatus -ge 200 -and $publicStatus -lt 400) {
        break
    }

    Write-Warning "Public URL was created, but it is not reachable yet."
    if ($tunnelAttempt -eq $MaxTunnelAttempts) {
        if ($VerifyPublicUrl) {
            throw "Failed to create a reachable Cloudflare Quick Tunnel after $MaxTunnelAttempts attempt(s). Last URL: $publicUrl"
        }

        Write-Warning "Returning the latest tunnel URL without strict local public verification. The URL can still be reachable from other networks."
        break
    }
}

if ($VerifyApi) {
    $apiUrl = "$publicUrl/api/v1/all"
    Write-Host "Verifying API URL: $apiUrl"
    $apiStatus = Test-Url $apiUrl -Attempts 2 -DelaySeconds 3
    if (-not $apiStatus -or $apiStatus -lt 200 -or $apiStatus -ge 400) {
        Write-Warning "API check did not return a 2xx/3xx status. If this endpoint is not available, omit -VerifyApi."
    }
} else {
    Write-Host "Skipping API check (use -VerifyApi to enable)."
}

Write-Host ""
Write-Host "Cloudflare Quick Tunnel is ready."
Write-Host "Public URL: $publicUrl"
Write-Host ""
Write-Host "Useful commands:"
Write-Host "  docker logs $ContainerName --tail 100"
Write-Host "  docker stop $ContainerName"
Write-Host "  docker start $ContainerName"
Write-Host "  docker rm -f $ContainerName"
Write-Host ""
Write-Host "NOTE: If access is slow, try switching protocol with -Protocol quic or -Protocol http2."
Write-Host "For much faster access, consider frp: .\frp-tunnel.ps1 -FrpsAddr <YOUR_SERVER_IP>"
