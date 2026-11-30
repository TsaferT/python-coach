$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$runtime = Join-Path $PSScriptRoot '.local-runtime'
$engineDirectory = Join-Path $runtime 'llama'
$engine = Join-Path $engineDirectory 'llama-server.exe'
$modelDirectory = Join-Path $runtime 'models'
$modelPath = Join-Path $modelDirectory 'qwen2.5-0.5b-instruct.gguf'

function Receive-Artifact {
    param([string]$Url, [string]$Path, [string]$Sha256)

    $partial = "$Path.part"
    Write-Host "Downloading $([System.IO.Path]::GetFileName($Path))"
    & curl.exe --fail --location --connect-timeout 20 --continue-at - --output $partial $Url
    if ((Test-Path -LiteralPath $partial -PathType Leaf) -and
        (Get-FileHash -LiteralPath $partial -Algorithm SHA256).Hash -eq $Sha256) {
        Move-Item -LiteralPath $partial -Destination $Path
    } elseif ($LASTEXITCODE -ne 0) {
        throw 'Download interrupted. Rerun setup to resume.'
    } else {
        Remove-Item -LiteralPath $partial
        throw 'Download checksum mismatch. Rerun setup to download a fresh copy.'
    }
}

New-Item -ItemType Directory -Path $modelDirectory -Force | Out-Null

if (-not (Test-Path -LiteralPath $engine -PathType Leaf)) {
    $archive = Join-Path $runtime 'llama-b12728-bin-win-cpu-x64.zip'
    $archiveHash = 'a8ace09d44bb10e2617268c55c3f2db0e0adeedd9c1ba722969920665a3ae698'
    if ((Test-Path -LiteralPath $archive -PathType Leaf) -and
        (Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash -ne $archiveHash) {
        Remove-Item -LiteralPath $archive
    }
    if (-not (Test-Path -LiteralPath $archive -PathType Leaf)) {
        Receive-Artifact -Url 'https://github.com/ggml-org/llama.cpp/releases/download/b12728/llama-b12728-bin-win-cpu-x64.zip' `
            -Path $archive -Sha256 $archiveHash
    }
    $staging = Join-Path $runtime 'llama-staging'
    Expand-Archive -LiteralPath $archive -DestinationPath $staging -Force
    New-Item -ItemType Directory -Path $engineDirectory -Force | Out-Null
    Get-ChildItem -LiteralPath $staging -Force | Where-Object Name -ne 'llama-server.exe' |
        Move-Item -Destination $engineDirectory -Force
    Move-Item -LiteralPath (Join-Path $staging 'llama-server.exe') -Destination $engine
    Remove-Item -LiteralPath $staging, $archive
}

if (-not (Test-Path -LiteralPath $modelPath -PathType Leaf)) {
    $modelHash = 'c5396e06af294bd101b30dce59131a76d2b773e76950acc870eda801d3ab0515'
    Receive-Artifact -Url "https://registry.ollama.ai/v2/library/qwen2.5/blobs/sha256:$modelHash" `
        -Path $modelPath -Sha256 $modelHash
}

Write-Host 'Setup complete. Run Start-PythonCoach.cmd to open OpenCode.'
