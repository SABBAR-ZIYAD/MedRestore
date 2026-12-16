package ma.medrestore.asset.asset;

import ma.medrestore.asset.storage.StorageClient;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

@Component
public class DeletionWorker {
    private final AssetRepository repository;
    private final StorageClient storage;
    public DeletionWorker(AssetRepository repository, StorageClient storage) {
        this.repository = repository;
        this.storage = storage;
    }
    @Scheduled(fixedDelay = 30000)
    public void process() {
        for (var item : repository.deleting()) {
            try {
                storage.delete(item.getValue());
                if (storage.absent(item.getValue())) repository.deleted(item.getKey());
            } catch (Exception e) {
                // Keep DELETING; the next cycle retries after storage recovers.
            }
        }
    }
    @Scheduled(fixedDelay = 300000)
    public void expire() {
        repository.expireBatch();
    }
}
