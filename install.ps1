# KeySnap - Interception Driver Installer
# Run this script as Administrator, then reboot.

#Requires -RunAsAdministrator

$ErrorActionPreference = "Stop"
$AppDir    = $PSScriptRoot
$ZipPath   = "$env:TEMP\Interception.zip"
$ExtractTo = "$env:TEMP\InterceptionSetup"
$DllDest   = "$AppDir\interception.dll"

Write-Host ""
Write-Host "  KeySnap - Interception Driver Setup" -ForegroundColor Cyan
Write-Host "  =====================================" -ForegroundColor Cyan
Write-Host ""

# ── Download ──────────────────────────────────────────────────────────────────

Write-Host "[1/4] Downloading Interception driver package..." -ForegroundColor Yellow

$url = "https://github.com/oblitum/Interception/releases/download/v1.0.1/Interception.zip"
try {
    Invoke-WebRequest -Uri $url -OutFile $ZipPath -UseBasicParsing
    Write-Host "      Downloaded OK" -ForegroundColor Green
} catch {
    Write-Host ""
    Write-Host "  Download failed. Please download manually:" -ForegroundColor Red
    Write-Host "  $url" -ForegroundColor White
    Write-Host "  Save as: $ZipPath" -ForegroundColor White
    Write-Host "  Then re-run this script." -ForegroundColor White
    exit 1
}

# ── Extract ───────────────────────────────────────────────────────────────────

Write-Host "[2/4] Extracting..." -ForegroundColor Yellow

if (Test-Path $ExtractTo) { Remove-Item $ExtractTo -Recurse -Force }
Expand-Archive -Path $ZipPath -DestinationPath $ExtractTo -Force

# ── Copy 64-bit DLL to app directory ─────────────────────────────────────────

Write-Host "[3/4] Copying interception.dll to app directory..." -ForegroundColor Yellow

$DllSource = "$ExtractTo\Interception\library\x64\interception.dll"
if (-not (Test-Path $DllSource)) {
    Write-Host "  ERROR: Could not find $DllSource" -ForegroundColor Red
    Write-Host "  The zip structure may have changed. Extract manually and copy" -ForegroundColor Red
    Write-Host "  the x64 interception.dll to: $AppDir" -ForegroundColor White
    exit 1
}

Copy-Item -Path $DllSource -Destination $DllDest -Force
Write-Host "      Copied to $DllDest" -ForegroundColor Green

# ── Install kernel driver ─────────────────────────────────────────────────────

Write-Host "[4/4] Installing kernel driver (requires Administrator)..." -ForegroundColor Yellow

$Installer = "$ExtractTo\Interception\command line installer\install-interception.exe"
if (-not (Test-Path $Installer)) {
    Write-Host "  ERROR: Installer not found at expected path." -ForegroundColor Red
    exit 1
}

& $Installer /install
Write-Host "      Driver installed" -ForegroundColor Green

# ── Done ──────────────────────────────────────────────────────────────────────

Write-Host ""
Write-Host "  Setup complete!" -ForegroundColor Green
Write-Host ""
Write-Host "  IMPORTANT: You must reboot before KeySnap will work." -ForegroundColor Yellow
Write-Host ""

$answer = Read-Host "  Reboot now? (y/n)"
if ($answer -match "^[Yy]") {
    Restart-Computer
} else {
    Write-Host "  Remember to reboot before running KeySnap." -ForegroundColor Cyan
}
