# Saves your own Kaggle token to ~/.kaggle/access_token. Input is hidden; nothing is printed or logged.
$dir = Join-Path $env:USERPROFILE ".kaggle"
New-Item -ItemType Directory -Force $dir | Out-Null
$secure = Read-Host "Paste your Kaggle token, then press Enter (input stays hidden)" -AsSecureString
$token = [System.Net.NetworkCredential]::new("", $secure).Password.Trim()
if (-not $token) { Write-Host "Nothing entered. Nothing saved." -ForegroundColor Yellow; exit 1 }
Set-Content -NoNewline -Path (Join-Path $dir "access_token") -Value $token
Write-Host "Token saved." -ForegroundColor Green
