param([ValidateSet('prepare','suite','web','serve','sync')][string]$Step='prepare')
$ErrorActionPreference='Stop'
$base=(Resolve-Path "$PSScriptRoot/../..").Path
$lab="$PSScriptRoot/lab"
$deps="$base/output/platform-l3-20261228/lab"
$py="$deps/backend/.venv/Scripts/python.exe"
Set-Location $base
foreach ($k in (Get-ChildItem Env: | Where-Object Name -Match 'GUIDE_RELEASE_MODE|OPS_ACCOUNTS|OPS_ENVIRONMENT|API_KEY|SECRET|TOKEN|DASHSCOPE|GEMINI|DATABASE_URL|SUPERADMIN|^VITE_|^PYTHONPATH|^HTTP_PROXY|^HTTPS_PROXY|^ALL_PROXY|^LLM_|^LING_|^LOAD_DEMO_DATA|^EXTRACTION_PRICES').Name) {
    Remove-Item -LiteralPath "Env:$k"
}
$env:Path="$(Split-Path $py);$env:Path"
$env:PYTHONUTF8='1'
$env:NO_PROXY='127.0.0.1,localhost'
$env:HTTP_PROXY=$env:HTTPS_PROXY='http://127.0.0.1:1'
$env:NODE_PATH="$base/output/commercial-20261228/lab/node_modules"
if ($Step -in 'prepare','sync') {
  if ($Step -eq 'prepare' -and (Test-Path $lab)) { throw '请使用新的空白验收目录，防止覆盖旧证据' }
  $files=git -c "safe.directory=$($base -replace '\\','/')" ls-files -co --exclude-standard -- backend admin frontend shared scripts deploy/postgres_schema.sql deploy/nginx.conf deploy/acceptance/media.py deploy/acceptance/verify.py
  if($LASTEXITCODE -ne 0 -or $files.Count -lt 100) {throw '没有取得源码清单'}
  $manifest=foreach ($p in $files){
    if($p -notmatch '\.(py|ts|js|mjs|cjs|html|vue|css|json|sql|ini|conf|svg|png|webp|jpg|woff2?)$' -or $p -match '\.env|^backend/data/') {continue}
    $hash=(Get-FileHash -LiteralPath $p).Hash
    foreach($target in 'trial','suite'){
      if($target -eq 'suite' -and $p -match '^(frontend|admin|shared)/') {continue}
      $dest="$lab/$target/$p"
      if((Test-Path -LiteralPath $dest) -and (Get-FileHash -LiteralPath $dest).Hash -eq $hash){continue}
      New-Item -ItemType Directory -Force -Path (Split-Path $dest) | Out-Null
      Copy-Item -LiteralPath $p -Destination $dest
      if ((Get-FileHash -LiteralPath $dest).Hash -ne $hash) {throw $p}
    }
    "$hash  $p"
  }
  $manifest | Set-Content -Encoding utf8 "$PSScriptRoot/source.sha256"
  foreach($app in 'admin','frontend'){
    if($Step -eq 'sync'){continue}
    New-Item -ItemType Junction -Path "$lab/trial/$app/node_modules" -Target "$deps/$app/node_modules" | Out-Null
  }
  Write-Output "源码 $($manifest.Count) 件已核对"
  return
}
function Invoke-AuditCheck([string]$Label,[scriptblock]$Command){
  $log="$PSScriptRoot/$Label.log"
  & $Command *> $log
  $code=$LASTEXITCODE
  Add-Content $log "exit=$code"
  Get-Content $log -Tail 5
  if($code -ne 0){throw "$Label exit=$code"}
}
if($Step -eq 'suite'){
  Set-Location "$lab/suite/backend"
  Invoke-AuditCheck collect { & $py -m pytest --collect-only -q }
  Invoke-AuditCheck suite { & $py -m pytest -v --assert=plain --tb=short --durations=10 }
} elseif($Step -eq 'web'){
  Set-Location "$lab/trial"
  foreach($app in 'admin','frontend'){
    Invoke-AuditCheck "$app-types" { & ./admin/node_modules/.bin/vue-tsc.cmd --noEmit -p "$app/tsconfig.json" }
    Invoke-AuditCheck "$app-build" { & npm.cmd --prefix $app run build }
  }
} else {
  & $py -u "$PSScriptRoot/serve.py"
}

