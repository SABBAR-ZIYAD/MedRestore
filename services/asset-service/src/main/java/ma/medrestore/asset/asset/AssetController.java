package ma.medrestore.asset.asset;

import ma.medrestore.asset.security.JwtOwner; import ma.medrestore.asset.storage.StorageClient;
import org.springframework.http.*; import org.springframework.web.bind.annotation.*; import org.springframework.web.multipart.MultipartFile;
import java.time.Instant; import java.util.UUID;
import java.io.ByteArrayInputStream;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.core.io.InputStreamResource;

@RestController @RequestMapping("/api/assets")
public class AssetController {
 private final JwtOwner jwt; private final AssetRepository repo; private final StorageClient storage; private final OfficialResultAuthorization official; private final ImageProcessor images;
 public AssetController(JwtOwner jwt,AssetRepository repo,StorageClient storage,OfficialResultAuthorization official,ImageProcessor images){this.jwt=jwt;this.repo=repo;this.storage=storage;this.official=official;this.images=images;}
 @PostMapping(consumes=MediaType.MULTIPART_FORM_DATA_VALUE)
 public ResponseEntity<?> upload(@RequestHeader("Authorization") String auth,@RequestPart("file") MultipartFile file,@RequestParam(defaultValue="TEMPORARY") String storageMode)throws Exception{
  if(!"TEMPORARY".equals(storageMode)&&!"PERSISTENT".equals(storageMode))throw new ResponseStatusException(HttpStatus.BAD_REQUEST,"Invalid storage mode");
  UUID owner=jwt.owner(auth); var image=images.original(file); UUID id=UUID.randomUUID(); String key="originals/"+owner+"/"+id; storage.put(key,new ByteArrayInputStream(image.bytes()),image.bytes().length,image.contentType());
  try {
   var result=repo.create(owner,storageMode,image.contentType(),image.bytes().length,image.width(),image.height(),key,"TEMPORARY".equals(storageMode)?Instant.now().plusSeconds(86400):null);
   return ResponseEntity.status(HttpStatus.CREATED).cacheControl(CacheControl.noStore()).body(result);
  } catch(Exception e) {storage.delete(key);throw e;}
 }
 private java.util.Map<String,Object> readable(UUID id,UUID owner){var asset=repo.find(id,owner);if("RESTORED".equals(asset.get("type")))official.require((UUID)asset.get("jobId"),id,owner);return asset;}
 @GetMapping("/{id}") public ResponseEntity<?> get(@RequestHeader("Authorization") String auth,@PathVariable UUID id){return ResponseEntity.ok().cacheControl(CacheControl.noStore()).body(readable(id,jwt.owner(auth)));}
 @GetMapping public ResponseEntity<?> list(@RequestHeader("Authorization") String auth,@RequestParam(defaultValue="0") int page,@RequestParam(defaultValue="20") int size){if(page<0||size<1||size>100)throw new ResponseStatusException(HttpStatus.BAD_REQUEST,"Invalid page");return ResponseEntity.ok().cacheControl(CacheControl.noStore()).body(repo.list(jwt.owner(auth),page,size));}
 @GetMapping("/{id}/download") public ResponseEntity<InputStreamResource> download(@RequestHeader("Authorization") String auth,@PathVariable UUID id)throws Exception{UUID owner=jwt.owner(auth);var asset=readable(id,owner);return ResponseEntity.ok().contentType(MediaType.parseMediaType((String)asset.get("contentType"))).header(HttpHeaders.CONTENT_DISPOSITION,"attachment; filename=asset-"+id+("image/png".equals(asset.get("contentType"))?".png":".jpg")).cacheControl(CacheControl.noStore()).body(new InputStreamResource(storage.get(repo.key(id,owner))));}
 @GetMapping("/{id}/preview") public ResponseEntity<InputStreamResource> preview(@RequestHeader("Authorization") String auth,@PathVariable UUID id)throws Exception{UUID owner=jwt.owner(auth);var asset=readable(id,owner);return ResponseEntity.ok().contentType(MediaType.parseMediaType((String)asset.get("contentType"))).cacheControl(CacheControl.noStore()).body(new InputStreamResource(storage.get(repo.key(id,owner))));}
 @DeleteMapping("/{id}") public ResponseEntity<Void> delete(@RequestHeader("Authorization") String auth,@PathVariable UUID id){UUID owner=jwt.owner(auth);boolean authorizedResult=false;try{var asset=repo.find(id,owner);if("RESTORED".equals(asset.get("type"))){official.require((UUID)asset.get("jobId"),id,owner);authorizedResult=true;}}catch(ResponseStatusException e){if(e.getStatusCode()!=HttpStatus.NOT_FOUND)throw e;}return "DELETED".equals(repo.delete(id,owner,authorizedResult))?ResponseEntity.noContent().build():ResponseEntity.accepted().build();}
}
