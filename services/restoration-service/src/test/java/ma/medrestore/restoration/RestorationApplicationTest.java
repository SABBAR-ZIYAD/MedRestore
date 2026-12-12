package ma.medrestore.restoration;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.context.ApplicationContext;

import static org.assertj.core.api.Assertions.assertThat;

@SpringBootTest
class RestorationApplicationTest {
    @Autowired
    private ApplicationContext context;

    @Test
    void startsMinimalApplicationContext() {
        assertThat(context.getBean(RestorationApplication.class)).isNotNull();
    }
}
