package ma.medrestore.asset.asset;
import ma.medrestore.asset.storage.StorageClient; import org.springframework.core.io.InputStreamResource; import org.springframework.beans.factory.annotation.Value; import org.springframework.http.*; import org.springframework.web.bind.annotation.*; import java.util.UUID;
@RestController @RequestMapping("/internal/assets") public class InternalAssetController {
 private final AssetRepository repo; private final StorageClient storage; private final String token;
 public InternalAssetController(AssetRepository repo,StorageClient storage,@Value("${ASSET_SERVICE_TOKEN}")String token){this.repo=repo;this.storage=storage;this.token=token;}
 private void auth(String supplied){if(supplied==null||!token.equals(supplied))throw new org.springframework.web.server.ResponseStatusException(HttpStatus.FORBIDDEN,"Invalid service token");}
 @PostMapping("/{id}/reservations") public ResponseEntity<?> reserve(@RequestHeader("X-Service-Token")String t,@PathVariable UUID id,@RequestParam UUID jobId,@RequestParam UUID ownerId){auth(t);return ResponseEntity.status(HttpStatus.CREATED).body(repo.reserve(id,jobId,ownerId));}
 @DeleteMapping("/{id}/reservations/{jobId}") public ResponseEntity<Void> release(@RequestHeader("X-Service-Token")String t,@PathVariable UUID id,@PathVariable UUID jobId){auth(t);repo.release(id,jobId);return ResponseEntity.noContent().build();}
 @GetMapping("/{id}/content") public ResponseEntity<InputStreamResource> content(@RequestHeader("X-Service-Token")String t,@PathVariable UUID id,@RequestParam UUID jobId)throws Exception{auth(t);return ResponseEntity.ok().contentType(MediaType.APPLICATION_OCTET_STREAM).body(new InputStreamResource(storage.get(repo.reservedKey(id,jobId))));}
}
