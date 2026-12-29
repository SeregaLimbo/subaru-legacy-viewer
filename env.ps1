# Set up this PowerShell process only.
$env:Path = "$HOME\.cargo\bin;$env:Path"
$root = rustc --print sysroot
$env:Path = "$PSScriptRoot\.local;$root\lib\rustlib\x86_64-pc-windows-gnu\bin\self-contained;$env:Path"
# Recent GNU dlltool resolves 'as' next to its executable, ignoring PATH.
$bin = "$root\lib\rustlib\x86_64-pc-windows-gnu\bin\self-contained"
if ((Test-Path "$PSScriptRoot\.local\as.exe") -and (Test-Path "$bin\dlltool.exe")) {
    $dlltool = "$PSScriptRoot\.local\dlltool.exe"
    if (!(Test-Path $dlltool) -or ((Get-FileHash $dlltool).Hash -ne (Get-FileHash "$bin\dlltool.exe").Hash)) {
        Copy-Item -LiteralPath "$bin\dlltool.exe" -Destination $dlltool
    }
    if (!$env:RUSTFLAGS) { $env:RUSTFLAGS = "-C dlltool=$dlltool" }
}
