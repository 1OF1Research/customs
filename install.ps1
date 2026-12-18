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

    function Stop-Install([string]$message) { throw [System.OperationCanceledException]::new($message) }

    function Get-File([string]$src, [string]$name, [string]$dest) {
        # The latest release first (GitHub counts its downloads), then main if there is no release yet.
        $bases = @($src) + $(if ($fallback) { @($fallback) } else { @() })
        foreach ($b in $bases) {
            try {
                if ($b -match '^https?://') {
                    Invoke-WebRequest -UseBasicParsing -Uri "$b/$name" -OutFile $dest
                } else {
                    Copy-Item -Path (Join-Path $b $name) -Destination $dest
                }
                return
            } catch {
                $last = $_.Exception.Message
            }
        }
        Stop-Install "could not get $name from $src ($last)"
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
        $py = $null
        foreach ($cand in @('py -3', 'python', 'python3')) {
            $parts = $cand -split ' '
            if (-not (Get-Command $parts[0] -CommandType Application -ErrorAction SilentlyContinue)) { continue }
            $pre = @($parts | Select-Object -Skip 1)
            try {
                $out = & $parts[0] @pre -c 'import sys; assert sys.version_info >= (3, 9); print(sys.executable)' 2>$null
            } catch { continue }
            if ($LASTEXITCODE -eq 0 -and $out) { $py = ([string]($out | Select-Object -First 1)).Trim(); break }
        }
        if (-not $py) {
            Stop-Install 'needs Python 3.9 or newer. Install it with "winget install Python.Python.3.13" (or from python.org), then run this again.'
        }

        if ($dry) {
            $tmp = Join-Path ([IO.Path]::GetTempPath()) ("customs-" + [guid]::NewGuid().ToString('N'))
            New-Item -ItemType Directory -Force -Path $tmp | Out-Null
            try {
                Get-File $src 'customs.py' (Join-Path $tmp 'customs.py')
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
        foreach ($name in @('customs.py', 'customs_words.txt')) {
            $dest = Join-Path $dir $name
            Get-File $src $name "$dest.new"
            if ($name -eq 'customs.py') {  # a cut-off download or an HTML error page must not replace a working copy
                & $py -c "import ast,sys; ast.parse(open(sys.argv[1], encoding='utf-8').read())" "$dest.new" 2>$null
                if ($LASTEXITCODE -ne 0) {
                    Remove-Item -Force -ErrorAction SilentlyContinue "$dest.new"
                    Stop-Install 'the downloaded customs.py is not valid Python; nothing was changed. Try again in a minute.'
                }
            }
            Move-Item -Force -Path "$dest.new" -Destination $dest
        }

        # The `customs` command: customs.cmd for PowerShell and CMD, and an
        # extensionless sh script for Git Bash.
        New-Item -ItemType Directory -Force -Path $bin | Out-Null
        Set-Content -Path $shim -Encoding ASCII -Value "@`"$py`" `"$script`" %*"
        $shPy = $py -replace '\\', '/'
        $shScript = $script -replace '\\', '/'
        [IO.File]::WriteAllText((Join-Path $bin 'customs'), "#!/bin/sh`nexec `"$shPy`" `"$shScript`" `"`$@`"`n")

        # PATH: this window now, and every new terminal (the user PATH in the
        # registry, read and written raw so %VARIABLES% in it stay unexpanded).
        $persisted = $false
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
        if ($PSCommandPath -and $persisted) {
            # Run as a file, this script's PATH change ends with it: say so.
            Write-Host "  Open a new terminal to type just 'customs'." -ForegroundColor DarkGray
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
