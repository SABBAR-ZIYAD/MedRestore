package ma.medrestore.identity;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.context.ApplicationContext;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import ma.medrestore.identity.user.UserRepository;

import static org.assertj.core.api.Assertions.assertThat;

@SpringBootTest
class IdentityApplicationTest {
    @Autowired
    private ApplicationContext context;

    @MockitoBean
    private UserRepository users;

    @Test
    void startsMinimalApplicationContext() {
        assertThat(context.getBean(IdentityApplication.class)).isNotNull();
    }
}
