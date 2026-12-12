package ma.medrestore.gateway;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.cloud.gateway.route.RouteLocator;
import org.springframework.context.ApplicationContext;

import static org.assertj.core.api.Assertions.assertThat;

@SpringBootTest
class GatewayApplicationTest {
    @Autowired
    private ApplicationContext context;

    @Test
    void startsReactiveGatewayWithoutPublicRoutes() {
        RouteLocator routes = context.getBean(RouteLocator.class);
        assertThat(routes.getRoutes().collectList().block()).isEmpty();
    }
}
