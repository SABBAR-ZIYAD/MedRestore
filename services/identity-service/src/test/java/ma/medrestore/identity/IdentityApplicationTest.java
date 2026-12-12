package ma.medrestore.identity;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.context.ApplicationContext;

import static org.assertj.core.api.Assertions.assertThat;

@SpringBootTest
class IdentityApplicationTest {
    @Autowired
    private ApplicationContext context;

    @Test
    void startsMinimalApplicationContext() {
        assertThat(context.getBean(IdentityApplication.class)).isNotNull();
    }
}
