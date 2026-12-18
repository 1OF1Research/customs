# Customs installer for Windows (PowerShell 5.1+ or 7+).
#   irm https://raw.githubusercontent.com/HedayatFarahi/customs/main/install.ps1 | iex
# Options (environment variables):
#   CUSTOMS_REF=main          git branch or tag to install from
#   CUSTOMS_PROJECT=C:\path   install into that project's .claude\settings.json instead of ~\.claude
#   CUSTOMS_SOURCE=dir|url    where to fetch files from (default: GitHub at CUSTOMS_REF)
$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

$Ref = if ($env:CUSTOMS_REF) { $env:CUSTOMS_REF } else { 'main' }
$Src = if ($env:CUSTOMS_SOURCE) { $env:CUSTOMS_SOURCE } else { "https://raw.githubusercontent.com/HedayatFarahi/customs/$Ref" }
# Same home folder Python and Claude Code use on Windows (%USERPROFILE%).
$UserHome = if ($env:USERPROFILE) { $env:USERPROFILE } else { $HOME }
$Dir = if ($env:CUSTOMS_HOME) { $env:CUSTOMS_HOME } else { Join-Path $UserHome '.customs' }

function Find-Python {
    # The "py" launcher is the reliable way on Windows. "python" may be a
    # Microsoft Store stub that doesn't run Python, so every candidate is probed.
    foreach ($cand in @('py -3', 'python', 'python3')) {
        $parts = $cand -split ' '
        $exe = $parts[0]
        $pre = @($parts | Select-Object -Skip 1)
        if (-not (Get-Command $exe -ErrorAction SilentlyContinue)) { continue }
        try {
            $out = & $exe @pre -c 'import sys; assert sys.version_info >= (3, 8); print(sys.executable)' 2>$null
        } catch { continue }
        if ($LASTEXITCODE -eq 0 -and $out) { return ([string]($out | Select-Object -First 1)).Trim() }
    }
    return $null
}

$py = Find-Python
if (-not $py) {
    Write-Host 'Customs needs Python 3.8+. Install it with "winget install Python.Python.3.12" or from https://www.python.org/downloads/, then run this again.' -ForegroundColor Yellow
    return
}

New-Item -ItemType Directory -Force -Path $Dir | Out-Null
foreach ($name in @('customs.py', 'customs_words.txt')) {
    $dest = Join-Path $Dir $name
    if ($Src -match '^https?://') {
        Invoke-WebRequest -UseBasicParsing -Uri "$Src/$name" -OutFile "$dest.new"
    } else {
        Copy-Item -Path (Join-Path $Src $name) -Destination "$dest.new"
    }
    Move-Item -Force -Path "$dest.new" -Destination $dest
}

$script = Join-Path $Dir 'customs.py'
$installArgs = @($script, 'install')
if ($env:CUSTOMS_PROJECT) { $installArgs += @('--project', $env:CUSTOMS_PROJECT) }
& $py @installArgs
if ($LASTEXITCODE -ne 0) { throw "customs install failed ($LASTEXITCODE)" }

# A `customs` command: a .cmd shim in ~\.customs\bin, added to the user PATH.
$bin = Join-Path $Dir 'bin'
New-Item -ItemType Directory -Force -Path $bin | Out-Null
Set-Content -Path (Join-Path $bin 'customs.cmd') -Encoding ASCII -Value "@`"$py`" `"$script`" %*"
$userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
if (-not $userPath) { $userPath = '' }
if (-not (($userPath -split ';') -contains $bin)) {
    [Environment]::SetEnvironmentVariable('Path', (($userPath.TrimEnd(';') + ';' + $bin).TrimStart(';')), 'User')
    Write-Host "Added $bin to your PATH. Open a new terminal to use the 'customs' command."
}
Write-Host ''
Write-Host 'See what it catches:   customs demo'
Write-Host 'Then restart Claude Code, ask a research question, and run: customs report'
