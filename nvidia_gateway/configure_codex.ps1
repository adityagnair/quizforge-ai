$ErrorActionPreference = 'Stop'
$configPath = Join-Path $env:USERPROFILE '.codex\config.toml'

if (-not (Test-Path -LiteralPath $configPath)) {
    throw "Codex config was not found at $configPath"
}

$config = [System.IO.File]::ReadAllText($configPath)
if ($config -match '(?m)^\[model_providers\.nvidia\]') {
    throw 'A [model_providers.nvidia] block already exists. Review the config and merge manually.'
}

if ($config -notmatch '(?m)^model\s*=') {
    throw 'No top-level model setting was found. Review the config and merge manually.'
}

$config = [regex]::Replace(
    $config,
    '(?m)^model\s*=.*$',
    'model = "nvidia/nemotron-3-ultra-550b-a55b"',
    1
)

if ($config -match '(?m)^model_provider\s*=') {
    $config = [regex]::Replace($config, '(?m)^model_provider\s*=.*$', 'model_provider = "nvidia"', 1)
} else {
    $config = [regex]::Replace($config, '(?m)^model\s*=.*$', '$0' + "`r`n" + 'model_provider = "nvidia"', 1)
}

$provider = @'

[model_providers.nvidia]
name = "NVIDIA via local gateway"
base_url = "http://127.0.0.1:8765/v1"
env_key = "NVIDIA_GATEWAY_API_KEY"
wire_api = "responses"
'@

[System.IO.File]::WriteAllText($configPath, $config.TrimEnd() + $provider + "`r`n")
Write-Output 'Codex config updated for the local NVIDIA Responses gateway.'
