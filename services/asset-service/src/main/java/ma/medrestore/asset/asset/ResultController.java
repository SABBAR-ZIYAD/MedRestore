package ma.medrestore.asset.asset;
import ma.medrestore.asset.storage.StorageClient; import org.springframework.beans.factory.annotation.Value; import org.springframework.http.*; import org.springframework.web.bind.annotation.*; import org.springframework.web.multipart.MultipartFile; import java.util.UUID; import java.io.ByteArrayInputStream;
@RestController @RequestMapping("/internal/assets/results") public class ResultController {
 private final AssetRepository repo;private final StorageClient storage;private final String token;private final ImageProcessor images;
 public ResultController(AssetRepository r,StorageClient s,ImageProcessor images,@Value("${INFERENCE_SERVICE_TOKEN}")String t){repo=r;storage=s;this.images=images;token=t;}
 @PostMapping public ResponseEntity<?> result(@RequestHeader("X-Service-Token")String t,@RequestPart MultipartFile file,@RequestParam UUID sourceAssetId,@RequestParam UUID jobId,@RequestParam int attemptNumber)throws Exception{
  if(t==null||!java.security.MessageDigest.isEqual(token.getBytes(java.nio.charset.StandardCharsets.UTF_8),t.getBytes(java.nio.charset.StandardCharsets.UTF_8)))throw new org.springframework.web.server.ResponseStatusException(HttpStatus.FORBIDDEN,"Invalid service token");
  if(attemptNumber<1||attemptNumber>3)throw new org.springframework.web.server.ResponseStatusException(HttpStatus.BAD_REQUEST,"Invalid attempt");
  var image=images.result(file);
  var existing=repo.existingResult(jobId,attemptNumber);
  if(existing!=null){if(!sourceAssetId.equals(existing.get("sourceAssetId")))throw new org.springframework.web.server.ResponseStatusException(HttpStatus.CONFLICT,"Result conflict");return ResponseEntity.ok(existing);}
  repo.requireReservation(sourceAssetId,jobId);
  String key="results/"+jobId+"/"+attemptNumber+"/"+UUID.randomUUID();
  storage.put(key,new ByteArrayInputStream(image.bytes()),image.bytes().length,"image/png");
  try {var created=repo.createResult(sourceAssetId,jobId,attemptNumber,key,image.bytes().length,image.width(),image.height());boolean inserted=key.equals(repo.keyForResult((UUID)created.get("resultAssetId")));if(!inserted)storage.delete(key);return ResponseEntity.status(inserted?HttpStatus.CREATED:HttpStatus.OK).body(created);}catch(Exception e){storage.delete(key);throw e;}
 }
}
