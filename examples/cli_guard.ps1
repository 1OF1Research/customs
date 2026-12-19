# Check a search with customs from PowerShell, before your agent sends it.
#
# For agents written in any language: run `customs check --json QUERY -c CONTEXT`.
#   exit 0 = cleared, exit 1 = caught, anything else = customs could not run.
#   The JSON has "verdict", "display" (one line to show), "instruction" (what to
#   tell the model) and "neutral" (the query without the guess).
# This is an integration pattern. Claude Code, Codex CLI, Gemini CLI and OpenCode
# don't need it: `customs install` sets them up with their own hooks.
#
# Run the demo:  powershell -File examples/cli_guard.ps1      (5.1 or pwsh 7)
# Use it:        . .\examples\cli_guard.ps1 -NoDemo
#                Invoke-GuardedSearch -Query "..." -Context "..." -Mode warn|block|rewrite
#                Returns the query to send, or $null when blocked (instruction in .Instruction).
# Set $env:CUSTOMS_PYTHON (e.g. "py -3") if Python is not found.

param([switch]$NoDemo)

$CustomsScript = Join-Path (Split-Path -Parent $PSScriptRoot) 'customs.py'

function Find-Python {
    if ($env:CUSTOMS_PYTHON) { return ,($env:CUSTOMS_PYTHON -split ' ') }
    # On Windows, `python` can be a Store stub that only prints, so test that it really runs.
    foreach ($cand in @(@('py', '-3'), @('python3'), @('python'))) {
        if (Get-Command $cand[0] -ErrorAction SilentlyContinue) {
            $rest = @($cand | Select-Object -Skip 1)
            & $cand[0] @rest -c 'import sys' *> $null
            if ($LASTEXITCODE -eq 0) { return ,$cand }
        }
    }
    throw 'customs needs Python 3.9+'
}
$Py = Find-Python

function Invoke-GuardedSearch {
    param([string]$Query, [string]$Context = '', [ValidateSet('warn', 'block', 'rewrite')][string]$Mode = 'warn')
    $exe = $Py[0]; $pre = @($Py | Select-Object -Skip 1)
    # Python writes UTF-8 when piped; read it as UTF-8 so the block mark survives on 5.1.
    $enc = [Console]::OutputEncoding
    [Console]::OutputEncoding = [System.Text.Encoding]::UTF8
    try {
        # PowerShell 5.1 mangles embedded double quotes in native arguments; swap them out.
        $json = & $exe @pre $CustomsScript check --json ($Query -replace '"', "'") -c ($Context -replace '"', "'")
        $code = $LASTEXITCODE
    } finally { [Console]::OutputEncoding = $enc }
    if ($code -eq 0) { return [pscustomobject]@{ Send = $Query; Caught = $false; Display = $null; Instruction = $null } }
    if ($code -ne 1) {
        Write-Warning "customs failed (exit $code); searching as written"
        return [pscustomobject]@{ Send = $Query; Caught = $false; Display = $null; Instruction = $null }
    }
    $r = ($json -join "`n") | ConvertFrom-Json
    $send = $null
    if ($Mode -eq 'warn') { $send = $Query }
    elseif ($Mode -eq 'rewrite' -and $r.neutral -and $r.neutral -ne $Query -and ($r.neutral -split '\s+').Count -ge 2) {
        $send = $r.neutral
    }
    [pscustomobject]@{ Send = $send; Caught = $true; Display = $r.display; Instruction = $r.instruction }
}

if (-not $NoDemo) {
    foreach ($mode in 'warn', 'block', 'rewrite') {
        "mode=$mode"
        foreach ($q in 'best laptop under $800', 'is the iPhone 16 overpriced') {
            "  query: $q"
            $g = Invoke-GuardedSearch -Query $q -Context 'which laptop or phone should I buy?' -Mode $mode
            if ($g.Caught) { "    $($g.Display)" }
            if ($g.Send) { "    -> searching: $($g.Send)" }
            else { "    -> not searched; tell the model: $($g.Instruction.Substring(0, 60))..." }
        }
    }
    'given in context:'
    $g = Invoke-GuardedSearch -Query 'best laptop under $800' -Context 'my budget is $800' -Mode block
    "    -> searching: $($g.Send)"
}
