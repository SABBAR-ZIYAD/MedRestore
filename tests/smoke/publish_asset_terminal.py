"""Publish one synthetic terminal event to the disposable Asset lab queue."""

import json
import os
import sys
import uuid
from datetime import datetime, timezone

import pika

source_id, job_id = sys.argv[1:3]
now = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
message = {
    "eventId": str(uuid.uuid4()),
    "schemaVersion": 1,
    "occurredAt": now,
    "correlationId": job_id,
    "payload": {
        "jobId": job_id,
        "sourceAssetId": source_id,
        "errorCode": "PROCESSING_TIMEOUT",
        "terminalAt": now,
    },
}
credentials = pika.PlainCredentials(
    "restoration_user", os.environ["RABBITMQ_RESTORATION_PASSWORD"]
)
parameters = pika.ConnectionParameters(
    host="rabbitmq", virtual_host="medrestore", credentials=credentials
)
with pika.BlockingConnection(parameters) as connection:
    channel = connection.channel()
    channel.confirm_delivery()
    channel.basic_publish(
        exchange="medrestore.exchange",
        routing_key="restoration.failed",
        body=json.dumps(message).encode(),
        mandatory=True,
        properties=pika.BasicProperties(delivery_mode=2, content_type="application/json"),
    )
print("synthetic terminal event confirmed")
