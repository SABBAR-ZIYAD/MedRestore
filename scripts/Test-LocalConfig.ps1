param(
    [string] $EnvFile = '.env'
)

$ErrorActionPreference = 'Stop'
$required = @(
    'POSTGRES_ADMIN_PASSWORD', 'IDENTITY_DB_PASSWORD', 'ASSET_DB_PASSWORD',
    'RESTORATION_DB_PASSWORD', 'RABBITMQ_ADMIN_PASSWORD', 'RABBITMQ_ASSET_PASSWORD',
    'RABBITMQ_RESTORATION_PASSWORD', 'RABBITMQ_INFERENCE_PASSWORD',
    'S3_ACCESS_KEY', 'S3_SECRET_KEY', 'GATEWAY_SERVICE_TOKEN',
    'RESTORATION_SERVICE_TOKEN', 'ASSET_SERVICE_TOKEN', 'INFERENCE_SERVICE_TOKEN',
    'CSRF_SIGNING_SECRET', 'ADMIN_EMAIL', 'ADMIN_PASSWORD', 'ADMIN_FULL_NAME',
    'TRUSTED_ORIGIN', 'JWT_PRIVATE_KEY_PATH', 'JWT_PUBLIC_KEY_PATH',
    'TLS_CERT_PATH', 'TLS_KEY_PATH'
)
$paths = @('JWT_PRIVATE_KEY_PATH', 'JWT_PUBLIC_KEY_PATH', 'TLS_CERT_PATH', 'TLS_KEY_PATH')

if (-not (Test-Path -LiteralPath $EnvFile -PathType Leaf)) {
    Write-Error "Local configuration file is missing: $EnvFile"
    exit 1
}

$resolved = (Resolve-Path -LiteralPath $EnvFile).Path
$baseDirectory = Split-Path -Parent $resolved
$entries = @{}
$problems = [System.Collections.Generic.List[string]]::new()
foreach ($line in [System.IO.File]::ReadAllLines($resolved)) {
    if ($line -match '^\s*(?:#|$)') { continue }
    if ($line -notmatch '^\s*([A-Z][A-Z0-9_]*)\s*=(.*)$') {
        $problems.Add('Malformed entry in local configuration file')
        continue
    }
    $name = $Matches[1]
    $value = $Matches[2].Trim().Trim('"', "'")
    if ($entries.ContainsKey($name)) { $problems.Add("Duplicate variable: $name") }
    $entries[$name] = $value
}

foreach ($name in $required) {
    if (-not $entries.ContainsKey($name) -or [string]::IsNullOrWhiteSpace($entries[$name])) {
        $problems.Add("Missing or empty variable: $name")
    }
}
foreach ($name in $paths) {
    if (-not $entries.ContainsKey($name) -or [string]::IsNullOrWhiteSpace($entries[$name])) { continue }
    $candidate = $entries[$name]
    if (-not [System.IO.Path]::IsPathRooted($candidate)) {
        $candidate = Join-Path $baseDirectory $candidate
    }
    if (-not (Test-Path -LiteralPath $candidate -PathType Leaf)) {
        $problems.Add("Referenced file is missing: $name")
    }
}

if ($problems.Count -gt 0) {
    $problems | ForEach-Object { Write-Error $_ -ErrorAction Continue }
    exit 1
}

Write-Output 'Local configuration preflight passed (presence and file paths only).'
exit 0
