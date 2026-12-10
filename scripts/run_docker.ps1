<#
.SYNOPSIS
    Khoi dong tron bo M24 (PostgreSQL + FastAPI/AI Engine + Frontend Vue 3) bang 1 lenh Docker.
.EXAMPLE
    .\scripts\run_docker.ps1
    .\scripts\run_docker.ps1 -Rebuild
    .\scripts\run_docker.ps1 -Down
#>
param(
    [switch]$Rebuild,
    [switch]$Down,
    [switch]$ResetDb
)

$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $RepoRoot

if ($Down) {
    if ($ResetDb) {
        Write-Host "[M24] Stopping containers and removing DB/storage volumes..." -ForegroundColor Yellow
        docker compose down -v
    } else {
        Write-Host "[M24] Stopping containers (keeping DB/storage volumes)..." -ForegroundColor Yellow
        docker compose down
    }
    exit $LASTEXITCODE
}

# Avoid port 5432 collision if a local PostgreSQL service is already listening on host
if (-not $env:POSTGRES_PORT) {
    $port5432InUse = $false
    try {
        $client = New-Object System.Net.Sockets.TcpClient
        $iar = $client.BeginConnect("127.0.0.1", 5432, $null, $null)
        $port5432InUse = $iar.AsyncWaitHandle.WaitOne(300) -and $client.Connected
        $client.Close()
    } catch {
        $port5432InUse = $false
    }
    if ($port5432InUse) {
        $env:POSTGRES_PORT = "5433"
        Write-Host "[M24] Detected local PostgreSQL on 5432 -> mapping Docker Postgres to host port 5433." -ForegroundColor Yellow
    } else {
        $env:POSTGRES_PORT = "5432"
    }
}

if (-not (Test-Path (Join-Path $RepoRoot "best-mvp.pt"))) {
    Write-Warning "[M24] Khong tim thay 'best-mvp.pt' o thu muc goc! Auto-labeling YOLO se khong chay duoc cho den khi dat file weights vao thu muc goc."
}

$composeArgs = @("compose", "up", "-d", "--wait")
if ($Rebuild) {
    $composeArgs = @("compose", "up", "-d", "--build", "--wait")
}

Write-Host "[M24] Running: docker $($composeArgs -join ' ')" -ForegroundColor Cyan
docker @composeArgs

Write-Host ""
Write-Host "=== M24 FULL-STACK READY ===" -ForegroundColor Green
Write-Host "  Frontend Web App (Vue 3) : http://localhost:5173"
Write-Host "  Backend Swagger UI       : http://localhost:8000/docs"
Write-Host "  Backend Health Check     : http://localhost:8000/health"
Write-Host "  MinIO Console (Images)   : http://localhost:9001 (minioadmin / minioadmin123)"
Write-Host "  MinIO S3 API             : http://localhost:9000 (bucket: m24-images)"
Write-Host "  PostgreSQL (Docker host) : localhost:$($env:POSTGRES_PORT) (m24_db / m24_user / m24_pass)"
Write-Host ""
docker compose ps
