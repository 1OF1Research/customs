# customs installer for Windows. Works from PowerShell 5.1+ and from CMD:
#   irm https://raw.githubusercontent.com/HedayatFarahi/customs/main/install.ps1 | iex
#   (from CMD: powershell -c "irm https://raw.githubusercontent.com/HedayatFarahi/customs/main/install.ps1 | iex")
# Options (environment variables):
#   CUSTOMS_REF=v0.4.0          git branch or tag to install from (default: the latest release)
#   CUSTOMS_PROJECT=C:\path     install into that project's .claude\settings.json instead of ~\.claude
#   CUSTOMS_SOURCE=dir|url      where to fetch files from (default: GitHub at CUSTOMS_REF)
#   CUSTOMS_DRY_RUN=1           show every file and setting it would change, and change nothing
#   CUSTOMS_NO_MODIFY_PATH=1    don't add ~\.customs\bin to your user PATH
# Update: run the same line again. Remove everything:  customs uninstall
#
# Everything runs inside one script block, so `irm | iex` leaves no variables or
# preferences behind in your session. Only PATH changes, so `customs` works in
# this window right away.
& {
    $ErrorActionPreference = 'Stop'
    $ProgressPreference = 'SilentlyContinue'   # Invoke-WebRequest is many times slower with the progress bar
    try {
        [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
    } catch { }

    # SHA-256 with .NET, not Get-FileHash: that cmdlet can be missing when Windows PowerShell is started from PowerShell 7.
    function Get-Sha256([string]$Path) {
        $sha = [System.Security.Cryptography.SHA256]::Create()
        try { -join ($sha.ComputeHash([System.IO.File]::ReadAllBytes($Path)) | ForEach-Object { $_.ToString('x2') }) }
        finally { $sha.Dispose() }
    }

    function Stop-Install([string]$message) { throw [System.OperationCanceledException]::new($message) }

    function Get-One([string]$base, [string]$name, [string]$dest) {
        if ($base -match '^https?://') {
            Invoke-WebRequest -UseBasicParsing -Uri "$base/$name" -OutFile $dest
        } else {
            Copy-Item -LiteralPath (Join-Path $base $name) -Destination $dest
        }
    }

    function Get-First([string]$dest) {
        # customs.py from the latest release (GitHub counts its downloads), or else from
        # main, which then supplies every file. Returns the place it came from.
        try { Get-One $src 'customs.py' $dest; return $src } catch { $err = $_.Exception.Message }
        if (-not $fallback) { Stop-Install "could not get customs.py from $src ($err)" }
        try { Get-One $fallback 'customs.py' $dest } catch { Stop-Install "could not get customs.py from $src ($err)" }
        Write-Host ''
        Write-Host "  customs: no release could be reached at $src." -ForegroundColor Yellow
        Write-Host '  Installing from main instead, which may hold changes not released yet.' -ForegroundColor Yellow
        return $fallback
    }

    function ConvertTo-CmdPath([string]$p) {
        # cmd reads a .cmd file in the console's code page, so a path with a letter
        # outside ASCII (a user folder like Joerg with an umlaut) can't be written into
        # one. Start it with %LOCALAPPDATA% or %USERPROFILE% instead. $null: no way.
        if ($p -notmatch '[^\x00-\x7F]') { return $p }
        foreach ($v in @('LOCALAPPDATA', 'USERPROFILE')) {
            $val = ([string][Environment]::GetEnvironmentVariable($v)).TrimEnd('\')
            if ($val -and $p.StartsWith($val + '\', [StringComparison]::OrdinalIgnoreCase)) {
                $rest = $p.Substring($val.Length)
                if ($rest -notmatch '[^\x00-\x7F]') { return "%$v%$rest" }
            }
        }
        return $null
    }

    try {
        $raw = 'https://raw.githubusercontent.com/HedayatFarahi/customs'
        $fallback = $null
        if ($env:CUSTOMS_SOURCE) { $src = $env:CUSTOMS_SOURCE }
        elseif ($env:CUSTOMS_REF) { $src = "$raw/$($env:CUSTOMS_REF)" }
        else { $src = 'https://github.com/HedayatFarahi/customs/releases/latest/download'; $fallback = "$raw/main" }
        # Same home folder Python and Claude Code use on Windows (%USERPROFILE%).
        $userHome = if ($env:USERPROFILE) { $env:USERPROFILE } else { $HOME }
        $dir = if ($env:CUSTOMS_HOME) { $env:CUSTOMS_HOME } else { Join-Path $userHome '.customs' }
        $dry = $env:CUSTOMS_DRY_RUN -and $env:CUSTOMS_DRY_RUN -ne '0'
        $bin = Join-Path $dir 'bin'
        $shim = Join-Path $bin 'customs.cmd'
        $script = Join-Path $dir 'customs.py'
        $extra = @()
        if ($env:CUSTOMS_PROJECT) { $extra = @('--project', $env:CUSTOMS_PROJECT) }

        # The "py" launcher is the reliable way on Windows. "python" may be the
        # Microsoft Store stub that doesn't run Python, so every candidate is probed.
        # From an activated venv it prints the Python the venv was made from: `customs`
        # must keep working after the venv is deleted (the hooks use that one too).
        # No double quotes in it: Windows PowerShell 5.1 would mangle them.
        $probe = 'import os, sys; assert sys.version_info >= (3, 9); venv = os.path.normcase(os.path.abspath(sys.prefix)) + os.sep; ' +
                 'base = [c for c in (getattr(sys, ''_base_executable'', ''''), os.path.join(sys.base_prefix, os.path.basename(sys.executable))) ' +
                 'if sys.prefix != sys.base_prefix and c and os.path.isfile(c) and not os.path.normcase(os.path.abspath(c)).startswith(venv)]; ' +
                 'print((base + [sys.executable])[0])'
        $py = $null
        foreach ($cand in @('py -3', 'python', 'python3')) {
            $parts = $cand -split ' '
            if (-not (Get-Command $parts[0] -CommandType Application -ErrorAction SilentlyContinue)) { continue }
            $pre = @($parts | Select-Object -Skip 1)
            try {
                $out = & $parts[0] @pre -c $probe 2>$null
            } catch { continue }
            if ($LASTEXITCODE -eq 0 -and $out) { $py = ([string]($out | Select-Object -First 1)).Trim(); $pyCand = $cand; break }
        }
        if (-not $py) {
            Stop-Install 'needs Python 3.9 or newer. Install it with "winget install Python.Python.3.13" (or from python.org), then run this again.'
        }

        if ($dry) {
            $tmp = Join-Path ([IO.Path]::GetTempPath()) ("customs-" + [guid]::NewGuid().ToString('N'))
            New-Item -ItemType Directory -Force -Path $tmp | Out-Null
            try {
                $src = Get-First (Join-Path $tmp 'customs.py')
                & $py (Join-Path $tmp 'customs.py') install --dry-run --script $script --command $shim @extra
                foreach ($p in @($script, (Join-Path $dir 'customs_words.txt'), $shim, (Join-Path $bin 'customs'))) {
                    Write-Host "  $p  would be written"
                }
                if (-not $env:CUSTOMS_NO_MODIFY_PATH) { Write-Host "  $bin  would be added to your user PATH" }
                Write-Host ''
            } finally {
                Remove-Item -Recurse -Force -ErrorAction SilentlyContinue $tmp
            }
            return
        }

        New-Item -ItemType Directory -Force -Path $dir | Out-Null
        $names = @('customs.py', 'customs_words.txt')
        $new = @($names | ForEach-Object { Join-Path $dir "$_.new" }) + @(Join-Path $dir 'SHA256SUMS.new')
        try {
            $src = Get-First $new[0]
            # A cut-off download or an HTML error page must not replace a working copy.
            $err = & $py -c "import ast,sys; sys.excepthook=lambda t,e,b: print('%s: %s' % (t.__name__, e)); ast.parse(open(sys.argv[1], encoding='utf-8').read())" $new[0] 2>$null
            if ($LASTEXITCODE -ne 0) {
                Stop-Install "the downloaded customs.py is not valid Python, so nothing was changed: $($err | Select-Object -Last 1)"
            }
            try { Get-One $src 'customs_words.txt' $new[1] } catch { Stop-Install "could not get customs_words.txt from $src ($($_.Exception.Message))" }
            if ((Get-Item -LiteralPath $new[1]).Length -eq 0) { Stop-Install "could not get customs_words.txt from $src (it is empty)" }
            # A release lists each file's SHA-256 in SHA256SUMS. When there is one, both files must match it.
            $sums = $true
            try { Get-One $src 'SHA256SUMS' $new[2] } catch { $sums = $false }
            if ($sums) {
                $want = @{}
                foreach ($line in Get-Content -LiteralPath $new[2]) {
                    $f = -split $line
                    if ($f.Count -eq 2) { $want[$f[1].TrimStart('*')] = $f[0].ToLower() }
                }
                for ($i = 0; $i -lt $names.Count; $i++) {
                    if ($want[$names[$i]] -ne (Get-Sha256 $new[$i])) {
                        Stop-Install "the downloaded files don't match the release's SHA256SUMS, so nothing was changed. Try again in a minute."
                    }
                }
            }
            for ($i = 0; $i -lt $names.Count; $i++) {
                Move-Item -Force -LiteralPath $new[$i] -Destination (Join-Path $dir $names[$i])
            }
        } finally {
            foreach ($p in $new) { Remove-Item -Force -ErrorAction SilentlyContinue -LiteralPath $p }
        }

        # The `customs` command: customs.cmd for PowerShell and CMD, and an
        # extensionless sh script for Git Bash.
        New-Item -ItemType Directory -Force -Path $bin | Out-Null
        $cmdPy = ConvertTo-CmdPath $py
        $cmdPy = if ($cmdPy) { "`"$cmdPy`"" } else { $pyCand }  # still not ASCII: py -3 (or python) from PATH
        $cmdScript = ConvertTo-CmdPath $script
        if (-not $cmdScript) { $cmdScript = '%~dp0..\customs.py' }
        Set-Content -Path $shim -Encoding ASCII -Value "@$cmdPy `"$cmdScript`" %*"
        $shPy = $py -replace '\\', '/'
        $shScript = $script -replace '\\', '/'
        [IO.File]::WriteAllText((Join-Path $bin 'customs'), "#!/bin/sh`nexec `"$shPy`" `"$shScript`" `"`$@`"`n")

        # PATH: this window now, and every new terminal (the user PATH in the
        # registry, read and written raw so %VARIABLES% in it stay unexpanded).
        $persisted = $false
        $wasOnPath = ($env:Path -split ';') -contains $bin
        if (-not $env:CUSTOMS_NO_MODIFY_PATH) {
            if (-not (($env:Path -split ';') -contains $bin)) { $env:Path = "$bin;$env:Path" }
            $key = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey('Environment', $true)
            try {
                $raw = [string]$key.GetValue('Path', '', [Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames)
                if (-not (($raw -split ';') -contains $bin)) {
                    $kind = if ($raw) { $key.GetValueKind('Path') } else { [Microsoft.Win32.RegistryValueKind]::ExpandString }
                    $key.SetValue('Path', (($raw.TrimEnd(';') + ';' + $bin).TrimStart(';')), $kind)
                    # Tell Windows the environment changed, so new terminals pick it up.
                    [Environment]::SetEnvironmentVariable('CUSTOMS_PATH_UPDATED', '1', 'User')
                    [Environment]::SetEnvironmentVariable('CUSTOMS_PATH_UPDATED', $null, 'User')
                }
                $persisted = $true
            } finally { $key.Close() }
        }

        & $py $script install --command $shim @extra
        if ($LASTEXITCODE -ne 0) { Stop-Install "setup did not finish (exit code $LASTEXITCODE)." }
        if (-not $wasOnPath) {
            if ($env:CUSTOMS_NO_MODIFY_PATH) { Write-Host "  Your PATH was left unchanged (CUSTOMS_NO_MODIFY_PATH is set)." -ForegroundColor DarkGray }
            # Started with -c or -File (from CMD: powershell -c "irm ... | iex"), this PowerShell ends
            # with the script, and so does its PATH change: the person types in the shell that started it.
            $ownProcess = $false
            foreach ($a in @([Environment]::GetCommandLineArgs() | Select-Object -Skip 1)) {
                if ($a -match '^[-/]([a-z]+)$') {
                    foreach ($p in 'command', 'encodedcommand', 'file') { if ($p.StartsWith($Matches[1].ToLower())) { $ownProcess = $true } }
                }
            }
            if ($persisted -and -not $ownProcess) {
                Write-Host "  To type just 'customs' in CMD, or in a window that was already open, open a new one first." -ForegroundColor DarkGray
            } else {
                # The full path, written so that the person's shell runs it: CMD and PowerShell quote differently.
                $parent = ''
                if ($ownProcess) {
                    try { $parent = (Get-Process -Id (Get-CimInstance Win32_Process -Filter "ProcessId = $PID").ParentProcessId).ProcessName } catch { }
                }
                $run = if ($shim -notmatch '[\s''"`$&()%^;,@{}]') { $shim }
                       elseif ($parent -eq 'cmd') { "`"$shim`"" }
                       else { "& '" + ($shim -replace "'", "''") + "'" }
                $when = if ($persisted) { 'Until you open a new terminal, run it as' } else { 'Run it as' }
                Write-Host "  $when  $run doctor" -ForegroundColor DarkGray
            }
            Write-Host ''
        }
    } catch {
        Write-Host ''
        Write-Host "  customs: $($_.Exception.Message)" -ForegroundColor Yellow
        Write-Host ''
        # Run as a file: exit 1. Run with `irm | iex`: never close the person's window.
        if ($PSCommandPath) { exit 1 }
        $global:LASTEXITCODE = 1
    }
}
