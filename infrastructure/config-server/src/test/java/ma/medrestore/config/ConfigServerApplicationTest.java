package ma.medrestore.config;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.cloud.config.server.environment.EnvironmentRepository;
import org.springframework.context.ApplicationContext;

import static org.assertj.core.api.Assertions.assertThat;

@SpringBootTest
class ConfigServerApplicationTest {
    @Autowired
    private ApplicationContext context;

    @Test
    void startsNativeEnvironmentRepository() {
        assertThat(context.getBean(EnvironmentRepository.class)).isNotNull();
    }
}
