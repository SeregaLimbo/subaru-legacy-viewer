# Capture --lift-check, --trunk-check, --door-check, --cabin-check, --engine-check and --hood-check first.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$root = Split-Path -Parent $PSScriptRoot
$folder = Join-Path $root 'comparison\engine'
New-Item -ItemType Directory -Force -Path $folder | Out-Null
$shots = foreach ($line in Get-Content -Encoding UTF8 (Join-Path $folder 'index.html')) {
    if ($line -match "^\['([a-z-]+)',") { $Matches[1] }
}
if (!$shots.Count) { throw 'Empty gallery' }
$jpeg = [Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() |
    Where-Object MimeType -eq 'image/jpeg'
$settings = [Drawing.Imaging.EncoderParameters]::new(1)
$settings.Param[0] = [Drawing.Imaging.EncoderParameter]::new([Drawing.Imaging.Encoder]::Quality, [long]94)
try {
    foreach ($name in $shots) {
        $frame = [Drawing.Image]::FromFile((Join-Path $root "target\$name.png"))
        try { $frame.Save((Join-Path $folder "$name.jpg"), $jpeg, $settings) }
        finally { $frame.Dispose() }
    }
} finally { $settings.Dispose() }
Write-Output "Exported $($shots.Count) viewer frames"
