param([string]$Prompt)

$ErrorActionPreference = 'Stop'
$runtime = Join-Path $PSScriptRoot '.local-runtime'
$serverExe = Join-Path $runtime 'llama\llama-server.exe'
$modelPath = '.local-runtime/models/qwen2.5-0.5b-instruct.gguf'
$desktopCli = Join-Path $env:USERPROFILE 'AppData\Local\Programs\@opencodedesktop\resources\opencode-cli.exe'
$opencode = if (Test-Path -LiteralPath $desktopCli) {
    $desktopCli
} else {
    (Get-Command opencode -CommandType Application).Source
}

$server = $null
Push-Location -LiteralPath $PSScriptRoot
try {
    if (-not (Test-Path -LiteralPath $serverExe) -or -not (Test-Path -LiteralPath $modelPath)) {
        throw 'Local llama.cpp or Qwen model is missing from .local-runtime. See README.md.'
    }
    $listeners = [Net.NetworkInformation.IPGlobalProperties]::GetIPGlobalProperties().GetActiveTcpListeners()
    if ($listeners.Port -contains 18641) {
        throw 'Port 18641 is in use. Close the other Python Coach session and try again.'
    }

    $server = Start-Process -FilePath $serverExe -WorkingDirectory $PSScriptRoot `
        -ArgumentList @('--host', '127.0.0.1', '--port', '18641', '--model', $modelPath,
            '--alias', 'qwen2.5-0.5b-instruct', '--ctx-size', '8192', '--parallel', '1',
            '--chat-template', 'chatml', '--n-predict', '384', '--temp', '0.7',
            '--top-p', '0.8', '--top-k', '20', '--repeat-penalty', '1.1') `
        -WindowStyle Hidden -PassThru -RedirectStandardError (Join-Path $runtime "llama-$PID.log")

    $deadline = [DateTime]::UtcNow.AddSeconds(45)
    $ready = $false
    while (-not $server.HasExited -and [DateTime]::UtcNow -lt $deadline) {
        try {
            $health = Invoke-RestMethod -Uri 'http://127.0.0.1:18641/health' -TimeoutSec 1 -UseBasicParsing
            if ($health.status -eq 'ok') {
                $ready = $true
                break
            }
        } catch { }
        Start-Sleep -Milliseconds 350
    }
    if (-not $ready -or $server.HasExited) {
        throw "Local model did not start. See .local-runtime/llama-$PID.log."
    }

    if ($Prompt) {
        & $opencode run --standalone --agent python-coach -- $Prompt
    } else {
        & $opencode --standalone
    }
    $exitCode = $LASTEXITCODE
} finally {
    if ($server -and -not $server.HasExited) {
        Stop-Process -InputObject $server
    }
    Pop-Location
}

exit $exitCode
