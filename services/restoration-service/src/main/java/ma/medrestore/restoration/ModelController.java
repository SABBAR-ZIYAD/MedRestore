package ma.medrestore.restoration;

import ma.medrestore.restoration.security.JwtOwner;
import org.springframework.http.CacheControl;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import java.util.Map;

@RestController
@RequestMapping("/api/models")
public class ModelController {
    private final JwtOwner jwt;private final JobRepository jobs;
    public ModelController(JwtOwner jwt,JobRepository jobs){this.jwt=jwt;this.jobs=jobs;}
    @GetMapping public ResponseEntity<?> list(@RequestHeader("Authorization")String auth){jwt.owner(auth);return ResponseEntity.ok().cacheControl(CacheControl.noStore()).body(Map.of("items",jobs.models()));}
}
