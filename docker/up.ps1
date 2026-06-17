Push-Location -Path $PSScriptRoot

# 预先拉取基础镜像，提高构建稳定性
$baseImages = "python:3.10-slim", "nginx:latest", "node:20-alpine", "mysql:8.0", "redis:7.0.4"
foreach ($img in $baseImages) {
    if (-not (docker image inspect $img -ErrorAction SilentlyContinue)) {
        Write-Output "Pulling $img ..."
        docker pull $img
    } else {
        Write-Output "Image $img already exists locally, skipping pull."
    }
}

# 在 Windows 下，用 PowerShell 一键构建并启动
docker compose -f docker-compose.yml up --build -d
Write-Output "Services started. Use: docker compose -f docker-compose.yml ps"

Pop-Location
