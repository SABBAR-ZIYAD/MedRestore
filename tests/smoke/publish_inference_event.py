"""Publish synthetic worker contract events in the disposable MVP lab only."""

import json
import os
import sys
import uuid
from datetime import datetime, timezone

import pika

kind, job_id, attempt = sys.argv[1:4]
payload = {"jobId": job_id, "attemptNumber": int(attempt)}
if kind == "succeeded":
    payload.update(resultAssetId=sys.argv[4], inferenceDurationMs=50)
elif kind == "failed":
    payload.update(errorCode=sys.argv[4], retryable=sys.argv[4] in
                   ("ASSET_TIMEOUT", "STORAGE_UNAVAILABLE", "PROCESSING_TIMEOUT"))
elif kind != "started":
    raise ValueError("Unknown synthetic event type")

now = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
envelope = {
    "eventId": str(uuid.uuid4()),
    "schemaVersion": 1,
    "occurredAt": now,
    "correlationId": job_id,
    "payload": payload,
}
credentials = pika.PlainCredentials(
    "inference_user", os.environ["RABBITMQ_INFERENCE_PASSWORD"]
)
parameters = pika.ConnectionParameters(
    host="rabbitmq", virtual_host="medrestore", credentials=credentials
)
with pika.BlockingConnection(parameters) as connection:
    channel = connection.channel()
    channel.confirm_delivery()
    channel.basic_publish(
        exchange="medrestore.exchange",
        routing_key="inference." + kind,
        body=json.dumps(envelope).encode(),
        mandatory=True,
        properties=pika.BasicProperties(delivery_mode=2, content_type="application/json"),
    )
print("synthetic inference event confirmed")
