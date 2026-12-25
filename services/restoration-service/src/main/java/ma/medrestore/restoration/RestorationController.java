package ma.medrestore.restoration;

import ma.medrestore.restoration.security.JwtOwner;
import org.springframework.http.CacheControl;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;

import java.net.URI;
import java.util.Map;
import java.util.UUID;

@RestController
@RequestMapping("/api/restorations")
public class RestorationController {
    public record RestoreRequest(UUID sourceAssetId,String mode,String model,UUID modelVersionId) {}
    private final JwtOwner jwt;
    private final AssetClient asset;
    private final JobRepository jobs;

    public RestorationController(JwtOwner jwt,AssetClient asset,JobRepository jobs) {
        this.jwt=jwt;this.asset=asset;this.jobs=jobs;
    }

    @PostMapping
    public ResponseEntity<?> submit(@RequestHeader("Authorization") String auth,@RequestBody RestoreRequest request) {
        UUID owner=jwt.owner(auth);
        if(request==null||request.sourceAssetId()==null||request.mode()==null)
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST,"Missing request fields");
        String name;
        if("AUTOMATIC".equals(request.mode())&&request.model()==null&&request.modelVersionId()==null)name="DNCNN";
        else if("MANUAL".equals(request.mode())&&request.modelVersionId()!=null&&request.model()==null)
            name=null;
        else if("MANUAL".equals(request.mode())&&request.modelVersionId()==null&&("DNCNN".equals(request.model())||"LIGHT_UNET".equals(request.model())))
            name=request.model();
        else throw new ResponseStatusException(HttpStatus.BAD_REQUEST,"Invalid mode or model");
        var model="AUTOMATIC".equals(request.mode())?jobs.defaultModel()
                :request.modelVersionId()!=null?jobs.modelById(request.modelVersionId()):jobs.model(name);
        var source=asset.source(request.sourceAssetId(),owner);
        String storageMode=source.path("storageMode").asText();
        if(!"ORIGINAL".equals(source.path("type").asText())||!
                ("PERSISTENT".equals(storageMode)||"TEMPORARY".equals(storageMode)))
            throw new ResponseStatusException(HttpStatus.NOT_FOUND,"Source unavailable");
        UUID job=UUID.randomUUID();
        asset.reserve(request.sourceAssetId(),owner,job);
        try {jobs.create(job,owner,request.sourceAssetId(),storageMode,request.mode(),model,null);}
        catch(RuntimeException e){throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,
                "Submission outcome uncertain; jobId="+job);}
        return accepted(job,null);
    }

    @GetMapping("/{jobId}")
    public ResponseEntity<?> get(@RequestHeader("Authorization") String auth,@PathVariable UUID jobId) {
        return ResponseEntity.ok().cacheControl(CacheControl.noStore()).body(jobs.get(jobId,jwt.owner(auth)));
    }

    @GetMapping
    public ResponseEntity<?> list(@RequestHeader("Authorization") String auth,
                                  @RequestParam(defaultValue="0") int page,@RequestParam(defaultValue="20") int size) {
        if(page<0||size<1||size>100)throw new ResponseStatusException(HttpStatus.BAD_REQUEST,"Invalid page");
        return ResponseEntity.ok().cacheControl(CacheControl.noStore()).body(jobs.page(jwt.owner(auth),page,size));
    }

    @PostMapping("/{jobId}/retry")
    public ResponseEntity<?> retry(@RequestHeader("Authorization") String auth,@PathVariable UUID jobId) {
        UUID owner=jwt.owner(auth);var parent=jobs.retrySource(jobId,owner);
        asset.source(parent.source(),owner);
        UUID next=UUID.randomUUID();asset.reserve(parent.source(),owner,next);
        try {jobs.create(next,owner,parent.source(),parent.storageMode(),parent.mode(),parent.model(),jobId);}
        catch(RuntimeException e){throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,
                "Retry outcome uncertain; jobId="+next);}
        return accepted(next,jobId);
    }

    private ResponseEntity<?> accepted(UUID id,UUID retryOf) {
        Map<String,Object> body=retryOf==null?Map.of("jobId",id,"status","PENDING","attemptCount",1)
                :Map.of("jobId",id,"status","PENDING","attemptCount",1,"retryOfJobId",retryOf);
        return ResponseEntity.accepted().location(URI.create("/api/restorations/"+id))
                .cacheControl(CacheControl.noStore()).body(body);
    }
}
