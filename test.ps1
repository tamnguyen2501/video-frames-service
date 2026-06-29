# Test nhanh video-frames-service (PowerShell)
# Cách dùng:
#   .\test.ps1 -BaseUrl "http://localhost:8000" -ServiceKey "change-me" -VideoUrl "https://youtu.be/xxxx"
#   .\test.ps1 -BaseUrl "https://video-xxx.up.railway.app" -ServiceKey "<key>" -VideoUrl "https://youtu.be/xxxx"

param(
    [string]$BaseUrl   = "http://localhost:8000",
    [string]$ServiceKey = "change-me",
    [string]$VideoUrl  = "https://www.youtube.com/watch?v=aqz-KE-bpKQ",  # video ngắn để test
    [int]$EverySec     = 3,
    [int]$MaxFrames    = 10
)

Write-Host "1) Health check..." -ForegroundColor Cyan
$health = Invoke-RestMethod -Uri "$BaseUrl/health" -Method Get
$health | ConvertTo-Json

Write-Host "`n2) Lay frames tu video..." -ForegroundColor Cyan
$body = @{ url = $VideoUrl; every_sec = $EverySec; max_frames = $MaxFrames } | ConvertTo-Json
$resp = Invoke-RestMethod -Uri "$BaseUrl/frames" -Method Post `
    -Headers @{ "x-api-key" = $ServiceKey } `
    -ContentType "application/json" -Body $body

Write-Host ("So frame lay duoc: {0}" -f $resp.count) -ForegroundColor Green
if ($resp.count -gt 0) {
    Write-Host ("Do dai base64 frame dau tien: {0} ky tu" -f $resp.frames_b64[0].Length)
    # Luu frame dau tien ra file de mat thuong kiem tra
    [IO.File]::WriteAllBytes("$PSScriptRoot\frame_0.jpg", [Convert]::FromBase64String($resp.frames_b64[0]))
    Write-Host "Da luu frame_0.jpg de kiem tra bang mat." -ForegroundColor Green
}
