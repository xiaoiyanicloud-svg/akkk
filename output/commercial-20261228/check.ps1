param($stage="baseline", $part="backend")
. "$PSScriptRoot/isolate.ps1"
if($part -eq "backend"){
    Set-Location backend
    Invoke-RecordedCheck "$stage-collect" { python -m pytest --collect-only -q }
    Invoke-RecordedCheck "$stage-suite" { python -m pytest -v --assert=plain --tb=short --durations=10 }
} else {
    foreach ($app in 'admin','frontend'){
        Invoke-RecordedCheck "$stage-$app-types" { & ./admin/node_modules/.bin/vue-tsc.cmd --noEmit -p "$app/tsconfig.json" }
        Invoke-RecordedCheck "$stage-$app-build" { npm.cmd --prefix $app run build }
    }
}
