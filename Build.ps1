param([switch]$Run,[switch]$NoPause)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$exitCode = 1
function Invoke-Checked {
    param([string]$Exe,[string[]]$ArgsList)
    & $Exe @ArgsList
    if ($LASTEXITCODE -ne 0) { throw "Command failed ($LASTEXITCODE): $Exe $ArgsList" }
}
# Probe optional interpreters without treating a missing version as fatal.
$probeCode = 'import sys; assert (3,11)<=sys.version_info[:2]<=(3,13) and sys.maxsize > 2**32; print(sys.executable)'
function Find-CompatiblePython {
    param([string]$Exe,[string[]]$Prefix = @())
    $ErrorActionPreference = 'Continue'
    try {
        $output = & $Exe @Prefix '-I' '-c' $probeCode 2>$null
        if ($LASTEXITCODE -eq 0 -and $output) {
            $path = ([string]($output | Select-Object -Last 1)).Trim()
            if (Test-Path -LiteralPath $path -PathType Leaf) { return $path }
        }
    } catch { }
    return $null
}
try {
    $venv = Join-Path $PSScriptRoot '.venv'
    $python = Join-Path $venv 'Scripts\python.exe'
    if (!(Test-Path -LiteralPath $python)) {
        $base = $null
        if ($env:ORFIX_PYTHON) {
            $base = Find-CompatiblePython -Exe $env:ORFIX_PYTHON
        }
        $launcher = Get-Command py.exe -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
        if (!$base -and $launcher) {
            foreach ($version in @('-3.12','-3.11','-3.13')) {
                Write-Host "Checking Python $version ..."
                $base = Find-CompatiblePython -Exe $launcher.Source -Prefix @($version)
                if ($base) { break }
            }
        }
        if (!$base) {
            foreach ($cmd in @(Get-Command python.exe -CommandType Application -All -ErrorAction SilentlyContinue)) {
                # Do not launch a Microsoft Store placeholder.
                if ($cmd.Source -like '*\Microsoft\WindowsApps\python.exe') { continue }
                $base = Find-CompatiblePython -Exe $cmd.Source
                if ($base) { break }
            }
        }
        if (!$base) {
            foreach ($minor in @('312','311','313')) {
                if (!$env:LOCALAPPDATA) { break }
                $candidate = Join-Path $env:LOCALAPPDATA "Programs\Python\Python$minor\python.exe"
                if (Test-Path -LiteralPath $candidate -PathType Leaf) {
                    $base = Find-CompatiblePython -Exe $candidate
                    if ($base) { break }
                }
            }
        }
        if (!$base) {
            Write-Host 'No compatible 64-bit Python 3.11, 3.12 or 3.13 interpreter was detected.' -ForegroundColor Yellow
            Write-Host 'Install Python 3.12 x64: winget install --id Python.Python.3.12 -e'
            Write-Host 'Alternatively: https://www.python.org/downloads/windows/'
            Write-Host 'After installation, reopen CMD and run Run.cmd or Build.cmd again.'
            Write-Host 'For a custom installation set ORFIX_PYTHON to the full path of python.exe.'
            throw 'Python runtime required for source execution and building.'
        }
        Write-Host "Selected Python: $base"
        Invoke-Checked $base @('-m','venv',$venv)
    }
    if (!(Find-CompatiblePython -Exe $python)) {
        throw 'Existing .venv is not compatible. Rename the .venv folder and run the script again.'
    }
    Invoke-Checked $python @('-I','-c',$probeCode)
    if ($Run) {
        Invoke-Checked $python @('-m','pip','install','-r','requirements.txt')
        Invoke-Checked $python @('main.py')
    } else {
        $buildProfile = 'slim2'
        if ($env:ORFIX_BUILD_PROFILE -eq 'ultra') { $buildProfile = 'ultra' }
        $env:ORFIX_BUILD_PROFILE = $buildProfile
        $dist = 'build\bin-' + $buildProfile
        $work = 'build\pyinstaller-' + $buildProfile
        New-Item -ItemType Directory -Force -Path 'build\logs' | Out-Null
        $log = Join-Path $PSScriptRoot ('build\logs\build-' + $buildProfile + '-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '.txt')
        Start-Transcript -Path $log | Out-Null
        try {
            Invoke-Checked $python @('-m','pip','install','-r','requirements-dev.txt')
            Invoke-Checked $python @('-m','ui.shader_build','--required')
            Invoke-Checked $python @('-m','pytest','-q')
            $sourceSmoke = Join-Path $PSScriptRoot 'build\source-smoke.json'
            Remove-Item -LiteralPath $sourceSmoke -ErrorAction SilentlyContinue
            Invoke-Checked $python @('main.py','--self-test-output',$sourceSmoke)
            if (!(Test-Path $sourceSmoke) -or !(Get-Content -Raw $sourceSmoke | ConvertFrom-Json).qml_loaded) { throw 'Native QML source smoke test failed.' }
            Invoke-Checked $python @('-m','PyInstaller','--clean','--noconfirm','--distpath',$dist,'--workpath',$work,'ORFixRepair.spec')
            $exe = Join-Path $PSScriptRoot ($dist + '\ORFixRepair_v5_1_2.exe')
            if (!(Test-Path -LiteralPath $exe)) { throw 'Expected EXE not found.' }
            $archiveReport = Join-Path $PSScriptRoot ('build\exe_size_report_' + $buildProfile + '.txt')
            Invoke-Checked $python @('packaging/archive_audit.py',$exe,$archiveReport,$buildProfile)
            $smoke = Join-Path $PSScriptRoot ('build\exe-smoke-' + $buildProfile + '.json')
            Remove-Item -LiteralPath $smoke -ErrorAction SilentlyContinue
            $proc = Start-Process -FilePath $exe -ArgumentList ('--self-test-output "' + $smoke + '"') -PassThru
            if (!$proc.WaitForExit(180000)) { $proc.Kill(); throw 'Frozen QML smoke test timed out.' }
            if ($proc.ExitCode -ne 0 -or !(Test-Path $smoke) -or !(Get-Content -Raw $smoke | ConvertFrom-Json).qml_loaded) { throw 'Frozen QML smoke test failed. Do not release this EXE.' }
            & $python -m pip freeze | Set-Content -Encoding UTF8 'build\requirements-lock-built.txt'
            Get-FileHash -Algorithm SHA256 -LiteralPath $exe | Format-List
            Write-Host "Build and QML smoke checks passed: $exe"
        } finally { Stop-Transcript | Out-Null }
    }
    $exitCode=0
} catch { Write-Host $_.Exception.Message -ForegroundColor Red }
finally { if (!$NoPause) { Read-Host 'Press Enter to exit' | Out-Null } }
exit $exitCode
