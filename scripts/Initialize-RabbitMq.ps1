param([string]$Project = 'medrestore-lab')

$ErrorActionPreference = 'Stop'
$envFile = Join-Path $PSScriptRoot '..\.env'
if (-not (Test-Path $envFile)) { throw 'Local .env is missing.' }
$settings = @{}
Get-Content $envFile | ForEach-Object {
    if ($_ -match '^([A-Z][A-Z0-9_]*)=(.*)$') { $settings[$Matches[1]] = $Matches[2] }
}

function Invoke-BrokerCommand([string[]]$Arguments) {
    $result = & docker compose -p $Project exec -T rabbitmq rabbitmqctl @Arguments 2>&1
    if ($LASTEXITCODE -ne 0) { throw "rabbitmqctl $($Arguments[0]) failed (exit $LASTEXITCODE)." }
}

$users = @(
    @{ Name = 'medrestore_admin'; Key = 'RABBITMQ_ADMIN_PASSWORD'; Configure = '.*'; Write = '.*'; Read = '.*' },
    @{ Name = 'asset_user'; Key = 'RABBITMQ_ASSET_PASSWORD'; Configure = '^$'; Write = '^medrestore\.exchange$'; Read = '^asset\.events$'; Routes = '^(asset\.deleted|asset\.expired)$' },
    @{ Name = 'restoration_user'; Key = 'RABBITMQ_RESTORATION_PASSWORD'; Configure = '^$'; Write = '^medrestore\.exchange$'; Read = '^restoration\.events$'; Routes = '^(restoration\.requested|restoration\.completed|restoration\.failed)$' },
    @{ Name = 'inference_user'; Key = 'RABBITMQ_INFERENCE_PASSWORD'; Configure = '^$'; Write = '^medrestore\.exchange$'; Read = '^inference\.jobs$'; Routes = '^(inference\.started|inference\.succeeded|inference\.failed)$' }
)

$existing = & docker compose -p $Project exec -T rabbitmq rabbitmqctl list_users --silent
if ($LASTEXITCODE -ne 0) { throw 'Could not list RabbitMQ users.' }
foreach ($user in $users) {
    $password = $settings[$user.Key]
    if ([string]::IsNullOrWhiteSpace($password)) { throw "Missing $($user.Key) in local .env." }
    if ($existing -match "(?m)^$([regex]::Escape($user.Name))\s") {
        Invoke-BrokerCommand @('change_password', $user.Name, $password)
    } else {
        Invoke-BrokerCommand @('add_user', $user.Name, $password)
    }
    Invoke-BrokerCommand @('set_permissions', '-p', 'medrestore', $user.Name, $user.Configure, $user.Write, $user.Read)
    if ($user.Routes) {
        Invoke-BrokerCommand @('set_topic_permissions', '-p', 'medrestore', $user.Name, 'medrestore.exchange', $user.Routes, $user.Routes)
    }
}
Invoke-BrokerCommand @('set_user_tags', 'medrestore_admin', 'administrator')
Write-Output 'RabbitMQ lab users and permissions initialized.'
