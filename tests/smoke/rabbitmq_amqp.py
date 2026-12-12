"""Disposable-lab AMQP 0-9-1 checks for the P02.04 broker contract."""

import os
import pika
from pika.exceptions import ChannelClosedByBroker, UnroutableError

HOST = "rabbitmq"
VHOST = "medrestore"
EXCHANGE = "medrestore.exchange"


def connect(user: str, password_key: str):
    return pika.BlockingConnection(
        pika.ConnectionParameters(
            host=HOST,
            virtual_host=VHOST,
            credentials=pika.PlainCredentials(user, os.environ[password_key]),
            connection_attempts=3,
            retry_delay=1,
        )
    )


def publish(channel, key: str, body: bytes):
    return channel.basic_publish(
        exchange=EXCHANGE,
        routing_key=key,
        body=body,
        mandatory=True,
        properties=pika.BasicProperties(delivery_mode=2, content_type="text/plain"),
    )


with connect("restoration_user", "RABBITMQ_RESTORATION_PASSWORD") as restoration:
    publisher = restoration.channel()
    publisher.confirm_delivery()
    assert publish(publisher, "restoration.requested", b"amqp-ack") is None
    print("scoped persistent publish confirmed")

with connect("inference_user", "RABBITMQ_INFERENCE_PASSWORD") as inference:
    consumer = inference.channel()
    consumer.basic_qos(prefetch_count=1)
    method, properties, body = consumer.basic_get("inference.jobs", auto_ack=False)
    assert method and body == b"amqp-ack" and properties.delivery_mode == 2
    consumer.basic_ack(method.delivery_tag)
    print("manual ACK and persistent delivery passed")

with connect("medrestore_admin", "RABBITMQ_ADMIN_PASSWORD") as admin:
    channel = admin.channel()
    channel.confirm_delivery()
    try:
        publish(channel, "never.routed", b"must-return")
    except UnroutableError:
        print("mandatory unroutable publish returned")
    else:
        raise AssertionError("Unroutable mandatory publish was not returned")

    assert publish(channel, "restoration.requested", b"amqp-poison") is None
    for delivery in range(1, 4):
        method, _, body = channel.basic_get("inference.jobs", auto_ack=False)
        assert method and body == b"amqp-poison", delivery
        channel.basic_reject(method.delivery_tag, requeue=True)
    method, _, _ = channel.basic_get("inference.jobs", auto_ack=False)
    assert method is None, "Poison message remained after three rejects"
    method, properties, body = channel.basic_get("medrestore.dlq", auto_ack=False)
    assert method and body == b"amqp-poison"
    assert properties.headers["x-first-death-reason"] == "delivery_limit"
    channel.basic_ack(method.delivery_tag)
    print("three AMQP rejects reached DLQ")

with connect("asset_user", "RABBITMQ_ASSET_PASSWORD") as asset:
    channel = asset.channel()
    try:
        channel.basic_get("inference.jobs", auto_ack=False)
    except ChannelClosedByBroker as error:
        assert error.reply_code == 403, error
        print("cross-queue read denied")
    else:
        raise AssertionError("Asset user read Inference queue")

with connect("inference_user", "RABBITMQ_INFERENCE_PASSWORD") as inference:
    channel = inference.channel()
    channel.confirm_delivery()
    try:
        publish(channel, "restoration.requested", b"forbidden-route")
    except ChannelClosedByBroker as error:
        assert error.reply_code == 403, error
        print("wrong-scope routing key denied")
    else:
        raise AssertionError("Inference user published Restoration command")

print("AMQP broker smoke passed")
