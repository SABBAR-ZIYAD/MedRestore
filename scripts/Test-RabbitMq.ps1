param([string]$Project = 'medrestore-rabbit-check')

$ErrorActionPreference = 'Stop'
function Invoke-Admin([string]$Command) {
    $setup = 'export RABBITMQADMIN_USERNAME=medrestore_admin RABBITMQADMIN_PASSWORD="$RABBITMQ_DEFAULT_PASS"; '
    $result = & docker compose -p $Project exec -T rabbitmq sh -lc ($setup + $Command) 2>&1
    if ($LASTEXITCODE -ne 0) { throw "RabbitMQ smoke command failed (exit $LASTEXITCODE)." }
    return ($result -join "`n")
}

$routes = @(
    @{ Key = 'restoration.requested'; Queue = 'inference.jobs' },
    @{ Key = 'inference.started'; Queue = 'restoration.events' },
    @{ Key = 'inference.succeeded'; Queue = 'restoration.events' },
    @{ Key = 'inference.failed'; Queue = 'restoration.events' },
    @{ Key = 'asset.deleted'; Queue = 'restoration.events' },
    @{ Key = 'asset.expired'; Queue = 'restoration.events' },
    @{ Key = 'restoration.completed'; Queue = 'asset.events' },
    @{ Key = 'restoration.failed'; Queue = 'asset.events' }
)
foreach ($route in $routes) {
    $sent = Invoke-Admin "rabbitmqadmin -V medrestore publish message -e medrestore.exchange -k $($route.Key) -m $($route.Key) -p '{`"delivery_mode`":2}'"
    if ($sent -notmatch 'published and routed successfully') { throw "Route failed: $($route.Key)" }
    $received = Invoke-Admin "rabbitmqadmin -V medrestore get messages -q $($route.Queue) -a ack_requeue_false"
    if ($received -notmatch [regex]::Escape($route.Key)) { throw "Queue did not receive $($route.Key)" }
}
Write-Output 'All eight persistent-message routes passed.'

$unroutable = Invoke-Admin 'rabbitmqadmin -V medrestore publish message -e medrestore.exchange -k never.routed -m smoke'
if ($unroutable -notmatch 'NOT routed') { throw 'Unroutable message was not reported.' }
Write-Output 'Unroutable publish was reported.'

$sent = Invoke-Admin 'rabbitmqadmin -V medrestore publish message -e medrestore.exchange -k restoration.requested -m poison'
if ($sent -notmatch 'published and routed successfully') { throw 'Poison test publish failed.' }
1..3 | ForEach-Object {
    $received = Invoke-Admin 'rabbitmqadmin -V medrestore get messages -q inference.jobs -a reject_requeue_true'
    if ($received -notmatch 'poison') { throw "Failed delivery $_ did not receive the test message." }
}
$empty = Invoke-Admin 'rabbitmqadmin -V medrestore get messages -q inference.jobs -a ack_requeue_false'
if ($empty -match 'poison') { throw 'Poison message remained in business queue after three rejects.' }
$dead = Invoke-Admin 'rabbitmqadmin -V medrestore get messages -q medrestore.dlq -a ack_requeue_false'
if ($dead -notmatch 'poison' -or $dead -notmatch 'delivery_limit') { throw 'Poison message did not reach DLQ with delivery_limit reason.' }
Write-Output 'Three failed deliveries sent the message to DLQ.'
