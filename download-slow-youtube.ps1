param(
    [Parameter(Mandatory=$true)]
    [string]$Url,

    [Parameter(Mandatory=$false)]
    [string]$OutputDir = ".\output",

    [Parameter(Mandatory=$false)]
    [ValidateRange(0.1, 2.0)]
    [double]$SlowFactor = 0.8
)

$ErrorActionPreference = "Stop"

Write-Host "YouTube Audio Downloader & Slow-er" -ForegroundColor Cyan
Write-Host "=====================================" -ForegroundColor Cyan
Write-Host ""

# Dependencies
if (-not (Get-Command yt-dlp -ErrorAction SilentlyContinue)) {
    Write-Host "ERROR: yt-dlp not found (winget install yt-dlp)" -ForegroundColor Red
    exit 1
}

if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) {
    Write-Host "ERROR: ffmpeg not found (winget install ffmpeg)" -ForegroundColor Red
    exit 1
}

# Output dir
if (-not (Test-Path $OutputDir)) {
    New-Item -ItemType Directory -Path $OutputDir | Out-Null
}

# --- CLEAN JSON FETCH (no warnings, no progress) ---
Write-Host "Fetching video info..." -ForegroundColor Yellow

$json = & yt-dlp `
    --dump-single-json `
    --no-warnings `
    --no-progress `
    --quiet `
    $Url

if ($LASTEXITCODE -ne 0 -or -not $json) {
    Write-Host "ERROR: Failed to fetch video metadata" -ForegroundColor Red
    exit 1
}

$info = $json | ConvertFrom-Json
$videoTitle = $info.title

# Sanitize filename
$videoTitle = $videoTitle -replace '[<>:"/\\|?*]', ''
$videoTitle = $videoTitle -replace '\s+', ' '
$videoTitle = $videoTitle.Trim()

Write-Host "Title: $videoTitle" -ForegroundColor Cyan
Write-Host ""

$finalOutput = Join-Path $OutputDir "$videoTitle.mp3"

# --- atempo filter (pitch preserved) ---
if ($SlowFactor -lt 0.5) {
    $f1 = [math]::Max(0.5, [math]::Sqrt($SlowFactor))
    $f2 = $SlowFactor / $f1
    $atempo = "atempo=$f1,atempo=$f2"
} else {
    $atempo = "atempo=$SlowFactor"
}

Write-Host "Streaming + slowing to $($SlowFactor * 100)% (pitch preserved)" -ForegroundColor Yellow

# --- STREAM PIPELINE ---
$cmd = @(
    "yt-dlp -f bestaudio -o - `"$Url`"",
    "|",
    "ffmpeg -y -i pipe:0 -vn -filter:a `"$atempo`" -b:a 320k `"$finalOutput`""
) -join " "

cmd /c $cmd

if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: ffmpeg pipeline failed" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "Done." -ForegroundColor Green
Write-Host "Saved to: $finalOutput" -ForegroundColor Cyan

$file = Get-Item $finalOutput
Write-Host "Size: $([math]::Round($file.Length / 1MB, 2)) MB"
