package ma.medrestore.asset.asset;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.rabbitmq.client.ConnectionFactory;
import com.rabbitmq.client.AMQP;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.util.UUID;
import java.util.concurrent.atomic.AtomicBoolean;

@Component
@ConditionalOnProperty(name = "asset.messaging.enabled", havingValue = "true", matchIfMissing = true)
public class AssetMessaging {
    private static final Logger log = LoggerFactory.getLogger(AssetMessaging.class);
    private final AssetRepository repository;
    private final ObjectMapper json;
    private final ConnectionFactory factory;

    public AssetMessaging(AssetRepository repository, ObjectMapper json,
                          @Value("${RABBITMQ_HOST:rabbitmq}") String host,
                          @Value("${RABBITMQ_ASSET_PASSWORD}") String password) {
        this.repository = repository;
        this.json = json;
        factory = new ConnectionFactory();
        factory.setHost(host);
        factory.setPort(5672);
        factory.setVirtualHost("medrestore");
        factory.setUsername("asset_user");
        factory.setPassword(password);
        factory.setConnectionTimeout(2000);
        factory.setHandshakeTimeout(5000);
    }

    @Scheduled(fixedDelay = 5000)
    public void publish() {
        var pending = repository.pendingEvents();
        if (pending.isEmpty()) return;
        try (var connection = factory.newConnection(); var channel = connection.createChannel()) {
            channel.confirmSelect();
            AtomicBoolean returned = new AtomicBoolean();
            channel.addReturnListener((replyCode, replyText, exchange, routingKey, properties, body) -> returned.set(true));
            for (var event : pending) {
                returned.set(false);
                var properties = new AMQP.BasicProperties.Builder().deliveryMode(2)
                        .contentType("application/json").messageId(event.id().toString()).build();
                channel.basicPublish("medrestore.exchange", event.routingKey(), true, properties,
                        event.payload().getBytes(StandardCharsets.UTF_8));
                channel.waitForConfirmsOrDie(5000);
                if (returned.get()) {
                    log.warn("Asset event was returned by broker; retaining outbox row");
                    return;
                }
                repository.published(event.id());
            }
        } catch (Exception e) {
            log.warn("Asset outbox publish delayed; pending events remain durable");
        }
    }

    @Scheduled(fixedDelay = 5000)
    public void consumeTerminal() {
        try (var connection = factory.newConnection(); var channel = connection.createChannel()) {
            var delivery = channel.basicGet("asset.events", false);
            if (delivery == null) return;
            long tag = delivery.getEnvelope().getDeliveryTag();
            try {
                String route = delivery.getEnvelope().getRoutingKey();
                if (!"restoration.completed".equals(route) && !"restoration.failed".equals(route))
                    throw new IllegalArgumentException("Unexpected route");
                JsonNode envelope = json.readTree(delivery.getBody());
                if (envelope.path("schemaVersion").asInt(-1) != 1) throw new IllegalArgumentException("Invalid schema version");
                UUID.fromString(envelope.path("eventId").asText());
                Instant.parse(envelope.path("occurredAt").asText());
                JsonNode payload = envelope.path("payload");
                UUID job = UUID.fromString(payload.path("jobId").asText());
                if (!job.toString().equals(envelope.path("correlationId").asText()))
                    throw new IllegalArgumentException("Invalid correlation ID");
                UUID source = UUID.fromString(payload.path("sourceAssetId").asText());
                Instant terminalAt = Instant.parse(payload.path("terminalAt").asText());
                if ("restoration.completed".equals(route)) UUID.fromString(payload.path("resultAssetId").asText());
                else if (!java.util.Set.of("ASSET_TIMEOUT","STORAGE_UNAVAILABLE","PROCESSING_TIMEOUT","INVALID_IMAGE",
                        "UNSUPPORTED_MODEL","CHECKPOINT_NOT_FOUND","SOURCE_DELETED","INVALID_MODEL_OUTPUT")
                        .contains(payload.path("errorCode").asText())) throw new IllegalArgumentException("Invalid error code");
                repository.terminal(source, job, terminalAt);
                channel.basicAck(tag, false);
            } catch (IllegalArgumentException | com.fasterxml.jackson.core.JsonProcessingException e) {
                channel.basicReject(tag, false);
                log.warn("Malformed Asset terminal event sent to DLQ");
            } catch (Exception e) {
                channel.basicReject(tag, true);
                log.warn("Asset terminal event processing delayed");
            }
        } catch (Exception e) {
            log.warn("Asset terminal consumer unavailable; broker retains events");
        }
    }
}
