param(
    [string]$ZipPath = "C:\Users\jcsta\OneDrive\Desktop\RomSyncStudio-Windows-x64-Tools.zip",
    [string]$Repo = "studmanjack/RomSyncStudio",
    [string]$TagName = "latest"
)

if (-not (Test-Path $ZipPath)) {
    Write-Error "File not found: $ZipPath"
    exit 1
}

$assetName = Split-Path $ZipPath -Leaf
$dot = [char]46
$apiBase = "https://api" + $dot + "github" + $dot + "com/repos/$Repo"

# 1. Grab existing GitHub token from Git Credential Manager
$credInput = "protocol=https`nhost=github" + $dot + "com`n`n"
$credOut = $credInput | git credential fill
$tokenLine = $credOut | Where-Object { $_ -like "password=*" }
if (-not $tokenLine) {
    Write-Error "Could not retrieve GitHub token from git credential manager."
    exit 1
}
$token = $tokenLine.Substring(9)

$headers = @{
    Authorization = "Bearer $token"
    Accept        = "application/vnd.github+json"
    "User-Agent"  = "RomSyncStudio-Uploader"
}

# 2. Fetch target release (by tag or newest release)
$releases = Invoke-RestMethod -Uri "$apiBase/releases" -Headers $headers
if (-not $releases -or $releases.Count -eq 0) {
    Write-Error "No releases found in $Repo."
    exit 1
}

$release = $releases | Where-Object { $_.tag_name -eq $TagName } | Select-Object -First 1
if (-not $release) {
    $release = $releases[0]
}
Write-Host "Target release: $($release.tag_name) ($($release.name))" -ForegroundColor Cyan

# 3. Delete existing asset with the same name if present
$existing = $release.assets | Where-Object { $_.name -eq $assetName }
if ($existing) {
    Invoke-RestMethod -Method Delete -Uri "$apiBase/releases/assets/$($existing.id)" -Headers $headers | Out-Null
    Write-Host "Deleted old $assetName (ID: $($existing.id))" -ForegroundColor Yellow
}

# 4. Upload the updated asset
$uploadUrl = ($release.upload_url -replace '\{\?name,label\}$', '') + "?name=$([uri]::EscapeDataString($assetName))"
$uploadHeaders = @{
    Authorization  = "Bearer $token"
    Accept         = "application/vnd.github+json"
    "Content-Type" = "application/octet-stream"
    "User-Agent"   = "RomSyncStudio-Uploader"
}

$result = Invoke-RestMethod -Method Post -Uri $uploadUrl -Headers $uploadHeaders -InFile $ZipPath
Write-Host "Successfully uploaded $assetName ($([math]::Round($result.size / 1MB, 2)) MB)!" -ForegroundColor Green
Write-Host "Download URL: $($result.browser_download_url)" -ForegroundColor Cyan
