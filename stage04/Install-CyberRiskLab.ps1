$ErrorActionPreference = 'Stop'
$base = Join-Path $env:LOCALAPPDATA 'CyberRiskLab'
$app = Join-Path $base 'App'
$runtime = Join-Path $base 'Runtime'
$src = Join-Path $PSScriptRoot 'CyberRiskLab'
if (!(Test-Path (Join-Path $src 'app.py'))) { throw 'Extract the entire ZIP before installation.' }
if (-not [Environment]::Is64BitOperatingSystem) { throw 'This package requires 64-bit Windows.' }
New-Item -ItemType Directory -Force -Path $base,$app | Out-Null
$python = Join-Path $runtime 'python.exe'
function Test-Python([string]$p) {
    if (!(Test-Path $p)) { return $false }
    & $p -c "import tkinter,sys; assert sys.version_info >= (3,10)" 2>$null
    return ($LASTEXITCODE -eq 0)
}
if (!(Test-Python $python)) {
    $py = Get-Command py.exe -ErrorAction SilentlyContinue
    if ($py) {
        try {
            $candidate = & $py.Source -3 -c "import tkinter,sys; assert sys.version_info >= (3,10); print(sys.executable)" 2>$null
            if ($LASTEXITCODE -eq 0 -and $candidate -and (Test-Python $candidate)) { $python = $candidate }
        } catch {}
    }
}
if (!(Test-Python $python)) {
    $installer = Join-Path $PSScriptRoot 'python-3.13.17-amd64.exe'
    if (!(Test-Path $installer)) { throw 'Install Python 3.10+ with Tcl/Tk from python.org, then retry, or use the full setup ZIP.' }
    $expected = '5da012101ba2e17113a9a1cd901e9ce1441086f2b7ecb5de06ec94163899a190'
    if ((Get-FileHash $installer -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expected) { throw 'Python installer hash mismatch.' }
    $sig = Get-AuthenticodeSignature $installer
    if ($sig.Status -ne 'Valid' -or $sig.SignerCertificate.Subject -notmatch 'Python Software Foundation') { throw ('Python signature verification failed: '+$sig.Status) }
    $args = "/passive InstallAllUsers=0 TargetDir=`"$runtime`" Include_launcher=0 Include_test=0 Include_tcltk=1 Include_pip=0 PrependPath=0 Shortcuts=0 AssociateFiles=0"
    $proc = Start-Process -FilePath $installer -ArgumentList $args -Wait -PassThru
    if ($proc.ExitCode -notin @(0,3010)) { throw ('Python setup returned '+$proc.ExitCode) }
    $python = Join-Path $runtime 'python.exe'
}
if (!(Test-Python $python)) { throw 'Python/Tkinter verification failed.' }
Copy-Item -Path (Join-Path $src '*') -Destination $app -Recurse -Force
$pythonw = Join-Path (Split-Path $python) 'pythonw.exe'
if (!(Test-Path $pythonw)) { $pythonw = $python }
$shell = New-Object -ComObject WScript.Shell
$desktop = [Environment]::GetFolderPath('DesktopDirectory')
$link = $shell.CreateShortcut((Join-Path $desktop 'CyberRiskLab.lnk'))
$link.TargetPath = $pythonw
$link.Arguments = '"' + (Join-Path $app 'app.py') + '"'
$link.WorkingDirectory = $app
$link.Description = 'CyberRiskLab 1.0 research laboratory'
$link.Save()
Write-Host 'Installation finished. Start CyberRiskLab from the desktop shortcut.'
