param([string]$Project = 'medrestore-lab')

$ErrorActionPreference = 'Stop'
$awsEnvironment = Join-Path $PSScriptRoot '..\secrets\aws-client.env'
if (-not (Test-Path $awsEnvironment)) { throw 'Generate the ignored S3 configuration first.' }
$image = 'amazon/aws-cli:2.32.16@sha256:797b2ff89d4cda0454ff84a9b75acd24b4068f6d7a25ff73754c2fa36132ae4f'
$network = "${Project}_storage"
$common = @('run', '--rm', '--network', $network, '--env-file', $awsEnvironment, $image, '--endpoint-url', 'http://seaweedfs:8333', 's3api')
$result = & docker @common head-bucket --bucket medrestore-assets 2>&1
if ($LASTEXITCODE -eq 0) { Write-Output 'Private S3 bucket already exists.'; exit 0 }
$result = & docker @common create-bucket --bucket medrestore-assets 2>&1
if ($LASTEXITCODE -ne 0) { throw "Private S3 bucket initialization failed (exit $LASTEXITCODE)." }
Write-Output 'Private S3 bucket created.'
