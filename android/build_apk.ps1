$ErrorActionPreference = "Stop"

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$rootDir = Split-Path -Parent $scriptDir
$sdkRoot = "$env:LOCALAPPDATA\Android\Sdk"
$buildTools = "$sdkRoot\build-tools\35.0.0"
$platformJar = "$sdkRoot\platforms\android-34\android.jar"

$buildDir = "$scriptDir\build"
if (Test-Path $buildDir) { Remove-Item -Recurse -Force $buildDir }
New-Item -ItemType Directory -Force -Path "$buildDir\res_compiled", "$buildDir\gen", "$buildDir\classes", "$buildDir\dex" | Out-Null

$aapt2 = "$buildTools\aapt2.exe"
$d8 = "$buildTools\d8.bat"
$zipalign = "$buildTools\zipalign.exe"
$apksigner = "$buildTools\apksigner.bat"

Write-Host "[1/6] Compiling resources with aapt2..."
& $aapt2 compile --dir "$scriptDir\res" -o "$buildDir\res_compiled\res.zip"
if ($LASTEXITCODE -ne 0) { throw "aapt2 compile failed" }

Write-Host "[2/6] Linking resources & generating R.java..."
& $aapt2 link `
  -o "$buildDir\unsigned.apk" `
  -I $platformJar `
  --manifest "$scriptDir\AndroidManifest.xml" `
  --java "$buildDir\gen" `
  "$buildDir\res_compiled\res.zip"
if ($LASTEXITCODE -ne 0) { throw "aapt2 link failed" }

Write-Host "[3/6] Compiling Java sources (Java 11 bytecode, desugared to min-api 26 by d8)..."
$javaFiles = @(Get-ChildItem -Path "$scriptDir\src", "$buildDir\gen" -Filter "*.java" -Recurse | ForEach-Object { $_.FullName })
& javac -source 11 -target 11 -encoding UTF-8 -classpath $platformJar -d "$buildDir\classes" @javaFiles
if ($LASTEXITCODE -ne 0) { throw "javac failed" }

Write-Host "[4/6] Converting .class to classes.dex with d8..."
& jar cf "$buildDir\classes.jar" -C "$buildDir\classes" .
if ($LASTEXITCODE -ne 0) { throw "jar failed" }
& $d8 --min-api 26 --lib $platformJar --output "$buildDir\dex" "$buildDir\classes.jar"
if ($LASTEXITCODE -ne 0) { throw "d8 failed" }

Write-Host "[5/6] Packaging classes.dex into APK & zipalign..."
& jar uf "$buildDir\unsigned.apk" -C "$buildDir\dex" classes.dex
if ($LASTEXITCODE -ne 0) { throw "jar uf failed" }

& $zipalign -f 4 "$buildDir\unsigned.apk" "$buildDir\aligned.apk"
if ($LASTEXITCODE -ne 0) { throw "zipalign failed" }

Write-Host "[6/6] Signing APK..."
$keystore = "$scriptDir\debug.keystore"
if (-not (Test-Path $keystore)) {
  & keytool -genkeypair -v -keystore $keystore -storepass android -alias lx04deck -keypass android -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=LX04Deck, O=LX04Deck, C=CN"
  if ($LASTEXITCODE -ne 0) { throw "keytool failed" }
}

New-Item -ItemType Directory -Force -Path "$rootDir\dist" | Out-Null
$outApk = "$rootDir\dist\DroidDeck.apk"
& $apksigner sign --ks $keystore --ks-pass pass:android --key-pass pass:android --out $outApk "$buildDir\aligned.apk"
if ($LASTEXITCODE -ne 0) { throw "apksigner failed" }

$sizeKb = [math]::Round((Get-Item $outApk).Length / 1KB, 1)
Write-Host "BUILD_APK_SUCCESS: $outApk ($sizeKb KB)"
