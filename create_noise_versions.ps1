# Add deterministic, moderate synthetic room hiss to clips 11-20 (no extra packages).
$ErrorActionPreference = 'Stop'
$folder = Join-Path $PSScriptRoot 'audio'
for ($clip = 11; $clip -le 20; $clip++) {
    $path = Join-Path $folder ('clip{0:D2}.wav' -f $clip)
    [byte[]]$bytes = [System.IO.File]::ReadAllBytes($path)
    if ([System.Text.Encoding]::ASCII.GetString($bytes, 0, 4) -ne 'RIFF') { throw "Not a RIFF WAV: $path" }
    $offset = 12
    $dataOffset = -1
    $dataLength = 0
    $channels = 0
    $bits = 0
    while ($offset + 8 -le $bytes.Length) {
        $tag = [System.Text.Encoding]::ASCII.GetString($bytes, $offset, 4)
        $length = [BitConverter]::ToInt32($bytes, $offset + 4)
        if ($tag -eq 'fmt ') {
            $channels = [BitConverter]::ToInt16($bytes, $offset + 10)
            $bits = [BitConverter]::ToInt16($bytes, $offset + 22)
            $format = [BitConverter]::ToInt16($bytes, $offset + 8)
        }
        if ($tag -eq 'data') { $dataOffset = $offset + 8; $dataLength = $length; break }
        $offset += 8 + $length + ($length % 2)
    }
    if ($format -ne 1 -or $channels -ne 1 -or $bits -ne 16 -or $dataOffset -lt 0) { throw "Expected mono 16-bit PCM WAV: $path" }
    $count = [int]($dataLength / 2)
    $sumSquares = 0.0
    for ($i = 0; $i -lt $count; $i++) {
        $v = [BitConverter]::ToInt16($bytes, $dataOffset + 2 * $i)
        $sumSquares += [double]$v * $v
    }
    $rms = [Math]::Sqrt($sumSquares / [Math]::Max(1, $count))
    $sigma = [Math]::Max(1.0, $rms / [Math]::Pow(10.0, 12.0 / 20.0))
    $rng = [System.Random]::new(20261220 + $clip)
    for ($i = 0; $i -lt $count; $i++) {
        # Box-Muller Gaussian noise with a deterministic per-clip seed.
        $u1 = [Math]::Max(1e-12, $rng.NextDouble())
        $u2 = $rng.NextDouble()
        $noise = $sigma * [Math]::Sqrt(-2.0 * [Math]::Log($u1)) * [Math]::Cos(2.0 * [Math]::PI * $u2)
        $v = [BitConverter]::ToInt16($bytes, $dataOffset + 2 * $i)
        $mixed = [int][Math]::Round($v + $noise)
        $mixed = [Math]::Max(-32768, [Math]::Min(32767, $mixed))
        $sampleBytes = [BitConverter]::GetBytes([int16]$mixed)
        $bytes[$dataOffset + 2 * $i] = $sampleBytes[0]
        $bytes[$dataOffset + 2 * $i + 1] = $sampleBytes[1]
    }
    [System.IO.File]::WriteAllBytes($path, $bytes)
}
Write-Host 'Added deterministic moderate synthetic room hiss to clips 11-20 (about 12 dB SNR).'
