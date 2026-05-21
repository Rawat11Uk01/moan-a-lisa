# Generate minimal placeholder WAV files without Python
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$sounds = Join-Path $root "app\assets\sounds"
$categories = @("funny", "anime", "robot", "dramatic", "sarcastic")

function New-ToneWav($path, [int]$freq, [double]$durationSec) {
    $sampleRate = 44100
    $sampleCount = [int]($sampleRate * $durationSec)
    $dataSize = $sampleCount * 2
    $fs = [System.IO.File]::Create($path)
    $bw = New-Object System.IO.BinaryWriter($fs)
    $bw.Write([char[]]@('R','I','F','F'))
    $bw.Write([int](36 + $dataSize))
    $bw.Write([char[]]@('W','A','V','E'))
    $bw.Write([char[]]@('f','m','t',' '))
    $bw.Write([int]16)
    $bw.Write([int16]1)
    $bw.Write([int16]1)
    $bw.Write([int]$sampleRate)
    $bw.Write([int]($sampleRate * 2))
    $bw.Write([int16]2)
    $bw.Write([int16]16)
    $bw.Write([char[]]@('d','a','t','a'))
    $bw.Write([int]$dataSize)
    for ($i = 0; $i -lt $sampleCount; $i++) {
        $t = $i / $sampleRate
        $env = [Math]::Exp(-$t * 8)
        $v = [int](16000 * $env * [Math]::Sin(2 * [Math]::PI * $freq * $t))
        if ($v -gt 32767) { $v = 32767 }
        if ($v -lt -32768) { $v = -32768 }
        $bw.Write([int16]$v)
    }
    $bw.Close()
    $fs.Close()
}

foreach ($cat in $categories) {
    $dir = Join-Path $sounds $cat
    New-Item -ItemType Directory -Force -Path $dir | Out-Null
    New-ToneWav (Join-Path $dir "${cat}_1.wav") 440 0.12
    New-ToneWav (Join-Path $dir "${cat}_2.wav") 660 0.10
    New-ToneWav (Join-Path $dir "${cat}_3.wav") 880 0.08
}
$iconPath = Join-Path $root "app\assets\icon.ico"
try {
    Add-Type -AssemblyName System.Drawing
    $bmp = New-Object System.Drawing.Bitmap 64, 64
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $g.Clear([System.Drawing.Color]::Transparent)
    $brush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(255, 255, 200, 120))
    $g.FillEllipse($brush, 4, 4, 56, 56)
    $pen = New-Object System.Drawing.Pen ([System.Drawing.Color]::FromArgb(255, 40, 30, 20)), 3
    $g.DrawEllipse($pen, 4, 4, 56, 56)
    $icon = [System.Drawing.Icon]::FromHandle($bmp.GetHicon())
    $fs = [System.IO.File]::Create($iconPath)
    $icon.Save($fs)
    $fs.Close()
    $g.Dispose()
    $bmp.Dispose()
    Write-Host "Icon created: $iconPath"
} catch {
    Write-Host "Icon skipped (System.Drawing unavailable): $_"
}

Write-Host "WAV assets created under $sounds"
