param([string]$Project = 'medrestore-rabbit-check')

$ErrorActionPreference = 'Stop'
$settings = @{}
Get-Content (Join-Path $PSScriptRoot '..\.env') | ForEach-Object {
    if ($_ -match '^([A-Z][A-Z0-9_]*)=(.*)$') { $settings[$Matches[1]] = $Matches[2] }
}
$names = @('RABBITMQ_ADMIN_PASSWORD', 'RABBITMQ_ASSET_PASSWORD', 'RABBITMQ_RESTORATION_PASSWORD', 'RABBITMQ_INFERENCE_PASSWORD')
$lines = foreach ($name in $names) {
    if ([string]::IsNullOrWhiteSpace($settings[$name])) { throw "Missing $name in local .env." }
    "$name=$($settings[$name])"
}
$credentialsPath = Join-Path $PSScriptRoot '..\secrets\rabbit-client.env'
if (-not (Test-Path (Split-Path $credentialsPath))) { New-Item -ItemType Directory -Path (Split-Path $credentialsPath) | Out-Null }
$lines | Set-Content $credentialsPath -Encoding utf8NoBOM
$image = 'medrestore/rabbit-amqp-smoke:0.1.0'
$scriptPath = Join-Path $PSScriptRoot '..\tests\smoke'
& docker build -q -t $image $scriptPath
if ($LASTEXITCODE -ne 0) { throw 'AMQP smoke image build failed.' }
& docker run --rm --network "${Project}_messaging" --env-file $credentialsPath $image
if ($LASTEXITCODE -ne 0) { throw "AMQP smoke failed (exit $LASTEXITCODE)." }
