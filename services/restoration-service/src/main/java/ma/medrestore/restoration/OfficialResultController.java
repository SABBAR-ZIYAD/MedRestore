package ma.medrestore.restoration;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.UUID;

@RestController
@RequestMapping("/internal/restorations")
public class OfficialResultController {
    private final JobRepository jobs;private final byte[] expected;
    public OfficialResultController(JobRepository jobs,@Value("${ASSET_SERVICE_TOKEN}")String token){this.jobs=jobs;expected=token.getBytes(StandardCharsets.UTF_8);}
    @GetMapping("/{jobId}/result-authorization")
    public ResponseEntity<?> authorize(@RequestHeader(value="X-Service-Token",required=false)String token,
                                       @PathVariable UUID jobId,@RequestParam UUID ownerId,@RequestParam UUID resultAssetId){
        if(token==null||!MessageDigest.isEqual(expected,token.getBytes(StandardCharsets.UTF_8)))
            throw new ResponseStatusException(HttpStatus.FORBIDDEN,"Invalid service token");
        return ResponseEntity.ok(jobs.official(jobId,ownerId,resultAssetId));
    }
}
