package ma.medrestore.restoration;

import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Repository;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Timestamp;
import java.time.Instant;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

@Repository
public class JobRepository {
    public record Model(UUID id, String name, String version) {}
    public record PendingEvent(UUID id, String route, String payload) {}
    public record Attempt(UUID jobId, int number, String status, Instant eligibleAt, Instant startedAt) {}

    private final JdbcTemplate jdbc;
    private final ObjectMapper json;
    public JobRepository(JdbcTemplate jdbc, ObjectMapper json) { this.jdbc=jdbc; this.json=json; }

    public Model model(String name) {
        var matches = jdbc.query("SELECT id,model_name,version FROM model_versions WHERE model_name=? AND available=true",
                (r,n)->new Model(r.getObject(1,UUID.class),r.getString(2),r.getString(3)),name);
        if (matches.size() != 1) throw new ResponseStatusException(HttpStatus.CONFLICT,"Select an exact available model version");
        return matches.get(0);
    }
    public Model modelById(UUID id) {
        return jdbc.query("SELECT id,model_name,version FROM model_versions WHERE id=? AND available=true",
                (r,n)->new Model(r.getObject(1,UUID.class),r.getString(2),r.getString(3)),id)
                .stream().findFirst().orElseThrow(()->new ResponseStatusException(HttpStatus.CONFLICT,"Verified model version unavailable"));
    }
    public Model defaultModel() {
        return jdbc.query("SELECT id,model_name,version FROM model_versions WHERE model_name='DNCNN' AND available=true AND default_model=true",
                (r,n)->new Model(r.getObject(1,UUID.class),r.getString(2),r.getString(3)))
                .stream().findFirst().orElseThrow(()->new ResponseStatusException(HttpStatus.CONFLICT,"Verified default model unavailable"));
    }

    public List<Map<String,Object>> models() {
        return jdbc.query("SELECT id,model_name,version,default_model FROM model_versions WHERE available=true ORDER BY model_name,version",
                (r,n)->Map.<String,Object>of("id",r.getObject(1,UUID.class),"name",r.getString(2),
                        "version",r.getString(3),"defaultModel",r.getBoolean(4)));
    }

    @Transactional
    public void create(UUID id, UUID owner, UUID source, String storageMode, String mode, Model model, UUID retryOf) {
        Instant now=Instant.now();
        jdbc.update("INSERT INTO restoration_jobs(id,user_id,source_asset_id,model_version_id,source_storage_mode,mode,status,attempt_count,created_at,retry_of_job_id) VALUES(?,?,?,?,?,?,'PENDING',1,?,?)",
                id,owner,source,model.id(),storageMode,mode,Timestamp.from(now),retryOf);
        jdbc.update("INSERT INTO processing_attempts(id,job_id,attempt_number,status,eligible_at) VALUES(?,?,1,'PENDING',?)",
                UUID.randomUUID(),id,Timestamp.from(now));
        command(id,source,model,1,now);
    }

    private void command(UUID job,UUID source,Model model,int number,Instant eligible) {
        event("restoration.requested",job,eligible,Map.of("jobId",job,"sourceAssetId",source,
                "model",model.name(),"modelVersion",model.version(),"attemptNumber",number));
    }
    public void retryCommand(UUID job,UUID source,Model model,int number,Instant eligible) {
        command(job,source,model,number,eligible);
    }
    public void terminalEvent(String route,UUID job,Map<String,Object> payload) {
        event(route,job,Instant.now(),payload);
    }

    private void event(String route,UUID correlation,Instant available,Map<String,Object> payload) {
        UUID id=UUID.randomUUID(); Instant now=Instant.now();
        if(available.isBefore(now))available=now;
        try {
            String body=json.writeValueAsString(Map.of("eventId",id,"schemaVersion",1,"occurredAt",now.toString(),
                    "correlationId",correlation,"payload",payload));
            jdbc.update("INSERT INTO outbox_messages(event_id,routing_key,payload,created_at,available_at) VALUES(?,?,?::jsonb,?,?)",
                    id,route,body,Timestamp.from(now),Timestamp.from(available));
        } catch(com.fasterxml.jackson.core.JsonProcessingException e) {throw new IllegalStateException("Cannot serialize event",e);}
    }

    public Map<String,Object> get(UUID id,UUID owner) {
        return jdbc.query("SELECT j.*,m.model_name,m.version FROM restoration_jobs j JOIN model_versions m ON m.id=j.model_version_id WHERE j.id=? AND j.user_id=?",
                (r,n)->job(r),id,owner).stream().findFirst().orElseThrow(JobRepository::missing);
    }

    public Map<String,Object> page(UUID owner,int page,int size) {
        String where=" FROM restoration_jobs j JOIN model_versions m ON m.id=j.model_version_id WHERE j.user_id=? AND j.source_storage_mode='PERSISTENT'";
        Long count=jdbc.queryForObject("SELECT count(*)"+where,Long.class,owner);
        List<Map<String,Object>> items=jdbc.query("SELECT j.*,m.model_name,m.version"+where+" ORDER BY j.created_at DESC,j.id DESC LIMIT ? OFFSET ?",
                (r,n)->job(r),owner,size,(long)page*size);
        long total=count==null?0:count;
        return Map.of("items",items,"page",page,"size",size,"totalElements",total,"totalPages",(total+size-1)/size);
    }

    private Map<String,Object> job(ResultSet r) throws SQLException {
        Map<String,Object> value=new LinkedHashMap<>();
        value.put("jobId",r.getObject("id",UUID.class));
        value.put("sourceAssetId",r.getObject("source_asset_id",UUID.class));
        value.put("resultAssetId",r.getObject("result_asset_id",UUID.class));
        value.put("sourceStorageMode",r.getString("source_storage_mode"));
        value.put("mode",r.getString("mode"));
        value.put("model",Map.of("name",r.getString("model_name"),"version",r.getString("version")));
        value.put("status",r.getString("status"));
        value.put("attemptCount",r.getInt("attempt_count"));
        value.put("sourceAvailable",r.getBoolean("source_available"));
        value.put("resultAvailable",r.getBoolean("result_available"));
        value.put("inferenceDurationMs",r.getObject("inference_duration_ms"));
        value.put("failureReason",r.getString("failure_reason"));
        value.put("retryEligible",retryEligible(r));
        value.put("retryOfJobId",r.getObject("retry_of_job_id",UUID.class));
        value.put("createdAt",r.getTimestamp("created_at").toInstant());
        value.put("completedAt",r.getTimestamp("completed_at")==null?null:r.getTimestamp("completed_at").toInstant());
        return value;
    }

    private boolean retryEligible(ResultSet r)throws SQLException {
        String reason=r.getString("failure_reason");
        return "FAILED".equals(r.getString("status")) && r.getBoolean("source_available")
                && ("ASSET_TIMEOUT".equals(reason)||"STORAGE_UNAVAILABLE".equals(reason)||"PROCESSING_TIMEOUT".equals(reason));
    }

    public Map<String,Object> official(UUID job,UUID owner,UUID result) {
        return jdbc.query("SELECT completed_at,source_storage_mode FROM restoration_jobs WHERE id=? AND user_id=? AND result_asset_id=? AND status='COMPLETED' AND result_available=true",
                (r,n)->Map.<String,Object>of("jobId",job,"resultAssetId",result,"completedAt",r.getTimestamp(1).toInstant(),
                        "sourceStorageMode",r.getString(2)),job,owner,result).stream().findFirst().orElseThrow(JobRepository::missing);
    }

    public record RetrySource(UUID source,UUID owner,String mode,String storageMode,Model model) {}
    public RetrySource retrySource(UUID id,UUID owner) {
        return jdbc.query("SELECT j.source_asset_id,j.user_id,j.mode,j.source_storage_mode,m.id,m.model_name,m.version,j.status,j.failure_reason,j.source_available,m.available FROM restoration_jobs j JOIN model_versions m ON m.id=j.model_version_id WHERE j.id=? AND j.user_id=?",
                (r,n)->{
                    if(!"FAILED".equals(r.getString(8))||!r.getBoolean(10)||!r.getBoolean(11)
                            || !List.of("ASSET_TIMEOUT","STORAGE_UNAVAILABLE","PROCESSING_TIMEOUT").contains(r.getString(9)))
                        throw new ResponseStatusException(HttpStatus.CONFLICT,"Retry unavailable");
                    return new RetrySource(r.getObject(1,UUID.class),r.getObject(2,UUID.class),r.getString(3),r.getString(4),
                            new Model(r.getObject(5,UUID.class),r.getString(6),r.getString(7)));
                },id,owner).stream().findFirst().orElseThrow(JobRepository::missing);
    }

    public List<PendingEvent> pending() {
        return jdbc.query("SELECT event_id,routing_key,payload::text FROM outbox_messages WHERE published_at IS NULL AND available_at<=CURRENT_TIMESTAMP ORDER BY available_at,event_id LIMIT 20",
                (r,n)->new PendingEvent(r.getObject(1,UUID.class),r.getString(2),r.getString(3)));
    }
    public void published(UUID id) { jdbc.update("UPDATE outbox_messages SET published_at=CURRENT_TIMESTAMP WHERE event_id=? AND published_at IS NULL",id); }

    public static ResponseStatusException missing() { return new ResponseStatusException(HttpStatus.NOT_FOUND,"Job unavailable"); }
}
