$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot/lab").Path
$env:Path = "$PSScriptRoot/../platform-l3-20261228/lab/backend/.venv/Scripts;" + $env:Path
foreach ($k in (Get-ChildItem Env: | Where-Object Name -Match 'GUIDE_RELEASE_MODE|OPS_ACCOUNTS|OPS_ENVIRONMENT|API_KEY|SECRET|TOKEN|DASHSCOPE|GEMINI|DATABASE_URL|SUPERADMIN|^VITE_|^PYTHONPATH|^HTTP_PROXY|^HTTPS_PROXY|^ALL_PROXY').Name) {
    Remove-Item -LiteralPath "Env:$k"
}
$env:NO_PROXY="127.0.0.1,localhost"
$env:HTTP_PROXY=$env:HTTPS_PROXY="http://127.0.0.1:1"
$env:PYTHONUTF8="1"
$env:AKKK_DEV_API_TARGET='http://127.0.0.1:18248'
$env:PUBLIC_BASE_URL='http://127.0.0.1:15293'
$env:ENTRY_SHORT_BASE_URL="$env:PUBLIC_BASE_URL/g"
$env:ADMIN_BASE_URL='http://127.0.0.1:15294'
$env:DATABASE_URL="sqlite+aiosqlite:///" + ($root -replace '\\','/') + "/backend/data/walk.db"
$env:APP_SECRET=[guid]::NewGuid().ToString('N')
Set-Location $root
function Invoke-RecordedCheck([string]$label,[scriptblock]$command) {
    $log="$PSScriptRoot/$label.log"
    & $command *> $log
    $rc=$LASTEXITCODE
    Add-Content -Path $log -Value "exit=$rc"
    Get-Content $log -Tail 4
    if($rc -ne 0){throw "$label failed"}
}

