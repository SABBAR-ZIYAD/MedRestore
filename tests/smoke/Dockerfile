FROM python:3.12.12-slim-bookworm@sha256:593bd06efe90efa80dc4eee3948be7c0fde4134606dd40d8dd8dbcade98e669c
RUN pip install --no-cache-dir pika==1.5.1
COPY rabbitmq_amqp.py /smoke/rabbitmq_amqp.py
CMD ["python", "/smoke/rabbitmq_amqp.py"]
