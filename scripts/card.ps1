# Prefer the private Codex runtime when available. Leave machine settings alone.
$ErrorActionPreference = 'Stop'
$old = $env:PYTHONPATH
$python = Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
if ($env:MEMORY_CARD_PYTHON) { $python = $env:MEMORY_CARD_PYTHON }
if (-not (Test-Path -LiteralPath $python -PathType Leaf)) { $python = (Get-Command python -ErrorAction Stop).Source }
try {
    $version = & $python -c "import sys;print('python%d%d'%sys.version_info[:2])"
    $packages = "D:\DevCache\MemoryCard\$version"
    if (Test-Path -LiteralPath $packages -PathType Container) {
        $env:PYTHONPATH = $packages + [IO.Path]::PathSeparator + $old
    }
    & $python -B -X utf8 (Join-Path $PSScriptRoot 'card.py') @args
    if ($LASTEXITCODE -ne 0) { throw "card.py returned $LASTEXITCODE" }
} finally {
    $env:PYTHONPATH = $old
}
