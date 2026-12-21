package ma.medrestore.asset.asset;

import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Repository;
import java.time.Instant; import java.util.Map; import java.util.UUID;

@Repository
public class AssetRepository {
    public record ReservationResult(Map<String,Object> body, boolean created) {}
    private final JdbcTemplate jdbc; private final ObjectMapper json;
    public AssetRepository(JdbcTemplate jdbc,ObjectMapper json){this.jdbc=jdbc;this.json=json;}
    public Map<String,Object> create(UUID owner,String mode,String type,long size,int width,int height,String key,Instant expiry){
        UUID id=UUID.randomUUID(); jdbc.update("INSERT INTO assets(id,owner_id,storage_mode,content_type,byte_size,width,height,storage_key,expires_at) VALUES(?,?,?,?,?,?,?,?,?)",id,owner,mode,type,size,width,height,key,expiry==null?null:java.sql.Timestamp.from(expiry)); return find(id,owner);
    }
    public Map<String,Object> find(UUID id,UUID owner){return jdbc.query("SELECT id,asset_type,storage_mode,content_type,byte_size,width,height,status,created_at,expires_at,source_asset_id,job_id FROM assets WHERE id=? AND owner_id=? AND status='AVAILABLE' AND (expires_at IS NULL OR expires_at>CURRENT_TIMESTAMP)",(r,n)->asset(r),id,owner).stream().findFirst().orElseThrow(AssetRepository::unavailable);}
    public Map<String,Object> list(UUID owner,int page,int size){
        String where=" FROM assets WHERE owner_id=? AND asset_type='ORIGINAL' AND storage_mode='PERSISTENT' AND status='AVAILABLE' AND (expires_at IS NULL OR expires_at>CURRENT_TIMESTAMP)";
        Long total=jdbc.queryForObject("SELECT count(*)"+where,Long.class,owner);
        var items=jdbc.query("SELECT id,asset_type,storage_mode,content_type,byte_size,width,height,status,created_at,expires_at,source_asset_id,job_id"+where+" ORDER BY created_at DESC,id DESC LIMIT ? OFFSET ?",(r,n)->asset(r),owner,size,(long)page*size);
        return Map.of("items",items,"page",page,"size",size,"totalElements",total==null?0L:total,"totalPages",total==null?0L:(total+size-1)/size);
    }
    private Map<String,Object> asset(java.sql.ResultSet r)throws java.sql.SQLException {Map<String,Object> result=new java.util.LinkedHashMap<>();result.put("id",r.getObject("id",UUID.class));result.put("type",r.getString("asset_type"));result.put("storageMode",r.getString("storage_mode"));result.put("contentType",r.getString("content_type"));result.put("size",r.getLong("byte_size"));result.put("width",r.getInt("width"));result.put("height",r.getInt("height"));result.put("status",r.getString("status"));result.put("sourceAssetId",r.getObject("source_asset_id",UUID.class));result.put("jobId",r.getObject("job_id",UUID.class));result.put("createdAt",r.getTimestamp("created_at").toInstant());result.put("expiresAt",r.getTimestamp("expires_at")==null?null:r.getTimestamp("expires_at").toInstant());return result;}
    public String key(UUID id,UUID owner){return jdbc.query("SELECT storage_key FROM assets WHERE id=? AND owner_id=? AND status='AVAILABLE' AND (expires_at IS NULL OR expires_at>CURRENT_TIMESTAMP)",(r,n)->r.getString(1),id,owner).stream().findFirst().orElseThrow(AssetRepository::unavailable);}
    private static org.springframework.web.server.ResponseStatusException unavailable(){return new org.springframework.web.server.ResponseStatusException(org.springframework.http.HttpStatus.NOT_FOUND,"Asset unavailable");}
    public Map<String,Object> source(UUID id,UUID owner){return jdbc.query("SELECT id,asset_type,storage_mode,content_type,byte_size,width,height,status,created_at,expires_at,source_asset_id,job_id FROM assets WHERE id=? AND owner_id=? AND asset_type='ORIGINAL' AND status='AVAILABLE' AND (expires_at IS NULL OR expires_at>CURRENT_TIMESTAMP)",(r,n)->{Map<String,Object> value=asset(r);value.put("ownerId",owner);return value;},id,owner).stream().findFirst().orElseThrow(AssetRepository::unavailable);}
    @org.springframework.transaction.annotation.Transactional
    public String delete(UUID id,UUID owner,boolean authorizedResult){
        var rows=jdbc.query("SELECT status,asset_type,deletion_reason FROM assets WHERE id=? AND owner_id=? FOR UPDATE",(r,n)->new String[]{r.getString(1),r.getString(2),r.getString(3)},id,owner);
        if(rows.isEmpty())throw new org.springframework.web.server.ResponseStatusException(org.springframework.http.HttpStatus.NOT_FOUND,"Asset unavailable");
        String[] row=rows.get(0);
        if("RESTORED".equals(row[1])&&!authorizedResult
                && !("USER_REQUESTED".equals(row[2]) && !"AVAILABLE".equals(row[0])))throw unavailable();
        String status=row[0];
        if("DELETED".equals(status))return status;
        Integer active=jdbc.queryForObject("SELECT count(*) FROM asset_reservations WHERE asset_id=?",Integer.class,id);
        if(active!=null&&active>0)throw new org.springframework.web.server.ResponseStatusException(org.springframework.http.HttpStatus.CONFLICT,"Active reservation");
        jdbc.update("UPDATE assets SET status='DELETING',deletion_reason='USER_REQUESTED' WHERE id=? AND status='AVAILABLE'",id);
        if("ORIGINAL".equals(row[1]))jdbc.update("UPDATE assets SET status='DELETING',deletion_reason='SOURCE_DELETED' WHERE source_asset_id=? AND status='AVAILABLE'",id);
        return "DELETING";
    }
    public java.util.List<Map.Entry<UUID,String>> deleting(){return jdbc.query("SELECT id,storage_key FROM assets WHERE status='DELETING' ORDER BY created_at LIMIT 50",(r,n)->Map.entry(r.getObject(1,UUID.class),r.getString(2)));}
    @org.springframework.transaction.annotation.Transactional
    public void deleted(UUID id){
        var rows=jdbc.query("SELECT status,deletion_reason FROM assets WHERE id=? AND status='DELETING' FOR UPDATE",(r,n)->Map.of("status",r.getString(1),"reason",r.getString(2)),id);
        if(rows.isEmpty())return;
        String reason=(String)rows.get(0).get("reason");
        jdbc.update("UPDATE assets SET status='DELETED' WHERE id=?",id);
        UUID eventId=UUID.randomUUID();Instant now=Instant.now();String routing="RETENTION_EXPIRED".equals(reason)?"asset.expired":"asset.deleted";
        try {
            String payload=json.writeValueAsString(Map.of("eventId",eventId,"schemaVersion",1,"occurredAt",now.toString(),"correlationId",id,
                    "payload",Map.of("assetId",id,"reason",reason,"deletedAt",now.toString())));
            jdbc.update("INSERT INTO outbox_messages(event_id,routing_key,payload) VALUES(?,?,?::jsonb)",eventId,routing,payload);
        } catch(com.fasterxml.jackson.core.JsonProcessingException e){throw new IllegalStateException("Cannot serialize lifecycle event",e);}
    }
    @org.springframework.transaction.annotation.Transactional
    public void expireBatch(){
        var ids=jdbc.query("SELECT a.id FROM assets a WHERE a.asset_type='ORIGINAL' AND a.status='AVAILABLE' AND a.expires_at<=CURRENT_TIMESTAMP AND NOT EXISTS (SELECT 1 FROM asset_reservations r WHERE r.asset_id=a.id) ORDER BY a.expires_at LIMIT 50 FOR UPDATE OF a SKIP LOCKED",(r,n)->r.getObject(1,UUID.class));
        for(UUID id:ids){jdbc.update("UPDATE assets SET status='DELETING',deletion_reason='RETENTION_EXPIRED' WHERE id=?",id);jdbc.update("UPDATE assets SET status='DELETING',deletion_reason='SOURCE_DELETED' WHERE source_asset_id=? AND status='AVAILABLE'",id);}
    }
    public record PendingEvent(UUID id,String routingKey,String payload) {}
    public java.util.List<PendingEvent> pendingEvents(){return jdbc.query("SELECT event_id,routing_key,payload::text FROM outbox_messages WHERE published_at IS NULL ORDER BY created_at,event_id LIMIT 20",(r,n)->new PendingEvent(r.getObject(1,UUID.class),r.getString(2),r.getString(3)));}
    public void published(UUID id){jdbc.update("UPDATE outbox_messages SET published_at=CURRENT_TIMESTAMP WHERE event_id=? AND published_at IS NULL",id);}
    @org.springframework.transaction.annotation.Transactional
    public void terminal(UUID source,UUID job,Instant terminalAt){
        var rows=jdbc.query("SELECT storage_mode FROM assets WHERE id=? AND asset_type='ORIGINAL' FOR UPDATE",(r,n)->r.getString(1),source);
        if(rows.isEmpty())return;
        int released=jdbc.update("DELETE FROM asset_reservations WHERE asset_id=? AND job_id=?",source,job);
        if(released==0||!"TEMPORARY".equals(rows.get(0)))return;
        java.sql.Timestamp expiry=java.sql.Timestamp.from(terminalAt.plusSeconds(86400));
        jdbc.update("UPDATE assets SET expires_at=GREATEST(expires_at,?) WHERE id=? AND status='AVAILABLE'",expiry,source);
        jdbc.update("UPDATE assets SET expires_at=GREATEST(expires_at,?) WHERE source_asset_id=? AND job_id=? AND status='AVAILABLE'",expiry,source,job);
    }
    @org.springframework.transaction.annotation.Transactional
    public ReservationResult reserve(UUID id,UUID job,UUID owner){
        var source=jdbc.query("SELECT storage_mode FROM assets WHERE id=? AND owner_id=? AND asset_type='ORIGINAL' AND status='AVAILABLE' AND (expires_at IS NULL OR expires_at>CURRENT_TIMESTAMP) FOR UPDATE",(r,n)->r.getString(1),id,owner);
        if(source.isEmpty())throw new org.springframework.web.server.ResponseStatusException(org.springframework.http.HttpStatus.NOT_FOUND,"Source unavailable");
        boolean created=jdbc.update("INSERT INTO asset_reservations(asset_id,job_id,owner_id) VALUES(?,?,?) ON CONFLICT DO NOTHING",id,job,owner)==1;
        Map<String,Object> body=jdbc.queryForObject("SELECT created_at FROM asset_reservations WHERE asset_id=? AND job_id=? AND owner_id=?",(r,n)->Map.<String,Object>of("assetId",id,"jobId",job,"storageMode",source.get(0),"createdAt",r.getTimestamp(1).toInstant()),id,job,owner);
        return new ReservationResult(body,created);
    }
    @org.springframework.transaction.annotation.Transactional
    public void release(UUID id,UUID job){jdbc.query("SELECT id FROM assets WHERE id=? FOR UPDATE",(r,n)->r.getObject(1,UUID.class),id);jdbc.update("DELETE FROM asset_reservations WHERE asset_id=? AND job_id=?",id,job);}
    public String reservedKey(UUID id,UUID job){return jdbc.query("SELECT a.storage_key FROM assets a JOIN asset_reservations r ON r.asset_id=a.id WHERE a.id=? AND r.job_id=? AND a.asset_type='ORIGINAL' AND a.status='AVAILABLE' AND (a.expires_at IS NULL OR a.expires_at>CURRENT_TIMESTAMP)",(r,n)->r.getString(1),id,job).stream().findFirst().orElseThrow(AssetRepository::unavailable);}
    public Map<String,Object> existingResult(UUID job,int attempt){
        return jdbc.query("SELECT id,source_asset_id FROM assets WHERE job_id=? AND attempt_number=? AND asset_type='RESTORED' AND status='AVAILABLE'",(r,n)->Map.<String,Object>of("resultAssetId",r.getObject(1,UUID.class),"sourceAssetId",r.getObject(2,UUID.class),"jobId",job,"attemptNumber",attempt),job,attempt).stream().findFirst().orElse(null);
    }
    public String keyForResult(UUID id){return jdbc.queryForObject("SELECT storage_key FROM assets WHERE id=? AND asset_type='RESTORED'",String.class,id);}
    public void requireReservation(UUID source,UUID job){
        Integer count=jdbc.queryForObject("SELECT count(*) FROM assets a JOIN asset_reservations r ON r.asset_id=a.id AND r.owner_id=a.owner_id WHERE a.id=? AND r.job_id=? AND a.asset_type='ORIGINAL' AND a.status='AVAILABLE' AND (a.expires_at IS NULL OR a.expires_at>CURRENT_TIMESTAMP)",Integer.class,source,job);
        if(count==null||count==0)throw new org.springframework.web.server.ResponseStatusException(org.springframework.http.HttpStatus.CONFLICT,"Active reservation required");
    }
    @org.springframework.transaction.annotation.Transactional
    public Map<String,Object> createResult(UUID source,UUID job,int attempt,String key,long size,int width,int height){
        var sourceRows=jdbc.query("SELECT id FROM assets WHERE id=? AND asset_type='ORIGINAL' AND status='AVAILABLE' AND (expires_at IS NULL OR expires_at>CURRENT_TIMESTAMP) FOR UPDATE",(r,n)->r.getObject(1,UUID.class),source);
        if(sourceRows.isEmpty())throw new org.springframework.web.server.ResponseStatusException(org.springframework.http.HttpStatus.CONFLICT,"Source unavailable");
        requireReservation(source,job);
        UUID id=UUID.randomUUID();
        int inserted=jdbc.update("INSERT INTO assets(id,owner_id,asset_type,storage_mode,content_type,byte_size,width,height,storage_key,source_asset_id,job_id,attempt_number,expires_at) SELECT ?,owner_id,'RESTORED',storage_mode,'image/png',?,?,?,?,id,?,?,expires_at FROM assets WHERE id=? AND status='AVAILABLE' ON CONFLICT DO NOTHING",id,size,width,height,key,job,attempt,source);
        if(inserted==0){Map<String,Object> existing=existingResult(job,attempt);if(existing!=null&&source.equals(existing.get("sourceAssetId")))return existing;throw new org.springframework.web.server.ResponseStatusException(org.springframework.http.HttpStatus.CONFLICT,"Result conflict");}
        return Map.of("resultAssetId",id,"sourceAssetId",source,"jobId",job,"attemptNumber",attempt);
    }
}
