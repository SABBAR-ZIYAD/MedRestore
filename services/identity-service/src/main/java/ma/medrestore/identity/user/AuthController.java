package ma.medrestore.identity.user;

import jakarta.validation.Valid;
import org.springframework.http.CacheControl;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.net.URI;
import java.util.Map;
import java.util.concurrent.TimeUnit;
import jakarta.servlet.http.Cookie;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.web.server.ResponseStatusException;

@RestController
@RequestMapping("/api/auth")
public class AuthController {
    private final RegistrationService registration;
    private final LoginService login;
    private final RefreshTokenService refreshTokens;
    private final String trustedOrigin;

    public AuthController(RegistrationService registration, LoginService login, RefreshTokenService refreshTokens,
                          @Value("${TRUSTED_ORIGIN:}") String trustedOrigin) {
        this.registration = registration;
        this.login = login;
        this.refreshTokens = refreshTokens;
        this.trustedOrigin = trustedOrigin;
    }

    @PostMapping("/register")
    public ResponseEntity<?> register(@Valid @RequestBody RegistrationRequest request) {
        UserRecord user = registration.register(request);
        return ResponseEntity.created(URI.create("/api/users/" + user.id()))
                .cacheControl(CacheControl.maxAge(0, TimeUnit.SECONDS).mustRevalidate())
                .body(Map.of("id", user.id(), "email", user.email(), "fullName", user.fullName(),
                        "status", user.status(), "roles", user.roles(), "createdAt", user.createdAt()));
    }

    @PostMapping("/login")
    public ResponseEntity<TokenResponse> login(@Valid @RequestBody LoginRequest request, HttpServletResponse response) {
        AuthResult result = login.login(request);
        addCookies(response, result);
        return ResponseEntity.ok().cacheControl(CacheControl.noStore()).body(result.token());
    }

    @PostMapping("/refresh")
    public ResponseEntity<TokenResponse> refresh(@org.springframework.web.bind.annotation.CookieValue(value = "medrestore_refresh", required = false) String refresh,
                                                  @org.springframework.web.bind.annotation.CookieValue(value = "medrestore_csrf", required = false) String csrfCookie,
                                                  @org.springframework.web.bind.annotation.RequestHeader(value = "X-CSRF-Token", required = false) String csrfHeader,
                                                  @org.springframework.web.bind.annotation.RequestHeader(value = "Origin", required = false) String origin,
                                                  HttpServletResponse response) {
        if (trustedOrigin.isBlank() || !trustedOrigin.equals(origin)) {
            throw new ResponseStatusException(HttpStatus.FORBIDDEN, "Untrusted origin");
        }
        AuthResult result = refreshTokens.refresh(refresh, csrfCookie, csrfHeader);
        addCookies(response, result);
        return ResponseEntity.ok().cacheControl(CacheControl.noStore()).body(result.token());
    }

    @PostMapping("/logout")
    public ResponseEntity<Void> logout(@org.springframework.web.bind.annotation.RequestHeader(value = "Authorization", required = false) String authorization,
                                       @org.springframework.web.bind.annotation.CookieValue(value = "medrestore_csrf", required = false) String csrfCookie,
                                       @org.springframework.web.bind.annotation.RequestHeader(value = "X-CSRF-Token", required = false) String csrfHeader,
                                       @org.springframework.web.bind.annotation.RequestHeader(value = "Origin", required = false) String origin,
                                       HttpServletResponse response) {
        if (trustedOrigin.isBlank() || !trustedOrigin.equals(origin)) {
            throw new ResponseStatusException(HttpStatus.FORBIDDEN, "Untrusted origin");
        }
        refreshTokens.logout(authorization, csrfCookie, csrfHeader);
        Cookie refresh = new Cookie("medrestore_refresh", ""); refresh.setHttpOnly(true); refresh.setSecure(true); refresh.setPath("/api/auth"); refresh.setMaxAge(0); response.addCookie(refresh);
        Cookie csrf = new Cookie("medrestore_csrf", ""); csrf.setSecure(true); csrf.setPath("/"); csrf.setMaxAge(0); response.addCookie(csrf);
        return ResponseEntity.noContent().cacheControl(CacheControl.noStore()).build();
    }

    private void addCookies(HttpServletResponse response, AuthResult result) {
        Cookie refresh = new Cookie("medrestore_refresh", result.refreshToken()); refresh.setHttpOnly(true); refresh.setSecure(true); refresh.setPath("/api/auth"); refresh.setMaxAge(7 * 24 * 3600); response.addCookie(refresh);
        Cookie csrf = new Cookie("medrestore_csrf", result.csrfToken()); csrf.setHttpOnly(false); csrf.setSecure(true); csrf.setPath("/"); csrf.setMaxAge(7 * 24 * 3600); response.addCookie(csrf);
    }
}
