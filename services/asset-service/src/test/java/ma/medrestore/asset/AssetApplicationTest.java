package ma.medrestore.asset;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.context.ApplicationContext;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import ma.medrestore.asset.asset.AssetRepository;
import ma.medrestore.asset.storage.StorageClient;
import ma.medrestore.asset.security.JwtOwner;

import static org.assertj.core.api.Assertions.assertThat;

@SpringBootTest
class AssetApplicationTest {
    @Autowired
    private ApplicationContext context;

    @MockitoBean AssetRepository repository;
    @MockitoBean StorageClient storage;
    @MockitoBean JwtOwner jwtOwner;

    @Test
    void startsMinimalApplicationContext() {
        assertThat(context.getBean(AssetApplication.class)).isNotNull();
    }
}
