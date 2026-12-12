# RabbitMQ contracts

[Aggregate AsyncAPI catalogue](medrestore-events.yaml) — eight channels, eight messages and 16 send/receive operations across the services. This is a cross-service catalogue, not an assertion that one application owns all operations. Relative schema references must remain together. Topology and delivery policy use `x-rabbitmq-topology` extensions; broker delivery-limit behavior remains EC-07/V10.

P00.08: see [edge-case register](../../decisions/EDGE-CASE-REGISTER.md). Dedicated conformance checks still pending.
