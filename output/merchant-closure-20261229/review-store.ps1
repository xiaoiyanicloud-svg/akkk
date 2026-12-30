# 复核入口只使用本机隔离依赖和已验收构建物，不连接任何在用店铺。
param([switch]$Verify)
$ErrorActionPreference = 'Stop'
$py = (Resolve-Path "$PSScriptRoot/../platform-l3-20261228/lab/backend/.venv/Scripts/python.exe").Path
$mode = if ($Verify) { 'check' } else { 'participant' }
& $py -I -X utf8 -B -u "$PSScriptRoot/replay.py" --session $mode
if ($LASTEXITCODE -ne 0) {throw '演练没有通过，请查看本轮独立实验目录内的日志。'}
