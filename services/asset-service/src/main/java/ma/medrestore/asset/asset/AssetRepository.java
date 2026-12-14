package ma.medrestore.asset.asset;

import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Repository;
import java.time.Instant; import java.util.Map; import java.util.UUID;

@Repository
public class AssetRepository {
    private final JdbcTemplate jdbc; public AssetRepository(JdbcTemplate jdbc){this.jdbc=jdbc;}
    public Map<String,Object> create(UUID owner,String mode,String type,long size,int width,int height,String key,Instant expiry){
        UUID id=UUID.randomUUID(); jdbc.update("INSERT INTO assets(id,owner_id,storage_mode,content_type,byte_size,width,height,storage_key,expires_at) VALUES(?,?,?,?,?,?,?,?,?)",id,owner,mode,type,size,width,height,key,expiry==null?null:java.sql.Timestamp.from(expiry)); return find(id,owner);
    }
    public Map<String,Object> find(UUID id,UUID owner){return jdbc.queryForObject("SELECT id,asset_type,storage_mode,content_type,byte_size,width,height,status,created_at,expires_at FROM assets WHERE id=? AND owner_id=? AND status='AVAILABLE'",(r,n)->Map.of("id",r.getObject("id",UUID.class),"type",r.getString("asset_type"),"storageMode",r.getString("storage_mode"),"contentType",r.getString("content_type"),"size",r.getLong("byte_size"),"width",r.getInt("width"),"height",r.getInt("height"),"status",r.getString("status"),"createdAt",r.getTimestamp("created_at").toInstant(),"expiresAt",r.getTimestamp("expires_at")),id,owner);}
    public java.util.List<Map<String,Object>> list(UUID owner){return jdbc.query("SELECT id,asset_type,storage_mode,content_type,byte_size,width,height,status,created_at,expires_at FROM assets WHERE owner_id=? AND status='AVAILABLE' ORDER BY created_at DESC",(r,n)->Map.of("id",r.getObject("id",UUID.class),"type",r.getString("asset_type"),"storageMode",r.getString("storage_mode"),"contentType",r.getString("content_type"),"size",r.getLong("byte_size"),"width",r.getInt("width"),"height",r.getInt("height"),"status",r.getString("status"),"createdAt",r.getTimestamp("created_at").toInstant()),owner);}
    public String key(UUID id,UUID owner){return jdbc.queryForObject("SELECT storage_key FROM assets WHERE id=? AND owner_id=? AND status='AVAILABLE'",String.class,id,owner);}
    public void delete(UUID id,UUID owner){jdbc.update("UPDATE assets SET status='DELETING' WHERE id=? AND owner_id=? AND status='AVAILABLE'",id,owner);}
    public Map<String,Object> reserve(UUID id,UUID job,UUID owner){jdbc.update("INSERT INTO asset_reservations(asset_id,job_id,owner_id) VALUES(?,?,?) ON CONFLICT DO NOTHING",id,job,owner);return Map.of("assetId",id,"jobId",job,"ownerId",owner);}
    public void release(UUID id,UUID job){jdbc.update("DELETE FROM asset_reservations WHERE asset_id=? AND job_id=?",id,job);}
    public String reservedKey(UUID id,UUID job){return jdbc.queryForObject("SELECT a.storage_key FROM assets a JOIN asset_reservations r ON r.asset_id=a.id WHERE a.id=? AND r.job_id=? AND a.status='AVAILABLE'",String.class,id,job);}
    public Map<String,Object> createResult(UUID source,UUID job,int attempt,String key,long size){UUID id=UUID.randomUUID();UUID owner=jdbc.queryForObject("SELECT owner_id FROM assets WHERE id=?",UUID.class,source);jdbc.update("INSERT INTO assets(id,owner_id,asset_type,storage_mode,content_type,byte_size,width,height,storage_key,source_asset_id,job_id) VALUES(?,?, 'RESTORED','PERSISTENT','image/png',?,64,64,?,?,?)",id,owner,size,key,source,job);return Map.of("resultAssetId",id,"sourceAssetId",source,"jobId",job,"attemptNumber",attempt);}
}
