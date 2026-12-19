# Run after --studio-check, --review, --hood-check and --battery-check.
# Keep the raw PNGs in target, and publish full-resolution JPEGs in the gallery.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$root = Split-Path -Parent $PSScriptRoot
$folder = Join-Path $root 'comparison\studio'
New-Item -ItemType Directory -Force -Path $folder | Out-Null
$shots = @(
    'cabin', 'polish', 'engine-detail',
    'lamps-on', 'night', 'night-rear', 'light-pools', 'night-lamp', 'taillight',
    'new-lamp', 'leftlamp', 'windshield', 'new-wheel', 'other', 'rear-glass', 'side', 'low',
    'partial', 'raised', 'inside', 'bay', 'motor', 'closed',
    'battery-hover', 'battery-lift', 'battery-empty', 'battery-tray', 'battery-out', 'battery-installed'
)
foreach ($i in 0..8) { $shots += "turn$($i * 15)" }
foreach ($name in $shots + 'day') {
    if (-not (Test-Path -LiteralPath (Join-Path $root "target\$name.png"))) {
        throw "Missing screenshot in target: $name.png"
    }
}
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
Copy-Item -LiteralPath (Join-Path $root 'target\day.png') -Destination (Join-Path $root 'preview.png')
Write-Output "Exported $($shots.Count) shots and preview.png"
