$ErrorActionPreference='Stop'
Set-Location "$PSScriptRoot/../.."
$lab=(Resolve-Path output/environment-20261228/lab).Path
$env:VITE_H5_BASE_URL='https://app.localhost:18443'
$env:VITE_ADMIN_BASE_URL='https://admin.localhost:18443'
$files=git ls-files -co --exclude-standard -- admin frontend shared
$manifest=foreach($file in $files){
    if($file -notmatch '\.(ts|js|mjs|cjs|html|vue|css|json|svg|png|webp|jpg|woff2?)$' -or $file -match '\.env|node_modules|/dist/'){continue}
    $dest="$lab/$file"
    New-Item -ItemType Directory -Force -Path (Split-Path $dest) | Out-Null
    Copy-Item -LiteralPath $file -Destination $dest
    $hash=(Get-FileHash -LiteralPath $file).Hash
    if((Get-FileHash -LiteralPath $dest).Hash -ne $hash){throw $file}
    "$hash  $file"
}
$manifest | Set-Content "$lab/../web.sha256"
foreach($name in 'admin','frontend'){
    $target=(Resolve-Path "output/platform-l3-20261228/lab/$name/node_modules").Path
    if(!(Test-Path "$lab/$name/node_modules")){
        New-Item -ItemType Junction -Path "$lab/$name/node_modules" -Target $target | Out-Null
    }
    Push-Location "$lab/$name"
    try {
        npm run build *> "$lab/../web-$name.log"
        if($LASTEXITCODE){Get-Content "$lab/../web-$name.log" -Tail 10;throw "$name build failed"}
        Get-Content "$lab/../web-$name.log" -Tail 1
    } finally {Pop-Location}
}
