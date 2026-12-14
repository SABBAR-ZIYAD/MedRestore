package ma.medrestore.asset.asset;

import ma.medrestore.asset.security.JwtOwner; import ma.medrestore.asset.storage.StorageClient;
import org.springframework.http.*; import org.springframework.web.bind.annotation.*; import org.springframework.web.multipart.MultipartFile;
import javax.imageio.ImageIO; import java.time.Instant; import java.util.UUID;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.core.io.InputStreamResource;

@RestController @RequestMapping("/api/assets")
public class AssetController {
 private final JwtOwner jwt; private final AssetRepository repo; private final StorageClient storage;
 public AssetController(JwtOwner jwt,AssetRepository repo,StorageClient storage){this.jwt=jwt;this.repo=repo;this.storage=storage;}
 @PostMapping(consumes=MediaType.MULTIPART_FORM_DATA_VALUE)
 public ResponseEntity<?> upload(@RequestHeader("Authorization") String auth,@RequestPart("file") MultipartFile file,@RequestParam(defaultValue="TEMPORARY") String storageMode)throws Exception{
  if(file.isEmpty()||file.getSize()>10_000_000||!(file.getContentType().equals("image/png")||file.getContentType().equals("image/jpeg")))throw new ResponseStatusException(HttpStatus.BAD_REQUEST,"Invalid image");
  var image=ImageIO.read(file.getInputStream()); if(image==null||image.getWidth()>4096||image.getHeight()>4096)throw new ResponseStatusException(HttpStatus.BAD_REQUEST,"Invalid image dimensions");
  UUID owner=jwt.owner(auth), id=UUID.randomUUID(); String key="originals/"+owner+"/"+id; storage.put(key,file.getInputStream(),file.getSize(),file.getContentType());
  var result=repo.create(owner,storageMode,file.getContentType(),file.getSize(),image.getWidth(),image.getHeight(),key,"TEMPORARY".equals(storageMode)?Instant.now().plusSeconds(86400):null);
  return ResponseEntity.status(HttpStatus.CREATED).cacheControl(CacheControl.noStore()).body(result);
 }
 @GetMapping("/{id}") public ResponseEntity<?> get(@RequestHeader("Authorization") String auth,@PathVariable UUID id){return ResponseEntity.ok(repo.find(id,jwt.owner(auth)));}
 @GetMapping public ResponseEntity<?> list(@RequestHeader("Authorization") String auth){return ResponseEntity.ok(repo.list(jwt.owner(auth)));}
 @GetMapping("/{id}/download") public ResponseEntity<InputStreamResource> download(@RequestHeader("Authorization") String auth,@PathVariable UUID id)throws Exception{return ResponseEntity.ok().contentType(MediaType.APPLICATION_OCTET_STREAM).cacheControl(CacheControl.noStore()).body(new InputStreamResource(storage.get(repo.key(id,jwt.owner(auth)))));}
 @GetMapping("/{id}/preview") public ResponseEntity<InputStreamResource> preview(@RequestHeader("Authorization") String auth,@PathVariable UUID id)throws Exception{return download(auth,id);}
 @DeleteMapping("/{id}") public ResponseEntity<Void> delete(@RequestHeader("Authorization") String auth,@PathVariable UUID id){repo.delete(id,jwt.owner(auth));return ResponseEntity.accepted().build();}
}
