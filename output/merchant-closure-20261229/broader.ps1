param([ValidateSet('stage','main','extra','again')][string]$Mode='stage',[switch]$Independent,[string[]]$Cases)
$ErrorActionPreference='Stop'
$repo=(Resolve-Path "$PSScriptRoot/../..").Path
$prior="$repo/output/commercial-20261228"
$home2="$PSScriptRoot/lab/regression-scale"
if($Independent){$home2="$PSScriptRoot/lab/verified-scale"}
$work="$home2/lab"
$lib="$repo/output/platform-l3-20261228/lab"
$py="$lib/backend/.venv/Scripts/python.exe"
if($Mode -eq 'stage'){
  if(Test-Path $home2){throw '验收目录须为空'}
  New-Item -ItemType Directory -Force -Path "$work/extra" | Out-Null
  $files=Get-ChildItem -LiteralPath $prior -File | Where-Object {$_.Extension -eq '.cjs' -or $_.Name -in 'walk.py','server.py','extra.py','resume.py','http_l4.py','http_check.py','official_claim.py','legacy.py'}
  foreach($file in $files){
    $script=[IO.File]::ReadAllText($file.FullName).Replace("home.parent/'platform-","home.parents[2]/'platform-").Replace("../platform-q-","../../../platform-q-").Replace("../../docs/prototypes","../../../../docs/prototypes")
    if($Independent){$script=$script.Replace("18248","19248").Replace("15293","16293").Replace("15294","16294")}
    [IO.File]::WriteAllText("$home2/$($file.Name)",$script)
  }
  if($Independent){
    & $py -B "$PSScriptRoot/adjust-sticker.py" "$home2/merchant.cjs"
    if($LASTEXITCODE -ne 0){throw '验样脚本调整失败'}
  }
  foreach($line in Get-Content "$PSScriptRoot/source.sha256"){
    $hash,$name=$line -split '  ',2
    foreach($dir in $work,"$work/extra"){
      $target=Join-Path $dir $name
      New-Item -ItemType Directory -Path (Split-Path $target) -Force | Out-Null
      Copy-Item -LiteralPath "$repo/$name" -Destination $target
      if((Get-FileHash -LiteralPath $target).Hash -ne $hash){throw $name}
    }
  }
  foreach($app in 'frontend','admin'){
    foreach($site in $work,"$work/extra"){
      New-Item -ItemType Junction -Path "$site/$app/node_modules" -Target "$lib/$app/node_modules" | Out-Null
    }
  }
  New-Item -ItemType Junction -Path "$work/node_modules" -Target "$prior/lab/node_modules" | Out-Null
  foreach($site in $work,"$work/extra"){
    foreach($app in 'admin','frontend'){
      $config=Join-Path $site "$app/vite.config.ts"
      $text=[IO.File]::ReadAllText($config)
      [IO.File]::WriteAllText($config,$text.Replace("    plugins: [vue()", "    cacheDir: '.audit-vite',`n    plugins: [vue()"))
    }
  }
  Write-Output "PASS 当前源码双副本核对完成，复用 $($files.Count) 项脚本，重定向本地合成素材位置。"
  return
}
foreach($k in (Get-ChildItem Env: | Where-Object Name -Match 'GUIDE_RELEASE_MODE|OPS_ACCOUNTS|OPS_ENVIRONMENT|API_KEY|SECRET|TOKEN|DASHSCOPE|GEMINI|DATABASE_URL|SUPERADMIN|^VITE_|^PYTHONPATH|^HTTP_PROXY|^HTTPS_PROXY|^ALL_PROXY|^LLM_|^LING_|^LOAD_DEMO_DATA|^EXTRACTION_PRICES').Name){
  Remove-Item -LiteralPath "Env:$k"
}
$env:Path="$(Split-Path $py);$env:Path"
$env:PYTHONUTF8='1'
$env:NO_PROXY='127.0.0.1,localhost'
$env:HTTP_PROXY=$env:HTTPS_PROXY='http://127.0.0.1:1'
$env:AKKK_DEV_API_TARGET='http://127.0.0.1:18248'
$env:PUBLIC_BASE_URL='http://127.0.0.1:15293'
$env:ENTRY_SHORT_BASE_URL="$env:PUBLIC_BASE_URL/g"
$env:ADMIN_BASE_URL='http://127.0.0.1:15294'
$env:DATABASE_URL="sqlite+aiosqlite:///" + ($work -replace '\\','/') + "/backend/data/walk.db"
if($Independent){
  $env:AKKK_DEV_API_TARGET='http://127.0.0.1:19248'
  $env:PUBLIC_BASE_URL='http://127.0.0.1:16293'
  $env:ENTRY_SHORT_BASE_URL="$env:PUBLIC_BASE_URL/g"
  $env:ADMIN_BASE_URL='http://127.0.0.1:16294'
}
$env:APP_SECRET=[guid]::NewGuid().ToString('N')
$env:LLM_PROVIDER='disabled'
Set-Location $work
$l="$home2/$Mode.log"
if($Mode -eq 'main'){
  if(Test-Path http-session.json){throw '仅能使用全新的验收数据'}
  $scenes='consumer/weak+quality/Q7 l4/editor+consumer/fault business/sticker+consumer/ask inspection/walk+consumer/manual ops/create+consumer/lamp ops/pilot+follow/walk quality/check+l4/prepare merchant+consumer/use desk/answer+l4/result desk/gap+l4/care consumer/revisit+commerce/ledger edges/walk+commerce/claim commerce/lost+version/verify coach/switch+official/publish confirm/ledger/B725 quality/M4+quality/L2'.Split(' ')
  & $py -u ../walk.py @scenes *> $l
}elseif($Mode -eq 'extra'){
  & $py -u ../extra.py finance lookup *> $l
}else{
  & $py -u ../walk.py again @Cases *> $l
}
$rc=$LASTEXITCODE
Add-Content -LiteralPath $l -Value "exit=$rc"
Get-Content $l | Where-Object {$_ -match '^(GROUP|TEST|PASS |exit=|AssertionError|RuntimeError|TimeoutError|finance [0-9]|lookup [0-9])'} | Select-Object -Last 8
exit $rc
