# Windows: installs the engine packages (same job as kurulum.sh).
# Needs Node 22.12+, Python 3, ffmpeg, Google Chrome, Git for Windows (Git Bash runs the scene scripts).
# Run:  powershell -ExecutionPolicy Bypass -File .\kurulum.ps1
$ErrorActionPreference = "Stop"
if (-not (Get-Command node -ErrorAction SilentlyContinue)) { throw "Node.js bulunamadi" }
$nodeVersion = [version]((& node --version).TrimStart("v"))
if ($nodeVersion -lt [version]"22.12.0") { throw "Node.js 22.12+ gerekli; bulunan: $nodeVersion" }
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$dirs = @("motorlar/paperjs", "motorlar/pixijs", "motorlar/threejs", "motorlar/yardimci", "motorlar/hyperframes", "ses")

foreach ($dir in $dirs) {
  $path = Join-Path $root $dir
  $modules = Join-Path $path "node_modules"
  Write-Host "kuruluyor: $dir"
  if (Test-Path -LiteralPath $modules) {
    $item = Get-Item -LiteralPath $modules -Force
    # same as kurulum.sh's "[ -L node_modules ] && rm": remove only a link/junction, never a real folder
    if (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { Remove-Item -LiteralPath $modules -Force }
  }
  Push-Location $path
  try {
    & npm.cmd install --no-audit --no-fund --loglevel=error
    if ($LASTEXITCODE -ne 0) { throw "npm install failed in $dir" }
  } finally { Pop-Location }
}

if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) { Write-Warning "ffmpeg yok (winget install Gyan.FFmpeg)" }

$chrome = @($env:CHROME)
foreach ($base in @($env:ProgramFiles, ${env:ProgramFiles(x86)}, $env:LOCALAPPDATA)) {
  if ($base) { $chrome += Join-Path $base "Google/Chrome/Application/chrome.exe" }
}
if (-not ($chrome | Where-Object { $_ -and (Test-Path -LiteralPath $_) } | Select-Object -First 1)) {
  Write-Warning "Google Chrome bulunamadi; CHROME degiskeniyle chrome.exe yolunu ver"
}

$manimOk = $false
foreach ($py in @("python3", "python")) {
  if (Get-Command $py -ErrorAction SilentlyContinue) {
    & $py -c "import manim" 2>$null
    if ($LASTEXITCODE -eq 0) { $manimOk = $true; break }
  }
}
if (-not $manimOk) { Write-Host "Not: Manim kurulu degil; formul sahneleri icin: python -m pip install manim (ya da MANIM_PY ile baska bir python goster)" }
Write-Host "tamam"
