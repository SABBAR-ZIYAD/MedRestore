package ma.medrestore.restoration;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.rabbitmq.client.AMQP;
import com.rabbitmq.client.ConnectionFactory;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.atomic.AtomicBoolean;

@Component
@ConditionalOnProperty(name="restoration.messaging.enabled",havingValue="true",matchIfMissing=true)
public class RestorationMessaging {
    private static final Logger log=LoggerFactory.getLogger(RestorationMessaging.class);
    private final JobRepository jobs;
    private final JobStateMachine machine;
    private final ObjectMapper json;
    private final ConnectionFactory factory;

    public RestorationMessaging(JobRepository jobs,JobStateMachine machine,ObjectMapper json,
                                @Value("${RABBITMQ_HOST:rabbitmq}")String host,
                                @Value("${RABBITMQ_RESTORATION_PASSWORD}")String password){
        this.jobs=jobs;this.machine=machine;this.json=json;
        factory=new ConnectionFactory();factory.setHost(host);factory.setPort(5672);
        factory.setVirtualHost("medrestore");factory.setUsername("restoration_user");factory.setPassword(password);
        factory.setConnectionTimeout(2000);factory.setHandshakeTimeout(5000);
    }

    @Scheduled(fixedDelay=1000)
    public void publish(){
        var pending=jobs.pending();if(pending.isEmpty())return;
        try(var connection=factory.newConnection();var channel=connection.createChannel()){
            channel.confirmSelect();AtomicBoolean returned=new AtomicBoolean();
            channel.addReturnListener((code,text,exchange,route,props,body)->returned.set(true));
            for(var event:pending){
                returned.set(false);
                var properties=new AMQP.BasicProperties.Builder().deliveryMode(2)
                        .contentType("application/json").messageId(event.id().toString()).build();
                channel.basicPublish("medrestore.exchange",event.route(),true,properties,
                        event.payload().getBytes(StandardCharsets.UTF_8));
                channel.waitForConfirmsOrDie(5000);
                if(returned.get()){log.warn("Restoration event returned; outbox retained");return;}
                jobs.published(event.id());
            }
        }catch(Exception e){log.warn("Restoration outbox publish delayed; pending rows retained");}
    }

    @Scheduled(fixedDelay=1000)
    public void consume(){
        try(var connection=factory.newConnection();var channel=connection.createChannel()){
            channel.basicQos(1);
            var delivery=channel.basicGet("restoration.events",false);if(delivery==null)return;
            long tag=delivery.getEnvelope().getDeliveryTag();
            try {
                String route=delivery.getEnvelope().getRoutingKey();
                if(!Set.of("inference.started","inference.succeeded","inference.failed","asset.deleted","asset.expired").contains(route))
                    throw new IllegalArgumentException("Unknown route");
                JsonNode event=json.readTree(delivery.getBody());
                if(event.path("schemaVersion").asInt(-1)!=1)throw new IllegalArgumentException("Invalid schema version");
                UUID.fromString(event.path("eventId").asText());
                Instant.parse(event.path("occurredAt").asText());
                JsonNode payload=event.path("payload");
                if(route.startsWith("inference.")){
                    UUID job=UUID.fromString(payload.path("jobId").asText());
                    if(!job.toString().equals(event.path("correlationId").asText()))throw new IllegalArgumentException("Invalid correlation");
                    int number=payload.path("attemptNumber").asInt(-1);
                    if(number<1||number>3)throw new IllegalArgumentException("Invalid attempt");
                    switch(route){
                        case "inference.started" -> machine.started(job,number);
                        case "inference.succeeded" -> {
                            UUID result=UUID.fromString(payload.path("resultAssetId").asText());
                            long duration=payload.path("inferenceDurationMs").asLong(-1);
                            if(duration<0)throw new IllegalArgumentException("Invalid duration");
                            machine.succeeded(job,number,result,duration);
                        }
                        case "inference.failed" -> {
                            String error=payload.path("errorCode").asText();
                            if(!Set.of("ASSET_TIMEOUT","STORAGE_UNAVAILABLE","PROCESSING_TIMEOUT","INVALID_IMAGE",
                                    "UNSUPPORTED_MODEL","CHECKPOINT_NOT_FOUND","SOURCE_DELETED","INVALID_MODEL_OUTPUT").contains(error)
                                    || !payload.path("retryable").isBoolean())throw new IllegalArgumentException("Invalid failure");
                            machine.failed(job,number,error,payload.path("retryable").asBoolean());
                        }
                    }
                }else{
                    UUID asset=UUID.fromString(payload.path("assetId").asText());
                    if(!asset.toString().equals(event.path("correlationId").asText()))throw new IllegalArgumentException("Invalid correlation");
                    String reason=payload.path("reason").asText();
                    if(!Set.of("USER_REQUESTED","SOURCE_DELETED","RETENTION_EXPIRED").contains(reason))
                        throw new IllegalArgumentException("Invalid reason");
                    Instant.parse(payload.path("deletedAt").asText());
                    machine.assetGone(asset);
                }
                channel.basicAck(tag,false);
            }catch(IllegalArgumentException|com.fasterxml.jackson.core.JsonProcessingException e){
                channel.basicReject(tag,false);log.warn("Malformed Restoration event sent to DLQ");
            }catch(Exception e){channel.basicReject(tag,true);log.warn("Restoration event processing delayed");}
        }catch(Exception e){log.warn("Restoration consumer unavailable; broker retains events");}
    }
}
