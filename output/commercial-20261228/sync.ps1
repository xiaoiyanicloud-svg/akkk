param([string[]]$areas=@('backend','admin','frontend','shared','scripts','deploy/postgres_schema.sql'))
$ErrorActionPreference='Stop'
$base=(Resolve-Path "$PSScriptRoot/../..").Path
Set-Location $base
$files=git ls-files -co --exclude-standard -- $areas
$manifest=foreach($file in $files){
    if($file -notmatch '\.(py|ts|js|mjs|cjs|html|vue|css|json|sql|ini|svg|png|webp|jpg|woff2?)$' -or $file -match '\.env|^backend/data/|[.]db$'){continue}
    $dest="$PSScriptRoot/lab/$file"
    $hash=(Get-FileHash -LiteralPath $file).Hash
    if(!(Test-Path -LiteralPath $dest) -or (Get-FileHash -LiteralPath $dest).Hash -ne $hash){
        New-Item -ItemType Directory -Force -Path (Split-Path $dest) | Out-Null
        Copy-Item -LiteralPath $file -Destination $dest
        if((Get-FileHash -LiteralPath $dest).Hash -ne $hash){throw $file}
    }
    "$hash  $file"
}
$manifest | Set-Content "$PSScriptRoot/source-fingerprints.txt"
"$($manifest.Count) 文件与源码一致"
