param(
  [int]$MaxAttempts = 5,
  [int]$InitialDelaySec = 5,
  [string]$Model = "qwen2.5:1.5b"
)

$ErrorActionPreference = "Stop"

function Invoke-WithRetry {
  param(
    [Parameter(Mandatory = $true)][scriptblock]$Action,
    [Parameter(Mandatory = $true)][string]$Label,
    [int]$Attempts = 5,
    [int]$DelaySec = 5
  )

  $delay = $DelaySec
  for ($i = 1; $i -le $Attempts; $i++) {
    try {
      Write-Host "[$Label] attempt $i/$Attempts"
      & $Action
      Write-Host "[$Label] success"
      return
    } catch {
      if ($i -eq $Attempts) {
        throw
      }
      Write-Warning "[$Label] failed: $($_.Exception.Message)"
      Write-Host "[$Label] retrying in $delay sec..."
      Start-Sleep -Seconds $delay
      $delay = [Math]::Min($delay * 2, 60)
    }
  }
}

if (-not (Test-Path ".env.docker")) {
  if (Test-Path ".env.docker.example") {
    Copy-Item ".env.docker.example" ".env.docker"
    Write-Host "[env] created .env.docker from .env.docker.example"
  } else {
    throw ".env.docker.example not found."
  }
}

Invoke-WithRetry -Label "docker compose up --build" -Attempts $MaxAttempts -DelaySec $InitialDelaySec -Action {
  docker compose up -d --build
  if ($LASTEXITCODE -ne 0) { throw "docker compose up failed with exit code $LASTEXITCODE" }
}

Invoke-WithRetry -Label "ollama pull $Model" -Attempts $MaxAttempts -DelaySec $InitialDelaySec -Action {
  docker compose exec ollama ollama pull $Model
  if ($LASTEXITCODE -ne 0) { throw "ollama pull failed with exit code $LASTEXITCODE" }
}

Write-Host ""
Write-Host "Services are up. Open: http://localhost:8000/"
