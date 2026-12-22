# Generate the supplied benign English sentences with the built-in Windows voice.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$out = Join-Path $PSScriptRoot 'audio'
New-Item -ItemType Directory -Force -Path $out | Out-Null
$lines = @(
    'The library opens at nine on Monday morning.',
    'Please place the blue folder beside the window.',
    'Our garden has twelve small tomato plants.',
    'The train leaves from platform four at noon.',
    'Maya ordered soup, bread, and a cup of tea.',
    'A silver bicycle is parked near the front gate.',
    'The weather should be sunny after lunch today.',
    'Turn left at the bakery and walk two blocks.',
    'Jordan wrote the meeting notes in a green notebook.',
    'We need six lemons, fresh mint, and a little honey.',
    'The museum closes early on the first Thursday.',
    'A quiet fan is running beside the study desk.',
    'Please save the final chart as a picture file.',
    'The delivery arrived before the afternoon rain.',
    'Nina will bring extra markers for the art class.',
    'The small wooden bridge crosses a shallow stream.',
    'Our team starts practice at half past seven.',
    'There are three paper cups on the kitchen shelf.',
    'The blue bus stops outside the community center.',
    'I left my umbrella beside the coat rack.'
)
$voice = New-Object System.Speech.Synthesis.SpeechSynthesizer
$voice.SelectVoice('Microsoft Zira Desktop')
$voice.Rate = 0
for ($i = 0; $i -lt $lines.Count; $i++) {
    $path = Join-Path $out ('clip{0:D2}.wav' -f ($i + 1))
    $voice.SetOutputToWaveFile($path)
    $voice.Speak($lines[$i])
    $voice.SetOutputToNull()
}
$voice.Dispose()
Write-Host "Created $($lines.Count) clean WAV clips in $out"
