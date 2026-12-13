# Set up this PowerShell process only.
$env:Path = "$HOME\.cargo\bin;$env:Path"
$root = rustc --print sysroot
$env:Path = "$PSScriptRoot\.local;$root\lib\rustlib\x86_64-pc-windows-gnu\bin\self-contained;$env:Path"
