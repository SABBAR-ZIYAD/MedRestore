package ma.medrestore.asset.security;
import org.springframework.http.HttpStatus; import org.springframework.stereotype.Component; import org.springframework.web.server.ResponseStatusException;
import java.nio.charset.StandardCharsets; import java.util.Base64; import java.util.UUID;
@Component public class JwtOwner { public UUID owner(String authorization) { try { String[] p=authorization.substring(7).split("\\."); String j=new String(Base64.getUrlDecoder().decode(p[1]), StandardCharsets.UTF_8); return UUID.fromString(j.replaceAll(".*\\\"sub\\\":\\\"([^\\\"]+)\\\".*", "$1")); } catch(Exception e) { throw new ResponseStatusException(HttpStatus.UNAUTHORIZED,"Invalid credentials"); } } }
