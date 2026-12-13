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
}
