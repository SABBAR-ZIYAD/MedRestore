$ErrorActionPreference = 'Stop'
$envFile = Join-Path $PSScriptRoot '..\.env'
if (-not (Test-Path $envFile)) { throw 'Local .env is missing.' }
$settings = @{}
Get-Content $envFile | ForEach-Object {
    if ($_ -match '^([A-Z][A-Z0-9_]*)=(.*)$') { $settings[$Matches[1]] = $Matches[2] }
}
foreach ($key in @('S3_ACCESS_KEY', 'S3_SECRET_KEY')) {
    if ([string]::IsNullOrWhiteSpace($settings[$key])) { throw "Missing $key in local .env." }
}
$config = @{
    identities = @(@{
        name = 'asset_service'
        credentials = @(@{ accessKey = $settings.S3_ACCESS_KEY; secretKey = $settings.S3_SECRET_KEY })
        actions = @('Admin:medrestore-assets', 'Read:medrestore-assets', 'Write:medrestore-assets', 'List:medrestore-assets')
    })
}
$secretsDir = Join-Path $PSScriptRoot '..\secrets'
New-Item -ItemType Directory -Path $secretsDir -Force | Out-Null
$config | ConvertTo-Json -Depth 6 | Set-Content -Path (Join-Path $secretsDir 'seaweedfs-s3.json') -Encoding utf8NoBOM
$awsEnvironment = @(
    "AWS_ACCESS_KEY_ID=$($settings.S3_ACCESS_KEY)",
    "AWS_SECRET_ACCESS_KEY=$($settings.S3_SECRET_KEY)",
    'AWS_DEFAULT_REGION=us-east-1',
    'AWS_EC2_METADATA_DISABLED=true'
)
$awsEnvironment | Set-Content -Path (Join-Path $secretsDir 'aws-client.env') -Encoding utf8NoBOM
Write-Output 'Ignored local SeaweedFS S3 configuration generated.'
