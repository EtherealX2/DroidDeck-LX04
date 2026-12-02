$ErrorActionPreference = "Stop"

$pcDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$rootDir = Split-Path -Parent $pcDir
$pyinstaller = "$pcDir\.venv\Scripts\pyinstaller.exe"

$distPortable = "$rootDir\dist\DroidDeck-Win64"
New-Item -ItemType Directory -Force -Path $distPortable | Out-Null

# Migrate user config & custom icons from legacy LX04Deck-Win64 if present
$legacyPortable = "$rootDir\dist\LX04Deck-Win64"
if ((Test-Path "$legacyPortable\config.json") -and -not (Test-Path "$distPortable\config.json")) {
  Copy-Item -Force "$legacyPortable\config.json" "$distPortable\config.json"
}
if ((Test-Path "$legacyPortable\icons") -and -not (Test-Path "$distPortable\icons")) {
  Copy-Item -Recurse -Force "$legacyPortable\icons" "$distPortable\icons"
}

Write-Host "[1/3] Building DroidDeck.exe (onedir single-process fast-start) with PyInstaller..."
Push-Location $pcDir
try {
  & $pyinstaller `
    --noconfirm `
    --clean `
    --onedir `
    --noconsole `
    --name "DroidDeck" `
    --add-data "$pcDir\static;static" `
    --collect-all winrt `
    --distpath "$rootDir\dist" `
    --workpath "$pcDir\build" `
    --specpath "$pcDir\build" `
    main.py
  if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed" }
} finally {
  Pop-Location
}

if (Test-Path "$distPortable\_internal") { Remove-Item -Recurse -Force "$distPortable\_internal" }
Copy-Item -Recurse -Force "$rootDir\dist\DroidDeck\*" $distPortable
Remove-Item -Recurse -Force "$rootDir\dist\DroidDeck"

Write-Host "[2/3] Bundling scrcpy & APK into portable folder..."
New-Item -ItemType Directory -Force -Path "$distPortable\tools" | Out-Null
Copy-Item -Recurse -Force "$pcDir\tools\scrcpy" "$distPortable\tools\scrcpy"

$apkPath = "$rootDir\dist\DroidDeck.apk"
if (Test-Path $apkPath) {
  Copy-Item -Force $apkPath "$distPortable\DroidDeck.apk"
}

Write-Host "[3/3] Creating clean portable zip archive (excluding personal config & logs)..."
$zipOut = "$rootDir\dist\DroidDeck-Win64.zip"
if (Test-Path $zipOut) { Remove-Item -Force $zipOut }
$excludeNames = @("scrcpy_last.log", "config.json", "agent_usage_history.json", "icons")
$zipItems = Get-ChildItem -Path $distPortable | Where-Object { $excludeNames -notcontains $_.Name -and $_.Extension -ne ".log" }
Compress-Archive -Path $zipItems.FullName -DestinationPath $zipOut -Force

$exeMb = [math]::Round((Get-Item "$distPortable\DroidDeck.exe").Length / 1MB, 1)
$zipMb = [math]::Round((Get-Item $zipOut).Length / 1MB, 1)
Write-Host "BUILD_PC_SUCCESS: $distPortable\DroidDeck.exe ($exeMb MB) | Zip: $zipOut ($zipMb MB)"
