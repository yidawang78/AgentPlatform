param(
    [int]$Port = 3001,
    [string]$FrpsAddr = "",
    [int]$FrpsPort = 7000,
    [int]$FrpsHttpPort = 8080,
    [string]$Token = "",
    [string]$FrpcImage = "fatedier/frpc:latest",
    [string]$ContainerName = "agentplatform-frp-tunnel",
    [switch]$IncludeBackend,
    [switch]$DryRun
)

$ErrorActionPreference = "Stop"

function Assert-LastExitCode {
    param([string]$Message)
    if ($LASTEXITCODE -ne 0) { throw $Message }
}

function Write-Step {
    param([string]$Text)
    Write-Host ">>> $Text" -ForegroundColor Cyan
}

# ── 参数校验 ──────────────────────────────────────────────
if (-not $FrpsAddr) {
    Write-Host @"

frp 高速内网穿透 — 需要一台有公网 IP 的服务器运行 frps（服务端）

使用前准备:
  1. 在公网服务器上部署 frps，参考 docker/frp/frps.ini
  2. 确保服务器防火墙放行端口: $FrpsPort, $FrpsHttpPort, 7500
  3. 在本机配置 docker/frp/frpc.ini 中的 server_addr 和 token
"@ -ForegroundColor Yellow
    Write-Host ""
    $FrpsAddr = Read-Host "请输入 frp 服务器公网 IP"
    if (-not $FrpsAddr) { throw "未提供 frp 服务器地址" }
}

if (-not $Token) {
    $Token = Read-Host "请输入 frp token（与服务端一致）"
    if (-not $Token) { throw "未提供 token" }
}

# ── 检查 Docker ────────────────────────────────────────────
Write-Step "检查 Docker 状态..."
docker version *> $null
Assert-LastExitCode "Docker 不可用，请先启动 Docker Desktop"

# ── 检查本地服务 ───────────────────────────────────────────
$localUrl = "http://127.0.0.1:$Port"
Write-Step "检查本地服务: $localUrl"
try {
    $localStatus = Invoke-WebRequest -UseBasicParsing -Uri $localUrl -TimeoutSec 10
    if ($localStatus.StatusCode -lt 200 -or $localStatus.StatusCode -ge 400) {
        throw "本地服务返回异常状态: $($localStatus.StatusCode)"
    }
} catch {
    throw "本地服务不可达 ($localUrl)，请先启动项目容器"
}

# ── 拉取 frpc 镜像 ─────────────────────────────────────────
Write-Step "拉取 frpc 镜像: $FrpcImage"
docker pull $FrpcImage
Assert-LastExitCode "拉取 frpc 镜像失败"
# 国内加速: 如果拉取失败，尝试镜像站: docker pull docker.m.daocloud.io/snowdreamtech/frpc

# ── 生成 frpc 配置 ─────────────────────────────────────────
$frpcIni = @"
[common]
server_addr = $FrpsAddr
server_port = $FrpsPort
token = $Token

[agentplatform_frontend]
type = http
local_ip = host.docker.internal
local_port = $Port
custom_domains = localhost
"@

if ($IncludeBackend) {
    $frpcIni += @"

[agentplatform_backend]
type = http
local_ip = host.docker.internal
local_port = 7860
custom_domains = localhost
"@
}

if ($DryRun) {
    Write-Host ""
    Write-Host "=== 将使用的 frpc 配置 ===" -ForegroundColor Green
    Write-Host $frpcIni
    Write-Host "==========================" -ForegroundColor Green
    Write-Host ""
    Write-Host "前端公网地址: http://${FrpsAddr}:$FrpsHttpPort"
    if ($IncludeBackend) {
        Write-Host "后端 API 地址: http://${FrpsAddr}:$($FrpsHttpPort + 1)"
    }
    exit 0
}

# ── 启动 frpc ──────────────────────────────────────────────
Write-Step "停止旧容器..."
docker rm -f $ContainerName 2>$null

Write-Step "启动 frp 隧道客户端..."
# 将配置通过挂载传入容器
$frpcConfigDir = Join-Path $PSScriptRoot "frp"
$configFile = Join-Path $frpcConfigDir "frpc.runtime.ini"
Set-Content -Path $configFile -Value $frpcIni -Encoding UTF8

docker run -d `
    --name $ContainerName `
    --restart unless-stopped `
    -v "${frpcConfigDir}/frpc.runtime.ini:/etc/frp/frpc.ini" `
    $FrpcImage

Assert-LastExitCode "启动 frpc 容器失败"

Start-Sleep -Seconds 3

# ── 检查状态 ────────────────────────────────────────────────
Write-Step "检查隧道状态..."
$logs = docker logs $ContainerName --tail 20 2>&1
$logsStr = ($logs | ForEach-Object { $_.ToString() }) -join "`n"

if ($logsStr -match "start proxy success") {
    Write-Host ""
    Write-Host "=============================================" -ForegroundColor Green
    Write-Host "  frp 隧道启动成功！" -ForegroundColor Green
    Write-Host "=============================================" -ForegroundColor Green
    Write-Host ""
    Write-Host "  前端地址:  http://${FrpsAddr}:$FrpsHttpPort"
    if ($IncludeBackend) {
        $backendPort = $FrpsHttpPort + 1
        Write-Host "  后端 API:  http://${FrpsAddr}:${backendPort}"
    }
    Write-Host "  frp 仪表盘: http://${FrpsAddr}:7500"
    Write-Host ""
    Write-Host "常用命令:"
    Write-Host "  docker logs $ContainerName --tail 50"
    Write-Host "  docker restart $ContainerName"
    Write-Host "  docker rm -f $ContainerName"
} else {
    Write-Warning "frp 连接可能有问题，请检查日志:"
    Write-Host $logsStr
    Write-Host ""
    Write-Host "常见问题:"
    Write-Host "  1. 服务器防火墙是否放行端口 $FrpsPort, $FrpsHttpPort"
    Write-Host "  2. frps 服务端是否已启动"
    Write-Host "  3. token 是否与服务端配置一致"
}
