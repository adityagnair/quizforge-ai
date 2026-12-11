# Local NVIDIA Responses Gateway

This local bridge lets Codex's Responses API client use NVIDIA's OpenAI-compatible Chat Completions endpoint. It is bound to loopback and forwards only to `https://integrate.api.nvidia.com/v1/chat/completions`.

## Credentials

Create `%USERPROFILE%\.config\nvidia\agent.env` yourself in a text editor. Keep one entry for each variable and never commit this file:

```dotenv
NVIDIA_API_KEY='enter-your-NVIDIA-key-locally'
NVIDIA_GATEWAY_API_KEY='enter-a-long-random-local-gateway-secret'
```

The gateway reads both values directly from this file. It does not print them. The gateway key is also used by Codex to authenticate to this local server.

## Install and run (PowerShell)

From the repository directory:

```powershell
py -3 -m venv .venv-gateway
.\.venv-gateway\Scripts\python.exe -m pip install -r nvidia_gateway\requirements.txt
.\.venv-gateway\Scripts\python.exe -m uvicorn nvidia_gateway.server:app --host 127.0.0.1 --port 8765
```

Keep the terminal open while using Codex. Check `http://127.0.0.1:8765/health` for a credential-free health response.

## Codex configuration

Merge this into `%USERPROFILE%\.codex\config.toml`:

```toml
model = "nvidia/nemotron-3-ultra-550b-a55b"
model_provider = "nvidia"

[model_providers.nvidia]
name = "NVIDIA via local gateway"
base_url = "http://127.0.0.1:8765/v1"
env_key = "NVIDIA_GATEWAY_API_KEY"
wire_api = "responses"
```

Before launching Codex from PowerShell, load only the gateway key into that process without displaying it:

```powershell
$secretPath = Join-Path $HOME '.config\nvidia\agent.env'
$line = Get-Content -LiteralPath $secretPath | Where-Object { $_ -match '^\s*NVIDIA_GATEWAY_API_KEY\s*=' } | Select-Object -First 1
if (-not $line) { throw 'NVIDIA_GATEWAY_API_KEY is missing from the local secret file.' }
$value = ($line -split '=', 2)[1].Trim().Trim('"').Trim("'")
if (-not $value -or $value -match 'YOUR_KEY_HERE|<YOUR_API_KEY>') { throw 'NVIDIA_GATEWAY_API_KEY is not configured.' }
$env:NVIDIA_GATEWAY_API_KEY = $value
Remove-Variable value, line, secretPath
```

Then launch Codex from that same PowerShell session. Do not run with PowerShell tracing/transcription enabled, and do not print the environment variable.

## Scope and limitations

- The bridge binds only to `127.0.0.1`; do not expose it to a network without adding transport security and access controls.
- Streaming requests receive valid Responses lifecycle events, but the NVIDIA request itself is completed before those events are emitted.
- Text, JSON response formats, and function tools are translated. Image/audio input, provider-native reasoning controls, and some Responses-specific fields are not translated.
- The model/provider must be available to your NVIDIA account. NVIDIA usage limits and billing apply.
