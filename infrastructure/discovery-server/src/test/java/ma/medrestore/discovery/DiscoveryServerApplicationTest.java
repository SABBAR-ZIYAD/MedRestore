package ma.medrestore.discovery;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.context.ApplicationContext;
import com.netflix.eureka.EurekaServerContext;

import static org.assertj.core.api.Assertions.assertThat;

@SpringBootTest
class DiscoveryServerApplicationTest {
    @Autowired
    private ApplicationContext context;

    @Test
    void startsEurekaServerContext() {
        assertThat(context.getBean(EurekaServerContext.class)).isNotNull();
    }
}
