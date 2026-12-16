package ma.medrestore.gateway;

import org.springframework.cloud.gateway.route.RouteLocator;
import org.springframework.cloud.gateway.route.builder.RouteLocatorBuilder;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

@Configuration
public class PublicRoutes {
    @Bean
    RouteLocator routes(RouteLocatorBuilder builder) {
        // The current service controllers include /api in their mappings. Preserve it here.
        return builder.routes()
                .route("identity", r -> r.path("/api/auth/**", "/api/users/**", "/api/admin/**")
                        .uri("lb://identity-service"))
                .route("asset", r -> r.path("/api/assets", "/api/assets/**")
                        .uri("lb://asset-service"))
                .route("restoration", r -> r.path("/api/restorations", "/api/restorations/**", "/api/models")
                        .uri("lb://restoration-service"))
                .build();
    }
}
