import json
import logging
import os
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from uuid import UUID, uuid5

import pika

from inference_service.app.worker_models import ModelManifest
from inference_service.app.worker_processor import AssetClient, JobFailure, process_image

logger = logging.getLogger(__name__)


def validate_command(body):
    try:
        event = json.loads(body)
        if set(event) != {'eventId', 'schemaVersion', 'occurredAt', 'correlationId', 'payload'} or type(event['schemaVersion']) is not int or event['schemaVersion'] != 1:
            raise ValueError()
        UUID(event['eventId'])
        UUID(event['correlationId'])
        if not isinstance(event['occurredAt'], str) or not event['occurredAt'].endswith('Z'):
            raise ValueError()
        datetime.fromisoformat(event['occurredAt'].replace('Z', '+00:00'))
        job = event['payload']
        if set(job) != {'jobId', 'sourceAssetId', 'model', 'modelVersion', 'attemptNumber'}:
            raise ValueError()
        UUID(job['jobId'])
        UUID(job['sourceAssetId'])
        if job['model'] not in ('DNCNN', 'LIGHT_UNET') or not isinstance(job['modelVersion'], str) or not job['modelVersion'].strip() or len(job['modelVersion']) > 128 or type(job['attemptNumber']) is not int or not 1 <= job['attemptNumber'] <= 3:
            raise ValueError()
        return event
    except (ValueError, TypeError, KeyError, AttributeError, json.JSONDecodeError):
        raise ValueError('Invalid restoration command')


def event_for(command, payload, routing_key):
    return {'eventId': str(uuid5(UUID(command['eventId']), routing_key)), 'schemaVersion': 1, 'occurredAt': datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'), 'correlationId': command['correlationId'], 'payload': payload}


class Worker:
    def __init__(self, manifest, asset, parameters, exchange='medrestore.exchange', queue='inference.jobs'):
        self.manifest = manifest
        self.asset = asset
        self.parameters = parameters
        self.exchange = exchange
        self.queue = queue
        self.connection = None
        self.channel = None
        self.ready = False
        self.cancelled = threading.Event()
        self.active = None

    def publish(self, key, command, payload, traceparent=None):
        headers = {'traceparent': traceparent} if isinstance(traceparent, str) else {}
        self.channel.basic_publish(exchange=self.exchange, routing_key=key, body=json.dumps(event_for(command, payload, key)), properties=pika.BasicProperties(content_type='application/json', delivery_mode=2, headers=headers), mandatory=True)

    def on_delivery(self, channel, method, properties, body):
        try:
            command = validate_command(body)
        except ValueError:
            channel.basic_reject(delivery_tag=method.delivery_tag, requeue=False)
            return
        job = command['payload']
        base = {'jobId': job['jobId'], 'attemptNumber': job['attemptNumber']}
        traceparent = (properties.headers or {}).get('traceparent')
        started = time.monotonic()
        try:
            self.publish('inference.started', command, base, traceparent)
        except Exception:
            channel.basic_reject(delivery_tag=method.delivery_tag, requeue=True)
            return
        self.cancelled = threading.Event()
        self.active = threading.Thread(target=self.execute, args=(self.connection, channel, method.delivery_tag, command, traceparent, started, self.cancelled), daemon=True)
        self.active.start()

    def execute(self, connection, channel, delivery_tag, command, traceparent, started, cancelled):
        job = command['payload']
        base = {'jobId': job['jobId'], 'attemptNumber': job['attemptNumber']}
        deadline = started + 60
        try:
            checkpoint = self.manifest.checkpoint(job['model'], job['modelVersion'])
            if checkpoint is None:
                raise JobFailure('CHECKPOINT_NOT_FOUND', False)
            image_size = self.manifest.image_size(job['model'], job['modelVersion'])
            data = self.asset.get_source(job, deadline)
            if cancelled.is_set():
                return
            image = process_image(self.manifest.catalog.root, self.manifest.catalog.device, checkpoint, image_size, data, deadline, cancelled)
            if cancelled.is_set():
                return
            result_id = self.asset.register_result(job, image, deadline)
            if time.monotonic() >= deadline:
                raise JobFailure('PROCESSING_TIMEOUT', True)
            routing = 'inference.succeeded'
            payload = {**base, 'resultAssetId': result_id, 'inferenceDurationMs': int((time.monotonic() - started) * 1000)}
        except JobFailure as exc:
            routing = 'inference.failed'
            payload = {**base, 'errorCode': exc.code, 'retryable': exc.retryable}
        except Exception:
            logger.exception('Unexpected worker failure')
            routing = 'inference.failed'
            payload = {**base, 'errorCode': 'STORAGE_UNAVAILABLE', 'retryable': True}
        if cancelled.is_set():
            return
        def complete():
            nonlocal routing, payload
            if cancelled.is_set() or channel is not self.channel or not channel.is_open:
                return
            if routing == 'inference.succeeded' and time.monotonic() >= deadline:
                routing = 'inference.failed'
                payload = {**base, 'errorCode': 'PROCESSING_TIMEOUT', 'retryable': True}
            try:
                self.publish(routing, command, payload, traceparent)
                channel.basic_ack(delivery_tag=delivery_tag)
            except Exception:
                if channel.is_open:
                    channel.basic_reject(delivery_tag=delivery_tag, requeue=True)
        try:
            connection.add_callback_threadsafe(complete)
        except pika.exceptions.ConnectionWrongStateError:
            pass

    def run(self):
        while True:
            try:
                self.connection = pika.BlockingConnection(self.parameters)
                self.channel = self.connection.channel()
                self.channel.confirm_delivery()
                self.channel.basic_qos(prefetch_count=1)
                self.channel.basic_consume(queue=self.queue, on_message_callback=self.on_delivery, auto_ack=False)
                self.ready = True
                self.channel.start_consuming()
            except (pika.exceptions.AMQPError, OSError):
                logger.warning('Broker disconnected; reconnecting')
            finally:
                self.ready = False
                self.cancelled.set()
                if self.active and self.active.is_alive():
                    self.active.join(timeout=35)
                if self.connection and self.connection.is_open:
                    self.connection.close()
                self.channel = None
            time.sleep(2)


def serve_health(worker, port):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path != '/health':
                self.send_error(404)
                return
            ready = worker.ready
            body = json.dumps({'status': 'UP' if ready else 'DOWN', 'workerReady': ready}).encode()
            self.send_response(200 if ready else 503)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        def log_message(self, format, *args):
            pass
    ThreadingHTTPServer(('0.0.0.0', port), Handler).serve_forever()


def main():
    logging.basicConfig(level=logging.INFO)
    root = os.environ['MEDRESTORE_MODEL_ROOT']
    manifest_path = os.environ['MEDRESTORE_MODEL_MANIFEST']
    asset = AssetClient(os.environ['ASSET_SERVICE_URL'], os.environ['INFERENCE_SERVICE_TOKEN'])
    credentials = pika.PlainCredentials(os.environ['RABBITMQ_INFERENCE_USER'], os.environ['RABBITMQ_INFERENCE_PASSWORD'])
    parameters = pika.ConnectionParameters(host=os.getenv('RABBITMQ_HOST', 'rabbitmq'), port=int(os.getenv('RABBITMQ_PORT', '5672')), virtual_host=os.getenv('RABBITMQ_VHOST', 'medrestore'), credentials=credentials, heartbeat=30, blocked_connection_timeout=10, socket_timeout=5)
    worker = Worker(None, asset, parameters)
    threading.Thread(target=serve_health, args=(worker, int(os.getenv('WORKER_HEALTH_PORT', '8000'))), daemon=True).start()
    while worker.manifest is None:
        try:
            worker.manifest = ModelManifest(root, manifest_path, os.getenv('MEDRESTORE_DEVICE', 'cpu'))
        except Exception:
            logger.warning('Model manifest or checkpoints unavailable; retrying')
            time.sleep(5)
    worker.run()


if __name__ == '__main__':
    main()
